#!/usr/bin/env python3
"""CP6-Authenticated-Lifecycle-Resume probe (one interactive pass).

Purpose: finish the employee lifecycle verification that CP6-Final left BLOCKED
because no usable Admin credential existed.

Design rules enforced here:

* the Admin password is read interactively with ``getpass`` and lives only in
  this process's memory: it is never written to a file, never exported, never
  passed on a command line and never printed. It is not read from ``.env``,
  the environment, source code or logs;
* exactly one login attempt. Any login failure stops the run immediately with
  no retry, no alternate credential and no further authenticated request;
* every request is sent exactly once: one fresh ``http.client`` connection per
  call, no retries at any layer, no keep-alive, no redirect following;
* the observation layer never converts an unexpected response into ``{}``:
  status, content type, byte length, JSON parse result, top-level type, keys,
  pagination fields and a sanitized view are captured for every response, and
  any contract violation stops the run before the next mutation;
* the session credential lives in ``_jar`` memory only; teardown is guaranteed
  by a ``finally`` block that logs out exactly once and then replays the
  revoked cookie exactly once;
* read-only audit verification gates every mutation: the existing
  ``tools.audit_verify`` module is invoked through ``docker exec`` (read-only;
  it never repairs, truncates or rotates anything), and the journal tail is
  inspected to prove the expected intent/result pairs and nothing else.

Output contains statuses, header names, byte counts, JSON shape, the synthetic
employee's own fields, audit sequence numbers and durations. No cookie value,
password or digest is ever emitted. The same sanitized lines are mirrored to
``authenticated-lifecycle-resume.log`` (git-ignored).
"""

from __future__ import annotations

import getpass
import http.client
import json
import subprocess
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
EXPECTED_NAME = "CP6b Synthetic Test Employee"
RENAMED = "CP6b Lifecycle Verified 2026-11-27"
EMPLOYEE_FIELDS = ["created_at", "employee_id", "full_name", "is_active"]

AUTH = "/api/v1/auth"
EMPLOYEES = "/api/v1/backend/api/v1/employees"
ATTENDANCE = "/api/v1/backend/api/v1/attendance"

AUDIT_CONTAINER = "attendance-backend"
BASELINE_RECORDS = 19
BASELINE_LAST_HASH = "a3ddeeb1f67d938d"

LOG_PATH = Path(__file__).resolve().parent / "authenticated-lifecycle-resume.log"

_jar: dict[str, str] = {}
_failures: list[str] = []
_observations: list[str] = []
_stage = "startup"


class Stop(Exception):
    """A contract deviation; nothing further is sent except the teardown."""


# --------------------------------------------------------------------------
# evidence log (sanitized lines only)
# --------------------------------------------------------------------------
def emit(text: str) -> None:
    print(text, flush=True)
    try:
        with LOG_PATH.open("a", encoding="utf-8") as handle:
            handle.write(text + "\n")
    except OSError:
        pass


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
    for name in ("count", "limit", "next_after", "incomplete_trailing_record"):
        if name in parsed:
            view[name] = parsed.get(name)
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
    user = parsed.get("user")
    if isinstance(user, dict):
        view["user_keys"] = sorted(user.keys())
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
) -> tuple[int, dict[str, str], bytes, object]:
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
    emit(
        f"OBS {name}: {method} {path} status={status} "
        f"ctype={observed.get('content-type')!r} bytes={len(raw)} "
        f"json={'ok' if ok else 'FAIL'} top={type(parsed).__name__} "
        f"ms={elapsed:.1f} view={json.dumps(_sanitize(parsed, fields=fields), default=str)}"
    )
    _observations.append(
        f"{name} {method} {path} {status} {len(raw)} "
        f"{json.dumps(_sanitize(parsed, fields=fields), default=str)}"
    )
    if not ok:
        raise Stop(f"{name}: response is not valid JSON ({len(raw)} bytes, status {status})")
    return status, observed, raw, parsed


def require(condition: bool, message: str) -> None:
    emit(f"    {'ok' if condition else 'MISMATCH'}: {message}")
    if not condition:
        _failures.append(message)
        raise Stop(message)


