"""CP6b-R2 Origin enforcement on cookie-authenticated business mutations.

The finding this suite pins: after CP6b-R made the employee/attendance
mutations reachable through the same-origin BFF with session-cookie
forwarding, those routes were authenticated by an ambient cookie and protected
only by ``SameSite=Lax``. ``Origin`` was validated on login/logout but not on
business mutations, so a request that carried the cookie from a hostile origin
reached the handler.

Policy under test (``src.api_login.require_trusted_origin_for_mutations_dependency``):

* session cookie **present** + exactly one trusted ``Origin`` -> the request
  proceeds to the handler (it is then the backend's normal business answer);
* session cookie present + missing / duplicated / ``null`` / malformed /
  untrusted ``Origin`` -> sanitized ``403 ORIGIN_NOT_ALLOWED`` and the
  business service is never called;
* no session cookie -> the existing ``401`` stays the answer (the guard does
  not pre-empt authentication, and no ambient credential means no CSRF);
* safe ``GET`` routes are never affected;
* an empty allowlist fails closed;
* the refusal leaks no origin value, session token, or internal detail.

Everything here is offline: pure ASGI through the real ``create_app``
composition, in-memory repositories, recording business services. No network,
no database, no container.
"""

from __future__ import annotations

import asyncio
import json
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from src.api import API_PREFIX, create_app
from src.api_login import ORIGIN_NOT_ALLOWED_CODE, ORIGIN_NOT_ALLOWED_MESSAGE
from src.api_service import CheckoutRejected
from src.config import SESSION_COOKIE, AppSettings
from src.employee_repository import EmployeeNotFound
from src.session_service import SessionService
from src.user import Role, User

NOW = datetime(2026, 1, 15, 9, 0, tzinfo=timezone.utc)
TRUSTED = "https://attendance.test.invalid"
UNTRUSTED = "https://evil.test"
_PASSWORD_HASH = "$argon2id$v=19$m=19456,t=2,p=1$c2FsdA$aGFzaA"

EMP = f"{API_PREFIX}/employees"
ATT = f"{API_PREFIX}/attendance"


# ---------------------------------------------------------------------------
# In-memory session composition (real SessionService, doubled repositories)
# ---------------------------------------------------------------------------


class MutableClock:
    def __init__(self, now: datetime = NOW) -> None:
        self.now = now

    def __call__(self) -> datetime:
        return self.now


class FakeUserRepository:
    def __init__(self, users: list[User]) -> None:
        self.users = {user.user_id: user for user in users}

    def get(self, user_id: str) -> User | None:
        return self.users.get(user_id)


class FakeSessionRepository:
    def __init__(self) -> None:
        self.rows: dict[str, object] = {}

    def insert(self, session):
        self.rows[session.session_token_hash] = session
        return session

    def find_by_token_hash(self, digest: str):
        return self.rows.get(digest)

    def touch(self, digest: str, *, last_seen_at: datetime, expires_at: datetime):
        updated = replace(
            self.rows[digest], last_seen_at=last_seen_at, expires_at=expires_at
        )
        self.rows[digest] = updated
        return updated

    def revoke(self, digest: str, *, revoked_at: datetime):
        row = self.rows[digest]
        updated = replace(row, revoked_at=row.revoked_at or revoked_at)
        self.rows[digest] = updated
        return updated

    def revoke_all_for_user(self, user_id: str, *, revoked_at: datetime) -> int:
        return 0


def _user(role: Role = Role.ADMIN) -> User:
    return User(
        user_id="user-1",
        username="ada",
        password_hash=_PASSWORD_HASH,
        role=role,
        is_active=True,
        created_at=NOW,
        updated_at=NOW,
    )


class RecordingEmployeeService:
    """Records every business call so a refusal can prove it never arrived."""

    def __init__(self) -> None:
        self.calls: list[tuple] = []

    def create(self, employee):
        self.calls.append(("create", employee.employee_id))
        return employee

    def list(self, *, after=None, limit=None):
        self.calls.append(("list", after, limit))
        return SimpleNamespace(employees=[], limit=20, next_after=None)

    def get(self, employee_id: str):
        self.calls.append(("get", employee_id))
        raise EmployeeNotFound("missing")

    def rename(self, employee_id: str, full_name: str):
        self.calls.append(("rename", employee_id, full_name))
        raise EmployeeNotFound("missing")

    def deactivate(self, employee_id: str):
        self.calls.append(("deactivate", employee_id))
        raise EmployeeNotFound("missing")


