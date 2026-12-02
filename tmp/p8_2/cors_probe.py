"""P8.2 in-process CORS response-header probe (evidence only).

Builds the real FastAPI app through its documented offline seams and invokes
its ASGI interface directly (no socket, no server, no extra dependency:
``starlette.testclient`` requires ``httpx2`` which is not installed). Records
every response header and fails if any ``access-control-*`` header appears or
if a guarded database connection function is invoked.

Scope: in-process application behaviour only. This proves nothing about a
reverse proxy, web server, TLS, or any deployment.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from src.api import API_PREFIX, create_app  # noqa: E402
from src.audit_service import AuditService  # noqa: E402
from src.audit_writer import AuditJournalWriter  # noqa: E402
from src.api_audit import AuditSubsystem  # noqa: E402
from src.api_auth import AuthenticatedPrincipal  # noqa: E402
from src.config import AppSettings  # noqa: E402
from src.user import Role  # noqa: E402
from tests.test_api_audit import (  # noqa: E402
    FakeAttendance,
    FakeEmployees,
    FakeLogin,
    FakeSessions,
)

DSN_KEYS = ("ATTENDANCE_DATABASE_URL", "ATTENDANCE_TEST_DATABASE_URL")
BANNED_MODULES = ("cv2", "mediapipe", "onnxruntime", "insightface")

connection_calls: list[str] = []


def _guard(name: str):
    def guarded(*_args, **_kwargs):
        connection_calls.append(name)
        raise AssertionError("database connection attempted")

    return guarded


async def _call(app, method: str, path: str, headers: dict[str, str], body: bytes):
    """Invoke the ASGI app once, in-process, and return (status, headers, body)."""
    raw_headers = [(k.lower().encode("latin-1"), v.encode("latin-1")) for k, v in headers.items()]
    scope = {
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": "2.3"},
        "http_version": "1.1",
        "method": method,
        "scheme": "http",
        "path": path,
        "raw_path": path.encode("ascii"),
        "query_string": b"",
        "root_path": "",
        "headers": raw_headers,
        "client": ("testclient", 50000),
        "server": ("testserver", 80),
    }
    sent = {"body": False}

    async def receive():
        if not sent["body"]:
            sent["body"] = True
            return {"type": "http.request", "body": body, "more_body": False}
        return {"type": "http.disconnect"}

    status_code = {"value": 0}
    response_headers: list[tuple[bytes, bytes]] = []
    chunks: list[bytes] = []

    async def send(message):
        if message["type"] == "http.response.start":
            status_code["value"] = int(message["status"])
            response_headers.extend(message.get("headers", []))
        elif message["type"] == "http.response.body":
            chunks.append(message.get("body", b""))

    await app(scope, receive, send)
    decoded = [(k.decode("latin-1"), v.decode("latin-1")) for k, v in response_headers]
    return status_code["value"], decoded, b"".join(chunks)


def main() -> int:
    for key in DSN_KEYS:
        assert key not in os.environ, f"{key} present in probe environment"

    import src.db as db_module

    db_module.open_connection = _guard("src.db.open_connection")
    guarded = ["src.db.open_connection"]
    try:
        import psycopg

        psycopg.connect = _guard("psycopg.connect")
        guarded.append("psycopg.connect")
    except Exception:  # pragma: no cover - driver may be absent
        pass

    tmpdir = Path(tempfile.mkdtemp(prefix="p8_2_cors_"))
    assert tmpdir.resolve().is_relative_to(Path(tempfile.gettempdir()).resolve())
    data_dir = tmpdir / "data"
    journal = tmpdir / "audit" / "audit.jsonl"

    settings = AppSettings(
        app_env="testing",
        data_dir=data_dir,
        login_trusted_origins=("http://testserver",),
    )
    assert settings.data_dir.resolve().is_relative_to(tmpdir.resolve())

    def subsystem() -> AuditSubsystem:
        return AuditSubsystem(builder=lambda: AuditService(AuditJournalWriter(journal)))

    operator = AuthenticatedPrincipal(
        user_id="SYN-PROBE",
        username="syn-probe",
        role=Role.OPERATOR,
        is_active=True,
    )

    app_anonymous = create_app(
        settings,
        employee_service=FakeEmployees(),
        attendance_service=FakeAttendance(),
        login_service=FakeLogin(),
        session_service=FakeSessions(),
        audit_subsystem=subsystem(),
    )
    app_operator = create_app(
        settings,
        employee_service=FakeEmployees(),
        attendance_service=FakeAttendance(),
        login_service=FakeLogin(),
        session_service=FakeSessions(),
        audit_subsystem=subsystem(),
        principal_resolver=lambda _request: operator,
    )

    body = json.dumps(
        {"employee_id": "SYN-PROBE", "full_name": "Synthetic Probe"}
    ).encode("utf-8")

    cases = [
        (
            "H1 health",
            app_anonymous,
            "GET",
            f"{API_PREFIX}/health",
            {},
            b"",
            {200},
        ),
        (
            "H2 unauthenticated",
            app_anonymous,
            "GET",
            f"{API_PREFIX}/employees",
            {},
            b"",
            {401},
        ),
        (
            "H3 permission denied",
            app_operator,
            "POST",
            f"{API_PREFIX}/employees",
            {"Origin": "http://testserver", "Content-Type": "application/json"},
            body,
            {403},
        ),
        (
            "H4 preflight",
            app_anonymous,
            "OPTIONS",
            f"{API_PREFIX}/health",
            {
                "Origin": "http://testserver",
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "content-type",
            },
            b"",
            {200, 204, 405},
        ),
    ]

    failures: list[str] = []
    report: list[dict[str, object]] = []
    h3_body = b""
    for name, app, method, path, headers, payload, expected in cases:
        status, response_headers, response_body = asyncio.run(
            _call(app, method, path, headers, payload)
        )
        lowered = {k.lower(): v for k, v in response_headers}
        seen_lower = sorted(lowered)
        duplicates = len(seen_lower) != len(response_headers)
        cors = {k: v for k, v in lowered.items() if k.startswith("access-control-")}
        report.append(
            {
                "case": name,
                "status": status,
                "headers": {k: v for k, v in sorted(response_headers)},
                "lowercased_header_names": seen_lower,
                "duplicate_case_insensitive_names": duplicates,
                "access_control_headers": cors,
            }
        )
        print(f"[{name}] status={status}")
        for key, value in sorted(response_headers):
            print(f"  {key}: {value}")
        if cors:
            failures.append(f"{name}: access-control header present: {sorted(cors)}")
        if status not in expected:
            failures.append(f"{name}: status {status} not in {sorted(expected)}")
        if name.startswith("H3"):
            h3_body = response_body

    try:
        code = json.loads(h3_body.decode("utf-8"))["error"]["code"]
    except Exception:
        code = None
    print(f"[H3 body code] {code}")
    if code != "PERMISSION_DENIED":
        failures.append(f"H3: expected PERMISSION_DENIED, got {code!r}")

    if connection_calls:
        failures.append(f"database connection attempted: {connection_calls}")

    leaked = [name for name in BANNED_MODULES if name in sys.modules]
    print(f"[banned modules loaded] {leaked}")

    created = sorted(str(p) for p in tmpdir.rglob("*"))
    inside_repo = [p for p in created if Path(p).resolve().is_relative_to(REPO_ROOT)]
    if inside_repo:
        failures.append(f"probe wrote inside repository: {inside_repo[:5]}")

    print(f"[tmpdir] {tmpdir}")
    print(f"[paths created] {len(created)}")
    print(f"[db guards] {guarded}")
    print(f"[db guard fired] {bool(connection_calls)}")
    print(f"[probe json] {json.dumps(report)}")

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        print("CORS PROBE FAILED")
        return 1

    print("CORS PROBE PASSED (in-process only)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
