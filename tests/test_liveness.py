"""P7.3 tests: the basic-liveness decision component (:mod:`src.liveness`).

Deterministic and hardware-free: synthetic landmark/box sequences and an
injected clock only. **No camera, no model, no image, no biometric data, no
network, no files** — the decision logic is exercised purely against the
observation contract from the accepted P7.2 architecture
(``docs/PHASE7_2_LIVENESS_ARCHITECTURE.md``).

Threshold note (important): every numeric value below is a **test fixture**,
chosen so each rule is reachable in a few observations — it is *not* an
engineering threshold and must never be copied into a deployment. The real
values stay ``TBD — REQUIRES EMPIRICAL VALIDATION`` (P7.2 §15), which is why
:class:`src.config.LivenessConfig` has no defaults and ``src.config`` exports no
``LIVENESS`` instance.
"""

from __future__ import annotations

import dataclasses

import pytest

from src.config import LivenessConfig
from src.face_recognition import RecognitionStatus
from src.liveness import (
    LIVENESS_REASON_CODES,
    MATCHED_STATUS,
    REASON_EXCESSIVE_MOTION,
    REASON_FACE_LOST,
    REASON_FACE_POLICY_REJECTED,
    REASON_FRAME_GAP_EXCEEDED,
    REASON_IDENTITY_AMBIGUOUS,
    REASON_IDENTITY_CHANGED,
    REASON_INTERNAL_ERROR,
    REASON_LANDMARKS_INVALID,
    REASON_LANDMARKS_MISSING,
    REASON_MULTIPLE_FACES,
    REASON_OBSERVATION_RATE_LOW,
    REASON_QUALITY_REJECTED,
    REASON_RESET,
    REASON_STATIC_SEQUENCE,
    REASON_TIMESTAMP_REGRESSION,
    REASON_TRACK_BROKEN,
    REASON_VARIATION_OBSERVED,
    REASON_WINDOW_TIMEOUT,
    REJECTION_REASONS,
    LivenessInputError,
    LivenessObservation,
    LivenessResult,
    LivenessService,
    LivenessState,
    LivenessStatus,
)

# ---------------------------------------------------------------------------
# Fixtures (test values only — never engineering thresholds)
# ---------------------------------------------------------------------------

#: A face box with height 120 px; every distance below is normalized by it.
BOX = (100, 60, 120, 120)

#: Canonical YuNet landmark order: right eye, left eye, nose, two mouth corners.
BASE_LANDMARKS = (
    (140, 100),
    (190, 100),
    (165, 140),
    (145, 170),
    (185, 170),
)

#: Test-only configuration: small enough to reach every rule in 2–4 frames.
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
    """A fixture :class:`LivenessConfig` with optional per-test overrides."""
    values = {**FIXTURE_CONFIG, **overrides}
    return LivenessConfig(**values)  # type: ignore[arg-type]


class FakeClock:
    """Deterministic monotonic clock used for TTL expiry only."""

    def __init__(self, now: float = 0.0) -> None:
        self.now = float(now)
        self.fail = False

    def __call__(self) -> float:
        if self.fail:
            raise RuntimeError("clock failure (test)")
        return self.now

    def advance(self, delta: float) -> None:
        self.now += float(delta)

    def set(self, value: float) -> None:
        self.now = float(value)


def observation(
    observed_at: float,
    *,
    dx: int = 0,
    dy: int = 0,
    ox: int = 0,
    oy: int = 0,
    matched_id: str | None = "EMP-1",
    status: str | None = MATCHED_STATUS,
    face_count: int = 1,
    quality_accepted: bool = True,
    with_landmarks: bool = True,
    with_box: bool = True,
) -> LivenessObservation:
    """One synthetic observation: a face translated by ``dx/dy`` (or ``ox/oy``)."""
    box = (BOX[0] + ox, BOX[1] + oy, BOX[2], BOX[3]) if with_box else None
    landmarks = (
        tuple(
            (x + ox + dx, y + oy + dy) for x, y in BASE_LANDMARKS
        )
        if with_landmarks
        else None
    )
    return LivenessObservation(
        observed_at=observed_at,
        box=box,
        landmarks=landmarks,  # type: ignore[arg-type]
        face_count=face_count,
        quality_accepted=quality_accepted,
        recognition_matched_id=matched_id,
        recognition_status=status,
    )


def service(**overrides: object) -> tuple[LivenessService, FakeClock]:
    """A service with the fixture configuration and its fake clock."""
    clock = FakeClock()
    return LivenessService(config=config(**overrides), monotonic_clock=clock), clock


def feed_varied(
    svc: LivenessService, *, count: int = 4, step: float = 0.1
) -> LivenessResult | None:
    """Feed ``count`` observations with 3 px of landmark movement per frame."""
    result = None
    for index in range(count):
        result = svc.observe(
            observation(index * step, dx=3 * (index % 2))
        )
    return result


# ---------------------------------------------------------------------------
# Contract: statuses, reason codes, result shape, no biometric payload
# ---------------------------------------------------------------------------