class RecordingAttendanceService:
    def __init__(self) -> None:
        self.calls: list[tuple] = []

    def list_events(self):
        self.calls.append(("list_events",))
        return [], False

    def checkin(self, employee_id: str, *, employee_lookup):
        self.calls.append(("checkin", employee_id))
        from src.api_service import CheckinRejected

        raise CheckinRejected("EMPLOYEE_NOT_FOUND")

    def checkout(self, employee_id: str, *, employee_lookup):
        self.calls.append(("checkout", employee_id))
        raise CheckoutRejected("EMPLOYEE_NOT_FOUND")


# ---------------------------------------------------------------------------
# ASGI driver (no server, no network)
# ---------------------------------------------------------------------------


async def _asgi_call(app, *, headers, method, path, body=b"", swallow=False):
    messages: list[dict] = []
    sent = {"done": False}

    async def receive() -> dict:
        if sent["done"]:
            return {"type": "http.disconnect"}
        sent["done"] = True
        return {"type": "http.request", "body": body, "more_body": False}

    async def send(message: dict) -> None:
        messages.append(message)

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
        "headers": [
            (key.lower().encode("latin-1"), value.encode("latin-1"))
            for key, value in headers
        ],
        "client": ("127.0.0.1", 51234),
        "server": ("127.0.0.1", 8000),
    }
    try:
        await app(scope, receive, send)
    except BaseException:  # noqa: BLE001 - Starlette re-raises after rendering
        if not swallow:
            raise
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
        "body": raw,
        "payload": json.loads(raw) if raw else None,
    }


def call(
    app,
    *,
    method: str,
    path: str,
    token: str | None = None,
    origin: str | None = None,
    extra_headers: list[tuple[str, str]] | None = None,
    body: object | None = None,
):
    headers: list[tuple[str, str]] = []
    if token is not None:
        headers.append(("cookie", f"{SESSION_COOKIE.name}={token}"))
    if origin is not None:
        headers.append(("origin", origin))
    if body is not None:
        headers.append(("content-type", "application/json"))
    headers.extend(extra_headers or [])
    raw = b"" if body is None else json.dumps(body).encode()
    return asyncio.run(
        _asgi_call(app, headers=headers, method=method, path=path, body=raw)
    )


def _app(*, trusted: tuple[str, ...] = (TRUSTED,)):
    employees = RecordingEmployeeService()
    attendance = RecordingAttendanceService()
    service = SessionService(
        users=FakeUserRepository([_user()]),  # type: ignore[arg-type]
        sessions=FakeSessionRepository(),  # type: ignore[arg-type]
        clock=MutableClock(),
    )
    app = create_app(
        settings=AppSettings(app_env="testing", login_trusted_origins=trusted),
        session_service=service,
        employee_service=employees,
        attendance_service=attendance,
    )
    return app, service, employees, attendance


CREATE_BODY = {"employee_id": "E1", "full_name": "A Name"}

#: Every cookie-authenticated mutation the same-origin BFF exposes.
MUTATIONS = [
    pytest.param(
        "POST", EMP, CREATE_BODY, id="POST /employees",
    ),
    pytest.param(
        "PATCH", f"{EMP}/E1", {"full_name": "New Name"}, id="PATCH /employees/{id}",
    ),
    pytest.param(
        "POST", f"{EMP}/E1/deactivate", None, id="POST /employees/{id}/deactivate",
    ),
    pytest.param(
        "POST", f"{ATT}/E1/check-in", None, id="POST /attendance/{id}/check-in",
    ),
    pytest.param(
        "POST", f"{ATT}/E1/checkout", None, id="POST /attendance/{id}/checkout",
    ),
]

#: Safe routes: never guarded, whatever the Origin says.
READS = [
    pytest.param("GET", EMP, id="GET /employees"),
    pytest.param("GET", f"{EMP}/E1", id="GET /employees/{id}"),
    pytest.param("GET", ATT, id="GET /attendance"),
]


