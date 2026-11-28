"""P7.3 isolated liveness-overhead measurement (temporary verification tool).

Measures **only** :class:`src.liveness.LivenessService.observe` cost, in
isolation, with synthetic observations: no camera, no model, no image, no
employee data, no attendance, no network, no file writes (the log directory is
redirected into this temporary folder before ``src`` is imported).

The configuration values below are **test/synthetic values**, used because the
shipped ``LivenessConfig`` deliberately has no defaults. They do not affect the
*structure* of the arithmetic being timed (a fixed number of landmark
comparisons per observation); they only decide when a window closes.

This is not a pipeline benchmark: the unchanged stages (detection, embedding,
recognition) are measured in docs/PHASE7_1_CV_BASELINE_REPORT.md.
"""

from __future__ import annotations

import json
import os
import statistics
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
os.environ["LOG_DIR"] = str(HERE / "logs")

from src.config import LivenessConfig  # noqa: E402
from src.liveness import LivenessObservation, LivenessResult, LivenessService  # noqa: E402

CONFIG = LivenessConfig(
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

BOX = (100, 60, 120, 120)
LANDMARKS = ((140, 100), (190, 100), (165, 140), (145, 170), (185, 170))

BATCHES = 20
WINDOWS_PER_BATCH = 100
OBSERVATIONS_PER_WINDOW = 4


def observation(observed_at: float, dx: int) -> LivenessObservation:
    return LivenessObservation(
        observed_at=observed_at,
        box=BOX,
        landmarks=tuple((x + dx, y) for x, y in LANDMARKS),
        face_count=1,
        quality_accepted=True,
        recognition_matched_id="SYNTHETIC-ID",
        recognition_status="matched",
    )


#: One pre-built window of immutable observations. Built **before** timing so the
#: measurement reports ``observe()`` cost only (no observation construction).
WINDOW = tuple(
    observation(0.1 * index, 3 * (index % 2))
    for index in range(OBSERVATIONS_PER_WINDOW)
)


def one_window(service: LivenessService) -> LivenessResult | None:
    result = None
    for prepared in WINDOW:
        result = service.observe(prepared)
    service.reset("benchmark")
    return result


def main() -> int:
    clock_value = 0.0

    def clock() -> float:
        return clock_value

    service = LivenessService(config=CONFIG, monotonic_clock=clock)
    # Warm-up (import/JIT/branch-cache effects), not reported.
    for _ in range(200):
        one_window(service)

    per_observation_us: list[float] = []
    per_window_us: list[float] = []
    live_closes = 0
    total_windows = 0

    for batch in range(BATCHES):
        started = time.perf_counter()
        for window in range(WINDOWS_PER_BATCH):
            result = one_window(service)
            total_windows += 1
            if result is not None and result.status.value == "live":
                live_closes += 1
        elapsed = time.perf_counter() - started
        per_window_us.append(elapsed / WINDOWS_PER_BATCH * 1e6)
        per_observation_us.append(
            elapsed / (WINDOWS_PER_BATCH * OBSERVATIONS_PER_WINDOW) * 1e6
        )

    def summary(values: list[float]) -> dict[str, float]:
        ordered = sorted(values)
        return {
            "p50": round(statistics.median(ordered), 3),
            "p95": round(ordered[max(0, int(len(ordered) * 0.95) - 1)], 3),
            "max": round(ordered[-1], 3),
            "min": round(ordered[0], 3),
        }

    report = {
        "component": "src.liveness.LivenessService.observe",
        "config": "synthetic test values (no shipped defaults exist)",
        "per_observation_us": summary(per_observation_us),
        "per_window_us": summary(per_window_us),
        "windows_measured": total_windows,
        "live_closes": live_closes,
        "observations_per_window": OBSERVATIONS_PER_WINDOW,
        "batches": BATCHES,
        "python": sys.version.split()[0],
        "note": (
            "Isolated component measurement; not an end-to-end pipeline figure "
            "and not a threshold-calibration result."
        ),
    }
    print(json.dumps(report, indent=2))
    (HERE / "liveness_overhead.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
