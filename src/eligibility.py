"""Authoritative employee-eligibility lookups for the live pipeline
(Phase 7 — P7.4.11).

Phase 7 P7.4.9–P7.4.10c established, and the owner approved, exactly one
authority for *current* employee eligibility:

* PostgreSQL ``employee.is_active`` is the **sole** current active-status
  authority (D-P7410-01). The enrollment manifest is enrollment and
  integrity metadata — it is **not** an active-status authority
  (D-P7410-09).
* A disagreement where PostgreSQL says active and the manifest says
  inactive follows PostgreSQL, provided the independent integrity checks
  pass; PostgreSQL inactive is always ineligible (D-P7410-02).
* When the authority **cannot be obtained** the posture is fail closed,
  typed, with no fallback to the manifest and no automatic retry
  (D-P7410-03).
* Bounded waits (D-P7410-04, owner-approved values): connect **2 s**,
  statement **250 ms**, total lookup budget **3 s**, configurable with
  validated bounds, no automatic retries.
* One call-scoped snapshot per decision is permitted; no cross-call,
  cross-frame, or process-wide cache exists (D-P7410-07).
* Mid-run failure rejects the affected frame, invalidates temporal and
  liveness evidence, and keeps the camera loop alive (P7.4.10c).

This module adds **no** new policy of its own: it is the narrow service
that performs the batch lookup, enforces the three timeout layers, and
converts every failure into one typed, sanitized, fail-closed outcome.

Trust and privacy
-----------------

* Errors surface as :class:`EligibilityUnavailable` carrying a **bounded
  reason** and, at most, the underlying exception *type name*. No DSN,
  credential, SQL text, employee identifier, row value, or driver message
  ever reaches an operator-facing surface; the original exception stays
  chained as ``__cause__`` for trusted (never endpoint-facing)
  diagnostics.
* The service holds no connection, no driver object, and no status
  snapshot between calls. The only retained state is the last lookup's
  measured duration (a diagnostic, never consulted for eligibility).
* Importing this module imports no driver and opens nothing: the
  PostgreSQL wiring is imported lazily inside
  :func:`open_postgres_eligibility`.
"""

from __future__ import annotations

import math
import threading
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Final

from src.logging_setup import get_logger

__all__ = [
    "EligibilityError",
    "EligibilityInputError",
    "EligibilityUnavailable",
    "EligibilityTimeouts",
    "EligibilityService",
    "open_postgres_eligibility",
    "DEFAULT_CONNECT_TIMEOUT_SECONDS",
    "DEFAULT_STATEMENT_TIMEOUT_MS",
    "DEFAULT_TOTAL_BUDGET_SECONDS",
    "DEFAULT_MAX_CONCURRENT_LOOKUPS",
]

_logger = get_logger(__name__)

#: Owner-approved defaults (D-P7410-04, P7.4.10b §3). Transcribed, not
#: derived: 2 s connect · 250 ms statement · 3 s total budget.
DEFAULT_CONNECT_TIMEOUT_SECONDS: Final[float] = 2.0
DEFAULT_STATEMENT_TIMEOUT_MS: Final[float] = 250.0
DEFAULT_TOTAL_BUDGET_SECONDS: Final[float] = 3.0

#: Hard, explicit bound on how many eligibility lookups may be *executing* in
#: this process at once (P7.4.13, F-P7412-02). One is the smallest bound that
#: still serves a synchronous live loop, and it is what makes the failure mode
#: safe: while a lookup is stuck, later decisions are refused instead of
#: stacking threads and connections behind it. This is a resource bound, not a
#: timeout — it is deliberately not derived from, and does not constrain, the
#: owner-approved 2 s / 250 ms / 3 s values.
DEFAULT_MAX_CONCURRENT_LOOKUPS: Final[int] = 1


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------


class EligibilityError(Exception):
    """Base class for employee-eligibility errors."""


class EligibilityInputError(EligibilityError, ValueError):
    """Raised for an invalid caller value (never an infrastructure result).

    ``ValueError``-shaped, matching the repository/connection taxonomy:
    a malformed candidate list or an invalid timeout configuration is a
    contract mistake, not an availability outcome.
    """


