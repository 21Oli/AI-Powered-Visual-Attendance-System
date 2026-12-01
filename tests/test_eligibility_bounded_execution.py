"""Phase 7 P7.4.13 — bounded eligibility execution (F-P7412-02/-03/-05/-06/-07).

Everything here is deterministic and offline: an injected **per-thread**
monotonic clock, explicit events for the blocking fake reader, and a fake
connection for the composition-level lifecycle checks. No database, no camera,
no biometric data.

Scope of the proof
------------------
These tests establish the **application-side** guarantees: the explicit
concurrency bound, that a slot is held by the worker rather than by the waiting
caller, that no unbounded worker population can accumulate, that an expired
request can never publish or be read, and that the connection the production
reader opens is closed by its single owner on every path.

Real PostgreSQL statement cancellation and driver-level connection disposal are
**NOT** verified here (no server is contacted): the driver's own honouring of
``statement_timeout`` / ``connect_timeout`` remains source-reviewed only.
"""

from __future__ import annotations

import threading
import time

import pytest

import src.db as db_module
from src.eligibility import (
    DEFAULT_MAX_CONCURRENT_LOOKUPS,
    EligibilityInputError,
    EligibilityService,
    EligibilityTimeouts,
    EligibilityUnavailable,
    open_postgres_eligibility,
)

_WORKER_NAME = "eligibility-lookup"

#: Compressed budget for tests: the *clock* is scripted, so a small total keeps
#: the real ``join`` wait short without changing any deadline semantic.
_FAST = EligibilityTimeouts(
    connect_seconds=0.5, statement_timeout_ms=100.0, total_seconds=0.5
)


# ---------------------------------------------------------------------------
# Deterministic doubles
# ---------------------------------------------------------------------------


class ThreadClock:
    """A monotonic clock whose values are scripted **per thread**.

    The caller and the lookup worker are the only two readers, so each gets its
    own queue: no sleep, no wall clock, no ordering race. Nothing here shares
    state with the service.
    """

    def __init__(
        self,
        *,
        caller: list[float],
        worker: list[float] | None = None,
    ) -> None:
        self._caller = list(caller)
        self._worker = list(worker or [])
        self._lock = threading.Lock()
        self.calls: list[float] = []
        self._last = {"caller": 0.0, "worker": 0.0}

    def __call__(self) -> float:
        with self._lock:
            role = (
                "worker"
                if threading.current_thread().name == _WORKER_NAME
                else "caller"
            )
            values = self._worker if role == "worker" else self._caller
            # An exhausted script repeats its last value: a worker released
            # during teardown must not turn a completed test into a thread
            # exception, and repeating a value can never change a verdict a
            # test already asserted.
            value = values.pop(0) if values else self._last[role]
            self._last[role] = value
            self.calls.append(value)
            return value


class BlockingReader:
    """A batch reader that blocks until the test releases it."""

    def __init__(self, mapping: dict[str, bool] | None = None) -> None:
        self.mapping = dict(mapping or {})
        self.started = threading.Event()
        self.release = threading.Event()
        self.calls = 0

    def __call__(self, ids):
        self.calls += 1
        self.started.set()
        self.release.wait(5.0)
        return {key: self.mapping.get(key, True) for key in ids}


class ImmediateReader:
    """A batch reader that answers at once and records its calls."""

    def __init__(self, mapping: dict[str, bool], *, error: BaseException | None = None):
        self.mapping = dict(mapping)
        self.error = error
        self.calls = 0

    def __call__(self, ids):
        self.calls += 1
        if self.error is not None:
            raise self.error
        # Absent IDs stay absent: "nonexistent" is not a status value.
        return {key: self.mapping[key] for key in ids if key in self.mapping}


def _service(
    reader,
    *,
    clock: ThreadClock,
    timeouts: EligibilityTimeouts = _FAST,
    max_concurrent: int = 1,
) -> EligibilityService:
    return EligibilityService(
        batch_reader=reader,
        timeouts=timeouts,
        monotonic=clock,
        max_concurrent=max_concurrent,
    )


def _workers() -> list[threading.Thread]:
    return [
        thread
        for thread in threading.enumerate()
        if thread.name == _WORKER_NAME and thread.is_alive()
    ]


def _wait_for_no_workers(timeout: float = 5.0) -> None:
    deadline = time.monotonic() + timeout
    while _workers() and time.monotonic() < deadline:
        time.sleep(0.01)


@pytest.fixture(autouse=True)
def _never_leak_a_worker():
    """Join any leftover lookup worker so a failure cannot bleed into a test."""

    yield
    _wait_for_no_workers()


# ---------------------------------------------------------------------------
# A. The bound itself
# ---------------------------------------------------------------------------


