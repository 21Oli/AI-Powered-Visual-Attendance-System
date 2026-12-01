"""P7.4.14 measurement — bounded-capacity exhaustion with a real in-flight connect.

No database is contacted: the in-flight operation is a real libpq connect to a
blackholed address, so the slot is genuinely occupied by a running driver call.
The exhaustion request is issued from a second thread while that connect is in
flight. No timeout value is changed.
"""

from __future__ import annotations

import json
import sys
import threading
import time

sys.path.insert(0, ".")

from src.eligibility import EligibilityTimeouts, open_postgres_eligibility  # noqa: E402

WORKER_NAME = "eligibility-lookup"
BLACKHOLE = "postgresql://p7414_probe@10.255.255.1:5432/p7414_probe"


def workers() -> list[threading.Thread]:
    return [t for t in threading.enumerate() if t.name == WORKER_NAME]


def main() -> int:
    service = open_postgres_eligibility(
        dsn=BLACKHOLE, timeouts=EligibilityTimeouts()
    )
    first: dict[str, object] = {}
    peak = 0
    stop = threading.Event()

    def run_first() -> None:
        started = time.monotonic()
        try:
            service.active_status(["P7414-SYNTHETIC-0003"])
            first["result"] = "SUCCESS"
        except BaseException as exc:  # noqa: BLE001 - measured
            first["error_type"] = type(exc).__name__
            first["message"] = str(exc)
        first["elapsed_ms"] = round((time.monotonic() - started) * 1000.0, 1)

    def monitor() -> None:
        nonlocal peak
        while not stop.is_set():
            peak = max(peak, len(workers()))
            time.sleep(0.005)

    holder = threading.Thread(target=run_first, name="p7414-holder")
    watcher = threading.Thread(target=monitor, name="p7414-monitor", daemon=True)
    holder.start()
    watcher.start()

    # Wait until the connect is genuinely in flight (worker exists).
    deadline = time.monotonic() + 1.0
    while not workers() and time.monotonic() < deadline:
        time.sleep(0.005)

    print(
        json.dumps(
            {
                "phase": "slot_occupied",
                "workers": len(workers()),
                "capacity_max_concurrent": service.max_concurrent,
            }
        )
    )

    started = time.monotonic()
    try:
        service.active_status(["P7414-SYNTHETIC-0004"])
        second: dict[str, object] = {"result": "SUCCESS"}
    except BaseException as exc:  # noqa: BLE001 - measured
        second = {"error_type": type(exc).__name__, "message": str(exc)}
    second["elapsed_ms"] = round((time.monotonic() - started) * 1000.0, 1)
    second["phase"] = "second_request_while_occupied"
    print(json.dumps(second))

    holder.join(timeout=10.0)
    stop.set()
    watcher.join(timeout=5.0)
    print(json.dumps({"phase": "first_request", **first}))
    time.sleep(0.3)
    print(
        json.dumps(
            {
                "phase": "after",
                "workers": len(workers()),
                "peak_workers": peak,
                "threads": len(threading.enumerate()),
            }
        )
    )

    # Recovery: the slot must be usable again.
    recovered: dict[str, object] = {}
    started = time.monotonic()
    try:
        service.active_status(["P7414-SYNTHETIC-0005"])
        recovered["result"] = "SUCCESS"
    except BaseException as exc:  # noqa: BLE001 - measured
        recovered = {"error_type": type(exc).__name__, "message": str(exc)}
    recovered["elapsed_ms"] = round((time.monotonic() - started) * 1000.0, 1)
    recovered["phase"] = "recovery_request"
    recovered["capacity_refusal"] = "bounded lookup capacity" in str(
        recovered.get("message", "")
    )
    print(json.dumps(recovered))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
