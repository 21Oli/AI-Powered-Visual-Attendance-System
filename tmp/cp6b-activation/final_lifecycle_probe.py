#!/usr/bin/env python3
"""CP6-Final employee-lifecycle probe (single pass, strict observation layer).

Scope: adopt the existing synthetic employee ``CP6B-SYN-20261127-01`` and run
B1 read -> B2 collection -> B3 rename -> B4 deactivate, plus authenticated
attendance read, unauthenticated/forged-Origin boundary probes and the session
teardown (logout once, replay).

Design rules enforced here:

* every request is sent exactly once: one fresh ``http.client`` connection per
  call, no retries at any layer, no keep-alive, no redirect following;
* the observation layer never converts an unexpected response into ``{}``:
  status, content type, byte length, JSON parse result, top-level type, keys,
  pagination fields and a sanitized view are captured for every response, and
  any contract violation stops the run before the next mutation;
* the session credential lives in this process's memory only (``_jar``), is
  never written to a file and never printed;
* teardown is guaranteed: a ``finally`` block logs out exactly once if a
  session was created, including on ``Stop`` and on unexpected exceptions;
* the login password is read from the repository ``.env``
  (``ATTENDANCE_APP_PASSWORD``) at runtime and is never printed or stored.

Output contains statuses, header names, byte counts, JSON shape, the synthetic
employee's own fields and durations. No cookie value, password or digest is
ever emitted.
"""

from __future__ import annotations

import http.client
import json
import sys
import time
from pathlib import Path

HOST = "127.0.0.1"
PORT = 3000
TRUSTED = f"http://localhost:{PORT}"
UNTRUSTED = "http://evil.example"
TIMEOUT = 60.0
COOKIE_NAME = "va_session"

EMPLOYEE_ID = "CP6B-SYN-20261127-01"
RENAMED = "CP6b Synthetic Test Employee (CP6-Final Verified)"
EMPLOYEE_FIELDS = {"employee_id", "full_name", "is_active", "created_at"}

AUTH = "/api/v1/auth"
EMPLOYEES = "/api/v1/backend/api/v1/employees"
ATTENDANCE = "/api/v1/backend/api/v1/attendance"

REPO_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = REPO_ROOT / ".env"
PASSWORD_KEY = "ATTENDANCE_APP_PASSWORD"

_jar: dict[str, str] = {}
_failures: list[str] = []
_observations: list[str] = []


class Stop(Exception):
    """A contract deviation; nothing further is sent except the teardown."""


# --------------------------------------------------------------------------
# observation layer
# --------------------------------------------------------------------------
def _decode(raw: bytes) -> tuple[bool, object]:
    if not raw:
        return False, None
    try:
        return True, json.loads(raw.decode("utf-8"))
    except Exception:
        return False, None


def _error_code(parsed: object) -> str | None:
    if isinstance(parsed, dict):
        error = parsed.get("error")
        if isinstance(error, dict) and isinstance(error.get("code"), str):
            return error["code"]
    return None


def _sanitize(parsed: object, *, fields: tuple[str, ...] = ()) -> dict:
    """Small, allow-listed projection; never the whole raw body."""
    if not isinstance(parsed, dict):
        return {"repr_type": type(parsed).__name__}
    view: dict[str, object] = {"keys": sorted(parsed.keys())}
    for field in fields:
        if field in parsed:
            view[field] = parsed[field]
    if "count" in parsed:
        view["count"] = parsed.get("count")
    if "limit" in parsed:
        view["limit"] = parsed.get("limit")
    if "next_after" in parsed:
        view["next_after"] = parsed.get("next_after")
    rows = parsed.get("employees")
    if isinstance(rows, list):
        view["employees_len"] = len(rows)
        view["employees_ids"] = [
            row.get("employee_id") if isinstance(row, dict) else "<non-object>"
            for row in rows
        ]
    events = parsed.get("events")
    if isinstance(events, list):
        view["events_len"] = len(events)
    code = _error_code(parsed)
    if code is not None:
        view["error_code"] = code
    return view


