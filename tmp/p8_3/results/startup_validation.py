"""P8.3 area D: loopback startup, fail-safe refusals, single-instance guard.

No database is contacted: every case either exits before connection (typed
configuration/schema refusal), or never serves. The only server path that
would need PostgreSQL is recorded as NOT TESTED in the report, because no
disposable PostgreSQL instance is available (Docker daemon unused; the local
5432 instance is not disposable and was not touched).

``DATA_DIR``/``LOG_DIR`` are absolute paths under ``tmp/p8_3/startup`` so no
lock file or log is ever written into the snapshot or the real ``data/``.
"""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SNAPSHOT = BASE / "snapshot"
PYTHON = BASE / "environment" / "venv" / "Scripts" / "python.exe"
STARTUP = BASE / "startup"
DATA_DIR = STARTUP / "data"
LOG_DIR = STARTUP / "logs"
READY = STARTUP / "guard_ready.flag"
RELEASE = STARTUP / "guard_release.flag"
GUARD_SCRIPT = BASE / "results" / "_guard_holder.py"
CHECKS: list[dict[str, object]] = []

HOLDER = r'''
import os, sys, time
from pathlib import Path
sys.path.insert(0, os.getcwd())
from src.config import AppSettings
from src.api_guard import acquire_startup_guard
settings = AppSettings(data_dir=Path(os.environ["P83_DATA_DIR"]), app_env="testing")
with acquire_startup_guard(settings):
    print("GUARD HELD", flush=True)
    Path(os.environ["P83_READY"]).write_text("ready", encoding="utf-8")
    deadline = time.time() + 60
    while not Path(os.environ["P83_RELEASE"]).exists() and time.time() < deadline:
        time.sleep(0.2)
print("GUARD RELEASED", flush=True)
'''


def env(extra: dict[str, str] | None = None) -> dict[str, str]:
    cleaned = {k: v for k, v in os.environ.items()}
    for key in (
        "ATTENDANCE_DATABASE_URL",
        "ATTENDANCE_TEST_DATABASE_URL",
        "ATTENDANCE_TIER2_OPT_IN",
        "ATTENDANCE_TRUSTED_ORIGINS",
        "ATTENDANCE_ALLOW_NON_LOOPBACK_BIND",
        "API_HOST",
        "API_PORT",
        "APP_ENV",
        "DEBUG",
        "DATA_DIR",
        "LOG_DIR",
    ):
        cleaned.pop(key, None)
    cleaned["PYTHON_DOTENV_DISABLED"] = "1"
    cleaned["PYTHONPATH"] = str(SNAPSHOT)
    cleaned["DATA_DIR"] = str(DATA_DIR)
    cleaned["LOG_DIR"] = str(LOG_DIR)
    if extra:
        cleaned.update(extra)
    return cleaned


def run(args: list[str], extra: dict[str, str] | None = None, timeout: int = 90):
    started = time.monotonic()
    proc = subprocess.run(
        args, cwd=str(SNAPSHOT), env=env(extra), capture_output=True,
        text=True, timeout=timeout,
    )
    return proc, round(time.monotonic() - started, 3)


def check(name: str, passed: bool, detail: object = None) -> None:
    CHECKS.append({"check": name, "passed": bool(passed), "detail": detail})
    print(f"[{'PASS' if passed else 'FAIL'}] {name}" + (f" :: {detail}" if detail is not None else ""))


