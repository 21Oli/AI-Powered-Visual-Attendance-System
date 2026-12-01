"""P7.5 synthetic liveness sensitivity measurement (no biometric data).

Feeds the real LivenessService purely synthetic integer/float geometry
(one box, five landmarks) to measure:

  1. the static_ratio_floor decision boundary (SPOOF vs LIVE),
  2. window feasibility as a function of frame period,
  3. the effect of each timing parameter on the decision.

Every input is invented numbers. No image, no face, no employee, no file is read.
Fixture configuration values are the ones used by the existing test modules;
they are NOT recommendations and NOT calibration.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.config import LivenessConfig  # noqa: E402
from src.liveness import (  # noqa: E402
    LivenessObservation,
    LivenessService,
)

# Fixture configuration (mirrors tests/test_liveness_live_wiring.py:55).
FIXTURE = dict(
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

BOX = (400, 200, 100, 100)  # face height 100 px => 1 px == 0.01 face height


def observation(observed_at: float, offset_px: int) -> LivenessObservation:
    x, y, w, h = BOX
    shift = offset_px
    return LivenessObservation(
        observed_at=observed_at,
        box=(x + shift, y, w, h),
        landmarks=(
            (x + shift + 30, y + 35),
            (x + shift + 70, y + 35),
            (x + shift + 50, y + 60),
            (x + shift + 35, y + 80),
            (x + shift + 65, y + 80),
        ),
        face_count=1,
        quality_accepted=True,
        recognition_matched_id="E1",
        recognition_status="matched",
    )


def run_sequence(period: float, step_px: int, count: int, **overrides):
    """Feed `count` frames at `period`, each advancing `step_px` pixels."""
    cfg = LivenessConfig(**{**FIXTURE, **overrides})
    service = LivenessService(config=cfg, monotonic_clock=lambda: 1000.0)
    result = None
    for index in range(count):
        result = service.observe(
            observation(index * period, index * step_px)
        )
        if result is not None:
            break
    return result, service.state.value


def sweep_static_floor() -> list[dict]:
    """For each floor, the largest rigid displacement still called SPOOF."""
    rows = []
    for floor in (0.0, 0.001, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1):
        # 4 frames, 0.4 s apart, displacement `step` px per frame.
        outcomes = {}
        for step in (0, 1, 2, 3, 5, 10, 20, 30):
            result, _ = run_sequence(
                period=0.2,
                step_px=step,
                count=4,
                static_ratio_floor=floor,
            )
            outcomes[step] = (
                None
                if result is None
                else f"{result.status.value}:{result.reason_code}"
            )
        rows.append({"static_ratio_floor": floor, "step_px": outcomes})
    return rows


def sweep_period() -> list[dict]:
    """Decision as a function of the accepted-observation period."""
    rows = []
    for period in (
        0.02,
        0.05,
        0.10,
        0.1848,
        0.25,
        0.30,
        0.40,
        0.5058,
        0.51,
        0.60,
    ):
        result, state = run_sequence(period=period, step_px=3, count=12)
        rows.append(
            {
                "period_s": period,
                "effective_fps": round(1.0 / period, 3),
                "decision": None
                if result is None
                else f"{result.status.value}:{result.reason_code}",
                "observations": None if result is None else result.observations,
                "window_span_s": None
                if result is None
                else round(result.window_span_s, 4),
                "state": state,
            }
        )
    return rows


def sweep_min_rate() -> list[dict]:
    """How the rate floor interacts with a fixed 0.3 s span."""
    rows = []
    for floor in (0.5, 1.0, 2.0, 4.0, 5.2, 5.5, 10.0):
        # 3 observations at 0.2 s => span 0.4 s, effective rate 5.0 Hz.
        result, _ = run_sequence(
            period=0.2, step_px=3, count=3, min_observation_rate_hz=floor
        )
        rows.append(
            {
                "min_observation_rate_hz": floor,
                "achieved_rate_hz": 5.0,
                "decision": None
                if result is None
                else f"{result.status.value}:{result.reason_code}",
            }
        )
    return rows


def sweep_motion_ceiling() -> list[dict]:
    rows = []
    for step in (3, 5, 10, 19, 21, 25, 30):
        result, _ = run_sequence(period=0.2, step_px=step, count=4)
        rows.append(
            {
                "step_px": step,
                "normalized_displacement": round(step / 100.0, 4),
                "decision": None
                if result is None
                else f"{result.status.value}:{result.reason_code}",
            }
        )
    return rows


def feasibility_table() -> list[dict]:
    """Minimum observations that satisfy span+rate, per period (arithmetic)."""
    cfg = FIXTURE
    rows = []
    for period in (0.1848, 0.25, 0.30, 0.3696, 0.5058):
        best = None
        for count in range(cfg["min_observations"], cfg["max_observations"] + 1):
            span = (count - 1) * period
            if span > cfg["max_window_s"]:
                break
            if span < cfg["min_window_s"]:
                continue
            rate = (count - 1) / span if span > 0 else 0.0
            if rate < cfg["min_observation_rate_hz"]:
                continue
            best = {
                "count": count,
                "span_s": round(span, 4),
                "rate_hz": round(rate, 3),
                "streak_frames_possible": count >= 3,
            }
            break
        rows.append(
            {
                "period_s": period,
                "effective_fps": round(1.0 / period, 3),
                "feasible_first": best,
                "decidable": best is not None,
            }
        )
    return rows


def main() -> int:
    payload = {
        "note": (
            "SYNTHETIC geometry only. Fixture configuration, not calibration "
            "and not a recommendation. No biometric data was read."
        ),
        "fixture_config": FIXTURE,
        "static_floor_sweep": sweep_static_floor(),
        "period_sweep": sweep_period(),
        "rate_floor_sweep": sweep_min_rate(),
        "motion_ceiling_sweep": sweep_motion_ceiling(),
        "window_feasibility": feasibility_table(),
    }
    out = Path(__file__).with_name("sensitivity.json")
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))
    print(f"\nwritten: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
