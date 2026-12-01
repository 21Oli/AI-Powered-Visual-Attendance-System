"""P7.4.14 preflight — read-only, sanitized. Prints no DSN, credential or row."""

from __future__ import annotations

import sys

sys.path.insert(0, ".")

from src.config import load_settings  # noqa: E402
from src.db import open_connection  # noqa: E402
from src.db_target import normalized_target_identity  # noqa: E402
from src.test_database_guard import GuardBlocked, verify_test_database  # noqa: E402

settings = load_settings()
app_ok = bool((settings.database_url or "").strip())
test_ok = bool((settings.test_database_url or "").strip())
print(f"[preflight] app_dsn_configured={app_ok}")
print(f"[preflight] test_dsn_configured={test_ok}")
print(f"[preflight] app_identity={normalized_target_identity(settings.database_url)}")
print(f"[preflight] test_identity={normalized_target_identity(settings.test_database_url)}")

try:
    target = verify_test_database(settings.database_url, settings.test_database_url)
except GuardBlocked as exc:
    print(f"[preflight] GUARD_BLOCKED reason={getattr(exc, 'reason', '?')} msg={exc}")
    raise SystemExit(2)

print(
    "[preflight] GUARD_READY "
    f"dbname={target.dbname} host={target.host} port={target.port} "
    f"system_identifier={target.system_identifier} "
    f"marker_schema_version={target.marker_schema_version} "
    f"ledger_schema_version={target.ledger_schema_version}"
)

conn = open_connection(settings.test_database_url)
try:
    with conn.cursor() as cur:
        cur.execute("SHOW statement_timeout")
        print(f"[env] statement_timeout_default={cur.fetchone()[0]}")
        cur.execute("SELECT current_database(), current_user, version()")
        dbname, role, version = cur.fetchone()
        print(f"[env] connected_db={dbname} role={role}")
        print(f"[env] server_version={version.split(',')[0]}")
        cur.execute("SHOW client_encoding")
        print(f"[env] client_encoding={cur.fetchone()[0]}")
        cur.execute("SHOW confirm_timeouts")
    conn.rollback()
finally:
    conn.close()
print("[env] connection_closed=True")