def request(
    name: str,
    method: str,
    path: str,
    *,
    body: dict | None = None,
    origin: str | None = TRUSTED,
    with_cookie: bool = True,
    fields: tuple[str, ...] = (),
) -> tuple[int, dict[str, str], bytes, object, bool]:
    headers = {"accept": "application/json"}
    if body is not None:
        headers["content-type"] = "application/json"
    if origin is not None:
        headers["origin"] = origin
    if with_cookie and COOKIE_NAME in _jar:
        headers["cookie"] = f"{COOKIE_NAME}={_jar[COOKIE_NAME]}"
    payload = None if body is None else json.dumps(body).encode("utf-8")

    started = time.monotonic()
    conn = http.client.HTTPConnection(HOST, PORT, timeout=TIMEOUT)
    try:
        conn.request(method, path, body=payload, headers=headers)
        response = conn.getresponse()
        raw = response.read()
        elapsed = (time.monotonic() - started) * 1000.0
        observed = dict(response.getheaders())
        status = response.status
    finally:
        conn.close()

    ok, parsed = _decode(raw)
    line = (
        f"OBS {name}: {method} {path} status={status} "
        f"ctype={observed.get('content-type')!r} bytes={len(raw)} "
        f"json={'ok' if ok else 'FAIL'} top={type(parsed).__name__} "
        f"ms={elapsed:.1f} view={json.dumps(_sanitize(parsed, fields=fields), default=str)}"
    )
    print(line)
    _observations.append(line)
    if not ok:
        raise Stop(f"{name}: response is not valid JSON ({len(raw)} bytes, status {status})")
    return status, observed, raw, parsed, ok


def require(condition: bool, message: str) -> None:
    print(f"    {'ok' if condition else 'MISMATCH'}: {message}")
    if not condition:
        _failures.append(message)
        raise Stop(message)


def expect(status: int, observed: int, name: str, *, code: str | None = None,
           parsed: object = None) -> None:
    observed_code = _error_code(parsed)
    ok = observed == status and (code is None or observed_code == code)
    suffix = f"/{code}" if code else ""
    print(f"    {'PASS' if ok else 'FAIL'} {name}: status={observed} expected={status}{suffix} "
          f"code={observed_code}")
    if not ok:
        _failures.append(f"{name}: {observed} (expected {status}{suffix})")
        raise Stop(f"{name} returned {observed} {observed_code}, expected {status}{suffix}")


def employee_shape(parsed: object) -> dict:
    if not isinstance(parsed, dict):
        raise Stop(f"employee body is {type(parsed).__name__}, expected object")
    return {
        "keys": sorted(parsed.keys()),
        "employee_id": parsed.get("employee_id"),
        "full_name": parsed.get("full_name"),
        "is_active": parsed.get("is_active"),
        "created_at": parsed.get("created_at"),
    }


def read_password() -> str:
    """Read the app password from .env without echoing or storing it."""
    if not ENV_FILE.is_file():
        print(f"REFUSED: {ENV_FILE.name} not found at {ENV_FILE.parent}")
        sys.exit(3)
    value = None
    for line in ENV_FILE.read_text(encoding="utf-8", errors="replace").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, _, rest = stripped.partition("=")
        if key.strip() == PASSWORD_KEY:
            value = rest.strip().strip('"').strip("'")
            break
    if not value:
        print(f"REFUSED: {PASSWORD_KEY} is absent or empty in .env")
        sys.exit(3)
    print(f"credential_source=.env key={PASSWORD_KEY} value_printed=False")
    return value


def store_cookie(headers: dict[str, str]) -> bool:
    for key, raw in headers.items():
        if key.lower() != "set-cookie":
            continue
        head = raw.split(";", 1)[0]
        name, _, value = head.partition("=")
        if name.strip() == COOKIE_NAME and value.strip():
            _jar[COOKIE_NAME] = value.strip().strip('"')
    return COOKIE_NAME in _jar


