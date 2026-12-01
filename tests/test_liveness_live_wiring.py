"""AUD-01 — the *actual* ``run_live`` loop, exercised offline and deterministically.

P7.3 shipped helper-level integration tests that re-implemented the composition
in a local ``Pipeline`` class. This module drives the real
:func:`src.integration_demo.run_live` orchestrator instead, with every external
boundary replaced by a synthetic double:

* frame source (``src.camera.CameraService``),
* detector and quality assessor (module-level names in ``integration_demo``),
* embedder, embedding storage and recognizer (their own modules),
* attendance engine (subclassed: real behaviour, recorded calls), and
* the durable service (recorded calls; returns a real engine decision).

The liveness service, the temporal verifier, the attendance engine's own
logic, the durable composition and the loop itself stay **real**. The only
liveness subclass is a transparent spy that records calls and delegates.

No camera, no model file, no image of a person, no biometric embedding, no
employee record, no journal and no database are involved: frames are zero-filled
arrays, identities are synthetic constants, and every run uses ``tmp_path``.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

import src.attendance as attendance_mod
import src.attendance_persistence as persistence_mod
import src.camera as camera_mod
import src.embedding_storage as storage_mod
import src.face_embedding as embedding_mod
import src.face_recognition as recognition_mod
import src.integration_demo as demo_mod
from src.attendance_persistence import DurableAttendanceStatus
from src.attendance_store import AttendanceEventStore
from src.config import AppSettings, LivenessConfig
from src.face_detection import FaceDetection
from src.face_recognition import RecognitionResult, RecognitionStatus
from src.integration_demo import LiveModeConfig, run_live
from src.liveness import LivenessService
from src.quality import FaceQuality, FaceQualityDecision

#: Synthetic identity — never a real employee.
EMPLOYEE = "EMP-AUD01"

BOX = (100, 60, 120, 120)
LANDMARKS = ((140, 100), (190, 100), (165, 140), (145, 170), (185, 170))

#: Test-only liveness values (the shipped configuration has no defaults).
FIXTURE_CONFIG = LivenessConfig(
    min_observations=3,
    max_observations=16,
    min_window_s=0.30,
    max_window_s=2.0,
    min_observation_interval_s=0.02,
    max_frame_gap_s=0.5,
    min_observation_rate_hz=2.0,
    static_ratio_floor=0.002,
    max_motion_ratio=0.2,
    track_centroid_ratio=0.25,
    track_iou_floor=0.5,
    track_scale_drift=0.25,
    landmark_box_slack=0.5,
    live_ttl_s=0.5,
    terminal_ttl_s=5.0,
)

MATCHED = RecognitionStatus.MATCHED
UNKNOWN = RecognitionStatus.UNKNOWN

#: Detector script entry: (landmark dx, box dx, box dy) or ``None`` for a
#: detection that carries no landmarks at all.
Spec = tuple[int, int, int] | None


class FakeClock:
    """Shared monotonic clock; the fake camera advances it once per frame."""

    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def _frame() -> np.ndarray:
    """A synthetic, person-free frame (zeros; never an image of anyone)."""
    return np.zeros((240, 320, 3), dtype=np.uint8)


def _fake_wall() -> Any:
    from datetime import UTC, datetime

    return lambda: datetime(2026, 11, 28, 9, 0, 0, tzinfo=UTC)


def _settings(tmp_path: Path) -> AppSettings:
    return AppSettings(
        data_dir=tmp_path / "data", log_dir=tmp_path / "logs"
    )


def _install(
    monkeypatch: pytest.MonkeyPatch,
    *,
    clock: FakeClock,
    specs: list[Spec],
    recognition: list[RecognitionStatus] | None = None,
    frame_step: float = 0.1,
) -> dict[str, Any]:
    """Replace every external boundary; return the recorders."""
    recognition = recognition or [MATCHED] * len(specs)
    prereqs = demo_mod._LivePrereq(
        yunet_available=True,
        yunet_path=Path("fake-yunet.onnx"),
        sface_available=True,
        sface_path=Path("fake-sface.onnx"),
    )
    monkeypatch.setattr(demo_mod, "live_prerequisites", lambda **_kw: prereqs)

    class FakeDetector:
        def __init__(self) -> None:
            self.index = 0
            self._backend = None

        def load(self) -> None:
            pass

        def detect(self, frame: Any) -> list[FaceDetection]:
            spec = specs[min(self.index, len(specs) - 1)]
            self.index += 1
            box_dx, box_dy = (0, 0) if spec is None else (spec[1], spec[2])
            if spec is None:
                landmarks = None
            else:
                # The synthetic face moves as a whole: landmark offsets follow
                # the box translation (facial jitter is ``dx`` on top of it).
                dx = spec[0]
                landmarks = tuple(
                    (x + dx + box_dx, y + box_dy) for x, y in LANDMARKS
                )
            return [
                FaceDetection(
                    x=BOX[0] + box_dx,
                    y=BOX[1] + box_dy,
                    width=BOX[2],
                    height=BOX[3],
                    confidence=0.99,
                    landmarks=landmarks,
                )
            ]

    class FakeAssessor:
        def assess_frame_faces(self, detections: Any) -> None:
            return None

        def assess_face(self, frame: Any, detection: Any) -> FaceQuality:
            # The measured box is the detection's (already clamped in the real
            # assessor); liveness consumes exactly this box.
            return FaceQuality(
                decision=FaceQualityDecision.ACCEPT,
                reason=None,
                sharpness=100.0,
                brightness=120.0,
                pose_yaw_ratio=0.0,
                pose_pitch_ratio=0.0,
                box=(detection.x, detection.y, detection.width, detection.height),
            )

    class FakeCamera:
        def __init__(self, config: Any) -> None:
            self._reads = 0

        @property
        def is_open(self) -> bool:
            return True

        def open(self) -> None:
            pass

        def read_frame(self) -> tuple[bool, Any]:
            if self._reads >= len(specs):
                return False, None
            self._reads += 1
            clock.now += frame_step
            return True, _frame()

        def release(self) -> None:
            pass

    class FakeEmbedder:
        def load(self) -> None:
            pass

        def embed(self, crop: Any) -> Any:
            return np.zeros(128, dtype=np.float32)

    class FakeRecognizer:
        def __init__(self) -> None:
            self.calls = 0

        def recognize(self, crop: Any) -> RecognitionResult:
            index = min(self.calls, len(recognition) - 1)
            status = recognition[index]
            self.calls += 1
            matched = status is MATCHED
            return RecognitionResult(
                status=status,
                employee_id=EMPLOYEE if matched else None,
                best_score=0.9 if matched else 0.1,
                reason="synthetic wiring test",
            )

    class SpyLiveness(LivenessService):
        instances: list["SpyLiveness"] = []

        def __init__(self, **kwargs: Any) -> None:
            super().__init__(**kwargs)
            self.observed: list[Any] = []
            self.consumes: list[bool] = []
            SpyLiveness.instances.append(self)

        def observe(self, observation: Any) -> Any:
            self.observed.append(observation)
            return super().observe(observation)

        def consume_live(self) -> bool:
            granted = super().consume_live()
            self.consumes.append(granted)
            return granted

    class RecordingEngine(attendance_mod.AttendanceEngine):  # type: ignore[misc]
        instances: list["RecordingEngine"] = []

        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, **kwargs)
            self.updates: list[Any] = []
            RecordingEngine.instances.append(self)

        def update(self, verification: Any) -> Any:
            self.updates.append(verification)
            return super().update(verification)

    monkeypatch.setattr(demo_mod, "FaceDetector", FakeDetector)
    monkeypatch.setattr(demo_mod, "FaceQualityAssessor", FakeAssessor)
    monkeypatch.setattr(demo_mod, "LivenessService", SpyLiveness)
    monkeypatch.setattr(camera_mod, "CameraService", FakeCamera)
    monkeypatch.setattr(embedding_mod, "FaceEmbedder", FakeEmbedder)
    monkeypatch.setattr(
        storage_mod, "EmbeddingStorageService", lambda **_kw: SimpleNamespace()
    )
    monkeypatch.setattr(
        recognition_mod, "FaceRecognitionService", lambda **_kw: FakeRecognizer()
    )
    monkeypatch.setattr(attendance_mod, "AttendanceEngine", RecordingEngine)

    return {
        "liveness": SpyLiveness,
        "engine": RecordingEngine,
        "recognizer": FakeRecognizer,
        "clock": clock,
    }


def _install_durable_double(
    monkeypatch: pytest.MonkeyPatch, *, status: DurableAttendanceStatus
) -> Any:
    """Record durable calls and return the *real* engine's decision."""

    class RecordingDurable:
        instances: list["RecordingDurable"] = []

        def __init__(self, engine: Any, store: Any) -> None:
            self.engine = engine
            self.store = store
            self.processed: list[Any] = []
            RecordingDurable.instances.append(self)

        def process(self, result: Any) -> Any:
            self.processed.append(result)
            decision = self.engine.update(result)
            return SimpleNamespace(status=status, decision=decision)

    monkeypatch.setattr(
        persistence_mod, "DurableAttendanceService", RecordingDurable
    )
    return RecordingDurable


