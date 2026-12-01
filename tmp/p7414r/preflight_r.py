"""P7.4.14-R preflight — read-only, sanitized.

Verifies the checkpoint-owned disposable target through the real approval
authority (``src.test_database_guard.verify_test_database``) and prints only
booleans and ``(dbname, host, port)`` identities. It never prints a DSN, a
credential, or a row value.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, ".")

from src.config import load_settings  # noqa: E402
from src.db import open_connection  # noqa: E402
from src.db_target import normalized_target_identity  # noqa: E402
from src.test_database_guard import GuardBlocked, verify_test_database  # noqa: E402

settings = load_settings()
app_dsn = settings.database_url
test_dsn = os.environ.get("ATTENDANCE_TEST_DATABASE_URL") or settings.test_database_url

print(f"[preflight] app_dsn_configured={bool((app_dsn or '').strip())}")
print(f"[preflight] test_dsn_configured={bool((test_dsn or '').strip())}")
print(f"[preflight] test_dsn_from={'env_override' if os.environ.get('ATTENDANCE_TEST_DATABASE_URL') else 'settings'}")
print(f"[preflight] app_identity={normalized_target_identity(app_dsn)}")
print(f"[preflight] test_identity={normalized_target_identity(test_dsn)}")

try:
    target = verify_test_database(app_dsn, test_dsn)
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

conn = open_connection(test_dsn)
try:
    with conn.cursor() as cur:
        cur.execute("SELECT current_database(), current_user")
        dbname, role = cur.fetchone()
        print(f"[env] connected_db={dbname} role={role}")
        cur.execute("SHOW server_version")
        print(f"[env] server_version={cur.fetchone()[0]}")
        cur.execute("SHOW statement_timeout")
        print(f"[env] statement_timeout_default={cur.fetchone()[0]}")
        cur.execute("SHOW listen_addresses")
        print(f"[env] listen_addresses={cur.fetchone()[0]}")
        cur.execute("SHOW port")
        print(f"[env] port={cur.fetchone()[0]}")
        cur.execute("SELECT pg_backend_pid()")
        print(f"[env] backend_pid_verified={bool(cur.fetchone()[0])}")
        cur.execute("SELECT count(*) FROM employee")
        print(f"[env] employee_rows={cur.fetchone()[0]} (synthetic-only schema)")
        cur.execute("SELECT count(*) FROM schema_version")
        print(f"[env] ledger_rows={cur.fetchone()[0]}")
    conn.rollback()
finally:
    conn.close()
print("[env] connection_closed=True")
