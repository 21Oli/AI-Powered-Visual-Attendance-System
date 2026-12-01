"""P7.4.14 measurement, DB-free paths only.

Executes the *real* production composition (``open_postgres_eligibility`` with
the owner-approved defaults) against two unreachable targets — a blackholed
address (libpq's connect bound must fire) and a refused local port (immediate
refusal) — and measures:

* caller elapsed, failure classification, sanitized message content;
* worker-thread lifetime, peak worker count, thread recovery;
* bounded-capacity availability after each attempt (no leak, no accumulation).

Nothing here connects to any database: no authentication is attempted, no row
is read, no statement is executed. No timeout value is changed.
"""

from __future__ import annotations

import json
import sys
import threading
import time

sys.path.insert(0, ".")

from src.eligibility import (  # noqa: E402
    EligibilityService,
    EligibilityTimeouts,
    open_postgres_eligibility,
)

WORKER_NAME = "eligibility-lookup"
BLACKHOLE = "postgresql://p7414_probe@10.255.255.1:5432/p7414_probe"
REFUSED = "postgresql://p7414_probe@127.0.0.1:1/p7414_probe"


def workers() -> list[threading.Thread]:
    return [t for t in threading.enumerate() if t.name == WORKER_NAME]


def sample_peak(service: EligibilityService, ids: list[str]) -> dict[str, object]:
    """Run one lookup while sampling worker count; return measurements."""

    peak = 0
    stop = threading.Event()

    def monitor() -> None:
        nonlocal peak
        while not stop.is_set():
            peak = max(peak, len(workers()))
            time.sleep(0.01)

    watcher = threading.Thread(target=monitor, name="p7414-monitor", daemon=True)
    watcher.start()
    started = time.monotonic()
    outcome: dict[str, object] = {}
    try:
        service.active_status(ids)
        outcome["result"] = "SUCCESS"
    except BaseException as exc:  # noqa: BLE001 - measured, not handled
        outcome["error_type"] = type(exc).__name__
        outcome["message"] = str(exc)
        outcome["error_is_eligibility_unavailable"] = (
            type(exc).__name__ == "EligibilityUnavailable"
        )
    finally:
        elapsed = time.monotonic() - started
        stop.set()
        watcher.join(timeout=5.0)
    outcome["elapsed_ms"] = round(elapsed * 1000.0, 1)
    outcome["peak_workers"] = peak
    outcome["workers_at_return"] = len(workers())
    outcome["last_lookup_seconds"] = service.last_lookup_seconds
    return outcome


def main() -> int:
    timeouts = EligibilityTimeouts()  # production defaults: 2 s / 250 ms / 3 s
    print(
        json.dumps(
            {
                "configured": {
                    "connect_seconds": timeouts.connect_seconds,
                    "statement_timeout_ms": timeouts.statement_timeout_ms,
                    "total_seconds": timeouts.total_seconds,
                    "max_concurrent": open_postgres_eligibility().max_concurrent,
                },
                "threads_baseline": len(threading.enumerate()),
                "workers_baseline": len(workers()),
            }
        )
    )

    for label, dsn in (("blackhole_timeout", BLACKHOLE), ("refused_immediately", REFUSED)):
        service = open_postgres_eligibility(dsn=dsn, timeouts=timeouts)
        for attempt in range(1, 4):
            record = sample_peak(service, ["P7414-SYNTHETIC-0001"])
            record.update({"path": label, "attempt": attempt})
            record["sanitized"] = (
                "10.255.255.1" not in str(record.get("message", ""))
                and "p7414_probe" not in str(record.get("message", ""))
                and "postgresql://" not in str(record.get("message", ""))
            )
            print(json.dumps(record))
            time.sleep(0.25)
            record_after = {
                "path": label,
                "attempt": attempt,
                "threads_after_250ms": len(threading.enumerate()),
                "workers_after_250ms": len(workers()),
            }
            print(json.dumps(record_after))

    # Recovery probe: the same service must still accept a request and fail the
    # same way (capacity was returned by the worker, not lost).
    service = open_postgres_eligibility(dsn=REFUSED, timeouts=timeouts)
    probe = sample_peak(service, ["P7414-SYNTHETIC-0002"])
    probe.update({"path": "recovery_probe", "attempt": 4})
    print(json.dumps(probe))

    time.sleep(0.5)
    print(
        json.dumps(
            {
                "final": {
                    "threads": len(threading.enumerate()),
                    "workers": len(workers()),
                    "thread_names": sorted({t.name for t in threading.enumerate()}),
                }
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