def test_exactly_three_statuses_exist() -> None:
    assert {member.value for member in LivenessStatus} == {
        "live",
        "spoof",
        "unknown",
    }


def test_exactly_five_states_exist_and_reset_is_not_a_state() -> None:
    assert {member.value for member in LivenessState} == {
        "idle",
        "collecting",
        "live",
        "spoof",
        "unknown",
    }


def test_matched_status_constant_matches_recognition_contract() -> None:
    # The component duplicates this value to avoid a recognition dependency;
    # this test is the guard that the duplication cannot drift.
    assert MATCHED_STATUS == RecognitionStatus.MATCHED.value


def test_reason_codes_are_stable_strings() -> None:
    assert all(isinstance(code, str) and code for code in LIVENESS_REASON_CODES)
    assert len(LIVENESS_REASON_CODES) == len(set(LIVENESS_REASON_CODES))


def test_result_carries_no_identity_and_no_geometry() -> None:
    field_names = {field.name for field in dataclasses.fields(LivenessResult)}
    assert field_names == {
        "status",
        "reason_code",
        "observations",
        "window_span_s",
        "track_id",
        "decided_at",
    }


def test_observation_carries_no_pixels_or_vectors() -> None:
    field_names = {
        field.name for field in dataclasses.fields(LivenessObservation)
    }
    # ``rejection_reason`` was added by P7.4.5 (AUD-06 / F-01): it is a stable
    # reason *code* the caller states, never geometry or biometric payload.
    assert field_names == {
        "observed_at",
        "box",
        "landmarks",
        "face_count",
        "quality_accepted",
        "recognition_matched_id",
        "recognition_status",
        "rejection_reason",
    }


def test_result_repr_contains_no_identity() -> None:
    svc, _ = service()
    feed_varied(svc, count=4)
    result = svc.consume_live()
    assert result is True
    # Rebuild a result explicitly to inspect its repr.
    explicit = LivenessResult(
        status=LivenessStatus.LIVE,
        reason_code=REASON_VARIATION_OBSERVED,
        observations=4,
        window_span_s=0.3,
        track_id=1,
        decided_at=0.3,
    )
    assert "EMP" not in repr(explicit)
    assert "165" not in repr(explicit)


def test_result_rejects_non_status_and_unknown_reason() -> None:
    with pytest.raises(LivenessInputError):
        LivenessResult(
            status="live",  # type: ignore[arg-type]
            reason_code=REASON_VARIATION_OBSERVED,
            observations=1,
            window_span_s=0.0,
            track_id=1,
            decided_at=0.0,
        )
    with pytest.raises(LivenessInputError):
        LivenessResult(
            status=LivenessStatus.LIVE,
            reason_code="invented_code",
            observations=1,
            window_span_s=0.0,
            track_id=1,
            decided_at=0.0,
        )


def test_result_rejects_impossible_values() -> None:
    with pytest.raises(LivenessInputError):
        LivenessResult(
            status=LivenessStatus.UNKNOWN,
            reason_code=REASON_INTERNAL_ERROR,
            observations=-1,
            window_span_s=0.0,
            track_id=1,
            decided_at=0.0,
        )
    with pytest.raises(LivenessInputError):
        LivenessResult(
            status=LivenessStatus.UNKNOWN,
            reason_code=REASON_INTERNAL_ERROR,
            observations=0,
            window_span_s=-0.5,
            track_id=1,
            decided_at=0.0,
        )
    with pytest.raises(LivenessInputError):
        LivenessResult(
            status=LivenessStatus.UNKNOWN,
            reason_code=REASON_INTERNAL_ERROR,
            observations=0,
            window_span_s=0.0,
            track_id=0,
            decided_at=0.0,
        )


# ---------------------------------------------------------------------------
# Input contract (types raise; evidence is an outcome, never an exception)
# ---------------------------------------------------------------------------


def test_observation_rejects_malformed_types() -> None:
    with pytest.raises(LivenessInputError):
        LivenessObservation(observed_at="zero")  # type: ignore[arg-type]
    with pytest.raises(LivenessInputError):
        LivenessObservation(observed_at=float("nan"))
    with pytest.raises(LivenessInputError):
        LivenessObservation(observed_at=0.0, face_count=-1)
    with pytest.raises(LivenessInputError):
        LivenessObservation(observed_at=0.0, face_count=True)  # type: ignore[arg-type]
    with pytest.raises(LivenessInputError):
        LivenessObservation(observed_at=0.0, box=(1, 2, 0, 4))
    with pytest.raises(LivenessInputError):
        LivenessObservation(
            observed_at=0.0, landmarks=[(1, 2)]  # type: ignore[arg-type]
        )
    with pytest.raises(LivenessInputError):
        LivenessObservation(
            observed_at=0.0, landmarks=((1, 2, 3),)  # type: ignore[arg-type]
        )
    with pytest.raises(LivenessInputError):
        LivenessObservation(observed_at=0.0, recognition_matched_id="")


def test_service_rejects_bad_construction() -> None:
    with pytest.raises(LivenessInputError):
        LivenessService(config="not a config")  # type: ignore[arg-type]
    with pytest.raises(LivenessInputError):
        LivenessService(config=config(), monotonic_clock="clock")  # type: ignore[arg-type]