# ---------------------------------------------------------------------------
# Positive: a trusted origin reaches the handler
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("method,path,body", MUTATIONS)
def test_trusted_origin_reaches_the_handler(method, path, body) -> None:
    """With the cookie and the trusted Origin, the business logic runs."""
    app, service, employees, attendance = _app()
    token = service.issue_session("user-1").token

    response = call(app, method=method, path=path, token=token, origin=TRUSTED, body=body)

    assert response["status"] != 403
    assert employees.calls or attendance.calls
    # The identity came from the session, never from a header or the body.
    assert response["status"] in {200, 201, 404, 409, 422}


def test_trusted_origin_is_accepted_canonically() -> None:
    """A canonical-equivalent spelling (case/default port) is the same origin."""
    app, service, employees, _ = _app()
    token = service.issue_session("user-1").token

    response = call(
        app,
        method="POST",
        path=EMP,
        token=token,
        origin="HTTPS://Attendance.Test.Invalid:443",
        body=CREATE_BODY,
    )

    assert response["status"] == 201
    assert employees.calls[0][0] == "create"


def test_trailing_slash_is_the_same_origin() -> None:
    """``https://host/`` canonicalises to ``https://host``: same origin, not a bypass."""
    app, service, employees, _ = _app()
    token = service.issue_session("user-1").token

    response = call(
        app,
        method="POST",
        path=EMP,
        token=token,
        origin=f"{TRUSTED}/",
        body=CREATE_BODY,
    )

    assert response["status"] == 201
    assert employees.calls[0][0] == "create"


# ---------------------------------------------------------------------------
# Negative: every unusable Origin is refused before any business work
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("method,path,body", MUTATIONS)
def test_untrusted_origin_is_refused(method, path, body) -> None:
    app, service, employees, attendance = _app()
    token = service.issue_session("user-1").token

    response = call(app, method=method, path=path, token=token, origin=UNTRUSTED, body=body)

    assert response["status"] == 403
    assert response["payload"]["error"]["code"] == ORIGIN_NOT_ALLOWED_CODE
    assert response["payload"]["error"]["message"] == ORIGIN_NOT_ALLOWED_MESSAGE
    assert employees.calls == []
    assert attendance.calls == []


@pytest.mark.parametrize("method,path,body", MUTATIONS)
def test_missing_origin_is_refused(method, path, body) -> None:
    app, service, employees, attendance = _app()
    token = service.issue_session("user-1").token

    response = call(app, method=method, path=path, token=token, body=body)

    assert response["status"] == 403
    assert response["payload"]["error"]["code"] == ORIGIN_NOT_ALLOWED_CODE
    assert employees.calls == []
    assert attendance.calls == []


@pytest.mark.parametrize(
    "origin",
    [
        "null",
        "",
        "   ",
        "https://attendance.test.invalid/login",
        "https://attendance.test.invalid?x=1",
        "ftp://attendance.test.invalid",
        "https://user:pass@attendance.test.invalid",
        "https://attendance.test.invalid.evil.test",
        "https://attendance.test.invalid:8443",
        "not-an-origin",
    ],
)
def test_malformed_or_lookalike_origin_is_refused(origin: str) -> None:
    app, service, employees, _ = _app()
    token = service.issue_session("user-1").token

    response = call(
        app, method="POST", path=EMP, token=token, origin=origin, body=CREATE_BODY
    )

    assert response["status"] == 403
    assert response["payload"]["error"]["code"] == ORIGIN_NOT_ALLOWED_CODE
    assert employees.calls == []


@pytest.mark.parametrize("method,path,body", MUTATIONS)
def test_duplicate_origin_headers_are_refused(method, path, body) -> None:
    """A proxy that appends rather than replaces must not become 'first wins'."""
    app, service, employees, _ = _app()
    token = service.issue_session("user-1").token

    response = call(
        app,
        method=method,
        path=path,
        token=token,
        extra_headers=[("origin", TRUSTED), ("origin", UNTRUSTED)],
        body=body,
    )

    assert response["status"] == 403
    assert employees.calls == []


def test_referer_is_not_an_origin_fallback() -> None:
    """Only ``Origin`` counts; a plausible ``Referer`` alone changes nothing."""
    app, service, employees, _ = _app()
    token = service.issue_session("user-1").token

    response = call(
        app,
        method="POST",
        path=EMP,
        token=token,
        extra_headers=[("referer", f"{TRUSTED}/employees")],
        body=CREATE_BODY,
    )

    assert response["status"] == 403
    assert employees.calls == []


