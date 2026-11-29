"""Basic presentation-attack resistance (liveness) for the AI-Powered Visual
Attendance System (Phase 7 — P7.3).

Implements the **accepted** Phase 7.2 architecture
(``docs/PHASE7_2_LIVENESS_ARCHITECTURE.md``) and nothing else. The module is a
small, deterministic, stateful **decision component**: it is fed one
:class:`LivenessObservation` per accepted frame and reports
``LIVE`` / ``SPOOF`` / ``UNKNOWN``.

What this module is
-------------------

A *heuristic deterrent against casual still-image presentation*, built only from
data the existing detector already emits (a bounding box, an optional 5-point
landmark set). It adds **no model, no dependency, no artifact, no network access
and no pixels**: every observation is integers and floats already produced by
:mod:`src.face_detection` and :mod:`src.quality`.

What this module is **not**
--------------------------

* **Not proof of genuineness.** ``LIVE`` means "this observation sequence was
  usable, continuously bound to one face track, and varied enough". It does not
  mean "a real human is present".
* **Not replay-resistant.** A replayed video, a hand-moved photograph and a 3-D
  mask all produce the same geometric variation a live face produces. Those
  attacks are **NOT RELIABLY DETECTABLE** by this approach (P7.2 §4.2, §16) and
  no mode of this module may be described as spoof-proof.
* **Not calibrated.** No threshold in :class:`src.config.LivenessConfig` has an
  empirical value yet (P7.2 §15; P7.3 finding F5). The component is implemented
  and tested against *explicitly supplied* configuration; there is no default and
  no project-wide constant, and the pipeline therefore runs with the stage
  disabled until an authorized calibration checkpoint fixes the numbers.
* **Not an attendance component.** It never creates events, never touches
  cooldowns, never reads or writes a journal, never performs recognition, and
  never stores biometric evidence.

The three outcomes (P7.2 §7)
----------------------------

``LIVE``
    A complete window (minimum observation count, minimum temporal span,
    adequate rate) whose maximum normalized geometric displacement sits inside
    the accepted band ``[static_ratio_floor, max_motion_ratio]``, with no
    invalidating event. Single-use, TTL-bounded, bound to one ``track_id``.

``SPOOF``
    Exactly **one** condition: a complete window in which the geometry was
    *rigidly motionless* (displacement below ``static_ratio_floor``) while
    remaining structurally plausible. Nothing else may ever produce ``SPOOF`` —
    blur, occlusion, missing landmarks, low frame rate, dropped frames, camera
    stalls and excessive motion are capture problems and are ``UNKNOWN``.

A ``LIVE`` result stays single-use even when the clock misbehaves: expiry never
accepts a non-finite or backwards reading, and a stalled clock cannot keep an
unconsumed ``LIVE`` valid beyond ``live_ttl_s`` of frame time (AUD-08 / F-02).

``UNKNOWN``
    Insufficient, invalid, interrupted or ambiguous evidence. This is the
    fail-closed default: any exception, any contract breach inside the evidence
    path, any timeout and any interruption lands here.

Time contract (P7.2 §8) — frame-rate independent
------------------------------------------------

The window is expressed in **seconds** and in **fractions of face height**,
never in frame counts and never in pixels. Two clocks are used deliberately and
separately:

* ``observation.observed_at`` — the frame's monotonic instant, captured by the
  caller when the frame was read. It orders and spans the window.
* the injected ``monotonic_clock`` — the service's own notion of "now", used
  only for TTL expiry of a ``LIVE``/terminal result.

In the real pipeline both come from the same ``time.monotonic`` source, so they
agree; keeping them separate is what makes the window logic testable without a
camera and impossible to extend by replaying timestamps.

State machine (P7.2 §9)
-----------------------

``IDLE → COLLECTING → LIVE | SPOOF | UNKNOWN``, with ``reset`` available from
every state and always landing in ``IDLE``. ``RESET`` is a transition, not a
state; there is no ``ERROR`` state (exceptions become ``UNKNOWN`` with
``internal_error``). Terminal results persist until consumed/reset and expire
after ``terminal_ttl_s``; ``LIVE`` is consumed exactly once.

Identity binding (P7.2 §10)
---------------------------

Purely geometric: landmark-shape continuity (inter-ocular distance), bounding-box
overlap (IoU) and normalized centroid displacement. Recognition identity is an
*additional consistency requirement* (at most one matched employee ID per
window), never the binding mechanism — a spoof can be recognized. Evidence can
never cross tracks or identities: every discontinuity terminates the window.

Privacy (P7.2 §13)
------------------

Nothing is persisted, nothing is copied, nothing leaves memory. Log lines carry
**statuses, reason codes, counts and rounded spans only** — never landmark
coordinates, boxes, employee IDs, embeddings or per-frame geometry.
"""

from __future__ import annotations

import math
import time
from collections import deque
from dataclasses import dataclass
from enum import Enum
from typing import Callable, Final

from src.config import LivenessConfig
from src.logging_setup import get_logger