# --------------------------------------------------------------------------
# lifecycle
# --------------------------------------------------------------------------
def run() -> int:
    password = read_password()

    # -- authentication ----------------------------------------------------
    print("== authentication ==")
    status, headers, _raw, parsed, _ = request(
        "login", "POST", f"{AUTH}/login",
        body={"username": "admin", "password": password}, origin=TRUSTED, with_cookie=False,
        fields=("user_id", "username", "role", "is_active"),
    )
    del password
    has_cookie = store_cookie(headers)
    set_cookie_names = sorted(
        {attr.split("=", 1)[0].strip() for k, v in headers.items()
         if k.lower() == "set-cookie" for attr in v.split(";")[1:] if attr.strip()}
    )
    print(f"    set_cookie_attributes={set_cookie_names}")
    expect(200, status, "login", parsed=parsed)
    require(has_cookie, f"{COOKIE_NAME} issued (value not printed, memory only)")
    if not has_cookie:
        return 3

    print("== M1 authenticated identity ==")
    status, _h, _r, parsed, _ = request(
        "me", "GET", f"{AUTH}/me", fields=("user_id", "username", "role", "is_active"),
    )
    expect(200, status, "me", parsed=parsed)
    require(sorted(parsed.keys()) == ["is_active", "role", "user_id", "username"],
            f"/auth/me exposes exactly the four documented fields {sorted(parsed.keys())}")
    require(parsed.get("role") == "Admin", f"role serialized as {parsed.get('role')!r}")
    require(parsed.get("is_active") is True, "account is_active true")

    # -- boundary probes (no credential; read-only or refused) --------------
    print("== A1 unauthenticated boundaries (no cookie sent) ==")
    for label, path in (
        ("employees list", f"{EMPLOYEES}?limit=100"),
        ("attendance read", ATTENDANCE),
        ("me", f"{AUTH}/me"),
    ):
        status, _h, _r, parsed, _ = request(
            f"anon {label}", "GET", path, origin=None, with_cookie=False,
        )
        expect(401, status, f"anon {label}", code="AUTHENTICATION_REQUIRED", parsed=parsed)

    print("== A2 forged-Origin mutation attempt (no cookie, empty body) ==")
    status, _h, _r, parsed, _ = request(
        "forged-origin create", "POST", EMPLOYEES, body={}, origin=UNTRUSTED, with_cookie=False,
    )
    observed_code = _error_code(parsed)
    denied = status in (401, 403) and observed_code in ("ORIGIN_NOT_ALLOWED", "AUTHENTICATION_REQUIRED")
    print(f"    {'PASS' if denied else 'FAIL'} denied before any handler: status={status} code={observed_code}")
    if not denied:
        _failures.append(f"forged-origin create: {status} {observed_code}")
        raise Stop("forged-Origin request was not denied")

    # -- B1 individual read ------------------------------------------------
    print("== B1 employee read (existing synthetic employee) ==")
    status, _h, _r, parsed, _ = request(
        "B1 read", "GET", f"{EMPLOYEES}/{EMPLOYEE_ID}",
        fields=("employee_id", "full_name", "is_active", "created_at"),
    )
    expect(200, status, "B1 read", parsed=parsed)
    before = employee_shape(parsed)
    require(before["keys"] == sorted(EMPLOYEE_FIELDS), f"exactly the four fields {before['keys']}")
    require(before["employee_id"] == EMPLOYEE_ID, f"employee_id {before['employee_id']}")
    require(before["is_active"] is True, "is_active true before lifecycle")
    require(bool(before["created_at"]), f"created_at {before['created_at']}")
    created_at = before["created_at"]
    name_before = before["full_name"]
    print(f"    pre_state full_name={name_before!r}")

    # -- B2 collection -----------------------------------------------------
    print("== B2 employee collection ==")
    status, _h, _r, parsed, _ = request(
        "B2 list", "GET", f"{EMPLOYEES}?limit=100",
        fields=("employee_id", "full_name", "is_active", "created_at"),
    )
    expect(200, status, "B2 list", parsed=parsed)
    require(isinstance(parsed, dict), "collection body is a JSON object")
    require(sorted(parsed.keys()) == ["count", "employees", "limit", "next_after"],
            f"collection keys exactly {{count, employees, limit, next_after}} -> {sorted(parsed.keys())}")
    rows = parsed.get("employees")
    require(isinstance(rows, list), "employees is a JSON array")
    require(parsed.get("count") == len(rows), f"count {parsed.get('count')} equals employees length {len(rows)}")
    require(parsed.get("limit") == 100, f"limit echoed as {parsed.get('limit')}")
    require(parsed.get("next_after") is None, f"next_after {parsed.get('next_after')!r} (single page)")
    ids = [row.get("employee_id") if isinstance(row, dict) else None for row in rows]
    require(ids.count(EMPLOYEE_ID) == 1, f"synthetic employee appears exactly once in {ids}")
    require(len(ids) == 1, f"collection holds exactly one employee {ids}")
    row0 = employee_shape(rows[0])
    require(row0 == before, "collection row matches the individual read field-for-field")

    # -- B3 rename ---------------------------------------------------------
    print("== B3 employee update (full_name only) ==")
    status, _h, _r, parsed, _ = request(
        "B3 patch", "PATCH", f"{EMPLOYEES}/{EMPLOYEE_ID}", body={"full_name": RENAMED},
    )
    expect(200, status, "B3 patch", parsed=parsed)
    renamed = employee_shape(parsed)
    require(renamed["full_name"] == RENAMED, f"full_name now {renamed['full_name']!r}")
    require(renamed["employee_id"] == EMPLOYEE_ID, "employee_id preserved")
    require(renamed["created_at"] == created_at, "created_at preserved (immutable)")
    require(renamed["is_active"] is True, "is_active unchanged by rename")

    status, _h, _r, parsed, _ = request(
        "B3 read back", "GET", f"{EMPLOYEES}/{EMPLOYEE_ID}",
    )
    expect(200, status, "B3 read back", parsed=parsed)
    require(employee_shape(parsed) == renamed, "individual read matches the PATCH response")

    status, _h, _r, parsed, _ = request("B3 list back", "GET", f"{EMPLOYEES}?limit=100")
    expect(200, status, "B3 list back", parsed=parsed)
    rows = parsed.get("employees")
    require(isinstance(rows, list) and len(rows) == 1, f"collection still one row ({len(rows) if isinstance(rows,list) else 'non-list'})")
    require(rows[0].get("full_name") == RENAMED, "collection reflects the renamed value")
    require(parsed.get("count") == 1, f"count {parsed.get('count')}")

    # -- B4 deactivate -----------------------------------------------------
    print("== B4 employee deactivation ==")
    status, _h, _r, parsed, _ = request(
        "B4 deactivate", "POST", f"{EMPLOYEES}/{EMPLOYEE_ID}/deactivate",
    )
    expect(200, status, "B4 deactivate", parsed=parsed)
    deactivated = employee_shape(parsed)
    require(deactivated["is_active"] is False, "is_active now false")
    require(deactivated["employee_id"] == EMPLOYEE_ID, "employee_id preserved")
    require(deactivated["full_name"] == RENAMED, "updated name preserved")
    require(deactivated["created_at"] == created_at, "created_at preserved")

    status, _h, _r, parsed, _ = request(
        "B4 read back", "GET", f"{EMPLOYEES}/{EMPLOYEE_ID}",
    )
    expect(200, status, "B4 read back", parsed=parsed)
    require(employee_shape(parsed) == deactivated, "individual read matches the deactivate response")

    status, _h, _r, parsed, _ = request("B4 list back", "GET", f"{EMPLOYEES}?limit=100")
    expect(200, status, "B4 list back", parsed=parsed)
    rows = parsed.get("employees")
    require(isinstance(rows, list) and len(rows) == 1,
            f"no duplicate employee created ({len(rows) if isinstance(rows,list) else 'non-list'} row)")
    require(rows[0].get("is_active") is False, "collection shows is_active false")
    require(rows[0].get("full_name") == RENAMED, "collection shows the updated name")

    # -- attendance boundary ----------------------------------------------
    print("== A3 attendance read boundary ==")
    status, _h, _r, parsed, _ = request("attendance", "GET", ATTENDANCE)
    expect(200, status, "attendance read", parsed=parsed)
    require(sorted(parsed.keys()) == ["count", "events", "incomplete_trailing_record"],
            f"attendance keys {sorted(parsed.keys())}")
    require(parsed.get("count") == 0, f"ledger count {parsed.get('count')}")
    require(parsed.get("events") == [], "events is an empty array")
    require(parsed.get("incomplete_trailing_record") is False,
            f"incomplete_trailing_record {parsed.get('incomplete_trailing_record')!r}")
    print("    checkout NOT attempted: no check-in route exists, so no open session can exist")
    return 0


