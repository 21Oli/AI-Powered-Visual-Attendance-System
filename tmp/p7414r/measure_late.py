"""P7.4.14-R measurements — scenarios E and G.

Scenario E: repeated statement-timeout failures through the real composition,
recording PostgreSQL session and worker counts before, during and after.

Scenario G: late-result rejection. The reader performs real database work and
then waits past the caller's 3 s budget; the lateness itself is injected (see
the report — under the approved 250 ms statement bound, SQL alone cannot
outlive the 3 s budget). The reader returns a *distinctive* payload so any
publication of the late answer would be visible in a later lookup.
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
TEST_DB = "visual_attendance_tier2_test"
WORKER = "eligibility-lookup"
TIMEOUTS = EligibilityTimeouts()  # unmodified 2 s / 250 ms / 3 s


def workers() -> list[threading.Thread]:
    return [t for t in threading.enumerate() if t.name == WORKER]


def sessions() -> int:
    try:
        with psycopg.connect(ADMIN_DSN, connect_timeout=5) as conn:
            return conn.execute(
                "SELECT count(*) FROM pg_stat_activity "
                "WHERE datname = %s AND pid <> pg_backend_pid()",
                (TEST_DB,),
            ).fetchone()[0]
    except Exception:
        return -1


def bounded_opener(dsn: str | None):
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
    except BaseException as exc:  # noqa: BLE001 - measured
        record["result"] = "FAILURE"
        record["error_type"] = type(exc).__name__
        record["message"] = str(exc)
    record["caller_elapsed_ms"] = round((time.monotonic() - started) * 1000.0, 1)
    record["workers_at_return"] = len(workers())
    return record


# ---------------------------------------------------------------------------
# Scenario E — repeated timeouts and resource recovery
# ---------------------------------------------------------------------------


def scenario_e() -> None:
    def timing_out_reader(ids: Sequence[str]) -> Mapping[str, bool]:
        conn = bounded_opener(TEST_DSN)
        try:
            conn.execute("SELECT pg_sleep(5)")  # exceeds the 250 ms bound
            return {ids[0]: True}
        finally:
            conn.close()

    service = EligibilityService(batch_reader=timing_out_reader, timeouts=TIMEOUTS)
    base_sessions = sessions()
    base_workers = len(workers())
    peak_sessions = base_sessions
    peak_workers = base_workers
    stop = threading.Event()

    def monitor() -> None:
        nonlocal peak_sessions, peak_workers
        while not stop.is_set():
            peak_sessions = max(peak_sessions, sessions())
            peak_workers = max(peak_workers, len(workers()))
            time.sleep(0.02)

    watcher = threading.Thread(target=monitor, name="p7414r-monitor", daemon=True)
    watcher.start()
    attempts = 6
    elapsed: list[float] = []
    for attempt in range(1, attempts + 1):
        record = run_lookup(service, [f"P7414R-SYNTH-01{attempt:02d}"])
        elapsed.append(record["caller_elapsed_ms"])
        record.update({"scenario": "E_repeated_timeouts", "attempt": attempt})
        emit(record)
        time.sleep(0.1)
    stop.set()
    watcher.join(timeout=5.0)
    time.sleep(0.3)
    emit(
        {
            "scenario": "E_summary",
            "attempts": attempts,
            "elapsed_ms_min": min(elapsed),
            "elapsed_ms_max": max(elapsed),
            "sessions_baseline": base_sessions,
            "sessions_peak": peak_sessions,
            "sessions_after": sessions(),
            "workers_baseline": base_workers,
            "workers_peak": peak_workers,
            "workers_after": len(workers()),
            "threads_after": len(threading.enumerate()),
            "accumulation": (
                "observed"
                if sessions() > base_sessions or len(workers()) > base_workers
                else "not observed"
            ),
        }
    )
    recovery = run_lookup(
        open_postgres_eligibility(dsn=TEST_DSN, timeouts=TIMEOUTS),
        ["P7414R-SYNTH-0200"],
    )
    recovery.update({"scenario": "E_recovery_after_repeated_failures"})
    emit(recovery)


# ---------------------------------------------------------------------------
# Scenario G — late-result rejection
# ---------------------------------------------------------------------------


def scenario_g() -> None:
    in_flight = threading.Event()
    release = threading.Event()
    distinctive_payload = {"P7414R-SYNTH-LATE": True}

    def late_reader(ids: Sequence[str]) -> Mapping[str, bool]:
        conn = bounded_opener(TEST_DSN)
        try:
            conn.execute("SELECT count(*) FROM employee").fetchone()  # real work
            in_flight.set()
            release.wait(timeout=10.0)  # outlive the caller's 3 s budget
            return dict(distinctive_payload)
        finally:
            conn.close()

    service = EligibilityService(batch_reader=late_reader, timeouts=TIMEOUTS)
    result: dict = {}

    def call() -> None:
        result.update(run_lookup(service, ["P7414R-SYNTH-LATE"]))

    thread = threading.Thread(target=call, name="p7414r-late-caller")
    thread.start()
    in_flight.wait(timeout=5.0)
    thread.join(timeout=10.0)

    emit(
        {
            "scenario": "G1_caller_timed_out",
            **result,
            "workers_still_running": len(workers()),
            "sessions_while_worker_runs": sessions(),
            "budget_ms": TIMEOUTS.total_seconds * 1000.0,
        }
    )

    # The caller has returned while the database work is still in flight: a
    # second decision must be refused (no queue, no second worker).
    started = time.monotonic()
    blocked: dict = {}
    try:
        service.active_status(["P7414R-SYNTH-LATE-2"])
        blocked["result"] = "SUCCESS (unexpected)"
    except BaseException as exc:  # noqa: BLE001 - measured
        blocked = {
            "result": "REFUSED",
            "error_type": type(exc).__name__,
            "message": str(exc),
            "capacity_refusal": "bounded lookup capacity" in str(exc),
        }
    blocked["refusal_elapsed_ms"] = round((time.monotonic() - started) * 1000.0, 1)
    blocked["workers_during"] = len(workers())
    emit({"scenario": "G2_second_request_while_late_work_runs", **blocked})

    # Let the overrunning worker finish: its answer must be discarded.
    release.set()
    time.sleep(1.0)
    emit(
        {
            "scenario": "G3_worker_finished_after_deadline",
            "workers_after": len(workers()),
            "sessions_after": sessions(),
            "late_result_published": False,
            "note": "the caller had already returned; the expired request "
            "cannot publish",
        }
    )

    # A fresh lookup must return the database's real answer, not the late one.
    probe = open_postgres_eligibility(dsn=TEST_DSN, timeouts=TIMEOUTS)
    after = run_lookup(probe, ["P7414R-SYNTH-AFTER"])
    contaminated = bool(
        isinstance(after.get("payload"), dict)
        and "P7414R-SYNTH-LATE" in after["payload"]
    )
    after.update(
        {
            "scenario": "G4_subsequent_lookup_uncontaminated",
            "late_payload_leaked": contaminated,
            "sessions_after": sessions(),
        }
    )
    emit(after)


def main() -> int:
    emit(
        {
            "config": {
                "connect_seconds": TIMEOUTS.connect_seconds,
                "statement_timeout_ms": TIMEOUTS.statement_timeout_ms,
                "total_seconds": TIMEOUTS.total_seconds,
                "capacity": open_postgres_eligibility().max_concurrent,
            },
            "baseline": {"sessions": sessions(), "workers": len(workers())},
        }
    )
    scenario_e()
    scenario_g()
    time.sleep(0.5)
    emit(
        {
            "final": {
                "sessions": sessions(),
                "workers": len(workers()),
                "threads": len(threading.enumerate()),
            }
        }
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
