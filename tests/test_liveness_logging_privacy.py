"""P7.4.5 — privacy logging assertions for the liveness component (F-07).

Evidence that liveness never writes biometric or identity material into its log
records. Everything here is **synthetic**: an impossible employee ID and
impossible pixel coordinates. No camera, image, embedding, employee record,
credential or attendance data is used, and no file log is written.

Why the capture fixture looks the way it does
---------------------------------------------
``src.logging_setup.configure_logging`` sets ``propagate = False`` on each
component logger, so pytest's ``caplog`` (a root-logger handler) only sees these
records when propagation is enabled *for this one logger during the test*. The
fixture also detaches the logger's own handlers for the duration, so the test
neither appends to ``data/logs`` nor prints to stderr. Handlers, the propagation
flag and the level are all restored afterwards: no global logging configuration
is changed.
"""

from __future__ import annotations

import dataclasses
import logging

import pytest

from src import liveness as liveness_module
from src.config import LivenessConfig
from src.liveness import (
    LivenessObservation,
    LivenessService,
    LivenessStatus,
)

# ---------------------------------------------------------------------------
# Synthetic sentinels — must never appear in a liveness log record
# ---------------------------------------------------------------------------

#: An employee ID that no real record could carry.
ID_SENTINEL = "EMP-PRIVACY-SENTINEL-7F31"

#: A box and landmark set whose coordinates are far outside any real frame at
#: the supported resolutions, so a match in the log text can only be a leak.
BOX = (50003, 30011, 120, 120)
LANDMARKS = (
    (50043, 30051),
    (50093, 30051),
    (50068, 30091),
    (50048, 30121),
    (50088, 30121),
)

#: Every sentinel coordinate, as the text a leak would produce.
COORDINATE_SENTINELS = (
    "50003",
    "30011",
    "50043",
    "50051",
    "50093",
    "50068",
    "30091",
    "50048",
    "30121",
    "50088",
)

#: Test fixture thresholds (never engineering values; see ``tests/test_liveness.py``).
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
    """Deterministic clock; ``fail`` makes the next read raise."""

    def __init__(self, now: float = 0.0) -> None:
        self.now = float(now)
        self.fail = False

    def __call__(self) -> float:
        if self.fail:
            raise RuntimeError("clock failure (test)")
        return self.now


class CountingClock:
    """Clock that succeeds ``budget`` times, then raises at decision time."""

    def __init__(self, budget: int) -> None:
        self.budget = budget
        self.calls = 0

    def __call__(self) -> float:
        self.calls += 1
        if self.calls > self.budget:
            raise RuntimeError("clock failure (test)")
        return 0.0


@pytest.fixture()
def liveness_logs(caplog: pytest.LogCaptureFixture):
    """Capture ``src.liveness`` records while writing no file and no console."""
    logger = logging.getLogger(liveness_module.__name__)
    handlers = list(logger.handlers)
    propagate = logger.propagate
    level = logger.level
    logger.handlers = []
    logger.propagate = True
    logger.setLevel(logging.DEBUG)
    try:
        caplog.set_level(logging.DEBUG)
        yield caplog
    finally:
        logger.handlers = handlers
        logger.propagate = propagate
        logger.setLevel(level)


def observation(
    observed_at: float, *, dx: int = 0, face_count: int = 1
) -> LivenessObservation:
    """One synthetic observation carrying the sentinel identity and geometry."""
    return LivenessObservation(
        observed_at=observed_at,
        box=BOX,
        landmarks=tuple((x + dx, y) for x, y in LANDMARKS),
        face_count=face_count,
        quality_accepted=True,
        recognition_matched_id=ID_SENTINEL,
        recognition_status="matched",
    )


def _assert_no_sensitive_values(text: str) -> None:
    assert ID_SENTINEL not in text, "employee id leaked into a log record"
    for sentinel in COORDINATE_SENTINELS:
        assert sentinel not in text, f"geometry {sentinel} leaked into a log record"


# ---------------------------------------------------------------------------
# Log content by path
# ---------------------------------------------------------------------------