def test_empty_allowlist_fails_closed() -> None:
    """No configured origin means no business mutation is accepted."""
    app, service, employees, _ = _app(trusted=())
    token = service.issue_session("user-1").token

    response = call(
        app, method="POST", path=EMP, token=token, origin=TRUSTED, body=CREATE_BODY
    )

    assert response["status"] == 403
    assert employees.calls == []


# ---------------------------------------------------------------------------
# Authentication still comes first, and reads are never affected
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("method,path,body", MUTATIONS)
def test_no_cookie_still_answers_401_not_403(method, path, body) -> None:
    """The guard never pre-empts authentication: no cookie is a plain 401."""
    app, _, employees, _ = _app()

    response = call(app, method=method, path=path, origin=UNTRUSTED, body=body)

    assert response["status"] == 401
    assert response["payload"]["error"]["code"] == "AUTHENTICATION_REQUIRED"
    assert employees.calls == []


def test_invalid_session_with_untrusted_origin_answers_401() -> None:
    """An unusable session is reported as 401 even with a hostile Origin."""
    app, _, employees, _ = _app()

    response = call(
        app,
        method="POST",
        path=EMP,
        token="not-a-real-session",
        origin=UNTRUSTED,
        body=CREATE_BODY,
    )

    assert response["status"] == 401
    assert employees.calls == []


@pytest.mark.parametrize("method,path", READS)
def test_read_routes_ignore_origin(method, path) -> None:
    """Safe GETs keep working with an untrusted or absent Origin."""
    app, service, employees, attendance = _app()
    token = service.issue_session("user-1").token

    for origin in (None, UNTRUSTED):
        response = call(app, method=method, path=path, token=token, origin=origin)
        # The recording employee service answers 404 for a by-id read; the point
        # is that the Origin guard never refuses a safe read.
        assert response["status"] in {200, 404}, (path, origin)
        assert response["status"] != 403

    assert employees.calls or attendance.calls


def test_health_is_unaffected() -> None:
    app, _, _, _ = _app()
    response = call(app, method="GET", path=f"{API_PREFIX}/health")
    assert response["status"] == 200


def test_non_browser_caller_without_cookie_is_not_origin_blocked() -> None:
    """A cookie-less caller is decided by authentication, not by Origin.

    Documented limitation: such a caller must still authenticate; it can never
    act on a browser session it does not hold, so it is not a CSRF vector.
    """
    app, _, employees, _ = _app()

    response = call(app, method="POST", path=EMP, body=CREATE_BODY)

    assert response["status"] == 401
    assert employees.calls == []


# ---------------------------------------------------------------------------
# Refusals are sanitized
# ---------------------------------------------------------------------------


def test_refusal_leaks_no_origin_token_or_internal_detail() -> None:
    app, service, _, _ = _app()
    token = service.issue_session("user-1").token

    response = call(
        app, method="POST", path=EMP, token=token, origin=UNTRUSTED, body=CREATE_BODY
    )

    text = response["body"].decode("latin-1")
    assert response["payload"] == {
        "error": {
            "code": ORIGIN_NOT_ALLOWED_CODE,
            "message": ORIGIN_NOT_ALLOWED_MESSAGE,
        }
    }
    assert UNTRUSTED not in text
    assert TRUSTED not in text
    assert token not in text
    assert "attendance.test" not in text
    for key, value in response["headers"]:
        assert token not in value
        assert UNTRUSTED not in value


def test_refusal_carries_a_request_id_and_no_cookie() -> None:
    app, service, _, _ = _app()
    token = service.issue_session("user-1").token

    response = call(
        app, method="POST", path=EMP, token=token, origin=UNTRUSTED, body=CREATE_BODY
    )

    names = [key for key, _ in response["headers"]]
    assert "x-request-id" in names
    assert "set-cookie" not in names
    assert "access-control-allow-origin" not in names


def test_origin_refusal_is_not_written_to_the_audit_journal() -> None:
    """A refused mutation must not create an audit intent (nothing applied)."""
    app, service, _, _ = _app()
    token = service.issue_session("user-1").token

    call(app, method="POST", path=EMP, token=token, origin=UNTRUSTED, body=CREATE_BODY)

    subsystem = app.state.audit_subsystem
    assert subsystem is None or getattr(subsystem, "records", []) == []