class EligibilityUnavailable(EligibilityError, RuntimeError):
    """Authoritative eligibility could not be obtained for this decision.

    Deliberately **not** ``ValueError``-shaped and deliberately **not**
    ``False``: this is an infrastructure/authority failure, not "the
    employee is inactive", and not "unknown person". D-P7410-03 forbids
    silently converting it into any of those.

    The message is sanitized: a bounded reason plus, at most, the
    underlying exception type name — never a DSN, SQL text, employee ID,
    or driver message.
    """


# ---------------------------------------------------------------------------
# Timeout configuration
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class EligibilityTimeouts:
    """The three bounded waits of one eligibility lookup (D-P7410-04).

    Attributes:
        connect_seconds: libpq connect bound. Approved default **2 s**.
        statement_timeout_ms: PostgreSQL ``statement_timeout`` for the
            lookup session. Approved default **250 ms**.
        total_seconds: Whole-operation budget, measured on a monotonic
            clock and enforced while the lookup runs. Approved default
            **3 s**.

    Validation is **structural only** — every value must be a finite,
    strictly positive number, the statement bound must fit inside the
    total budget, and the connect bound must fit inside it too. Those are
    consistency requirements implied by the approved values, not new
    policy numbers.

    **No upper bound is invented here.** The owner approved
    "configurable with validated bounds" without specifying a numeric
    range, so this class deliberately does not guess one; the gap is
    recorded in the P7.4.11 report (F-P7411-01) rather than filled with a
    made-up ceiling.
    """

    connect_seconds: float = DEFAULT_CONNECT_TIMEOUT_SECONDS
    statement_timeout_ms: float = DEFAULT_STATEMENT_TIMEOUT_MS
    total_seconds: float = DEFAULT_TOTAL_BUDGET_SECONDS

    def __post_init__(self) -> None:
        connect = _positive_number(self.connect_seconds, "connect_seconds")
        statement_ms = _positive_number(
            self.statement_timeout_ms, "statement_timeout_ms"
        )
        total = _positive_number(self.total_seconds, "total_seconds")
        if statement_ms / 1000.0 > total:
            raise EligibilityInputError(
                "statement_timeout_ms must fit inside total_seconds "
                f"({statement_ms} ms > {total} s)"
            )
        if connect > total:
            raise EligibilityInputError(
                "connect_seconds must fit inside total_seconds "
                f"({connect} s > {total} s)"
            )