__all__ = [
    "LivenessError",
    "LivenessInputError",
    "LivenessState",
    "LivenessStatus",
    "LivenessObservation",
    "LivenessResult",
    "LivenessService",
    "MATCHED_STATUS",
    "LIVENESS_REASON_CODES",
    "REASON_VARIATION_OBSERVED",
    "REASON_STATIC_SEQUENCE",
    "REASON_INSUFFICIENT_OBSERVATIONS",
    "REASON_WINDOW_TOO_SHORT",
    "REASON_WINDOW_TIMEOUT",
    "REASON_FACE_LOST",
    "REASON_MULTIPLE_FACES",
    "REASON_QUALITY_REJECTED",
    "REASON_FACE_POLICY_REJECTED",
    "REASON_LANDMARKS_MISSING",
    "REASON_LANDMARKS_INVALID",
    "REASON_TRACK_BROKEN",
    "REASON_IDENTITY_CHANGED",
    "REASON_IDENTITY_AMBIGUOUS",
    "REASON_TIMESTAMP_REGRESSION",
    "REASON_FRAME_GAP_EXCEEDED",
    "REASON_OBSERVATION_RATE_LOW",
    "REASON_EXCESSIVE_MOTION",
    "REASON_RESET",
    "REASON_INTERNAL_ERROR",
    "REJECTION_REASONS",
]

_logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------


class LivenessError(Exception):
    """Base class for liveness-component errors."""


class LivenessInputError(LivenessError, ValueError):
    """Raised when a caller violates the documented input contract.

    Mirrors :class:`src.face_detection.FaceDetectionInputError` and
    :class:`src.temporal_verification.TemporalVerificationInputError`
    conventions: malformed *types* are caller errors and raise, while
    well-formed but unusable *evidence* (missing landmarks, wrong landmark
    count, a lost face) is a documented ``UNKNOWN`` outcome, never an exception.
    """


# ---------------------------------------------------------------------------
# Statuses (P7.2 §7.1) and states (P7.2 §9.1)
# ---------------------------------------------------------------------------


class LivenessStatus(Enum):
    """The three — and only three — liveness outcomes.

    The enum *values* are the public machine-readable API; tests and
    integrations match on them, so values are never renamed.
    """

    #: Sufficient, valid, consistent, in-band evidence in a complete window.
    LIVE = "live"
    #: The one accepted rejection condition: a rigidly motionless sequence.
    SPOOF = "spoof"
    #: Insufficient, invalid, interrupted or ambiguous evidence (fail closed).
    UNKNOWN = "unknown"


class LivenessState(Enum):
    """The five states of the accepted state machine.

    ``LIVE``/``SPOOF``/``UNKNOWN`` share their values with
    :class:`LivenessStatus` (they are the decided states); ``IDLE`` and
    ``COLLECTING`` exist only as states. ``RESET`` is a transition, not a state
    (P7.2 §9.1), and there is no ``ERROR`` state.
    """

    IDLE = "idle"
    COLLECTING = "collecting"
    LIVE = "live"
    SPOOF = "spoof"
    UNKNOWN = "unknown"


# ---------------------------------------------------------------------------
# Reason codes (P7.2 §7.5) — stable, additive-only, never prose-dependent
# ---------------------------------------------------------------------------

#: ``LIVE``: the window completed with variation inside the accepted band.
REASON_VARIATION_OBSERVED: Final[str] = "variation_observed"
#: ``SPOOF``: the window completed but the sequence never moved (rigid).
REASON_STATIC_SEQUENCE: Final[str] = "static_sequence"
#: ``UNKNOWN``: reserved — no decision is ever taken below the observation
#: minimum, so :meth:`LivenessService.observe` never emits this code. It stays
#: in the published vocabulary for a future explicit ``finalize()`` path.
REASON_INSUFFICIENT_OBSERVATIONS: Final[str] = "insufficient_observations"
#: ``UNKNOWN``: reserved — for the same reason as above (no decision point
#: exists below the minimum span).
REASON_WINDOW_TOO_SHORT: Final[str] = "window_too_short"
#: ``UNKNOWN``: the window exceeded ``max_window_s`` without deciding.
REASON_WINDOW_TIMEOUT: Final[str] = "window_timeout"
#: ``UNKNOWN``: a frame reported no face.
REASON_FACE_LOST: Final[str] = "face_lost"
#: ``UNKNOWN``: a frame reported more than one face.
REASON_MULTIPLE_FACES: Final[str] = "multiple_faces"
#: ``UNKNOWN``: the quality gate rejected the face in a frame.
REASON_QUALITY_REJECTED: Final[str] = "quality_rejected"
#: ``UNKNOWN``: the face-count **policy** rejected a frame that carried exactly
#: one detection. Distinct from :data:`REASON_QUALITY_REJECTED`: no quality
#: assessment refused this face, the policy did (AUD-06 / F-01).
REASON_FACE_POLICY_REJECTED: Final[str] = "face_policy_rejected"
#: ``UNKNOWN``: the detection carried no landmark set.
REASON_LANDMARKS_MISSING: Final[str] = "landmarks_missing"
#: ``UNKNOWN``: wrong landmark count, or geometrically implausible landmarks.
REASON_LANDMARKS_INVALID: Final[str] = "landmarks_invalid"
#: ``UNKNOWN``: the face no longer continues the same track.
REASON_TRACK_BROKEN: Final[str] = "track_broken"
#: ``UNKNOWN``: the matched employee identity changed inside the window.
REASON_IDENTITY_CHANGED: Final[str] = "identity_changed"
#: ``UNKNOWN``: recognition was not ``MATCHED`` inside the window.
REASON_IDENTITY_AMBIGUOUS: Final[str] = "identity_ambiguous"
#: ``UNKNOWN``: ``observed_at`` went backwards.
REASON_TIMESTAMP_REGRESSION: Final[str] = "timestamp_regression"
#: ``UNKNOWN``: the gap between accepted observations exceeded the maximum.
REASON_FRAME_GAP_EXCEEDED: Final[str] = "frame_gap_exceeded"
#: ``UNKNOWN``: the effective observation rate was below the configured floor.
REASON_OBSERVATION_RATE_LOW: Final[str] = "observation_rate_low"
#: ``UNKNOWN``: motion above ``max_motion_ratio`` (capture failure, not attack).
REASON_EXCESSIVE_MOTION: Final[str] = "excessive_motion"
#: ``UNKNOWN``: explicit reset, or an unconsumed ``LIVE`` extended by new frames.
REASON_RESET: Final[str] = "reset"
#: ``UNKNOWN``: an unexpected exception, converted at the boundary (fail closed).
REASON_INTERNAL_ERROR: Final[str] = "internal_error"

