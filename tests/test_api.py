"""Step 1.3 API-foundation verification (Phase 3 — loopback-only API).

Covers :mod:`src.api` and the settings-driven runner ``tools/run_api.py``:

1. Import hygiene (fresh subprocess): importing ``src.api`` and building
   the app must import no driver, no CV stack, no attendance/camera/
   enrollment modules, no server runtime (``uvicorn``), and must
   attempt no database connection.
2. Route inventory: the app serves **exactly** the approved eight
   ``/api/v1`` endpoints — no extras (docs/redoc/openapi disabled).
3. Health endpoint over a real ephemeral loopback uvicorn server.
4. Declared-but-deferred endpoints reject every request with the typed
   501 ``NOT_IMPLEMENTED`` envelope and never reach the database
   (the connection factory is a forbidden-call tripwire).
5. Sanitized error handling: an unexpected exception (whose synthetic
   message embeds a fake DSN credential) produces the stable
   ``INTERNAL_ERROR`` envelope with no credential, traceback, or
   internal-path leakage; unknown paths produce the stable HTTP_ERROR
   envelope; invalid methods are stable 405s.
6. Typed decision codes stay distinct (database unavailable vs database
   configuration vs service configuration vs internal) — asserted as
   handler unit contracts for the future database-backed step.
7. Runner contract: ``--print-bind`` prints the validated loopback bind
   address (no serving); an invalid ``API_HOST`` fails the runner
   without starting any server.
8. Exactly one middleware is installed — the P5.4.3 request-ID middleware (no
   CORS/auth middleware); response models are declared.

No test connects to PostgreSQL, touches a camera, or reads real data.
"""

from __future__ import annotations

import json
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]

from src.api import (
    API_PREFIX,
    APPROVED_ROUTES,
    create_app,
    handle_config_error,
    handle_database_config_error,
    handle_database_unavailable,
    handle_unexpected_error,
)
from src.config import ConfigError
from src.db import DatabaseUnavailableError, MalformedDsnError

# ---------------------------------------------------------------------------
# Shared helpers (hardware-free; no real data)
# ---------------------------------------------------------------------------

_FAKE_SENSITIVE_DSN = "postgresql://u:leak-password@10.0.0.9:5432/secretdb"


def test_api_import_is_lazy_and_pulls_no_runtime_stack() -> None:
    """A fresh ``import src.api`` + ``create_app()`` must not import the
    DB driver, CV stack, attendance/camera modules, or the server
    runtime — and must not connect to anything."""
    code = (
        "import sys;"
        f"sys.path.insert(0, r'{PROJECT_ROOT}');"
        "import src.api;"
        "app = src.api.create_app();"
        "banned = {'psycopg', 'cv2', 'mediapipe', 'insightface', 'onnxruntime', "
        "'uvicorn',"
        "'src.attendance', 'src.attendance_store', 'src.attendance_recovery', "
        "'src.attendance_persistence', 'src.camera', 'src.face_detection', "
        "'src.face_recognition', 'src.face_embedding', 'src.enrollment', "
        "'src.embedding_storage', 'src.unknown_face_handler', "
        "'src.integration_demo', 'src.quality', 'src.temporal_verification'};"
        "loaded = banned & set(sys.modules);"
        "assert not loaded, f'unexpected imports: {loaded}';"
        "assert 'src.api' in sys.modules, 'src.api missing';"
        "print('OK')"
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip().endswith("OK")


# ---------------------------------------------------------------------------
# 2. Route inventory: exactly the approved eight endpoints, no extras
# ---------------------------------------------------------------------------


def _inventory(app) -> list[tuple[str, str]]:
    """Declared (path, method) pairs, excluding the automatic HEAD twin
    of GET routes."""
    pairs: list[tuple[str, str]] = []
    for route in app.routes:
        methods = getattr(route, "methods", None)
        path = getattr(route, "path", None)
        if not methods or not path or path in ("/openapi.json", "/docs", "/redoc", "/docs/oauth2-redirect"):
            continue
        for method in sorted(methods):
            if method == "HEAD":
                continue  # Starlette adds HEAD to GET routes automatically
            pairs.append((path, method))
    return pairs


def test_route_inventory_is_exactly_the_approved_inventory() -> None:
    app = create_app()
    inventory = _inventory(app)
    expected = sorted(
        (f"{API_PREFIX}{path}", method) for path, method in APPROVED_ROUTES
    )
    assert sorted(inventory) == expected
    assert len(expected) == 15, (
        "eight business routes plus P5.4.5 login, P5.4.6 logout, "
        "P5.4.7 me and the four P5.6 user-administration routes"
    )


def test_documentation_urls_are_disabled() -> None:
    app = create_app()
    paths = {getattr(route, "path", "") for route in app.routes}
    assert "/docs" not in paths
    assert "/redoc" not in paths
    assert "/openapi.json" not in paths


def test_only_the_request_id_and_auth_timing_middlewares_are_installed() -> None:
    """The whole stack is pinned: P5.4.3's server-generated request IDs (still
    outermost) plus CP6a-H's observational authentication timing. There is still
    no CORS, authentication or authorization middleware."""
    from starlette.middleware.cors import CORSMiddleware
    from starlette.middleware.gzip import GZipMiddleware

    from src.api_request_context import RequestIDMiddleware
    from src.api_timing import AuthRequestTimingMiddleware

    app = create_app()
    installed = [middleware.cls for middleware in app.user_middleware]
    assert installed == [RequestIDMiddleware, AuthRequestTimingMiddleware]
    assert CORSMiddleware not in installed
    assert GZipMiddleware not in installed


# ---------------------------------------------------------------------------
# 3/4/5. Real loopback uvicorn servers (ephemeral port, stdlib client)
# ---------------------------------------------------------------------------


def _free_loopback_port() -> int:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])
    finally:
        sock.close()


