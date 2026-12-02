"""P8.1 disposable integration workflow harness (validation only).

Exercises the real Phase 1-7 components with synthetic fixtures in isolated
temporary directories. No camera, no real model, no real embedding, no
database, no real employee/attendance/audit data, no project ``data/`` access.

Each workflow prints one machine-readable line:
    WORKFLOW <n> <classification> :: <summary>
"""

from __future__ import annotations

import json
import shutil
import tempfile
import uuid
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from src.config import AppSettings, EnrollmentConfig, RecognitionConfig
from src.embedding_storage import (
    CorruptEmbeddingRecordError,
    EmbeddingStorageService,
)
from src.enrollment import EnrollmentService, MANIFEST_FILENAME
from src.face_detection import FaceDetection
from src.face_embedding import FaceEmbedding, VectorDtype
from src.face_recognition import (
    FaceRecognitionService,
    RecognitionStatus,
)
from src.eligibility import EligibilityUnavailable
from src.quality import FaceQualityAssessor
from src.user import Role

RESULTS: list[dict] = []


def record(n: int, classification: str, summary: str, **extra) -> None:
    RESULTS.append(
        {"workflow": n, "classification": classification, "summary": summary, **extra}
    )
    print(f"WORKFLOW {n} {classification} :: {summary}")
    for key, value in extra.items():
        print(f"    {key}={value}")


# ---------------------------------------------------------------------------
# Synthetic fixtures
# ---------------------------------------------------------------------------


def face_frame(seed: int, side: int = 640, h: int = 480) -> np.ndarray:
    """Synthetic textured frame with one 180x180 'face' block (high sharpness)."""
    rng = np.random.default_rng(seed)
    frame = np.full((h, side, 3), 20, dtype=np.uint8)
    y0, x0 = 140, 220
    noise = rng.integers(60, 190, size=(180, 180, 3), dtype=np.uint8)
    frame[y0 : y0 + 180, x0 : x0 + 180] = noise
    return frame


FACE_BOX = FaceDetection(x=220, y=140, width=180, height=180, confidence=0.99)


class ScriptedDetector:
    def __init__(self, boxes):
        self._boxes = list(boxes)

    def detect(self, frame):
        return list(self._boxes)


class FakeCamera:
    def __init__(self, frames):
        self.frames = list(frames)
        self.read_calls = 0
        self.released = False

    def open(self):
        return None

    def read_frame(self):
        self.read_calls += 1
        if self.read_calls > len(self.frames):
            return (False, None)
        return (True, self.frames[self.read_calls - 1])

    def release(self):
        self.released = True


class StubEmbedder:
    """Deterministic embedder double (no real SFace model, no inference)."""

    def __init__(self, vector: np.ndarray):
        self._vector = np.asarray(vector, dtype=np.float32)

    def embed(self, crop):
        vec = self._vector.copy()
        vec.setflags(write=False)
        return FaceEmbedding(
            vector=vec,
            dimension=vec.size,
            norm=float(np.linalg.norm(vec)),
            dtype=VectorDtype.FLOAT32,
        )


def unit(n: int, i: int) -> np.ndarray:
    v = np.zeros(n, dtype=np.float32)
    v[i] = 1.0
    return v


def settings_at(root: Path) -> AppSettings:
    return AppSettings(data_dir=root / "data", log_dir=root / "logs")


# ---------------------------------------------------------------------------
# Workflow 1 — synthetic enrollment -> embedding storage -> recognition
# ---------------------------------------------------------------------------