#: Every published reason code (construction validation + tests).
LIVENESS_REASON_CODES: Final[frozenset[str]] = frozenset(
    {
        REASON_VARIATION_OBSERVED,
        REASON_STATIC_SEQUENCE,
        REASON_INSUFFICIENT_OBSERVATIONS,
        REASON_WINDOW_TOO_SHORT,
        REASON_WINDOW_TIMEOUT,
        REASON_FACE_LOST,
        REASON_MULTIPLE_FACES,
        REASON_QUALITY_REJECTED,
        REASON_FACE_POLICY_REJECTED,
        REASON_LANDMARKS_MISSING,
        REASON_LANDMARKS_INVALID,
        REASON_TRACK_BROKEN,
        REASON_IDENTITY_CHANGED,
        REASON_IDENTITY_AMBIGUOUS,
        REASON_TIMESTAMP_REGRESSION,
        REASON_FRAME_GAP_EXCEEDED,
        REASON_OBSERVATION_RATE_LOW,
        REASON_EXCESSIVE_MOTION,
        REASON_RESET,
        REASON_INTERNAL_ERROR,
    }
)

#: Reasons a caller may **state** when reporting an upstream-rejected frame.
#: The caller is the only party that knows which gate refused the frame, so the
#: service uses the stated reason instead of re-deriving it from ``face_count``
#: (AUD-06 / F-01).
REJECTION_REASONS: Final[frozenset[str]] = frozenset(
    {
        REASON_FACE_LOST,
        REASON_MULTIPLE_FACES,
        REASON_QUALITY_REJECTED,
        REASON_FACE_POLICY_REJECTED,
    }
)

#: The ``RecognitionStatus.MATCHED`` **value** the observation contract expects.
#: Duplicated here (rather than importing :mod:`src.face_recognition`) so the
#: liveness component carries no recognition dependency; a test asserts it stays
#: identical to the real enum's value.
MATCHED_STATUS: Final[str] = "matched"

#: Landmark count the detector's canonical 5-point set must provide.
_LANDMARK_COUNT: Final[int] = 5


# ---------------------------------------------------------------------------
# Observation (what may cross the boundary — P7.2 §12.2)
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class LivenessObservation:
    """One frame's liveness evidence — integers and floats only.

    Deliberately carries **no** frame, crop, embedding, similarity score or
    pixel data: liveness must not be able to retain biometric material even by
    accident.

    Attributes:
        observed_at: Monotonic instant (seconds) at which the frame was read.
            Captured by the caller *before* detection so a frame's whole
            processing period cannot be attributed to the face.
        box: The quality-clamped ``(x, y, w, h)`` bounding box, or ``None``
            when the frame carried no usable face.
        landmarks: Five ``(x, y)`` pixel points in the detector's canonical
            order, or ``None`` when the backend supplied none. The **count** is
            not validated here: a wrong count is reported as
            ``landmarks_invalid``, which is an outcome, not an exception.
        face_count: Detections in the frame. ``1`` is the accepted case; ``0``
            and ``>1`` both invalidate the window (fail closed, P7.2 §10.5).
        quality_accepted: Whether the upstream quality gate accepted the face.
            Liveness never re-runs that assessment; it only records it.
        recognition_matched_id: The matched employee ID for **this** frame, used
            solely for the identity-consistency rule (P7.2 §10.3). Never stored
            beyond the window, never returned, never logged.
        recognition_status: This frame's recognition status value, used only to
            require ``MATCHED`` inside a window. ``None`` on both identity
            fields means "identity not supplied", which disables the identity
            rule; the pipeline always supplies them.
        rejection_reason: Set **only** when the caller reports a frame its own
            gate refused (:meth:`LivenessService.record_rejected_frame`). It is
            one of :data:`REJECTION_REASONS`, and it is what the result reports
            — the service never re-derives it from ``face_count``, which would
            label a face-count-policy refusal as a quality rejection (AUD-06).
    """

    observed_at: float
    box: tuple[int, int, int, int] | None = None
    landmarks: tuple[tuple[int, int], ...] | None = None
    face_count: int = 1
    quality_accepted: bool = True
    recognition_matched_id: str | None = None
    recognition_status: str | None = None
    rejection_reason: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.observed_at, (int, float)) or isinstance(
            self.observed_at, bool
        ):
            raise LivenessInputError(
                "observed_at must be a real number of monotonic seconds, got "
                f"{type(self.observed_at).__name__}"
            )
        if not math.isfinite(self.observed_at):
            raise LivenessInputError(
                f"observed_at must be finite, got {self.observed_at!r}"
            )
        if not isinstance(self.face_count, int) or isinstance(
            self.face_count, bool
        ):
            raise LivenessInputError(
                "face_count must be a plain int, got "
                f"{type(self.face_count).__name__}"
            )
        if self.face_count < 0:
            raise LivenessInputError(
                f"face_count must be >= 0, got {self.face_count}"
            )
        if not isinstance(self.quality_accepted, bool):
            raise LivenessInputError(
                "quality_accepted must be a bool, got "
                f"{type(self.quality_accepted).__name__}"
            )
        if self.box is not None:
            if len(self.box) != 4 or any(
                not isinstance(v, int) or isinstance(v, bool) for v in self.box
            ):
                raise LivenessInputError(
                    "box must be a 4-tuple of ints (x, y, w, h), got "
                    f"{self.box!r}"
                )
            if self.box[2] <= 0 or self.box[3] <= 0:
                raise LivenessInputError(
                    "box must have positive width/height, got "
                    f"{self.box[2]}x{self.box[3]}"
                )
        if self.landmarks is not None:
            if not isinstance(self.landmarks, tuple):
                raise LivenessInputError(
                    "landmarks must be a tuple of (x, y) int pairs or None, "
                    f"got {type(self.landmarks).__name__}"
                )
            for point in self.landmarks:
                if (
                    not isinstance(point, tuple)
                    or len(point) != 2
                    or any(
                        not isinstance(v, int) or isinstance(v, bool)
                        for v in point
                    )
                ):
                    raise LivenessInputError(
                        "each landmark must be a 2-tuple of ints (x, y), got "
                        f"{point!r}"
                    )
        for name in ("recognition_matched_id", "recognition_status"):
            value = getattr(self, name)
            if value is not None and (not isinstance(value, str) or not value):
                raise LivenessInputError(
                    f"{name} must be None or a non-empty str, got {value!r}"
                )
        if (
            self.rejection_reason is not None
            and self.rejection_reason not in REJECTION_REASONS
        ):
            raise LivenessInputError(
                "rejection_reason must be None or one of "
                f"{sorted(REJECTION_REASONS)}, got {self.rejection_reason!r}"
            )