class _EligibilityDouble:
    """Injected authoritative active-status double (no database is used).

    Phase 7 P7.4.11 makes PostgreSQL the sole active-status authority and
    live mode refuses to start without one, so every live wiring test injects
    this in-memory authority. It reports the requested IDs as active unless a
    scripted status says otherwise, and it records each batch call so tests
    can assert the one-call-per-decision contract.
    """

    def __init__(self, statuses: dict[str, bool] | None = None) -> None:
        self.statuses = dict(statuses or {})
        self.calls: list[tuple[str, ...]] = []

    def active_status(self, employee_ids):
        self.calls.append(tuple(employee_ids))
        return {e: self.statuses.get(e, True) for e in employee_ids}


def _run(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    specs: list[Spec],
    recognition: list[RecognitionStatus] | None = None,
    liveness: bool = True,
    durable: bool = False,
    durable_status: DurableAttendanceStatus = DurableAttendanceStatus.NO_EVENT,
) -> dict[str, Any]:
    clock = FakeClock()
    installed = _install(
        monkeypatch, clock=clock, specs=specs, recognition=recognition
    )
    if durable:
        installed["durable"] = _install_durable_double(
            monkeypatch, status=durable_status
        )
        installed["settings"] = _settings(tmp_path)
        frames = run_live(
            settings=installed["settings"],
            config=LiveModeConfig(open_window=False, durable=True),
            monotonic=clock,
            wall_clock=_fake_wall(),
            liveness_config=FIXTURE_CONFIG if liveness else None,
            eligibility=_EligibilityDouble(),
        )
    else:
        frames = run_live(
            settings=_settings(tmp_path),
            config=LiveModeConfig(open_window=False),
            monotonic=clock,
            liveness_config=FIXTURE_CONFIG if liveness else None,
            eligibility=_EligibilityDouble(),
        )
    installed["frames"] = frames
    return installed


