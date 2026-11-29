"""P7.3 integration tests: liveness gate, pipeline composition, attendance isolation.

Everything here is offline and in-memory: synthetic boxes/landmarks, an injected
clock, the **real** :class:`~src.temporal_verification.TemporalVerifier`, the
**real** :class:`~src.attendance.AttendanceEngine` and the **real**
:class:`~src.liveness.LivenessService`, composed exactly as
``src.integration_demo.run_live`` composes them. No camera is opened, no model is
loaded, no embedding or employee record is read, and no attendance file is
written (the engine's events stay in memory; the durable journal is not used).

Threshold values are test fixtures, never engineering thresholds (see
``tests/test_liveness.py``).
"""

from __future__ import annotations

import dataclasses

import pytest

from src.attendance import (
    AttendanceDecisionStatus,
    AttendanceEngine,
    AttendanceEvent,
    EventType,
)
from src.config import LivenessConfig
from src.face_detection import FaceDetection
from src.face_recognition import RecognitionResult, RecognitionStatus
from src.integration_demo import (
    _apply_liveness_result,
    _face_policy_rejection_reason,
    _liveness_allows_attendance,
    _liveness_observation,
    _record_liveness_rejection,
)
from src.liveness import (
    LivenessObservation,
    LivenessResult,
    LivenessService,
    LivenessStatus,
    MATCHED_STATUS,
    REASON_FACE_LOST,
    REASON_FACE_POLICY_REJECTED,
    REASON_IDENTITY_CHANGED,
    REASON_INTERNAL_ERROR,
    REASON_MULTIPLE_FACES,
    REASON_QUALITY_REJECTED,
    REASON_STATIC_SEQUENCE,
)
from src.temporal_verification import (
    TemporalVerificationStatus,
    TemporalVerifier,
)

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

BOX = (100, 60, 120, 120)

BASE_LANDMARKS = (
    (140, 100),
    (190, 100),
    (165, 140),
    (145, 170),
    (185, 170),
)

FIXTURE_CONFIG: dict[str, object] = {
    "min_observations": 3,
    "max_observations": 16,
    "min_window_s": 0.30,
    "max_window_s": 2.00,
    "min_observation_interval_s": 0.02,
    "max_frame_gap_s": 0.50,
    "min_observation_rate_hz": 2.0,
    "static_ratio_floor": 0.002,
    "max_motion_ratio": 0.20,
    "track_centroid_ratio": 0.25,
    "track_iou_floor": 0.5,
    "track_scale_drift": 0.25,
    "landmark_box_slack": 0.5,
    "live_ttl_s": 0.50,
    "terminal_ttl_s": 5.00,
}


def config(**overrides: object) -> LivenessConfig:
    return LivenessConfig(**{**FIXTURE_CONFIG, **overrides})  # type: ignore[arg-type]


class FakeClock:
    def __init__(self, now: float = 0.0) -> None:
        self.now = float(now)

    def __call__(self) -> float:
        return self.now


def detection(dx: int = 0) -> FaceDetection:
    return FaceDetection(
        x=BOX[0],
        y=BOX[1],
        width=BOX[2],
        height=BOX[3],
        confidence=0.99,
        landmarks=tuple((x + dx, y) for x, y in BASE_LANDMARKS),
    )


def matched(employee_id: str = "EMP-1") -> RecognitionResult:
    return RecognitionResult(
        status=RecognitionStatus.MATCHED,
        employee_id=employee_id,
        best_score=0.9,
        reason="test fixture match",
    )


def unknown() -> RecognitionResult:
    return RecognitionResult(
        status=RecognitionStatus.UNKNOWN,
        employee_id=None,
        best_score=0.1,
        reason="test fixture non-match",
    )