def workflow_1(root: Path) -> None:
    settings = settings_at(root / "w1")
    frames = [face_frame(seed=100 + i) for i in range(6)]
    camera = FakeCamera(frames)
    service = EnrollmentService(
        camera_factory=lambda: camera,
        detector=ScriptedDetector([FACE_BOX]),
        assessor=FaceQualityAssessor(),
        enrollment_config=EnrollmentConfig(),
        settings=settings,
    )
    result = service.enroll("SYN-0001", "Synthetic Person One")
    manifest = settings.employees_dir / "SYN-0001" / MANIFEST_FILENAME
    samples = sorted((settings.face_samples_dir / "SYN-0001").glob("*.png"))
    storage = EmbeddingStorageService(settings=settings)
    stored = storage.save("SYN-0001", unit(8, 0))
    loaded = storage.load("SYN-0001")
    rec = FaceRecognitionService(
        embedder=StubEmbedder(unit(8, 0)),
        storage=storage,
        config=RecognitionConfig(min_similarity=0.36, min_margin=None),
        settings=settings,
        active_status_lookup=lambda ids: {e: True for e in ids},
    )
    recognition = rec.recognize(frames[0][140:320, 220:400])
    record(
        1,
        "EXECUTED AND PASSED"
        if (
            result.status.value == "completed"
            and manifest.exists()
            and len(samples) >= 3
            and loaded.employee_id == "SYN-0001"
            and recognition.status is RecognitionStatus.MATCHED
            and recognition.employee_id == "SYN-0001"
        )
        else "EXECUTED AND FAILED",
        "enrollment -> manifest/samples -> embedding save/load -> recognition match",
        enrollment_status=result.status.value,
        samples_stored=len(samples),
        manifest_present=manifest.exists(),
        stored_dimension=stored.dimension,
        recognition_status=recognition.status.value,
        recognition_employee=recognition.employee_id,
        quality_stage="real FaceQualityAssessor on synthetic textured frame",
        detection_stage="scripted detector double (no YuNet model)",
        embedding_stage="stub embedder double (no SFace model)",
    )


# ---------------------------------------------------------------------------
# Workflow 2 — recognition -> eligibility
# ---------------------------------------------------------------------------


def workflow_2(root: Path) -> None:
    settings = settings_at(root / "w2")
    storage = EmbeddingStorageService(settings=settings)
    storage.save("SYN-0002", unit(8, 0))
    # Manual manifest (the enrollment authority marker) for this fixture only.
    emp_dir = settings.employees_dir / "SYN-0002"
    emp_dir.mkdir(parents=True, exist_ok=True)
    (emp_dir / MANIFEST_FILENAME).write_text(
        json.dumps(
            {
                "format_version": 1,
                "employee": {
                    "employee_id": "SYN-0002",
                    "full_name": "Synthetic Person Two",
                    "is_active": True,
                    "created_at": "2026-10-13T00:00:00+00:00",
                },
                "sample_count": 1,
                "samples": [],
            }
        ),
        encoding="utf-8",
    )

    def service(lookup):
        return FaceRecognitionService(
            embedder=StubEmbedder(unit(8, 0)),
            storage=storage,
            config=RecognitionConfig(min_similarity=0.36, min_margin=None),
            settings=settings,
            active_status_lookup=lookup,
        )

    calls = {"n": 0}

    def eligible(ids):
        calls["n"] += 1
        return {e: True for e in ids}

    def ineligible(ids):
        return {e: False for e in ids}

    def unavailable(ids):
        raise EligibilityUnavailable("lookup timed out")

    eligible_result = service(eligible).recognize(np.zeros((112, 112, 3), np.uint8))
    ineligible_result = service(ineligible).recognize(np.zeros((112, 112, 3), np.uint8))
    doubles = FaceRecognitionService(
        embedder=StubEmbedder(unit(8, 7)),
        storage=storage,
        config=RecognitionConfig(min_similarity=0.9999, min_margin=None),
        settings=settings,
        active_status_lookup=eligible,
    )
    unknown_result = doubles.recognize(np.zeros((112, 112, 3), np.uint8))
    unavailable_raised = False
    try:
        service(unavailable).recognize(np.zeros((112, 112, 3), np.uint8))
    except EligibilityUnavailable:
        unavailable_raised = True

    passed = (
        eligible_result.status is RecognitionStatus.MATCHED
        and ineligible_result.status is RecognitionStatus.NO_CANDIDATES
        and unknown_result.status is RecognitionStatus.UNKNOWN
        and unavailable_raised
    )
    record(
        2,
        "EXECUTED AND PASSED" if passed else "EXECUTED AND FAILED",
        "recognized identity propagates; inactive excluded; unknown rejected; "
        "unavailable authority fails closed",
        eligible_status=eligible_result.status.value,
        ineligible_status=ineligible_result.status.value,
        unknown_status=unknown_result.status.value,
        eligibility_unavailable_raised=unavailable_raised,
        lookup_calls_across_two_decisions=calls["n"],
    )


# ---------------------------------------------------------------------------
# Workflow 3 — eligibility -> attendance -> durable journal
# ---------------------------------------------------------------------------


