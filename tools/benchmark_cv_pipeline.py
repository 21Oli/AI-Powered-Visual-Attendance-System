"""P7.1 — read-only CV pipeline baseline benchmark (isolated harness).

Purpose
-------
Measure the latency, throughput, resource use and scaling behaviour of the
*existing* computer-vision pipeline without changing it. Every measurement is
taken by calling the real modules; nothing in ``src/`` is modified, wrapped in
production, or re-implemented here.

Safety contract (enforced by construction, not by convention)
--------------------------------------------------------------
* **No camera.** ``src.camera`` is never imported and no ``cv2.VideoCapture`` is
  created. Frames are generated in memory with a fixed seed.
* **No biometric data.** Nothing is read from, or written to, ``data/``. All
  storage measurements run against ``tempfile.mkdtemp()`` roots that are deleted
  on exit. ``data/embeddings`` (which holds a real enrolled record) is never
  touched.
* **No synthetic-labelled accuracy.** The synthetic frames contain no faces, so
  detection counts are reported honestly (usually zero) and **no detection or
  recognition accuracy is measured or implied**.
* **No journals, no database, no API, no audit.** ``src.attendance_store``,
  ``src.attendance_persistence``, ``src.db*`` and ``src.api*`` are never
  imported. The attendance decision stage is measured with an in-memory
  ``AttendanceEngine`` instance that is discarded when the process exits.
* **No downloads, no installs, no config mutation.** Model files are read from
  ``models/`` if present; missing models are reported as blocked, never fetched.
* Log output is redirected to a temp directory via ``LOG_DIR`` before any
  ``src`` import, so the repository's ``data/logs/app.log`` is untouched.

Usage
-----
    .venv/Scripts/python.exe tools/benchmark_cv_pipeline.py
    .venv/Scripts/python.exe tools/benchmark_cv_pipeline.py --json tmp/p7_1_benchmark/results.json

The tool prints a human-readable report and (optionally) writes the same numbers
as JSON. It is opt-in and is **not** wired into any production path, test suite,
container entrypoint or the integration demo.
"""

from __future__ import annotations

import argparse
import builtins
import ctypes
import json
import math
import os
import platform
import statistics
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Callable

# ---------------------------------------------------------------------------
# Environment bootstrap — must run before importing anything from ``src``
# ---------------------------------------------------------------------------


def _bootstrap_logging_isolation() -> Path:
    """Redirect the project's file logger to a temp dir (no repo writes)."""
    log_root = Path(tempfile.mkdtemp(prefix="p71-logs-"))
    os.environ["LOG_DIR"] = str(log_root)
    os.environ.setdefault("LOG_LEVEL", "WARNING")
    return log_root


_LOG_ROOT = _bootstrap_logging_isolation()

PROJECT_ROOT = Path(__file__).resolve().parents[1]
# Allow both `python tools/benchmark_cv_pipeline.py` and `python -m tools...`.
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
YUNET_MODEL = PROJECT_ROOT / "models" / "yunet.onnx"
SFACE_MODEL = PROJECT_ROOT / "models" / "sface.onnx"

# Synthetic scene geometry (deliberately not a face).
FRAME_W, FRAME_H = 1280, 720
SMALL_W, SMALL_H = 640, 360
FACE_BOX = (480, 180, 240, 240)  # x, y, w, h — 240×240 square crop
LARGE_BOX = (120, 80, 400, 400)


# ---------------------------------------------------------------------------
# Statistics helpers
# ---------------------------------------------------------------------------


def _benchmark_active_status(employee_ids):
    """Synthetic active-status authority for this tool's own fixtures.

    Phase 7 P7.4.11 made PostgreSQL the sole active-status authority, so the
    recognizer refuses to decide without one. This benchmark measures CV
    cost (detection, embedding, cosine, file I/O) on synthetic employees it
    creates in a temporary directory — it is **not** an eligibility
    measurement — so it injects an in-memory double rather than opening a
    database. Nothing in its output is evidence about eligibility
    behaviour or database latency.
    """
    return {employee_id: True for employee_id in employee_ids}