class Pipeline:
    """The P7.3 composition from ``run_live``, without a camera.

    Mirrors the loop exactly: observation → liveness → (streak sync) →
    temporal verification → liveness gate → attendance. ``liveness_enabled``
    ``False`` reproduces the pre-P7.3 path byte for byte.
    """

    def __init__(
        self,
        *,
        liveness_config: LivenessConfig | None = None,
        clock: FakeClock | None = None,
    ) -> None:
        self.clock = clock or FakeClock()
        self.verifier = TemporalVerifier()
        self.attendance = AttendanceEngine()
        self.liveness = (
            LivenessService(
                config=liveness_config, monotonic_clock=self.clock
            )
            if liveness_config is not None
            else None
        )
        self.last_track: int | None = None
        self.decisions: list = []
        self.live_results: list[LivenessResult | None] = []
        self.withheld = 0

    def frame(
        self,
        observed_at: float,
        *,
        dx: int = 0,
        recognition: RecognitionResult | None = None,
        face_count: int = 1,
        quality_accepted: bool = True,
    ) -> None:
        self.clock.now = observed_at
        recognition = recognition if recognition is not None else matched()
        live_result: LivenessResult | None = None
        if self.liveness is not None:
            det = detection(dx)
            observation = (
                _liveness_observation(observed_at, BOX, det, recognition)
                if face_count == 1 and quality_accepted
                else LivenessObservation(
                    observed_at=observed_at,
                    box=None,
                    landmarks=None,
                    face_count=face_count,
                    quality_accepted=False,
                )
            )
            live_result = self.liveness.observe(observation)
            self.last_track = _apply_liveness_result(
                self.liveness,
                self.verifier,
                self.last_track,
                live_result,
                len(self.live_results) + 1,
            )
        self.live_results.append(live_result)

        verification = self.verifier.update(recognition)
        if verification.status is not TemporalVerificationStatus.VERIFIED:
            return
        if self.liveness is not None and not _liveness_allows_attendance(
            self.liveness, live_result
        ):
            self.withheld += 1
            return
        self.decisions.append(self.attendance.update(verification))


# ---------------------------------------------------------------------------
# Observation builder
# ---------------------------------------------------------------------------


def test_observation_builder_carries_only_permitted_fields() -> None:
    observation = _liveness_observation(
        1.25, BOX, detection(dx=4), matched("EMP-9")
    )
    assert isinstance(observation, LivenessObservation)
    assert observation.observed_at == 1.25
    assert observation.box == BOX
    assert observation.face_count == 1
    assert observation.quality_accepted is True
    assert observation.recognition_status == RecognitionStatus.MATCHED.value
    assert observation.recognition_matched_id == "EMP-9"
    # No pixels, no crop, no embedding, no score.
    assert not hasattr(observation, "crop")
    assert not hasattr(observation, "embedding")


def test_observation_builder_handles_missing_recognition() -> None:
    observation = _liveness_observation(0.0, BOX, detection(), None)
    assert observation.recognition_status is None
    assert observation.recognition_matched_id is None


def test_observation_builder_reports_non_matched_without_identity() -> None:
    observation = _liveness_observation(0.0, BOX, detection(), unknown())
    assert observation.recognition_status == RecognitionStatus.UNKNOWN.value
    assert observation.recognition_matched_id is None


def test_observation_builder_preserves_absent_landmarks() -> None:
    bare = FaceDetection(x=100, y=60, width=120, height=120, confidence=0.9)
    observation = _liveness_observation(0.0, BOX, bare, matched())
    assert observation.landmarks is None


# ---------------------------------------------------------------------------
# The gate (default-closed, three independent conditions)
# ---------------------------------------------------------------------------


def _live_service() -> tuple[LivenessService, LivenessResult]:
    clock = FakeClock()
    service = LivenessService(config=config(), monotonic_clock=clock)
    result = None
    for index in range(4):
        result = service.observe(
            LivenessObservation(
                observed_at=0.1 * index,
                box=BOX,
                landmarks=tuple(
                    (x + 3 * (index % 2), y) for x, y in BASE_LANDMARKS
                ),
                recognition_status=MATCHED_STATUS,
                recognition_matched_id="EMP-1",
            )
        )
    assert result is not None and result.status is LivenessStatus.LIVE
    return service, result


def test_gate_accepts_one_fresh_live_result() -> None:
    service, result = _live_service()
    assert _liveness_allows_attendance(service, result) is True


def test_gate_rejects_a_reused_live_result() -> None:
    service, result = _live_service()
    assert _liveness_allows_attendance(service, result) is True
    assert _liveness_allows_attendance(service, result) is False


def test_gate_rejects_missing_results() -> None:
    service, _ = _live_service()
    assert _liveness_allows_attendance(service, None) is False


