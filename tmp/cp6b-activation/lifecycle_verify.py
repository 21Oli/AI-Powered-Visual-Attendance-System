#!/usr/bin/env python3
"""CP6b employee-lifecycle verification through the BFF (single pass).

Sequence, each request sent exactly once (no retries, no keep-alive):

  B1 create the synthetic employee           -> 201
  B2 read it back + list the collection      -> 200, exactly one row
  B3 rename it (full_name only)              -> 200
     immutable-field probe (is_active in PATCH) -> 422, value unchanged
  B4 deactivate it, then read + list         -> 200, is_active false
  B5 attendance journal read                 -> 200, count 0
     (no check-in route exists, so no synthetic attendance event is created
      and no check-out is attempted -- see the report)
  B6 unauthenticated read                    -> 401
     forged-Origin create                    -> 403 ORIGIN_NOT_ALLOWED
  session teardown                           -> 204, replay 401

Any deviation stops the script before the next mutation, so a single request is
never followed by a blind retry. Output is sanitized: statuses, error codes,
durations, field names and the synthetic identifier only. The password, session
token, cookie value and response headers are never printed.
"""

from __future__ import annotations

import getpass
import http.client
import json
import sys
import time

HOST = "localhost"
PORT = 3000
TRUSTED = f"http://{HOST}:{PORT}"
UNTRUSTED = "http://evil.example"
TIMEOUT = 60.0
COOKIE_NAME = "va_session"
BFF_TIMEOUT_MS = 8_000.0

EMPLOYEE_ID = "CP6B-SYN-20261127-01"
FULL_NAME = "CP6b Synthetic Test Employee"
RENAMED = "CP6b Synthetic Test Employee Renamed"
EMPLOYEES = "/api/v1/backend/api/v1/employees"
ATTENDANCE = "/api/v1/backend/api/v1/attendance"

FIELDS = {"employee_id", "full_name", "is_active", "created_at"}

_jar: dict[str, str] = {}
_failures: list[str] = []


class Stop(Exception):
    """A step deviated from the plan; nothing further is sent."""


def request(
    method: str,
    path: str,
    *,
    body: dict | None = None,
    origin: str | None = None,
    with_cookie: bool = True,
) -> tuple[int, float, dict[str, str], bytes]:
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
        return response.status, elapsed, dict(response.getheaders()), raw
    finally:
        conn.close()


def store_cookie(headers: dict[str, str]) -> list[str]:
    names: list[str] = []
    for key, value in headers.items():
        if key.lower() != "set-cookie":
            continue
        parts = [p.strip() for p in value.split(";")]
        pair = parts[0].split("=", 1)
        if pair[0].strip() == COOKIE_NAME and len(pair) > 1:
            _jar[COOKIE_NAME] = pair[1].strip().strip('"')
        for attribute in parts[1:]:
            name = attribute.split("=", 1)[0].strip()
            if name:
                names.append(name)
    return sorted(set(names))


def code_of(raw: bytes) -> str:
    try:
        payload = json.loads(raw.decode("utf-8"))
    except Exception:
        return "<non-json>"
    if isinstance(payload, dict):
        error = payload.get("error")
        if isinstance(error, dict) and isinstance(error.get("code"), str):
            return error["code"]
    return "<no-error-envelope>"


def body_of(raw: bytes) -> dict:
    try:
        payload = json.loads(raw.decode("utf-8"))
    except Exception:
        return {}
    return payload if isinstance(payload, dict) else {}


def step(name: str, status: int, ms: float, raw: bytes, expected: int, code: str | None = None) -> dict:
    observed = code_of(raw)
    expect = str(expected) + (f"/{code}" if code else "")
    ok = status == expected and (code is None or observed == code)
    print(f"{'PASS' if ok else 'FAIL'} {name}: status={status} expected={expect} code={observed} ms={ms:.1f}")
    if not ok:
        _failures.append(name)
        raise Stop(f"{name} returned {status} {observed}, expected {expect}")
    return body_of(raw)