def _percentile(sorted_samples: list[float], fraction: float) -> float:
    """Nearest-rank percentile on an already-sorted list."""
    if not sorted_samples:
        return float("nan")
    rank = max(1, math.ceil(fraction * len(sorted_samples)))
    return sorted_samples[min(rank, len(sorted_samples)) - 1]


def summarize(samples_ms: list[float]) -> dict[str, Any]:
    """Return the reporting statistics for one measured distribution."""
    if not samples_ms:
        return {"count": 0}
    ordered = sorted(samples_ms)
    return {
        "count": len(ordered),
        "mean_ms": round(statistics.fmean(ordered), 4),
        "p50_ms": round(_percentile(ordered, 0.50), 4),
        "p95_ms": round(_percentile(ordered, 0.95), 4),
        "min_ms": round(ordered[0], 4),
        "max_ms": round(ordered[-1], 4),
        "stdev_ms": round(statistics.stdev(ordered), 4) if len(ordered) > 1 else 0.0,
    }


def timeit(
    label: str,
    fn: Callable[[], Any],
    *,
    warmup: int = 3,
    iterations: int = 20,
) -> dict[str, Any]:
    """Measure ``fn`` with warm-up separated from the measured steady state."""
    for _ in range(warmup):
        fn()
    samples: list[float] = []
    for _ in range(iterations):
        started = time.perf_counter()
        fn()
        samples.append((time.perf_counter() - started) * 1000.0)
    result = summarize(samples)
    result["label"] = label
    result["iterations"] = iterations
    result["warmup"] = warmup
    print(
        f"  {label:<46} p50 {result['p50_ms']:8.3f} ms   "
        f"p95 {result['p95_ms']:8.3f} ms   n={result['count']}",
        flush=True,
    )
    return result


# ---------------------------------------------------------------------------
# Resource measurement (stdlib only; psutil is not installed)
# ---------------------------------------------------------------------------


class _MemoryStatusEx(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


class _ProcessMemoryCounters(ctypes.Structure):
    _fields_ = [
        ("cb", ctypes.c_ulong),
        ("PageFaultCount", ctypes.c_ulong),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


def total_ram_bytes() -> int | None:
    """Total physical memory, or ``None`` when unavailable on this platform."""
    if os.name != "nt":
        return None
    try:
        status = _MemoryStatusEx()
        status.dwLength = ctypes.sizeof(_MemoryStatusEx)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return None
        return int(status.ullTotalPhys)
    except Exception:  # noqa: BLE001 - optional environment detail
        return None


def process_memory_bytes() -> tuple[int | None, int | None]:
    """``(working_set, peak_working_set)`` for this process, or ``(None, None)``."""
    if os.name != "nt":
        return (None, None)
    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        kernel32.GetCurrentProcess.restype = ctypes.c_void_p
        psapi.GetProcessMemoryInfo.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(_ProcessMemoryCounters),
            ctypes.c_ulong,
        ]
        psapi.GetProcessMemoryInfo.restype = ctypes.c_int
        counters = _ProcessMemoryCounters()
        counters.cb = ctypes.sizeof(_ProcessMemoryCounters)
        handle = kernel32.GetCurrentProcess()
        if not psapi.GetProcessMemoryInfo(
            handle, ctypes.byref(counters), counters.cb
        ):
            return (None, None)
        return (int(counters.WorkingSetSize), int(counters.PeakWorkingSetSize))
    except Exception:  # noqa: BLE001 - optional environment detail
        return (None, None)


def cpu_model() -> str:
    """The processor's marketing name from the registry, when readable."""
    if os.name == "nt":
        try:
            import winreg

            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"HARDWARE\DESCRIPTION\System\CentralProcessor\0",
            ) as key:
                value, _ = winreg.QueryValueEx(key, "ProcessorNameString")
                return str(value).strip()
        except Exception:  # noqa: BLE001 - optional environment detail
            return "Unavailable"
    return platform.processor() or "Unavailable"