def test_observe_rejects_non_observation() -> None:
    svc, _ = service()
    with pytest.raises(LivenessInputError):
        svc.observe({"observed_at": 0.0})  # type: ignore[arg-type]


def test_wrong_landmark_count_is_an_outcome_not_an_exception() -> None:
    svc, _ = service()
    svc.observe(observation(0.0))
    result = svc.observe(
        LivenessObservation(
            observed_at=0.1,
            box=BOX,
            landmarks=((140, 100), (190, 100), (165, 140)),
            recognition_status=MATCHED_STATUS,
            recognition_matched_id="EMP-1",
        )
    )
    assert result is not None
    assert result.status is LivenessStatus.UNKNOWN
    assert result.reason_code == REASON_LANDMARKS_INVALID


# ---------------------------------------------------------------------------
# Configuration validation (no defaults anywhere)
# ---------------------------------------------------------------------------


def test_config_has_no_defaults() -> None:
    with pytest.raises(TypeError):
        LivenessConfig()  # type: ignore[call-arg]


def test_config_rejects_each_invariant_violation() -> None:
    with pytest.raises(ValueError):
        config(min_observations=1)
    with pytest.raises(ValueError):
        config(max_observations=2, min_observations=3)
    with pytest.raises(ValueError):
        config(min_window_s=0.0)
    with pytest.raises(ValueError):
        config(min_window_s=3.0, max_window_s=2.0)
    with pytest.raises(ValueError):
        config(max_frame_gap_s=3.0, max_window_s=2.0)
    with pytest.raises(ValueError):
        config(min_observation_interval_s=0.5, min_window_s=0.3)
    with pytest.raises(ValueError):
        config(static_ratio_floor=0.5, max_motion_ratio=0.2)
    with pytest.raises(ValueError):
        config(track_iou_floor=1.5)
    with pytest.raises(ValueError):
        config(live_ttl_s=0.0)
    with pytest.raises(ValueError):
        config(min_observations=3.0)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        config(static_ratio_floor=float("inf"))


def test_configuration_is_frozen() -> None:
    cfg = config()
    with pytest.raises(dataclasses.FrozenInstanceError):
        cfg.min_observations = 9  # type: ignore[misc]


# ---------------------------------------------------------------------------
# Temporal window: the frame-rate-independence contract
# ---------------------------------------------------------------------------


def test_minimum_observation_count_is_enforced() -> None:
    svc, _ = service(min_observations=5)
    assert svc.observe(observation(0.0)) is None
    assert svc.observe(observation(0.1, dx=3)) is None
    assert svc.observe(observation(0.2, dx=0)) is None
    # Span has passed the minimum, but only three observations exist.
    assert svc.observe(observation(0.4, dx=3)) is None
    assert svc.observations == 4


def test_minimum_temporal_span_is_enforced() -> None:
    svc, _ = service(min_observations=2, min_window_s=0.5)
    assert svc.observe(observation(0.0)) is None
    assert svc.observe(observation(0.1, dx=3)) is None
    assert svc.observe(observation(0.2, dx=0)) is None
    assert svc.observe(observation(0.3, dx=3)) is None
    result = svc.observe(observation(0.5, dx=0))
    assert result is not None
    assert result.status is LivenessStatus.LIVE


def test_many_frames_in_a_burst_cannot_satisfy_the_window() -> None:
    # The P7.2 §8.1 requirement: N frames collected almost instantaneously must
    # never count as temporal evidence.
    svc, _ = service(min_observations=3, min_window_s=0.30)
    for index in range(20):
        assert svc.observe(observation(0.001 * index, dx=3)) is None
    assert svc.observations == 1
    assert svc.state is LivenessState.COLLECTING


def test_maximum_window_timeout() -> None:
    svc, _ = service(
        min_observations=50,
        max_observations=60,
        max_window_s=1.0,
        min_window_s=0.30,
        max_frame_gap_s=0.5,
    )
    assert svc.observe(observation(0.0)) is None
    result = None
    for index in range(1, 7):
        result = svc.observe(observation(0.2 * index))
        if result is not None:
            break
    assert result is not None
    assert result.status is LivenessStatus.UNKNOWN
    assert result.reason_code == REASON_WINDOW_TIMEOUT


def test_frame_gap_breaks_the_sequence() -> None:
    svc, _ = service()
    svc.observe(observation(0.0))
    result = svc.observe(observation(0.6))
    assert result is not None
    assert result.reason_code == REASON_FRAME_GAP_EXCEEDED


def test_timestamp_regression_is_rejected() -> None:
    svc, _ = service()
    svc.observe(observation(0.10))
    result = svc.observe(observation(0.05))
    assert result is not None
    assert result.reason_code == REASON_TIMESTAMP_REGRESSION


def test_duplicate_timestamps_are_coalesced_not_rejected() -> None:
    svc, _ = service()
    svc.observe(observation(0.0))
    assert svc.observe(observation(0.0, dx=3)) is None
    assert svc.observations == 1