def shape(body: dict) -> dict:
    """Sanitized projection: field names and the four approved values only."""
    return {
        "keys": sorted(body.keys()),
        "employee_id": body.get("employee_id"),
        "full_name": body.get("full_name"),
        "is_active": body.get("is_active"),
        "created_at": body.get("created_at"),
    }


def require(condition: bool, message: str) -> None:
    print(f"    {'ok' if condition else 'MISMATCH'}: {message}")
    if not condition:
        _failures.append(message)
        raise Stop(message)


def main() -> int:
    if not sys.stdin.isatty():
        print("REFUSED: an interactive TTY is required for the password prompt.")
        return 2
    username = "admin"
    password = getpass.getpass(f"password for {username} (not echoed, never stored): ")
    if not password:
        print("REFUSED: empty password.")
        return 2

    print(f"origin={TRUSTED} employee_id={EMPLOYEE_ID} retries=0")
    print("== authentication ==")
    s, ms, headers, raw = request(
        "POST", "/api/v1/auth/login", body={"username": username, "password": password}, origin=TRUSTED
    )
    del password
    store_cookie(headers)
    step("login", s, ms, raw, 200)
    print(f"    cookie_present={COOKIE_NAME in _jar}")
    if COOKIE_NAME not in _jar:
        print("verdict=BLOCKED no session cookie")
        return 3

    def call(method: str, path: str, *, body: dict | None = None, origin: str | None = TRUSTED,
             with_cookie: bool = True) -> tuple[int, float, dict[str, str], bytes]:
        return request(method, path, body=body, origin=origin, with_cookie=with_cookie)

    # -- B1 ---------------------------------------------------------------
    print("== B1 create synthetic employee ==")
    s, ms, _h, raw = call("POST", EMPLOYEES, body={"employee_id": EMPLOYEE_ID, "full_name": FULL_NAME})
    created = shape(step("B1 create", s, ms, raw, 201))
    require(created["employee_id"] == EMPLOYEE_ID, f"employee_id echoed ({created['employee_id']})")
    require(created["full_name"] == FULL_NAME, f"full_name normalised to {created['full_name']!r}")
    require(created["is_active"] is True, "is_active is true")
    require(created["keys"] == sorted(FIELDS), f"body has exactly the four approved fields {created['keys']}")
    require(bool(created["created_at"]), f"created_at present ({created['created_at']})")
    created_at = created["created_at"]

    # -- B2 ---------------------------------------------------------------
    s, ms, _h, raw = call("GET", f"{EMPLOYEES}/{EMPLOYEE_ID}")
    read = shape(step("B2 read one", s, ms, raw, 200))
    require(read["keys"] == sorted(FIELDS), f"read body has exactly four fields {read['keys']}")
    require(read == created, "read matches the create response byte-for-byte")

    s, ms, _h, raw = call("GET", f"{EMPLOYEES}?limit=100")
    page = body_of(step("B2 list page", s, ms, raw, 200))
    ids = [row.get("employee_id") for row in page.get("employees", [])]
    print(f"    list_count={page.get('count')} ids={ids}")
    require(page.get("count") == 1, "collection holds exactly one employee")
    require(ids == [EMPLOYEE_ID], "the only employee is the synthetic one")

    # -- B3 ---------------------------------------------------------------
    s, ms, _h, raw = call("PATCH", f"{EMPLOYEES}/{EMPLOYEE_ID}", body={"full_name": RENAMED})
    renamed = shape(step("B3 rename", s, ms, raw, 200))
    require(renamed["full_name"] == RENAMED, f"full_name updated to {renamed['full_name']!r}")
    require(renamed["employee_id"] == EMPLOYEE_ID, "employee_id unchanged")
    require(renamed["created_at"] == created_at, "created_at unchanged (immutable)")
    require(renamed["is_active"] is True, "is_active unchanged by rename")

    s, ms, _h, raw = call("PATCH", f"{EMPLOYEES}/{EMPLOYEE_ID}", body={"is_active": False})
    step("B3 immutable-field probe (is_active via PATCH)", s, ms, raw, 422, "REQUEST_INVALID")
    s, ms, _h, raw = call("GET", f"{EMPLOYEES}/{EMPLOYEE_ID}")
    after_probe = shape(step("B3 read after refused patch", s, ms, raw, 200))
    require(after_probe["is_active"] is True, "refused patch changed nothing")
    require(after_probe["full_name"] == RENAMED, "name still the renamed value")

    # -- B4 ---------------------------------------------------------------
    s, ms, _h, raw = call("POST", f"{EMPLOYEES}/{EMPLOYEE_ID}/deactivate")
    deactivated = shape(step("B4 deactivate", s, ms, raw, 200))
    require(deactivated["is_active"] is False, "is_active is now false")
    require(deactivated["employee_id"] == EMPLOYEE_ID, "employee_id unchanged")
    require(deactivated["created_at"] == created_at, "created_at unchanged")
    require(deactivated["full_name"] == RENAMED, "full_name unchanged by deactivation")

    s, ms, _h, raw = call("GET", f"{EMPLOYEES}/{EMPLOYEE_ID}")
    reread = shape(step("B4 read after deactivate", s, ms, raw, 200))
    require(reread == deactivated, "read matches the deactivate response")

    s, ms, _h, raw = call("GET", f"{EMPLOYEES}?limit=100")
    page = body_of(step("B4 list after deactivate", s, ms, raw, 200))
    ids = [row.get("employee_id") for row in page.get("employees", [])]
    print(f"    list_count={page.get('count')} ids={ids} active={[row.get('is_active') for row in page.get('employees', [])]}")
    require(page.get("count") == 1 and ids == [EMPLOYEE_ID], "still exactly one employee (the synthetic one)")

    # -- B5 ---------------------------------------------------------------
    s, ms, _h, raw = call("GET", ATTENDANCE)
    journal = body_of(step("B5 attendance journal", s, ms, raw, 200))
    print(f"    attendance_count={journal.get('count')} incomplete_trailing={journal.get('incomplete_trailing_record')}")
    require(journal.get("count") == 0, "attendance journal is still empty")
    print("    check-out NOT attempted: no check-in route exists, so no synthetic open session can be created")

    # -- B6 ---------------------------------------------------------------
    s, ms, _h, raw = request("GET", EMPLOYEES, with_cookie=False)
    step("B6 unauthenticated read", s, ms, raw, 401, "AUTHENTICATION_REQUIRED")

    s, ms, _h, raw = call("POST", EMPLOYEES, body={}, origin=UNTRUSTED)
    step("B6 forged-origin create", s, ms, raw, 403, "ORIGIN_NOT_ALLOWED")
    s, ms, _h, raw = call("GET", f"{EMPLOYEES}?limit=100")
    page = body_of(step("B6 list after forged attempt", s, ms, raw, 200))
    require(page.get("count") == 1, "forged create added no employee")

    # -- teardown ---------------------------------------------------------
    print("== session teardown ==")
    s, ms, _h, raw = call("POST", "/api/v1/auth/logout")
    step("logout", s, ms, raw, 204)
    s, ms, _h, raw = call("GET", "/api/v1/auth/me")
    step("replay revoked cookie", s, ms, raw, 401, "AUTHENTICATION_REQUIRED")

    print(f"final_state employee_id={EMPLOYEE_ID} is_active=false full_name={RENAMED!r} created_at={created_at}")
    if _failures:
        print(f"FAILURES={len(_failures)}: {', '.join(_failures)}")
        return 1
    print("ALL_CHECKS_PASSED")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Stop as exc:
        print(f"STOP: {exc} -- no further requests were sent")
        sys.exit(4)