class TestBoundedCapacity:
    def test_the_default_bound_is_explicit_and_finite(self) -> None:
        service = _service(ImmediateReader({}), clock=ThreadClock(caller=[0.0]))
        assert service.max_concurrent == DEFAULT_MAX_CONCURRENT_LOOKUPS
        assert DEFAULT_MAX_CONCURRENT_LOOKUPS == 1

    @pytest.mark.parametrize(
        "value", [0, -1, True, 1.5, "2", None, object()]
    )
    def test_an_invalid_bound_is_refused(self, value: object) -> None:
        with pytest.raises(EligibilityInputError):
            _service(ImmediateReader({}), clock=ThreadClock(caller=[0.0]),
                     max_concurrent=value)  # type: ignore[arg-type]

    def test_repeated_timeouts_cannot_accumulate_workers(self) -> None:
        reader = BlockingReader()
        service = _service(reader, clock=ThreadClock(caller=[100.0] * 8))

        for _ in range(5):
            with pytest.raises(EligibilityUnavailable):
                service.active_status(["E1"])

        # One attempt total: the bound refused every later call *before* any
        # new work started, so there is nothing to accumulate.
        assert reader.calls == 1
        assert len(_workers()) == 1

        reader.release.set()
        _wait_for_no_workers()
        assert _workers() == []

    def test_capacity_is_held_by_the_worker_not_by_the_waiting_caller(self) -> None:
        reader = BlockingReader()
        service = _service(reader, clock=ThreadClock(caller=[100.0] * 8))

        with pytest.raises(EligibilityUnavailable, match="budget"):
            service.active_status(["E1"])
        assert _workers(), "the worker outlived the caller, by design"

        # The slot is still occupied: the next call fails closed instead of
        # starting a second operation behind the stuck one.
        with pytest.raises(EligibilityUnavailable, match="bounded lookup capacity"):
            service.active_status(["E1"])
        assert reader.calls == 1

        reader.release.set()
        _wait_for_no_workers()

    def test_capacity_returns_only_after_the_operation_finished(self) -> None:
        reader = BlockingReader({"E1": True})
        service = _service(reader, clock=ThreadClock(caller=[100.0] * 8))

        with pytest.raises(EligibilityUnavailable):
            service.active_status(["E1"])

        reader.release.set()
        _wait_for_no_workers()

        # A fresh request now succeeds — the slot came back with the worker,
        # not with the timed-out caller.
        clock = ThreadClock(caller=[200.0, 200.0], worker=[200.1])
        fresh = _service(ImmediateReader({"E2": True}), clock=clock)
        assert fresh.active_status(["E2"]) == {"E2": True}

    def test_no_unbounded_queue_exists(self) -> None:
        """A refused call starts no thread and enqueues nothing."""

        reader = BlockingReader()
        service = _service(reader, clock=ThreadClock(caller=[100.0] * 4))
        with pytest.raises(EligibilityUnavailable):
            service.active_status(["E1"])

        before = len(_workers())
        for _ in range(10):
            with pytest.raises(EligibilityUnavailable):
                service.active_status(["E1"])
        assert len(_workers()) == before == 1
        assert reader.calls == 1

        reader.release.set()
        _wait_for_no_workers()


# ---------------------------------------------------------------------------
# B. Deadline semantics (monotonic, completion-instant based)
# ---------------------------------------------------------------------------


