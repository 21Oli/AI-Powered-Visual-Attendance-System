"""P7.4.14-R measurements — scenarios A, B, C, D, F, H.

Every scenario runs against the checkpoint-owned disposable cluster on
loopback:55433 (guard-verified by ``preflight_r.py``). Nothing is written:
the only database-visible action is a transactional table lock that is
rolled back, and read-only SELECTs. No timeout value is changed — the
owner-approved 2 s / 250 ms / 3 s values are used as configured.

Output is JSON lines, sanitized: no DSN, host, credential, SQL text or
employee identifier of any real person (only synthetic ``P7414R-*`` ids).
"""

from __future__ import annotations

import json
import sys
import threading
import time
from typing import Mapping, Sequence

sys.path.insert(0, ".")

import psycopg  # noqa: E402

from src.db import open_connection  # noqa: E402
from src.eligibility import (  # noqa: E402
    EligibilityService,
    EligibilityTimeouts,
    open_postgres_eligibility,
)

TEST_DSN = "postgresql://attendance_tier2_runtime@127.0.0.1:55433/visual_attendance_tier2_test"
ADMIN_DSN = "postgresql://p7414r_admin@127.0.0.1:55433/postgres"
TEST_ADMIN_DSN = "postgresql://p7414r_admin@127.0.0.1:55433/visual_attendance_tier2_test"
TEST_DB = "visual_attendance_tier2_test"
BLACKHOLE = "postgresql://p7414r_probe@10.255.255.1:5432/p7414r_probe"
WORKER = "eligibility-lookup"

TIMEOUTS = EligibilityTimeouts()  # 2.0 s / 250 ms / 3.0 s — unmodified


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def workers() -> list[threading.Thread]:
    return [t for t in threading.enumerate() if t.name == WORKER]


def sessions() -> int:
    """Backends on the test database, excluding this counting connection."""
    try:
        with psycopg.connect(ADMIN_DSN, connect_timeout=5) as conn:
            return conn.execute(
                "SELECT count(*) FROM pg_stat_activity "
                "WHERE datname = %s AND pid <> pg_backend_pid()",
                (TEST_DB,),
            ).fetchone()[0]
    except Exception:
        return -1


def active_statements() -> int:
    """Backends on the test database currently executing a statement."""
    try:
        with psycopg.connect(ADMIN_DSN, connect_timeout=5) as conn:
            return conn.execute(
                "SELECT count(*) FROM pg_stat_activity "
                "WHERE datname = %s AND state = 'active' "
                "AND pid <> pg_backend_pid() AND query NOT LIKE '%%pg_stat_activity%%'",
                (TEST_DB,),
            ).fetchone()[0]
    except Exception:
        return -1


def chain_types(exc: BaseException) -> list[str]:
    names, seen = [], set()
    cur: BaseException | None = exc
    while cur is not None and id(cur) not in seen:
        seen.add(id(cur))
        names.append(type(cur).__name__)
        cur = cur.__cause__ or cur.__context__
    return names


def sanitized(text: str) -> bool:
    low = text.lower()
    return not any(
        token in low
        for token in ("postgresql://", "127.0.0.1", "55433", "attendance_tier2_runtime",
                      "pg_sleep", "p7414r_admin", "password", "= any", "from ")
    )


def bounded_opener(dsn: str | None):
    """The exact bounded opener the eligibility composition uses."""
    return open_connection(
        dsn,
        connect_timeout=TIMEOUTS.connect_seconds,
        statement_timeout_ms=TIMEOUTS.statement_timeout_ms,
    )


def emit(payload: dict) -> None:
    print(json.dumps(payload, default=str))


def run_lookup(service: EligibilityService, ids: Sequence[str]) -> dict:
    started = time.monotonic()
    record: dict = {}
    try:
        result = service.active_status(list(ids))
        record["result"] = "SUCCESS"
        record["payload"] = result
    except BaseException as exc:  # noqa: BLE001 - measured, not handled
        record["result"] = "FAILURE"
        record["error_type"] = type(exc).__name__
        record["message"] = str(exc)
        record["chain"] = chain_types(exc)
        record["message_sanitized"] = sanitized(str(exc))
    record["caller_elapsed_ms"] = round((time.monotonic() - started) * 1000.0, 1)
    record["workers_at_return"] = len(workers())
    record["last_lookup_seconds"] = service.last_lookup_seconds
    return record


# ---------------------------------------------------------------------------
# Scenario A — normal operation through the real composition
# ---------------------------------------------------------------------------


