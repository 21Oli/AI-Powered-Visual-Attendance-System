"""Operator-authorized check-in through the additive engine path.

Covers ``AttendanceEngine.operator_checkin``, the API service's journal replay
and durable append, deterministic recovery cases, and the shared process-local
mutation lock. All tests are offline and use temporary journals only.
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from src.api_service import (
    CHECKIN_COOLDOWN,
    CHECKIN_EMPLOYEE_INACTIVE,
    CHECKIN_NO_EMPLOYEE,
    CHECKIN_OPEN_SESSION_EXISTS,
    CHECKOUT_NO_OPEN_SESSION,
    OPERATOR_CHECKIN_AUTHORIZATION,
    AttendanceQueryService,
    CheckinRejected,
    CheckoutRejected,
)
from src.attendance import (
    REASON_AUTHORIZATION_REQUIRED,
    REASON_CHECKIN_COOLDOWN,
    REASON_INACTIVE_EMPLOYEE,
    REASON_OPEN_SESSION_EXISTS,
    AttendanceDecisionStatus,
    AttendanceEngine,
    AttendanceEvent,
    AttendanceInputError,
    AuthorizationSource,
    EventType,
    OperatorAuthorization,
)
from src.attendance_store import (
    AttendanceEventStore,
    AttendanceStorePersistenceError,
    CorruptAttendanceJournalError,
)
from src.config import AppSettings, AttendanceConfig
from src.employee import Employee

_NOW = datetime(2026, 11, 11, 9, 0, tzinfo=UTC)
_AUTH = OperatorAuthorization(operator="attendance_api")
_MISSING_HOOK = object()


class FakeClocks:
    def __init__(self, *, start: float = 1000.0) -> None:
        self.mono = start

    def mono_now(self) -> float:
        return self.mono

    def wall_now(self) -> datetime:
        return _NOW

    def advance(self, seconds: float) -> None:
        self.mono += seconds


def _engine(
    clocks: FakeClocks,
    *,
    active: bool = True,
    open_session: object = _MISSING_HOOK,
) -> AttendanceEngine:
    hook = (
        None
        if open_session is _MISSING_HOOK
        else (lambda _employee_id: open_session)
    )
    return AttendanceEngine(
        config=AttendanceConfig(
            check_in_cooldown_seconds=300.0,
            check_out_cooldown_seconds=300.0,
        ),
        clock_wall=clocks.wall_now,
        monotonic_clock=clocks.mono_now,
        active_status=lambda ids: {employee_id: active for employee_id in ids},
        open_session_lookup=hook,  # type: ignore[arg-type]
        event_id_factory=lambda: "ev-checkin",
    )


def _employee(employee_id: str = "E1", *, active: bool = True) -> Employee:
    return Employee(
        employee_id=employee_id,
        full_name="Ada Lovelace",
        is_active=active,
        created_at=_NOW,
    )


def _event(
    employee_id: str,
    event_type: EventType,
    at: datetime,
    tag: str,
) -> AttendanceEvent:
    return AttendanceEvent(
        event_id=tag,
        employee_id=employee_id,
        event_type=event_type,
        occurred_at=at,
    )


class _Ids:
    def __init__(self) -> None:
        self._next = 0

    def __call__(self) -> str:
        self._next += 1
        return f"ev-new-{self._next}"


class _FailingStore:
    def __init__(self, inner: AttendanceEventStore, error: Exception) -> None:
        self._inner = inner
        self._error = error
        self.append_calls = 0

    def load_events(self):
        return self._inner.load_events()

    def append(self, event: AttendanceEvent):
        self.append_calls += 1
        raise self._error


@dataclass
class Harness:
    service: AttendanceQueryService
    store: AttendanceEventStore
    employees: dict[str, Employee]

    def lookup(self, key: str) -> Employee | None:
        return self.employees.get(key)


def _harness(
    tmp_path: Path,
    *,
    employees: dict[str, Employee] | None = None,
    store: object | None = None,
) -> Harness:
    real = AttendanceEventStore(AppSettings(data_dir=tmp_path))
    rows = {"E1": _employee()} if employees is None else dict(employees)
    return Harness(
        service=AttendanceQueryService(
            store or real,
            active_status=lambda ids: {
                key: rows[key].is_active for key in ids if key in rows
            },
            clock_wall=lambda: _NOW,
            event_id_factory=_Ids(),
        ),
        store=real,
        employees=rows,
    )


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------


def test_operator_checkin_requires_authorization() -> None:
    engine = _engine(FakeClocks(), open_session=False)
    refused = engine.operator_checkin("E1", authorization=None)

    assert refused.status is AttendanceDecisionStatus.AUTHORIZATION_REQUIRED
    assert refused.event is None
    assert refused.reason_code == REASON_AUTHORIZATION_REQUIRED
    assert engine._check_in_anchors == {}
    assert engine._open_sessions == {}


@pytest.mark.parametrize("employee_id", ["", "   "])
def test_operator_checkin_rejects_blank_employee_id(employee_id: str) -> None:
    engine = _engine(FakeClocks(), open_session=False)
    with pytest.raises(AttendanceInputError):
        engine.operator_checkin(employee_id, authorization=_AUTH)


def test_operator_checkin_rejects_fresh_inactive_employee() -> None:
    engine = _engine(FakeClocks(), active=False, open_session=False)
    decision = engine.operator_checkin("E1", authorization=_AUTH)

    assert decision.status is AttendanceDecisionStatus.INACTIVE_EMPLOYEE
    assert decision.event is None
    assert decision.reason_code == REASON_INACTIVE_EMPLOYEE
    assert engine._check_in_anchors == {}
    assert engine._open_sessions == {}


def test_operator_checkin_rejects_existing_open_session() -> None:
    engine = _engine(FakeClocks(), active=True, open_session=True)
    decision = engine.operator_checkin("E1", authorization=_AUTH)

    assert decision.status is AttendanceDecisionStatus.SUPPRESSED
    assert decision.event is None
    assert decision.reason_code == REASON_OPEN_SESSION_EXISTS
    assert engine._check_in_anchors == {}
    assert engine._open_sessions == {}


def test_operator_checkin_missing_marker_without_hook_fails_closed() -> None:
    engine = _engine(FakeClocks(), active=True)
    decision = engine.operator_checkin("E1", authorization=_AUTH)

    assert decision.status is AttendanceDecisionStatus.SUPPRESSED
    assert decision.event is None
    assert decision.reason_code == REASON_OPEN_SESSION_EXISTS
    assert "without an open_session_lookup hook" in (decision.reason or "")
    assert engine._check_in_anchors == {}
    assert engine._open_sessions == {}


def test_operator_checkin_authoritative_hook_confirms_closed_session() -> None:
    clocks = FakeClocks()
    engine = _engine(clocks, active=True, open_session=False)
    decision = engine.operator_checkin("E1", authorization=_AUTH)

    assert decision.status is AttendanceDecisionStatus.EVENT_CREATED
    assert decision.event is not None
    assert decision.event.event_type is EventType.CHECK_IN
    assert decision.event.employee_id == "E1"
    assert decision.event.occurred_at == _NOW
    assert decision.event.event_id == "ev-checkin"
    assert decision.authorization is AuthorizationSource.OPERATOR_AUTHORIZATION
    assert engine._check_in_anchors == {"E1": 1000.0}
    assert engine._open_sessions == {"E1": 1000.0}


def test_operator_checkin_authoritative_hook_keeps_open_session_closed_for_checkin() -> None:
    engine = _engine(FakeClocks(), active=True, open_session=True)
    decision = engine.operator_checkin("E1", authorization=_AUTH)

    assert decision.status is AttendanceDecisionStatus.SUPPRESSED
    assert decision.reason_code == REASON_OPEN_SESSION_EXISTS
    assert decision.event is None
    assert engine._check_in_anchors == {}
    assert engine._open_sessions == {}


def test_operator_checkin_cooldown_after_checkout() -> None:
    clocks = FakeClocks()
    engine = _engine(clocks, active=True, open_session=False)

    first = engine.operator_checkin("E1", authorization=_AUTH)
    assert first.status is AttendanceDecisionStatus.EVENT_CREATED
    checkout = engine.operator_checkout("E1", authorization=_AUTH)
    assert checkout.status is AttendanceDecisionStatus.EVENT_CREATED
    assert engine._open_sessions == {}

    clocks.advance(299.0)
    before_anchor = dict(engine._check_in_anchors)
    second = engine.operator_checkin("E1", authorization=_AUTH)
    assert second.status is AttendanceDecisionStatus.SUPPRESSED
    assert second.event is None
    assert second.reason_code == REASON_CHECKIN_COOLDOWN
    assert engine._check_in_anchors == before_anchor
    assert engine._open_sessions == {}

    clocks.advance(1.0)
    third = engine.operator_checkin("E1", authorization=_AUTH)
    assert third.status is AttendanceDecisionStatus.EVENT_CREATED


def test_operator_checkin_refusal_does_not_mutate_state() -> None:
    clocks = FakeClocks()
    engine = _engine(clocks, active=True, open_session=False)
    first = engine.operator_checkin("E1", authorization=_AUTH)
    assert first.status is AttendanceDecisionStatus.EVENT_CREATED
    engine.operator_checkout("E1", authorization=_AUTH)
    assert engine._check_in_anchors == {"E1": 1000.0}
    assert engine._open_sessions == {}

    clocks.advance(10.0)
    refused = engine.operator_checkin("E1", authorization=_AUTH)
    assert refused.reason_code == REASON_CHECKIN_COOLDOWN
    assert engine._check_in_anchors == {"E1": 1000.0}
    assert engine._open_sessions == {}
    assert engine.tracked_employee_count() == 1


def test_operator_checkin_rejects_non_bool_hook_result() -> None:
    clocks = FakeClocks()
    engine = AttendanceEngine(
        config=AttendanceConfig(
            check_in_cooldown_seconds=300.0,
            check_out_cooldown_seconds=300.0,
        ),
        clock_wall=clocks.wall_now,
        monotonic_clock=clocks.mono_now,
        active_status=lambda ids: {employee_id: True for employee_id in ids},
        open_session_lookup=lambda _employee_id: "closed",  # type: ignore[arg-type]
    )
    with pytest.raises(AttendanceInputError):
        engine.operator_checkin("E1", authorization=_AUTH)


# ---------------------------------------------------------------------------
# Service and journal recovery
# ---------------------------------------------------------------------------


def test_service_creates_first_checkin_without_history(tmp_path: Path) -> None:
    h = _harness(tmp_path)
    event = h.service.checkin("E1", employee_lookup=h.lookup)

    assert event.event_type is EventType.CHECK_IN
    assert event.employee_id == "E1"
    assert event.event_id == "ev-new-1"
    assert event.occurred_at == _NOW
    assert list(h.store.load_events().events) == [event]


def test_service_reports_unknown_and_inactive_employee(tmp_path: Path) -> None:
    h = _harness(tmp_path)
    with pytest.raises(CheckinRejected) as missing:
        h.service.checkin("ghost", employee_lookup=h.lookup)
    assert missing.value.code == CHECKIN_NO_EMPLOYEE

    inactive = _harness(
        tmp_path, employees={"E1": _employee("E1", active=False)}
    )
    with pytest.raises(CheckinRejected) as refused:
        inactive.service.checkin("E1", employee_lookup=inactive.lookup)
    assert refused.value.code == CHECKIN_EMPLOYEE_INACTIVE
    assert list(inactive.store.load_events().events) == []


def test_service_checkin_cooldown_survives_a_later_checkout(tmp_path: Path) -> None:
    h = _harness(tmp_path)
    h.store.append(
        _event("E1", EventType.CHECK_IN, _NOW - timedelta(seconds=60), "ev-in")
    )
    h.store.append(
        _event("E1", EventType.CHECK_OUT, _NOW - timedelta(seconds=30), "ev-out")
    )
    before = list(h.store.load_events().events)

    with pytest.raises(CheckinRejected) as caught:
        h.service.checkin("E1", employee_lookup=h.lookup)
    assert caught.value.code == CHECKIN_COOLDOWN
    assert list(h.store.load_events().events) == before


def test_service_restores_latest_checkin_anchor_across_checkout_cycles(
    tmp_path: Path,
) -> None:
    h = _harness(tmp_path)
    h.store.append(
        _event("E1", EventType.CHECK_IN, _NOW - timedelta(minutes=10), "ev-in-1")
    )
    h.store.append(
        _event("E1", EventType.CHECK_OUT, _NOW - timedelta(minutes=9), "ev-out-1")
    )
    h.store.append(
        _event("E1", EventType.CHECK_IN, _NOW - timedelta(seconds=120), "ev-in-2")
    )
    h.store.append(
        _event("E1", EventType.CHECK_OUT, _NOW - timedelta(seconds=60), "ev-out-2")
    )
    before = list(h.store.load_events().events)

    with pytest.raises(CheckinRejected) as caught:
        h.service.checkin("E1", employee_lookup=h.lookup)
    assert caught.value.code == CHECKIN_COOLDOWN
    assert list(h.store.load_events().events) == before


def test_service_latest_checkin_after_checkout_cycle_is_an_open_session(
    tmp_path: Path,
) -> None:
    h = _harness(tmp_path)
    h.store.append(
        _event("E1", EventType.CHECK_IN, _NOW - timedelta(minutes=10), "ev-in-1")
    )
    h.store.append(
        _event("E1", EventType.CHECK_OUT, _NOW - timedelta(minutes=9), "ev-out-1")
    )
    h.store.append(
        _event("E1", EventType.CHECK_IN, _NOW - timedelta(seconds=120), "ev-in-2")
    )
    before = list(h.store.load_events().events)

    with pytest.raises(CheckinRejected) as caught:
        h.service.checkin("E1", employee_lookup=h.lookup)
    assert caught.value.code == CHECKIN_OPEN_SESSION_EXISTS
    assert list(h.store.load_events().events) == before


def test_service_old_checkin_then_checkout_allows_new_checkin(
    tmp_path: Path,
) -> None:
    h = _harness(tmp_path)
    h.store.append(
        _event("E1", EventType.CHECK_IN, _NOW - timedelta(minutes=10), "ev-in")
    )
    h.store.append(
        _event("E1", EventType.CHECK_OUT, _NOW - timedelta(minutes=9), "ev-out")
    )

    event = h.service.checkin("E1", employee_lookup=h.lookup)

    assert event.event_type is EventType.CHECK_IN
    assert [item.event_type for item in h.store.load_events().events] == [
        EventType.CHECK_IN,
        EventType.CHECK_OUT,
        EventType.CHECK_IN,
    ]


def test_service_multiple_employees_are_isolated(tmp_path: Path) -> None:
    employees = {"E1": _employee("E1"), "E2": _employee("E2")}
    h = _harness(tmp_path, employees=employees)
    h.store.append(
        _event("E1", EventType.CHECK_IN, _NOW - timedelta(seconds=60), "ev-e1-in")
    )
    h.store.append(
        _event("E1", EventType.CHECK_OUT, _NOW - timedelta(seconds=30), "ev-e1-out")
    )
    h.store.append(
        _event("E2", EventType.CHECK_IN, _NOW - timedelta(minutes=10), "ev-e2-in")
    )
    h.store.append(
        _event("E2", EventType.CHECK_OUT, _NOW - timedelta(minutes=9), "ev-e2-out")
    )

    event = h.service.checkin("E2", employee_lookup=h.lookup)
    assert event.employee_id == "E2"
    assert event.event_type is EventType.CHECK_IN

    with pytest.raises(CheckinRejected) as caught:
        h.service.checkin("E1", employee_lookup=h.lookup)
    assert caught.value.code == CHECKIN_COOLDOWN


def test_service_equal_timestamps_resolve_by_journal_position_for_closed_session(
    tmp_path: Path,
) -> None:
    h = _harness(tmp_path)
    at = _NOW - timedelta(seconds=30)
    h.store.append(_event("E1", EventType.CHECK_IN, at, "ev-in"))
    h.store.append(_event("E1", EventType.CHECK_OUT, at, "ev-out"))

    with pytest.raises(CheckinRejected) as caught:
        h.service.checkin("E1", employee_lookup=h.lookup)
    assert caught.value.code == CHECKIN_COOLDOWN


def test_service_equal_timestamps_resolve_by_journal_position_for_open_session(
    tmp_path: Path,
) -> None:
    h = _harness(tmp_path)
    at = _NOW - timedelta(seconds=30)
    h.store.append(_event("E1", EventType.CHECK_OUT, at, "ev-out"))
    h.store.append(_event("E1", EventType.CHECK_IN, at, "ev-in"))

    with pytest.raises(CheckinRejected) as caught:
        h.service.checkin("E1", employee_lookup=h.lookup)
    assert caught.value.code == CHECKIN_OPEN_SESSION_EXISTS


def test_service_corrupt_journal_fails_closed(tmp_path: Path) -> None:
    h = _harness(tmp_path)
    journal = h.store.journal_path
    journal.parent.mkdir(parents=True, exist_ok=True)
    original = b'{"not":"a record"}\n'
    journal.write_bytes(original)

    with pytest.raises(CorruptAttendanceJournalError):
        h.service.checkin("E1", employee_lookup=h.lookup)
    assert journal.read_bytes() == original


def test_service_durable_append_failure_does_not_report_success(
    tmp_path: Path,
) -> None:
    real = _harness(tmp_path)
    failing = _FailingStore(
        real.store, AttendanceStorePersistenceError("simulated fsync failure")
    )
    h = _harness(tmp_path, store=failing)

    with pytest.raises(AttendanceStorePersistenceError):
        h.service.checkin("E1", employee_lookup=h.lookup)

    assert failing.append_calls == 1
    assert list(real.store.load_events().events) == []


# ---------------------------------------------------------------------------
# Shared process-local mutation lock
# ---------------------------------------------------------------------------


class _GatedStore:
    def __init__(self, inner: AttendanceEventStore, gate: threading.Event) -> None:
        self._inner = inner
        self._gate = gate
        self.entered = threading.Event()
        self._state = threading.Lock()
        self.loads = 0
        self.in_flight = 0
        self.max_in_flight = 0
        self.appended: list[AttendanceEvent] = []

    def load_events(self):
        with self._state:
            self.loads += 1
            first = self.loads == 1
            self.in_flight += 1
            self.max_in_flight = max(self.max_in_flight, self.in_flight)
        try:
            if first:
                self.entered.set()
                self._gate.wait(5.0)
            return self._inner.load_events()
        finally:
            with self._state:
                self.in_flight -= 1

    def append(self, event: AttendanceEvent):
        with self._state:
            self.appended.append(event)
        return self._inner.append(event)


def _wait_for_second_blocked(
    gated: _GatedStore, second_started: threading.Event
) -> None:
    assert second_started.wait(5.0)
    deadline = time.monotonic() + 1.0
    while gated.loads == 1 and time.monotonic() < deadline:
        time.sleep(0.01)
    assert gated.loads == 1, "second request entered the critical section early"


def test_simultaneous_checkins_are_serialized_and_append_once(
    tmp_path: Path,
) -> None:
    real = _harness(tmp_path)
    gate = threading.Event()
    gated = _GatedStore(real.store, gate)
    h = _harness(tmp_path, store=gated)
    outcomes: list[object] = []
    second_started = threading.Event()

    def attempt(signal: threading.Event | None) -> None:
        if signal is not None:
            signal.set()
        try:
            outcomes.append(h.service.checkin("E1", employee_lookup=h.lookup))
        except CheckinRejected as exc:
            outcomes.append(exc.code)

    first = threading.Thread(target=attempt, args=(None,), daemon=True)
    second = threading.Thread(target=attempt, args=(second_started,), daemon=True)
    first.start()
    assert gated.entered.wait(5.0)
    second.start()
    _wait_for_second_blocked(gated, second_started)

    gate.set()
    first.join(10)
    second.join(10)
    assert not first.is_alive() and not second.is_alive()

    assert gated.max_in_flight == 1
    assert gated.loads == 2
    assert len(gated.appended) == 1
    assert sum(isinstance(o, AttendanceEvent) for o in outcomes) == 1
    assert [
        outcome for outcome in outcomes if isinstance(outcome, str)
    ] == [CHECKIN_OPEN_SESSION_EXISTS]
    assert [event.event_type for event in real.store.load_events().events] == [
        EventType.CHECK_IN
    ]


def test_checkin_racing_with_checkout_when_checkin_wins(tmp_path: Path) -> None:
    real = _harness(tmp_path)
    gate = threading.Event()
    gated = _GatedStore(real.store, gate)
    h = _harness(tmp_path, store=gated)
    outcomes: list[object] = []
    second_started = threading.Event()

    def checkin_attempt() -> None:
        try:
            outcomes.append(h.service.checkin("E1", employee_lookup=h.lookup))
        except CheckinRejected as exc:
            outcomes.append(exc.code)

    def checkout_attempt() -> None:
        second_started.set()
        try:
            outcomes.append(h.service.checkout("E1", employee_lookup=h.lookup))
        except CheckoutRejected as exc:
            outcomes.append(exc.code)

    first = threading.Thread(target=checkin_attempt, daemon=True)
    second = threading.Thread(target=checkout_attempt, daemon=True)
    first.start()
    assert gated.entered.wait(5.0)
    second.start()
    _wait_for_second_blocked(gated, second_started)

    gate.set()
    first.join(10)
    second.join(10)
    assert not first.is_alive() and not second.is_alive()

    assert gated.max_in_flight == 1
    assert gated.loads == 2
    assert [event.event_type for event in gated.appended] == [
        EventType.CHECK_IN,
        EventType.CHECK_OUT,
    ]
    assert len(outcomes) == 2
    assert all(isinstance(outcome, AttendanceEvent) for outcome in outcomes)
    assert [event.event_type for event in real.store.load_events().events] == [
        EventType.CHECK_IN,
        EventType.CHECK_OUT,
    ]


def test_checkin_racing_with_checkout_when_checkout_wins(tmp_path: Path) -> None:
    real = _harness(tmp_path)
    gate = threading.Event()
    gated = _GatedStore(real.store, gate)
    h = _harness(tmp_path, store=gated)
    outcomes: list[object] = []
    second_started = threading.Event()

    def checkout_attempt() -> None:
        try:
            outcomes.append(h.service.checkout("E1", employee_lookup=h.lookup))
        except CheckoutRejected as exc:
            outcomes.append(exc.code)

    def checkin_attempt() -> None:
        second_started.set()
        try:
            outcomes.append(h.service.checkin("E1", employee_lookup=h.lookup))
        except CheckinRejected as exc:
            outcomes.append(exc.code)

    first = threading.Thread(target=checkout_attempt, daemon=True)
    second = threading.Thread(target=checkin_attempt, daemon=True)
    first.start()
    assert gated.entered.wait(5.0)
    second.start()
    _wait_for_second_blocked(gated, second_started)

    gate.set()
    first.join(10)
    second.join(10)
    assert not first.is_alive() and not second.is_alive()

    assert gated.max_in_flight == 1
    assert gated.loads == 2
    assert len(gated.appended) == 1
    assert gated.appended[0].event_type is EventType.CHECK_IN
    assert outcomes.count(CHECKOUT_NO_OPEN_SESSION) == 1
    assert sum(isinstance(o, AttendanceEvent) for o in outcomes) == 1
    assert [event.event_type for event in real.store.load_events().events] == [
        EventType.CHECK_IN
    ]


def test_employee_lookup_is_inside_the_shared_lock(tmp_path: Path) -> None:
    h = _harness(tmp_path)
    entered = threading.Event()
    release = threading.Event()
    lookup_calls: list[str] = []
    first_lookup = True

    def gated_lookup(key: str) -> Employee | None:
        nonlocal first_lookup
        lookup_calls.append(key)
        if first_lookup:
            first_lookup = False
            entered.set()
            assert release.wait(5.0)
        return h.employees.get(key)

    outcomes: list[object] = []
    second_started = threading.Event()

    def first_attempt() -> None:
        try:
            outcomes.append(
                h.service.checkin("E1", employee_lookup=gated_lookup)
            )
        except CheckinRejected as exc:
            outcomes.append(exc.code)

    def second_attempt() -> None:
        second_started.set()
        try:
            outcomes.append(
                h.service.checkin("E1", employee_lookup=gated_lookup)
            )
        except CheckinRejected as exc:
            outcomes.append(exc.code)

    first = threading.Thread(target=first_attempt, daemon=True)
    second = threading.Thread(target=second_attempt, daemon=True)
    first.start()
    assert entered.wait(5.0)
    second.start()
    assert second_started.wait(5.0)
    deadline = time.monotonic() + 1.0
    while len(lookup_calls) == 1 and time.monotonic() < deadline:
        time.sleep(0.01)
    assert len(lookup_calls) == 1, "second request entered lookup before lock release"

    release.set()
    first.join(10)
    second.join(10)
    assert not first.is_alive() and not second.is_alive()
    assert len(outcomes) == 2
    assert sum(isinstance(o, AttendanceEvent) for o in outcomes) == 1
    assert outcomes.count(CHECKIN_OPEN_SESSION_EXISTS) == 1


def test_lock_is_released_when_employee_lookup_raises(tmp_path: Path) -> None:
    h = _harness(tmp_path)

    def boom(_key: str) -> Employee | None:
        raise RuntimeError("lookup failed")

    with pytest.raises(RuntimeError):
        h.service.checkin("E1", employee_lookup=boom)

    outcomes: list[object] = []

    def follow_up() -> None:
        try:
            outcomes.append(h.service.checkin("E1", employee_lookup=h.lookup))
        except Exception as exc:  # noqa: BLE001 - captured for assertion
            outcomes.append(exc)

    thread = threading.Thread(target=follow_up, daemon=True)
    thread.start()
    thread.join(2.0)
    assert not thread.is_alive(), "shared lock was not released after exception"
    assert len(outcomes) == 1
    assert isinstance(outcomes[0], AttendanceEvent)
    assert outcomes[0].event_type is EventType.CHECK_IN