def expect(status: int, observed: int, name: str, *, code: str | None = None,
           parsed: object = None) -> None:
    observed_code = _error_code(parsed)
    ok = observed == status and (code is None or observed_code == code)
    suffix = f"/{code}" if code else ""
    emit(
        f"    {'PASS' if ok else 'FAIL'} {name}: status={observed} "
        f"expected={status}{suffix} code={observed_code}"
    )
    if not ok:
        _failures.append(f"{name}: {observed} (expected {status}{suffix})")
        raise Stop(f"{name} returned {observed} {observed_code}, expected {status}{suffix}")


def employee_shape(parsed: object) -> dict:
    if not isinstance(parsed, dict):
        raise Stop(f"employee body is {type(parsed).__name__}, expected object")
    return {field: parsed.get(field) for field in EMPLOYEE_FIELDS}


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
# read-only audit gates (no journal write, no repair)
# --------------------------------------------------------------------------
def _docker(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["docker", *args],
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )


def audit_state(label: str) -> tuple[int, str, str]:
    """Run the existing verifier (read-only) and return (count, last_hash, output)."""
    result = _docker(
        [
            "exec",
            f"--workdir=/app",
            AUDIT_CONTAINER,
            "python",
            "-m",
            "tools.audit_verify",
        ]
    )
    if result.returncode != 0:
        raise Stop(f"audit verifier exited {result.returncode} at {label}")
    lines = result.stdout.splitlines()
    count = None
    last_hash = ""
    verdict = ""
    for line in lines:
        if line.startswith("Records verified:"):
            count = int(line.split(":", 1)[1].strip())
        elif line.startswith("Final record hash:"):
            last_hash = line.split(":", 1)[1].strip()
        elif line.startswith("Audit journal verification:"):
            verdict = line.split(":", 1)[1].strip()
    emit(
        f"AUDIT {label}: verdict={verdict} records={count} "
        f"final_hash={last_hash[:16]}..."
    )
    if verdict != "PASS" or count is None:
        raise Stop(f"audit verification did not PASS at {label}: {verdict!r}")
    return count, last_hash, result.stdout


def audit_tail(count: int) -> list[dict]:
    result = _docker(
        ["exec", AUDIT_CONTAINER, "sh", "-c", "tail -n 8 /app/data/audit/audit.jsonl"]
    )
    if result.returncode != 0:
        raise Stop(f"could not read audit tail (exit {result.returncode})")
    records: list[dict] = []
    for line in result.stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        records.append(json.loads(line))
    return [row for row in records if row.get("sequence", 0) > count - 8]


def require_mutation_pair(
    label: str,
    *,
    expected_records: int,
    expect_baseline: int,
    action: str,
    endpoint: str,
) -> None:
    """Verify the whole delta is one intent/result pair for ``action``."""
    count, _hash, _out = audit_state(f"{label} (expect {expected_records})")
    require(
        count == expected_records,
        f"{label}: audit records {count} == {expected_records} "
        f"(delta {count - expect_baseline} over baseline {expect_baseline})",
    )
    tail = audit_tail(count)
    delta = [row for row in tail if row.get("sequence", 0) > expect_baseline]
    require(len(delta) == 2, f"{label}: exactly two new audit records ({len(delta)})")
    intent, result = delta
    require(
        [row.get("sequence") for row in delta] == [expect_baseline + 1, expect_baseline + 2],
        f"{label}: sequence contiguous {[row.get('sequence') for row in delta]}",
    )
    require(
        [row.get("action") for row in delta] == [action, action],
        f"{label}: both records action={action} -> {[row.get('action') for row in delta]}",
    )
    require(
        intent.get("outcome") == "uncertain"
        and intent.get("reason_code") == "AWAITING_RESULT",
        f"{label}: intent record outcome={intent.get('outcome')}/"
        f"{intent.get('reason_code')}",
    )
    require(
        result.get("outcome") == "success" and result.get("reason_code") == "OK",
        f"{label}: result record outcome={result.get('outcome')}/"
        f"{result.get('reason_code')}",
    )
    require(
        intent.get("audit_id") == result.get("correlation_id"),
        f"{label}: result correlates to intent ({result.get('correlation_id')})",
    )
    require(
        result.get("metadata", {}).get("http_status") == 200,
        f"{label}: result http_status={result.get('metadata', {}).get('http_status')}",
    )
    require(
        result.get("metadata", {}).get("endpoint") == endpoint,
        f"{label}: result endpoint={result.get('metadata', {}).get('endpoint')}",
    )
    require(
        result.get("target_id") == EMPLOYEE_ID and result.get("target_type") == "employee",
        f"{label}: target {result.get('target_type')}/{result.get('target_id')}",
    )
    require(
        result.get("previous_hash") == intent.get("record_hash")
        and result.get("record_hash") == _hash,
        f"{label}: hash chain links intent -> result -> journal head",
    )