def port_open(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def main() -> int:
    if not PYTHON.exists():
        print(f"missing isolated interpreter {PYTHON}", file=sys.stderr)
        return 1
    STARTUP.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    GUARD_SCRIPT.write_text(HOLDER, encoding="utf-8")

    entry = [str(PYTHON), "tools/run_api.py"]

    # S1: validated loopback bind
    proc, seconds = run(entry + ["--print-bind"])
    check("S1 --print-bind uses the validated loopback default",
          proc.returncode == 0 and proc.stdout.strip() == "bind: 127.0.0.1:8000",
          {"exit": proc.returncode, "stdout": proc.stdout.strip()})

    # S2: non-loopback refused, value not echoed
    proc, _ = run(entry + ["--print-bind"], {"API_HOST": "0.0.0.0"})
    check("S2 non-loopback API_HOST refused at configuration load (exit 2)",
          proc.returncode == 2 and "invalid configuration" in proc.stderr
          and "0.0.0.0" not in proc.stderr,
          {"exit": proc.returncode, "stderr": proc.stderr.strip()})

    # S3: invalid port refused, value not echoed
    proc, _ = run(entry + ["--print-bind"], {"API_PORT": "abc"})
    check("S3 invalid API_PORT refused with a sanitized message (exit 2)",
          proc.returncode == 2 and "invalid configuration" in proc.stderr
          and "abc" not in proc.stderr,
          {"exit": proc.returncode})

    # S4: serving without DSNs fails closed, sanitized typed code
    proc, seconds = run(entry, timeout=90)
    check("S4 serving without DSNs refused (exit 4, typed code, no traceback)",
          proc.returncode == 4 and "DATABASE_CONFIGURATION_INVALID" in proc.stderr
          and "Traceback" not in proc.stderr,
          {"exit": proc.returncode, "seconds": seconds,
           "stderr": proc.stderr.strip().splitlines()[:2]})

    # S5: malformed DSN with a secret marker never echoed
    malformed = "not-a-dsn://synthetic_user:SYNTHETIC_SECRET_MARKER@nohost"
    proc, _ = run(entry, {
        "ATTENDANCE_DATABASE_URL": malformed,
        "ATTENDANCE_TEST_DATABASE_URL": malformed + "-test",
    })
    check("S5 malformed DSN refused without echoing the DSN or secret marker",
          proc.returncode == 4 and "SYNTHETIC_SECRET_MARKER" not in (proc.stdout + proc.stderr)
          and "DATABASE_" in proc.stderr,
          {"exit": proc.returncode, "stderr": proc.stderr.strip().splitlines()[:2]})

    # S6: identical application/test targets refused before connection
    same = "postgresql://synthetic:pw@127.0.0.1:1/synthetic_db"
    proc, _ = run(entry, {
        "ATTENDANCE_DATABASE_URL": same,
        "ATTENDANCE_TEST_DATABASE_URL": same,
    })
    check("S6 identical application/test database targets refused (exit 4)",
          proc.returncode == 4 and "TEST_DATABASE_TARGET_REJECTED" in proc.stderr,
          {"exit": proc.returncode, "stderr": proc.stderr.strip().splitlines()[:1]})

    # S7: single-instance startup guard contention
    if READY.exists():
        READY.unlink()
    if RELEASE.exists():
        RELEASE.unlink()
    holder = subprocess.Popen(
        [str(PYTHON), str(GUARD_SCRIPT)],
        cwd=str(SNAPSHOT),
        env=env({"P83_DATA_DIR": str(DATA_DIR), "P83_READY": str(READY),
                 "P83_RELEASE": str(RELEASE)}),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    deadline = time.time() + 30
    while time.time() < deadline and not READY.exists():
        if holder.poll() is not None:
            break
        time.sleep(0.2)
    holder_ready = READY.exists()
    contended, seconds = (None, None)
    if holder_ready:
        contended, seconds = run(entry, timeout=60)
        check("S7b second process refused by the startup guard (exit 3, not 4)",
              contended.returncode == 3 and "startup guard" in contended.stderr.lower(),
              {"exit": contended.returncode, "seconds": seconds,
               "stderr": contended.stderr.strip()})
    check("S7a guard holder acquired the single-instance lock", holder_ready,
          {"holder_exit": holder.poll()})
    RELEASE.write_text("release", encoding="utf-8")
    try:
        holder_out, holder_err = holder.communicate(timeout=30)
    except subprocess.TimeoutExpired:
        holder.kill()
        holder_out, holder_err = holder.communicate()
    check("S7c guard holder released and exited cleanly",
          holder.returncode == 0 and "GUARD RELEASED" in (holder_out or ""),
          {"exit": holder.returncode, "stderr": (holder_err or "").strip()})

    # S8: no listener left behind, no orphan process
    check("S8 no listener on 8000 after all startup attempts", not port_open(8000))
    check("S8 no listener on 3100 after all startup attempts", not port_open(3100))

    results = {
        "checks": CHECKS,
        "full_serving_startup": {
            "status": "NOT TESTED",
            "reason": (
                "The startup schema gate requires a PostgreSQL application "
                "database whose migration ledger matches migrations/*.sql. "
                "No disposable PostgreSQL instance was available (Docker "
                "daemon not running; the local 5432 instance belongs to the "
                "owner and is not disposable). No database was contacted."
            ),
        },
    }
    (BASE / "results" / "startup_validation.json").write_text(
        json.dumps(results, indent=2, sort_keys=True), encoding="utf-8"
    )
    failures = sum(1 for item in CHECKS if not item["passed"])
    print(f"\nchecks={len(CHECKS)} failures={failures}")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