def test_gate_rejects_unknown_and_spoof() -> None:
    service = LivenessService(config=config(), monotonic_clock=FakeClock())
    unknown_result = LivenessResult(
        status=LivenessStatus.UNKNOWN,
        reason_code=REASON_INTERNAL_ERROR,
        observations=0,
        window_span_s=0.0,
        track_id=1,
        decided_at=0.0,
    )
    assert _liveness_allows_attendance(service, unknown_result) is False
    spoof_result = LivenessResult(
        status=LivenessStatus.SPOOF,
        reason_code=REASON_STATIC_SEQUENCE,
        observations=3,
        window_span_s=0.3,
        track_id=1,
        decided_at=0.3,
    )
    assert _liveness_allows_attendance(service, spoof_result) is False


def test_gate_rejects_a_result_from_an_earlier_window() -> None:
    service, result = _live_service()
    # A new window opens (track changes) without the old LIVE being consumed.
    service.reset("test")
    service.observe(
        LivenessObservation(
            observed_at=1.0,
            box=BOX,
            landmarks=BASE_LANDMARKS,
            recognition_status=MATCHED_STATUS,
            recognition_matched_id="EMP-1",
        )
    )
    assert service.track_id != result.track_id
    assert _liveness_allows_attendance(service, result) is False


def test_gate_rejects_an_expired_live_result() -> None:
    clock = FakeClock()
    service = LivenessService(config=config(), monotonic_clock=clock)
    result = None
    for index in range(4):
        result = service.observe(
            LivenessObservation(
                observed_at=0.1 * index,
                box=BOX,
                landmarks=tuple(
                    (x + 3 * (index % 2), y) for x, y in BASE_LANDMARKS
                ),
                recognition_status=MATCHED_STATUS,
                recognition_matched_id="EMP-1",
            )
        )
    assert result is not None
    clock.now = 5.0
    assert _liveness_allows_attendance(service, result) is False


def test_gate_never_returns_true_for_a_non_live_status() -> None:
    service = LivenessService(config=config(), monotonic_clock=FakeClock())
    for status in (LivenessStatus.UNKNOWN, LivenessStatus.SPOOF):
        result = LivenessResult(
            status=status,
            reason_code=REASON_STATIC_SEQUENCE,
            observations=0,
            window_span_s=0.0,
            track_id=1,
            decided_at=0.0,
        )
        assert _liveness_allows_attendance(service, result) is False


# ---------------------------------------------------------------------------
# Pipeline: disabled path unchanged, enabled path gated
# ---------------------------------------------------------------------------


def test_liveness_disabled_preserves_existing_behaviour() -> None:
    pipeline = Pipeline(liveness_config=None)
    for index in range(3):
        pipeline.frame(0.1 * index, dx=3 * (index % 2))
    assert len(pipeline.decisions) == 1
    assert pipeline.decisions[0].status is AttendanceDecisionStatus.EVENT_CREATED
    assert pipeline.decisions[0].event is not None
    assert pipeline.live_results == [None, None, None]


def test_liveness_enabled_requires_live_before_attendance() -> None:
    pipeline = Pipeline(liveness_config=config())
    for index in range(4):
        pipeline.frame(0.1 * index, dx=3 * (index % 2))
    # Frames 1–3 reach VERIFIED but no LIVE yet, so attendance is withheld.
    assert pipeline.withheld >= 1
    assert len(pipeline.decisions) == 1
    assert pipeline.decisions[0].status is AttendanceDecisionStatus.EVENT_CREATED


def test_spoof_blocks_attendance_and_clears_the_streak() -> None:
    pipeline = Pipeline(liveness_config=config())
    for index in range(4):
        pipeline.frame(0.1 * index, dx=0)  # perfectly static sequence
    assert pipeline.decisions == []
    assert pipeline.withheld >= 1
    statuses = [
        result.status for result in pipeline.live_results if result is not None
    ]
    assert LivenessStatus.SPOOF in statuses
    # The streak was reset by the SPOOF (P7.2 finding F3): the frame after it
    # starts a fresh count of 1 instead of continuing the previous streak.
    assert pipeline.verifier.streak_frames == 1


def test_unknown_status_blocks_attendance() -> None:
    pipeline = Pipeline(liveness_config=config())
    pipeline.frame(0.0, dx=3)
    pipeline.frame(0.1, dx=0)
    pipeline.frame(0.2, face_count=0)  # face lost mid-window
    pipeline.frame(0.3, dx=3)
    assert pipeline.decisions == []
    assert any(
        result is not None and result.status is LivenessStatus.UNKNOWN
        for result in pipeline.live_results
    )