def measure_workload(
    fn: Callable[[], Any], *, iterations: int
) -> dict[str, Any]:
    """Run ``fn`` ``iterations`` times and record wall time + CPU time."""
    wall_samples: list[float] = []
    cpu_samples: list[float] = []
    for _ in range(iterations):
        wall_start = time.perf_counter()
        cpu_start = time.process_time()
        fn()
        cpu_samples.append((time.process_time() - cpu_start) * 1000.0)
        wall_samples.append((time.perf_counter() - wall_start) * 1000.0)
    result = summarize(wall_samples)
    cpu_total = sum(cpu_samples)
    wall_total = sum(wall_samples)
    result["cpu_ms_mean"] = round(statistics.fmean(cpu_samples), 4)
    result["cpu_utilization_pct"] = (
        round(100.0 * cpu_total / wall_total, 2) if wall_total > 0 else None
    )
    return result


# ---------------------------------------------------------------------------
# Synthetic inputs (no faces, no biometrics, deterministic)
# ---------------------------------------------------------------------------


def synthetic_frame(width: int, height: int, seed: int) -> Any:
    """A deterministic BGR uint8 scene with structure but **no face**."""
    import numpy as np

    rng = np.random.default_rng(seed)
    frame = rng.integers(30, 200, size=(height, width, 3), dtype=np.uint8)
    # Smooth gradient band so the frame is not pure noise.
    ramp = np.linspace(0, 255, width, dtype=np.uint8)
    frame[: height // 4, :, 0] = ramp
    frame[: height // 4, :, 1] = ramp // 2
    return frame


def synthetic_crop(size: int, seed: int) -> Any:
    """A deterministic BGR uint8 crop used for quality/embedding timing only."""
    import numpy as np

    rng = np.random.default_rng(seed)
    return rng.integers(0, 256, size=(size, size, 3), dtype=np.uint8)


# ---------------------------------------------------------------------------
# File-IO counter (harness-only instrumentation; production code untouched)
# ---------------------------------------------------------------------------


class FileIOCounter:
    """Count ``builtins.open`` + ``Path.read_text`` calls during one call."""

    def __init__(self) -> None:
        self.opens = 0
        self.read_text = 0
        self._original_open = builtins.open
        self._original_read_text = Path.read_text

    def __enter__(self) -> "FileIOCounter":
        counter = self

        def counting_open(*args: Any, **kwargs: Any) -> Any:
            counter.opens += 1
            return counter._original_open(*args, **kwargs)

        def counting_read_text(self_path: Path, *args: Any, **kwargs: Any) -> str:
            counter.read_text += 1
            return counter._original_read_text(self_path, *args, **kwargs)

        builtins.open = counting_open  # type: ignore[assignment]
        Path.read_text = counting_read_text  # type: ignore[method-assign]
        return self

    def __exit__(self, *exc_info: Any) -> None:
        builtins.open = self._original_open  # type: ignore[assignment]
        Path.read_text = self._original_read_text  # type: ignore[method-assign]

    @property
    def total(self) -> int:
        return self.opens + self.read_text


# ---------------------------------------------------------------------------
# Benchmark sections
# ---------------------------------------------------------------------------


def environment_report() -> dict[str, Any]:
    """Collect the measurement environment (missing values stay Unavailable)."""
    import cv2
    import numpy as np

    ram = total_ram_bytes()
    return {
        "os": platform.platform(),
        "machine": platform.machine(),
        "python": sys.version.split()[0],
        "opencv": cv2.__version__,
        "numpy": np.__version__,
        "cpu_model": cpu_model(),
        "logical_cpus": os.cpu_count(),
        "total_ram_gib": round(ram / (1024**3), 2) if ram else "Unavailable",
        "opencv_threads": cv2.getNumThreads(),
        "gpu_used": False,
        "camera_used": False,
        "frame_source": "in-memory synthetic frames (no face content)",
        "frame_size": f"{FRAME_W}x{FRAME_H}",
        "yunet_model_present": YUNET_MODEL.is_file(),
        "yunet_model_bytes": YUNET_MODEL.stat().st_size if YUNET_MODEL.is_file() else None,
        "sface_model_present": SFACE_MODEL.is_file(),
        "sface_model_bytes": SFACE_MODEL.stat().st_size if SFACE_MODEL.is_file() else None,
    }


def bench_detection(results: dict[str, Any]) -> Any:
    """Stage 2 — face detection latency on synthetic, face-free frames."""
    from src.face_detection import FaceDetector

    if not YUNET_MODEL.is_file():
        results["detection"] = {"blocked": "models/yunet.onnx not present"}
        print("  detection: BLOCKED (yunet.onnx missing)")
        return None

    detector = FaceDetector(model_path=YUNET_MODEL)
    load_started = time.perf_counter()
    detector.load()
    load_ms = (time.perf_counter() - load_started) * 1000.0

    big = synthetic_frame(FRAME_W, FRAME_H, seed=7)
    small = synthetic_frame(SMALL_W, SMALL_H, seed=7)
    counts = {"big": len(detector.detect(big)), "small": len(detector.detect(small))}

    results["detection"] = {
        "model_load_ms": round(load_ms, 3),
        "detections_big_frame": counts["big"],
        "detections_small_frame": counts["small"],
        "big_frame": timeit(
            f"detect() {FRAME_W}x{FRAME_H}",
            lambda: detector.detect(big),
            iterations=20,
        ),
        "small_frame": timeit(
            f"detect() {SMALL_W}x{SMALL_H}",
            lambda: detector.detect(small),
            iterations=20,
        ),
    }
    return detector


def bench_quality(results: dict[str, Any]) -> None:
    """Stage 3 — quality assessment, including its component costs."""
    import cv2

    from src.face_detection import FaceDetection
    from src.quality import FaceQualityAssessor

    assessor = FaceQualityAssessor()
    frame = synthetic_frame(FRAME_W, FRAME_H, seed=11)
    x, y, w, h = FACE_BOX
    detection = FaceDetection(x=x, y=y, width=w, height=h, confidence=0.9)
    large = FaceDetection(x=120, y=80, width=400, height=400, confidence=0.9)
    crop = frame[y : y + h, x : x + w].copy()
    large_crop = frame[80:480, 120:520].copy()

    results["quality"] = {
        "assess_face_240px": timeit(
            "assess_face() 240x240",
            lambda: assessor.assess_face(frame, detection),
            iterations=100,
        ),
        "assess_face_400px": timeit(
            "assess_face() 400x400",
            lambda: assessor.assess_face(frame, large),
            iterations=100,
        ),
        "frame_policy": timeit(
            "assess_frame_faces() 1 detection",
            lambda: assessor.assess_frame_faces([detection]),
            iterations=100,
        ),
        "gray_conversion_only": timeit(
            "cvtColor(BGR2GRAY) on 240x240 crop",
            lambda: cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY),
            iterations=100,
        ),
        "laplacian_var_only": timeit(
            "Laplacian().var() on 240x240 gray",
            lambda: cv2.Laplacian(
                cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY), cv2.CV_64F
            ).var(),
            iterations=100,
        ),
        "mean_only": timeit(
            "gray.mean() on 240x240",
            lambda: cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY).mean(),
            iterations=100,
        ),
        "large_crop_assess_note": "400x400 included to show size sensitivity",
        "measured_metrics_240": {
            "sharpness": round(assessor._sharpness(crop), 3),
            "brightness": round(assessor._brightness(crop), 3),
        },
    }