def _positive_number(value: object, name: str) -> float:
    """Validate one finite, strictly positive configuration number."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise EligibilityInputError(
            f"{name} must be a number, got {type(value).__name__}"
        )
    number = float(value)
    if not math.isfinite(number) or number <= 0.0:
        raise EligibilityInputError(
            f"{name} must be finite and > 0, got {value!r}"
        )
    return number


# ---------------------------------------------------------------------------
# Service
# ---------------------------------------------------------------------------


class _LookupRequest:
    """One call's private mailbox (P7.4.13 — F-P7412-02/-03/-05/-07).

    The lookup runs on a worker thread, but the **request**, not the thread,
    owns the outcome. The caller reads it only after the worker has reported
    completion within the deadline, and :meth:`expire` makes any later write
    by an overrunning worker a no-op — so an expired request can never
    publish an authorization result, and no state is shared between
    requests.

    Every field is guarded by one lock, so the worker and the caller never
    observe a half-written state (the ``join``/``is_alive`` visibility
    assumption the pre-P7.4.13 code relied on is not needed any more).

    This object is created per call, handed to the worker, and dropped by the
    caller. It is never stored on the service, so it cannot become a cache.
    """

    __slots__ = ("_lock", "result", "error", "finished_at", "_expired")

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.result: object = None
        self.error: BaseException | None = None
        self.finished_at: float | None = None
        self._expired = False

    def publish_result(self, mapping: object) -> None:
        """Record a successful answer (ignored once the request expired)."""
        with self._lock:
            if not self._expired:
                self.result = mapping

    def publish_error(self, error: BaseException) -> None:
        """Record a failure (ignored once the request expired)."""
        with self._lock:
            if not self._expired:
                self.error = error

    def mark_finished(self, instant: float) -> None:
        """Record the monotonic instant the worker actually ended."""
        with self._lock:
            self.finished_at = instant

    def expire(self) -> None:
        """Make this request unreadable and any later publication a no-op."""
        with self._lock:
            self._expired = True
            self.result = None
            self.error = None

    def snapshot(
        self,
    ) -> tuple[object, BaseException | None, float | None]:
        """Return ``(result, error, finished_at)`` atomically."""
        with self._lock:
            return self.result, self.error, self.finished_at


class EligibilityService:
    """One batch active-status lookup per recognition decision.

    Args:
        batch_reader: Callable performing the single database read for a
            batch of candidate IDs — ``active_status(ids) ->
            dict[str, bool]`` (the repository's
            :meth:`~src.employee_repository.EmployeeRepository.active_status`
            in production). It must issue **one** statement; the service
            adds the total budget around it and never fans out per ID.
        timeouts: :class:`EligibilityTimeouts` (owner-approved defaults).
        monotonic: Injectable monotonic clock (tests drive the budget
            deterministically). It is called from the caller thread *and*
            once from the worker thread, so an injected clock must be safe
            for that (the default ``time.monotonic`` is).
        max_concurrent: Explicit bound on lookups executing at once
            (:data:`DEFAULT_MAX_CONCURRENT_LOOKUPS`). A slot is held for as
            long as the *worker* runs, never merely as long as the caller
            waits; when no slot is free the call fails closed without
            starting any work.

    Nothing about the result is cached: each call returns a fresh
    snapshot the caller owns and discards (D-P7410-07).
    """

    def __init__(
        self,
        *,
        batch_reader: Callable[[Sequence[str]], Mapping[str, bool]],
        timeouts: EligibilityTimeouts = EligibilityTimeouts(),
        monotonic: Callable[[], float] | None = None,
        max_concurrent: int = DEFAULT_MAX_CONCURRENT_LOOKUPS,
    ) -> None:
        if not callable(batch_reader):
            raise EligibilityInputError(
                "batch_reader must be callable, got "
                f"{type(batch_reader).__name__}"
            )
        if not isinstance(timeouts, EligibilityTimeouts):
            raise EligibilityInputError(
                "timeouts must be an EligibilityTimeouts, got "
                f"{type(timeouts).__name__}"
            )
        if (
            isinstance(max_concurrent, bool)
            or not isinstance(max_concurrent, int)
            or max_concurrent < 1
        ):
            raise EligibilityInputError(
                "max_concurrent must be a positive int, got "
                f"{max_concurrent!r}"
            )
        self._batch_reader = batch_reader
        self._timeouts = timeouts
        self._monotonic = monotonic if monotonic is not None else time.monotonic
        self._max_concurrent = max_concurrent
        #: One slot per permitted concurrent lookup. ``BoundedSemaphore``
        #: over-release is a bug, not a feature: it raises instead of
        #: silently widening the bound.
        self._capacity = threading.BoundedSemaphore(max_concurrent)
        self._last_lookup_seconds: float | None = None

    # -- public surface ---------------------------------------------------

    @property
    def timeouts(self) -> EligibilityTimeouts:
        """The bounded waits this service enforces."""
        return self._timeouts

    @property
    def max_concurrent(self) -> int:
        """The explicit, finite bound on lookups executing at once."""
        return self._max_concurrent

    @property
    def last_lookup_seconds(self) -> float | None:
        """Duration of the most recent **successful** lookup, or ``None``.

        A measurement diagnostic only: it is never read to decide
        eligibility and never persisted.
        """
        return self._last_lookup_seconds

    def active_status(self, employee_ids: Sequence[str]) -> dict[str, bool]:
        """Return the authoritative status of every requested employee.

        One call = at most **one** connection and **one** statement, for
        any number of candidates.

        Args:
            employee_ids: Candidate IDs for exactly one decision.

        Returns:
            ``{employee_id: is_active}`` for every requested ID that
            exists with a real boolean status. Requested IDs that do not
            exist are absent: callers treat "absent" and ``False`` both as
            ineligible while keeping the taxonomy distinct.

        Raises:
            EligibilityInputError: a non-``str``/blank candidate ID, or a
                malformed mapping from the reader.
            EligibilityUnavailable: the lookup failed, exceeded the total
                budget, finished after it, found the bounded capacity
                already occupied, or no authoritative source is
                configured. Never a partial authorization and never a
                retry (P7.4.10b §3).
        """
        ids = _validated_ids(employee_ids)
        if not ids:
            # An empty candidate set is answered without touching the
            # authority: there is nothing to look up and nothing to
            # authorize.
            return {}

        # -- Bounded capacity (F-P7412-02) --------------------------------
        # Taken before anything else, non-blocking, so an exhausted bound
        # costs nothing and starts no work. The slot belongs to the
        # *worker*, not to the caller: a caller that times out must not free
        # it, because releasing capacity while the database operation may
        # still be running is precisely how an unbounded number of them
        # accumulates. Exhaustion therefore fails closed, with no retry and
        # no queue.
        if not self._capacity.acquire(blocking=False):
            _logger.warning(
                "eligibility lookup refused: bounded capacity (%d) still "
                "occupied by an unfinished lookup",
                self._max_concurrent,
            )
            raise EligibilityUnavailable(
                "authoritative employee eligibility is unavailable: the "
                f"bounded lookup capacity ({self._max_concurrent}) is still "
                "occupied by an earlier lookup that has not finished; this "
                "decision fails closed without starting a second lookup"
            )

        request = _LookupRequest()
        started = self._monotonic()
        deadline = started + self._timeouts.total_seconds

        def _run() -> None:
            try:
                mapping = self._batch_reader(ids)
            except BaseException as exc:  # noqa: BLE001 - recorded, not hidden
                # ``BaseException`` is caught and **published**, not
                # swallowed (F-P7412-07): a shutdown or interrupt raised
                # inside this daemon worker is not an eligibility answer, and
                # there is no caller on this thread to propagate it to — so it
                # becomes a typed failure for the waiting request, and the
                # caller turns it into one sanitized outage. It can never
                # become a permissive result. Only the type name is logged
                # (never the message, which can carry a DSN, SQL, or an
                # employee ID).
                _logger.debug(
                    "eligibility lookup worker failed (%s)",
                    type(exc).__name__,
                )
                request.publish_error(exc)
            else:
                request.publish_result(mapping)
            finally:
                # Completion is published *before* the slot is returned, and
                # both happen only here, after the reader (and therefore its
                # connection scope) has finished.
                request.mark_finished(self._monotonic())
                self._capacity.release()

        # The lookup runs on a daemon thread so the **total budget is
        # enforced while it runs**, not audited after it returns. The thread
        # count is bounded by ``max_concurrent`` above, so repeated timeouts
        # cannot accumulate workers.
        worker = threading.Thread(
            target=_run, name="eligibility-lookup", daemon=True
        )
        try:
            worker.start()
        except BaseException:  # pragma: no cover - thread-creation failure
            # Nothing started, so nothing may keep holding the slot.
            request.expire()
            self._capacity.release()
            raise EligibilityUnavailable(
                "authoritative employee eligibility lookup could not be "
                "started for this decision"
            )

        worker.join(max(0.0, deadline - self._monotonic()))

        # -- Deadline (F-P7412-05, F-P7412-06) ----------------------------
        # The deadline is decided by the worker's own completion instant on
        # the same monotonic clock, never by "is the thread alive now" and
        # never by wall-clock time. A lookup that completes between join()
        # returning and this check is therefore classified correctly, and a
        # result that completed after the budget is rejected *even though it
        # arrived*: only a result that finished within this request's budget
        # may authorize it. Completion exactly at the deadline is accepted
        # (``<=``), which is the documented boundary semantic.
        _result, error, finished_at = request.snapshot()
        if finished_at is None or finished_at > deadline:
            # Expiring before raising makes any publication the overrunning
            # worker still attempts a no-op, and keeps the request's data out
            # of every later decision (F-P7412-03).
            request.expire()
            _logger.warning(
                "eligibility lookup exceeded its %gs budget (%s); result "
                "discarded",
                self._timeouts.total_seconds,
                "still running" if finished_at is None else "finished late",
            )
            raise EligibilityUnavailable(
                "authoritative employee eligibility lookup exceeded the "
                f"{self._timeouts.total_seconds:g}s budget for this "
                "decision"
            )

        if error is not None:
            raise _typed_failure(error)

        statuses = _validated_mapping(_result)
        self._last_lookup_seconds = finished_at - started
        return statuses


def _validated_ids(employee_ids: Sequence[str]) -> tuple[str, ...]:
    """Validate and de-duplicate the batch's candidate IDs."""
    if isinstance(employee_ids, (str, bytes)):
        raise EligibilityInputError(
            "employee_ids must be a collection of IDs, not a single string"
        )
    unique: list[str] = []
    seen: set[str] = set()
    for employee_id in employee_ids:
        if not isinstance(employee_id, str) or not employee_id.strip():
            raise EligibilityInputError(
                "employee_ids entries must be non-empty strings, got "
                f"{type(employee_id).__name__}"
            )
        if employee_id in seen:
            continue
        seen.add(employee_id)
        unique.append(employee_id)
    return tuple(unique)