def test_observation_rate_floor_is_enforced() -> None:
    svc, _ = service(
        min_observations=2,
        min_window_s=1.0,
        max_window_s=3.0,
        max_frame_gap_s=2.0,
        min_observation_interval_s=0.0,
        min_observation_rate_hz=2.0,
    )
    assert svc.observe(observation(0.0)) is None
    result = svc.observe(observation(1.0, dx=3))
    assert result is not None
    assert result.reason_code == REASON_OBSERVATION_RATE_LOW


def test_window_uses_seconds_not_frame_counts() -> None:
    # The *same* four frames at the *same* spacing decide differently when only
    # the required span changes — proving the window is governed by elapsed
    # seconds, never by a frame count (P7.2 §8).
    sequence = [0.0, 0.1, 0.2, 0.3]
    fast, _ = service(min_observations=3, min_window_s=0.30)
    fast_result = None
    for index, instant in enumerate(sequence):
        fast_result = fast.observe(observation(instant, dx=3 * (index % 2)))
    assert fast_result is not None and fast_result.status is LivenessStatus.LIVE
    assert fast_result.window_span_s == pytest.approx(0.3)

    slow, _ = service(min_observations=3, min_window_s=0.60)
    slow_results = [
        slow.observe(observation(instant, dx=3 * (index % 2)))
        for index, instant in enumerate(sequence)
    ]
    assert slow_results == [None, None, None, None]
    assert slow.state is LivenessState.COLLECTING
    assert slow.observations == 4  # retained, but the span is still too short

    # Two observations one second apart span the window in time but provide no
    # rate; the guard rejects such sparse sequences instead of accepting them.
    sparse, _ = service(min_observations=2, min_window_s=0.5, max_frame_gap_s=1.5)
    sparse.observe(observation(0.0))
    sparse_result = sparse.observe(observation(1.0, dx=3))
    assert sparse_result is not None
    assert sparse_result.reason_code == REASON_OBSERVATION_RATE_LOW


# ---------------------------------------------------------------------------
# Static sequence (the single accepted SPOOF condition)
# ---------------------------------------------------------------------------


def test_static_sequence_is_spoof() -> None:
    svc, _ = service()
    assert svc.observe(observation(0.0)) is None
    assert svc.observe(observation(0.1)) is None
    assert svc.observe(observation(0.2)) is None
    result = svc.observe(observation(0.3))
    assert result is not None
    assert result.status is LivenessStatus.SPOOF
    assert result.reason_code == REASON_STATIC_SEQUENCE


def test_variation_is_live() -> None:
    svc, _ = service()
    result = feed_varied(svc, count=4)
    assert result is not None
    assert result.status is LivenessStatus.LIVE
    assert result.reason_code == REASON_VARIATION_OBSERVED
    assert result.observations == 4
    assert result.window_span_s == pytest.approx(0.3)


def test_motion_alone_is_not_spoof_and_excess_is_unknown() -> None:
    # Excess motion is a capture problem, never evidence of an attack.
    svc, _ = service()
    svc.observe(observation(0.0))
    result = svc.observe(observation(0.1, dx=60))
    assert result is not None
    assert result.status is LivenessStatus.UNKNOWN
    assert result.reason_code == REASON_EXCESSIVE_MOTION


def test_blur_or_missing_landmarks_never_yields_spoof() -> None:
    svc, _ = service()
    svc.observe(observation(0.0))
    missing = svc.observe(observation(0.1, with_landmarks=False))
    assert missing is not None
    assert missing.status is LivenessStatus.UNKNOWN
    assert missing.reason_code == REASON_LANDMARKS_MISSING

    other, _ = service()
    other.observe(observation(0.0))
    rejected = other.observe(observation(0.1, quality_accepted=False))
    assert rejected is not None
    assert rejected.status is LivenessStatus.UNKNOWN
    assert rejected.reason_code == REASON_QUALITY_REJECTED


def test_implausible_landmarks_are_invalid() -> None:
    svc, _ = service()
    svc.observe(observation(0.0))
    result = svc.observe(
        LivenessObservation(
            observed_at=0.1,
            box=BOX,
            # Far outside the box even after the configured slack.
            landmarks=(
                (900, 900),
                (950, 900),
                (925, 940),
                (905, 970),
                (945, 970),
            ),
            recognition_status=MATCHED_STATUS,
            recognition_matched_id="EMP-1",
        )
    )
    assert result is not None
    assert result.reason_code == REASON_LANDMARKS_INVALID


# ---------------------------------------------------------------------------
# State machine
# ---------------------------------------------------------------------------


def test_initial_state() -> None:
    svc, _ = service()
    assert svc.state is LivenessState.IDLE
    assert svc.observations == 0
    assert svc.track_id == 0


def test_idle_to_collecting_on_first_observation() -> None:
    svc, _ = service()
    assert svc.observe(observation(0.0)) is None
    assert svc.state is LivenessState.COLLECTING
    assert svc.track_id == 1


def test_collecting_to_live_and_single_use() -> None:
    svc, _ = service()
    feed_varied(svc, count=4)
    assert svc.state is LivenessState.LIVE
    assert svc.consume_live() is True
    assert svc.state is LivenessState.IDLE


