"""Offline CP6a-H tests: sanitized authentication request and login stage timing.

Everything runs in-process: no database, socket or real server. Timing assertions
use injected clocks and log collectors, so nothing depends on real elapsed time or
machine performance — only that the reported fields exist, are sanitized, and are
reported for the intended requests.
"""

from __future__ import annotations

import asyncio
import json
import time
import types

import pytest

import src.api as api_module
import src.api_login as login_module
import src.api_timing as timing_module
from src.api import create_app
from src.api_auth import AuthenticationRequired
from src.api_login import (
    STAGE_AUDIT_APPEND,
    STAGE_PASSWORD_VERIFY,
    STAGE_SESSION_ISSUE,
    STAGE_USERNAME_LOOKUP,
)
from src.api_request_context import RequestIDMiddleware
from src.api_timing import AuthRequestTimingMiddleware, StageTimings
from src.config import AppSettings
from src.session_token import generate_session_token
from src.user import Role

TEST_ORIGIN = "https://attendance.test.invalid"
LOGIN_PATH = "/api/v1/auth/login"
_PASSWORD = "hunter2-do-not-log"


# ---------------------------------------------------------------------------
# Test doubles
# ---------------------------------------------------------------------------


class _Clock:
    """A monotonic-clock stand-in that yields scripted values in order."""

    def __init__(self, *values: float) -> None:
        self._values = list(values)

    def __call__(self) -> float:
        return self._values.pop(0)


class _Log:
    """Collects rendered log lines (no real handlers, no file output)."""

    def __init__(self) -> None:
        self.lines: list[str] = []

    def _record(self, message: str, args: tuple) -> None:
        self.lines.append(message % args if args else message)

    def debug(self, message: str, *args) -> None:
        self._record(message, args)

    def info(self, message: str, *args) -> None:
        self._record(message, args)

    def warning(self, message: str, *args) -> None:
        self._record(message, args)

    def error(self, message: str, *args) -> None:
        self._record(message, args)


class _StubLoginService:
    """A LoginService stand-in that records the timing sink it receives."""

    def __init__(self, failure: BaseException | None = None) -> None:
        self.failure = failure
        self.calls: list[dict] = []
        self.tokens: list[str] = []

    def authenticate(self, username, password, *, timings=None):
        self.calls.append({"username": username, "timings": timings})
        assert timings is not None, "the route must pass a timing sink"
        with timings.track(STAGE_USERNAME_LOOKUP):
            pass
        with timings.track(STAGE_PASSWORD_VERIFY):
            pass
        if self.failure is not None:
            raise self.failure
        with timings.track(STAGE_SESSION_ISSUE):
            pass
        principal = types.SimpleNamespace(
            user_id="user-1",
            username="ada",
            role=next(iter(Role)),
            is_active=True,
        )
        token = generate_session_token()
        self.tokens.append(token)
        return types.SimpleNamespace(principal=principal, token=token)


def _settings() -> AppSettings:
    return AppSettings(
        app_env="testing", login_trusted_origins=(TEST_ORIGIN,)
    )


def _scope(
    *,
    path: str = LOGIN_PATH,
    method: str = "POST",
    query_string: bytes = b"username=ada&password=hunter2",
    headers: tuple[tuple[str, str], ...] = (
        ("content-type", "application/json"),
        ("origin", TEST_ORIGIN),
        ("cookie", "va_session=session-token-value"),
    ),
) -> dict:
    return {
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": "2.3"},
        "http_version": "1.1",
        "method": method,
        "scheme": "http",
        "path": path,
        "raw_path": path.encode("ascii"),
        "query_string": query_string,
        "root_path": "",
        "headers": [
            (key.lower().encode("latin-1"), value.encode("latin-1"))
            for key, value in headers
        ],
        "client": ("127.0.0.1", 51234),
        "server": ("127.0.0.1", 8000),
    }


def _drive(app, scope: dict) -> list[dict]:
    """Run one request through ``app``; return the messages it sent."""
    messages: list[dict] = []
    state = {"done": False}

    async def receive() -> dict:
        if state["done"]:
            return {"type": "http.disconnect"}
        state["done"] = True
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message: dict) -> None:
        messages.append(message)

    asyncio.run(app(scope, receive, send))
    return messages


def _inner_app(
    *,
    status: int = 200,
    template: str | None = LOGIN_PATH,
    failure: BaseException | None = None,
):
    """A minimal ASGI app that publishes a route template like Starlette."""

    async def app(scope, receive, send) -> None:
        if template is not None:
            scope["route"] = types.SimpleNamespace(path=template)
        if failure is not None:
            raise failure
        await send({"type": "http.response.start", "status": status, "headers": []})
        await send({"type": "http.response.body", "body": b'{"ok":true}'})

    return app


def _timed(app, *, route_templates=(LOGIN_PATH,)) -> AuthRequestTimingMiddleware:
    return AuthRequestTimingMiddleware(app, route_templates=route_templates)


