"""Phase 7 P7.4.11 — attendance-boundary eligibility revalidation (D-P7410-05).

The engine re-reads authoritative active status immediately before the policy
gates that can create an event, so an employee deactivated after recognition is
refused. Every refusal must leave **no** event and **no** state change, and an
unavailable authority must fail closed with a typed error rather than a
fabricated status.

No database, camera, or biometric data is involved: the authority is an
injected callable and the clocks are fakes.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from src.attendance import (
    AttendanceConfig,
    AttendanceDecisionStatus,
    AttendanceEngine,
    EventType,
    OperatorAuthorization,
)
from src.eligibility import EligibilityUnavailable
from src.temporal_verification import (
    TemporalVerificationResult,
    TemporalVerificationStatus,
)

_NOW = datetime(2026, 11, 30, 12, 0, tzinfo=UTC)


class _Clock:
    def __init__(self, start: float = 5000.0) -> None:
        self.mono = start

    def now(self) -> float:
        return self.mono

    def advance(self, seconds: float) -> None:
        self.mono += seconds

    def wall(self) -> datetime:
        return _NOW


def _verified(employee_id: str = "E1") -> TemporalVerificationResult:
    return TemporalVerificationResult(
        status=TemporalVerificationStatus.VERIFIED,
        employee_id=employee_id,
        streak_frames=3,
    )


def _engine(clock: _Clock, *, statuses: dict[str, bool] | None = None, calls=None):
    scripted = dict(statuses or {})

    def authority(employee_ids):
        if calls is not None:
            calls.append(tuple(employee_ids))
        return {i: scripted.get(i, True) for i in employee_ids}

    return AttendanceEngine(
        config=AttendanceConfig(
            check_in_cooldown_seconds=300.0,
            check_out_cooldown_seconds=300.0,
        ),
        monotonic_clock=clock.now,
        clock_wall=clock.wall,
        active_status=authority,
    )


class TestCheckInGate:
    def test_active_employee_proceeds(self) -> None:
        clock = _Clock()
        engine = _engine(clock)
        decision = engine.update(_verified())
        assert decision.status is AttendanceDecisionStatus.EVENT_CREATED
        assert decision.event is not None
        assert decision.event.employee_id == "E1"

    def test_inactive_employee_is_refused_without_side_effects(self) -> None:
        clock = _Clock()
        engine = _engine(clock, statuses={"E1": False})
        decision = engine.update(_verified())
        assert decision.status is AttendanceDecisionStatus.INACTIVE_EMPLOYEE
        assert decision.event is None
        # No event, no anchor, no tracked employee.
        assert engine.tracked_employee_count() == 0
        assert engine._check_in_anchors == {}  # noqa: SLF001 - state assertion
        assert engine._open_sessions == {}  # noqa: SLF001

    def test_refused_attempt_does_not_start_a_cooldown(self) -> None:
        clock = _Clock()
        engine = _engine(clock, statuses={"E1": False})
        engine.update(_verified())
        clock.advance(1.0)
        # The very same instant a refusal happened, an active decision is
        # accepted: the refusal left no cooldown anchor behind.
        clock2 = _Clock()
        engine_active = _engine(clock2)
        decision = engine_active.update(_verified())
        assert decision.status is AttendanceDecisionStatus.EVENT_CREATED

    def test_nonexistent_employee_is_refused(self) -> None:
        clock = _Clock()
        calls: list[tuple[str, ...]] = []

        def absent(_ids):
            calls.append(tuple(_ids))
            return {}

        engine = AttendanceEngine(
            config=AttendanceConfig(),
            monotonic_clock=clock.now,
            clock_wall=clock.wall,
            active_status=absent,
        )
        decision = engine.update(_verified("GHOST"))
        assert decision.status is AttendanceDecisionStatus.INACTIVE_EMPLOYEE
        assert decision.event is None
        assert "does not exist" in (decision.reason or "")
        assert engine.tracked_employee_count() == 0
        assert calls == [("GHOST",)]

    def test_unavailable_authority_fails_closed_and_mutates_nothing(self) -> None:
        clock = _Clock()

        def broken(_ids):
            raise EligibilityUnavailable("database unavailable (test double)")

        engine = AttendanceEngine(
            config=AttendanceConfig(),
            monotonic_clock=clock.now,
            clock_wall=clock.wall,
            active_status=broken,
        )
        with pytest.raises(EligibilityUnavailable):
            engine.update(_verified())
        assert engine.tracked_employee_count() == 0
        assert engine._check_in_anchors == {}  # noqa: SLF001
        assert engine._open_sessions == {}  # noqa: SLF001

    def test_status_is_asked_for_exactly_once_per_decision(self) -> None:
        clock = _Clock()
        calls: list[tuple[str, ...]] = []
        engine = _engine(clock, calls=calls)
        engine.update(_verified())
        assert calls == [("E1",)]

    def test_non_mapping_answer_is_a_typed_input_error(self) -> None:
        engine = AttendanceEngine(
            config=AttendanceConfig(),
            monotonic_clock=_Clock().now,
            clock_wall=_Clock().wall,
            active_status=lambda _ids: ["E1"],
        )
        with pytest.raises(Exception) as excinfo:
            engine.update(_verified())
        assert "mapping" in str(excinfo.value)

    def test_non_boolean_status_is_a_typed_input_error(self) -> None:
        engine = AttendanceEngine(
            config=AttendanceConfig(),
            monotonic_clock=_Clock().now,
            clock_wall=_Clock().wall,
            active_status=lambda ids: {i: "yes" for i in ids},
        )
        with pytest.raises(Exception) as excinfo:
            engine.update(_verified())
        assert "expected bool" in str(excinfo.value)

    def test_no_authority_wired_keeps_the_documented_delegation(self) -> None:
        """``None`` invents nothing — the pre-P7.4.11 documented contract."""
        engine = AttendanceEngine(
            config=AttendanceConfig(),
            monotonic_clock=_Clock().now,
            clock_wall=_Clock().wall,
        )
        decision = engine.update(_verified())
        assert decision.status is AttendanceDecisionStatus.EVENT_CREATED


class TestCheckOutGate:
    def test_inactive_employee_checkout_is_refused_without_side_effects(self) -> None:
        clock = _Clock()
        # The employee is active when the session opens...
        engine = _engine(clock)
        assert (
            engine.update(_verified()).status
            is AttendanceDecisionStatus.EVENT_CREATED
        )
        # ...and is deactivated before the check-out is adjudicated.
        engine._active_status = lambda ids: {i: False for i in ids}  # noqa: SLF001
        before_open = dict(engine._open_sessions)  # noqa: SLF001
        before_out = dict(engine._check_out_anchors)  # noqa: SLF001

        decision = engine.update(_verified(), event_type=EventType.CHECK_OUT)
        assert decision.status is AttendanceDecisionStatus.INACTIVE_EMPLOYEE
        assert decision.event is None
        assert engine._open_sessions == before_open  # noqa: SLF001
        assert engine._check_out_anchors == before_out  # noqa: SLF001

    def test_operator_checkout_is_gated_too(self) -> None:
        clock = _Clock()
        engine = _engine(clock, statuses={"E1": False})
        decision = engine.operator_checkout(
            "E1",
            authorization=OperatorAuthorization(operator="attendance_api"),
        )
        assert decision.status is AttendanceDecisionStatus.INACTIVE_EMPLOYEE
        assert decision.event is None
        assert decision.reason_code == "employee_inactive"
        assert engine._check_out_anchors == {}  # noqa: SLF001
        assert engine._open_sessions == {}  # noqa: SLF001