def test_observing_after_live_never_extends_it() -> None:
    svc, _ = service()
    feed_varied(svc, count=4)
    assert svc.state is LivenessState.LIVE
    result = svc.observe(observation(0.4, dx=3))
    assert result is not None
    assert result.status is LivenessStatus.UNKNOWN
    assert result.reason_code == REASON_RESET
    assert svc.consume_live() is False


def test_reset_clears_everything() -> None:
    svc, _ = service()
    svc.observe(observation(0.0))
    svc.observe(observation(0.1, dx=3))
    assert svc.observations == 2
    svc.reset()
    assert svc.state is LivenessState.IDLE
    assert svc.observations == 0
    # A fresh window starts from zero evidence (no partial credit).
    assert svc.observe(observation(0.2)) is None
    assert svc.observations == 1


def test_terminal_spoof_expires_after_ttl() -> None:
    svc, clock = service(terminal_ttl_s=5.0)
    svc.observe(observation(0.0))
    svc.observe(observation(0.1))
    svc.observe(observation(0.2))
    spoof = svc.observe(observation(0.3))
    assert spoof is not None and spoof.status is LivenessStatus.SPOOF
    assert svc.state is LivenessState.SPOOF
    clock.advance(6.0)
    assert svc.state is LivenessState.IDLE


def test_terminal_result_is_reported_once_then_a_new_window_opens() -> None:
    svc, _ = service()
    svc.observe(observation(0.0))
    svc.observe(observation(0.1))
    svc.observe(observation(0.2))
    assert svc.observe(observation(0.3)) is not None  # SPOOF
    # The next observation is not another decision: it is a new window.
    assert svc.observe(observation(0.4)) is None
    assert svc.track_id == 2
    assert svc.observations == 1


def test_exception_fails_closed_as_unknown() -> None:
    svc, clock = service()
    svc.observe(observation(0.0))
    svc.observe(observation(0.1))
    svc.observe(observation(0.2))
    svc.observe(observation(0.3))  # SPOOF -> terminal (expiry uses the clock)
    clock.fail = True
    result = svc.observe(observation(0.4, dx=3))
    assert result is not None
    assert result.status is LivenessStatus.UNKNOWN
    assert result.reason_code == REASON_INTERNAL_ERROR


def test_consume_live_fails_closed_when_the_clock_breaks() -> None:
    svc, clock = service()
    feed_varied(svc, count=4)
    clock.fail = True
    assert svc.consume_live() is False


# ---------------------------------------------------------------------------
# Single-use authorization
# ---------------------------------------------------------------------------


def test_live_is_single_use() -> None:
    svc, _ = service()
    feed_varied(svc, count=4)
    assert svc.consume_live() is True
    assert svc.consume_live() is False


def test_expired_live_cannot_be_consumed() -> None:
    svc, clock = service(live_ttl_s=0.5)
    feed_varied(svc, count=4)
    clock.advance(0.6)
    assert svc.consume_live() is False


def test_live_expiry_returns_the_service_to_idle() -> None:
    svc, clock = service(live_ttl_s=0.5)
    feed_varied(svc, count=4)
    clock.advance(0.6)
    assert svc.state is LivenessState.IDLE


def test_reset_invalidates_a_live_authorization() -> None:
    svc, _ = service()
    feed_varied(svc, count=4)
    svc.reset("test")
    assert svc.consume_live() is False


def test_consume_without_live_is_false() -> None:
    svc, _ = service()
    assert svc.consume_live() is False
    svc.observe(observation(0.0))
    assert svc.consume_live() is False
    assert svc.state is LivenessState.IDLE


# ---------------------------------------------------------------------------
# Identity and track binding (no evidence transfer, ever)
# ---------------------------------------------------------------------------


def test_stable_track_and_identity_stay_live() -> None:
    svc, _ = service()
    result = feed_varied(svc, count=4)
    assert result is not None and result.status is LivenessStatus.LIVE


def test_track_discontinuity_terminates_the_window() -> None:
    svc, _ = service()
    svc.observe(observation(0.0))
    result = svc.observe(observation(0.1, ox=300, oy=240))
    assert result is not None
    assert result.reason_code == REASON_TRACK_BROKEN


def test_new_track_does_not_inherit_old_evidence() -> None:
    svc, _ = service()
    svc.observe(observation(0.0))
    svc.observe(observation(0.1, dx=3))
    assert svc.observations == 2
    broken = svc.observe(observation(0.2, ox=300, oy=240))
    assert broken is not None and broken.reason_code == REASON_TRACK_BROKEN
    # The next observation opens a fresh window with no carried evidence.
    assert svc.observe(observation(0.3, ox=300, oy=240)) is None
    assert svc.observations == 1
    assert svc.track_id == 2


def test_identity_change_terminates_the_window() -> None:
    svc, _ = service()
    svc.observe(observation(0.0, matched_id="EMP-1"))
    result = svc.observe(observation(0.1, dx=3, matched_id="EMP-2"))
    assert result is not None
    assert result.status is LivenessStatus.UNKNOWN
    assert result.reason_code == REASON_IDENTITY_CHANGED