def _typed_failure(error: BaseException) -> EligibilityUnavailable:
    """Convert any reader failure into one sanitized, typed outcome.

    The original exception is chained for trusted diagnostics but its text
    is **never** copied into the message: driver and connection errors can
    embed DSN fragments, and a repository error can echo an identifier.
    """
    if isinstance(error, EligibilityUnavailable):
        return error
    return EligibilityUnavailable(
        "authoritative employee eligibility is unavailable "
        f"(underlying exception type: {type(error).__name__})"
    )


def _validated_mapping(mapping: object) -> dict[str, bool]:
    """Validate the reader's answer (never trust truthiness)."""
    if not isinstance(mapping, Mapping):
        raise EligibilityUnavailable(
            "authoritative employee eligibility returned "
            f"{type(mapping).__name__}, expected a mapping"
        )
    statuses: dict[str, bool] = {}
    for employee_id, value in mapping.items():
        if not isinstance(employee_id, str) or not employee_id:
            raise EligibilityInputError(
                "eligibility mapping keys must be non-empty strings"
            )
        if not isinstance(value, bool):
            raise EligibilityInputError(
                "eligibility mapping values must be real booleans, got "
                f"{type(value).__name__}"
            )
        statuses[employee_id] = value
    return statuses


# ---------------------------------------------------------------------------
# PostgreSQL composition
# ---------------------------------------------------------------------------