def workflow_3(root: Path) -> None:
    from src.attendance import (
        AttendanceConfig,
        AttendanceDecisionStatus,
        AttendanceEngine,
    )
    from src.attendance_persistence import DurableAttendanceService
    from src.attendance_store import AttendanceEventStore
    from src.temporal_verification import (
        TemporalVerificationResult,
        TemporalVerificationStatus,
    )

    settings = settings_at(root / "w3")
    store = AttendanceEventStore(settings=settings)

    def engine(active: bool):
        return AttendanceEngine(
            config=AttendanceConfig(),
            monotonic_clock=lambda: 1000.0,
            clock_wall=lambda: datetime.now(UTC),
            active_status=lambda ids: {e: active for e in ids},
        )

    verified = TemporalVerificationResult(
        status=TemporalVerificationStatus.VERIFIED,
        employee_id="SYN-0003",
        streak_frames=3,
        window_frames_used=3,
        reason="verified",
    )
    eligible_engine = engine(True)
    eligible_outcome = DurableAttendanceService(eligible_engine, store).process(verified)
    ineligible_engine = engine(False)
    ineligible_outcome = DurableAttendanceService(ineligible_engine, store).process(verified)
    events = store.load_events().events
    repeat_outcome = DurableAttendanceService(eligible_engine, store).process(verified)

    passed = (
        eligible_outcome.status.value == "persisted"
        and len(events) == 1
        and events[0].employee_id == "SYN-0003"
        and events[0].event_type.value == "check_in"
        and ineligible_outcome.status.value == "no_event"
        and ineligible_outcome.decision.status
        is AttendanceDecisionStatus.INACTIVE_EMPLOYEE
        and repeat_outcome.status.value == "no_event"
    )
    record(
        3,
        "EXECUTED AND PASSED" if passed else "EXECUTED AND FAILED",
        "eligible identity persisted once; inactive identity cannot reach storage; "
        "duplicate suppressed",
        eligible_outcome_status=eligible_outcome.status.value,
        persisted_records=len(events),
        ineligible_decision=ineligible_outcome.decision.status.value,
        repeat_decision=repeat_outcome.decision.status.value,
        journal=str(store.journal_path),
        event_schema_keys=sorted(asdict(events[0]).keys()) if events else [],
    )


# ---------------------------------------------------------------------------
# Workflow 4 — attendance/audit chain with failure paths
# ---------------------------------------------------------------------------


def workflow_4(root: Path) -> None:
    from src.audit_schema import AuditAction
    from src.audit_service import (
        AuditService,
        AuditUnavailableError,
        AuditActor,
        AuditContext,
    )
    from src.audit_writer import AuditJournalWriter

    journal = root / "w4" / "audit" / "audit.jsonl"
    writer = AuditJournalWriter(journal)
    service = AuditService(writer)
    actor = AuditActor(user_id=str(uuid.uuid4()), role=Role.ADMIN)
    context = AuditContext(actor=actor, request_id=str(uuid.uuid4()))
    intent = service.begin_mutation(
        action=AuditAction.ATTENDANCE_CHECKOUT,
        target_id="SYN-0004",
        context=context,
    )
    result = service.record_applied(intent)
    lines = journal.read_text(encoding="utf-8").strip().splitlines()
    records = [json.loads(line) for line in lines]

    # Corrupt journal -> writer must refuse (fail closed), no append.
    corrupt = root / "w4b" / "audit" / "audit.jsonl"
    corrupt.parent.mkdir(parents=True, exist_ok=True)
    corrupt.write_text('{"broken": true}\n', encoding="utf-8")
    refused = False
    try:
        bad_writer = AuditJournalWriter(corrupt)
        AuditService(bad_writer).begin_mutation(
            action=AuditAction.ATTENDANCE_CHECKOUT,
            target_id="SYN-0004",
            context=context,
        )
    except Exception as exc:  # noqa: BLE001 - observed refusal type
        refused = type(exc).__name__
    corrupt_unchanged = corrupt.read_text(encoding="utf-8")

    chain_ok = (
        records[0]["previous_hash"] == "0" * 64
        and records[1]["previous_hash"] == records[0]["record_hash"]
        and records[1]["correlation_id"] == records[0]["audit_id"]
        and [r["sequence"] for r in records] == [1, 2]
        and records[0]["outcome"] == "uncertain"
        and records[1]["outcome"] == "success"
    )
    record(
        4,
        "EXECUTED AND PASSED" if (chain_ok and refused and records) else "EXECUTED AND FAILED",
        "attendance mutation intent+result chained in audit journal; corrupt "
        "journal refuses writes fail-closed",
        audit_records=len(records),
        chain_linkage_verified=chain_ok,
        intent_outcome=records[0]["outcome"] if records else None,
        result_outcome=records[1]["outcome"] if records else None,
        corrupt_journal_refusal=refused,
        corrupt_journal_bytes_unchanged=corrupt_unchanged == '{"broken": true}\n',
        journal_path=str(journal),
    )