def teardown() -> bool:
    """Logout exactly once, then replay the revoked cookie once."""
    if COOKIE_NAME not in _jar:
        print("== teardown ==")
        print("    no session created in this process; nothing to revoke")
        return False
    print("== teardown ==")
    status, _h, _r, parsed, _ = request("logout", "POST", f"{AUTH}/logout")
    expect(204, status, "logout", parsed=parsed)
    status, _h, _r, parsed, _ = request("replay after logout", "GET", f"{AUTH}/me")
    expect(401, status, "replay after logout", code="AUTHENTICATION_REQUIRED", parsed=parsed)
    return True


def main() -> int:
    code = 5
    try:
        code = run()
    except Stop as exc:
        print(f"STOP: {exc} -- no further requests will be sent except teardown")
        code = 4
    except Exception as exc:  # transport failure: never retried
        print(f"TRANSPORT FAILURE: {type(exc).__name__}: {exc} -- no retry")
        code = 6
    finally:
        try:
            teardown()
        except Stop as exc:
            print(f"TEARDOWN STOP: {exc}")
            code = max(code, 7)
        except Exception as exc:
            print(f"TEARDOWN FAILURE: {type(exc).__name__}: {exc} -- outcome UNCERTAIN, no retry")
            code = max(code, 8)
        finally:
            leaked = COOKIE_NAME in _jar and any(
                _jar[COOKIE_NAME] in line for line in _observations
            )
            print(f"credential_leaked_into_evidence={leaked}")
            _jar.clear()

    if _failures:
        print(f"FAILURES={len(_failures)}: {'; '.join(_failures)}")
        return code or 1
    print("ALL_CHECKS_PASSED" if code == 0 else f"INCOMPLETE exit={code}")
    return code


if __name__ == "__main__":
    sys.exit(main())