def _startup_lines(log: _Log) -> list[str]:
    return [line for line in log.lines if line.startswith("auth request completed")]


# ---------------------------------------------------------------------------
# StageTimings: monotonic measurement, accumulation, fixed names
# ---------------------------------------------------------------------------


def test_elapsed_time_uses_a_monotonic_clock() -> None:
    assert timing_module._monotonic is time.perf_counter


def test_stage_timings_measure_a_stage_and_the_total() -> None:
    timings = StageTimings(clock=_Clock(100.0, 100.25, 100.30, 101.0))

    with timings.track(STAGE_USERNAME_LOOKUP):
        pass

    assert timings.milliseconds() == {STAGE_USERNAME_LOOKUP: pytest.approx(50.0)}
    assert timings.total_seconds() == pytest.approx(1.0)


def test_repeating_a_stage_accumulates() -> None:
    timings = StageTimings(clock=_Clock(0.0, 0.0, 1.0, 10.0, 10.5))

    with timings.track(STAGE_PASSWORD_VERIFY):
        pass
    with timings.track(STAGE_PASSWORD_VERIFY):
        pass

    assert timings.milliseconds()[STAGE_PASSWORD_VERIFY] == pytest.approx(1500.0)


def test_formatted_reports_only_the_fixed_stage_names() -> None:
    timings = StageTimings(clock=_Clock(0.0, 0.0, 0.002))

    with timings.track(STAGE_SESSION_ISSUE):
        pass

    assert timings.formatted() == f"{STAGE_SESSION_ISSUE}=2.0"


def test_a_stage_is_recorded_even_when_the_block_raises() -> None:
    timings = StageTimings(clock=_Clock(0.0, 0.0, 0.005))

    with pytest.raises(RuntimeError):
        with timings.track(STAGE_AUDIT_APPEND):
            raise RuntimeError("boom")

    assert STAGE_AUDIT_APPEND in timings.milliseconds()


# ---------------------------------------------------------------------------
# Request timing middleware
# ---------------------------------------------------------------------------


def test_an_auth_route_emits_one_sanitized_line(monkeypatch) -> None:
    log = _Log()
    monkeypatch.setattr(timing_module, "_logger", log)

    _drive(
        _timed(_inner_app(status=200)),
        _scope(),
    )

    lines = _startup_lines(log)
    assert len(lines) == 1
    line = lines[0]
    assert "method=POST" in line
    assert f"route={LOGIN_PATH}" in line
    assert "status=200" in line
    assert "outcome=success" in line
    assert "duration_ms=" in line

    # Nothing from the request can reach the line.
    for fragment in (
        "username=ada",
        "hunter2",
        "password",
        "va_session",
        "session-token-value",
        "?",
        "origin=",
        "cookie=",
    ):
        assert fragment not in line


@pytest.mark.parametrize(
    "template",
    ["/api/v1/employees", "/api/v1/attendance", "/api/v1/health"],
)
def test_non_auth_routes_are_not_reported(monkeypatch, template: str) -> None:
    log = _Log()
    monkeypatch.setattr(timing_module, "_logger", log)

    _drive(
        _timed(_inner_app(status=200, template=template)),
        _scope(path=template, method="GET"),
    )

    assert _startup_lines(log) == []


def test_an_unrouted_request_is_not_reported(monkeypatch) -> None:
    log = _Log()
    monkeypatch.setattr(timing_module, "_logger", log)

    _drive(
        _timed(_inner_app(status=404, template=None)),
        _scope(path="/api/v1/does-not-exist", method="GET"),
    )

    assert _startup_lines(log) == []


@pytest.mark.parametrize(
    ("status", "outcome"),
    [
        (200, "success"),
        (204, "success"),
        (401, "denied"),
        (403, "denied"),
        (429, "throttled"),
        (500, "error"),
        (503, "error"),
    ],
)
def test_status_and_outcome_are_reported(
    monkeypatch, status: int, outcome: str
) -> None:
    log = _Log()
    monkeypatch.setattr(timing_module, "_logger", log)

    _drive(_timed(_inner_app(status=status)), _scope())

    line = _startup_lines(log)[0]
    assert f"status={status}" in line
    assert f"outcome={outcome}" in line


def test_an_unhandled_failure_is_reported_as_500_and_propagates(monkeypatch) -> None:
    log = _Log()
    monkeypatch.setattr(timing_module, "_logger", log)
    failure = RuntimeError("boom")

    with pytest.raises(RuntimeError) as excinfo:
        _drive(_timed(_inner_app(failure=failure)), _scope())

    assert excinfo.value is failure
    line = _startup_lines(log)[0]
    assert "status=500" in line
    assert "outcome=error" in line


def test_the_middleware_does_not_change_the_response(monkeypatch) -> None:
    log = _Log()
    monkeypatch.setattr(timing_module, "_logger", log)

    timed = _drive(_timed(_inner_app(status=201)), _scope())
    untimed = _drive(_inner_app(status=201), _scope())

    assert timed == untimed