# ---------------------------------------------------------------------------
# Workflow 8 — dependency-failure propagation (no false success)
# ---------------------------------------------------------------------------


def workflow_8(root: Path) -> None:
    from src.attendance import AttendanceConfig, AttendanceEngine
    from src.attendance_persistence import DurableAttendanceService, DurableAttendanceStatus
    from src.attendance_store import AttendanceEventStore
    from src.attendance_recovery import recover_attendance_startup_state
    from src.temporal_verification import (
        TemporalVerificationResult,
        TemporalVerificationStatus,
    )

    settings = settings_at(root / "w8")
    store = AttendanceEventStore(settings=settings)

    # (a) Corrupt attendance journal -> durable startup fails closed.
    journal = settings.attendance_dir / "events.jsonl"
    journal.parent.mkdir(parents=True, exist_ok=True)
    journal.write_text("{not json}\n", encoding="utf-8")
    startup_refusal = None
    try:
        recover_attendance_startup_state(
            AttendanceEngine(
                config=AttendanceConfig(),
                monotonic_clock=lambda: 0.0,
                clock_wall=lambda: datetime.now(UTC),
            ),
            store,
            wall_now=datetime.now(UTC),
        )
    except Exception as exc:  # noqa: BLE001
        startup_refusal = type(exc).__name__

    # (b) Store unavailable during append -> unconfirmed, never success.
    from src.attendance_store import AttendanceStorePersistenceError

    class FailingStore:
        def append(self, event):
            raise AttendanceStorePersistenceError("synthetic disk failure")

    failing_engine = AttendanceEngine(
        config=AttendanceConfig(),
        monotonic_clock=lambda: 0.0,
        clock_wall=lambda: datetime.now(UTC),
    )
    verified = TemporalVerificationResult(
        status=TemporalVerificationStatus.VERIFIED,
        employee_id="SYN-0008",
        streak_frames=3,
        window_frames_used=3,
        reason="verified",
    )
    outcome = DurableAttendanceService(failing_engine, FailingStore()).process(verified)

    # (c) Corrupt embedding record -> typed storage error, never identity.
    corrupt_settings = settings_at(root / "w8c")
    bad = EmbeddingStorageService(settings=corrupt_settings)
    bad.save("SYN-0009", unit(8, 0))
    sidecar = next(corrupt_settings.embeddings_dir.glob("*.json"))
    sidecar.write_text("{corrupt", encoding="utf-8")
    corrupt_error = None
    try:
        bad.load("SYN-0009")
    except Exception as exc:  # noqa: BLE001
        corrupt_error = type(exc).__name__
    listed = bad.list_employee_ids()

    passed = (
        startup_refusal is not None
        and outcome.status is DurableAttendanceStatus.PERSISTENCE_UNCONFIRMED
        and corrupt_error is not None
        and "SYN-0009" not in listed
    )
    record(
        8,
        "EXECUTED AND PASSED" if passed else "EXECUTED AND FAILED",
        "journal corruption fails closed before processing; append failure is "
        "unconfirmed (not success); corrupt embedding raises typed error",
        startup_refusal=startup_refusal,
        append_failure_status=outcome.status.value,
        corrupt_embedding_error=corrupt_error,
        corrupt_record_excluded_from_listing="SYN-0009" not in listed,
    )


def main() -> int:
    root = Path(tempfile.mkdtemp(prefix="p8_1_", dir=Path("tmp") / "p8_1"))
    print(f"HARNESS_ROOT {root}")
    try:
        for fn in (workflow_1, workflow_2, workflow_3, workflow_4, workflow_8):
            try:
                fn(root)
            except Exception as exc:  # noqa: BLE001 - report, never hide
                record(0, "EXECUTED AND FAILED", f"{fn.__name__} raised {type(exc).__name__}: {exc}")
    finally:
        out = Path("tmp/p8_1/workflow_results.json")
        out.write_text(json.dumps(RESULTS, indent=2, default=str), encoding="utf-8")
        shutil.rmtree(root, ignore_errors=True)
    return 0 if all(r["classification"].endswith("PASSED") for r in RESULTS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
