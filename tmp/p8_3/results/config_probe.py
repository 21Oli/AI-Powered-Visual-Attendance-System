"""P8.3 area C: configuration validation probe (synthetic values only).

Each case runs in a fresh interpreter so ``src.config``'s import-time
``SETTINGS`` cannot leak between cases. The child environment is scrubbed of
every real ATTENDANCE_*/API_*/APP_ENV value and ``PYTHON_DOTENV_DISABLED=1``
is set, so no local ``.env`` can supply a value. No DSN is ever connected to
and no secret value is printed.

Run with the isolated environment:
    tmp/p8_3/environment/venv/Scripts/python.exe tmp/p8_3/results/config_probe.py
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SNAPSHOT = BASE / "snapshot"
PYTHON = BASE / "environment" / "venv" / "Scripts" / "python.exe"
RESULTS = BASE / "results"

CHILD = r'''
import json, os, sys
sys.path.insert(0, os.getcwd())
out = {"case": os.environ.get("P83_CASE", "")}
try:
    from src.config import load_settings
    settings = load_settings()
    env_after = [k for k in os.environ if k.startswith(("ATTENDANCE_", "API_", "APP_ENV", "DEBUG", "DATA_DIR", "LOG_DIR"))]
    out.update(
        ok=True,
        app_env=settings.app_env,
        debug=settings.debug,
        api_host=settings.api_host,
        api_port=settings.api_port,
        database_url_present=settings.database_url is not None,
        test_database_url_present=settings.test_database_url is not None,
        trusted_origins=list(settings.login_trusted_origins or ()),
        cookie_secure=settings.session_cookie_secure,
        data_dir=str(settings.data_dir),
        data_dir_under_cwd=str(settings.data_dir).startswith(os.getcwd()),
        attendance_env_keys=sorted(env_after),
    )
except BaseException as exc:  # import-time validation is the failure mode
    out.update(ok=False, error_type=type(exc).__name__, error_message=str(exc))
print(json.dumps(out))
'''

CASES: list[tuple[str, dict[str, str], str]] = [
    ("defaults_clean", {}, "defaults: development loopback, no DSNs, dev origin"),
    ("production_defaults", {"APP_ENV": "production"}, "production: Secure cookie, empty origins (fail closed)"),
    ("invalid_app_env", {"APP_ENV": "prod"}, "invalid APP_ENV rejected"),
    ("invalid_debug", {"DEBUG": "maybe"}, "invalid strict boolean rejected"),
    ("invalid_port_text", {"API_PORT": "abc"}, "non-integer port rejected"),
    ("invalid_port_range", {"API_PORT": "70000"}, "out-of-range port rejected"),
    ("non_loopback_rejected", {"API_HOST": "0.0.0.0"}, "non-loopback bind rejected by default"),
    ("non_loopback_opt_in", {"API_HOST": "0.0.0.0", "ATTENDANCE_ALLOW_NON_LOOPBACK_BIND": "1"}, "explicit opt-in accepted"),
    ("invalid_opt_in_value", {"ATTENDANCE_ALLOW_NON_LOOPBACK_BIND": "maybe"}, "invalid opt-in value rejected"),
    ("hostname_rejected", {"API_HOST": "example.com"}, "bare hostname rejected"),
    ("duplicate_origins", {"ATTENDANCE_TRUSTED_ORIGINS": "https://a.example.com,https://a.example.com/"}, "duplicate origin after canonicalisation rejected"),
    ("origin_with_path", {"ATTENDANCE_TRUSTED_ORIGINS": "https://a.example.com/app"}, "origin with path rejected"),
    ("empty_origins_production", {"APP_ENV": "production", "ATTENDANCE_TRUSTED_ORIGINS": ""}, "explicitly empty origins accepted as fail-closed"),
    ("dsn_whitespace_only", {"ATTENDANCE_DATABASE_URL": "   ", "ATTENDANCE_TEST_DATABASE_URL": " "}, "whitespace-only DSN means unset"),
    ("dsn_present_synthetic", {"ATTENDANCE_DATABASE_URL": "postgresql://synthetic_user:SYNTHETIC_MARKER@127.0.0.1:5432/synthetic_db"}, "synthetic DSN resolved, never connected"),
    ("secret_not_in_error", {"API_PORT": "notaport", "ATTENDANCE_DATABASE_URL": "postgresql://synthetic_user:SYNTHETIC_MARKER@127.0.0.1:5432/synthetic_db"}, "validation error contains no DSN value"),
    ("invalid_bound_after_scrub", {"ATTENDANCE_TIER2_OPT_IN": "0"}, "tier-2 opt-in has no effect on app settings"),
]

SCRUB = (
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
)


def child_env(case: str, overrides: dict[str, str]) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in SCRUB}
    env["PYTHON_DOTENV_DISABLED"] = "1"
    env["PYTHONPATH"] = str(SNAPSHOT)
    env["P83_CASE"] = case
    env.update(overrides)
    return env


def main() -> int:
    if not PYTHON.exists():
        print(f"isolated interpreter missing: {PYTHON}", file=sys.stderr)
        return 1
    script = RESULTS / "_config_child.py"
    script.write_text(CHILD, encoding="utf-8")

    rows = []
    failures = 0
    for case, overrides, description in CASES:
        proc = subprocess.run(
            [str(PYTHON), str(script)],
            cwd=str(SNAPSHOT),
            env=child_env(case, overrides),
            capture_output=True,
            text=True,
            timeout=120,
        )
        record: dict[str, object] = {
            "case": case,
            "description": description,
            "exit_code": proc.returncode,
            "stdout": proc.stdout.strip(),
            "stderr": proc.stderr.strip(),
        }
        try:
            record["result"] = json.loads(proc.stdout.strip().splitlines()[-1])
        except Exception:
            record["result"] = None
        rows.append(record)

        # Expectations, stated explicitly per case.
        result = record["result"] or {}
        ok = result.get("ok")
        expected: dict[str, tuple[bool, str]] = {
            "defaults_clean": (ok is True and result.get("api_host") == "127.0.0.1"
                               and result.get("api_port") == 8000
                               and result.get("database_url_present") is False
                               and result.get("test_database_url_present") is False
                               and result.get("trusted_origins") == ["http://localhost:3000"]
                               and result.get("cookie_secure") is False, "ok"),
            "production_defaults": (ok is True and result.get("trusted_origins") == []
                                    and result.get("cookie_secure") is True, "ok"),
            "invalid_app_env": (ok is False and result.get("error_type") == "ConfigError", "refused"),
            "invalid_debug": (ok is False and result.get("error_type") == "ConfigError", "refused"),
            "invalid_port_text": (ok is False and result.get("error_type") == "ConfigError", "refused"),
            "invalid_port_range": (ok is False and result.get("error_type") == "ConfigError", "refused"),
            "non_loopback_rejected": (ok is False and result.get("error_type") == "ConfigError", "refused"),
            "non_loopback_opt_in": (ok is True and result.get("api_host") == "0.0.0.0", "ok"),
            "invalid_opt_in_value": (ok is False and result.get("error_type") == "ConfigError", "refused"),
            "hostname_rejected": (ok is False and result.get("error_type") == "ConfigError", "refused"),
            "duplicate_origins": (ok is False and result.get("error_type") == "ConfigError", "refused"),
            "origin_with_path": (ok is False and result.get("error_type") == "ConfigError", "refused"),
            "empty_origins_production": (ok is True and result.get("trusted_origins") == [], "ok"),
            "dsn_whitespace_only": (ok is True and result.get("database_url_present") is False
                                    and result.get("test_database_url_present") is False, "ok"),
            "dsn_present_synthetic": (ok is True and result.get("database_url_present") is True, "ok"),
            "secret_not_in_error": (ok is False and "SYNTHETIC_MARKER" not in str(result.get("error_message", "")), "refused-sanitized"),
            "invalid_bound_after_scrub": (ok is True and result.get("app_env") == "development", "ok"),
        }
        passed, expected_label = expected[case]
        record["expected"] = expected_label
        record["passed"] = bool(passed)
        if not passed:
            failures += 1
        print(f"[{'PASS' if passed else 'FAIL'}] {case}: {description}")
        print(f"       -> {record['result']}")

    (RESULTS / "config_probe.json").write_text(
        json.dumps(rows, indent=2, sort_keys=True), encoding="utf-8"
    )
    print(f"\ncases={len(CASES)} failures={failures}")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