class TestDeadlineSemantics:
    def test_a_result_before_the_deadline_is_accepted(self) -> None:
        reader = ImmediateReader({"E1": True})
        clock = ThreadClock(caller=[100.0, 100.0], worker=[100.1])
        service = _service(reader, clock=clock)

        assert service.active_status(["E1"]) == {"E1": True}
        assert service.last_lookup_seconds == pytest.approx(0.1)

    def test_a_result_exactly_at_the_deadline_is_accepted(self) -> None:
        """Documented boundary: completion ``<=`` deadline is in time."""

        clock = ThreadClock(caller=[100.0, 100.0], worker=[100.5])
        service = _service(ImmediateReader({"E1": False}), clock=clock)
        assert service.active_status(["E1"]) == {"E1": False}

    def test_a_result_after_the_deadline_is_rejected_even_though_it_arrived(
        self,
    ) -> None:
        clock = ThreadClock(caller=[100.0, 100.0], worker=[100.5001])
        service = _service(ImmediateReader({"E1": True}), clock=clock)

        with pytest.raises(EligibilityUnavailable, match="budget"):
            service.active_status(["E1"])
        assert service.last_lookup_seconds is None

    def test_a_still_running_worker_times_the_request_out(self) -> None:
        reader = BlockingReader()
        service = _service(reader, clock=ThreadClock(caller=[100.0, 100.0]))

        with pytest.raises(EligibilityUnavailable, match="budget"):
            service.active_status(["E1"])
        assert reader.calls == 1

        reader.release.set()
        _wait_for_no_workers()

    def test_elapsed_is_measured_on_the_injected_clock_not_wall_time(self) -> None:
        """A wall-clock read would report ~1.7e9 s, not 0.1 s."""

        clock = ThreadClock(caller=[100.0, 100.0], worker=[100.1])
        service = _service(ImmediateReader({"E1": True}), clock=clock)

        service.active_status(["E1"])
        assert service.last_lookup_seconds == pytest.approx(0.1)
        # Exactly two caller reads (start + remaining wait) and one worker
        # completion read: the deadline is enforced, never audited afterwards.
        # The worker's read may interleave with the caller's, so only the
        # multiset is deterministic.
        assert len(clock.calls) == 3
        assert clock.calls.count(100.0) == 2
        assert clock.calls.count(100.1) == 1

    def test_worker_completing_between_join_and_the_check_is_classified_correctly(
        self,
    ) -> None:
        """The pre-P7.4.13 ``is_alive()`` race cannot exist any more."""

        clock = ThreadClock(caller=[100.0, 100.0], worker=[100.2])
        service = _service(ImmediateReader({"E1": True}), clock=clock)
        assert service.active_status(["E1"]) == {"E1": True}

        late_clock = ThreadClock(caller=[100.0, 100.0], worker=[100.9])
        late = _service(ImmediateReader({"E1": True}), clock=late_clock)
        with pytest.raises(EligibilityUnavailable):
            late.active_status(["E1"])


# ---------------------------------------------------------------------------
# C. Late-result isolation and failure classification
# ---------------------------------------------------------------------------


class TestLateResultIsolation:
    def test_a_late_result_cannot_answer_the_next_request(self) -> None:
        reader = BlockingReader({"A": True})
        service = _service(reader, clock=ThreadClock(caller=[100.0, 100.0]))

        with pytest.raises(EligibilityUnavailable):
            service.active_status(["A"])

        reader.release.set()
        _wait_for_no_workers()

        clock = ThreadClock(caller=[300.0, 300.0], worker=[300.1])
        fresh = _service(ImmediateReader({"B": True}), clock=clock)
        assert fresh.active_status(["B"]) == {"B": True}

    def test_no_result_is_retained_between_calls(self) -> None:
        clock = ThreadClock(caller=[100.0] * 4, worker=[100.1, 100.1])
        reader = ImmediateReader({"E1": True})
        service = _service(reader, clock=clock)

        assert service.active_status(["E1"]) == {"E1": True}
        reader.mapping = {}
        assert service.active_status(["E1"]) == {}

    def test_a_worker_failure_is_typed_and_sanitized(self) -> None:
        failure = RuntimeError(
            "could not connect postgresql://admin:sup3rs3cret@10.0.0.5/db "
            "while reading EMP-0042"
        )
        clock = ThreadClock(caller=[100.0, 100.0], worker=[100.1])
        service = _service(ImmediateReader({}, error=failure), clock=clock)

        with pytest.raises(EligibilityUnavailable) as caught:
            service.active_status(["EMP-0042"])

        message = str(caught.value)
        assert "RuntimeError" in message
        assert "sup3rs3cret" not in message
        assert "postgresql://" not in message
        assert "EMP-0042" not in message

    def test_a_worker_base_exception_becomes_a_typed_outage_not_a_result(
        self,
    ) -> None:
        clock = ThreadClock(caller=[100.0, 100.0], worker=[100.1])
        service = _service(ImmediateReader({}, error=SystemExit(3)), clock=clock)

        # Not ``SystemExit`` escaping the caller, and never a status mapping.
        with pytest.raises(EligibilityUnavailable):
            service.active_status(["E1"])
        assert service.last_lookup_seconds is None

    def test_a_malformed_answer_fails_closed(self) -> None:
        clock = ThreadClock(caller=[100.0, 100.0], worker=[100.1])
        service = _service(lambda ids: ["E1"], clock=clock)
        with pytest.raises(EligibilityUnavailable, match="expected a mapping"):
            service.active_status(["E1"])

    def test_non_boolean_status_is_a_contract_error(self) -> None:
        clock = ThreadClock(caller=[100.0, 100.0], worker=[100.1])
        service = _service(lambda ids: {"E1": "yes"}, clock=clock)
        with pytest.raises(EligibilityInputError):
            service.active_status(["E1"])


# ---------------------------------------------------------------------------
# D. Connection lifecycle through the production composition
# ---------------------------------------------------------------------------


class _Cursor:
    def __init__(self, rows: list[tuple[object, object]]) -> None:
        self._rows = rows

    def fetchall(self) -> list[tuple[object, object]]:
        return list(self._rows)