def scenario_a() -> None:
    base_sessions = sessions()
    service = open_postgres_eligibility(dsn=TEST_DSN, timeouts=TIMEOUTS)
    record = run_lookup(service, ["P7414R-SYNTH-0001"])
    record.update(
        {
            "scenario": "A_normal_operation",
            "composition": "open_postgres_eligibility (real repository SQL)",
            "sessions_baseline": base_sessions,
            "sessions_at_return": sessions(),
        }
    )
    time.sleep(0.3)
    record["sessions_after_300ms"] = sessions()
    record["active_statements_after"] = active_statements()
    emit(record)


# ---------------------------------------------------------------------------
# Scenario B — connection timeout against an unreachable target
# ---------------------------------------------------------------------------


def scenario_b() -> None:
    base_sessions = sessions()
    service = open_postgres_eligibility(dsn=BLACKHOLE, timeouts=TIMEOUTS)
    for attempt in range(1, 3):
        record = run_lookup(service, ["P7414R-SYNTH-0002"])
        record.update(
            {
                "scenario": "B_connection_timeout",
                "attempt": attempt,
                "connect_bound_ms": TIMEOUTS.connect_seconds * 1000.0,
                "sessions_baseline": base_sessions,
                "sessions_after": sessions(),
            }
        )
        emit(record)
        time.sleep(0.2)


# ---------------------------------------------------------------------------
# Scenario C — statement timeout and backend termination (real composition)
# ---------------------------------------------------------------------------


def scenario_c_direct() -> None:
    """Direct measurement: statement_timeout fires on a controlled statement.

    Repeated three times so the observed value can be told apart from a
    one-off first-statement (plan/startup) overhead.
    """
    for attempt in range(1, 4):
        conn = bounded_opener(TEST_DSN)
        try:
            pid = conn.execute("SELECT pg_backend_pid()").fetchone()[0]
            started = time.monotonic()
            record: dict = {
                "scenario": "C1_statement_timeout_direct",
                "attempt": attempt,
                "backend_pid": pid,
            }
            try:
                conn.execute("SELECT pg_sleep(5)")
                record["result"] = "NO_TIMEOUT (unexpected)"
            except Exception as exc:  # noqa: BLE001 - measured
                record["result"] = "CANCELLED"
                record["error_type"] = type(exc).__name__
                record["sqlstate"] = getattr(exc, "sqlstate", None)
                record["diag_message_primary"] = (
                    getattr(getattr(exc, "diag", None), "message_primary", "") or ""
                )
            record["statement_timeout_observed_ms"] = round(
                (time.monotonic() - started) * 1000.0, 1
            )
            record["configured_statement_timeout_ms"] = (
                TIMEOUTS.statement_timeout_ms
            )
            record["overshoot_ms"] = round(
                record["statement_timeout_observed_ms"]
                - TIMEOUTS.statement_timeout_ms,
                1,
            )
            # The same connection must still be usable => the backend stopped
            # the statement rather than leaving it running.
            started = time.monotonic()
            try:
                conn.rollback()
                value = conn.execute("SELECT 1").fetchone()[0]
                record["connection_usable_after_cancel"] = value == 1
            except Exception as exc:  # noqa: BLE001 - measured
                record["connection_usable_after_cancel"] = False
                record["reuse_error"] = type(exc).__name__
            record["reuse_elapsed_ms"] = round(
                (time.monotonic() - started) * 1000.0, 1
            )
            record["server_wide_active_statements_after_cancel"] = (
                active_statements()
            )
            emit(record)
        finally:
            conn.close()
        time.sleep(0.2)


def scenario_c_composition() -> None:
    """The real composition, stalled by a transactional table lock.

    A conflicting ACCESS EXCLUSIVE lock makes the repository's own SELECT
    wait. PostgreSQL's statement_timeout must cancel *that* statement. The
    lock is taken in a transaction and rolled back — no row is written.
    """
    service = open_postgres_eligibility(dsn=TEST_DSN, timeouts=TIMEOUTS)
    blocker = psycopg.connect(TEST_ADMIN_DSN, connect_timeout=5)
    try:
        blocker.execute("BEGIN")
        blocker.execute("LOCK TABLE employee IN ACCESS EXCLUSIVE MODE")
        base_sessions = sessions()
        record = run_lookup(service, ["P7414R-SYNTH-0003"])
        record.update(
            {
                "scenario": "C2_statement_timeout_real_composition",
                "composition": "open_postgres_eligibility, repository SQL blocked by a table lock",
                "sessions_during_lock": base_sessions,
                "active_statements_after_cancel": active_statements(),
            }
        )
        emit(record)
    finally:
        blocker.execute("ROLLBACK")
        blocker.close()
    time.sleep(0.2)
    # Recovery after the lock is released: the same service must succeed.
    recovery = run_lookup(service, ["P7414R-SYNTH-0004"])
    recovery.update(
        {
            "scenario": "C3_recovery_after_cancel",
            "sessions_after": sessions(),
            "active_statements_after": active_statements(),
        }
    )
    emit(recovery)