def open_postgres_eligibility(
    *,
    dsn: str | None = None,
    timeouts: EligibilityTimeouts = EligibilityTimeouts(),
    connection_opener: Callable[[str | None], object] | None = None,
    monotonic: Callable[[], float] | None = None,
) -> EligibilityService:
    """Build the PostgreSQL-backed eligibility service.

    Composition only: the approved repository
    (:func:`src.db_employee_repository.open_employee_repository`) supplies
    the single batch statement, and the connection it opens carries this
    service's connect and statement bounds. The repository is composed
    **read-only** (server-enforced by its existing contract), because an
    eligibility lookup can only ever read.

    Args:
        dsn: Explicit DSN, or ``None`` to resolve
            ``ATTENDANCE_DATABASE_URL`` at each connection attempt — the
            connection layer's documented rule, which is why a caller must
            never conclude "unconfigured" from ``AppSettings.database_url``
            alone (F-P7410-01).
        timeouts: The bounded waits to apply.
        connection_opener: Test seam forwarded to the repository wiring;
            production callers never pass it.
        monotonic: Injectable clock for the total budget.

    Returns:
        A ready :class:`EligibilityService` (no connection is opened here).
    """
    from src.db import open_connection
    from src.db_employee_repository import open_employee_repository

    def _bounded_opener(open_dsn: str | None) -> object:
        # Bounds travel with this connection only: libpq's connect bound
        # and a session-scoped statement_timeout. Nothing global is set.
        return open_connection(
            open_dsn,
            connect_timeout=timeouts.connect_seconds,
            statement_timeout_ms=timeouts.statement_timeout_ms,
        )

    repository = open_employee_repository(
        dsn,
        read_only=True,
        connection_opener=connection_opener or _bounded_opener,
    )
    return EligibilityService(
        batch_reader=repository.active_status,
        timeouts=timeouts,
        monotonic=monotonic,
    )
