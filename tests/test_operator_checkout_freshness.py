"""Phase 7 P7.4.13 — operator check-out uses *fresh* authoritative eligibility.

F-P7412-04: the check-out mutation boundary used to be authorized by the
request-scoped ``Employee`` row, which was read before the open-session fold and
before the append — a deactivation landing in that window still produced a
check-out. These tests drive the real service and a real temporary journal, and
show that only the authority asked immediately before the mutation decides.

Offline: a temporary journal, in-memory employees, an injected authority. No
database, no camera, no biometric data.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

import src.api as api_module
from src.api_service import (
    CHECKOUT_EMPLOYEE_INACTIVE,
    AttendanceQueryService,
    CheckoutRejected,
    build_default_services,
)
from src.attendance import AttendanceEvent, EventType
from src.attendance_store import AttendanceEventStore
from src.config import AppSettings
from src.eligibility import EligibilityUnavailable
from src.employee import Employee

_NOW = datetime(2026, 11, 30, 9, 0, tzinfo=UTC)


def _employee(employee_id: str = "E1", *, active: bool = True) -> Employee:
    return Employee(
        employee_id=employee_id,
        full_name="Ada Lovelace",
        is_active=active,
        created_at=_NOW,
    )


class _Authority:
    """Authoritative batch double with call accounting."""

    def __init__(
        self,
        statuses: dict[str, bool] | None = None,
        *,
        error: BaseException | None = None,
    ) -> None:
        self.statuses = dict(statuses or {})
        self.error = error
        self.calls: list[tuple[str, ...]] = []

    def __call__(self, employee_ids):
        self.calls.append(tuple(employee_ids))
        if self.error is not None:
            raise self.error
        return {key: self.statuses[key] for key in employee_ids if key in self.statuses}


def _seed_check_in(store: AttendanceEventStore, employee_id: str = "E1") -> None:
    """Give the employee an open session so a check-out is legal at all."""

    store.append(
        AttendanceEvent(
            event_id=f"ev-in-{employee_id}",
            employee_id=employee_id,
            event_type=EventType.CHECK_IN,
            occurred_at=_NOW,
        )
    )


def _service(
    tmp_path: Path, authority, *, store: AttendanceEventStore | None = None
) -> tuple[AttendanceQueryService, AttendanceEventStore]:
    settings = AppSettings(data_dir=tmp_path)
    real = store or AttendanceEventStore(settings)
    return (
        AttendanceQueryService(real, active_status=authority),
        real,
    )


# ---------------------------------------------------------------------------
# A. Construction cannot bypass the authority
# ---------------------------------------------------------------------------


class TestConstruction:
    def test_an_authoritative_source_is_required(self, tmp_path: Path) -> None:
        settings = AppSettings(data_dir=tmp_path)
        with pytest.raises(TypeError):
            AttendanceQueryService(  # type: ignore[call-arg]
                AttendanceEventStore(settings)
            )

    @pytest.mark.parametrize("value", [None, "postgres", 7])
    def test_a_non_callable_source_is_refused(
        self, tmp_path: Path, value: object
    ) -> None:
        settings = AppSettings(data_dir=tmp_path)
        with pytest.raises(TypeError):
            AttendanceQueryService(
                AttendanceEventStore(settings),
                active_status=value,  # type: ignore[arg-type]
            )

    def test_production_composition_passes_the_repository_authority(
        self, tmp_path: Path
    ) -> None:
        settings = AppSettings(
            data_dir=tmp_path,
            database_url="postgresql://tester@127.0.0.1:5432/attendance",
        )
        _employees, attendance = build_default_services(settings)

        source = attendance._active_status  # noqa: SLF001 - wiring assertion
        assert callable(source)
        assert getattr(source, "__name__", "") == "active_status"
        assert type(getattr(source, "__self__", None)).__module__.startswith(
            "src.employee_repository"
        )


# ---------------------------------------------------------------------------
# B. The boundary asks the authority, never the request-scoped row
# ---------------------------------------------------------------------------


class TestFreshEligibility:
    def test_a_stale_active_row_cannot_authorize_a_checkout(
        self, tmp_path: Path
    ) -> None:
        authority = _Authority({"E1": False})
        service, store = _service(tmp_path, authority)
        _seed_check_in(store)
        before = tuple(store.load_events().events)

        # The request-scoped row still says "active": exactly the stale view.
        with pytest.raises(CheckoutRejected) as caught:
            service.checkout("E1", employee_lookup=lambda key: _employee(key))

        assert caught.value.code == CHECKOUT_EMPLOYEE_INACTIVE
        assert authority.calls == [("E1",)]
        assert tuple(store.load_events().events) == before, "nothing appended"

    def test_a_missing_employee_at_the_boundary_blocks_the_checkout(
        self, tmp_path: Path
    ) -> None:
        authority = _Authority({})
        service, store = _service(tmp_path, authority)
        _seed_check_in(store)
        before = tuple(store.load_events().events)

        with pytest.raises(CheckoutRejected) as caught:
            service.checkout("E1", employee_lookup=lambda key: _employee(key))

        assert caught.value.code == CHECKOUT_EMPLOYEE_INACTIVE
        assert tuple(store.load_events().events) == before

    def test_an_unavailable_authority_has_no_side_effect(self, tmp_path: Path) -> None:
        # The eligibility layer owns message sanitization (it emits a fixed,
        # class-name-only message); this layer's contract is to propagate that
        # typed outage unchanged — never re-wrap it, never turn it into a
        # business refusal or a success, never append.
        outage = EligibilityUnavailable(
            "authoritative employee eligibility is unavailable "
            "(underlying exception type: OperationalError)"
        )
        authority = _Authority(error=outage)
        service, store = _service(tmp_path, authority)
        _seed_check_in(store)
        before = tuple(store.load_events().events)

        with pytest.raises(EligibilityUnavailable) as caught:
            service.checkout("E1", employee_lookup=lambda key: _employee(key))

        assert caught.value is outage, "propagated unchanged, not re-wrapped"
        assert tuple(store.load_events().events) == before, "nothing appended"
        assert authority.calls == [("E1",)], "asked once, never retried"

    def test_a_fresh_active_result_authorizes_exactly_one_append(
        self, tmp_path: Path
    ) -> None:
        authority = _Authority({"E1": True})
        service, store = _service(tmp_path, authority)
        _seed_check_in(store)

        event = service.checkout("E1", employee_lookup=lambda key: _employee(key))

        assert event.event_type is EventType.CHECK_OUT
        events = tuple(store.load_events().events)
        assert [item.event_id for item in events] == ["ev-in-E1", event.event_id]
        assert authority.calls == [("E1",)]

    def test_deactivation_between_the_row_read_and_the_boundary_is_honoured(
        self, tmp_path: Path
    ) -> None:
        """The row says active, the authority is switched off mid-request."""

        statuses = {"E1": True}
        calls: list[tuple[str, ...]] = []

        def authority(employee_ids):
            calls.append(tuple(employee_ids))
            return {key: statuses[key] for key in employee_ids if key in statuses}

        service, store = _service(tmp_path, authority)
        _seed_check_in(store)
        before = tuple(store.load_events().events)

        def lookup(key: str) -> Employee:
            # The deactivation lands after the row was read but before the
            # mutation boundary asks the authority.
            statuses["E1"] = False
            return _employee(key)

        with pytest.raises(CheckoutRejected) as caught:
            service.checkout("E1", employee_lookup=lookup)

        assert caught.value.code == CHECKOUT_EMPLOYEE_INACTIVE
        assert tuple(store.load_events().events) == before
        assert calls == [("E1",)]


# ---------------------------------------------------------------------------
# C. Route classification of a boundary outage
# ---------------------------------------------------------------------------


class _Recorder:
    """Minimal mutation-audit recorder (the fields the classifier writes)."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, int]] = []

    def not_applied(self, _code: object, *, status: int) -> None:
        self.calls.append(("not_applied", status))

    def unknown(self, _code: object, *, status: int) -> None:
        self.calls.append(("unknown", status))


def test_an_eligibility_outage_is_classified_as_not_applied() -> None:
    """A read that failed before any mutation is a 503, never a 500."""

    recorder = _Recorder()
    response = api_module._record_unexpected_failure(
        recorder,
        EligibilityUnavailable(
            "authoritative employee eligibility is unavailable "
            "(underlying exception type: OperationalError)"
        ),
    )

    assert recorder.calls == [("not_applied", 503)]
    assert response is not None
    assert response.status_code == 503
    body = response.body.decode()
    assert "DATABASE_UNAVAILABLE" in body
    assert "OperationalError" not in body, "no driver detail in the envelope"