def test_non_http_scopes_pass_through(monkeypatch) -> None:
    log = _Log()
    monkeypatch.setattr(timing_module, "_logger", log)
    seen: list[str] = []

    async def lifespan_app(scope, receive, send) -> None:
        seen.append(scope["type"])

    asyncio.run(
        _timed(lifespan_app)({"type": "lifespan"}, None, None)  # type: ignore[arg-type]
    )

    assert seen == ["lifespan"]
    assert log.lines == []


# ---------------------------------------------------------------------------
# Wiring: the middleware is installed for exactly the authentication routes
# ---------------------------------------------------------------------------


def test_the_app_installs_the_auth_timing_middleware() -> None:
    app = create_app(settings=_settings())
    classes = [middleware.cls for middleware in app.user_middleware]

    assert AuthRequestTimingMiddleware in classes
    assert RequestIDMiddleware in classes
    # The request-ID middleware stays outermost so every timing line is already
    # correlated with a server-generated request ID.
    assert classes.index(RequestIDMiddleware) < classes.index(
        AuthRequestTimingMiddleware
    )
    timing = next(
        middleware
        for middleware in app.user_middleware
        if middleware.cls is AuthRequestTimingMiddleware
    )
    assert timing.kwargs["route_templates"] == (
        login_module.LOGIN_PATH,
        "/api/v1/auth/logout",
        "/api/v1/auth/me",
    )


# ---------------------------------------------------------------------------
# Login stage line
# ---------------------------------------------------------------------------


def _login_call(app) -> dict:
    body = json.dumps({"username": "ada", "password": _PASSWORD}).encode()
    messages: list[dict] = []
    state = {"done": False}

    async def receive() -> dict:
        if state["done"]:
            return {"type": "http.disconnect"}
        state["done"] = True
        return {"type": "http.request", "body": body, "more_body": False}

    async def send(message: dict) -> None:
        messages.append(message)

    scope = _scope()
    asyncio.run(app(scope, receive, send))
    start = next(m for m in messages if m["type"] == "http.response.start")
    raw = b"".join(
        m.get("body", b"") for m in messages if m["type"] == "http.response.body"
    )
    return {
        "status": start["status"],
        "headers": [
            (key.decode("latin-1").lower(), value.decode("latin-1"))
            for key, value in start["headers"]
        ],
        "payload": json.loads(raw),
    }


def _stage_lines(log: _Log) -> list[str]:
    return [line for line in log.lines if line.startswith("login stages")]


def test_a_successful_login_emits_one_sanitized_stage_line(monkeypatch) -> None:
    log = _Log()
    monkeypatch.setattr(timing_module, "_logger", log)
    service = _StubLoginService()

    response = _login_call(create_app(settings=_settings(), login_service=service))

    assert response["status"] == 200
    # Instrumentation changed nothing client-visible.
    assert response["payload"]["user"]["username"] == "ada"
    assert any(name == "set-cookie" for name, _ in response["headers"])

    lines = _stage_lines(log)
    assert len(lines) == 1
    line = lines[0]
    assert "outcome=success" in line
    assert "status=200" in line
    assert "total_ms=" in line
    for stage in (
        STAGE_USERNAME_LOOKUP,
        STAGE_PASSWORD_VERIFY,
        STAGE_SESSION_ISSUE,
        STAGE_AUDIT_APPEND,
    ):
        assert stage in line

    assert service.tokens, "the success path issued a token"
    for fragment in (
        "ada",
        _PASSWORD,
        "session-token-value",
        service.tokens[0],
        "va_session",
        "user-1",
        "origin",
        "cookie",
    ):
        assert fragment not in line


def test_a_failed_login_reports_the_rendered_status_and_no_identity(
    monkeypatch,
) -> None:
    log = _Log()
    monkeypatch.setattr(timing_module, "_logger", log)
    service = _StubLoginService(failure=AuthenticationRequired())

    response = _login_call(create_app(settings=_settings(), login_service=service))

    assert response["status"] == 401
    line = _stage_lines(log)[0]
    assert "outcome=denied" in line
    assert "status=401" in line
    for fragment in ("ada", _PASSWORD, "session-token-value", "user-1"):
        assert fragment not in line


def test_the_route_passes_a_timing_sink_and_stage_names_are_constants() -> None:
    service = _StubLoginService()

    _login_call(create_app(settings=_settings(), login_service=service))

    timings = service.calls[0]["timings"]
    assert isinstance(timings, StageTimings)
    assert set(timing_module.__all__) == {
        "AuthRequestTimingMiddleware",
        "StageTimings",
        "log_login_stages",
    }
    assert {
        STAGE_USERNAME_LOOKUP,
        STAGE_PASSWORD_VERIFY,
        STAGE_SESSION_ISSUE,
        STAGE_AUDIT_APPEND,
    } <= {
        value
        for name, value in vars(login_module).items()
        if name.startswith("STAGE_")
    }