def test_non_matched_recognition_inside_the_window_is_ambiguous() -> None:
    svc, _ = service()
    svc.observe(observation(0.0))
    result = svc.observe(
        observation(
            0.1,
            dx=3,
            matched_id=None,
            status=RecognitionStatus.UNKNOWN.value,
        )
    )
    assert result is not None
    assert result.reason_code == REASON_IDENTITY_AMBIGUOUS


def test_matched_status_without_an_id_is_ambiguous() -> None:
    svc, _ = service()
    svc.observe(observation(0.0))
    result = svc.observe(observation(0.1, dx=3, matched_id=None))
    assert result is not None
    assert result.reason_code == REASON_IDENTITY_AMBIGUOUS


def test_identity_blind_mode_is_inert_when_not_supplied() -> None:
    svc, _ = service()
    svc.observe(observation(0.0, matched_id=None, status=None))
    result = None
    for index in (1, 2, 3):
        result = svc.observe(
            observation(0.1 * index, dx=3 * (index % 2), matched_id=None, status=None)
        )
    assert result is not None and result.status is LivenessStatus.LIVE


def test_face_disappearance_terminates_and_reappearance_starts_over() -> None:
    svc, _ = service()
    svc.observe(observation(0.0))
    svc.observe(observation(0.1, dx=3))
    lost = svc.record_rejected_frame(
        0.2, face_count=0, reason=REASON_FACE_LOST
    )
    assert lost is not None
    assert lost.status is LivenessStatus.UNKNOWN
    assert lost.reason_code == REASON_FACE_LOST
    # Reappearing does not inherit the old window.
    assert svc.observe(observation(0.3, dx=3)) is None
    assert svc.observations == 1
    assert svc.track_id == 2


def test_multiple_faces_fail_closed() -> None:
    svc, _ = service()
    svc.observe(observation(0.0))
    result = svc.record_rejected_frame(
        0.1, face_count=2, reason=REASON_MULTIPLE_FACES
    )
    assert result is not None
    assert result.status is LivenessStatus.UNKNOWN
    assert result.reason_code == REASON_MULTIPLE_FACES


def test_rejected_frame_with_no_open_window_is_not_a_decision() -> None:
    svc, _ = service()
    assert (
        svc.record_rejected_frame(0.0, face_count=0, reason=REASON_FACE_LOST)
        is None
    )
    assert svc.state is LivenessState.IDLE


def test_rejected_frame_reason_must_be_an_upstream_rejection() -> None:
    svc, _ = service()
    with pytest.raises(LivenessInputError):
        svc.record_rejected_frame(0.0, face_count=0, reason=REASON_RESET)


# ---------------------------------------------------------------------------
# Bounded state and purity
# ---------------------------------------------------------------------------


def test_window_is_bounded_by_max_observations() -> None:
    svc, _ = service(
        min_observations=3,
        max_observations=5,
        min_window_s=10.0,
        max_window_s=20.0,
        max_frame_gap_s=5.0,
    )
    for index in range(12):
        svc.observe(observation(0.5 * index, dx=3 * (index % 2)))
    assert svc.observations == 5


def test_observe_does_not_mutate_the_observation() -> None:
    svc, _ = service()
    obs = observation(0.0)
    before = dataclasses.astuple(obs)
    svc.observe(obs)
    assert dataclasses.astuple(obs) == before


def test_service_instances_share_no_state() -> None:
    first, _ = service()
    second, _ = service()
    feed_varied(first, count=4)
    assert first.state is LivenessState.LIVE
    assert second.state is LivenessState.IDLE
    assert second.consume_live() is False


# ---------------------------------------------------------------------------
# AUD-05: exact boundary semantics (inclusive vs exclusive)
#
# Values are chosen so the boundary is *exactly* representable (halves, tenths
# produced by multiplication, and ``1 / 120`` which is the identical float the
# implementation computes) — no fragile approximate assertions are needed.
# ---------------------------------------------------------------------------


def test_minimum_observation_count_exactly_met_decides() -> None:
    svc, _ = service(min_observations=4)
    for index in range(3):
        assert svc.observe(observation(0.1 * index, dx=3 * (index % 2))) is None
    assert svc.observations == 3
    result = svc.observe(observation(0.3, dx=0))
    assert result is not None
    assert result.status is LivenessStatus.LIVE
    assert result.observations == 4


def test_minimum_observation_count_one_below_never_decides() -> None:
    svc, _ = service(min_observations=4)
    for index in range(3):
        assert svc.observe(observation(0.1 * index, dx=3 * (index % 2))) is None
    assert svc.state is LivenessState.COLLECTING
    assert svc.observations == 3


def test_minimum_span_exactly_met_decides() -> None:
    svc, _ = service(min_observations=2, min_window_s=0.4)
    assert svc.observe(observation(0.0, dx=3)) is None
    result = svc.observe(observation(0.4, dx=0))
    assert result is not None
    assert result.status is LivenessStatus.LIVE
    assert result.window_span_s == 0.4  # exact: last - first, no accumulation