# --------------------------------------------------------------------------
# lifecycle
# --------------------------------------------------------------------------
def run() -> int:
    global _stage

    # -- baseline audit (read-only, before any request) --------------------
    _stage = "audit-baseline"
    baseline, baseline_hash, _ = audit_state("baseline")
    require(
        baseline == BASELINE_RECORDS,
        f"baseline audit records {baseline} == {BASELINE_RECORDS}",
    )
    require(
        baseline_hash.startswith(BASELINE_LAST_HASH),
        f"baseline journal head {baseline_hash[:16]}... matches {BASELINE_LAST_HASH}",
    )

    # -- anonymous boundaries (no credential in play at all) ---------------
    _stage = "anonymous-boundaries"
    for label, path in (
        ("employees list", f"{EMPLOYEES}?limit=100"),
        ("employee read", f"{EMPLOYEES}/{EMPLOYEE_ID}"),
        ("attendance read", ATTENDANCE),
        ("me", f"{AUTH}/me"),
    ):
        status, _h, _r, parsed = request(
            f"anon {label}", "GET", path, origin=None, with_cookie=False
        )
        expect(401, status, f"anon {label}", code="AUTHENTICATION_REQUIRED", parsed=parsed)

    status, _h, _r, parsed = request(
        "anon forged-origin deactivate",
        "POST",
        f"{EMPLOYEES}/{EMPLOYEE_ID}/deactivate",
        origin=UNTRUSTED,
        with_cookie=False,
    )
    code = _error_code(parsed)
    denied = status in (401, 403) and code in ("ORIGIN_NOT_ALLOWED", "AUTHENTICATION_REQUIRED")
    require(denied, f"forged-Origin anonymous deactivate denied: status={status} code={code}")
    after_anon, _h2, _ = audit_state("after anonymous probes")
    require(
        after_anon == baseline,
        f"anonymous denials wrote no audit record ({after_anon} == {baseline})",
    )

    # -- interactive authentication (one attempt, memory only) -------------
    _stage = "login"
    emit("== interactive authentication ==")
    emit("    one attempt only; the value is not echoed, logged or stored")
    password = getpass.getpass("Admin password (hidden): ")
    try:
        if not password:
            emit("REFUSED: empty password; no login attempt was sent")
            return 3
        status, headers, _raw, parsed = request(
            "login",
            "POST",
            f"{AUTH}/login",
            body={"username": "admin", "password": password},
            origin=TRUSTED,
            with_cookie=False,
            fields=("user",),
        )
    finally:
        password = None
        del password

    if status != 200:
        emit(f"LOGIN FAILED status={status} code={_error_code(parsed)} -- STOP, no retry")
        emit("    no authenticated request is sent; no session was created")
        return 3
    expect(200, status, "login", parsed=parsed)
    require(sorted(parsed.keys()) == ["user"], f"login body keys {sorted(parsed.keys())}")
    user = parsed["user"]
    require(
        sorted(user.keys()) == ["is_active", "role", "user_id", "username"],
        f"login identity exposes exactly four fields {sorted(user.keys())}",
    )
    require(user.get("role") == "Admin", f"role {user.get('role')!r}")
    require(user.get("username") == "admin", f"username {user.get('username')!r}")
    require("password" not in json.dumps(parsed).lower(), "login body carries no password field")
    has_cookie = store_cookie(headers)
    require(has_cookie, f"{COOKIE_NAME} issued (value withheld, memory only)")
    set_cookie_attributes = sorted(
        {
            attr.split("=", 1)[0].strip()
            for key, value in headers.items()
            if key.lower() == "set-cookie"
            for attr in value.split(";")[1:]
            if attr.strip()
        }
    )
    emit(f"    set_cookie_attributes={set_cookie_attributes}")
    login_records, _h, _ = audit_state(f"after login (expect {baseline + 1})")
    require(
        login_records == baseline + 1,
        f"login added exactly one audit record ({login_records} == {baseline + 1})",
    )
    tail = audit_tail(login_records)
    last = [row for row in tail if row.get("sequence") == login_records][0]
    require(
        last.get("action") == "auth.login"
        and last.get("outcome") == "success"
        and last.get("actor_user_id") == "admin-001",
        f"login record action={last.get('action')}/outcome={last.get('outcome')}/"
        f"actor={last.get('actor_user_id')}",
    )
    baseline = login_records

    # -- M1 authenticated identity ----------------------------------------
    _stage = "me"
    emit("== authenticated identity ==")
    status, _h, _r, parsed = request(
        "me", "GET", f"{AUTH}/me", fields=("user_id", "username", "role", "is_active")
    )
    expect(200, status, "me", parsed=parsed)
    require(
        sorted(parsed.keys()) == ["is_active", "role", "user_id", "username"],
        f"/auth/me exposes exactly four fields {sorted(parsed.keys())}",
    )
    require(parsed.get("user_id") == "admin-001", f"user_id {parsed.get('user_id')}")
    require(parsed.get("is_active") is True, "account is_active true")
    require(
        not any(
            token in json.dumps(parsed).lower()
            for token in ("password", "token", "hash", "cookie")
        ),
        "identity body exposes no credential material",
    )

    # -- B1 individual read ------------------------------------------------
    _stage = "B1"
    emit("== B1 employee individual read ==")
    status, _h, _r, parsed = request(
        "B1 read", "GET", f"{EMPLOYEES}/{EMPLOYEE_ID}", fields=tuple(EMPLOYEE_FIELDS)
    )
    expect(200, status, "B1 read", parsed=parsed)
    before = employee_shape(parsed)
    require(
        sorted(before.keys()) == EMPLOYEE_FIELDS,
        f"exactly the four employee fields {sorted(before.keys())}",
    )
    require(before["employee_id"] == EMPLOYEE_ID, f"employee_id {before['employee_id']}")
    require(
        before["full_name"] == EXPECTED_NAME,
        f"pre-mutation full_name {before['full_name']!r}",
    )
    require(before["is_active"] is True, "is_active true before lifecycle")
    require(bool(before["created_at"]), f"created_at {before['created_at']}")
    created_at = before["created_at"]

    # -- B2 collection -----------------------------------------------------
    _stage = "B2"
    emit("== B2 employee collection read ==")
    status, _h, _r, parsed = request(
        "B2 list", "GET", f"{EMPLOYEES}?limit=100", fields=tuple(EMPLOYEE_FIELDS)
    )
    expect(200, status, "B2 list", parsed=parsed)
    require(isinstance(parsed, dict), "collection body is a JSON object")
    require(
        sorted(parsed.keys()) == ["count", "employees", "limit", "next_after"],
        f"collection keys exactly {{count, employees, limit, next_after}} -> "
        f"{sorted(parsed.keys())}",
    )
    rows = parsed.get("employees")
    require(isinstance(rows, list), "employees is a JSON array")
    require(
        parsed.get("count") == len(rows),
        f"count {parsed.get('count')} equals employees length {len(rows)}",
    )
    require(parsed.get("limit") == 100, f"limit echoed as {parsed.get('limit')}")
    require(parsed.get("next_after") is None, f"next_after {parsed.get('next_after')!r}")
    ids = [row.get("employee_id") if isinstance(row, dict) else None for row in rows]
    require(ids.count(EMPLOYEE_ID) == 1, f"synthetic employee appears exactly once in {ids}")
    require(len(ids) == 1, f"collection holds exactly one employee {ids}")
    require(
        employee_shape(rows[0]) == before,
        "collection row matches the individual read field-for-field",
    )

    # -- B3 rename ---------------------------------------------------------
    _stage = "B3"
    emit("== B3 employee update (full_name only) ==")
    status, _h, _r, parsed = request(
        "B3 patch",
        "PATCH",
        f"{EMPLOYEES}/{EMPLOYEE_ID}",
        body={"full_name": RENAMED},
        fields=tuple(EMPLOYEE_FIELDS),
    )
    expect(200, status, "B3 patch", parsed=parsed)
    renamed = employee_shape(parsed)
    require(renamed["full_name"] == RENAMED, f"full_name now {renamed['full_name']!r}")
    require(renamed["employee_id"] == EMPLOYEE_ID, "employee_id preserved")
    require(renamed["created_at"] == created_at, "created_at preserved (immutable)")
    require(renamed["is_active"] is True, "is_active unchanged by rename")

    status, _h, _r, parsed = request(
        "B3 read back", "GET", f"{EMPLOYEES}/{EMPLOYEE_ID}", fields=tuple(EMPLOYEE_FIELDS)
    )
    expect(200, status, "B3 read back", parsed=parsed)
    require(employee_shape(parsed) == renamed, "individual read matches the PATCH response")

    status, _h, _r, parsed = request(
        "B3 list back", "GET", f"{EMPLOYEES}?limit=100", fields=tuple(EMPLOYEE_FIELDS)
    )
    expect(200, status, "B3 list back", parsed=parsed)
    rows = parsed.get("employees")
    require(
        isinstance(rows, list) and len(rows) == 1,
        f"collection still one row ({len(rows) if isinstance(rows, list) else 'non-list'})",
    )
    require(rows[0].get("full_name") == RENAMED, "collection reflects the renamed value")
    require(employee_shape(rows[0]) == renamed, "collection row matches the update state")

    _stage = "audit-after-B3"
    emit("== audit verification after update ==")
    require_mutation_pair(
        "after update",
        expected_records=baseline + 2,
        expect_baseline=baseline,
        action="employee.update",
        endpoint=f"/api/v1/employees/{{employee_id}}",
    )
    baseline = baseline + 2

    # -- B4 deactivate -----------------------------------------------------
    _stage = "B4"
    emit("== B4 employee deactivation ==")
    status, _h, _r, parsed = request(
        "B4 deactivate",
        "POST",
        f"{EMPLOYEES}/{EMPLOYEE_ID}/deactivate",
        fields=tuple(EMPLOYEE_FIELDS),
    )
    expect(200, status, "B4 deactivate", parsed=parsed)
    deactivated = employee_shape(parsed)
    require(deactivated["is_active"] is False, "is_active now false")
    require(deactivated["employee_id"] == EMPLOYEE_ID, "employee_id preserved")
    require(deactivated["full_name"] == RENAMED, "updated name preserved")
    require(deactivated["created_at"] == created_at, "created_at preserved")

    status, _h, _r, parsed = request(
        "B4 read back", "GET", f"{EMPLOYEES}/{EMPLOYEE_ID}", fields=tuple(EMPLOYEE_FIELDS)
    )
    expect(200, status, "B4 read back", parsed=parsed)
    require(employee_shape(parsed) == deactivated, "individual read matches the deactivate response")

    status, _h, _r, parsed = request(
        "B4 delete probe", "GET", f"{EMPLOYEES}/{EMPLOYEE_ID}", fields=tuple(EMPLOYEE_FIELDS)
    )
    expect(200, status, "B4 employee still retrievable after deactivation", parsed=parsed)

    status, _h, _r, parsed = request(
        "B4 list back", "GET", f"{EMPLOYEES}?limit=100", fields=tuple(EMPLOYEE_FIELDS)
    )
    expect(200, status, "B4 list back", parsed=parsed)
    rows = parsed.get("employees")
    require(
        isinstance(rows, list) and len(rows) == 1,
        f"no duplicate employee created ({len(rows) if isinstance(rows, list) else 'non-list'} row)",
    )
    require(rows[0].get("is_active") is False, "collection shows is_active false")
    require(rows[0].get("full_name") == RENAMED, "collection shows the updated name")
    require(employee_shape(rows[0]) == deactivated, "collection row matches deactivation state")

    _stage = "audit-after-B4"
    emit("== audit verification after deactivation ==")
    require_mutation_pair(
        "after deactivation",
        expected_records=baseline + 2,
        expect_baseline=baseline,
        action="employee.deactivate",
        endpoint="/api/v1/employees/{employee_id}/deactivate",
    )
    baseline = baseline + 2

    # -- authenticated attendance read (no write, no checkout) -------------
    _stage = "attendance"
    emit("== authenticated attendance read ==")
    status, _h, _r, parsed = request("attendance", "GET", ATTENDANCE)
    expect(200, status, "attendance read", parsed=parsed)
    require(
        sorted(parsed.keys()) == ["count", "events", "incomplete_trailing_record"],
        f"attendance keys {sorted(parsed.keys())}",
    )
    require(parsed.get("count") == 0, f"ledger count {parsed.get('count')}")
    require(parsed.get("events") == [], "events is an empty array")
    require(
        parsed.get("incomplete_trailing_record") is False,
        f"incomplete_trailing_record {parsed.get('incomplete_trailing_record')!r}",
    )
    emit("    checkout NOT attempted: no check-in route exists, so no open event can exist")
    return 0