def test_exception_inside_liveness_blocks_attendance() -> None:
    class ExplodingClock(FakeClock):
        def __call__(self) -> float:
            raise RuntimeError("clock failure (test)")

    pipeline = Pipeline(liveness_config=config(), clock=ExplodingClock())
    # Frame 1 opens a window; frame 2 must fail closed.
    pipeline.frame(0.0, dx=3)
    for index in range(1, 5):
        pipeline.frame(0.1 * index, dx=3 * (index % 2))
    assert pipeline.decisions == []
    assert any(
        result is not None and result.status is LivenessStatus.UNKNOWN
        for result in pipeline.live_results
    )


def test_authorization_is_consumed_exactly_once() -> None:
    pipeline = Pipeline(liveness_config=config())
    for index in range(4):
        pipeline.frame(0.1 * index, dx=3 * (index % 2))
    assert len(pipeline.decisions) == 1
    consumed_after_first = pipeline.liveness.consume_live()  # type: ignore[union-attr]
    assert consumed_after_first is False


def test_second_window_cannot_reuse_the_first_authorization() -> None:
    pipeline = Pipeline(liveness_config=config())
    for index in range(4):
        pipeline.frame(0.1 * index, dx=3 * (index % 2))
    first_track = pipeline.liveness.track_id  # type: ignore[union-attr]
    # A second, identical sequence must earn its own LIVE result.
    for index in range(4, 8):
        pipeline.frame(0.1 * index, dx=3 * (index % 2))
    assert pipeline.liveness is not None
    assert pipeline.liveness.track_id > first_track
    assert len(pipeline.decisions) == 2
    # The attendance cooldown is untouched and still authoritative.
    assert pipeline.decisions[1].status is AttendanceDecisionStatus.SUPPRESSED


def test_attendance_cooldown_is_unchanged_by_liveness() -> None:
    pipeline = Pipeline(liveness_config=config())
    for index in range(8):
        pipeline.frame(0.1 * index, dx=3 * (index % 2))
    assert [d.status for d in pipeline.decisions] == [
        AttendanceDecisionStatus.EVENT_CREATED,
        AttendanceDecisionStatus.SUPPRESSED,
    ]


def test_identity_change_mid_window_blocks_attendance() -> None:
    pipeline = Pipeline(liveness_config=config())
    pipeline.frame(0.0, dx=3, recognition=matched("EMP-1"))
    pipeline.frame(0.1, dx=0, recognition=matched("EMP-1"))
    pipeline.frame(0.2, dx=3, recognition=matched("EMP-2"))
    pipeline.frame(0.3, dx=0, recognition=matched("EMP-2"))
    # The switch invalidates the window: no identity ever accumulates a full
    # window, so nothing authorizes an event.
    assert pipeline.decisions == []
    assert any(
        result is not None
        and result.reason_code == REASON_IDENTITY_CHANGED
        for result in pipeline.live_results
    )


# ---------------------------------------------------------------------------
# Attendance isolation and format preservation
# ---------------------------------------------------------------------------


def test_attendance_event_schema_is_unchanged() -> None:
    assert [field.name for field in dataclasses.fields(AttendanceEvent)] == [
        "event_id",
        "employee_id",
        "event_type",
        "occurred_at",
    ]


def test_attendance_event_type_values_are_unchanged() -> None:
    assert {member.value for member in EventType} == {"check_in", "check_out"}


def test_liveness_never_creates_attendance_state_on_its_own() -> None:
    pipeline = Pipeline(liveness_config=config())
    for index in range(4):
        pipeline.frame(0.1 * index, dx=0)  # SPOOF sequence
    assert pipeline.attendance.tracked_employee_count() == 0
    assert pipeline.decisions == []


def test_operator_checkout_path_is_untouched_by_liveness() -> None:
    # The non-biometric operator path never consults liveness; it is authorized
    # by an explicit OperatorAuthorization, as before.
    from src.attendance import OperatorAuthorization

    pipeline = Pipeline(liveness_config=config())
    pipeline.attendance.restore_suppression_anchor("EMP-1", elapsed_seconds=0.0)
    decision = pipeline.attendance.operator_checkout(
        "EMP-1", authorization=OperatorAuthorization(operator="api-service")
    )
    assert decision.status is not AttendanceDecisionStatus.AUTHORIZATION_REQUIRED