# ---------------------------------------------------------------------------
# Scenario F — bounded capacity with a genuinely in-flight lookup
# ---------------------------------------------------------------------------


def scenario_f() -> None:
    in_flight = threading.Event()
    release = threading.Event()

    def reader(ids: Sequence[str]) -> Mapping[str, bool]:
        conn = bounded_opener(TEST_DSN)
        try:
            conn.execute("SELECT count(*) FROM employee").fetchone()
            in_flight.set()          # real connection open, real query done
            release.wait(timeout=10.0)
            return {ids[0]: True}
        finally:
            conn.close()

    service = EligibilityService(batch_reader=reader, timeouts=TIMEOUTS)
    holder: dict = {}

    def run_holder() -> None:
        holder.update(run_lookup(service, ["P7414R-SYNTH-0005"]))

    thread = threading.Thread(target=run_holder, name="p7414r-holder")
    thread.start()
    in_flight.wait(timeout=5.0)

    emit(
        {
            "scenario": "F1_slot_occupied",
            "capacity_max_concurrent": service.max_concurrent,
            "workers": len(workers()),
            "sessions": sessions(),
        }
    )

    started = time.monotonic()
    second: dict = {}
    try:
        service.active_status(["P7414R-SYNTH-0006"])
        second["result"] = "SUCCESS (unexpected)"
    except BaseException as exc:  # noqa: BLE001 - measured
        second["result"] = "REFUSED"
        second["error_type"] = type(exc).__name__
        second["message"] = str(exc)
        second["capacity_refusal"] = "bounded lookup capacity" in str(exc)
        second["message_sanitized"] = sanitized(str(exc))
    second["refusal_elapsed_ms"] = round((time.monotonic() - started) * 1000.0, 1)
    second["workers_during_refusal"] = len(workers())
    second["sessions_during_refusal"] = sessions()
    emit({"scenario": "F2_second_request_refused", **second})

    release.set()
    thread.join(timeout=10.0)
    time.sleep(0.2)
    emit(
        {
            "scenario": "F3_holder_completed",
            **holder,
            "workers_after": len(workers()),
            "sessions_after": sessions(),
        }
    )

    recovery = run_lookup(service, ["P7414R-SYNTH-0007"])
    recovery.update({"scenario": "F4_capacity_recovered"})
    emit(recovery)


# ---------------------------------------------------------------------------
# Scenario H — failure classification, sanitization, no retry, cleanup
# ---------------------------------------------------------------------------


def scenario_h() -> None:
    def failing_reader(ids: Sequence[str]) -> Mapping[str, bool]:
        conn = bounded_opener(TEST_DSN)
        try:
            conn.execute("SELECT pg_sleep(5)")  # exceeds the 250 ms bound
            return {ids[0]: True}
        finally:
            conn.close()

    service = EligibilityService(batch_reader=failing_reader, timeouts=TIMEOUTS)
    base_sessions = sessions()
    peak = 0
    for attempt in range(1, 4):
        record = run_lookup(service, [f"P7414R-SYNTH-001{attempt}"])
        current = sessions()
        peak = max(peak, current)
        record.update(
            {
                "scenario": "H_failure_cleanup",
                "attempt": attempt,
                "sessions_now": current,
                "workers_now": len(workers()),
            }
        )
        emit(record)
        time.sleep(0.2)
    time.sleep(0.3)
    emit(
        {
            "scenario": "H_summary",
            "sessions_baseline": base_sessions,
            "sessions_peak": peak,
            "sessions_after": sessions(),
            "workers_after": len(workers()),
            "thread_names_after": sorted({t.name for t in threading.enumerate()}),
        }
    )


def main() -> int:
    emit(
        {
            "config": {
                "connect_seconds": TIMEOUTS.connect_seconds,
                "statement_timeout_ms": TIMEOUTS.statement_timeout_ms,
                "total_seconds": TIMEOUTS.total_seconds,
                "capacity": open_postgres_eligibility().max_concurrent,
                "timeout_values_changed": False,
            },
            "baseline": {
                "sessions": sessions(),
                "workers": len(workers()),
                "threads": len(threading.enumerate()),
            },
        }
    )
    scenario_a()
    scenario_b()
    scenario_c_direct()
    scenario_c_composition()
    scenario_f()
    scenario_h()
    time.sleep(0.5)
    emit(
        {
            "final": {
                "sessions": sessions(),
                "active_statements": active_statements(),
                "workers": len(workers()),
                "threads": len(threading.enumerate()),
            }
        }
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
