#!/usr/bin/env python
"""CP6a-R2 single controlled authentication verification (one attempt, no retries).

Contract enforced here
----------------------
* The Admin password is read with :func:`getpass.getpass` from the interactive
  TTY only. It is never accepted as an argument, environment variable, file or
  stdin pipe, and it is never printed, logged or written anywhere.
* Exactly **one** HTTP request is sent for each of the four steps, in order:
  login -> /auth/me -> logout -> replay of the pre-logout cookie on /auth/me.
  There is no retry loop, no connection reuse fallback and no second attempt on
  any status, timeout or transport error: a failure aborts the remaining steps.
* The session cookie lives only in this process's memory. Only its *attribute
  names* (HttpOnly, Path, SameSite, ...) are printed; the value and the token are
  never rendered.
* Everything printed is sanitized metadata: status, duration, field names, the
  credential-free identity (user_id, username, role) and Set-Cookie attributes.

Usage
-----
    python tmp/cp6a-r2/login_flow.py --username <Admin username>

Requests go to the same-origin BFF the browser uses (default
``http://localhost:3000``), because the backend container publishes no host
port. The BFF forwards them to FastAPI with the trusted Origin.
"""

from __future__ import annotations

import argparse
import getpass
import http.client
import json
import sys
import time
import urllib.parse
from typing import Any

LOGIN_PATH = "/api/v1/auth/login"
ME_PATH = "/api/v1/auth/me"
LOGOUT_PATH = "/api/v1/auth/logout"

#: One bounded timeout per request; generous enough for the ~22 s stall seen in
#: CP6a-IR2 without hanging the checkpoint indefinitely.
TIMEOUT_SECONDS = 120.0


class Transport(Exception):
    """A transport-level failure; the outcome is then UNCERTAIN."""


def _request(
    origin: str,
    method: str,
    path: str,
    *,
    body: dict[str, Any] | None = None,
    cookie: str | None = None,
) -> tuple[int, list[tuple[str, str]], bytes, float]:
    """Send exactly one request (never retried) and return status/headers/body."""
    parsed = urllib.parse.urlsplit(origin)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise SystemExit("origin must be an absolute http(s) URL")
    connection_cls = (
        http.client.HTTPSConnection
        if parsed.scheme == "https"
        else http.client.HTTPConnection
    )
    headers = {"Accept": "application/json", "Origin": origin}
    payload: bytes | None = None
    if body is not None:
        payload = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if cookie:
        headers["Cookie"] = cookie

    connection = connection_cls(parsed.hostname, parsed.port, timeout=TIMEOUT_SECONDS)
    started = time.perf_counter()
    try:
        connection.request(method, path, body=payload, headers=headers)
        response = connection.getresponse()
        raw = response.read()
        status = response.status
        response_headers = response.getheaders()
    except (OSError, http.client.HTTPException) as exc:
        raise Transport(f"{type(exc).__name__}") from None
    finally:
        try:
            connection.close()
        except OSError:
            pass
    duration_ms = (time.perf_counter() - started) * 1000.0
    return status, response_headers, raw, duration_ms


def _set_cookie_attributes(headers: list[tuple[str, str]]) -> list[str]:
    """Attribute *names* of every Set-Cookie header (never the value)."""
    described: list[str] = []
    for name, value in headers:
        if name.lower() != "set-cookie":
            continue
        parts = [part.strip() for part in value.split(";")]
        attributes: list[str] = []
        for part in parts[1:]:
            key = part.split("=", 1)[0].strip().lower()
            if key == "max-age":
                attributes.append("Max-Age")
            elif key == "expires":
                attributes.append("Expires")
            else:
                attributes.append(part.split("=", 1)[0].strip())
        described.append(", ".join(attributes) or "(no attributes)")
    return described


def _cookie_header(headers: list[tuple[str, str]]) -> tuple[str, list[str]]:
    """The `name=value` pairs to replay (in memory) plus their attribute names."""
    pairs: list[str] = []
    attributes: list[str] = []
    for name, value in headers:
        if name.lower() != "set-cookie":
            continue
        head, _, tail = value.partition(";")
        pair = head.strip()
        if "=" in pair:
            pairs.append(pair)
        for part in tail.split(";"):
            key = part.strip().split("=", 1)[0].strip()
            if key:
                attributes.append(key)
    return "; ".join(pairs), attributes


