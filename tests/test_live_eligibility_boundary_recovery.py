"""Phase 7 P7.4.13 — attendance-boundary eligibility recovery (F-P7412-01).

The approved mid-run failure policy must hold at **both** eligibility
boundaries. These tests drive the real live loop (``run_live``) with scripted
doubles, and — for the attendance boundary — the **real**
``AttendanceEngine`` plus a real temporary journal, so "nothing was appended"
is observed on the persistence authority rather than on a mock.

No camera is opened, no model is loaded, no database is contacted, and no
biometric data exists.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

import src.integration_demo as demo_mod
from src.attendance import AttendanceEngine as RealAttendanceEngine
from src.attendance_store import AttendanceEventStore
from src.config import AppSettings
from src.eligibility import EligibilityUnavailable
from src.face_recognition import RecognitionResult, RecognitionStatus
from src.integration_demo import LiveModeConfig, run_live
from src.temporal_verification import (
    TemporalVerificationResult,
    TemporalVerificationStatus,
)

# Reuse the P7.4.11 live-wiring doubles (one install surface for the whole live
# path) without turning ``tests/`` into a package.
_WIRING = Path(__file__).with_name("test_live_eligibility_wiring.py")
_spec = importlib.util.spec_from_file_location("p7413_wiring_helpers", _WIRING)
assert _spec is not None and _spec.loader is not None
wiring = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(wiring)

_install = wiring._install
_Authority = wiring._Authority
_unknown = wiring._unknown
_FakeLiveness = wiring._FakeLiveness

_SECRET = "postgresql://admin:sup3rs3cret@10.0.0.5/db EMP-0042"


def _real_attendance(monkeypatch: pytest.MonkeyPatch) -> None:
    """Undo the wiring double so the **real** engine decides attendance.

    ``_install`` substitutes ``AttendanceEngine`` for a recording stub; the
    attendance-boundary statements under test (the eligibility revalidation, its
    raise, and the absence of any journal write) only exist on the real engine.
    """
    monkeypatch.setattr(
        "src.attendance.AttendanceEngine", RealAttendanceEngine
    )


def _matched(employee_id: str = "E1") -> RecognitionResult:
    return RecognitionResult(
        status=RecognitionStatus.MATCHED,
        employee_id=employee_id,
        best_score=0.93,
        runner_up_score=0.21,
        margin=0.72,
        reason="scripted",
    )


def _verified(employee_id: str = "E1") -> TemporalVerificationResult:
    return TemporalVerificationResult(
        status=TemporalVerificationStatus.VERIFIED,
        employee_id=employee_id,
    )


class _BoundaryAuthority:
    """Authoritative double that raises at the attendance boundary.

    The recognizer is scripted, so the *only* authority call in these tests is
    the engine's revalidation at the mutation boundary — the exact place the
    audit showed escaping the recovery handler. An unavailable authority
    there must reject the frame before any mutation.
    """

    def __init__(self, error: BaseException) -> None:
        self.error = error
        self.calls: list[tuple[str, ...]] = []

    def active_status(self, employee_ids):
        self.calls.append(tuple(employee_ids))
        raise self.error


# ---------------------------------------------------------------------------
# A. The attendance boundary (the F-P7412-01 escape path)
# ---------------------------------------------------------------------------


class TestAttendanceBoundaryRecovery:
    def test_boundary_failure_resets_evidence_and_the_loop_continues(
        self,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        tmp_path: Path,
    ) -> None:
        recorded = _install(
            monkeypatch,
            frame_count=3,
            script=[_matched(), _unknown(), _unknown()],
            verifications=[_verified()],
        )
        _real_attendance(monkeypatch)
        authority = _BoundaryAuthority(EligibilityUnavailable(_SECRET))
        settings = AppSettings(data_dir=tmp_path / "data")

        frames = run_live(
            settings=settings,
            config=LiveModeConfig(open_window=False),
            max_frames=3,
            eligibility=authority,
        )

        # The session survived the boundary failure and kept reading frames.
        assert frames == 3
        assert len(recorded["recognize_calls"]) == 3
        # The failed frame was revalidated once and never retried.
        assert len(authority.calls) == 1, "the boundary was asked exactly once"
        # Evidence was invalidated exactly once — for the failed frame.
        assert len(recorded["verifier_resets"]) == 1

        # No attendance side effect exists on the real journal authority.
        journal = AttendanceEventStore(settings).load_events()
        assert tuple(journal.events) == ()
        assert journal.incomplete_trailing_record is False

        out = capsys.readouterr().out
        assert "eligibility unavailable: frame rejected" in out
        assert "evidence reset, session continues" in out
        assert "eligibility outages: 1 frame(s) rejected" in out
        assert "check_in" not in out
        # Sanitized: no DSN, credential, employee ID, or exception text.
        assert "sup3rs3cret" not in out
        assert "postgresql://" not in out
        assert "EMP-0042" not in out

    def test_boundary_failure_invalidates_liveness_evidence_too(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        recorded = _install(
            monkeypatch,
            frame_count=1,
            script=[_matched()],
            verifications=[_verified()],
        )
        _real_attendance(monkeypatch)
        monkeypatch.setattr(demo_mod, "LivenessService", _FakeLiveness)
        # The liveness gate itself is covered by its own suite; here it is
        # opened so the *attendance* boundary is the statement under test.
        monkeypatch.setattr(
            demo_mod, "_liveness_allows_attendance", lambda *_a, **_k: True
        )
        authority = _BoundaryAuthority(EligibilityUnavailable(_SECRET))

        run_live(
            settings=AppSettings(data_dir=tmp_path / "data"),
            config=LiveModeConfig(open_window=False),
            max_frames=1,
            eligibility=authority,
            liveness_config=SimpleNamespace(),
        )

        liveness = _FakeLiveness.last
        assert liveness.resets == 1
        assert len(recorded["verifier_resets"]) == 1

    def test_durable_processing_failure_recovers_the_same_way(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        recorded = _install(
            monkeypatch,
            frame_count=2,
            script=[_matched(), _unknown()],
            verifications=[_verified()],
        )
        calls: list[object] = []

        class FailingDurable:
            def __init__(self, engine: object, _store: object) -> None:
                self.engine = engine

            def process(self, verification: object):
                calls.append(verification)
                raise EligibilityUnavailable(_SECRET)

        monkeypatch.setattr(
            "src.attendance_persistence.DurableAttendanceService", FailingDurable
        )
        monkeypatch.setattr(
            "src.attendance_store.AttendanceEventStore",
            lambda **_kw: SimpleNamespace(load_events=lambda: []),
        )
        monkeypatch.setattr(
            "src.attendance_recovery.recover_attendance_startup_state",
            lambda *_a, **_kw: SimpleNamespace(
                cooldown=SimpleNamespace(
                    anchors_restored=(),
                    expired_anchors=0,
                    future_timestamps_clamped=0,
                    incomplete_trailing_record=False,
                ),
                session=SimpleNamespace(
                    open_sessions_restored=(),
                    check_out_anchors_restored=(),
                    expired_check_out_anchors=0,
                ),
            ),
        )

        frames = run_live(
            settings=AppSettings(data_dir=tmp_path / "data"),
            config=LiveModeConfig(open_window=False, durable=True),
            max_frames=2,
            eligibility=_Authority(),
        )

        assert frames == 2
        assert len(calls) == 1, "the durable boundary was attempted once"
        assert len(recorded["verifier_resets"]) == 1

    def test_reset_failure_terminates_instead_of_continuing_on_stale_evidence(
        self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        recorded = _install(
            monkeypatch,
            frame_count=3,
            script=[EligibilityUnavailable(_SECRET), _unknown(), _unknown()],
        )

        class BrokenVerifier:
            def update(self, _result: object) -> TemporalVerificationResult:
                return TemporalVerificationResult(
                    status=TemporalVerificationStatus.INTERRUPTED
                )

            def reset(self) -> None:
                raise RuntimeError("reset exploded with EMP-0042 and a DSN")

        monkeypatch.setattr(
            "src.temporal_verification.TemporalVerifier", BrokenVerifier
        )

        with pytest.raises(RuntimeError):
            run_live(
                settings=AppSettings(),
                config=LiveModeConfig(open_window=False),
                max_frames=3,
                eligibility=_Authority(),
            )

        # Fail closed: the session ended instead of processing another frame
        # with evidence it could not invalidate.
        assert len(recorded["recognize_calls"]) == 1
        assert recorded["attendance_calls"] == []

        out = capsys.readouterr().out
        assert "could not be invalidated" in out
        assert "terminating the session instead of continuing with stale evidence" in out
        assert "sup3rs3cret" not in out
        assert "EMP-0042" not in out


# ---------------------------------------------------------------------------
# B. Regression: the recognition boundary keeps the same guarantees
# ---------------------------------------------------------------------------


class TestRecognitionBoundaryUnchanged:
    def test_no_attendance_side_effect_survives_a_recognition_failure(
        self,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        recorded = _install(
            monkeypatch,
            frame_count=2,
            script=[EligibilityUnavailable(_SECRET), _unknown()],
        )

        frames = run_live(
            settings=AppSettings(),
            config=LiveModeConfig(open_window=False),
            max_frames=2,
            eligibility=_Authority(),
        )

        assert frames == 2
        assert len(recorded["recognize_calls"]) == 2
        assert recorded["attendance_calls"] == []
        out = capsys.readouterr().out
        assert "eligibility unavailable: frame rejected" in out
        assert "sup3rs3cret" not in out
