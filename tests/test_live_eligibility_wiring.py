"""Phase 7 P7.4.11 — live eligibility wiring, DB-less startup refusal, and
mid-run eligibility failure handling (D-P7410-03/08, P7.4.10c).

The live loop is exercised through injected doubles only: no camera is opened,
no model is loaded, no database is contacted, and no biometric data exists.
Recognition, temporal verification, and the attendance engine are scripted, so
these tests measure **wiring and control flow**, never recognition quality.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

import src.integration_demo as demo_mod
from src.config import AppSettings
from src.eligibility import EligibilityUnavailable
from src.face_detection import FaceDetection
from src.face_recognition import RecognitionResult, RecognitionStatus
from src.integration_demo import LiveModeConfig, run_live
from src.quality import FaceQuality, FaceQualityDecision
from src.temporal_verification import (
    TemporalVerificationResult,
    TemporalVerificationStatus,
)


class _Authority:
    """Injected authoritative status double (no database is used)."""

    def __init__(self, statuses: dict[str, bool] | None = None) -> None:
        self.statuses = dict(statuses or {})
        self.calls: list[tuple[str, ...]] = []

    def active_status(self, employee_ids):
        self.calls.append(tuple(employee_ids))
        return {e: self.statuses.get(e, True) for e in employee_ids}


def _unknown() -> RecognitionResult:
    return RecognitionResult(
        status=RecognitionStatus.UNKNOWN,
        employee_id=None,
        best_score=0.1,
        runner_up_score=None,
        margin=None,
        reason="scripted",
    )


def _install(
    monkeypatch: pytest.MonkeyPatch,
    *,
    frame_count: int,
    script: list,
    verifications: list[TemporalVerificationResult] | None = None,
) -> dict[str, list]:
    """Install scripted doubles for every live-mode collaborator."""
    recorded: dict[str, list] = {
        "camera_opens": [],
        "recognizer_kwargs": [],
        "recognize_calls": [],
        "attendance_kwargs": [],
        "attendance_calls": [],
        "verifier_resets": [],
        "liveness_resets": [],
    }

    monkeypatch.setattr(
        demo_mod,
        "live_prerequisites",
        lambda **kw: SimpleNamespace(
            yunet_available=True,
            yunet_path=Path("models/yunet.onnx"),
            sface_available=True,
            sface_path=Path("models/sface.onnx"),
        ),
    )

    class FakeDetector:
        def load(self) -> None:
            pass

        def detect(self, _frame: object) -> list[FaceDetection]:
            # A real detection value: liveness reads its landmarks.
            return [
                FaceDetection(
                    x=0, y=0, width=32, height=32, confidence=0.9
                )
            ]

    monkeypatch.setattr(demo_mod, "FaceDetector", FakeDetector)

    quality = FaceQuality(
        decision=FaceQualityDecision.ACCEPT,
        reason=None,
        sharpness=200.0,
        brightness=128.0,
        pose_yaw_ratio=None,
        pose_pitch_ratio=None,
        box=(0, 0, 32, 32),
    )

    class FakeAssessor:
        def assess_frame_faces(self, _detections: object) -> None:
            return None

        def assess_face(self, _frame: object, _detection: object) -> FaceQuality:
            return quality

    monkeypatch.setattr(demo_mod, "FaceQualityAssessor", FakeAssessor)

    frames = [np.zeros((48, 48, 3), dtype=np.uint8) for _ in range(frame_count)]

    class FakeCamera:
        def __init__(self, *_args: object, **_kwargs: object) -> None:
            self._idx = 0
            recorded["camera_opens"].append(True)

        @property
        def is_open(self) -> bool:
            return True

        def open(self) -> None:
            pass

        def read_frame(self):
            if self._idx >= len(frames):
                return False, None
            self._idx += 1
            return True, frames[self._idx - 1]

        def release(self) -> None:
            pass

    monkeypatch.setattr("src.camera.CameraService", FakeCamera)

    class FakeEmbedder:
        def load(self) -> None:
            pass

    monkeypatch.setattr("src.face_embedding.FaceEmbedder", FakeEmbedder)

    class FakeRecognizer:
        def __init__(self, **kwargs: object) -> None:
            recorded["recognizer_kwargs"].append(kwargs)

        def recognize(self, _crop: object) -> RecognitionResult:
            recorded["recognize_calls"].append(True)
            step = script.pop(0)
            if isinstance(step, BaseException):
                raise step
            return step

    monkeypatch.setattr("src.face_recognition.FaceRecognitionService", FakeRecognizer)

    scripted_verifications = list(verifications or [])

    class FakeVerifier:
        def update(self, _result: object) -> TemporalVerificationResult:
            if scripted_verifications:
                return scripted_verifications.pop(0)
            return TemporalVerificationResult(
                status=TemporalVerificationStatus.INTERRUPTED
            )

        def reset(self) -> None:
            recorded["verifier_resets"].append(True)

    monkeypatch.setattr(
        "src.temporal_verification.TemporalVerifier", FakeVerifier
    )

    class FakeAttendance:
        def __init__(self, **kwargs: object) -> None:
            recorded["attendance_kwargs"].append(kwargs)

        def update(self, verification: object):
            recorded["attendance_calls"].append(verification)
            return SimpleNamespace(status=SimpleNamespace(value="check_in"))

    monkeypatch.setattr("src.attendance.AttendanceEngine", FakeAttendance)

    return recorded


class _FakeLiveness:
    track_id = 1

    def __init__(self, **_kwargs: object) -> None:
        self.resets = 0
        _FakeLiveness.last = self

    def observe(self, _observation: object) -> None:
        return None

    def record_rejected_frame(self, *_args: object, **_kwargs: object) -> None:
        return None

    def consume_live(self) -> bool:
        return False

    def reset(self, *_args: object, **_kwargs: object) -> None:
        self.resets += 1


# ---------------------------------------------------------------------------
# A. Startup: authoritative eligibility is mandatory
# ---------------------------------------------------------------------------


class TestStartupRefusal:
    def test_live_refuses_to_start_without_an_authoritative_source(
        self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        recorded = _install(
            monkeypatch, frame_count=1, script=[_unknown()]
        )
        # No DSN anywhere: resolution reports "unconfigured".
        monkeypatch.setattr("src.db.resolve_dsn", lambda _dsn=None: None)

        frames = run_live(
            settings=AppSettings(),
            config=LiveModeConfig(open_window=False),
            max_frames=1,
        )

        assert frames == 0
        assert recorded["camera_opens"] == [], "no camera may be opened"
        assert recorded["recognize_calls"] == []
        out = capsys.readouterr().out
        assert "ABORTED" in out
        assert "ATTENDANCE_DATABASE_URL" in out
        assert "manifest is not an active-status authority" in out

    def test_environment_dsn_is_honoured_when_settings_field_is_none(
        self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """F-P7410-01: eligibility must not be gated on ``settings.database_url``."""
        _install(monkeypatch, frame_count=0, script=[])
        monkeypatch.setenv(
            "ATTENDANCE_DATABASE_URL", "postgresql://env@127.0.0.1:5432/db"
        )
        settings = AppSettings()
        assert settings.database_url is None

        built: list[object] = []

        def fake_builder(*, dsn=None, **_kwargs: object) -> _Authority:
            built.append(dsn)
            return _Authority()

        monkeypatch.setattr(
            "src.eligibility.open_postgres_eligibility", fake_builder
        )

        frames = run_live(
            settings=settings,
            config=LiveModeConfig(open_window=False),
            max_frames=1,
        )

        assert built == [None], "the real service must be built from the environment"
        assert frames == 0
        out = capsys.readouterr().out
        assert "ABORTED" not in out
        assert "PostgreSQL employee.is_active is the sole current active-status" in out


# ---------------------------------------------------------------------------
# B. Both gates receive the one authority
# ---------------------------------------------------------------------------


class TestAuthorityWiring:
    def test_one_authority_reaches_recognition_and_the_attendance_boundary(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        recorded = _install(monkeypatch, frame_count=1, script=[_unknown()])
        authority = _Authority()

        frames = run_live(
            settings=AppSettings(),
            config=LiveModeConfig(open_window=False),
            max_frames=1,
            eligibility=authority,
        )

        assert frames == 1
        recognizer_kwargs = recorded["recognizer_kwargs"][0]
        attendance_kwargs = recorded["attendance_kwargs"][0]
        assert recognizer_kwargs["active_status_lookup"] == authority.active_status
        assert attendance_kwargs["active_status"] == authority.active_status

    def test_durable_mode_wires_the_attendance_boundary_too(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        recorded = _install(monkeypatch, frame_count=0, script=[])
        authority = _Authority()

        class RecordingDurable:
            def __init__(self, engine: object, _store: object) -> None:
                self.engine = engine
                recorded["durable"] = [engine]

            def process(self, verification: object):
                return SimpleNamespace(
                    status=SimpleNamespace(value="no_event"),
                    decision=SimpleNamespace(status=SimpleNamespace(value="none")),
                )

        monkeypatch.setattr(
            "src.attendance_persistence.DurableAttendanceService", RecordingDurable
        )
        monkeypatch.setattr(
            "src.attendance_store.AttendanceEventStore",
            # The journal-backed open-session hook requires a load_events()
            # contract; an empty journal is enough for a wiring check.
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

        run_live(
            settings=AppSettings(data_dir=tmp_path / "data"),
            config=LiveModeConfig(open_window=False, durable=True),
            max_frames=0,
            eligibility=authority,
        )
        assert recorded["attendance_kwargs"][0]["active_status"] == (
            authority.active_status
        )


# ---------------------------------------------------------------------------
# C. Mid-run failure policy (P7.4.10c)
# ---------------------------------------------------------------------------


class TestMidRunFailure:
    def test_frame_rejected_evidence_reset_and_loop_continues(
        self, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        outage = EligibilityUnavailable(
            "authoritative employee eligibility is unavailable "
            "postgresql://admin:sup3rs3cret@10.0.0.5/db EMP-0042"
        )
        recorded = _install(
            monkeypatch,
            frame_count=3,
            script=[_unknown(), outage, _unknown()],
        )
        authority = _Authority()

        frames = run_live(
            settings=AppSettings(),
            config=LiveModeConfig(open_window=False),
            max_frames=3,
            eligibility=authority,
        )

        # The camera loop kept running through the outage.
        assert frames == 3
        assert len(recorded["recognize_calls"]) == 3, "one attempt per frame, no retry"
        # Evidence was invalidated exactly once (the failing frame).
        assert len(recorded["verifier_resets"]) == 1
        # No attendance decision at all: no frame was authorized.
        assert recorded["attendance_calls"] == []

        out = capsys.readouterr().out
        assert "eligibility unavailable: frame rejected" in out
        assert "evidence reset, session continues" in out
        assert "eligibility outages: 1 frame(s) rejected" in out
        # Sanitized: no DSN, credential, employee ID, or exception text.
        assert "sup3rs3cret" not in out
        assert "postgresql://" not in out
        assert "EMP-0042" not in out

    def test_liveness_state_is_reset_on_an_eligibility_failure(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        outage = EligibilityUnavailable("database unavailable (test double)")
        recorded = _install(
            monkeypatch,
            frame_count=2,
            script=[outage, _unknown()],
        )
        monkeypatch.setattr(demo_mod, "LivenessService", _FakeLiveness)

        run_live(
            settings=AppSettings(),
            config=LiveModeConfig(open_window=False),
            max_frames=2,
            eligibility=_Authority(),
            liveness_config=SimpleNamespace(),
        )

        liveness = _FakeLiveness.last
        assert liveness.resets == 1
        assert len(recorded["verifier_resets"]) == 1

    def test_recovery_requires_a_fresh_lookup_and_fresh_evidence(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """After a failure, the next frame starts a full new streak."""
        outage = EligibilityUnavailable("database unavailable (test double)")
        recorded = _install(
            monkeypatch,
            frame_count=2,
            script=[outage, _unknown()],
            verifications=[
                TemporalVerificationResult(status=TemporalVerificationStatus.COLLECTING)
            ],
        )
        run_live(
            settings=AppSettings(),
            config=LiveModeConfig(open_window=False),
            max_frames=2,
            eligibility=_Authority(),
        )
        # The post-outage frame was verified from scratch (the scripted
        # COLLECTING result reports a fresh, non-verified streak) and no
        # attendance decision was taken.
        assert len(recorded["recognize_calls"]) == 2
        assert recorded["attendance_calls"] == []
        assert len(recorded["verifier_resets"]) == 1
