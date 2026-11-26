#!/usr/bin/env python3
"""CP6b read-only reachability probe (stdlib only, single attempt per step).

Purpose: determine whether the same-origin BFF on http://localhost:3000 can
carry an authenticated employee API request, before spending any mutation.

Constraints honoured here:
  * one login attempt, no retry, no loop;
  * password typed via getpass into the terminal only (never printed/stored);
  * in-memory cookie jar only (never written to disk);
  * browser-faithful cookie scoping (the va_session cookie is Path=/api/v1);
  * sanitized output: statuses, durations, error codes and shapes only.
"""

from __future__ import annotations

import getpass
import http.client
import json
import sys
import time

HOST = "localhost"
PORT = 3000
ORIGIN = f"http://{HOST}:{PORT}"
TIMEOUT = 60.0
COOKIE_NAME = "va_session"

_test_id = "CP6b-RUNTIME-TEST-001"


def _request(
    method: str,
    path: str,
    *,
    body: dict | None = None,
    send_cookie: bool,
    origin: str | None = None,
) -> tuple[int, float, dict[str, str], bytes]:
    headers = {"accept": "application/json"}
    if body is not None:
        headers["content-type"] = "application/json"
    if origin is not None:
        headers["origin"] = origin
    if send_cookie and COOKIE_NAME in _jar:
        headers["cookie"] = f"{COOKIE_NAME}={_jar[COOKIE_NAME]}"
    payload = None if body is None else json.dumps(body).encode("utf-8")

    started = time.monotonic()
    conn = http.client.HTTPConnection(HOST, PORT, timeout=TIMEOUT)
    try:
        conn.request(method, path, body=payload, headers=headers)
        response = conn.getresponse()
        raw = response.read()
        elapsed_ms = (time.monotonic() - started) * 1000.0
        return response.status, elapsed_ms, dict(response.getheaders()), raw
    finally:
        conn.close()


_jar: dict[str, str] = {}


def _cookie_attributes(set_cookie: list[str]) -> list[str]:
    names: list[str] = []
    for value in set_cookie:
        parts = [part.strip() for part in value.split(";")]
        if not parts:
            continue
        pair = parts[0].split("=", 1)
        if pair[0].strip() == COOKIE_NAME and len(pair) > 1:
            _jar[COOKIE_NAME] = pair[1].strip().strip('"')
        for attribute in parts[1:]:
            key = attribute.split("=", 1)[0].strip()
            if key:
                names.append(key)
    return sorted(set(names))


def _set_cookies(headers: dict[str, str]) -> list[str]:
    collected: list[str] = []
    for key, value in headers.items():
        if key.lower() == "set-cookie":
            collected.append(value)
    return collected


def _error_code(raw: bytes) -> str:
    try:
        payload = json.loads(raw.decode("utf-8"))
    except Exception:
        return "<non-json>"
    if isinstance(payload, dict):
        error = payload.get("error")
        if isinstance(error, dict) and isinstance(error.get("code"), str):
            return error["code"]
    return "<no-error-envelope>"


def main() -> int:
    print("CP6b read-only BFF reachability probe")
    print(f"origin={ORIGIN} attempts=1 retries=0")
    password = getpass.getpass("Admin password (not echoed, never stored): ")
    if not password:
        print("no password supplied; aborting without any request")
        return 2

    # -- 1. login (the single authorized attempt) --------------------------
    status, ms, headers, raw = _request(
        "POST",
        "/api/v1/auth/login",
        body={"username": "admin", "password": password},
        send_cookie=False,
        origin=ORIGIN,
    )
    del password
    attrs = _cookie_attributes(_set_cookies(headers))
    print(f"login: status={status} duration_ms={ms:.1f} cookie={COOKIE_NAME in _jar} attrs={attrs}")
    if status != 200 or COOKIE_NAME not in _jar:
        print(f"login: error_code={_error_code(raw)} -> STOP")
        return 3
    try:
        identity = json.loads(raw.decode("utf-8"))
        if isinstance(identity, dict):
            print(
                "login: identity_keys="
                + ",".join(sorted(identity.keys()))
                + f" role={identity.get('role')!r}"
            )
    except Exception:
        print("login: body not JSON -> STOP")
        return 3

    # -- 2. authenticated /me (cookie path matches /api/v1) ----------------
    status, ms, _headers, raw = _request(
        "GET", "/api/v1/auth/me", send_cookie=True
    )
    print(f"me: status={status} duration_ms={ms:.1f}")
    if status != 200:
        print(f"me: error_code={_error_code(raw)} -> STOP")
        return 4

    # -- 3. business route exactly as the browser would call it -------------
    # The session cookie is Path=/api/v1, so a browser does NOT attach it to
    # /api/backend/..., which is not under that path.
    status, ms, headers, raw = _request(
        "GET", "/api/backend/api/v1/employees", send_cookie=False
    )
    print(
        f"list(browser-scoped, no cookie): status={status} duration_ms={ms:.1f} "
        f"error_code={_error_code(raw)}"
    )
    no_cookie_status = status

    # -- 4. same route with the cookie deliberately offered ----------------
    status, ms, _headers, raw = _request(
        "GET", "/api/backend/api/v1/employees", send_cookie=True
    )
    print(
        f"list(cookie offered): status={status} duration_ms={ms:.1f} "
        f"error_code={_error_code(raw)}"
    )
    with_cookie_status = status

    if no_cookie_status != 200 or with_cookie_status != 200:
        print("verdict=BLOCKED employee API is not reachable authenticated via the BFF")
        return 5

    print("verdict=REACHABLE employee list authenticated through the BFF")
    return 0


if __name__ == "__main__":
    sys.exit(main())
