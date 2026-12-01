"""Phase 1 integration demo for the AI-Powered Visual Attendance System
(Phase 1 — Step 15).

A minimal, explicit orchestrator that wires the existing Phase 1
components into the intended pipeline

    capture → detect → quality → embed → recognize → temporally verify
    → unknown-face handling → attendance event

**orchestrating only**: every decision is delegated to the approved
component services (Steps 04–13) with their unchanged thresholds and
contracts. This module adds **no** recognition math, **no** quality
metrics, **no** temporal policy, **no** new thresholds — composing
existing services is its whole job. Inventive shortcuts (durable
storage, trackers, liveness, DB) are Phase 2 work, out of scope.

Two explicitly separated execution modes
----------------------------------------

:meth:`run_smoke` — deterministic demo
    No device and no real model inference: a scripted frame source and
    a scriptable component double are injected at the module
    boundaries; the *actual* attendance engine, temporal verifier,
    unknown-face handler, event schema, and pipeline orchestration are
    real. Temporary directories and fake clocks keep it side-effect
    free for real ``data/``. This mode is what ``--smoke`` runs and
    what the automated tests exercise.

:meth:`run_live` — opt-in live pipeline
    Uses the real :class:`~src.camera.CameraService`, the real loaded
    YuNet detector and the real quality assessor, and runs until the
    window is closed / cancelled. Attendance authorization still
    requires the **real, full chain**: a real ``MATCHED`` recognition
    (which needs the operator-supplied ``models/sface.onnx`` embedder)
    plus real temporal verification. When a prerequisite is missing
    the mode reports it explicitly:

    * ``yunet.onnx`` missing → nothing can be demoed; abort.
    * ``sface.onnx`` missing → **partial live demo**: capture,
      detection, and quality run for real; the embedding/recognition/
      attendance stages are reported as blocked — and
      **no attendance event is ever generated**, because identity
      authorization is impossible without the model. Nothing is
      downloaded or enrolled automatically.

Data-safety summary (both modes)
--------------------------------

* Smoke mode writes **nothing** to the repository's real ``data/``:
  enrollment manifests, sample PNGs, and embeddings live under a
  caller-supplied temporary directory (in tests, ``tmp_path``).
* Live mode performs **no enrollment** and no recognition without
  models; it reads frames and (with the embedder installed) could look
  up stored embeddings through the *existing* read-only storage
  contracts — but it never enrolls, never writes embeddings, never
  persists unknown-face observations, and never fabricates events.
* Events exist solely as the in-memory :class:`~src.attendance.
  AttendanceEvent` values the real engine returns; Steps 15 does not
  add a persistence layer (Phase 2 owns durable storage).

Known limitations, carried honestly
-----------------------------------

* No face tracker: window translation can split one physical person
  across sessions (documented Phase 2 tracker work); smoke mode uses
  single-session logic so it does not hit this.
* Duplicate suppression is engine-instance lifetime only (Step 13's
  documented restart limitation).
* Smoke mode's synthetic frame is **not** evidence of real-world
  recognition accuracy (Steps 08/10 honesty carried forward).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Protocol, Sequence

import numpy as np

from src.config import AppSettings, LivenessConfig
from src.eligibility import EligibilityUnavailable
from src.face_detection import FaceDetection, FaceDetector
from src.liveness import (
    LivenessObservation,
    LivenessResult,
    LivenessService,
    LivenessStatus,
    REASON_FACE_LOST,
    REASON_FACE_POLICY_REJECTED,
    REASON_MULTIPLE_FACES,
    REASON_QUALITY_REJECTED,
)
from src.quality import (
    FaceQuality,
    FaceQualityAssessor,
    FaceQualityDecision,
    FaceQualityReason,
)
from src.logging_setup import get_logger

if TYPE_CHECKING:  # real heavyweights imported lazily inside functions
    from src.camera import CameraService
    from src.face_recognition import RecognitionResult

__all__ = [
    "IntegrationDemoError",
    "IntegrationInputError",
    "DemoStageOutcome",
    "SmokeStage",
    "SmokeRunResult",
    "FrameSource",
    "FaceCropsSource",
    "StaticCameraStub",
    "ScriptedDetector",
    "StubEmbedder",
    "OpenCvWindowStub",
    "DemoHeadlessEnvironmentError",
    "LiveModeConfig",
    "run_smoke",
    "run_live",
    "live_prerequisites",
]

_logger = get_logger(__name__)

#: Exact employee ID used by the smoke fixture (leading-zero preserved,
#: per the Phase 1 identity contract). The manifest/embedding fixture
#: lives only in the caller's temporary directory.
SMOKE_EMPLOYEE_ID: str = "007"
SMOKE_EMPLOYEE_NAME: str = "Smoke Demo Employee"

#: Deterministic query vector shared by the fake fixtures and the
#: stub embedder (an orthonormal-ish synthetic basis).
_SMOKE_QUERY: np.ndarray = np.array(
    [1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], dtype=np.float32
)


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------


class IntegrationDemoError(Exception):
    """Base class for integration-demo errors."""


class IntegrationInputError(IntegrationDemoError, ValueError):
    """Raised for invalid demo arguments (directories, flags, fakes)."""


# ---------------------------------------------------------------------------
# Smoke pipeline result
# ---------------------------------------------------------------------------


class SmokeStage(Enum):
    """Pipeline checkpoints exercised by one smoke run."""

    CAPTURE = "capture"
    DETECT = "detect"
    QUALITY = "quality"
    EMBED = "embed"
    RECOGNIZE = "recognize"
    TEMPORAL = "temporal"
    UNKNOWN_FACE = "unknown_face"
    ATTENDANCE = "attendance"


@dataclass(frozen=True)
class DemoStageOutcome:
    """One pipeline checkpoint's measured outcome (bounded, inspectable).

    Attributes:
        stage: Which checkpoint produced this outcome.
        frame_index: 1-based index into the source frame sequence the
            outcome came from (the interrupted-verification checkpoint
            carries the index of the first verified frame's *successor*).
        detail: Short, bounded, human-readable description — never a
            frame, crop, embedding, or full embedding vector; a
            similarity value appears only for the recognition
            checkpoint's demonstrated matched score.
    """

    stage: SmokeStage
    frame_index: int
    detail: str


@dataclass(frozen=True)
class SmokeRunResult:
    """Complete outcome of one :meth:`run_smoke` execution.

    Attributes:
        event_employee_id: Exact verified employee ID of the created
            check-in event (``"007"`` — identity preserved verbatim);
            ``None`` when the run produced no event (e.g. every frame
            was quality-rejected — never an error in itself).
        event_created: Whether a real attendance event was created by
            the real engine during this run. ``True`` only when an
            actual :class:`~src.attendance.AttendanceEvent` was
            returned by :meth:`AttendanceEngine.update` — the module
            never fabricates one to make a scenario look successful.
        event_occurred_at_iso: UTC ISO-8601 timestamp of the accepted
            event (``None`` when ``event_created`` is ``False``).
        flow_event: The one :class:`src.attendance.AttendanceEvent`
            the flow scenario produced (in-memory; never written to
            disk anywhere by this module); ``None`` when no event.
        suppressions: How many repeat verified frames were suppressed
            by the engine's cooldown (demonstrating Step 13's
            duplicate policy).
        durable_outcomes: P2-5 opt-in durable composition: the exact
            persistence-status values (``"persisted"``,
            ``"persistence_rejected"``, ``"persistence_unconfirmed"``,
            ``"no_event"``) observed for every frame the durable
            service processed, in frame order; empty in default
            (flag-off) runs.
        durable_recovered_anchors: P2-5 opt-in: how many cooldown
            anchors the recovery replayed from the journal before any
            event was processed; ``0`` in flag-off runs.
        outcomes: Per-checkpoint outcomes in pipeline order.
    """

    event_employee_id: str | None
    event_created: bool
    event_occurred_at_iso: str | None
    flow_event: object | None
    suppressions: int
    outcomes: tuple[DemoStageOutcome, ...]
    durable_outcomes: tuple[str, ...] = ()
    durable_recovered_anchors: int = 0


# ---------------------------------------------------------------------------
# Injectable boundaries
# ---------------------------------------------------------------------------


class FrameSource(Protocol):
    """Minimal protocol the smoke pipeline reads frames from."""

    def read_frame(self) -> tuple[bool, np.ndarray | None]: ...


class FaceCropsSource(Protocol):
    """Minimal embedding-source protocol for smoke fakes.

    Only ``embed()`` matters; the real contract lives in Step 08
    (BGR uint8 ``(H, W, 3)`` crop → validated vector). The smoke
    pipeline injects a :class:`StubEmbedder` here.
    """

    def embed(self, face_crop: np.ndarray) -> object: ...


class StaticCameraStub:
    """Scriptable frame source (always returns the caller's array)."""

    def __init__(self, frame: np.ndarray) -> None:
        self._frame = frame

    def read_frame(self) -> tuple[bool, np.ndarray | None]:
        return (True, self._frame)


class ScriptedDetector:
    """Scriptable :meth:`FaceDetector.detect` replacement for flat frames."""

    def __init__(self, boxes: list[FaceDetection]) -> None:
        self._boxes = boxes

    def detect(self, frame: np.ndarray) -> list[FaceDetection]:
        return list(self._boxes)


class StubEmbedder:
    """Scriptable embedder double returning the configured fixed vector

    (mirrors what the real ``FaceEmbedder`` returns modulo the real
    model being available — the smoke pipeline's Step 08 boundary).
    """

    def __init__(self, vector: np.ndarray) -> None:
        self._vector = vector.copy()

    def embed(self, face_crop: np.ndarray) -> object:
        from src.face_embedding import FaceEmbedding, VectorDtype

        vec = self._vector.copy()
        vec.setflags(write=False)
        return FaceEmbedding(
            vector=vec,
            dimension=vec.size,
            norm=float(np.linalg.norm(vec)),
            dtype=VectorDtype.FLOAT32,
        )


class OpenCvWindowStub:
    """Scriptable window double for headless smoke runs.

    Always ``is_open=False`` (closes immediately); the live loop's
    injected-window path exercises the real OpenCV window semantics
    without requiring a GUI toolkit on the test machine.
    """

    def __init__(self, name: str) -> None:
        self._name = name

    @property
    def is_open(self) -> bool:
        return False


class DemoHeadlessEnvironmentError(IntegrationDemoError, RuntimeError):
    """Raised when the live demo cannot run because neither a display
    nor the OpenCV highgui window facilities are available. Suggested
    remedy: run the ``--smoke`` mode instead (fully headless-safe)."""


class LiveModeConfig:
    """Explicit, replica-correct live-demo configuration.

    Attributes mirror the real Phase 1 services' configuration surfaces
    (frame size, detector confidence) without bypassing them — the
    live loop validates and passes them through to the real components.
    """

    def __init__(
        self,
        *,
        camera_index: int = 0,
        frame_width: int = 1280,
        frame_height: int = 720,
        open_window: bool = True,
        report_quality_metrics: bool = False,
        durable: bool = False,
    ) -> None:
        self.camera_index = camera_index
        self.frame_width = frame_width
        self.frame_height = frame_height
        self.open_window = open_window
        # Opt-in console-only diagnostic (default: untouched behavior):
        # when True, frames rejected specifically for blur also report
        # the already-measured sharpness value and the configured
        # threshold — numbers only, nothing saved. Disabled by default.
        self.report_quality_metrics = report_quality_metrics
        # Phase 2 P2-5 opt-in durable attendance journal (default: off,
        # exact pre-P2-5 behavior): when True, the live run composes its
        # real attendance engine with the P2-1 durable event store via
        # the P2-2 ``DurableAttendanceService`` and replays P2-3 cooldown
        # recovery *before* the camera is opened or any frame is
        # processed. Journal-load or recovery errors fail closed before
        # any acquisition; no thresholds or business rules change.
        self.durable = durable


# ---------------------------------------------------------------------------
# Smoke pipeline
# ---------------------------------------------------------------------------


def run_smoke(
    *,
    settings: AppSettings,
    frame: np.ndarray | None = None,
    detector: object | None = None,
    embedder: FaceCropsSource | None = None,
    frame_source: FrameSource | None = None,
    monotonic: Callable[[], float] | None = None,
    durable: bool = False,
    wall_clock: Callable[[], datetime] | None = None,
) -> SmokeRunResult:
    """Run one deterministic, side-effect-free smoke-demo pipeline pass.

    Composes the existing real Step 09/10/11/12/13 services (with
    unchanged thresholds) around **stubbed** detection/quality
    fakes, so the pipeline's behavioral wiring — quality gating →
    eligible-recognition → temporal streak → unknown-face episode →
    attendance event — is exercised end to end without a device:
    exactly five frames flow, enough to demonstrate one verified
    streak plus a repeat frame that the engine must suppress.

    The enrollment side is intentionally *synthetic but real-shaped*:
    the fixture writes exactly the Step 07 manifest/storage records the
    test helpers use (so eligibility per Step 10's authority is real),
    into the caller-supplied **temporary** settings — never the
    repository's live ``data/`` directory. Embedding values are plain
    synthetic vectors; **nothing here measures real-model accuracy.**

    Args:
        settings: Isolated ``AppSettings`` with temporary paths (the
            fixture record files are written relative to them).
        frame: Synthetic frame source as a pre-validated grayscale BGR
            array (``None`` → a deterministic synthetic frame).
        detector: Detection-backend replacement (default: a
            :class:`ScriptedDetector` with one centered face);
            ``None`` short-circuits the whole run — an empty frame
            must still produce one *unknown* pipeline outcome with no
            event, never a crash or a fabricated candidate.
        embedder: Embedding-source replacement (default: a
            :class:`StubEmbedder` with the synthetic query vector).
        frame_source: Optional pre-built frame source (default: a
            fresh :class:`StaticCameraStub` over ``frame``).
        monotonic: Injectable monotonic-seconds callable for the
            temporal-verifier's deterministic clock (default:
            ``time.monotonic``).
        durable: Phase 2 P2-5 opt-in durable composition (default
            ``False`` — exact pre-P2-5 behavior, no journal is loaded
            or written). When ``True``, the real engine is composed
            with the P2-1 ``AttendanceEventStore`` via the P2-2
            ``DurableAttendanceService``, and ``recover_cooldown_anchors``
            replays previously journaled cooldown anchors from the
            ``settings``-scoped journal **before** any frame is
            processed. Engine events are appended exactly when the
            engine creates them (per-record fsync); the documented
            four outcome states are reported verbatim, uncertainty is
            never retried, and default-mode output is unchanged apart
            from the added durable detail segments.
        wall_clock: Injectable timezone-aware UTC wall clock shared by
            the engine's event timestamps and the durable recovery's
            age computation (default ``datetime.now(UTC)``); validate
            inputs exactly as the engine's ``clock_wall`` contract.

    Returns:
        :class:`SmokeRunResult` with the real accepted event, the
        measured suppression count, per-stage outcomes — exactly
        one checkpoint per :class:`SmokeStage`.

    Raises:
        IntegrationInputError: invalid injection (mismatched
            detector/frame shapes or unset settings paths).
    """
    from src.attendance import (
        AttendanceConfig,
        AttendanceDecisionStatus,
        AttendanceEngine,
    )
    from src.temporal_verification import (
        TemporalVerificationConfig,
        TemporalVerifier,
    )
    from src.unknown_face_handler import UnknownFaceConfig, UnknownFaceHandler
    from src.face_recognition import (
        FaceRecognitionService,
        RecognitionConfig,
        RecognitionStatus,
    )
    from src.embedding_storage import EmbeddingStorageService

    if settings is None:
        raise IntegrationInputError("settings must not be None")

    # -- Defaults first, then validation (never validate against None
    #    values that are about to be replaced by defaults) -------------------
    if monotonic is None:
        import time as _time

        monotonic = _time.monotonic
    if frame is not None and not isinstance(frame, np.ndarray):
        raise IntegrationInputError(
            "frame must be a numpy array when provided, got "
            f"{type(frame).__name__}"
        )

    # -- Real components (unchanged contracts; stub injected embedder) ------
    effective_embedder = (
        embedder if embedder is not None else StubEmbedder(_SMOKE_QUERY)
    )
    storage_service = EmbeddingStorageService(settings=settings)
    recognizer = FaceRecognitionService(
        embedder=effective_embedder,
        storage=storage_service,
        config=RecognitionConfig(min_similarity=0.4, min_margin=None),
        settings=settings,
        # Demo authority double (fixture employees only). The smoke mode is
        # hardware- and database-free by contract; it must not be mistaken
        # for a live authority, which is why live mode refuses to start
        # without a real one (D-P7410-08).
        active_status_lookup=_smoke_active_status,
    )
    verifier = TemporalVerifier(
        config=TemporalVerificationConfig(min_consistent_frames=3, window_frames=5),
    )
    unknown_handler = UnknownFaceHandler(
        config=UnknownFaceConfig(), clock=monotonic
    )
    wall = wall_clock if wall_clock is not None else (lambda: datetime.now(UTC))
    durable_store = None
    durable_service = None
    recovered_anchors = 0
    if durable:
        from src.attendance_persistence import DurableAttendanceService
        from src.attendance_recovery import (
            make_journal_open_session_lookup,
            recover_attendance_startup_state,
        )
        from src.attendance_store import AttendanceEventStore

        durable_store = AttendanceEventStore(settings=settings)
        # P2-6 S4: the durable engine's checkout adjudication hook is
        # the journal-backed open-session lookup (fresh validated load
        # per query, never a cached snapshot; errors propagate).
        attendance = AttendanceEngine(
            config=AttendanceConfig(),
            monotonic_clock=monotonic,
            clock_wall=wall,
            active_status=_smoke_active_status,
            open_session_lookup=make_journal_open_session_lookup(
                durable_store
            ),
        )
        # P2-5 composition: the P2-1 journal is scoped to the smoke
        # run's isolated settings. Recovery (P2-3 + P2-6, one validated
        # snapshot) replays persisted cooldown and session state BEFORE
        # any frame is processed; any journal-load or recovery error
        # propagates (typing errors included) so durable mode stops
        # before processing events and never silently degrades to
        # non-durable processing.
        startup_report = recover_attendance_startup_state(
            attendance, durable_store, wall_now=wall()
        )
        durable_service = DurableAttendanceService(attendance, durable_store)
        recovered_anchors = (
            len(startup_report.cooldown.anchors_restored)
        )
    else:
        # Flag-off: exact pre-P2-5 engine construction (wall clock
        # untouched, no journal loaded or written anywhere).
        attendance = AttendanceEngine(
            config=AttendanceConfig(),
            monotonic_clock=monotonic,
            active_status=_smoke_active_status,
        )

    # -- Fixture (manifests only; no embedding files are touched beyond
    #    Engines' input requirements — this is the manifest-existence
    #    authority the Step 10 recognizer votes on) --------------------------
    _write_smoke_manifest(settings, SMOKE_EMPLOYEE_ID, SMOKE_EMPLOYEE_NAME)

    if frame is None:
        frame = _synthetic_frame()

    source = frame_source or StaticCameraStub(frame)
    scripted = detector or ScriptedDetector([_demo_detection(frame.shape)])
    outcomes: list[DemoStageOutcome] = []
    created_event = None
    suppressed_frames = 0

    durable_outcome_statuses: list[str] = []
    for i in (1, 2, 3, 4, 5):
        # -- Step 04 — capture -----------------------------------------
        ok, captured = source.read_frame()
        if not ok or captured is None:
            raise IntegrationInputError(
                "frame source stopped producing frames before the "
                "pipeline finished; the smoke demo requires five "
                "consecutive readable frames"
            )
        if i == 1:
            outcomes.append(
                DemoStageOutcome(
                    stage=SmokeStage.CAPTURE,
                    frame_index=i,
                    detail=f"captured {captured.shape[0]}x{captured.shape[1]} BGR frame",
                )
            )

        # -- Step 05 — detect ------------------------------------------
        detections = list(scripted.detect(captured))
        face_count_policy: str
        if len(detections) == 0:
            face_count_policy = "no face in frame"
        elif len(detections) == 1:
            face_count_policy = "exactly one face (accept)"
        else:
            face_count_policy = f"{len(detections)} faces (policy: single-face)"

        # -- Step 06 — quality (real assessor, unchanged thresholds) ----
        assessor = FaceQualityAssessor()  # real assessor, real config
        frame_policy = assessor.assess_frame_faces(detections)
        if frame_policy is not None or not detections:
            # Frame-level rejection: no per-face assessment happens. The
            # downstream stages still receive the real conservative
            # "no candidates" evidence from this frame's outcome.
            quality_outcome = DemoStageOutcome(
                stage=SmokeStage.QUALITY,
                frame_index=i,
                detail=(
                    f"frame-level rejection ({face_count_policy}); "
                    "no embedding attempted"
                ),
            )
            choice = "reject_frame"
        else:
            detection = detections[0]
            quality = assessor.assess_face(captured, detection)
            if quality.decision is not FaceQualityDecision.ACCEPT:
                quality_outcome = DemoStageOutcome(
                    stage=SmokeStage.QUALITY,
                    frame_index=i,
                    detail=(
                        "face rejected (quality: "
                        f"{quality.reason.value if quality.reason else 'policy'})"
                    ),
                )
                choice = "reject_face"
            else:
                quality_outcome = DemoStageOutcome(
                    stage=SmokeStage.QUALITY,
                    frame_index=i,
                    detail="face accepted (all quality checks pass)",
                )
                choice = "accept"

        if choice != "accept":
            # Non-accepted frames contribute exactly their honest
            # evidence downstream: no recognition was possible, so the
            # pipeline reports NO_CANDIDATES (real Step 10 CONTRACT
            # semantics — no identity, no streak progress).
            verification = verifier.update(_no_candidates_result())
            unknown_outcome = unknown_handler.observe_temporal(verification)
            if durable_service is not None:
                durable_outcome = durable_service.process(verification)
                durable_outcome_statuses.append(durable_outcome.status.value)
            else:
                attendance.update(verification)
            if i == 1:
                outcomes.append(
                    DemoStageOutcome(
                        stage=SmokeStage.DETECT,
                        frame_index=i,
                        detail=face_count_policy,
                    )
                )
            outcomes.append(quality_outcome)
            outcomes.append(flush_unknown(unknown_outcome, i))
            outcomes.append(
                DemoStageOutcome(
                    stage=SmokeStage.ATTENDANCE,
                    frame_index=i,
                    detail=(
                        "no event: quality/face-count rejected the frame"
                        + (
                            f"; durable: {durable_outcome.status.value}"
                            if durable_service is not None
                            else ""
                        )
                    ),
                )
            )
            continue

        if i == 1:
            outcomes.append(
                DemoStageOutcome(
                    stage=SmokeStage.DETECT,
                    frame_index=i,
                    detail=face_count_policy,
                )
            )
        outcomes.append(quality_outcome)

        # -- Step 08 — embedding via the injected stub ------------------
        crop = _safe_crop(captured, quality.box)
        embedding_result = recognizer_embed(effective_embedder, crop)
        if embedding_result is None:
            raise IntegrationDemoError(
                "smoke embedding boundary failed: the stub embedder is "
                "injected and must always produce a validated vector; a "
                "None here indicates a broken injection, never a real "
                "model absence (live mode reports that separately)"
            )
        if i == 2:
            outcomes.append(
                DemoStageOutcome(
                    stage=SmokeStage.EMBED,
                    frame_index=i,
                    detail="stub embedding vector produced (synthetic)",
                )
            )

        # -- Step 10 — recognition (real service, real thresholds) ------
        recognition = recognizer.recognize(crop)
        detail = (
            f"{recognition.status.value}"
            f" (score={recognition.best_score:.3f})"
            if recognition.status is RecognitionStatus.MATCHED
            else f"{recognition.status.value}"
        )

        # -- Step 11 — temporal (real verifier, unchanged policy) -------
        verification = verifier.update(recognition)

        # -- Step 12 — unknown-face handling (real handler) -------------
        unknown_outcome = unknown_handler.observe_temporal(verification)

        # -- Step 13 — attendance (real engine, full trust boundary) ----
        if durable_service is not None:
            durable_outcome = durable_service.process(verification)
            decision = durable_outcome.decision
            durable_outcome_statuses.append(durable_outcome.status.value)
        else:
            decision = attendance.update(verification)
        event = decision.event
        if decision.status is AttendanceDecisionStatus.SUPPRESSED:
            suppressed_frames += 1

        if i == 3:
            # Frame three completes Step 11's VERIFIED threshold (the
            # third consecutive same-ID MATCHED frame).
            outcomes.append(
                DemoStageOutcome(
                    stage=SmokeStage.RECOGNIZE,
                    frame_index=i,
                    detail=f"consistent MATCHED across the streak ({detail})",
                )
            )
            outcomes.append(
                DemoStageOutcome(
                    stage=SmokeStage.TEMPORAL,
                    frame_index=i,
                    detail=(
                        f"temporal status {verification.status.value} "
                        f"(streak={verification.streak_frames})"
                    ),
                )
            )
        outcomes.append(flush_unknown(unknown_outcome, i))
        outcomes.append(
            DemoStageOutcome(
                stage=SmokeStage.ATTENDANCE,
                frame_index=i,
                detail=(
                    f"attendance decision {decision.status.value}"
                    + (f" (event_id={event.event_id})" if event else "")
                    + (
                        f"; durable: {durable_outcome.status.value}"
                        if durable_service is not None
                        else ""
                    )
                ),
            )
        )
        if event is not None and created_event is None:
            created_event = event

    if created_event is not None:
        return SmokeRunResult(
            event_employee_id=created_event.employee_id,
            event_created=True,
            event_occurred_at_iso=created_event.occurred_at.isoformat(),
            flow_event=created_event,
            suppressions=suppressed_frames,
            outcomes=tuple(outcomes),
            durable_outcomes=tuple(durable_outcome_statuses),
            durable_recovered_anchors=recovered_anchors,
        )
    # A run with no event is a valid, honest outcome (e.g. every frame
    # was rejected by quality / no face was present): report it, never
    # fabricate an event to make the scenario look successful.
    return SmokeRunResult(
        event_employee_id=None,
        event_created=False,
        event_occurred_at_iso=None,
        flow_event=None,
        suppressions=suppressed_frames,
        outcomes=tuple(outcomes),
        durable_outcomes=tuple(durable_outcome_statuses),
        durable_recovered_anchors=recovered_anchors,
    )


# ---------------------------------------------------------------------------
# Live-camera pipeline
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class _LivePrereq:
    yunet_available: bool
    yunet_path: Path
    sface_available: bool
    sface_path: Path


def live_prerequisites(
    *,
    detector_model_path: Path | None = None,
    embedder_model_path: Path | None = None,
) -> _LivePrereq:
    """Probe which live-demo prerequisites exist on this machine.

    Only file presence is checked; no model is loaded here. Both are
    reported so callers can degrade explicitly (detection-only demo vs.
    full pipeline) rather than guessing.
    """
    from src.face_detection import DEFAULT_MODEL_PATH as YUNET_DEFAULT
    from src.face_embedding import DEFAULT_MODEL_PATH as SFACE_DEFAULT

    yunet = detector_model_path or YUNET_DEFAULT
    sface = embedder_model_path or SFACE_DEFAULT
    return _LivePrereq(
        yunet_available=yunet.is_file(),
        yunet_path=yunet,
        sface_available=sface.is_file(),
        sface_path=sface,
    )


def run_live(
    *,
    settings: AppSettings,
    config: LiveModeConfig | None = None,
    window_factory: Callable[[str], object] | None = None,
    max_frames: int | None = 300,
    monotonic: Callable[[], float] | None = None,
    wall_clock: Callable[[], datetime] | None = None,
    liveness_config: LivenessConfig | None = None,
    eligibility: object | None = None,
) -> int:
    """Run the opt-in, real-component live-camera pipeline loop.

    Real components used (unchanged contracts): the real
    :class:`~src.camera.CameraService`, real ``FaceDetector`` (loaded
    from ``models/yunet.onnx``), and the real
    :class:`~src.quality.FaceQualityAssessor` with real thresholds.

    Behavior:
        * Preparation: probe prerequisites *before* touching the
          camera; a missing ``yunet.onnx`` aborts the run safely.
        * With ``sface.onnx`` absent, a
          **partial live demo** runs — capture, detection, and quality
          report real values; the embedding/recognition/temporal/
          attendance stages are reported as clearly blocked, and the
          attendance authorization chain is *never* bypassed.
        * With ``sface.onnx`` present, the full chain runs and a
          :meth:`AttendanceEngine.update`-authorized event could be
          produced (never fabricated by this module).
        * Camera open failure, failed frame reads, window closure /
          user cancellation, ``KeyboardInterrupt``, and unexpected
          exceptions all exit cleanly; ``finally`` releases every
          acquisition.

    Args:
        settings: Real project settings (read-only usage here).
        config: :class:`LiveModeConfig` options (camera index, frame
            size, whether an OpenCV preview window is desired).
        window_factory: Injectable window producer (used only when a
            display actually exists); ``None`` uses the real OpenCV
            ``cv2.imshow``-based facade.
        max_frames: Hard frame budget (``None`` = unlimited). A natural
            safety valve for CI/automation; humans close the window.
        monotonic: Injectable ``() -> float`` clock for the unknown-face
            episode cooldown (same default-resolution convention as
            ``run_smoke``); ``None`` uses ``time.monotonic``.
        wall_clock: Injectable timezone-aware UTC wall clock shared by
            the engine's event timestamps and the durable recovery's
            age computation (used when ``config.durable`` is set;
            default ``datetime.now(UTC)``). No journal is touched while
            it stays unset or ``config.durable`` is off.
        eligibility: Optional authoritative active-status service
            (:class:`~src.eligibility.EligibilityService`, or any object
            exposing the same ``active_status(ids) -> dict[str, bool]``
            contract). This is a **dependency injection seam for tests and
            composition**, never an operator bypass: ``None`` builds the
            real PostgreSQL service, and if no authoritative DSN can be
            resolved the live mode refuses to start (D-P7410-08).
            Recognition eligibility and the attendance-boundary
            revalidation both use this one authority.
        liveness_config: Optional Phase 7 (P7.3) basic-liveness
            configuration. ``None`` (the default) leaves the liveness stage
            **out of the pipeline entirely**, so behaviour is byte-identical
            to the pre-P7.3 loop. When supplied, attendance additionally
            requires a consumed ``LIVE`` result from the *same* observation
            window as the temporally verified identity, and any non-``LIVE``
            outcome resets the temporal streak. There is deliberately no
            built-in default configuration: no liveness threshold has an
            empirically validated value yet (P7.2 §15), so enabling the stage
            is an explicit, reviewed caller decision.

    Returns:
        The count of frames actually processed (useful to confirm
        activity without claiming any decision quality).

    Raises:
        DemoHeadlessEnvironmentError: no usable window subsystem
            exists and windowing was requested (remedy: headless run
            via ``open_window=False`` or the ``--smoke`` mode).
        AttendanceStoreError: (``config.durable`` only, Phase 2
            P2-5) a journal load or recovery failure — raised **before**
            the camera is opened or any frame is processed (fail
            closed; never silently degraded to non-durable processing).
    """
    import cv2

    config = config or LiveModeConfig()
    prereqs = live_prerequisites()

    # -- Prerequisite probing (before the camera exists) --------------------
    if not prereqs.yunet_available:
        _logger.error(
            "live demo aborted: YuNet detector model not found at %s — "
            "provide the operator-supplied model file (see the operating "
            "docs) or use the --smoke mode", prereqs.yunet_path,
        )
        print(
            f"[live-demo] ABORTED: YuNet model missing at {prereqs.yunet_path}. "
            "Nothing was run. See docs for how to provide it manually "
            "(never auto-downloaded by this codebase)."
        )
        return 0

    # -- Authoritative eligibility (P7.4.11, D-P7410-08) --------------------
    # Live recognition must never run without an authoritative active-status
    # source, and it must not be silently disabled: without one the run
    # refuses to start. Resolution goes through the connection layer's own
    # documented rule (explicit DSN, else ATTENDANCE_DATABASE_URL re-read
    # now) — NOT through ``settings.database_url`` alone, because an
    # environment-configured DSN is authoritative even when that settings
    # field is ``None`` (F-P7410-01).
    from src.db import resolve_dsn
    from src.eligibility import open_postgres_eligibility

    authority = eligibility
    if authority is None:
        if resolve_dsn(settings.database_url) is None:
            _logger.error(
                "live demo refused: no authoritative PostgreSQL "
                "eligibility source is configured (ATTENDANCE_DATABASE_URL "
                "unset); live recognition cannot enforce employee "
                "eligibility"
            )
            print(
                "[live-demo] ABORTED: no authoritative employee "
                "eligibility source is configured, so live recognition "
                "cannot enforce current active status. Set "
                "ATTENDANCE_DATABASE_URL (the enrollment manifest is not "
                "an active-status authority) or use --smoke. Nothing was "
                "run and no camera was opened."
            )
            return 0
        authority = open_postgres_eligibility(dsn=settings.database_url)
    print(
        "[live-demo] eligibility: PostgreSQL employee.is_active is the "
        "sole current active-status authority (recognition gate + "
        "attendance boundary revalidation)."
    )

    if prereqs.sface_available:
        print(
            "[live-demo] full pipeline available (sface.onnx present); "
            "recognized identities may generate attendance events."
        )
    else:
        print(
            "[live-demo] PARTIAL: sface.onnx is missing, so embedding/"
            "recognition/attendance are BLOCKED (no attendance event can "
            "ever be generated without the real recognition chain). "
            "Running the capture → detect → quality stages only."
        )

    # -- P2-5 opt-in durable composition (before ANY hardware acquisition) --
    # Recovery and journal load happen here so a durable failure can
    # stop the run before the camera or window is ever acquired.
    durable_service = None
    #: The run's single attendance authority. Non-durable mode binds a fresh
    #: engine below (once the temporal verifier exists); durable mode reuses the
    #: engine constructed by the composition above and wrapped by
    #: ``durable_service``. It must never be cleared here: an unbound engine makes
    #: the frame branch treat every accepted frame as "blocked", silently
    #: disabling the durable live path (AUD-02).
    attendance = None
    wall = wall_clock if wall_clock is not None else (lambda: datetime.now(UTC))
    if config.durable:
        from src.attendance import AttendanceEngine
        from src.attendance_persistence import (
            DurableAttendanceService,
            DurableAttendanceStatus,
        )
        from src.attendance_recovery import (
            make_journal_open_session_lookup,
            recover_attendance_startup_state,
        )
        from src.attendance_store import AttendanceEventStore

        if monotonic is None:
            import time as _time

            monotonic = _time.monotonic
        durable_store = AttendanceEventStore(settings=settings)
        # P2-6 S4: same wiring as the smoke durable path — checkout
        # adjudication goes through the journal-backed lookup.
        attendance = AttendanceEngine(
            monotonic_clock=monotonic,
            clock_wall=wall,
            active_status=authority.active_status,
            open_session_lookup=make_journal_open_session_lookup(
                durable_store
            ),
        )
        startup_report = recover_attendance_startup_state(
            attendance, durable_store, wall_now=wall()
        )
        durable_service = DurableAttendanceService(attendance, durable_store)
        print(
            "[live-demo] durable mode: cooldown recovery replayed before "
            "any event processing "
            f"({len(startup_report.cooldown.anchors_restored)} anchor(s) restored, "
            f"{startup_report.cooldown.expired_anchors} expired, "
            f"{startup_report.cooldown.future_timestamps_clamped} clamped, torn "
            f"tail: {'yes' if startup_report.cooldown.incomplete_trailing_record else 'no'})"
        )
        print(
            "[live-demo] durable mode: session state recovered from the "
            "same validated snapshot ("
            f"{len(startup_report.session.open_sessions_restored)} open "
            f"session(s) restored, "
            f"{len(startup_report.session.check_out_anchors_restored)} "
            f"checkout anchor(s) restored, "
            f"{startup_report.session.expired_check_out_anchors} expired)"
        )

    camera: CameraService | None = None
    detector_owned: FaceDetector | None = None
    window_name = "Phase 1 live demo"
    window = window_factory(window_name) if window_factory else None
    frames_processed = 0
    try:
        # Detection first — the model must exist and load before any
        # camera hardware is acquired (fail fast, resource-clean).
        detector_owned = FaceDetector()
        detector_owned.load()

        # Temporary, frame-size-matched camera configuration (never
        # mutating the project-wide frozen constant).
        from src.config import CameraConfig, CAMERA

        camera_config = CameraConfig(
            index=config.camera_index,
            frame_width=config.frame_width or CAMERA.frame_width,
            frame_height=config.frame_height or CAMERA.frame_height,
        )
        from src.camera import CameraService as _CameraService

        camera = _CameraService(camera_config)
        camera.open()
        if not camera.is_open:  # defensive: open() raises, this never happens
            raise DemoHeadlessEnvironmentError(  # pragma: no cover
                "camera opened but not reported open; aborting"
            )

        if window is None and config.open_window:
            if not _cv_window_supported():
                raise DemoHeadlessEnvironmentError(
                    "OpenCV GUI windowing is unavailable on this platform; "
                    "re-run with open_window=False or use --smoke"
                )
            window = _OpenCvWindow(window_name)

        assessor = FaceQualityAssessor()  # real thresholds
        # Real Step 12 handler (the same instance smoke mode uses):
        # in-memory episode/cooldown state only — no persistence, no
        # biometric content. Report-only in live mode (console lines).
        if monotonic is None:
            import time as _time

            monotonic = _time.monotonic
        from src.unknown_face_handler import UnknownFaceConfig, UnknownFaceHandler

        unknown_handler = UnknownFaceHandler(
            config=UnknownFaceConfig(), clock=monotonic
        )
        embedder = None
        if prereqs.sface_available:
            from src.face_embedding import FaceEmbedder

            embedder = FaceEmbedder()
            embedder.load()
        # Storage (read-only lookup authority) only when models allow.
        recognizer = None
        if embedder is not None:
            from src.embedding_storage import EmbeddingStorageService
            from src.face_recognition import FaceRecognitionService

            recognizer = FaceRecognitionService(
                embedder=embedder,
                storage=EmbeddingStorageService(settings=settings),
                settings=settings,
                active_status_lookup=authority.active_status,
            )
        verifier = None
        if recognizer is not None:
            from src.temporal_verification import TemporalVerifier

            verifier = TemporalVerifier()
        # P7.3: opt-in liveness stage. Absent a caller-supplied, reviewed
        # ``LivenessConfig`` the stage does not exist in this run at all (no
        # service instance, no observations, no console lines), which keeps the
        # disabled path byte-identical to the pre-P7.3 loop.
        liveness = None
        last_liveness_track: int | None = None
        if liveness_config is not None:
            liveness = LivenessService(
                config=liveness_config, monotonic_clock=monotonic
            )
            print(
                "[live-demo] liveness enabled: attendance requires a consumed "
                "LIVE result from the same window as the VERIFIED identity."
            )
        if verifier is not None and durable_service is None:
            from src.attendance import AttendanceEngine

            attendance = AttendanceEngine(
                active_status=authority.active_status
            )

        # P7.4.10c: each mid-run eligibility outage rejects one frame and
        # invalidates the evidence; the loop itself keeps running.
        eligibility_outages = 0
        while True:
            if max_frames is not None and frames_processed >= max_frames:
                print(f"[live-demo] frame budget ({max_frames}) exhausted.")
                break
            ok, frame = camera.read_frame()
            if not ok or frame is None:
                print("[live-demo] camera read failed; stopping.")
                break
            frames_processed += 1
            # Timestamp the frame at read time (P7.2 §8.4): the detection /
            # recognition period must never be attributed to the face.
            frame_observed_at = monotonic()
            # Per-frame by construction (AUD-03): a withheld or failed frame must
            # never report, reuse or inherit an earlier frame's durable outcome.
            durable_outcome = None

            detections = detector_owned.detect(frame)
            frame_policy = assessor.assess_frame_faces(detections)
            if frame_policy is not None or not detections:
                status_text = (
                    frame_policy.value if frame_policy else "no faces"
                )
                print(f"[frame {frames_processed:4d}] detection: {status_text}")
                if liveness is not None:
                    last_liveness_track = _record_liveness_rejection(
                        liveness,
                        verifier,
                        last_liveness_track,
                        frame_observed_at,
                        len(detections),
                        _face_policy_rejection_reason(len(detections)),
                        frames_processed,
                    )
            else:
                detection = detections[0]
                quality = assessor.assess_face(frame, detection)
                if quality.decision is not FaceQualityDecision.ACCEPT:
                    print(
                        _format_quality_rejection(
                            frames_processed,
                            quality,
                            report_quality_metrics=(
                                config.report_quality_metrics
                            ),
                        )
                    )
                    if liveness is not None:
                        last_liveness_track = _record_liveness_rejection(
                            liveness,
                            verifier,
                            last_liveness_track,
                            frame_observed_at,
                            1,
                            REASON_QUALITY_REJECTED,
                            frames_processed,
                        )
                elif recognizer is None or verifier is None or attendance is None:
                    print(
                        f"[frame {frames_processed:4d}] quality OK; "
                        "embedding/recognition/attendance blocked "
                        "(sface.onnx missing) — no attendance event."
                    )
                else:
                    from src.face_recognition import RecognitionStatus

                    # P7.4.13 (F-P7412-01): the approved mid-run failure
                    # policy covers the WHOLE frame decision — recognition,
                    # temporal verification, liveness consumption and the
                    # attendance/durable mutation boundary — not just the
                    # recognizer call. An eligibility failure anywhere in it
                    # rejects the frame, invalidates every piece of evidence
                    # the frame collected, and continues the loop; nothing is
                    # retried, nothing is appended, and no manifest fallback
                    # exists.
                    try:
                        crop = _safe_crop(frame, quality.box)
                        recognition = recognizer.recognize(crop)

                        # P7.3 interleaved liveness (P7.2 §6.2): the observation is
                        # collected for the frame that was just recognised, so the
                        # window's identity-consistency rule sees this frame's own
                        # recognition outcome. Liveness never blocks recognition;
                        # only the attendance gate below requires it.
                        live_result = None
                        if liveness is not None and recognition is not None:
                            live_result = liveness.observe(
                                _liveness_observation(
                                    frame_observed_at,
                                    quality.box,
                                    detection,
                                    recognition,
                                )
                            )
                            last_liveness_track = _apply_liveness_result(
                                liveness,
                                verifier,
                                last_liveness_track,
                                live_result,
                                frames_processed,
                            )

                        if recognition is None:  # pragma: no cover
                            # Defensive only: a recognizer that answered
                            # ``None`` authorizes nothing. Eligibility
                            # failures no longer reach this branch — they
                            # raise and are recovered below.
                            pass
                        elif recognition.status is RecognitionStatus.MATCHED:
                            verification = verifier.update(recognition)
                            from src.temporal_verification import (
                                TemporalVerificationStatus,
                            )

                            if (
                                verification.status
                                is TemporalVerificationStatus.VERIFIED
                            ):
                                # P7.3 authorization gate: a temporally verified
                                # identity is necessary but no longer sufficient
                                # when liveness is enabled — a fresh, single-use
                                # LIVE result from the SAME window is required, and
                                # nothing at all reaches the attendance (or durable)
                                # path otherwise.
                                if liveness is not None and not (
                                    _liveness_allows_attendance(
                                        liveness, live_result
                                    )
                                ):
                                    print(
                                        f"[frame {frames_processed:4d}] "
                                        f"VERIFIED {verification.employee_id}: "
                                        "attendance withheld (liveness)"
                                    )
                                else:
                                    if durable_service is not None:
                                        durable_outcome = (
                                            durable_service.process(verification)
                                        )
                                        decision = durable_outcome.decision
                                    else:
                                        decision = attendance.update(
                                            verification
                                        )
                                    print(
                                        f"[frame {frames_processed:4d}] "
                                        f"VERIFIED {verification.employee_id}: "
                                        f"{decision.status.value}"
                                    )
                                if (
                                    durable_outcome is not None
                                    and durable_outcome.status
                                    is not DurableAttendanceStatus.NO_EVENT
                                ):
                                    print(
                                        f"[frame {frames_processed:4d}] "
                                        f"durable: "
                                        f"{durable_outcome.status.value}"
                                    )
                            else:
                                print(
                                    f"[frame {frames_processed:4d}] "
                                    f"temporal: {verification.status.value}"
                                )
                            # Step 12 (authoritative path, as smoke mode): a
                            # verified identity resolves an active unknown-face
                            # episode; unresolved temporal states keep it open.
                            _report_unknown_outcome(
                                unknown_handler, verification, frames_processed
                            )
                        else:
                            # Non-matched frames interrupt the streak (the
                            # verifier's conservative rule, unchanged).
                            verification = verifier.update(recognition)
                            print(
                                f"[frame {frames_processed:4d}] recognition: "
                                f"{recognition.status.value}"
                            )
                            _report_unknown_outcome(
                                unknown_handler, verification, frames_processed
                            )
                    except EligibilityUnavailable as exc:
                        # P7.4.13 (F-P7412-01): BOTH eligibility boundaries
                        # land here — the recognition gate and the final
                        # attendance/durable gate. The failed frame is
                        # rejected with no retry, no append, no cooldown or
                        # in-memory attendance mutation, and the session
                        # continues with a fresh evidence requirement.
                        eligibility_outages += 1
                        last_liveness_track = _recover_eligibility_failure(
                            verifier=verifier,
                            liveness=liveness,
                            frames_processed=frames_processed,
                            exc=exc,
                        )

            if window is not None:
                if not window.show(frame, detections):
                    print("[live-demo] window closed by user; stopping.")
                    break

    except KeyboardInterrupt:
        print("[live-demo] interrupted by user (Ctrl+C); shutting down.")
    except Exception:
        _logger.exception("live demo: unexpected error")
        print("[live-demo] unexpected error (see logs); shutting down.")
        raise
    finally:
        # Resource safety: release in reverse acquisition order, always.
        if window is not None:
            window.close()
        if detector_owned is not None:
            detector_owned._backend = None  # type: ignore[attr-defined]
            # (No explicit detector release API exists; reference drop is safe.)
        if camera is not None:
            camera.release()
        cv2.destroyAllWindows()
    if eligibility_outages:
        print(
            "[live-demo] eligibility outages: "
            f"{eligibility_outages} frame(s) rejected; evidence was reset "
            "each time and the session continued. Recovery requires a fresh "
            "successful status lookup AND fresh temporal/liveness evidence."
        )
    return frames_processed


class _OpenCvWindow:
    """Minimal OpenCV highgui window facade (name-keyed, session-scoped)."""

    def __init__(self, name: str) -> None:
        import cv2

        self._name = name
        cv2.namedWindow(name)

    def show(
        self, frame: np.ndarray, detections: Sequence[FaceDetection]
    ) -> bool:
        """Overlay detections and pump the event loop.

        Returns:
            ``True`` normally; ``False`` when the user closed the window.
        """
        import cv2

        overlay = frame.copy()
        for det in detections:
            cv2.rectangle(
                overlay,
                (det.x, det.y),
                (det.x + det.width, det.y + det.height),
                (0, 200, 0),
                thickness=2,
            )
        cv2.imshow(self._name, overlay)
        # WaitKey: 1 ms keeps the window responsive without throttling
        # more than required; -1 (no key) and 27 (ESC) both keep running.
        return cv2.waitKey(1) not in (27,)

    def close(self) -> None:
        import cv2

        cv2.destroyWindow(self._name)


def _cv_window_supported() -> bool:
    """Whether OpenCV's highgui window facility is usable at all.

    The probe imports ``cv2`` locally, exactly like every other window
    function in this module (``cv2`` is deliberately not a module
    global), so the probe can never mistake a missing import for a
    missing window subsystem. Only genuine highgui failures
    (``cv2.error``) report unsupported; any other exception propagates
    instead of masquerading as "no GUI" — a bug must stay a bug.
    """
    import cv2

    try:
        probe_name = "[probe]"
        cv2.namedWindow(probe_name)
        cv2.destroyWindow(probe_name)
    except cv2.error:
        return False
    return True


# ---------------------------------------------------------------------------
# Smoke helpers (fixtures, crops, and Step 10 contract shims)
# ---------------------------------------------------------------------------


def _synthetic_frame(height: int = 240, width: int = 320) -> np.ndarray:
    """Deterministic BGR frame with visible structure (no device needed)."""
    frame = np.zeros((height, width, 3), dtype=np.uint8)
    frame[:, :, 0] = 40   # blue tint
    frame[:, :, 1] = 60   # green tint
    frame[:, :, 2] = 90   # red tint
    # A rectangle (pseudo face) stays below the detector's confidence so
    # the real YuNet sees an empty scene — the identity of the smoke run
    # is delivered by the injected stub detector, not by the model.
    frame[50:190, 110:210] = (180, 170, 160)
    return frame


def _demo_detection(frame_shape: tuple[int, ...]) -> FaceDetection:
    """One in-frame detection box large enough to pass quality."""
    h, w = frame_shape[:2]
    return FaceDetection(
        x=max(0, min(w - 1, w // 4)),
        y=max(0, min(h - 1, h // 5)),
        width=max(1, min(w // 2, w - w // 2)),
        height=max(1, min(h // 2, h - h // 5)),
        confidence=0.99,
    )


def _safe_crop(
    frame: np.ndarray, box: tuple[int, int, int, int]
) -> np.ndarray:
    """Extract the measured quality box as a fresh non-negative crop."""
    x, y, w, h = box
    return frame[y : y + h, x : x + w].copy()


# ---------------------------------------------------------------------------
# P7.3 liveness composition helpers (pure wiring; no thresholds of their own)
# ---------------------------------------------------------------------------


def _liveness_observation(
    observed_at: float,
    box: tuple[int, int, int, int],
    detection: FaceDetection,
    recognition: "RecognitionResult | None",
) -> LivenessObservation:
    """Build one liveness observation from an accepted, recognised frame.

    Carries **only** what P7.2 §12.2 permits across the boundary: the frame-read
    timestamp, the quality-clamped box, the detector's landmark tuple and this
    frame's recognition outcome (status + matched ID) for the identity-
    consistency rule. No frame, crop, embedding, score or name is included.

    Args:
        observed_at: Monotonic instant captured when the frame was read.
        box: The quality-gate box the pipeline actually measured.
        detection: The accepted :class:`FaceDetection` (landmarks may be
            ``None``; liveness owns that outcome, never invents points).
        recognition: This frame's recognition result, or ``None`` when
            recognition did not run (identity checks are then inert).
    """
    status = None
    matched_id = None
    if recognition is not None:
        status = recognition.status.value
        matched_id = recognition.employee_id
    return LivenessObservation(
        observed_at=observed_at,
        box=box,
        landmarks=detection.landmarks,
        face_count=1,
        quality_accepted=True,
        recognition_matched_id=matched_id,
        recognition_status=status,
    )


def _apply_liveness_result(
    liveness: LivenessService,
    verifier: object | None,
    previous_track: int | None,
    live_result: LivenessResult | None,
    frame_index: int,
) -> int | None:
    """Report a liveness outcome and keep the temporal streak in step.

    Two rules from P7.2 are applied here, and nowhere else:

    * any terminal non-``LIVE`` outcome resets the temporal verifier, so an
      accumulated streak can never survive an invalidated sequence (closing the
      P7.2 finding F3 / defect D-1 for the liveness-enabled path only);
    * a newly opened observation window resets it too, so no streak can span two
      different windows (the membership rule, P7.2 §10.4).

    Returns:
        The track id to remember for the next frame.
    """
    if live_result is not None and (
        live_result.status is not LivenessStatus.LIVE
    ):
        if verifier is not None:
            verifier.reset()  # type: ignore[attr-defined]
        # Counters and codes only: never geometry, never an employee ID.
        print(
            f"[frame {frame_index:4d}] liveness: "
            f"{live_result.status.value} ({live_result.reason_code})"
        )
    if verifier is None:
        return liveness.track_id
    if previous_track is not None and liveness.track_id != previous_track:
        verifier.reset()  # type: ignore[attr-defined]
    return liveness.track_id


def _face_policy_rejection_reason(face_count: int) -> str:
    """Map a face-count **policy** rejection to its honest reason code.

    The policy rejects a frame for what the frame contained, not for how good
    the face was, so a policy refusal must never be reported as a quality
    rejection (AUD-06 / F-01). Each case gets its own code:

    * ``0`` detections — no face was available at all (:data:`REASON_FACE_LOST`);
    * more than one — the single-face policy refused the frame
      (:data:`REASON_MULTIPLE_FACES`);
    * exactly one — the policy itself refused a single detection
      (:data:`REASON_FACE_POLICY_REJECTED`), which is *not* a quality outcome.
    """
    if face_count == 1:
        return REASON_FACE_POLICY_REJECTED
    if face_count > 1:
        return REASON_MULTIPLE_FACES
    return REASON_FACE_LOST


def _record_liveness_rejection(
    liveness: LivenessService,
    verifier: object | None,
    previous_track: int | None,
    observed_at: float,
    face_count: int,
    reason: str,
    frame_index: int,
) -> int | None:
    """Report an upstream-rejected frame to liveness and invalidate the window.

    Used for the two rejection paths that own no usable face geometry: the
    face-count policy and the quality gate. ``liveness.record_rejected_frame``
    maps this onto the observation contract, so no fabricated box or landmark
    can leak in.

    The reason is supplied by the **call site** rather than derived from
    ``face_count``: only the caller knows which gate refused the frame, and
    deriving it from a count mislabels a policy refusal as ``quality_rejected``
    (AUD-06 / F-01).

    Returns:
        The track id to remember for the next frame.
    """
    result = liveness.record_rejected_frame(
        observed_at, face_count=face_count, reason=reason
    )
    return _apply_liveness_result(
        liveness, verifier, previous_track, result, frame_index
    )


def _recover_eligibility_failure(
    *,
    verifier: object,
    liveness: LivenessService | None,
    frames_processed: int,
    exc: BaseException,
) -> None:
    """Apply the approved mid-run eligibility failure policy to one frame.

    This is the recovery half of the live loop's frame-decision handler
    (P7.4.13, F-P7412-01) and it is used for **both** eligibility boundaries,
    so the recovery order cannot drift between them:

    1. invalidate the temporal verifier's evidence;
    2. invalidate the liveness window's evidence;
    3. report one sanitized operator warning.

    Nothing here authorizes, retries, reads the database, or touches
    attendance state, and only the exception *class* reaches the output — no
    DSN, SQL, employee ID, or driver message.

    Returns:
        ``None``, the caller's ``last_liveness_track``: the pre-outage track
        is forgotten, so a later LIVE result cannot re-attach to it and fresh
        temporal/liveness evidence is required before the next decision.

    Raises:
        BaseException: whatever a reset raised. Failing to invalidate evidence
        is not a recoverable condition — continuing would let a pre-outage
        streak or LIVE result authorize a later frame — so the sanitized line
        is printed and the error is re-raised, which ends the session through
        the live loop's existing handler instead of running on stale evidence.
    """
    try:
        verifier.reset()
        if liveness is not None:
            liveness.reset()
    except Exception:
        print(
            f"[frame {frames_processed:4d}] eligibility unavailable and "
            "temporal/liveness evidence could not be invalidated: terminating "
            "the session instead of continuing with stale evidence"
        )
        raise
    print(
        f"[frame {frames_processed:4d}] eligibility unavailable: frame "
        "rejected, temporal/liveness evidence reset, session continues "
        f"({type(exc).__name__})"
    )
    return None


def _liveness_allows_attendance(
    liveness: LivenessService,
    live_result: LivenessResult | None,
) -> bool:
    """Whether a ``LIVE`` result may authorize one attendance decision.

    The gate is an ``and`` of three independent conditions, and its default is
    closed:

    1. the result exists and its status is exactly ``LIVE``;
    2. the result belongs to the window the service is currently reporting
       (``track_id`` match), so a stale result from an earlier window can never
       authorize a later face;
    3. :meth:`LivenessService.consume_live` succeeds — which itself requires the
       service to still be ``LIVE``, inside ``live_ttl_s``, and never consumed
       before.

    Any exception inside the gate propagates to the caller's failure handling
    (the live loop logs and shuts down; no attendance call happens), never a
    silent pass.
    """
    if live_result is None or live_result.status is not LivenessStatus.LIVE:
        return False
    if live_result.track_id != liveness.track_id:
        return False
    return liveness.consume_live()


def _format_quality_rejection(
    frame_index: int,
    quality: FaceQuality,
    *,
    report_quality_metrics: bool,
) -> str:
    """Format the live demo's per-frame quality-rejection console line.

    The base line reproduces the pre-diagnostic format exactly, so the
    flag-off output is unchanged byte for byte. With the explicit
    opt-in ``report_quality_metrics`` enabled and the frame rejected
    **specifically for blur**, the already-measured sharpness value
    (never recomputed) and the configured threshold are appended in
    parentheses — measured numbers only. No crops, images, embeddings,
    employee names, other quality metrics (brightness/pose), frame
    indices of individual rejections beyond the base line, and nothing
    is written to files or logs by the formatter.

    When the reason is blur but ``sharpness`` is ``None`` (the check
    never ran — cannot happen for a blur verdict, kept defensive), the
    plain base line is printed rather than an invented value.
    """
    reason = quality.reason.value if quality.reason else "?"
    line = f"[frame {frame_index:4d}] rejected by quality: {reason}"
    if (
        report_quality_metrics
        and quality.reason is FaceQualityReason.BLUR
        and quality.sharpness is not None
    ):
        from src.config import QUALITY  # lazy, same convention as run_live

        line += (
            f" (sharpness={quality.sharpness:.1f}, "
            f"threshold={QUALITY.min_sharpness:.1f})"
        )
    return line


def _format_unknown_outcome(
    frame_index: int,
    outcome: object,
) -> str:
    """Format one live-mode unknown-face console line.

    Follows the smoke mode's ``flush_unknown`` checkpoint vocabulary
    exactly (``unknown-face outcome <status>`` plus the observation in
    parentheses) with the live ``[frame N] `` prefix; frames suppressed
    within the active episode are reported deterministically as a
    ``suppressed_frames`` appendix. Numbers and statuses only — never
    a crop, embedding, identity, or any persisted artifact.
    """
    from src.unknown_face_handler import UnknownFaceOutcome

    assert isinstance(outcome, UnknownFaceOutcome)
    line = f"unknown-face outcome {outcome.status.value}"
    if outcome.observation is not None:
        line += f" ({outcome.observation.value}"
        if outcome.suppressed_frames:
            line += f"; suppressed_frames={outcome.suppressed_frames}"
        line += ")"
    elif outcome.suppressed_frames:
        line += f" (suppressed_frames={outcome.suppressed_frames})"
    return f"[frame {frame_index:4d}] {line}"


def _report_unknown_outcome(
    unknown_handler: object,
    verification: object,
    frame_index: int,
) -> None:
    """Feed one temporal result to the handler and report unknown-face action.

    The authoritative Step 12 surface exactly as smoke mode uses it
    (:meth:`UnknownFaceHandler.observe_temporal` on every full-chain
    frame). Prints only when the outcome carries unknown-face action
    (``OBSERVED``/``SUPPRESSED``/``EPISODE_ENDED``); ``NO_ACTION``
    (including a verified identity with no active episode) stays
    silent. Report-only: no biometric content, no persistence.
    """
    from src.unknown_face_handler import UnknownFaceOutcome, UnknownFaceStatus

    outcome = unknown_handler.observe_temporal(verification)  # type: ignore[attr-defined]
    if outcome.status is not UnknownFaceStatus.NO_ACTION:
        assert isinstance(outcome, UnknownFaceOutcome)
        print(_format_unknown_outcome(frame_index, outcome))


def recognizer_embed(
    embedder: FaceCropsSource,
    crop: np.ndarray,
) -> object:
    """Run the *real* Step 08 boundary (the injected stub embedder)."""
    return embedder.embed(crop)


def _no_candidates_result() -> object:
    """Build the Step 10 result for a no-candidate/non-matched frame."""
    from src.face_recognition import RecognitionResult, RecognitionStatus

    return RecognitionResult(
        status=RecognitionStatus.NO_CANDIDATES,
        employee_id=None,
        best_score=None,
        runner_up_score=None,
        margin=None,
        reason="no valid face passed quality in this frame",
    )


def flush_unknown(unknown_outcome: object, i: int) -> DemoStageOutcome:
    """One bounded unknown-face checkpoint outcome (report-only)."""
    from src.unknown_face_handler import UnknownFaceOutcome

    assert isinstance(unknown_outcome, UnknownFaceOutcome)
    return DemoStageOutcome(
        stage=SmokeStage.UNKNOWN_FACE,
        frame_index=i,
        detail=(
            f"unknown-face outcome {unknown_outcome.status.value}"
            + (
                f" ({unknown_outcome.observation.value})"
                if unknown_outcome.observation is not None
                else ""
            )
        ),
    )


def _smoke_active_status(employee_ids: Sequence[str]) -> dict[str, bool]:
    """In-memory active-status authority for the **smoke fixture only**.

    Smoke mode is, by documented contract, device-free and database-free, so
    it injects this deterministic double instead of a PostgreSQL authority.
    It answers for the single fixture employee and reports every other ID as
    unknown; it is used only by :func:`run_smoke` and never by the live path,
    where a real authority is required and a missing one aborts startup.
    """
    return {
        employee_id: True
        for employee_id in employee_ids
        if employee_id == SMOKE_EMPLOYEE_ID
    }


def _write_smoke_manifest(
    settings: AppSettings, employee_id: str, full_name: str
) -> None:
    """Write one Step 07-shaped manifest + one Step 09 embedding record.

    Used by the smoke fixture only; the files live under the caller's
    temporary ``settings`` and never under the repository's real
    ``data/`` tree.
    """
    import json

    from src.embedding_storage import EmbeddingStorageService
    from src.enrollment import MANIFEST_FILENAME
    from src.enrollment import safe_dir_name

    manifest_dir = settings.employees_dir / safe_dir_name(employee_id)
    manifest_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "format_version": 1,
        "employee": {
            "employee_id": employee_id,
            "full_name": full_name,
            "is_active": True,
            "created_at": "2026-10-13T00:00:00+00:00",
        },
        "sample_count": 1,
        "samples": [],
    }
    (manifest_dir / MANIFEST_FILENAME).write_text(
        json.dumps(payload), encoding="utf-8"
    )
    EmbeddingStorageService(settings=settings).save(
        employee_id, _SMOKE_QUERY
    )