# ---------------------------------------------------------------------------
# Labelled test-fixture sanity (the shipped configuration has no defaults)
# ---------------------------------------------------------------------------


def test_no_project_wide_liveness_configuration_exists() -> None:
    import src.config as config_module

    assert not hasattr(config_module, "LIVENESS")
    with pytest.raises(TypeError):
        LivenessConfig()  # type: ignore[call-arg]


# ---------------------------------------------------------------------------
# AUD-06 / F-01: a rejection reason names the gate that actually refused
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("face_count", "expected"),
    [
        (0, REASON_FACE_LOST),
        (1, REASON_FACE_POLICY_REJECTED),
        (2, REASON_MULTIPLE_FACES),
        (3, REASON_MULTIPLE_FACES),
    ],
)
def test_face_policy_reason_is_chosen_by_path_not_by_counts_alone(
    face_count: int, expected: str
) -> None:
    assert _face_policy_rejection_reason(face_count) == expected


class RecordingLiveness(LivenessService):
    """Liveness service that remembers each rejection report's result.

    ``_record_liveness_rejection`` returns the track id (it feeds
    ``_apply_liveness_result``), so the result itself is observed here. The
    behaviour under test is the real service's: only observation is added.
    """

    def __init__(self, **kwargs: object) -> None:
        super().__init__(**kwargs)  # type: ignore[arg-type]
        self.recorded: list[LivenessResult | None] = []

    def record_rejected_frame(
        self, observed_at: float, *, face_count: int, reason: str
    ) -> LivenessResult | None:
        result = super().record_rejected_frame(
            observed_at, face_count=face_count, reason=reason
        )
        self.recorded.append(result)
        return result


def _open_window(service: LivenessService) -> None:
    """Give the service one valid observation so a window exists to close."""
    service.observe(
        LivenessObservation(
            observed_at=0.0,
            box=BOX,
            landmarks=BASE_LANDMARKS,
            face_count=1,
            quality_accepted=True,
            recognition_matched_id="EMP-1",
            recognition_status=MATCHED_STATUS,
        )
    )


def _windowed_service() -> RecordingLiveness:
    service = RecordingLiveness(config=config(), monotonic_clock=FakeClock())
    _open_window(service)
    return service


def test_policy_rejection_with_one_detection_is_not_a_quality_rejection() -> None:
    """The AUD-06 case: a policy refusal of a single-face frame."""
    liveness = _windowed_service()
    _record_liveness_rejection(
        liveness, None, None, 0.1, 1, _face_policy_rejection_reason(1), 2
    )
    result = liveness.recorded[-1]
    assert result is not None
    assert result.status is LivenessStatus.UNKNOWN
    assert result.reason_code == REASON_FACE_POLICY_REJECTED
    assert result.reason_code != REASON_QUALITY_REJECTED


def test_quality_rejection_keeps_its_own_reason() -> None:
    liveness = _windowed_service()
    _record_liveness_rejection(
        liveness, None, None, 0.1, 1, REASON_QUALITY_REJECTED, 2
    )
    result = liveness.recorded[-1]
    assert result is not None
    assert result.reason_code == REASON_QUALITY_REJECTED


@pytest.mark.parametrize(
    ("face_count", "expected"),
    [(0, REASON_FACE_LOST), (2, REASON_MULTIPLE_FACES), (5, REASON_MULTIPLE_FACES)],
)
def test_face_count_rejections_are_unchanged(
    face_count: int, expected: str
) -> None:
    liveness = _windowed_service()
    _record_liveness_rejection(
        liveness,
        None,
        None,
        0.1,
        face_count,
        _face_policy_rejection_reason(face_count),
        2,
    )
    result = liveness.recorded[-1]
    assert result is not None
    assert result.reason_code == expected


def test_rejected_frame_without_an_open_window_still_reports_nothing() -> None:
    liveness = RecordingLiveness(config=config(), monotonic_clock=FakeClock())
    assert (
        _record_liveness_rejection(
            liveness, None, None, 0.0, 1, REASON_FACE_POLICY_REJECTED, 1
        )
        == 0
    )
    assert liveness.recorded == [None]