def _identity(raw: bytes) -> str:
    """Sanitized, credential-free view of a response body."""
    if not raw:
        return "(empty body)"
    try:
        payload = json.loads(raw)
    except ValueError:
        return f"(non-JSON body, {len(raw)} bytes)"
    if not isinstance(payload, dict):
        return f"(JSON {type(payload).__name__})"
    if "user" in payload and isinstance(payload["user"], dict):
        payload = payload["user"]
    allowed = {
        key: payload.get(key)
        for key in ("user_id", "username", "role", "is_active", "status")
        if key in payload
    }
    return json.dumps(allowed, sort_keys=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", default="http://localhost:3000")
    parser.add_argument("--username", required=True)
    args = parser.parse_args(argv)

    if not sys.stdin.isatty():
        print("REFUSED: an interactive TTY is required for the password prompt.")
        return 2

    print("CP6a-R2 controlled authentication verification")
    print(f"origin={args.origin} username={args.username} attempts=1 retries=0")
    password = getpass.getpass("Admin password (not echoed, never stored): ")
    if not password:
        print("REFUSED: empty password.")
        return 2

    # --- Step 1: the one and only login attempt -----------------------------
    try:
        status, headers, raw, duration_ms = _request(
            args.origin,
            "POST",
            LOGIN_PATH,
            body={"username": args.username, "password": password},
        )
    except Transport as exc:
        print(f"login: TRANSPORT FAILURE / OUTCOME UNCERTAIN ({exc}); no retry")
        return 3
    finally:
        del password  # never used again; only the login body held it

    cookie, cookie_attributes = _cookie_header(headers)
    print(
        f"login: status={status} duration_ms={duration_ms:.1f} "
        f"cookie_received={'yes' if cookie else 'no'} "
        f"cookie_attributes=[{', '.join(cookie_attributes) or 'none'}]"
    )
    print(f"login: body={_identity(raw)}")

    if status != 200 or not cookie:
        print("login: not usable (status/cookie); stopping without retry.")
        return 4

    replay = cookie  # in-memory only, retained for the single post-logout replay

    # --- Step 2: authenticated /me ----------------------------------------
    try:
        status, headers, raw, duration_ms = _request(
            args.origin, "GET", ME_PATH, cookie=cookie
        )
    except Transport as exc:
        print(f"me: TRANSPORT FAILURE / OUTCOME UNCERTAIN ({exc}); stopping")
        return 5
    print(f"me: status={status} duration_ms={duration_ms:.1f} body={_identity(raw)}")
    if status != 200:
        print("me: unexpected status; stopping before logout.")
        return 6

    # --- Step 3: logout ----------------------------------------------------
    try:
        status, headers, raw, duration_ms = _request(
            args.origin, "POST", LOGOUT_PATH, cookie=cookie
        )
    except Transport as exc:
        print(f"logout: TRANSPORT FAILURE / OUTCOME UNCERTAIN ({exc}); stopping")
        return 7
    print(
        f"logout: status={status} duration_ms={duration_ms:.1f} "
        f"set_cookie_attributes=[{'; '.join(_set_cookie_attributes(headers)) or 'none'}]"
    )
    if status not in (200, 204):
        print("logout: unexpected status; stopping without retry.")
        return 8

    # --- Step 4: exactly one replay of the pre-logout cookie ---------------
    try:
        status, headers, raw, duration_ms = _request(
            args.origin, "GET", ME_PATH, cookie=replay
        )
    except Transport as exc:
        print(f"replay: TRANSPORT FAILURE / OUTCOME UNCERTAIN ({exc}); no retry")
        return 9
    print(
        f"replay: status={status} duration_ms={duration_ms:.1f} "
        f"expected=401 body_bytes={len(raw)}"
    )
    return 0 if status == 401 else 10


if __name__ == "__main__":
    raise SystemExit(main())