def bench_crop(results: dict[str, Any]) -> None:
    """Stage 4 — crop extraction as the pipeline performs it."""
    from src.integration_demo import _safe_crop

    frame = synthetic_frame(FRAME_W, FRAME_H, seed=13)
    results["crop"] = {
        "safe_crop_240px": timeit(
            "_safe_crop() 240x240",
            lambda: _safe_crop(frame, FACE_BOX),
            iterations=200,
        ),
        "safe_crop_400px": timeit(
            "_safe_crop() 400x400",
            lambda: _safe_crop(frame, LARGE_BOX),
            iterations=200,
        ),
    }


def bench_embedding(results: dict[str, Any], workdir: Path) -> Any:
    """Stage 5 — embedding model load + inference latency."""
    from src.face_embedding import FaceEmbedder

    if not SFACE_MODEL.is_file():
        results["embedding"] = {"blocked": "models/sface.onnx not present"}
        print("  embedding: BLOCKED (sface.onnx missing)")
        return None

    load_started = time.perf_counter()
    embedder = FaceEmbedder(model_path=SFACE_MODEL)
    embedder.load()
    load_ms = (time.perf_counter() - load_started) * 1000.0

    crop_240 = synthetic_crop(240, seed=21)
    crop_112 = synthetic_crop(112, seed=22)
    embedding = embedder.embed(crop_240)

    results["embedding"] = {
        "model_load_ms": round(load_ms, 3),
        "dimension": int(embedding.dimension),
        "norm": embedding.norm,
        "crop_240px": timeit(
            "embed() 240x240 crop", lambda: embedder.embed(crop_240), iterations=50
        ),
        "crop_112px": timeit(
            "embed() 112x112 crop", lambda: embedder.embed(crop_112), iterations=50
        ),
    }
    return embedder


