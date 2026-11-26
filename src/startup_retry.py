"""Bounded retry/backoff around the G2/G8 startup schema gate (CP6a-H).

Why this exists
---------------
The startup gate refuses to serve unless the shipped migration history and the
physical schema both match (:mod:`src.startup_schema`). Before CP6a-H a single
temporary connection failure produced an immediate refusal, and Docker's
``restart: unless-stopped`` policy restarted the backend in a tight loop while
PostgreSQL was still in crash recovery (nine attempts in about five minutes
during the CP6a-IR2 incident). This module adds **one** thing: the same gate is
re-run a bounded number of times, with backoff, before it is allowed to refuse.

What this module never does
---------------------------
* It never bypasses, relaxes or replaces the G2/G8 gate. Every attempt is a
  complete, unmodified :func:`src.startup_schema.verify_startup_schema` call;
  the retry only decides *when* to call it again.
* It never treats a refusal as success. The original
  :class:`src.startup_schema.StartupSchemaError` is re-raised unchanged when the
  budget is exhausted, so the runner still prints one sanitized diagnostic line
  and exits ``4``.
* It never migrates, repairs, writes or reconciles anything.
* It never serves requests early: it runs inside :func:`src.api.run_server`,
  between the startup guard and the ``uvicorn`` import.

Transient versus fatal
----------------------
Only :data:`src.startup_schema.DATABASE_UNAVAILABLE` — "the application database
could not be reached" — is retryable, and only when the underlying driver
failure does not carry a *definitely permanent* SQLSTATE
(:data:`PERMANENT_SQLSTATES`: authentication, unknown database, unknown schema,
insufficient privilege). Everything else is final on the first attempt:

* ``MIGRATION_LEDGER_MISSING`` / ``MIGRATIONS_PENDING`` /
  ``MIGRATION_CHECKSUM_MISMATCH`` / ``UNKNOWN_MIGRATION`` /
  ``MIGRATION_HISTORY_INVALID`` — schema state, requires an operator;
* ``SCHEMA_INCOMPATIBLE`` / ``SCHEMA_INDETERMINATE`` /
  ``SCHEMA_CATALOG_UNREADABLE`` / ``SCHEMA_VERIFICATION_FAILED`` — schema state;
* ``DATABASE_CONFIGURATION_INVALID`` / ``DATABASE_TARGET_INVALID`` /
  ``TEST_DATABASE_TARGET_REJECTED`` — configuration;
* ``MIGRATION_LOCK_UNAVAILABLE`` — another migration run holds the lock. It is
  not retried: a refusal that is waiting on an operator's migration must not be
  mistaken for a database that is still starting up (crash recovery cannot
  leave this lock held, because advisory locks die with their session);
* ``MIGRATION_LOCK_RELEASE_FAILED`` — an integrity/cleanup failure.

A failure that is not a :class:`StartupSchemaError` at all (a programming or
import error) is never retried.

Budget
------
:data:`STARTUP_RETRY_POLICY` bounds both the number of attempts and the total
wall-clock time spent retrying, with exponential backoff capped at
``max_delay_seconds``. When either bound is reached the refusal propagates, so a
permanently unavailable database still fails the container in bounded time
instead of blocking startup forever.

Diagnostics
-----------
Every line is sanitized: the stable diagnostic code, the attempt count, the
delay and the elapsed seconds. Never a DSN, host, user, SQL text, driver
message, path or traceback (the code is a fixed constant from
:data:`src.startup_schema.DIAGNOSTIC_CODES`).
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Callable

from src.logging_setup import get_logger
from src.startup_schema import DATABASE_UNAVAILABLE, StartupSchemaError

__all__ = [
    "PERMANENT_SQLSTATES",
    "STARTUP_RETRY_POLICY",
    "StartupRetryPolicy",
    "is_transient_startup_failure",
    "verify_startup_with_retry",
]

_logger = get_logger(__name__)

#: SQLSTATEs that make a connection failure permanent rather than transient.
#:
#: These mean the target exists and answered but refused the connection on
#: configuration/security grounds, so waiting cannot help:
#:
#: * ``28000`` invalid_authorization_specification
#: * ``28P01`` invalid_password
#: * ``3D000`` invalid_catalog_name (the database does not exist)
#: * ``3F000`` invalid_schema_name
#: * ``42501`` insufficient_privilege
#:
#: Every other failure — including PostgreSQL's ``57P03``
#: ``cannot_connect_now`` ("the database system is starting up"), which is what
#: crash recovery answers, and a socket-level refusal with no SQLSTATE at all —
#: is treated as potentially transient and retried within the budget.
PERMANENT_SQLSTATES: frozenset[str] = frozenset(
    {"28000", "28P01", "3D000", "3F000", "42501"}
)

#: How deep the ``__cause__``/``__context__`` chain is inspected for a SQLSTATE.
_MAX_CAUSE_DEPTH: int = 8


@dataclass(frozen=True, slots=True)
class StartupRetryPolicy:
    """A bounded retry budget: attempts, backoff shape and total time.

    ``max_attempts`` counts the first attempt, so ``max_attempts=1`` means "do
    not retry" (see :meth:`no_retry`). ``max_total_seconds`` is measured with a
    monotonic clock from the first attempt; an attempt is never started when its
    preceding delay would cross that bound, so the process exits promptly rather
    than sleeping past its budget.

    The defaults are tuned for the observed failure mode: PostgreSQL crash
    recovery answering ``57P03`` for minutes. They pace roughly one connection
    per 15 seconds after the first few attempts, and give up after about five
    minutes so a genuinely dead database still fails the container.
    """

    max_attempts: int = 20
    initial_delay_seconds: float = 1.0
    max_delay_seconds: float = 15.0
    multiplier: float = 2.0
    max_total_seconds: float = 300.0

    def __post_init__(self) -> None:
        if self.max_attempts < 1:
            raise ValueError("max_attempts must be at least 1")
        if self.initial_delay_seconds < 0:
            raise ValueError("initial_delay_seconds must not be negative")
        if self.max_delay_seconds < 0:
            raise ValueError("max_delay_seconds must not be negative")
        if self.multiplier < 1:
            raise ValueError("multiplier must be at least 1")
        if self.max_total_seconds < 0:
            raise ValueError("max_total_seconds must not be negative")

    @classmethod
    def no_retry(cls) -> "StartupRetryPolicy":
        """A single attempt (the pre-CP6a-H behavior), for tests and tooling."""
        return cls(
            max_attempts=1,
            initial_delay_seconds=0.0,
            max_delay_seconds=0.0,
            max_total_seconds=0.0,
        )

    def delay_after(self, attempt: int) -> float:
        """Seconds to wait after failed ``attempt`` (1-based), capped."""
        if attempt < 1:
            raise ValueError("attempt must be at least 1")
        delay = self.initial_delay_seconds * (self.multiplier ** (attempt - 1))
        return min(delay, self.max_delay_seconds)


#: The policy :func:`src.api.run_server` uses when the caller supplies none.
STARTUP_RETRY_POLICY: StartupRetryPolicy = StartupRetryPolicy()


def _cause_sqlstate(exc: BaseException) -> str | None:
    """The nearest SQLSTATE on ``exc``'s cause/context chain, uppercased.

    Duck-typed on ``sqlstate`` (psycopg exposes it on ``Error``), so no driver
    import is needed here and a non-driver cause simply yields ``None``.
    """
    current: BaseException | None = exc
    for _ in range(_MAX_CAUSE_DEPTH):
        if current is None:
            return None
        value = getattr(current, "sqlstate", None)
        if isinstance(value, str) and value:
            return value.upper()
        current = current.__cause__ or current.__context__
    return None


def is_transient_startup_failure(exc: BaseException) -> bool:
    """Whether ``exc`` is a startup refusal that is worth retrying.

    True only for :data:`~src.startup_schema.DATABASE_UNAVAILABLE` whose driver
    failure carries no definitely-permanent SQLSTATE. Every other refusal — and
    every non-refusal exception — is final.
    """
    if not isinstance(exc, StartupSchemaError):
        return False
    if exc.code != DATABASE_UNAVAILABLE:
        return False
    return _cause_sqlstate(exc) not in PERMANENT_SQLSTATES


def verify_startup_with_retry(
    verify: Callable[[], None],
    *,
    policy: StartupRetryPolicy | None = None,
    sleep: Callable[[float], None] | None = None,
    clock: Callable[[], float] | None = None,
    logger=None,
) -> None:
    """Run ``verify`` until it passes, a fatal refusal occurs, or the budget ends.

    ``verify`` is the complete G2/G8 gate (it returns ``None`` on success and
    raises :class:`~src.startup_schema.StartupSchemaError` on refusal). A
    transient refusal is retried after the policy's delay; anything else, and
    any exhaustion of the budget, re-raises the refusal unchanged so callers keep
    their existing exit code and sanitized diagnostics.

    ``sleep``/``clock``/``logger`` are offline-test seams; production passes
    none of them (they default to :func:`time.sleep`, :func:`time.monotonic` and
    this module's logger).
    """
    resolved = STARTUP_RETRY_POLICY if policy is None else policy
    pause = time.sleep if sleep is None else sleep
    now = time.monotonic if clock is None else clock
    log = _logger if logger is None else logger

    started = now()
    attempt = 1
    while True:
        try:
            verify()
        except Exception as exc:
            if not is_transient_startup_failure(exc):
                # Configuration, schema, security or integrity refusal, or an
                # unexpected error: never retried, never converted.
                raise
            elapsed = now() - started
            if attempt >= resolved.max_attempts:
                log.error(
                    "startup database gate exhausted its %d attempt(s) in "
                    "%.1fs (code=%s); refusing to serve",
                    attempt,
                    elapsed,
                    exc.code,
                )
                raise
            delay = resolved.delay_after(attempt)
            if elapsed + delay > resolved.max_total_seconds:
                log.error(
                    "startup database gate exhausted its %.1fs budget after %d "
                    "attempt(s) (code=%s); refusing to serve",
                    resolved.max_total_seconds,
                    attempt,
                    exc.code,
                )
                raise
            log.warning(
                "startup database gate deferred: the database is not ready yet "
                "(code=%s); attempt %d of %d, retrying in %.1fs",
                exc.code,
                attempt,
                resolved.max_attempts,
                delay,
            )
            pause(delay)
            attempt += 1
            continue

        if attempt > 1:
            log.info(
                "startup database gate passed after %d attempts in %.1fs",
                attempt,
                now() - started,
            )
        return