def test_minimum_span_one_step_below_never_decides() -> None:
    svc, _ = service(min_observations=2, min_window_s=0.4)
    assert svc.observe(observation(0.0, dx=3)) is None
    assert svc.observe(observation(0.3, dx=0)) is None
    assert svc.state is LivenessState.COLLECTING
    assert svc.observations == 2


def test_maximum_frame_gap_exactly_met_is_accepted() -> None:
    svc, _ = service(
        min_observations=2, min_window_s=0.5, max_frame_gap_s=0.5
    )
    assert svc.observe(observation(0.0, dx=3)) is None
    result = svc.observe(observation(0.5, dx=0))
    assert result is not None
    assert result.status is LivenessStatus.LIVE


def test_maximum_frame_gap_exceeded_by_a_tiny_step_is_rejected() -> None:
    svc, _ = service(
        min_observations=2, min_window_s=0.5, max_frame_gap_s=0.5
    )
    assert svc.observe(observation(0.0, dx=3)) is None
    result = svc.observe(observation(0.5 + 1e-6, dx=0))
    assert result is not None
    assert result.status is LivenessStatus.UNKNOWN
    assert result.reason_code == REASON_FRAME_GAP_EXCEEDED


def test_maximum_window_duration_exactly_met_is_accepted() -> None:
    svc, _ = service(
        min_observations=3,
        min_window_s=0.3,
        max_window_s=0.3,
        max_frame_gap_s=0.3,
    )
    for index in range(3):
        assert svc.observe(observation(0.1 * index, dx=3 * (index % 2))) is None
    result = svc.observe(observation(0.3, dx=0))
    assert result is not None
    assert result.status is LivenessStatus.LIVE
    assert result.window_span_s == 0.3


def test_maximum_window_duration_exceeded_times_out() -> None:
    # Quarter-second steps are exactly representable, so "exactly the maximum"
    # and "one step beyond" are unambiguous (no binary-float drift).
    svc, _ = service(
        min_observations=10,
        min_window_s=0.5,
        max_window_s=0.5,
        max_frame_gap_s=0.5,
    )
    for instant in (0.0, 0.25, 0.5):
        # Span reaches exactly the maximum without timing out (see above).
        assert svc.observe(observation(instant)) is None
    result = svc.observe(observation(0.75))
    assert result is not None
    assert result.status is LivenessStatus.UNKNOWN
    assert result.reason_code == REASON_WINDOW_TIMEOUT


def test_minimum_observation_rate_exactly_met_is_accepted() -> None:
    svc, _ = service(
        min_observations=3,
        min_window_s=1.0,
        max_window_s=1.0,
        max_frame_gap_s=0.6,
        min_observation_interval_s=0.0,
        min_observation_rate_hz=2.0,
    )
    assert svc.observe(observation(0.0, dx=3)) is None
    assert svc.observe(observation(0.5, dx=0)) is None
    result = svc.observe(observation(1.0, dx=3))
    assert result is not None
    assert result.status is LivenessStatus.LIVE
    # (3 - 1) / 1.0 == 2.0 Hz exactly.


def test_minimum_observation_rate_just_below_is_rejected() -> None:
    svc, _ = service(
        min_observations=3,
        min_window_s=1.0,
        max_window_s=1.0,
        max_frame_gap_s=0.6,
        min_observation_interval_s=0.0,
        min_observation_rate_hz=2.0 + 1e-9,
    )
    assert svc.observe(observation(0.0, dx=3)) is None
    assert svc.observe(observation(0.5, dx=0)) is None
    result = svc.observe(observation(1.0, dx=3))
    assert result is not None
    assert result.status is LivenessStatus.UNKNOWN
    assert result.reason_code == REASON_OBSERVATION_RATE_LOW


def test_static_ratio_floor_exactly_met_is_live_not_spoof() -> None:
    # One pixel of movement on a 120 px face is exactly ``1 / 120``.
    one_pixel = 1.0 / 120.0
    svc, _ = service(static_ratio_floor=one_pixel, max_motion_ratio=0.2)
    result = None
    for index in range(4):
        result = svc.observe(observation(0.1 * index, dx=index % 2))
    assert result is not None
    # The static condition is strictly ``displacement < floor``.
    assert result.status is LivenessStatus.LIVE


def test_displacement_just_below_the_static_floor_is_spoof() -> None:
    one_pixel = 1.0 / 120.0
    svc, _ = service(
        static_ratio_floor=one_pixel + 1e-12, max_motion_ratio=0.2
    )
    result = None
    for index in range(4):
        result = svc.observe(observation(0.1 * index, dx=index % 2))
    assert result is not None
    assert result.status is LivenessStatus.SPOOF
    assert result.reason_code == REASON_STATIC_SEQUENCE


def test_live_ttl_exactly_at_the_boundary_remains_consumable() -> None:
    svc, clock = service(live_ttl_s=0.5)
    feed_varied(svc, count=4)
    clock.advance(0.5)
    assert svc.state is LivenessState.LIVE
    assert svc.consume_live() is True