class _LoopbackServer:
    """Real uvicorn server on 127.0.0.1:<ephemeral> (isolated, short-lived)."""

    def __init__(self, app) -> None:
        import uvicorn  # the actual server runtime under test

        port = _free_loopback_port()  # reserved immediately before use
        self._port = port
        self._server = uvicorn.Server(
            uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
        )
        self._thread = threading.Thread(target=self._server.run, daemon=True)
        self._thread.start()
        deadline = time.monotonic() + 10.0
        while not self._server.started:
            if not self._thread.is_alive():
                raise RuntimeError(f"uvicorn died before startup: {self._thread}")
            if time.monotonic() > deadline:
                raise RuntimeError("uvicorn did not start in time")
            time.sleep(0.05)

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self._port}"

    def request(self, method: str, path: str, body: bytes | None = None):
        req = urllib.request.Request(self.base_url + path, method=method, data=body)
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, resp.read().decode("utf-8")
        except urllib.error.HTTPError as err:
            return err.code, err.read().decode("utf-8")


    def close(self) -> None:
        self._server.should_exit = True
        self._thread.join(timeout=10)


@pytest.fixture()
def api_server():
    server = _LoopbackServer(create_app())
    yield server
    server.close()


class _UnavailableService:
    """A service double whose every operation reports typed unavailability.

    Used by the endpoint-envelope tests so they exercise the API's honest
    "database unavailable" mapping without ever reaching the connection layer
    (and therefore without loading a database driver during an offline test).
    """

    def __getattr__(self, name: str):
        def raise_unavailable(*args, **kwargs):
            from src.db import DatabaseUnavailableError

            raise DatabaseUnavailableError(
                "offline test double: no database is reachable"
            )

        return raise_unavailable


@pytest.fixture()
def unavailable_api_server():
    """The real app with unavailable-service doubles injected."""
    server = _LoopbackServer(
        create_app(
            employee_service=_UnavailableService(),
            attendance_service=_UnavailableService(),
        )
    )
    yield server
    server.close()


@pytest.fixture(autouse=True)
def forbid_real_database(monkeypatch: pytest.MonkeyPatch):
    """Any DB connection attempt fails loud; the API loads no driver.

    The driver check is a **transition** assertion: this test must not load
    psycopg. It is not an absolute process-wide check because other offline
    suites legitimately use psycopg's DSN parser without connecting (the G2
    target check in ``src/db_target.py``, which never opens a connection).
    The separate fresh-subprocess import test above still proves that
    importing :mod:`src.api` alone pulls in no driver.
    """

    def forbidden(*args, **kwargs):  # pragma: no cover - tripwire
        raise AssertionError("src.db._connect was invoked (offline-only rule)")

    monkeypatch.setattr("src.db._connect", forbidden)
    driver_loaded_at_setup = "psycopg" in sys.modules
    yield
    assert driver_loaded_at_setup or "psycopg" not in sys.modules, (
        "psycopg was imported during an API test (offline-only rule)"
    )


def test_health_endpoint_over_real_loopback_server(api_server) -> None:
    status, raw = api_server.request("GET", f"{API_PREFIX}/health")
    assert status == 200
    assert json.loads(raw) == {"status": "ok"}