def teardown() -> bool:
    """Logout exactly once, then replay the revoked cookie exactly once."""
    if COOKIE_NAME not in _jar:
        emit("== teardown ==")
        emit("    no session created in this process; nothing to revoke")
        return False
    emit("== teardown ==")
    status, _h, _r, parsed = request(
        "logout", "POST", f"{AUTH}/logout", origin=TRUSTED
    )
    emit(f"    logout status={status} (documented success is 204, empty body)")
    if status != 204:
        raise Stop(f"logout returned {status}, expected 204 -- session cleanup UNCERTAIN")
    status, _h, _r, parsed = request("replay after logout", "GET", f"{AUTH}/me")
    expect(401, status, "replay after logout", code="AUTHENTICATION_REQUIRED", parsed=parsed)
    status, _h, _r, parsed = request(
        "post-logout employee read", "GET", f"{EMPLOYEES}/{EMPLOYEE_ID}"
    )
    expect(401, status, "post-logout employee read", code="AUTHENTICATION_REQUIRED", parsed=parsed)
    return True


def main() -> int:
    code = 5
    try:
        code = run()
    except Stop as exc:
        emit(f"STOP [{_stage}]: {exc} -- no further requests except teardown")
        code = 4
    except Exception as exc:  # transport failure: never retried
        emit(f"TRANSPORT FAILURE [{_stage}]: {type(exc).__name__}: {exc} -- no retry")
        code = 6
    finally:
        try:
            teardown()
        except Stop as exc:
            emit(f"TEARDOWN STOP: {exc}")
            code = max(code, 7)
        except Exception as exc:
            emit(
                f"TEARDOWN FAILURE: {type(exc).__name__}: {exc} "
                f"-- outcome UNCERTAIN, no retry"
            )
            code = max(code, 8)
        finally:
            leaked = COOKIE_NAME in _jar and any(
                _jar[COOKIE_NAME] in line for line in _observations
            )
            emit(f"credential_leaked_into_evidence={leaked}")
            _jar.clear()

    if _failures:
        emit(f"FAILURES={len(_failures)}: {'; '.join(_failures)}")
        return code or 1
    emit("ALL_CHECKS_PASSED" if code == 0 else f"INCOMPLETE exit={code}")
    return code


if __name__ == "__main__":
    sys.exit(main())