def test_live_ttl_just_beyond_the_boundary_expires() -> None:
    svc, clock = service(live_ttl_s=0.5)
    feed_varied(svc, count=4)
    clock.advance(0.5 + 1e-6)
    assert svc.state is LivenessState.IDLE
    assert svc.consume_live() is False


def test_every_non_finite_timestamp_is_rejected() -> None:
    for value in (float("inf"), float("-inf"), float("nan")):
        with pytest.raises(LivenessInputError):
            LivenessObservation(observed_at=value)


def test_timestamp_regression_boundary_is_strictly_backwards() -> None:
    svc, _ = service()
    svc.observe(observation(0.10))
    assert svc.observe(observation(0.10, dx=3)) is None  # equal: coalesced
    result = svc.observe(observation(0.099999999, dx=3))
    assert result is not None
    assert result.reason_code == REASON_TIMESTAMP_REGRESSION


# ---------------------------------------------------------------------------
# AUD-06 / F-01: the face-count policy refusal has its own reason code
# ---------------------------------------------------------------------------


def test_face_policy_rejection_reason_is_a_published_code() -> None:
    assert REASON_FACE_POLICY_REJECTED in LIVENESS_REASON_CODES
    assert REASON_FACE_POLICY_REJECTED in REJECTION_REASONS


def test_rejection_reason_field_is_validated() -> None:
    with pytest.raises(LivenessInputError):
        LivenessObservation(
            observed_at=0.0, quality_accepted=False, rejection_reason="nonsense"
        )
    # Every published rejection reason is accepted.
    for reason in REJECTION_REASONS:
        assert LivenessObservation(
            observed_at=0.0, quality_accepted=False, rejection_reason=reason
        ).rejection_reason == reason


# ---------------------------------------------------------------------------
# AUD-08 / F-02(a): the clock contract is enforced, not assumed
# ---------------------------------------------------------------------------


def test_clock_moving_backwards_fails_closed_and_clears_live() -> None:
    svc, clock = service()
    feed_varied(svc, count=4)
    assert svc.state is LivenessState.LIVE
    clock.set(-0.001)
    assert svc.state is LivenessState.IDLE
    assert svc.consume_live() is False


def test_clock_moving_backwards_below_an_advanced_reading_fails_closed() -> None:
    svc, clock = service()
    feed_varied(svc, count=4)
    clock.advance(0.1)
    assert svc.state is LivenessState.LIVE
    clock.set(0.05)  # plausible value, but behind the last reading
    assert svc.state is LivenessState.IDLE
    assert svc.consume_live() is False


def test_non_finite_clock_reading_fails_closed() -> None:
    for value in (float("nan"), float("inf"), float("-inf")):
        svc, clock = service()
        feed_varied(svc, count=4)
        assert svc.state is LivenessState.LIVE, value
        clock.set(value)
        assert svc.state is LivenessState.IDLE, value
        assert svc.consume_live() is False, value


def test_stalled_clock_cannot_extend_live_past_ttl_of_frame_time() -> None:
    svc, _ = service(live_ttl_s=0.5)
    feed_varied(svc, count=4)  # LIVE decided at frame time 0.30; clock frozen
    assert svc.state is LivenessState.LIVE
    # A rejected frame 0.7 s later, with the clock still frozen, must expire it.
    assert svc.observe(observation(1.0, face_count=0)) is None
    assert svc.state is LivenessState.IDLE
    assert svc.consume_live() is False


def test_stalled_clock_live_cannot_be_replaced_by_a_new_usable_frame() -> None:
    svc, _ = service(live_ttl_s=0.5)
    feed_varied(svc, count=4)
    # Frame time has moved past the TTL, so the old LIVE is gone before the new
    # window opens; it can never be consumed later.
    assert svc.observe(observation(1.5, dx=3)) is None
    assert svc.state is LivenessState.COLLECTING
    assert svc.consume_live() is False


def test_stalled_clock_inside_ttl_keeps_the_normal_live_path() -> None:
    svc, _ = service(live_ttl_s=0.5)
    feed_varied(svc, count=4)
    result = svc.observe(observation(0.5, dx=3))
    assert result is not None
    # Only 0.2 s of frame time elapsed: the ordinary "LIVE cannot be extended"
    # rule closes the window, not the stalled-clock fallback.
    assert result.reason_code == REASON_RESET


def test_single_use_is_preserved_when_the_clock_then_moves_backwards() -> None:
    svc, clock = service()
    feed_varied(svc, count=4)
    assert svc.consume_live() is True
    clock.set(-5.0)
    assert svc.consume_live() is False
    assert svc.state is LivenessState.IDLE


def test_reset_invalidates_a_live_before_any_clock_anomaly() -> None:
    svc, clock = service()
    feed_varied(svc, count=4)
    svc.reset()
    clock.set(-1.0)
    assert svc.consume_live() is False


def test_forward_clock_progression_still_consumes_inside_ttl() -> None:
    svc, clock = service(live_ttl_s=0.5)
    feed_varied(svc, count=4)
    clock.advance(0.25)
    assert svc.consume_live() is True