def test_health_response_lacks_internal_details(api_server) -> None:
    status, raw = api_server.request("GET", f"{API_PREFIX}/health")
    assert status == 200
    for forbidden in ("/", "\\", "src", "data", "127.0.0.1", "password", "database"):
        assert forbidden not in raw, "health payload leaked internal detail"


_IMPLEMENTED_ROUTES = sorted(
    (method, f"{API_PREFIX}{path}") for path, method in APPROVED_ROUTES
    if path != "/health"
)


@pytest.mark.parametrize(("method", "path"), _IMPLEMENTED_ROUTES)
def test_endpoints_are_implemented_and_never_report_not_implemented(
    unavailable_api_server, method: str, path: str
) -> None:
    """Step 40 implemented every approved endpoint.

    With the database unavailable every database-backed route answers its
    sanitized envelope rather than a fake success; what must never happen again
    is a 501 ``NOT_IMPLEMENTED``.
    """
    status, raw = unavailable_api_server.request(method, path)
    assert status != 501
    payload = json.loads(raw)
    assert payload.get("error", {}).get("code") != "NOT_IMPLEMENTED"
    if status >= 400:
        assert payload["error"]["code"] in {
            "DATABASE_UNAVAILABLE",
            "REQUEST_INVALID",
            "ATTENDANCE_UNAVAILABLE",
            # P5.4.5/P5.4.6: login and logout reject a request that carries no
            # trusted Origin before they ever touch the database; P5.4.7 `/me`
            # refuses an unauthenticated request for the same reason a 401 is
            # expected there.
            "ORIGIN_NOT_ALLOWED",
            "AUTHENTICATION_REQUIRED",
        }


def test_unconfigured_database_is_reported_as_unavailable_not_success(
    unavailable_api_server,
) -> None:
    """No fake row is ever served when nothing can be trusted.

    P5.4.10 changed the ordering deliberately: the business routes now
    authenticate **before** any business call, so an anonymous request is the
    generic ``401 AUTHENTICATION_REQUIRED`` instead of reaching the unavailable
    service. The storage-failure mapping itself is still the sanitized 503
    ``DATABASE_UNAVAILABLE`` (P5.4.4's handler and
    ``tests/test_api_rbac.py::test_database_failure_during_session_validation_stays_a_503``).
    """
    status, raw = unavailable_api_server.request("GET", f"{API_PREFIX}/employees")
    assert status == 401
    payload = json.loads(raw)
    assert payload["error"]["code"] == "AUTHENTICATION_REQUIRED"
    assert payload["error"]["message"] == "Authentication is required."
    for fragment in (_FAKE_SENSITIVE_DSN, "postgresql", "password", "employee"):
        assert fragment not in raw


def test_unknown_route_uses_the_stable_error_envelope(api_server) -> None:
    status, raw = api_server.request("GET", f"{API_PREFIX}/unknown")
    assert status == 404
    payload = json.loads(raw)
    assert payload["error"]["code"] == "HTTP_ERROR"
    assert payload["error"]["message"]


def test_invalid_http_method_on_known_path_is_rejected(api_server) -> None:
    status, raw = api_server.request("DELETE", f"{API_PREFIX}/health")
    assert status == 405
    payload = json.loads(raw)
    assert payload["error"]["code"] == "HTTP_ERROR"


def test_unexpected_exception_response_is_sanitized(api_server) -> None:
    """A route failing with a credential-bearing synthetic message must
    still answer the generic 500 envelope (no DSN, no traceback, no
    internal path). The route is test-only; the shipped app never has it."""
    app = create_app()

    def boom() -> dict:
        raise RuntimeError(
            f"hard failure while touching {_FAKE_SENSITIVE_DSN} at C:\\private\\attendance"
        )

    app.add_api_route("/boom-only-for-testing", boom, methods=["GET"])
    server = _LoopbackServer(app)
    try:
        status, raw = server.request("GET", "/boom-only-for-testing")
        assert status == 500
        payload = json.loads(raw)
        assert payload["error"]["code"] == "INTERNAL_ERROR"
        assert payload["error"]["message"] == "Internal server error."
        for fragment in (
            "leak-password", "10.0.0.9", "secretdb", "C:\\private",
            "RuntimeError", "Traceback", "traceback", "hard failure",
        ):
            assert fragment not in raw, "500 response leaked internals"
    finally:
        server.close()