# ---------------------------------------------------------------------------
# Result (what leaves the boundary — P7.2 §7.1)
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class LivenessResult:
    """One liveness decision. Contains no identity and no geometry.

    Attributes:
        status: ``LIVE`` / ``SPOOF`` / ``UNKNOWN``.
        reason_code: One stable code from :data:`LIVENESS_REASON_CODES`.
        observations: Valid observations that contributed to the window.
        window_span_s: Temporal span covered (seconds, ``>= 0``).
        track_id: Opaque per-window counter. Correlates a result with the window
            it belongs to (so a stale result can be recognised and rejected); it
            is **not** an identity, is never persisted, and is never exposed in
            an API.
        decided_at: Monotonic instant at which the decision was made.
    """

    status: LivenessStatus
    reason_code: str
    observations: int
    window_span_s: float
    track_id: int
    decided_at: float

    def __post_init__(self) -> None:
        if not isinstance(self.status, LivenessStatus):
            raise LivenessInputError(
                "status must be a LivenessStatus, got "
                f"{type(self.status).__name__}"
            )
        if self.reason_code not in LIVENESS_REASON_CODES:
            raise LivenessInputError(
                f"unknown liveness reason code {self.reason_code!r}"
            )
        if not isinstance(self.observations, int) or self.observations < 0:
            raise LivenessInputError(
                "observations must be a non-negative int, got "
                f"{self.observations!r}"
            )
        if not math.isfinite(self.window_span_s) or self.window_span_s < 0:
            raise LivenessInputError(
                "window_span_s must be a finite non-negative number, got "
                f"{self.window_span_s!r}"
            )
        if not isinstance(self.track_id, int) or self.track_id < 1:
            raise LivenessInputError(
                f"track_id must be a positive int, got {self.track_id!r}"
            )
        if not math.isfinite(self.decided_at):
            raise LivenessInputError(
                f"decided_at must be finite, got {self.decided_at!r}"
            )


# ---------------------------------------------------------------------------
# Pure geometry helpers (no pixels, no I/O, fully testable)
# ---------------------------------------------------------------------------


def _box_centroid(box: tuple[int, int, int, int]) -> tuple[float, float]:
    """Centre of ``(x, y, w, h)`` in pixel coordinates."""
    x, y, w, h = box
    return (x + w / 2.0, y + h / 2.0)


