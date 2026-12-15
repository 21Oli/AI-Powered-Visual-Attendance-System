#!/usr/bin/env python
"""Idempotent PostgreSQL initialization for a delivered deployment.

Purpose
-------
One operator-controlled, repeatable step that prepares a PostgreSQL instance
for the application, on a fresh volume **and** on an already initialized one:

1. ensure the two least-privilege roles exist
   (``attendance_migrator`` — DDL only; ``attendance_app`` — DML only);
2. set their attributes and passwords to the current environment values;
3. grant schema/database rights: the migration role may create objects, the
   application role may only use them;
4. install default privileges so future migrations' new tables are usable by
   the application role without a follow-up grant;
5. run the existing, unmodified migration runner
   (:mod:`src.db_migrate` / :mod:`tools.run_migrations`) with the **migration**
   DSN, so the ledger and every table are owned by the migration role;
6. re-grant the exact application privileges on the tables that now exist.

Safety contract
---------------
* Re-runnable: every statement is written to be a no-op when the target state
  already holds. Nothing is dropped, truncated or overwritten.
* Never relies on the PostgreSQL image's ``/docker-entrypoint-initdb.d``
  scripts, which run only when the data directory is empty. This tool runs on
  every deployment start, so an existing volume is handled the same way.
* No credential is ever printed: output carries role names, table names and
  migration version numbers only. Secrets are read from the environment and
  passed to the driver as parameters, never as shell arguments.
* Placeholder passwords (``CHANGE_ME``) are refused before any connection.
* Forward-only: migrations are applied by the existing runner, never invented
  here, and a failed migration aborts the step (and therefore the backend).
* Legacy ownership: an object in the managed table set that is still owned by
  the bootstrap superuser is transferred to the migration role, so later
  migrations can alter it. Only ownership metadata changes; no data is touched.

Exit codes
----------
0  success (roles ready, migrations applied or already current)
2  configuration refusal (missing/placeholder values, malformed DSN)
3  another migration run holds the advisory lock
4  database unavailable / driver failure
5  migration refused or failed
6  role or grant setup failed
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

__all__ = ["main"]

EXIT_OK = 0
EXIT_CONFIG = 2
EXIT_CONTENTION = 3
EXIT_UNAVAILABLE = 4
EXIT_MIGRATION = 5
EXIT_SETUP = 6

_PREFIX = "db-init"

#: Tables the application role may read and write (DML only).
_DML_TABLES: tuple[str, ...] = ("employee", "app_user", "user_session")

#: Tables the application role may only read. The startup schema gate reads
#: the migration ledger; the application never writes it.
_READ_ONLY_TABLES: tuple[str, ...] = ("schema_version",)

_PLACEHOLDERS = frozenset(
    {"", "change_me", "changeme", "password", "postgres", "secret"}
)


class _Refused(Exception):
    """A configuration refusal decided before any connection."""


class _Unavailable(Exception):
    """The database could not be reached, or the driver failed."""


# ---------------------------------------------------------------------------
# Environment
# ---------------------------------------------------------------------------


def _required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise _Refused(f"{name} is not set")
    if value.lower() in _PLACEHOLDERS:
        raise _Refused(f"{name} still holds a placeholder value")
    return value


def _optional(name: str, default: str) -> str:
    value = os.environ.get(name, "").strip()
    return value or default


def _bootstrap_params() -> dict[str, str]:
    """Connection parameters for the PostgreSQL superuser (never printed)."""
    return {
        "host": _optional("POSTGRES_HOST", "db"),
        "port": _optional("POSTGRES_PORT", "5432"),
        "dbname": _required("POSTGRES_DB"),
        "user": _required("POSTGRES_USER"),
        "password": _required("POSTGRES_PASSWORD"),
    }


def _role_names() -> tuple[str, str]:
    migration = _optional("DB_INIT_MIGRATION_ROLE", "attendance_migrator")
    application = _optional("DB_INIT_APPLICATION_ROLE", "attendance_app")
    if migration == application:
        raise _Refused(
            "DB_INIT_MIGRATION_ROLE and DB_INIT_APPLICATION_ROLE must differ"
        )
    return migration, application


def _role_password(name: str) -> str:
    return _required(name)


def _migration_dsn() -> str:
    dsn = _required("ATTENDANCE_DATABASE_URL")
    return dsn


# ---------------------------------------------------------------------------
# Connection helpers
# ---------------------------------------------------------------------------


def _connect(dsn_or_params):
    """Open one autocommit connection through the driver, imported lazily."""
    import psycopg

    try:
        if isinstance(dsn_or_params, dict):
            from psycopg.conninfo import make_conninfo

            return psycopg.connect(make_conninfo(**dsn_or_params), autocommit=True)
        return psycopg.connect(dsn_or_params, autocommit=True)
    except Exception as exc:  # never surfaces driver text to the console
        raise _Unavailable() from exc


def _sql():
    from psycopg import sql

    return sql


# ---------------------------------------------------------------------------
# Role setup
# ---------------------------------------------------------------------------


def _ensure_role(connection, role: str, password: str) -> None:
    """Create the role, or bring an existing role to the same definition."""
    sql = _sql()
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (role,))
        exists = cursor.fetchone() is not None
        verb = "ALTER ROLE" if exists else "CREATE ROLE"
        cursor.execute(
            sql.SQL(
                verb
                + " {} WITH LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE"
                " NOREPLICATION NOBYPASSRLS PASSWORD {}"
            ).format(sql.Identifier(role), sql.Literal(password))
        )


def _grant_schema_privileges(connection, database: str, migrator: str, app: str) -> None:
    sql = _sql()
    with connection.cursor() as cursor:
        cursor.execute(
            sql.SQL("GRANT CONNECT ON DATABASE {} TO {}, {}").format(
                sql.Identifier(database),
                sql.Identifier(migrator),
                sql.Identifier(app),
            )
        )
        cursor.execute(
            sql.SQL("GRANT USAGE ON SCHEMA public TO {}, {}").format(
                sql.Identifier(migrator), sql.Identifier(app)
            )
        )
        # The migration role performs DDL; the application role never does.
        cursor.execute(
            sql.SQL("GRANT CREATE ON SCHEMA public TO {}").format(
                sql.Identifier(migrator)
            )
        )
        cursor.execute(
            sql.SQL("REVOKE CREATE ON SCHEMA public FROM {}").format(
                sql.Identifier(app)
            )
        )
        # Future tables/sequences created by a migration become usable by the
        # application role without a second manual grant.
        cursor.execute(
            sql.SQL(
                "ALTER DEFAULT PRIVILEGES FOR ROLE {} IN SCHEMA public "
                "GRANT SELECT, INSERT, UPDATE ON TABLES TO {}"
            ).format(sql.Identifier(migrator), sql.Identifier(app))
        )
        cursor.execute(
            sql.SQL(
                "ALTER DEFAULT PRIVILEGES FOR ROLE {} IN SCHEMA public "
                "GRANT USAGE, SELECT ON SEQUENCES TO {}"
            ).format(sql.Identifier(migrator), sql.Identifier(app))
        )


def _table_owner(connection, table: str) -> str | None:
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT pg_get_userbyid(c.relowner) FROM pg_class c "
            "JOIN pg_namespace n ON n.oid = c.relnamespace "
            "WHERE n.nspname = 'public' AND c.relname = %s "
            "AND c.relkind IN ('r', 'p')",
            (table,),
        )
        row = cursor.fetchone()
    return None if row is None else str(row[0])


def _align_ownership(connection, tables: tuple[str, ...], migrator: str) -> int:
    """Give the migration role ownership of pre-existing managed tables."""
    sql = _sql()
    changed = 0
    for table in tables:
        owner = _table_owner(connection, table)
        if owner is None or owner == migrator:
            continue
        with connection.cursor() as cursor:
            cursor.execute(
                sql.SQL("ALTER TABLE public.{} OWNER TO {}").format(
                    sql.Identifier(table), sql.Identifier(migrator)
                )
            )
        changed += 1
    return changed


def _grant_application_privileges(connection, app: str) -> tuple[int, int]:
    """Grant exactly the DML the application issues, and nothing more."""
    sql = _sql()
    writable = 0
    for table in _DML_TABLES:
        if _table_owner(connection, table) is None:
            continue
        with connection.cursor() as cursor:
            cursor.execute(
                sql.SQL(
                    "GRANT SELECT, INSERT, UPDATE ON TABLE public.{} TO {}"
                ).format(sql.Identifier(table), sql.Identifier(app))
            )
        writable += 1

    readonly = 0
    for table in _READ_ONLY_TABLES:
        if _table_owner(connection, table) is None:
            continue
        with connection.cursor() as cursor:
            cursor.execute(
                sql.SQL("GRANT SELECT ON TABLE public.{} TO {}").format(
                    sql.Identifier(table), sql.Identifier(app)
                )
            )
            # The default privileges above would otherwise hand the ledger
            # INSERT/UPDATE as well: it is created by the migration role after
            # those defaults exist. Revoke every write right explicitly, so the
            # application can never rewrite migration history.
            cursor.execute(
                sql.SQL(
                    "REVOKE INSERT, UPDATE, DELETE, TRUNCATE ON TABLE public.{}"
                    " FROM {}"
                ).format(sql.Identifier(table), sql.Identifier(app))
            )
        readonly += 1

    with connection.cursor() as cursor:
        cursor.execute(
            sql.SQL(
                "GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {}"
            ).format(sql.Identifier(app))
        )
    return writable, readonly


# ---------------------------------------------------------------------------
# Migrations
# ---------------------------------------------------------------------------


def _run_migrations() -> tuple[int, int]:
    """Apply pending migrations with the migration DSN through the runner."""
    from src.db_migrate import migrate
    from src.db_migrate_executor import PsycopgMigrationExecutor

    outcome = migrate(PsycopgMigrationExecutor(dsn=_migration_dsn()))
    applied = len(outcome.applied_versions)
    return applied, outcome.current_version


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def _classify(exc: BaseException) -> int:
    from src.db import DatabaseUnavailableError, MalformedDsnError
    from src.db_migrate import MigrationContentionError, MigrationError
    from src.db_migrate_executor import MigrationDriverError, MigrationTargetError
    from src.config import ConfigError

    if isinstance(exc, MigrationContentionError):
        return EXIT_CONTENTION
    if isinstance(exc, (MalformedDsnError, MigrationTargetError, ConfigError)):
        return EXIT_CONFIG
    if isinstance(
        exc, (_Unavailable, DatabaseUnavailableError, MigrationDriverError)
    ):
        return EXIT_UNAVAILABLE
    if isinstance(exc, MigrationError):
        return EXIT_MIGRATION
    return EXIT_SETUP


def _message(exc: BaseException) -> str:
    from src.db import DatabaseUnavailableError, MalformedDsnError
    from src.db_migrate import MigrationContentionError, MigrationError
    from src.db_migrate_executor import MigrationDriverError, MigrationTargetError
    from src.config import ConfigError

    if isinstance(exc, MigrationContentionError):
        return "another migration run holds the advisory lock; nothing changed"
    if isinstance(exc, (MalformedDsnError, MigrationTargetError, ConfigError)):
        return "configuration refused: the database target is not usable"
    if isinstance(exc, (_Unavailable, DatabaseUnavailableError)):
        return "database unavailable"
    if isinstance(exc, MigrationDriverError):
        return "database operation failed"
    if isinstance(exc, MigrationError):
        # Runner messages are static and sanitized (version numbers only).
        return str(exc)
    return "initialization failed"


def _initialize() -> int:
    migrator, app = _role_names()
    migrator_password = _role_password("DB_INIT_MIGRATION_PASSWORD")
    app_password = _role_password("DB_INIT_APPLICATION_PASSWORD")
    _migration_dsn()  # validate early, before any connection

    params = _bootstrap_params()

    connection = _connect(params)
    try:
        _ensure_role(connection, migrator, migrator_password)
        _ensure_role(connection, app, app_password)
        _grant_schema_privileges(connection, params["dbname"], migrator, app)
        print(f"{_PREFIX}: roles ready ({migrator}, {app})", flush=True)
    finally:
        connection.close()

    applied, current = _run_migrations()
    print(
        f"{_PREFIX}: migrations applied {applied}; current version {current}",
        flush=True,
    )

    connection = _connect(params)
    try:
        moved = _align_ownership(connection, _DML_TABLES + _READ_ONLY_TABLES, migrator)
        if moved:
            print(f"{_PREFIX}: ownership aligned on {moved} table(s)", flush=True)
        writable, readonly = _grant_application_privileges(connection, app)
        print(
            f"{_PREFIX}: grants ready ({writable} read-write, "
            f"{readonly} read-only)",
            flush=True,
        )
    finally:
        connection.close()

    return EXIT_OK


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog=_PREFIX,
        description=(
            "Create the migration and application roles, apply pending "
            "migrations, and grant the application role its exact privileges."
        ),
    )
    parser.parse_args(argv)

    try:
        return _initialize()
    except _Refused as exc:
        print(f"{_PREFIX}: {exc}", file=sys.stderr)
        return EXIT_CONFIG
    except Exception as exc:  # classified below; never a traceback on the console
        print(f"{_PREFIX}: {_message(exc)}", file=sys.stderr)
        return _classify(exc)


if __name__ == "__main__":
    raise SystemExit(main())
