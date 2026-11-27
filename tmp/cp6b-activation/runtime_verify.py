#!/usr/bin/env python3
"""CP6b-Activation runtime verification for the same-origin BFF (stdlib only).

Two modes:

  --anon   credential-free probes only: public health, cookie-less 401s, proxy
           allowlist/method/query/id rejections. No login, no session, no mutation.
  (default) one interactive login (password via getpass, TTY only), then the
           authenticated probes. Every mutation probe uses a NONEXISTENT
           identifier or an Origin the guard rejects before any handler runs, so
           no business state can change.

Output is sanitized: statuses, durations, error codes and counts only. The
password, the session token, cookies and response headers are never printed.
"""

from __future__ import annotations

import argparse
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

MISSING_ID = "CP6b-NONEXISTENT-0000"

_jar: dict[str, str] = {}
_failures: list[str] = []


def request(
    method: str,
    path: str,
    *,
    body: dict | None = None,
    origin: str | None = None,
    with_cookie: bool = False,
    raw_origin: bool = False,
) -> tuple[int, float, dict[str, str], bytes]:
    headers = {"accept": "application/json"}
    if body is not None:
        headers["content-type"] = "application/json"
    if origin is not None or raw_origin:
        headers["origin"] = origin if origin is not None else ""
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


def check(name: str, status: int, elapsed: float, raw: bytes, expected: int, expected_code: str | None = None) -> str:
    code = code_of(raw)
    ok = status == expected and (expected_code is None or code == expected_code)
    mark = "PASS" if ok else "FAIL"
    if not ok:
        _failures.append(name)
    expect = str(expected) + (f"/{expected_code}" if expected_code else "")
    print(f"{mark} {name}: status={status} expected={expect} code={code} ms={elapsed:.1f}")
    return code


def anon() -> int:
    print("== credential-free probes ==")
    # There is no auth-boundary health route: only the business BFF exposes
    # /api/v1/health (checked at the end of this function).
    s, ms, _h, raw = request("GET", "/api/v1/health")
    check("no auth health route", s, ms, raw, 404)

    s, ms, _h, raw = request("GET", "/api/v1/backend/api/v1/employees")
    check("list(no cookie)", s, ms, raw, 401)

    s, ms, _h, raw = request("GET", "/api/v1/backend/api/v1/attendance")
    check("attendance(no cookie)", s, ms, raw, 401)

    s, ms, _h, raw = request(
        "POST", "/api/v1/backend/api/v1/employees", body={}, origin=TRUSTED
    )
    check("create(no cookie, trusted origin)", s, ms, raw, 401)

    s, ms, _h, raw = request(
        "POST",
        f"/api/v1/backend/api/v1/employees/{MISSING_ID}/deactivate",
        origin=UNTRUSTED,
    )
    check("deactivate(no cookie, untrusted origin)", s, ms, raw, 401)

    s, ms, _h, raw = request("GET", "/api/v1/backend/api/v1/admin/users")
    check("unapproved route", s, ms, raw, 404, "PROXY_ROUTE_NOT_ALLOWED")

    s, ms, _h, raw = request("PUT", "/api/v1/backend/api/v1/employees", body={})
    check("unexpected method", s, ms, raw, 405)

    s, ms, _h, raw = request("GET", "/api/v1/backend/api/v1/employees?limit=0")
    check("unsupported query value", s, ms, raw, 400, "PROXY_REQUEST_INVALID")

    s, ms, _h, raw = request("GET", "/api/v1/backend/api/v1/employees/" + "a" * 129)
    check("over-long id segment", s, ms, raw, 404, "PROXY_ROUTE_NOT_ALLOWED")

    s, ms, _h, raw = request("GET", "/api/v1/backend/api/v1/employees/%2E%2E")
    check("dot segment normalised by next", s, ms, raw, 308)

    s, ms, _h, raw = request("GET", "/api/v1/backend/api/v1/health")
    check("health via business BFF", s, ms, raw, 200)
    return 0