def _distance(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Euclidean distance between two points."""
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _iou(a: tuple[int, int, int, int], b: tuple[int, int, int, int]) -> float:
    """Intersection over union of two axis-aligned boxes (0..1)."""
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    left = max(ax, bx)
    top = max(ay, by)
    right = min(ax + aw, bx + bw)
    bottom = min(ay + ah, by + bh)
    if right <= left or bottom <= top:
        return 0.0
    intersection = float((right - left) * (bottom - top))
    union = float(aw * ah + bw * bh) - intersection
    if union <= 0.0:
        return 0.0
    return intersection / union


def _eye_distance(landmarks: tuple[tuple[int, int], ...]) -> float:
    """Inter-ocular distance (landmark 0 = right eye, 1 = left eye)."""
    if len(landmarks) < 2:
        return 0.0
    return _distance(
        (float(landmarks[0][0]), float(landmarks[0][1])),
        (float(landmarks[1][0]), float(landmarks[1][1])),
    )


def _normalized_max_displacement(
    previous: LivenessObservation, current: LivenessObservation
) -> float:
    """Largest landmark/box-centroid movement, in units of face height.

    Normalizing by the current face height makes the measure independent of
    distance, face size and frame resolution (P7.2 §8.1). Landmark ordering is
    assumed stable across frames — the detector's canonical 5-point order — and
    that assumption is recorded as an open question (P7.2 §19, finding F7).
    """
    height = float(current.box[3]) if current.box is not None else 0.0
    scale = height if height > 0.0 else 1.0
    worst = 0.0
    if previous.box is not None and current.box is not None:
        worst = _distance(
            _box_centroid(previous.box), _box_centroid(current.box)
        )
    if (
        previous.landmarks is not None
        and current.landmarks is not None
        and len(previous.landmarks) == len(current.landmarks)
    ):
        for (px, py), (cx, cy) in zip(previous.landmarks, current.landmarks):
            worst = max(worst, math.hypot(cx - px, cy - py))
    return worst / scale


def _geometry_plausible(
    observation: LivenessObservation, slack: float
) -> bool:
    """Structural plausibility of one frame's geometry (the narrowed A1).

    Deliberately minimal and threshold-light: the 5 landmarks must lie within
    the bounding box expanded by ``slack`` of its own size, and the eye pair must
    not be degenerate. No texture, spectral, moiré or highlight analysis is
    performed — those heuristics were **excluded** by P7.2 §5.1 as unvalidatable
    in this repository — and no pose/ordering invariant beyond this is asserted,
    because such rules cannot be validated and can reject genuine faces.
    """
    box = observation.box
    landmarks = observation.landmarks
    if box is None or landmarks is None:
        return False
    if len(landmarks) != _LANDMARK_COUNT:
        return False
    x, y, w, h = box
    if w <= 0 or h <= 0:
        return False
    x_low = x - slack * w
    x_high = x + w + slack * w
    y_low = y - slack * h
    y_high = y + h + slack * h
    for px, py in landmarks:
        if not (x_low <= px <= x_high and y_low <= py <= y_high):
            return False
    return _eye_distance(landmarks) > 0.0


def _continuity_holds(
    previous: LivenessObservation,
    current: LivenessObservation,
    config: LivenessConfig,
) -> bool:
    """Whether ``current`` continues the same face track as ``previous``.

    Three geometric tests, each normalized so behaviour does not depend on
    distance or resolution: centroid displacement, box overlap, and
    inter-ocular distance drift (P7.2 §10.1).
    """
    if previous.box is None or current.box is None:
        return False
    height = float(current.box[3])
    scale = height if height > 0.0 else 1.0
    centroid_gap = (
        _distance(_box_centroid(previous.box), _box_centroid(current.box))
        / scale
    )
    if centroid_gap > config.track_centroid_ratio:
        return False
    if _iou(previous.box, current.box) < config.track_iou_floor:
        return False
    if (
        previous.landmarks is not None
        and current.landmarks is not None
        and len(previous.landmarks) == len(current.landmarks)
    ):
        drift = (
            abs(
                _eye_distance(current.landmarks)
                - _eye_distance(previous.landmarks)
            )
            / scale
        )
        if drift > config.track_scale_drift:
            return False
    return True


# ---------------------------------------------------------------------------
# Service
# ---------------------------------------------------------------------------


class LivenessService:
    """Accumulate per-frame geometric evidence and decide ``LIVE``/``SPOOF``/``UNKNOWN``.

    Construction performs no side effects (no camera, model, file, network,
    thread). State is one bounded window plus a handful of scalars, and
    instances share nothing — one instance observes one face track.

    Args:
        config: A :class:`src.config.LivenessConfig` with **explicitly supplied**
            values. There is no default and no project-wide instance because no
            threshold has an empirical value yet (P7.2 §15); supplying an
            unreviewed value is a caller decision, never a library default.
        monotonic_clock: Injectable finite, non-decreasing elapsed-seconds
            callable used for ``LIVE``/terminal TTL expiry only (default
            ``time.monotonic``). The contract is **enforced**, not assumed: a
            non-finite or backwards reading, and a reading that has not
            advanced since ``LIVE`` was issued, all fail closed instead of
            extending an authorization (AUD-08 / F-02).

    Raises:
        LivenessInputError: ``config`` is not a ``LivenessConfig`` or the clock
            is not callable.

    Design-level usage (the pipeline wires this itself)::

        service = LivenessService(config=approved_config)
        result = service.observe(observation)     # None while still collecting
        # ... a LIVE result alone never authorizes attendance; the gate must
        # also see a temporally VERIFIED identity from the same track:
        assert service.consume_live() is True      # single use
        assert service.consume_live() is False
    """

    def __init__(
        self,
        *,
        config: LivenessConfig,
        monotonic_clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if not isinstance(config, LivenessConfig):
            raise LivenessInputError(
                "config must be a LivenessConfig, got "
                f"{type(config).__name__}"
            )
        if not callable(monotonic_clock):
            raise LivenessInputError(
                "monotonic_clock must be a callable returning elapsed "
                f"seconds, got {type(monotonic_clock).__name__}"
            )
        self._config = config
        self._clock = monotonic_clock
        # Bounded evidence window: never unbounded history, never pixels.
        self._window: deque[LivenessObservation] = deque(
            maxlen=config.max_observations
        )
        self._state = LivenessState.IDLE
        self._track_id = 0
        self._first_at: float | None = None
        self._last_at: float | None = None
        self._max_displacement = 0.0
        #: First matched employee ID seen in the window (consistency reference);
        #: never stored after the window closes and never logged.
        self._identity_ref: str | None = None
        self._live_at: float | None = None
        #: Frame instant of the ``LIVE`` decision, used only to bound a ``LIVE``
        #: when the injected clock has stalled (AUD-08 / F-02).
        self._live_decided_at: float | None = None
        self._terminal_at: float | None = None
        #: Highest clock reading seen by :meth:`_expire`. Deliberately **not**
        #: cleared by ``_reset_internal``: it describes the clock, not the
        #: window, and a backwards step must stay detectable (AUD-08 / F-02).
        self._last_clock_read: float | None = None

    # ------------------------------------------------------------------
    # Public surface
    # ------------------------------------------------------------------

    def observe(
        self, observation: LivenessObservation
    ) -> LivenessResult | None:
        """Feed one frame's evidence and report a decision when one is due.

        Args:
            observation: This frame's :class:`LivenessObservation`. It must be
                built from the frame the caller actually processed; reporting a
                rejected frame is how a window is invalidated (the pipeline uses
                :meth:`record_rejected_frame` for that).

        Returns:
            ``None`` while the window is still collecting, or when no window was
            open and the frame carried no usable evidence. Otherwise a frozen
            :class:`LivenessResult`. A terminal result is reported once: the next
            observation discards it and starts a fresh window.

        Raises:
            LivenessInputError: the argument is not a ``LivenessObservation`` or
                its type-level contract is violated. Evidence-level problems
                (missing/invalid landmarks, lost face) are ``UNKNOWN`` results,
                never exceptions.
        """
        if not isinstance(observation, LivenessObservation):
            raise LivenessInputError(
                "observation must be a LivenessObservation, got "
                f"{type(observation).__name__}"
            )
        try:
            return self._observe(observation)
        except LivenessInputError:
            raise
        except Exception:  # noqa: BLE001 - fail closed, never fail open
            _logger.exception(
                "liveness observation failed internally; failing closed"
            )
            return self._terminate(
                LivenessStatus.UNKNOWN,
                REASON_INTERNAL_ERROR,
                observation.observed_at,
            )

    def record_rejected_frame(
        self,
        observed_at: float,
        *,
        face_count: int,
        reason: str,
    ) -> LivenessResult | None:
        """Report a frame the upstream gates rejected, invalidating the window.

        Convenience wrapper over :meth:`observe` for the two upstream rejection
        paths (face-count policy, quality gate), so a caller cannot accidentally
        describe a face-less frame with fabricated geometry. It maps the
        rejection onto the observation contract: ``face_count`` as given,
        ``quality_accepted=False``, no box, no landmarks.

        Args:
            observed_at: Monotonic frame-read instant.
            face_count: Detections in the frame.
            reason: One of :data:`REASON_FACE_LOST`,
                :data:`REASON_MULTIPLE_FACES`,
                :data:`REASON_QUALITY_REJECTED` or
                :data:`REASON_FACE_POLICY_REJECTED`; anything else raises.
                The caller states why **it** refused the frame, so a policy
                refusal is never reported as a quality rejection (AUD-06).

        Returns:
            ``None`` when no window was open (nothing to invalidate), otherwise
            the ``UNKNOWN`` result that closed the window.

        Raises:
            LivenessInputError: ``reason`` is not one of
                :data:`REJECTION_REASONS`.
        """
        if reason not in REJECTION_REASONS:
            raise LivenessInputError(
                "reason must be one of "
                f"{sorted(REJECTION_REASONS)}, got {reason!r}"
            )
        return self.observe(
            LivenessObservation(
                observed_at=observed_at,
                box=None,
                landmarks=None,
                face_count=face_count,
                quality_accepted=False,
                rejection_reason=reason,
            )
        )

    def consume_live(self) -> bool:
        """Consume the current ``LIVE`` authorization exactly once.

                Returns:
            ``True`` **only** when the service is in ``LIVE``, the result is
            still inside ``live_ttl_s``, and it had not been consumed before.
            Every other case resets the service and returns ``False`` (fail
            closed) — including a raising, non-finite or backwards clock.

        Consumption is what makes reuse impossible: the state is cleared before
        returning, so a second call cannot succeed, and no boolean flag exists
        anywhere that could bypass the gate.
        """
        try:
            self._expire()
        except Exception:  # noqa: BLE001 - a broken clock must not authorize
            _logger.exception(
                "liveness clock failed during consume; failing closed"
            )
            self._reset_internal()
            return False
        if self._state is not LivenessState.LIVE:
            self._reset_internal()
            return False
        self._reset_internal()
        return True

    def reset(self, reason: str = REASON_RESET) -> None:
        """Clear **all** accumulated evidence and return to ``IDLE``.

        Called when the tracked face disappears, the camera session changes, the
        identity changes, or a fresh window is wanted. Only this instance's state
        is affected; nothing is persisted, so a restart also starts from
        ``IDLE``. Silent by design (it is a transition, not a decision).
        """
        self._reset_internal()
        _logger.debug("liveness state reset (reason=%s)", reason)

    @property
    def state(self) -> LivenessState:
        """Current state of the accepted state machine (read-only)."""
        try:
            self._expire()
        except Exception:  # noqa: BLE001 - introspection must not raise
            return self._state
        return self._state

    @property
    def track_id(self) -> int:
        """Opaque counter of the current (or most recent) window.

        ``0`` before any window has opened. It is not an identity and is never
        persisted; it exists so a result can be checked against the window it
        came from.
        """
        return self._track_id

    @property
    def observations(self) -> int:
        """Valid observations currently retained in the window."""
        return len(self._window)

    # ------------------------------------------------------------------
    # Evidence evaluation (P7.2 §9.5)
    # ------------------------------------------------------------------

    def _observe(
        self, observation: LivenessObservation
    ) -> LivenessResult | None:
        now = float(observation.observed_at)
        self._expire(observed_at=now)

        # -- upstream rejections ----------------------------------------
        usable = (
            observation.face_count == 1
            and observation.quality_accepted
            and observation.landmarks is not None
            and observation.box is not None
        )
        if not usable:
            if self._state is LivenessState.IDLE:
                # No window existed, so nothing can be invalidated and no
                # decision is due: report "no decision" rather than fabricate a
                # terminal result for a window that never opened.
                return None
            if observation.rejection_reason is not None:
                # The caller stated which gate refused the frame. That reason is
                # authoritative: inferring it from ``face_count`` would report a
                # face-count-policy refusal as ``quality_rejected`` (AUD-06).
                return self._terminate(
                    LivenessStatus.UNKNOWN, observation.rejection_reason, now
                )
            if observation.face_count != 1:
                return self._terminate(
                    LivenessStatus.UNKNOWN,
                    REASON_MULTIPLE_FACES
                    if observation.face_count > 1
                    else REASON_FACE_LOST,
                    now,
                )
            if not observation.quality_accepted:
                return self._terminate(
                    LivenessStatus.UNKNOWN, REASON_QUALITY_REJECTED, now
                )
            if observation.landmarks is None:
                return self._terminate(
                    LivenessStatus.UNKNOWN, REASON_LANDMARKS_MISSING, now
                )
            return self._terminate(
                LivenessStatus.UNKNOWN, REASON_LANDMARKS_INVALID, now
            )

        # -- evidence integrity -----------------------------------------
        landmarks = observation.landmarks
        if landmarks is None:  # pragma: no cover - excluded by ``usable``
            return self._terminate(
                LivenessStatus.UNKNOWN, REASON_LANDMARKS_MISSING, now
            )
        if len(landmarks) != _LANDMARK_COUNT:
            return self._terminate(
                LivenessStatus.UNKNOWN, REASON_LANDMARKS_INVALID, now
            )
        if not _geometry_plausible(
            observation, self._config.landmark_box_slack
        ):
            return self._terminate(
                LivenessStatus.UNKNOWN, REASON_LANDMARKS_INVALID, now
            )

        # -- window lifecycle -------------------------------------------
        if self._state is LivenessState.LIVE:
            # An unconsumed LIVE window can never be extended by more frames
            # (P7.2 §9.2); a fresh window needs consumption or reset.
            return self._terminate(
                LivenessStatus.UNKNOWN, REASON_RESET, now
            )
        if self._state in (LivenessState.SPOOF, LivenessState.UNKNOWN):
            # A terminal answer was already reported; discard it rather than
            # deadlock the caller and open a new window with this frame.
            self._reset_internal()

        if self._state is LivenessState.IDLE:
            self._track_id += 1
            self._first_at = now
            self._last_at = now
            self._max_displacement = 0.0
            self._window.clear()
            self._window.append(observation)
            self._identity_ref = observation.recognition_matched_id
            self._state = LivenessState.COLLECTING
            _logger.debug(
                "liveness window opened (track_id=%d)", self._track_id
            )
            return None

        # -- sequence continuity (state is COLLECTING) -------------------
        if self._last_at is None or self._first_at is None:  # pragma: no cover
            self._reset_internal()
            return self._terminate(
                LivenessStatus.UNKNOWN, REASON_INTERNAL_ERROR, now
            )
        if now < self._last_at:
            return self._terminate(
                LivenessStatus.UNKNOWN, REASON_TIMESTAMP_REGRESSION, now
            )
        gap = now - self._last_at
        if gap > self._config.max_frame_gap_s:
            return self._terminate(
                LivenessStatus.UNKNOWN, REASON_FRAME_GAP_EXCEEDED, now
            )
        if gap < self._config.min_observation_interval_s:
            # A burst: dropped entirely — no evidence and no timing credit, so
            # repeated frames cannot inflate the observation count.
            return None

        previous = self._window[-1]
        if not _continuity_holds(previous, observation, self._config):
            return self._terminate(
                LivenessStatus.UNKNOWN, REASON_TRACK_BROKEN, now
            )
        identity_refusal = self._identity_refusal(observation)
        if identity_refusal is not None:
            return self._terminate(
                LivenessStatus.UNKNOWN, identity_refusal, now
            )

        # -- accumulate ---------------------------------------------------
        self._window.append(observation)
        self._last_at = now
        if (
            self._identity_ref is None
            and observation.recognition_matched_id is not None
        ):
            self._identity_ref = observation.recognition_matched_id
        self._max_displacement = max(
            self._max_displacement,
            _normalized_max_displacement(previous, observation),
        )

        span = self._last_at - self._first_at
        if span > self._config.max_window_s:
            return self._terminate(
                LivenessStatus.UNKNOWN, REASON_WINDOW_TIMEOUT, now
            )
        if self._max_displacement > self._config.max_motion_ratio:
            return self._terminate(
                LivenessStatus.UNKNOWN, REASON_EXCESSIVE_MOTION, now
            )

        count = len(self._window)
        if (
            count < self._config.min_observations
            or span < self._config.min_window_s
        ):
            return None
        if span <= 0.0 or (
            (count - 1) / span < self._config.min_observation_rate_hz
        ):
            return self._terminate(
                LivenessStatus.UNKNOWN, REASON_OBSERVATION_RATE_LOW, now
            )
        if self._max_displacement < self._config.static_ratio_floor:
            return self._terminate(
                LivenessStatus.SPOOF, REASON_STATIC_SEQUENCE, now
            )

        try:
            live_at = float(self._clock())
        except Exception:  # noqa: BLE001 - a broken clock must never yield LIVE
            _logger.exception(
                "liveness clock failed at decision time; failing closed"
            )
            return self._terminate(
                LivenessStatus.UNKNOWN, REASON_INTERNAL_ERROR, now
            )

        self._state = LivenessState.LIVE
        self._live_at = live_at
        self._live_decided_at = now
        _logger.debug(
            "liveness window complete: status=live observations=%d span=%.1f",
            count,
            span,
        )
        return LivenessResult(
            status=LivenessStatus.LIVE,
            reason_code=REASON_VARIATION_OBSERVED,
            observations=count,
            window_span_s=span,
            track_id=self._track_id,
            decided_at=now,
        )

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _identity_refusal(
        self, current: LivenessObservation
    ) -> str | None:
        """Return a refusal reason when identity consistency is violated.

        Applied only when the caller supplies identity at all; with no identity
        supplied this rule is inert and the orchestrator owns consistency
        (P7.2 §10.3, §12.2). A ``MATCHED`` status without an ID is a contract
        breach and is refused rather than counted as evidence.
        """
        if current.recognition_status is None:
            return None
        if current.recognition_status != MATCHED_STATUS:
            return REASON_IDENTITY_AMBIGUOUS
        if current.recognition_matched_id is None:
            return REASON_IDENTITY_AMBIGUOUS
        if (
            self._identity_ref is not None
            and current.recognition_matched_id != self._identity_ref
        ):
            return REASON_IDENTITY_CHANGED
        return None

    def _terminate(
        self, status: LivenessStatus, reason: str, decided_at: float
    ) -> LivenessResult:
        """Close the window with a terminal result (never fails open)."""
        self._state = LivenessState(status.value)
        self._terminal_at = self._clock_now(fallback=decided_at)
        count = len(self._window)
        if self._first_at is None or self._last_at is None:
            span = 0.0
        else:
            span = max(0.0, self._last_at - self._first_at)
        _logger.debug(
            "liveness window closed: status=%s reason=%s observations=%d "
            "span=%.1f",
            status.value,
            reason,
            count,
            span,
        )
        return LivenessResult(
            status=status,
            reason_code=reason,
            observations=count,
            window_span_s=span,
            track_id=max(self._track_id, 1),
            decided_at=decided_at,
        )

    def _clock_now(self, *, fallback: float) -> float:
        """Read the injected clock, falling back when it misbehaves."""
        try:
            return float(self._clock())
        except Exception:  # noqa: BLE001 - a clock failure must not authorize
            return fallback

    def _expire(self, *, observed_at: float | None = None) -> None:
        """Apply TTL expiry to ``LIVE`` and terminal states.

        The injected clock is required to be **finite and non-decreasing**, and
        the service enforces that instead of assuming it (AUD-08 / F-02):

        * a non-finite reading (``nan``/``inf``) clears the state, because it
          cannot bound an elapsed interval;
        * a reading below the previous one clears the state, so a backwards
          clock can never keep an authorization alive;
        * when the clock has not advanced at all since ``LIVE`` was issued, the
          caller's own frame timeline (``observed_at``) bounds freshness, so a
          stalled clock cannot extend a ``LIVE`` indefinitely.

        A clock that **raises** propagates to the caller, which fails closed.

        Args:
            observed_at: The frame's monotonic instant when this call comes
                from :meth:`_observe`; ``None`` for pure clock reads
                (:attr:`state`, :meth:`consume_live`).
        """
        now = float(self._clock())
        if not math.isfinite(now):
            # nan/inf cannot express an elapsed interval: fail closed.
            self._reset_internal()
            return
        previous = self._last_clock_read
        if previous is not None and now < previous:
            # A backwards clock must never preserve an authorization.
            _logger.debug(
                "liveness clock moved backwards; failing closed"
            )
            self._reset_internal()
            return
        self._last_clock_read = now

        if self._state is LivenessState.LIVE:
            if self._live_at is None:
                self._reset_internal()
                return
            if now - self._live_at > self._config.live_ttl_s:
                self._reset_internal()
                return
            if (
                observed_at is not None
                and self._live_decided_at is not None
                and now == self._live_at
                and float(observed_at) - self._live_decided_at
                > self._config.live_ttl_s
            ):
                # The clock has not advanced since issuance, so it cannot bound
                # freshness; the frame timeline does, and it has expired.
                _logger.debug(
                    "liveness live expired on a stalled clock; failing closed"
                )
                self._reset_internal()
            return
        if self._state in (LivenessState.SPOOF, LivenessState.UNKNOWN):
            if self._terminal_at is None:
                self._reset_internal()
                return
            if (
                float(self._clock()) - self._terminal_at
                > self._config.terminal_ttl_s
            ):
                self._reset_internal()

    def _reset_internal(self) -> None:
        """Clear every piece of accumulated evidence (no partial credit)."""
        self._state = LivenessState.IDLE
        self._window.clear()
        self._first_at = None
        self._last_at = None
        self._max_displacement = 0.0
        self._identity_ref = None
        self._live_at = None
        self._live_decided_at = None
        self._terminal_at = None