def _write_manifest(settings: Any, employee_id: str, full_name: str) -> None:
    """Write a minimal valid enrollment manifest into the temp data root."""
    from src.employee import Employee
    from src.enrollment import MANIFEST_FILENAME, MANIFEST_FORMAT_VERSION, safe_dir_name

    directory = settings.employees_dir / safe_dir_name(employee_id)
    directory.mkdir(parents=True, exist_ok=True)
    payload = {
        "format_version": MANIFEST_FORMAT_VERSION,
        "employee": Employee(
            employee_id=employee_id, full_name=full_name, is_active=True
        ).to_dict(),
        "sample_count": 0,
        "samples": [],
    }
    (directory / MANIFEST_FILENAME).write_text(
        json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def bench_storage_and_recognition(
    results: dict[str, Any], embedder: Any, workdir: Path
) -> None:
    """Stages 6+7 — storage I/O and recognition scaling with N."""
    import numpy as np

    from src.config import AppSettings
    from src.embedding_storage import EmbeddingStorageService
    from src.face_recognition import FaceRecognitionService

    if embedder is None:
        results["storage"] = {"blocked": "sface.onnx missing (no embeddings)"}
        results["recognition"] = {"blocked": "sface.onnx missing"}
        print("  storage/recognition: BLOCKED (no embedding model)")
        return

    # Master vector set: real SFace outputs on distinct synthetic crops.
    max_n = 100
    print(f"  building {max_n} synthetic embeddings via real SFace ...", flush=True)
    vectors = [
        embedder.embed(synthetic_crop(240, seed=1000 + i)).vector
        for i in range(max_n)
    ]

    recognition_results: dict[str, Any] = {"dataset": {}, "scaling": {}}
    storage_results: dict[str, Any] = {}

    for n in (1, 10, 100):
        root = workdir / f"data-n{n}"
        settings = AppSettings(data_dir=root)
        storage = EmbeddingStorageService(settings=settings)

        save_samples: list[float] = []
        for i in range(n):
            employee_id = f"BENCH-{i:03d}"
            started = time.perf_counter()
            storage.save(employee_id, vectors[i])
            save_samples.append((time.perf_counter() - started) * 1000.0)
            _write_manifest(settings, employee_id, f"Benchmark Fixture {i:03d}")

        recognizer = FaceRecognitionService(
            embedder=embedder,
            storage=storage,
            settings=settings,
            active_status_lookup=_benchmark_active_status,
        )
        query = synthetic_crop(240, seed=9999)

        # Count the files touched by exactly one recognition call.
        with FileIOCounter() as counter:
            recognizer.recognize(query)
        files_per_call = counter.total

        with FileIOCounter() as counter:
            storage.load("BENCH-000")
        files_per_load = counter.total

        latency = timeit(
            f"recognize() N={n}",
            lambda: recognizer.recognize(query),
            iterations=30,
        )
        latency["files_opened_per_call"] = files_per_call
        recognition_results["scaling"][f"N={n}"] = latency

        storage_results[f"N={n}"] = {
            "list_ids_ms": round(
                _time_once(lambda: storage.list_employee_ids()), 4
            ),
            "save_ms_mean": round(statistics.fmean(save_samples), 4),
            "load_one_ms": round(_time_once(lambda: storage.load("BENCH-000")), 4),
            "files_opened_per_load": files_per_load,
            "record_bytes": (
                storage._record_path("BENCH-000").stat().st_size  # noqa: SLF001 - measurement only
                if storage._record_path("BENCH-000").is_file()  # noqa: SLF001
                else None
            ),
        }

        # Cosine-only cost with the same vectors (no I/O, no validation).
        query_vector = embedder.embed(query).vector
        candidate_matrix = np.stack([v for v in vectors[:n]])
        recognition_results["dataset"][f"N={n}"] = timeit(
            f"cosine-only N={n}",
            lambda m=candidate_matrix, q=query_vector: m @ q,
            iterations=200,
        )

    results["storage"] = storage_results
    results["recognition"] = recognition_results
    results["recognition"]["note"] = (
        "recognize() re-embeds the query crop on every call; the embedding stage "
        "cost above is therefore included in every recognize() measurement."
    )


def _time_once(fn: Callable[[], Any]) -> float:
    """One-shot timing in milliseconds."""
    started = time.perf_counter()
    fn()
    return (time.perf_counter() - started) * 1000.0


def bench_temporal(results: dict[str, Any]) -> None:
    """Stage 8 — temporal verification cost and frame-count behaviour."""
    from src.face_recognition import RecognitionResult, RecognitionStatus
    from src.temporal_verification import (
        TemporalVerificationStatus,
        TemporalVerifier,
    )

    matched = RecognitionResult(
        status=RecognitionStatus.MATCHED,
        employee_id="BENCH-000",
        best_score=0.91,
        runner_up_score=None,
        margin=None,
        reason="benchmark fixture",
    )
    unknown = RecognitionResult(
        status=RecognitionStatus.UNKNOWN,
        employee_id=None,
        best_score=0.10,
        runner_up_score=None,
        margin=None,
        reason="benchmark fixture",
    )

    def ten_thousand_matched() -> None:
        verifier = TemporalVerifier()
        for _ in range(10_000):
            verifier.update(matched)

    def frames_to_verified() -> int:
        verifier = TemporalVerifier()
        for index in range(1, 100):
            result = verifier.update(matched)
            if result.status is TemporalVerificationStatus.VERIFIED:
                return index
        return -1

    from src.config import TEMPORAL_VERIFICATION

    results["temporal"] = {
        "update_10k_matched_ms": round(_time_once(ten_thousand_matched), 3),
        "update_1_matched_us": round(
            _time_once(lambda: TemporalVerifier().update(matched)) * 1000.0, 3
        ),
        "update_1_unknown_us": round(
            _time_once(lambda: TemporalVerifier().update(unknown)) * 1000.0, 3
        ),
        "frames_to_verified": frames_to_verified(),
        "min_consistent_frames_config": TEMPORAL_VERIFICATION.min_consistent_frames,
        "window_frames_config": TEMPORAL_VERIFICATION.window_frames,
        "fps_dependency_note": (
            "frames_to_verified is a frame count; wall-clock time to verification "
            "depends on camera frame rate, which this benchmark does not measure."
        ),
    }
    print(
        "  temporal: frames_to_verified="
        f"{results['temporal']['frames_to_verified']}",
        flush=True,
    )


def bench_end_to_end(
    results: dict[str, Any], embedder: Any, workdir: Path
) -> None:
    """Stage 9 — per-frame pipeline cost for one pre-detected synthetic face."""
    import numpy as np

    from src.attendance import AttendanceEngine
    from src.config import AppSettings
    from src.embedding_storage import EmbeddingStorageService
    from src.face_detection import FaceDetection
    from src.face_recognition import FaceRecognitionService
    from src.integration_demo import _safe_crop
    from src.quality import FaceQualityAssessor
    from src.temporal_verification import TemporalVerifier

    if embedder is None:
        results["end_to_end"] = {"blocked": "no embedding model"}
        return

    settings = AppSettings(data_dir=workdir / "data-n1")
    storage = EmbeddingStorageService(settings=settings)
    recognizer = FaceRecognitionService(
        embedder=embedder,
        storage=storage,
        settings=settings,
        active_status_lookup=_benchmark_active_status,
    )
    assessor = FaceQualityAssessor()
    verifier = TemporalVerifier()
    engine = AttendanceEngine(active_status=_benchmark_active_status)

    frames = [synthetic_frame(FRAME_W, FRAME_H, seed=200 + i) for i in range(40)]
    x, y, w, h = FACE_BOX
    detection = FaceDetection(x=x, y=y, width=w, height=h, confidence=0.9)

    memory_before = process_memory_bytes()
    counters = {"verified": 0, "decisions": 0, "events": 0}

    def one_frame(frame: Any) -> None:
        quality = assessor.assess_face(frame, detection)
        if quality.decision.name != "ACCEPT":
            return
        crop = _safe_crop(frame, quality.box)
        recognition = recognizer.recognize(crop)
        verification = verifier.update(recognition)
        decision = engine.update(verification)
        counters["decisions"] += 1
        if decision.event is not None:
            counters["events"] += 1

    def full_pass() -> None:
        for frame in frames:
            one_frame(frame)

    workload = measure_workload(full_pass, iterations=5)
    memory_after = process_memory_bytes()

    per_frame_ms = workload["p50_ms"] / len(frames)
    results["end_to_end"] = {
        "frames_per_pass": len(frames),
        "passes": 5,
        "pass": workload,
        "per_frame_p50_ms": round(per_frame_ms, 4),
        "per_frame_p95_ms": round(workload["p95_ms"] / len(frames), 4),
        "throughput_fps_p50": round(1000.0 / per_frame_ms, 2) if per_frame_ms else None,
        "included_stages": [
            "quality assessment",
            "crop extraction",
            "embedding (inside recognize)",
            "recognition (candidate load + cosine)",
            "temporal verification",
            "attendance decision (in-memory)",
        ],
        "excluded_stages": [
            "camera acquisition",
            "face detection (measured separately)",
            "attendance journal write / fsync",
            "database / API",
            "model loading / process startup",
        ],
        "in_memory_engine_only": (
            "AttendanceEngine is instantiated inside this benchmark; no journal, "
            "database or API call is performed and the instance is discarded at exit"
        ),
        "decision_counts": dict(counters),
        "memory_working_set_before_mib": (
            round(memory_before[0] / (1024**2), 2) if memory_before[0] else None
        ),
        "memory_working_set_after_mib": (
            round(memory_after[0] / (1024**2), 2) if memory_after[0] else None
        ),
        "memory_peak_mib": (
            round(memory_after[1] / (1024**2), 2) if memory_after[1] else None
        ),
    }
    print(
        f"  end-to-end per-frame p50 {results['end_to_end']['per_frame_p50_ms']} ms "
        f"({results['end_to_end']['throughput_fps_p50']} fps) "
        f"decisions={counters['decisions']} events={counters['events']}",
        flush=True,
    )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="P7.1 CV pipeline baseline benchmark (read-only, isolated)"
    )
    parser.add_argument("--json", metavar="PATH", default=None)
    args = parser.parse_args(argv)

    print("=" * 78)
    print("P7.1 — CV pipeline baseline benchmark (no camera, no biometric data)")
    print("=" * 78)

    results: dict[str, Any] = {"checkpoint": "P7.1", "started_at": time.strftime("%Y-%m-%dT%H:%M:%S")}
    results["environment"] = environment_report()
    for key, value in results["environment"].items():
        print(f"  {key:<24} {value}")
    print()

    workdir = Path(tempfile.mkdtemp(prefix="p71-data-"))
    try:
        print("Stage 2 — face detection")
        bench_detection(results)
        print("Stage 3 — quality assessment")
        bench_quality(results)
        print("Stage 4 — crop extraction")
        bench_crop(results)
        print("Stage 5 — embedding")
        embedder = bench_embedding(results, workdir)
        print("Stages 6+7 — storage and recognition scaling")
        bench_storage_and_recognition(results, embedder, workdir)
        print("Stage 8 — temporal verification")
        bench_temporal(results)
        print("Stage 9 — end-to-end")
        bench_end_to_end(results, embedder, workdir)
    finally:
        _cleanup(workdir)

    results["finished_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    results["temp_data_root_removed"] = not workdir.exists()

    if args.json:
        destination = Path(args.json)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        print(f"\nJSON written to {destination}")

    print("\nDone.")
    return 0


def _cleanup(root: Path) -> None:
    """Remove the temp data root and the redirect log root."""
    import shutil

    for path in (root, _LOG_ROOT):
        try:
            shutil.rmtree(path, ignore_errors=True)
        except Exception:  # noqa: BLE001 - best-effort cleanup
            pass


if __name__ == "__main__":
    raise SystemExit(main())