def _spy(installed: dict[str, Any]) -> Any:
    instances = installed["liveness"].instances
    assert len(instances) == 1, "exactly one liveness service per run"
    return instances[0]


def _engine(installed: dict[str, Any]) -> Any:
    instances = installed["engine"].instances
    assert len(instances) == 1, "exactly one attendance engine per run"
    return instances[0]


# ---------------------------------------------------------------------------
# Case 1 — liveness disabled: legacy path, no liveness object at all
# ---------------------------------------------------------------------------


def test_liveness_disabled_never_constructs_the_stage(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    class Exploding:
        def __init__(self, **_kw: Any) -> None:
            raise AssertionError("liveness must not be constructed when disabled")

    installed = _install(
        monkeypatch, clock=FakeClock(), specs=[(0, 0, 0), (3, 0, 0), (0, 0, 0)]
    )
    monkeypatch.setattr(demo_mod, "LivenessService", Exploding)

    frames = run_live(
        settings=_settings(tmp_path),
        config=LiveModeConfig(open_window=False),
        monotonic=installed["clock"],
        liveness_config=None,
        eligibility=_EligibilityDouble(),
    )

    assert frames == 3
    engine = _engine(installed)
    assert len(engine.updates) == 1  # the pre-P7.3 chain still authorizes
    out = capsys.readouterr().out
    assert "liveness" not in out
    assert "event_created" in out


# ---------------------------------------------------------------------------
# Case 2 — LIVE authorizes exactly one attendance update
# ---------------------------------------------------------------------------


def test_live_is_consumed_once_and_authorizes_one_update(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    installed = _run(
        tmp_path,
        monkeypatch,
        specs=[(0, 0, 0), (3, 0, 0), (0, 0, 0), (3, 0, 0)],
    )
    spy = _spy(installed)
    engine = _engine(installed)

    assert installed["frames"] == 4
    assert len(spy.observed) == 4  # one observation per accepted frame
    assert spy.consumes == [True]  # exactly one consumption, granted
    assert len(engine.updates) == 1  # exactly one attendance decision
    out = capsys.readouterr().out
    assert "attendance withheld (liveness)" in out  # frame 3: not yet LIVE
    assert out.count("event_created") == 1


# ---------------------------------------------------------------------------
# Case 3 — SPOOF withholds attendance
# ---------------------------------------------------------------------------


def test_spoof_withholds_and_never_calls_attendance(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    installed = _run(
        tmp_path, monkeypatch, specs=[(0, 0, 0)] * 4
    )
    spy = _spy(installed)
    engine = _engine(installed)

    assert spy.consumes == []  # nothing was ever consumed
    assert engine.updates == []
    out = capsys.readouterr().out
    assert "liveness: spoof (static_sequence)" in out
    assert "attendance withheld (liveness)" in out
    assert "event_created" not in out


# ---------------------------------------------------------------------------
# Case 4 — UNKNOWN withholds attendance
# ---------------------------------------------------------------------------


def test_unknown_withholds_attendance(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    installed = _run(
        tmp_path,
        monkeypatch,
        specs=[(0, 0, 0), (3, 0, 0), None, (3, 0, 0)],
    )
    assert _spy(installed).consumes == []
    assert _engine(installed).updates == []
    out = capsys.readouterr().out
    assert "liveness: unknown (landmarks_missing)" in out
    assert "event_created" not in out


# ---------------------------------------------------------------------------
# Case 5 — invalid observation cannot reuse a previous LIVE
# ---------------------------------------------------------------------------


def test_invalid_observation_cannot_reuse_the_previous_live(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    installed = _run(
        tmp_path,
        monkeypatch,
        specs=[(0, 0, 0), (3, 0, 0), (0, 0, 0), (3, 0, 0), None],
    )
    spy = _spy(installed)
    engine = _engine(installed)

    assert spy.consumes == [True]  # the LIVE was consumed once, on frame 4
    assert len(engine.updates) == 1
    out = capsys.readouterr().out
    # Frame 5 is temporally VERIFIED again but has no fresh LIVE result.
    assert "[frame    5] VERIFIED EMP-AUD01: attendance withheld (liveness)" in out
    assert out.count("event_created") == 1


# ---------------------------------------------------------------------------
# Case 6 — recognition failure withholds and drops the streak
# ---------------------------------------------------------------------------


def test_recognition_failure_withholds_and_never_reuses_identity(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    installed = _run(
        tmp_path,
        monkeypatch,
        specs=[(0, 0, 0), (3, 0, 0), (0, 0, 0), (3, 0, 0)],
        recognition=[MATCHED, MATCHED, UNKNOWN, UNKNOWN],
    )
    assert _spy(installed).consumes == []
    assert _engine(installed).updates == []
    out = capsys.readouterr().out
    assert "liveness: unknown (identity_ambiguous)" in out
    assert "event_created" not in out


# ---------------------------------------------------------------------------
# Case 7 — track change invalidates old evidence
# ---------------------------------------------------------------------------


def test_track_change_withholds_until_a_new_window_passes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    installed = _run(
        tmp_path,
        monkeypatch,
        specs=[
            (0, 0, 0),
            (3, 0, 0),
            (0, 300, 240),  # the whole face jumps: track broken
            (3, 300, 240),
            (0, 300, 240),
            (3, 300, 240),
            (0, 300, 240),
            (3, 300, 240),  # a complete, valid new window decides here
        ],
    )
    engine = _engine(installed)
    assert len(engine.updates) == 1  # only the new window authorizes
    out = capsys.readouterr().out
    assert "liveness: unknown (track_broken)" in out
    assert "attendance withheld (liveness)" in out
    assert out.count("event_created") == 1


# ---------------------------------------------------------------------------
# Case 8 — durable live mode reaches the durable branch only after the gate
# ---------------------------------------------------------------------------


def test_durable_mode_processes_only_after_liveness(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    installed = _run(
        tmp_path,
        monkeypatch,
        specs=[(0, 0, 0), (3, 0, 0), (0, 0, 0), (3, 0, 0)],
        durable=True,
        durable_status=DurableAttendanceStatus.PERSISTED,
    )
    durable = installed["durable"].instances[0]
    assert len(durable.processed) == 1  # reached, once, after the gate
    out = capsys.readouterr().out
    assert "blocked (sface.onnx missing)" not in out  # AUD-02 regression
    assert "event_created" in out
    assert out.count("durable: persisted") == 1
    # The double performs no persistence: no journal file was created.
    journal = AttendanceEventStore(settings=installed["settings"]).journal_path
    assert not journal.exists()


def test_durable_spoof_never_calls_the_durable_service(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    installed = _run(
        tmp_path,
        monkeypatch,
        specs=[(0, 0, 0)] * 4,
        durable=True,
        durable_status=DurableAttendanceStatus.PERSISTED,
    )
    durable = installed["durable"].instances[0]
    assert durable.processed == []
    out = capsys.readouterr().out
    assert "liveness: spoof (static_sequence)" in out
    assert "event_created" not in out
    journal = AttendanceEventStore(settings=installed["settings"]).journal_path
    assert not journal.exists()


# ---------------------------------------------------------------------------
# AUD-03 — a withheld frame cannot reprint an earlier durable outcome
# ---------------------------------------------------------------------------


def test_withheld_frame_does_not_report_a_previous_durable_outcome(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    installed = _run(
        tmp_path,
        monkeypatch,
        specs=[(0, 0, 0), (3, 0, 0), (0, 0, 0), (3, 0, 0), None],
        durable=True,
        durable_status=DurableAttendanceStatus.PERSISTED,
    )
    durable = installed["durable"].instances[0]
    assert len(durable.processed) == 1
    out = capsys.readouterr().out
    # Frame 4 reported its own outcome; frame 5 was withheld and must not
    # inherit (or re-print) that earlier result.
    assert out.count("durable: persisted") == 1
    assert "[frame    5] VERIFIED EMP-AUD01: attendance withheld (liveness)" in out
