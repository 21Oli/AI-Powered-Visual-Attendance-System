"""P7.4.14-R provisioning for the checkpoint-owned disposable test cluster.

The cluster is brand new (this checkpoint ran ``initdb`` into the system temp
folder) and listens on loopback only. Everything created here belongs to this
checkpoint and is destroyed with the cluster's temp directory.

Provisioning steps, each idempotent-safe on a fresh cluster:

1. least-privilege runtime role ``attendance_tier2_runtime`` (no CREATE, no
   ALTER, no superuser);
2. database ``visual_attendance_tier2_test`` owned by the cluster admin;
3. the project's real migrations applied through the real executor
   (``src.db_migrate.migrate`` + ``PsycopgMigrationExecutor``) so the ledger
   (``schema_version``) exists with the shipped versions;
4. the guard's approved marker table ``_phase3_test_guard`` with exactly one
   row carrying the approved literal and ``schema_version`` = the ledger's
   ``MAX(version)`` (the guard cross-checks those two values);
5. read-only privileges for the runtime role.

No password is set anywhere: the cluster was initialised with ``trust`` auth
for loopback only, so no credential exists to leak. Nothing here touches an
existing database, volume or service.
"""

from __future__ import annotations

import sys

sys.path.insert(0, ".")

import psycopg  # noqa: E402

from src.db_migrate import LEDGER_TABLE, migrate  # noqa: E402
from src.db_migrate_executor import PsycopgMigrationExecutor  # noqa: E402
from src.test_database_guard import (  # noqa: E402
    GUARD_MARKER_TABLE,
    GUARD_MARKER_VALUE,
)

HOST = "127.0.0.1"
PORT = 55433
ADMIN = "p7414r_admin"
TEST_DB = "visual_attendance_tier2_test"
RUNTIME_ROLE = "attendance_tier2_runtime"

ADMIN_DSN = f"postgresql://{ADMIN}@{HOST}:{PORT}/postgres"
TEST_ADMIN_DSN = f"postgresql://{ADMIN}@{HOST}:{PORT}/{TEST_DB}"


def _create_role_and_database() -> None:
    with psycopg.connect(ADMIN_DSN, autocommit=True) as conn:
        exists = conn.execute(
            "SELECT 1 FROM pg_roles WHERE rolname = %s", (RUNTIME_ROLE,)
        ).fetchone()
        if not exists:
            conn.execute(
                f"CREATE ROLE {RUNTIME_ROLE} LOGIN NOSUPERUSER NOCREATEDB "
                "NOCREATEROLE NOINHERIT"
            )
        conn.execute(
            "SELECT pg_catalog.set_config('search_path', '', false)"
        )
        db_exists = conn.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (TEST_DB,)
        ).fetchone()
        if not db_exists:
            conn.execute(f'CREATE DATABASE "{TEST_DB}" OWNER {ADMIN}')
    print(f"[provision] role_and_database_ready dbname={TEST_DB} role={RUNTIME_ROLE}")


def _apply_migrations() -> dict[str, object]:
    outcome = migrate(PsycopgMigrationExecutor(dsn=TEST_ADMIN_DSN))
    print(
        "[provision] migrations_applied "
        f"applied={list(outcome.applied_versions)} "
        f"current_version={outcome.current_version}"
    )
    return {
        "applied": list(outcome.applied_versions),
        "current_version": outcome.current_version,
    }


def _establish_marker() -> int:
    """Create the guard marker row; returns the schema version it records."""
    with psycopg.connect(TEST_ADMIN_DSN, autocommit=True) as conn:
        ledger_version = conn.execute(
            f"SELECT MAX(version) FROM {LEDGER_TABLE}"
        ).fetchone()[0]
        if ledger_version is None:
            raise SystemExit("[provision] ledger empty after migrations; refusing")
        conn.execute(
            f"CREATE TABLE IF NOT EXISTS {GUARD_MARKER_TABLE} ("
            "marker TEXT NOT NULL UNIQUE, "
            "created_at TIMESTAMPTZ NOT NULL, "
            "schema_version INTEGER NOT NULL)"
        )
        conn.execute(f"DELETE FROM {GUARD_MARKER_TABLE}")
        conn.execute(
            f"INSERT INTO {GUARD_MARKER_TABLE} (marker, created_at, schema_version) "
            "VALUES (%s, now(), %s)",
            (GUARD_MARKER_VALUE, ledger_version),
        )
        # Runtime role: read-only access to everything the guard and the
        # eligibility query need. No CREATE/ALTER/DELETE privileges.
        conn.execute(f"GRANT CONNECT ON DATABASE \"{TEST_DB}\" TO {RUNTIME_ROLE}")
        conn.execute(f"GRANT USAGE ON SCHEMA public TO {RUNTIME_ROLE}")
        conn.execute(
            f"GRANT SELECT ON ALL TABLES IN SCHEMA public TO {RUNTIME_ROLE}"
        )
        for function in (
            "pg_control_system()",
            "pg_control_checkpoint()",
            "pg_control_recovery()",
        ):
            try:
                conn.execute(
                    f"GRANT EXECUTE ON FUNCTION {function} TO {RUNTIME_ROLE}"
                )
            except Exception as exc:  # pragma: no cover - version dependent
                print(
                    "[provision] note: could not grant "
                    f"{function} ({type(exc).__name__})"
                )
        try:
            conn.execute(f"GRANT pg_monitor TO {RUNTIME_ROLE}")
        except Exception as exc:  # pragma: no cover - version dependent
            print(f"[provision] note: no pg_monitor grant ({type(exc).__name__})")
    print(f"[provision] marker_established schema_version={ledger_version}")
    return int(ledger_version)


def main() -> int:
    _create_role_and_database()
    _apply_migrations()
    version = _establish_marker()
    print(f"[provision] done marker_schema_version={version}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
