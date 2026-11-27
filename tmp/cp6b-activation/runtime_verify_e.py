#!/usr/bin/env python3
"""CP6b-Activation-E verification for the rebuilt backend through the BFF.

One interactive login (password via getpass, TTY only), then:

  * read-only routes: /me, employee list, attendance list;
  * the CP6b-R2 Origin guard on the four cookie-authenticated mutations with
    untrusted, absent and malformed Origin -> 403 ORIGIN_NOT_ALLOWED, which
    proves rejection at the guard layer before body/business validation;
  * trusted Origin with schema-invalid bodies ({}) -> 422 REQUEST_INVALID
    (create/update), and trusted Origin with a NONEXISTENT id -> 404
    (deactivate/checkout);
  * logout, then a revoked-cookie replay -> 401.

No mutation can occur: create/update bodies are schema-invalid, and the only
identifier used anywhere is MISSING_ID, which does not exist. Nothing is
retried; each request is sent exactly once.

Output is sanitized: statuses, error codes, durations and counts only. The
password, session token, cookies and response headers are never printed.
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
MALFORMED = "null"
TIMEOUT = 60.0
COOKIE_NAME = "va_session"
BFF_TIMEOUT_MS = 8_000.0
MISSING_ID = "CP6b-E-NONEXISTENT-0001"

_jar: dict[str, str] = {}
_failures: list[str] = []


def request(
    method: str,
    path: str,
    *,
    body: dict | None = None,
    origin: str | None = None,
    with_cookie: bool = False,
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
        if isinstance(payload.get("detail"), str):
            return f"detail:{payload['detail'][:40]}"
    return "<no-error-envelope>"


def check(
    name: str,
    status: int,
    elapsed: float,
    raw: bytes,
    expected: int,
    expected_code: str | None = None,
) -> str:
    code = code_of(raw)
    ok = status == expected and (expected_code is None or code == expected_code)
    mark = "PASS" if ok else "FAIL"
    if not ok:
        _failures.append(name)
    expect = str(expected) + (f"/{expected_code}" if expected_code else "")
    slow = " SLOW>BFF" if elapsed > BFF_TIMEOUT_MS else ""
    print(f"{mark} {name}: status={status} expected={expect} code={code} ms={elapsed:.1f}{slow}")
    return code


def main() -> int:
    if not sys.stdin.isatty():
        print("REFUSED: an interactive TTY is required for the password prompt.")
        return 2
    username = "admin"
    password = getpass.getpass(f"password for {username} (not echoed, never stored): ")
    if not password:
        print("REFUSED: empty password.")
        return 2

    print(f"origin={TRUSTED} bff_timeout_ms={int(BFF_TIMEOUT_MS)} retries=0 missing_id={MISSING_ID}")
    print("== authentication ==")
    s, ms, headers, raw = request(
        "POST", "/api/v1/auth/login", body={"username": username, "password": password}, origin=TRUSTED
    )
    del password
    attrs = store_cookie(headers)
    check("login(trusted origin)", s, ms, raw, 200)
    print(f"    cookie_present={COOKIE_NAME in _jar} attributes=[{', '.join(attrs)}]")
    if s != 200 or COOKIE_NAME not in _jar:
        print("verdict=BLOCKED login failed; remaining probes skipped")
        return 3
    s, ms, _h, raw = request("GET", "/api/v1/auth/me", with_cookie=True)
    check("me", s, ms, raw, 200)

    print("== read-only business routes ==")
    s, ms, _h, raw = request("GET", "/api/v1/backend/api/v1/employees", with_cookie=True)
    check("employee list", s, ms, raw, 200)
    if s == 200:
        try:
            payload = json.loads(raw.decode("utf-8"))
            count = len(payload.get("items", [])) if isinstance(payload, dict) else -1
            print(f"    employees_returned={count}")
        except Exception:
            print("    list body not JSON")

    s, ms, _h, raw = request("GET", "/api/v1/backend/api/v1/attendance", with_cookie=True)
    check("attendance list", s, ms, raw, 200)
    if s == 200:
        try:
            payload = json.loads(raw.decode("utf-8"))
            count = payload.get("count") if isinstance(payload, dict) else "?"
            print(f"    attendance_events={count}")
        except Exception:
            print("    attendance body not JSON")

    print("== origin guard: untrusted / absent / malformed ==")
    guarded = [
        ("create", "POST", "/api/v1/backend/api/v1/employees", {}),
        ("update", "PATCH", f"/api/v1/backend/api/v1/employees/{MISSING_ID}", {}),
        ("deactivate", "POST", f"/api/v1/backend/api/v1/employees/{MISSING_ID}/deactivate", None),
        ("checkout", "POST", f"/api/v1/backend/api/v1/attendance/{MISSING_ID}/checkout", None),
    ]
    for label, method, path, body in guarded:
        for origin_label, origin in (("untrusted", UNTRUSTED), ("absent", None), ("malformed", MALFORMED)):
            s, ms, _h, raw = request(
                method, path, body=body, origin=origin, with_cookie=True
            )
            check(f"{label}({origin_label} origin)", s, ms, raw, 403, "ORIGIN_NOT_ALLOWED")

    print("== trusted origin, invalid / nonexistent input ==")
    s, ms, _h, raw = request(
        "POST", "/api/v1/backend/api/v1/employees", body={}, origin=TRUSTED, with_cookie=True
    )
    check("create(trusted origin, empty body)", s, ms, raw, 422, "REQUEST_INVALID")
    s, ms, _h, raw = request(
        "PATCH", f"/api/v1/backend/api/v1/employees/{MISSING_ID}", body={}, origin=TRUSTED, with_cookie=True
    )
    check("update(trusted origin, empty body)", s, ms, raw, 422, "REQUEST_INVALID")
    s, ms, _h, raw = request(
        "POST",
        f"/api/v1/backend/api/v1/employees/{MISSING_ID}/deactivate",
        origin=TRUSTED,
        with_cookie=True,
    )
    check("deactivate(trusted origin, nonexistent id)", s, ms, raw, 404, "EMPLOYEE_NOT_FOUND")
    s, ms, _h, raw = request(
        "POST",
        f"/api/v1/backend/api/v1/attendance/{MISSING_ID}/checkout",
        origin=TRUSTED,
        with_cookie=True,
    )
    check("checkout(trusted origin, nonexistent id)", s, ms, raw, 404, "EMPLOYEE_NOT_FOUND")

    print("== session teardown ==")
    s, ms, _h, raw = request("POST", "/api/v1/auth/logout", origin=TRUSTED, with_cookie=True)
    check("logout", s, ms, raw, 204)
    s, ms, _h, raw = request("GET", "/api/v1/auth/me", with_cookie=True)
    check("replay revoked cookie", s, ms, raw, 401)

    if _failures:
        print(f"FAILURES={len(_failures)}: {', '.join(_failures)}")
        return 1
    print("ALL_CHECKS_PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