class _Connection:
    """Minimal psycopg-shaped connection with an observable lifecycle."""

    def __init__(
        self,
        rows: list[tuple[object, object]],
        *,
        gate: threading.Event | None = None,
        failure: BaseException | None = None,
    ) -> None:
        self.rows = rows
        self.gate = gate
        self.failure = failure
        self.closed = False
        self.commits = 0
        self.read_only = False
        self.executed = 0

    def execute(self, _sql: str, _params: object = ()) -> _Cursor:
        assert not self.closed, "statement on a closed connection"
        self.executed += 1
        if self.gate is not None:
            self.gate.wait(5.0)
        if self.failure is not None:
            raise self.failure
        return _Cursor(self.rows)

    def commit(self) -> None:
        assert not self.closed
        self.commits += 1

    def rollback(self) -> None:
        pass

    def close(self) -> None:
        if not self.closed:
            self.closed = True


def _composed(connection: _Connection, clock: ThreadClock) -> EligibilityService:
    return open_postgres_eligibility(
        dsn="postgresql://tester@127.0.0.1:5432/attendance",
        connection_opener=lambda _dsn: connection,
        monotonic=clock,
    )


class TestConnectionLifecycle:
    def test_the_connection_is_closed_after_a_successful_read(self) -> None:
        connection = _Connection([("E1", True), ("E2", False)])
        service = _composed(
            connection, ThreadClock(caller=[100.0, 100.0], worker=[100.1])
        )

        assert service.active_status(["E1", "E2", "E3"]) == {
            "E1": True,
            "E2": False,
        }
        assert connection.executed == 1
        assert connection.closed is True
        assert connection.commits == 1

    def test_the_connection_is_closed_after_a_statement_exception(self) -> None:
        connection = _Connection([], failure=RuntimeError("driver exploded"))
        service = _composed(
            connection, ThreadClock(caller=[100.0, 100.0], worker=[100.1])
        )

        with pytest.raises(EligibilityUnavailable):
            service.active_status(["E1"])
        assert connection.closed is True

    def test_a_timed_out_connection_is_still_owned_and_then_closed(self) -> None:
        gate = threading.Event()
        connection = _Connection([("E1", True)], gate=gate)
        service = _composed(connection, ThreadClock(caller=[100.0, 100.0]))

        with pytest.raises(EligibilityUnavailable):
            service.active_status(["E1"])

        # The caller gave up, but the connection is not abandoned: the worker
        # still owns it and closes it when the operation ends. At most one such
        # connection can exist, because the capacity bound refuses a second
        # lookup while this one is running.
        assert connection.closed is False
        with pytest.raises(EligibilityUnavailable, match="bounded lookup capacity"):
            service.active_status(["E1"])
        assert connection.executed == 1

        gate.set()
        _wait_for_no_workers()
        assert connection.closed is True

    def test_a_read_only_enforced_connection_is_used(self) -> None:
        connection = _Connection([("E1", True)])
        service = _composed(
            connection, ThreadClock(caller=[100.0, 100.0], worker=[100.1])
        )
        service.active_status(["E1"])
        assert connection.read_only is True


# ---------------------------------------------------------------------------
# E. The bounds that travel with the connection (F-P7412-08)
# ---------------------------------------------------------------------------


class TestConnectionBounds:
    def test_existing_operator_options_are_preserved(self, monkeypatch) -> None:
        captured: dict[str, str] = {}
        monkeypatch.setattr(
            db_module, "_connect", lambda conninfo: captured.setdefault(
                "conninfo", conninfo
            )
        )

        db_module.open_connection(
            "postgresql://tester@127.0.0.1:5432/attendance?options=-c%20search_path%3Dpublic",
            statement_timeout_ms=250,
        )

        conninfo = captured["conninfo"]
        assert "search_path=public" in conninfo
        assert "statement_timeout=250" in conninfo

    def test_a_sub_second_connect_bound_is_refused_not_silently_rounded(
        self, monkeypatch
    ) -> None:
        monkeypatch.setattr(db_module, "_connect", lambda conninfo: object())
        with pytest.raises(ValueError, match="whole number of seconds"):
            db_module.open_connection(
                "postgresql://tester@127.0.0.1:5432/attendance",
                connect_timeout=0.5,
            )

    def test_a_statement_bound_below_one_millisecond_is_refused(
        self, monkeypatch
    ) -> None:
        # ``statement_timeout=0`` disables the bound, so a value that would
        # serialize as 0 must never be sent.
        monkeypatch.setattr(db_module, "_connect", lambda conninfo: object())
        with pytest.raises(ValueError, match="at least 1 ms"):
            db_module.open_connection(
                "postgresql://tester@127.0.0.1:5432/attendance",
                statement_timeout_ms=0.5,
            )