# ---------------------------------------------------------------------------
# 6. Typed decision codes stay distinct (unit-level handler contracts)
#    These handlers are declared now so the future database-backed step
#    inherits them unchanged; asserting them here locks the taxonomy.
# ---------------------------------------------------------------------------

_DUMMY_REQUEST = object()


def _render(handler, exc) -> dict:
    response = handler(_DUMMY_REQUEST, exc)  # type: ignore[arg-type]
    assert response.status_code
    return response.status_code, json.loads(response.body)


def test_database_unavailable_code_is_distinct_and_sanitized() -> None:
    status, payload = _render(
        handle_database_unavailable,
        DatabaseUnavailableError("PostgreSQL connection failed after 1.0s (redacted conninfo: password=***); underlying exception type: OperationalError"),
    )
    assert status == 503
    assert payload["error"]["code"] == "DATABASE_UNAVAILABLE"
    assert payload["error"]["message"] == "Database is temporarily unavailable."
    # The driver message never reaches the client envelope.
    assert "OperationalError" not in payload["error"]["message"]
    assert "conninfo" not in payload["error"]["message"]


def test_database_config_invalid_code_is_distinct() -> None:
    status, payload = _render(
        handle_database_config_error,
        MalformedDsnError(
            "Malformed PostgreSQL DSN: psycopg rejected the connection "
            "string syntax (underlying exception type: ProgrammingError)"
        ),
    )
    assert status == 503
    assert payload["error"]["code"] == "DATABASE_CONFIG_INVALID"
    assert payload["error"]["message"] == "Database configuration is invalid."
    assert not isinstance(handle_database_config_error.__code__, type(None))


def test_service_config_code_is_distinct() -> None:
    status, payload = _render(
        handle_config_error,
        ConfigError("Invalid API_HOST '0.0.0.0': non-loopback binding is forbidden"),
    )
    assert status == 503
    assert payload["error"]["code"] == "CONFIG_INVALID"
    assert payload["error"]["message"] == "Service configuration is invalid."
    assert "0.0.0.0" not in payload["error"]["message"]


def test_internal_error_code_is_generic() -> None:
    status, payload = _render(
        handle_unexpected_error,
        RuntimeError(f"boom with {_FAKE_SENSITIVE_DSN}"),
    )
    assert status == 500
    assert payload["error"]["code"] == "INTERNAL_ERROR"
    assert payload["error"]["message"] == "Internal server error."
    assert _FAKE_SENSITIVE_DSN not in json.dumps(payload)



_RUNNER_PATH = PROJECT_ROOT / "tools" / "run_api.py"


def _run_cli(extra_env: dict[str, str] | None = None, *args: str):
    """Run the runner CLI in a fresh interpreter (inherits the parent
    environment, plus explicit overrides).

    The Phase 6 bind opt-in is forced off so a developer shell cannot change
    the outcome; tests that need it on pass it in ``extra_env``.
    """
    import os

    env = dict(os.environ)
    env["ATTENDANCE_ALLOW_NON_LOOPBACK_BIND"] = "0"
    if extra_env:
        env.update(extra_env)
    return subprocess.run(
        [sys.executable, str(_RUNNER_PATH), *args],
        capture_output=True,
        text=True,
        timeout=60,
        cwd=str(PROJECT_ROOT),
        env=env,
    )


def test_runner_print_bind_outputs_validated_loopback_address() -> None:
    proc = _run_cli({"API_PORT": "8011"}, "--print-bind")
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "bind: 127.0.0.1:8011"
    assert not proc.stderr.strip()


def test_runner_print_bind_uses_defaults_when_unset() -> None:
    proc = _run_cli(None, "--print-bind")
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "bind: 127.0.0.1:8000"


def test_runner_print_bind_honours_the_explicit_non_loopback_opt_in() -> None:
    """B1: the real CLI path accepts a non-loopback bind only with the opt-in."""
    proc = _run_cli(
        {"API_HOST": "0.0.0.0", "ATTENDANCE_ALLOW_NON_LOOPBACK_BIND": "1"},
        "--print-bind",
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "bind: 0.0.0.0:8000"


def test_runner_refuses_non_loopback_bind_without_serving() -> None:
    """Non-loopback API_HOST fails configuration loading fast; no server
    can ever start bound outward, and nothing is served."""
    proc = _run_cli({"API_HOST": "0.0.0.0"}, "--print-bind")
    assert proc.returncode == 2
    assert "API_HOST" in proc.stderr
    assert proc.stdout.strip() == ""
    # The server module was never needed for a rejected configuration.
    assert "uvicorn" not in proc.stderr