def test_live_window_logs_codes_counts_and_span_only(liveness_logs) -> None:
    service = LivenessService(config=config(), monotonic_clock=FakeClock())
    result = None
    for index in range(4):
        result = service.observe(observation(0.1 * index, dx=3 * (index % 2)))

    assert result is not None
    assert result.status is LivenessStatus.LIVE
    text = liveness_logs.text
    # Diagnostic value is preserved...
    assert "liveness window opened" in text
    assert "status=live" in text
    assert "observations=4" in text
    assert "span=" in text
    assert "track_id=" in text
    # ...and no identity or geometry accompanies it.
    _assert_no_sensitive_values(text)


def test_spoof_window_logs_only_status_and_reason(liveness_logs) -> None:
    service = LivenessService(config=config(), monotonic_clock=FakeClock())
    result = None
    for index in range(4):
        # Rigidly motionless geometry is the only SPOOF condition.
        result = service.observe(observation(0.1 * index))

    assert result is not None
    assert result.status is LivenessStatus.SPOOF
    text = liveness_logs.text
    assert "status=spoof" in text
    assert "reason=static_sequence" in text
    _assert_no_sensitive_values(text)


def test_unknown_window_logs_only_status_and_reason(liveness_logs) -> None:
    service = LivenessService(config=config(), monotonic_clock=FakeClock())
    service.observe(observation(0.0))
    result = service.observe(
        LivenessObservation(
            observed_at=0.1,
            box=BOX,
            landmarks=None,
            face_count=1,
            quality_accepted=True,
            recognition_matched_id=ID_SENTINEL,
            recognition_status="matched",
        )
    )

    assert result is not None
    assert result.status is LivenessStatus.UNKNOWN
    text = liveness_logs.text
    assert "status=unknown" in text
    assert "reason=landmarks_missing" in text
    _assert_no_sensitive_values(text)


def test_rejected_frame_logs_no_identity_or_geometry(liveness_logs) -> None:
    service = LivenessService(config=config(), monotonic_clock=FakeClock())
    service.observe(observation(0.0))
    service.record_rejected_frame(0.1, face_count=1, reason="face_policy_rejected")

    text = liveness_logs.text
    assert "reason=face_policy_rejected" in text
    _assert_no_sensitive_values(text)


def test_reset_logs_only_the_reason(liveness_logs) -> None:
    service = LivenessService(config=config(), monotonic_clock=FakeClock())
    service.observe(observation(0.0))
    service.reset()

    text = liveness_logs.text
    assert "liveness state reset (reason=reset)" in text
    _assert_no_sensitive_values(text)


def test_clock_failure_at_decision_time_logs_no_sensitive_values(
    liveness_logs,
) -> None:
    # Four successful reads (one per observation), then the decision-time read
    # fails: the component must report UNKNOWN and log the failure, never the
    # evidence it was holding.
    service = LivenessService(
        config=config(), monotonic_clock=CountingClock(budget=4)
    )
    result = None
    for index in range(4):
        result = service.observe(observation(0.1 * index, dx=3 * (index % 2)))

    assert result is not None
    assert result.status is LivenessStatus.UNKNOWN
    assert result.reason_code == "internal_error"
    assert "liveness clock failed at decision time; failing closed" in liveness_logs.text
    _assert_no_sensitive_values(liveness_logs.text)


def test_clock_failure_during_consume_logs_no_sensitive_values(
    liveness_logs,
) -> None:
    clock = FakeClock()
    service = LivenessService(config=config(), monotonic_clock=clock)
    result = None
    for index in range(4):
        result = service.observe(observation(0.1 * index, dx=3 * (index % 2)))
    assert result is not None and result.status is LivenessStatus.LIVE

    clock.fail = True
    assert service.consume_live() is False
    assert "liveness clock failed during consume; failing closed" in liveness_logs.text
    _assert_no_sensitive_values(liveness_logs.text)


# ---------------------------------------------------------------------------
# Structural guarantee: the observation cannot carry pixels or vectors at all
# ---------------------------------------------------------------------------


def test_observation_contract_has_no_pixel_or_embedding_field() -> None:
    names = {field.name for field in dataclasses.fields(LivenessObservation)}
    for forbidden in ("embedding", "vector", "crop", "image", "frame", "score"):
        assert not any(forbidden in name for name in names), forbidden