def auth() -> int:
    if not sys.stdin.isatty():
        print("REFUSED: an interactive TTY is required for the password prompt.")
        return 2
    username = "admin"
    password = getpass.getpass(f"password for {username} (not echoed, never stored): ")
    if not password:
        print("REFUSED: empty password.")
        return 2

    print("== authenticated probes ==")
    s, ms, headers, raw = request(
        "POST", "/api/v1/auth/login", body={"username": username, "password": password}, origin=TRUSTED
    )
    del password
    attrs = store_cookie(headers)
    check("login(trusted origin)", s, ms, raw, 200)
    print(f"    cookie_present={COOKIE_NAME in _jar} attributes=[{', '.join(attrs)}]")
    if s != 200 or COOKIE_NAME not in _jar:
        print("verdict=BLOCKED login failed; authenticated probes skipped")
        return 3

    s, ms, _h, raw = request("GET", "/api/v1/auth/me", with_cookie=True)
    check("me", s, ms, raw, 200)

    s, ms, _h, raw = request("GET", "/api/v1/backend/api/v1/employees", with_cookie=True)
    check("list(authenticated)", s, ms, raw, 200)
    try:
        payload = json.loads(raw.decode("utf-8"))
        keys = sorted(payload.keys()) if isinstance(payload, dict) else [type(payload).__name__]
        count = len(payload.get("items", [])) if isinstance(payload, dict) else -1
        print(f"    list_keys={keys} employees_returned={count}")
    except Exception:
        print("    list body not JSON")

    s, ms, _h, raw = request("GET", "/api/v1/backend/api/v1/attendance", with_cookie=True)
    check("attendance(authenticated)", s, ms, raw, 200)

    # reads must NOT be blocked by the mutation Origin guard
    s, ms, _h, raw = request(
        "GET", "/api/v1/backend/api/v1/employees", with_cookie=True, origin=UNTRUSTED
    )
    check("list(untrusted origin, read)", s, ms, raw, 200)
    s, ms, _h, raw = request(
        "GET", "/api/v1/auth/me", with_cookie=True, origin=UNTRUSTED
    )
    check("me(untrusted origin, read)", s, ms, raw, 200)

    # the four guarded mutations: rejected origins must never reach the handler
    guarded = [
        ("create", "POST", "/api/v1/backend/api/v1/employees", {}),
        ("update", "PATCH", f"/api/v1/backend/api/v1/employees/{MISSING_ID}", {}),
        ("deactivate", "POST", f"/api/v1/backend/api/v1/employees/{MISSING_ID}/deactivate", None),
        ("checkout", "POST", f"/api/v1/backend/api/v1/attendance/{MISSING_ID}/checkout", None),
    ]
    for label, method, path, body in guarded:
        for origin_label, origin in (("untrusted", UNTRUSTED), ("missing", None), ("malformed", MALFORMED)):
            s, ms, _h, raw = request(
                method, path, body=body, origin=origin, with_cookie=True, raw_origin=origin is None
            )
            check(f"{label}({origin_label} origin)", s, ms, raw, 403, "ORIGIN_NOT_ALLOWED")

    # trusted origin reaches the handler: a nonexistent id must be a clean 404
    s, ms, _h, raw = request(
        "POST",
        f"/api/v1/backend/api/v1/employees/{MISSING_ID}/deactivate",
        origin=TRUSTED,
        with_cookie=True,
    )
    check("deactivate(trusted origin, nonexistent id)", s, ms, raw, 404)
    s, ms, _h, raw = request(
        "POST",
        f"/api/v1/backend/api/v1/attendance/{MISSING_ID}/checkout",
        origin=TRUSTED,
        with_cookie=True,
    )
    check("checkout(trusted origin, nonexistent id)", s, ms, raw, 404)

    s, ms, _h, raw = request(
        "POST", "/api/v1/auth/logout", origin=TRUSTED, with_cookie=True
    )
    check("logout", s, ms, raw, 204)
    s, ms, _h, raw = request("GET", "/api/v1/auth/me", with_cookie=True)
    check("replay revoked cookie", s, ms, raw, 401)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--anon", action="store_true")
    args = parser.parse_args()
    print(f"origin={TRUSTED} retries=0")
    status = anon() if args.anon else auth()
    if _failures:
        print(f"FAILURES={len(_failures)}: {', '.join(_failures)}")
        return 1
    print("ALL_CHECKS_PASSED")
    return status


if __name__ == "__main__":
    sys.exit(main())
