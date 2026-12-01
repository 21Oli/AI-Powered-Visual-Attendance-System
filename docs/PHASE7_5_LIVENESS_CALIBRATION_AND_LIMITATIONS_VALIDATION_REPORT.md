# P7.5 — Liveness Calibration and Limitations Validation Report

**Checkpoint:** P7.5 — Liveness calibration and limitations validation
**Scope:** the existing Phase 7.3 liveness component, its configuration surface, its integration gate, its documented limitations
**Mode:** source review + offline synthetic validation + documentation. **No calibration, no threshold change, no source change, no camera, no biometric processing.**
**Date:** 2026-12-01
**Baseline:** `main` @ `f8e2447505870b201ce049a68fdff34475332869`
**Disposition:** **PASS WITH FINDINGS** — calibration objective **INCONCLUSIVE / NOT MEASURED**, architecture and limitations objectives established

**Evidence labels:** `EXECUTED` · `VERIFIED` · `SOURCE-REVIEWED` · `HISTORICAL` · `SYNTHETIC` · `PROPOSED` · `OWNER-APPROVED` · `NOT TESTED` · `NOT MEASURED` · `INCONCLUSIVE`

---

## 1. Executive summary

The liveness component is **implemented, contract-correct, and completely uncalibrated**. This checkpoint confirms that by reading the source rather than trusting the earlier reports, and it adds one thing those reports did not have: **measured decision boundaries** for the parameter set, produced with synthetic geometry through the real service (no face, no image, no employee record).

**Five results matter.**

1. **No liveness configuration exists anywhere in the product** (`SOURCE-REVIEWED`, `EXECUTED`). `LivenessConfig` declares 15 fields with **no defaults** and `src.config` exports no `LIVENESS` instance. `src/integration_demo.py::run_live` accepts `liveness_config=None`, `tools/run_integration_demo.py` contains **zero** liveness references, and `backend/` contains **zero**. The stage therefore cannot run in any shipped entry point. This is a deliberate safety property, and it also means **no decision rate can be attributed to a deployed configuration** because there is none.

2. **There is no liveness dataset** (`EXECUTED`). `data/` holds one real enrolled subject: three still images from 2026-10-22, one 128-dimensional embedding, one employee record. That is enrollment material, not liveness material — no video, no replay, no print, no mask, no screen capture, no genuine-sequence recording, no labels, no consent record. It is unsuitable for every liveness metric, and it was **not read** in this checkpoint.

3. **FAR, FRR, GAR and spoof-detection rate are `NOT MEASURED`** — not small, not estimated, not approximated. No data exists that supports any of them, and the stop condition for the calibration sub-objective is therefore met and recorded rather than worked around.

4. **The binding parameter is `static_ratio_floor`, and it alone decides the trade.** Measured sweep (`SYNTHETIC`, `EXECUTED`): at the fixture value `0.002`, a sequence that moves by **one pixel** on a 100-pixel face already returns `LIVE`; only a perfectly rigid sequence returns `SPOOF`. Raising the floor to `0.1` requires more than 10 % of face height of motion to avoid `SPOOF`. Nothing in the repository establishes which of those two behaviours is desired, because nothing measures how much a genuine person moves or how much a photograph moves.

5. **The timing parameters are mutually constraining in a way that is now measured, not merely argued.** At the P7.1 N=100 frame period (0.5058 s), the fixture-family configuration **cannot produce any decision at all**: the first gap exceeds `max_frame_gap_s=0.5`, and independently the requirement `min_observation_rate_hz=2.0` is arithmetically unreachable because `1/0.5058 = 1.977 Hz`. Two separate blockers, both silent at configuration-validation time.

The component's **decision contract** is in good shape: 189 liveness tests pass (`EXECUTED`), the failure modes are exhaustive and fail-closed, single-use and TTL semantics hold under an injected clock, and the attendance gate is a closed conjunction. **None of that is evidence of liveness accuracy**, and this report does not treat it as such.

**No source, test, configuration or threshold was modified.** One measurement script and its JSON output were created under `tmp/p7_5_liveness/`.

---

## 2. Preflight and baseline

| # | Check | Result | Label |
|---|---|---|---|
| 1 | Repository root | `C:/Users/olibe/Desktop/AI-Powered-Visual-Attendance-System` | `EXECUTED` |
| 2 | Branch | `main` | `EXECUTED` |
| 3 | HEAD | `f8e2447505870b201ce049a68fdff34475332869` | `EXECUTED` |
| 4 | `git status --short` at start | `M tests/test_provision_negative_schema_cases.py`; `?? docs/PHASE7_4_15_OPEN_FINDINGS_DISPOSITION_REPORT.md` | `EXECUTED` |
| 5 | Nature of that pre-existing change | the owner-authorized P7.4.15 F-21 test-only edit, verified in that checkpoint; **preserved untouched** | `OWNER-APPROVED` |
| 6 | Untracked artifacts identified and preserved | `docs/PHASE7_4_15_…REPORT.md`, `tmp/p73_verify/`, `tmp/p7414r/`, older `tmp/p7_*` | `VERIFIED` |
| 7 | Baseline source hashes | §15 | `EXECUTED` |
| 8 | Baseline test result | **189 passed** in 8.80 s (five liveness modules) | `EXECUTED` |
| 9 | Git writes | **none** — no add/commit/push/pull/fetch/switch/reset/stash/rebase/amend | `VERIFIED` |
| 10 | Camera, biometric capture, network | **none** — no camera opened, no image read, no upload | `VERIFIED` |

Reports read for this checkpoint: P7.2 (architecture), P7.2a (threshold calibration design), P7.3 (implementation) with P7.3-R1 (audit remediation), P7.3 source audit, P7.4.1 (validation plan), P7.4.2 (synthetic contract validation), P7.4.3 (in-loop performance), P7.4.4 (findings gate), P7.4.5 (bounded remediation), P7.4.6 (timing policy and calibration protocol), P7.4.7 (frame period), P7.4.15.

**Verified rather than assumed:** every claim in §3 and §4 was re-derived from the current source at the HEAD above. Line-level statements from P7.4.1 were re-checked against the file that is present now; `src/liveness.py` is 1,197 lines (P7.4.1 recorded 1,093 before the P7.4.5 remediation), and the added code is the `rejection_reason` / clock-enforcement work that P7.4.5 reported.

---

## 3. Current liveness architecture and contracts

All rows `SOURCE-REVIEWED` against `src/liveness.py` and `src/config.py` at HEAD.

### 3.1 Component surface

| Element | Reality in source |
|---|---|
| Module | `src/liveness.py`, 1,197 lines, standard library only (`math`, `time`, `collections`, `dataclasses`, `enum`, `typing`) + `src.config`, `src.logging_setup` |
| Input | `LivenessObservation(observed_at, box, landmarks, face_count, quality_accepted, recognition_matched_id, recognition_status, rejection_reason)` — **no pixels, no crop, no embedding** |
| Output | `LivenessResult(status, reason_code, observations, window_span_s, track_id, decided_at)` — **no identity, no geometry** |
| Statuses | exactly three: `LIVE`, `SPOOF`, `UNKNOWN` |
| States | `IDLE`, `COLLECTING`, `LIVE`, `SPOOF`, `UNKNOWN`; `RESET` is a transition; no `ERROR` state |
| Reason codes | 20 published codes in `LIVENESS_REASON_CODES` |
| Persistence | none; bounded `deque(maxlen=max_observations)` cleared on reset/expiry |
| Logging | statuses, reason codes, counts, rounded spans only |

### 3.2 The decision contract, as implemented

`_observe` reaches `LIVE` only through this ordered chain (each step can only refuse):

usable evidence (1 face, quality accepted, box and landmarks present) → landmark count exactly 5 → `_geometry_plausible` (landmarks inside the box expanded by `landmark_box_slack`, non-degenerate eye pair) → not currently `LIVE` (an unconsumed `LIVE` is never extended) → `observed_at` not regressing → `gap <= max_frame_gap_s` → `gap >= min_observation_interval_s` (otherwise the frame is **dropped with no credit**) → `_continuity_holds` (centroid ratio, IoU floor, inter-ocular drift) → identity consistency (only when the caller supplies a recognition status) → accumulate → `span <= max_window_s` → `max_displacement <= max_motion_ratio` → `count >= min_observations` → `span >= min_window_s` → effective rate `(count-1)/span >= min_observation_rate_hz` → `max_displacement >= static_ratio_floor` (else `SPOOF`) → clock read must succeed.

`SPOOF` has **exactly one** producer: a complete window whose maximum normalized displacement never reaches `static_ratio_floor`. Everything else that is not `LIVE` is `UNKNOWN`. Any non-`LivenessInputError` exception becomes `UNKNOWN (internal_error)`.

### 3.3 Integration boundary (`src/integration_demo.py`)

| Contract | Implementation | Label |
|---|---|---|
| Opt-in | `run_live(..., liveness_config=None)`; service constructed only at `:1106` when a config is supplied | `SOURCE-REVIEWED` |
| Gate | `_liveness_allows_attendance`: result not `None` **and** `status is LIVE` **and** `result.track_id == liveness.track_id` **and** `liveness.consume_live()` | `SOURCE-REVIEWED` |
| Single use | `consume_live()` clears state **before** returning `True`, so a second call is structurally impossible | `SOURCE-REVIEWED` |
| TTL | `live_ttl_s` for `LIVE`, `terminal_ttl_s` for terminal results, enforced in `_expire` with non-finite / backwards / stalled-clock guards | `SOURCE-REVIEWED` |
| Track binding | the gate compares the result's `track_id` with the service's current counter | `SOURCE-REVIEWED` |
| Disabled mode | no service, no observations, no liveness lines; attendance path structurally identical to pre-P7.3 | `SOURCE-REVIEWED` |
| Reachability | `tools/run_integration_demo.py`: **0** liveness references; `backend/`: **0** | `EXECUTED` (grep) |

---

## 4. Calibration parameter inventory

**No parameter below has a value in the product.** Every "current value" is `NOT CONFIGURED`. The numbers shown in the last column are **test-fixture values** from `tests/test_liveness_live_wiring.py:55` and `tmp/p73_verify/measure_liveness_overhead.py:34`, reproduced only because the measurement in §7 uses that fixture family. They are **not defaults, not recommendations, and not calibration**.

Declared at `src/config.py:504-569`, invariants at `:571-667`, used in `src/liveness.py::_observe`.

| Parameter | Product value | Type | Purpose | Decision impact | Evidence | Calibration status | Risks |
|---|---|---|---|---|---|---|---|
| `min_observations` | `NOT CONFIGURED` | hard-coded field, no default | minimum evidence count before any decision | below it: `None` (collecting) forever; at/above: decision possible | none empirical; P7.4.6 derives `>= 3` from the temporal streak | **uncalibrated** | too high → windows never complete at low fps; too low → decision on too little evidence |
| `max_observations` | `NOT CONFIGURED` | field | bounded memory (`deque` cap) | never grants credit; only truncates | none | **uncalibrated** | truncation before completion; memory is bounded regardless |
| `min_window_s` | `NOT CONFIGURED` | field | minimum temporal span | `span < min` → no decision | none | **uncalibrated** | must exceed the frame period or nothing ever decides |
| `max_window_s` | `NOT CONFIGURED` | field | hard window duration | `span > max` → `UNKNOWN (window_timeout)` | P7.4.6: must admit `(N-1)·T_period` and 3 matched frames | **uncalibrated** | premature timeouts → false rejects; too large → slow feedback |
| `min_observation_interval_s` | `NOT CONFIGURED` | field | burst coalescing | `gap < min` → frame dropped, **no** count or timing credit | none | **uncalibrated** | above the real period → every frame dropped, no window (`SYNTHETIC`, §7.4) |
| `max_frame_gap_s` | `NOT CONFIGURED` | field | max gap between accepted observations | `gap > max` → `UNKNOWN (frame_gap_exceeded)` | P7.1 period; P7.4.6 §1 | **uncalibrated** | below the real period → **every** window fails, attendance denied (`SYNTHETIC`, §7.3) |
| `min_observation_rate_hz` | `NOT CONFIGURED` | field | sparse-sequence guard | `(count-1)/span < floor` → `UNKNOWN (observation_rate_low)` | none | **uncalibrated** | above `1/T_period` → unreachable, permanent denial (`SYNTHETIC`, §7.5) |
| `static_ratio_floor` | `NOT CONFIGURED` | field | **the** `SPOOF`/`LIVE` discriminator | `max_displacement < floor` → `SPOOF`; else normal path | none — P7.2 calls it the most consequential value | **uncalibrated** | sets BOTH false-accept and false-reject directly (§7.2) |
| `max_motion_ratio` | `NOT CONFIGURED` | field | capture-failure ceiling | above it → `UNKNOWN (excessive_motion)`, never `SPOOF` | none | **uncalibrated** | too low → false rejects for natural movement; too high → motion never distinguished from failure |
| `track_centroid_ratio` | `NOT CONFIGURED` | field | track continuity | exceeded → `UNKNOWN (track_broken)` | none | **uncalibrated** | too tight → head turns break windows; too loose → evidence spans two faces |
| `track_iou_floor` | `NOT CONFIGURED` | field | track continuity (overlap) | below → `track_broken` | none | **uncalibrated** | as above |
| `track_scale_drift` | `NOT CONFIGURED` | field | track continuity (inter-ocular) | exceeded → `track_broken` | none | **uncalibrated** | distance changes break windows |
| `landmark_box_slack` | `NOT CONFIGURED` | field | single-frame plausibility | landmarks outside expanded box → `UNKNOWN (landmarks_invalid)` | none | **uncalibrated** | too tight → rejects valid landmark sets; too loose → implausible sets accepted |
| `live_ttl_s` | `NOT CONFIGURED` | field | lifetime of a `LIVE` | expired → `consume_live()` `False` | design intent only (P7.2 §8) | **uncalibrated** | too long → stale authorization; too short → `LIVE` dies before the streak verifies |
| `terminal_ttl_s` | `NOT CONFIGURED` | field | lifetime of `SPOOF`/`UNKNOWN` | expired → back to `IDLE` | none | **uncalibrated** | stale terminal answer held; either direction is low impact |

**Coupled values (not independent).** `min_window_s <= max_window_s` and `max_frame_gap_s <= max_window_s` are validated at construction; the relations that actually decide feasibility are **not** validated:

- `max_frame_gap_s > T_period` — otherwise every window dies at the second frame (§7.3, measured).
- `min_observation_rate_hz < 1/T_period` — otherwise the rate floor is unreachable (§7.5, measured).
- `(min_observations - 1) · T_period <= max_window_s` — otherwise no window can reach the count inside the window.
- `min_observations >= 3` — otherwise the `LIVE` arrives before the temporal streak can verify and the next frame destroys it (`HISTORICAL`, P7.4.6; `SOURCE-REVIEWED`: no validator enforces it).
- `live_ttl_s` must comfortably cover the remaining frames until `VERIFIED`.

Nothing enforces these. A configuration can pass every constructor invariant and still be incapable of ever producing an attendance decision.

---

## 5. Dataset inventory and data governance

### 5.1 What exists

| Item | Content | Label |
|---|---|---|
| `data/face_samples/REH-001/` | 3 PNG stills, captured 2026-10-22 12:53 UTC | `EXECUTED` (listing only) |
| `data/embeddings/REH-001.npz` + `.meta.json` | 1 embedding, dimension 128, `float32`, format v1 | `EXECUTED` |
| `data/employees/REH-001/employee.json` | 1 employee record with a **full name**, `is_active: true`, per-sample sharpness/brightness and `quality_decision: accept` | `EXECUTED` |
| `data/logs/app.log*` | application logs, unrelated to liveness validation | `EXECUTED` |

### 5.2 Suitability assessment

| Requirement | Finding |
|---|---|
| Origin | Local enrollment capture on a real camera, 2026-10-22, by the project owner (Phase 1/2 enrollment path). Provenance for the *images* is the enrollment pipeline; there is no dataset manifest, no capture protocol, no consent record. |
| Permitted use | Enrollment and recognition work. **No authorization exists for liveness validation use**, and it would not help: the material is three stills of one person. |
| Synthetic or real | **Real biometric data** (face images + embedding) plus PII (name). |
| Privacy / consent | A single person; no documented consent artifact in the repository. Treated as **out of bounds**. |
| Ground-truth labels | None for liveness. `quality_decision: accept` is a quality label, not a liveness label. |
| Suitability for liveness features | **None.** The features are *temporal* geometric displacement across a multi-frame window. Three stills captured 0.65 s apart cannot represent a window, a presentation, a replay, a print or a mask. |
| Represents target environment | **No.** One camera, one subject, one session, no lighting/motion/attack variation. |

**Decision: the available real data is not used, and is not usable, for liveness validation.** No pixel was read, no embedding loaded, no employee record processed. The stop condition "dataset provenance or permitted use cannot be established" is met **for calibration** and is recorded as such in §7 rather than being satisfied by substituting synthetic data.

### 5.3 What synthetic data can and cannot establish

`SYNTHETIC` data in this checkpoint is *invented integer geometry* fed to the real service: a box, five landmarks, timestamps. It contains no face, skin, texture, print, screen, depth or camera noise. Therefore:

- **Can** establish: which code path fires, the exact decision boundary of each parameter, ordering of refusals, feasibility arithmetic, determinism.
- **Cannot** establish: any rate over real presentations; any spoof-detection claim; any false-accept or false-reject estimate; landmark jitter, which is the quantity that decides whether `static_ratio_floor` is even reachable on real hardware.

---

## 6. Validation protocol and scenarios

The approved plan (`docs/PHASE7_4_1_LIVENESS_VALIDATION_PLAN.md`) defines A (software contract), B (integration), C (robustness) and D (threat) matrices at four evidence levels. This checkpoint executed work equivalent to **Level 1 (software correctness)** plus a new **parameter-sensitivity** measurement that the plan describes as an objective but had not executed.

| Scenario group | This checkpoint | Result |
|---|---|---|
| A-01…A-25 contract matrix | **not re-executed case-by-case**; covered by the 189 passing tests, which encode them | `EXECUTED` (suite) |
| LIVE / SPOOF / UNKNOWN producers | re-verified by source, plus the sensitivity sweep exercises each | `EXECUTED`, `SYNTHETIC` |
| Incomplete window, gaps, stalls | period sweep (0.02 → 0.6 s) | `EXECUTED`, `SYNTHETIC` |
| Threshold sensitivity | static-floor, rate-floor and motion-ceiling sweeps | `EXECUTED`, `SYNTHETIC` |
| Disabled mode / gate / single use / TTL | covered by the integration and wiring suites | `EXECUTED` |
| Genuine/live real sample behaviour | requires a real subject and camera | **`NOT TESTED`** |
| Motionless genuine subject | requires a real person's jitter | **`NOT TESTED`** |
| Poor image quality, lighting, distance | requires real pixels | **`NOT TESTED`** |
| Spoof/attack categories (print, replay, moved print, mask, screen) | requires a defined attack set and consent | **`NOT TESTED`** |
| FAR / FRR | requires labelled presentations | **`NOT MEASURED`** |

No new attack category was introduced and the threat model was not expanded.

---

## 7. Metrics and measured results

### 7.1 What is measured, and what is not

| Metric | Status | Definition / basis |
|---|---|---|
| **M-04 False acceptance rate** | **`NOT MEASURED`** | numerator: non-genuine presentations ending `LIVE`; denominator: non-genuine presentations attempted. **Both counts are zero-available.** No attack set, no presentations, no labels. |
| **M-05a False rejection rate (decision)** | **`NOT MEASURED`** | genuine windows ending `SPOOF`/`UNKNOWN` over genuine windows attempted. No genuine windows exist outside synthetic geometry, which has no genuineness. |
| **M-05b False rejection rate (attendance)** | **`NOT MEASURED`** | requires a running composition and real users. |
| **GAR** | **`NOT MEASURED`** | derivable only from M-05a. |
| **Spoof detection rate** | **`NOT MEASURED`** | one synthetic condition (`static_sequence`) is exercised; that is a code-path result, not a detection rate over presentations. |
| M-01/M-02/M-03 decision rates | **`SYNTHETIC` only** | measured over invented inputs; they describe the algorithm, not a population. |
| M-08 processing latency | `HISTORICAL` | 22.85 µs/observation, 91.38 µs/window close (p50), from `tmp/p73_verify/`; **not re-measured**, and it is isolated, not in-loop. |
| M-09 window completion | **`SYNTHETIC`** | §7.3, §7.5 |
| M-10/M-11/M-12/M-13 | `EXECUTED` | covered by the 189 tests (reset completeness, TTL boundaries, single use, gate) |
| M-14 determinism | `EXECUTED` | covered by the suite; the sweep reproduced identically across runs |

**No accuracy, security or performance figure is claimed anywhere in this report.**

### 7.2 `static_ratio_floor` sweep — the decisive measurement

Synthetic 4-frame sequence, 0.2 s apart, face height 100 px, per-frame horizontal step shown in pixels (1 px = 0.01 face height). Fixture family held at `min_observations=3`, `min_window_s=0.30`, `max_motion_ratio=0.2`, `track_centroid_ratio=0.25`, `track_iou_floor=0.5`. `EXECUTED`, `SYNTHETIC`.

| `static_ratio_floor` | 0 px | 1 px | 2 px | 3 px | 5 px | 10 px | 20 px | 30 px |
|---|---|---|---|---|---|---|---|---|
| 0.0 | live | live | live | live | live | live | live | track_broken |
| **0.002 (fixture)** | **spoof** | **live** | live | live | live | live | live | track_broken |
| 0.005 | spoof | live | live | live | live | live | live | track_broken |
| 0.01 | spoof | live | live | live | live | live | live | track_broken |
| 0.02 | spoof | spoof | live | live | live | live | live | track_broken |
| 0.05 | spoof | spoof | spoof | spoof | live | live | live | track_broken |
| 0.1 | spoof | spoof | spoof | spoof | spoof | live | live | track_broken |

Reading, stated without extrapolation:

- At the fixture value the barrier between `SPOOF` and `LIVE` is **one pixel on a 100-pixel face**. Any real camera jitter, any hand tremor, any sensor noise exceeds that. Consequence: **the fixture family is permissive by construction** — a moving presentation (replay, moved print, mask) is `LIVE`, exactly as P7.2 predicted.
- Raising the floor to `0.05`–`0.1` inverts the trade: a genuine user must move more than 5–10 % of face height every frame to avoid `SPOOF`. That is the false-rejection regime, and nothing measures how much a real person moves.
- The required discriminator — the *distribution* of normalized displacement for genuine vs presented faces — **does not exist** in this repository. Without it, the floor cannot be calibrated; it can only be chosen.

### 7.3 Frame-period sweep — feasibility

12 frames maximum per window, step 3 px, fixture family. `EXECUTED`, `SYNTHETIC`.

| Period (s) | Effective fps | Decision | Observations | Span (s) |
|---|---|---|---|---|
| 0.02 | 50.0 | **none** | — | — |
| 0.05 | 20.0 | live | 7 | 0.30 |
| 0.10 | 10.0 | live | 4 | 0.30 |
| **0.1848** (P7.1 N=1 baseline) | 5.41 | live | 3 | 0.3696 |
| 0.25 | 4.0 | live | 3 | 0.50 |
| 0.30 | 3.33 | live | 3 | 0.60 |
| 0.40 | 2.5 | live | 3 | 0.80 |
| **0.5058 (P7.1 N=100 baseline)** | 1.98 | **unknown: frame_gap_exceeded** | 1 | 0.0 |
| 0.51 | 1.96 | unknown: frame_gap_exceeded | 1 | 0.0 |
| 0.60 | 1.67 | unknown: frame_gap_exceeded | 1 | 0.0 |

Two distinct failures are visible, and they were not previously measured:

1. **At 50 fps the window never decides** — every frame is dropped by `min_observation_interval_s = 0.02` (the gap equals the drop threshold). Burst coalescing is working as designed, but the design assumes the camera period exceeds the coalescing interval.
2. **At the measured N=100 period the window dies at the first gap.** `max_frame_gap_s = 0.5 < 0.5058`. Independently, the rate floor is unreachable there: sustained rate is `1/0.5058 = 1.977 Hz` against a floor of `2.0 Hz`, so even with a larger gap bound the window would close as `observation_rate_low`.

### 7.4 Effective-rate boundary

3 observations at 0.2 s → span 0.4 s → achieved rate exactly 5.0 Hz. `EXECUTED`, `SYNTHETIC`.

| `min_observation_rate_hz` | 0.5 | 1.0 | 2.0 | 4.0 | 5.2 | 5.5 | 10.0 |
|---|---|---|---|---|---|---|---|
| decision | live | live | live | live | unknown: observation_rate_low | unknown: observation_rate_low | unknown: observation_rate_low |

The comparison is `(count-1)/span < floor`, so equality passes — the 5.0 Hz point is accepted and the next tested value fails. The parameter is therefore a hard gate whose reachable set is bounded above by `1/T_period`.

### 7.5 Motion ceiling and continuity ordering

Fixture family (`max_motion_ratio=0.2`, `track_centroid_ratio=0.25`, IoU floor 0.5), 4 frames at 0.2 s. `EXECUTED`, `SYNTHETIC`.

| Step | Normalized displacement | Decision |
|---|---|---|
| 3 px | 0.03 | live |
| 5 px | 0.05 | live |
| 10 px | 0.10 | live |
| 19 px | 0.19 | live |
| 21 px | 0.21 | unknown: excessive_motion |
| 25 px | 0.25 | unknown: excessive_motion |
| 30 px | 0.30 | **unknown: track_broken** |

The measured ceiling sits between 0.19 and 0.21 as configured. At 30 px the **continuity** check refuses first (centroid ratio 0.25 / IoU), so the reported reason describes the track break, not the motion. This matters for any future diagnosis by reason code: `excessive_motion` under-reports large displacements because `track_broken` intercepts them.

### 7.6 Feasibility arithmetic across periods

Minimum observation count satisfying `count >= min_observations`, `span >= min_window_s`, `span <= max_window_s` and `rate >= min_observation_rate_hz`, computed for the fixture family. `EXECUTED` (arithmetic).

| Period | fps | First feasible count | Span | Rate | 3-frame streak possible? |
|---|---|---|---|---|---|
| 0.1848 | 5.41 | 3 | 0.3696 | 5.41 | yes |
| 0.25 | 4.0 | 3 | 0.50 | 4.0 | yes |
| 0.30 | 3.33 | 3 | 0.60 | 3.33 | yes |
| 0.3696 | 2.71 | 3 | 0.7392 | 2.71 | yes |
| **0.5058** | **1.98** | **none** | — | — | **no** |

At the N=100 period the fixture family admits **no** feasible window at all, independently of the gap bound. This confirms by measurement what P7.4.6 predicted structurally: the two bounds can each pass validation and still be jointly unsatisfiable.

---

## 8. Threshold / calibration assessment

| Question | Answer | Basis |
|---|---|---|
| Which values are justified by empirical evidence? | **None.** | no measured parameter anywhere |
| Which were owner-approved but not scientifically calibrated? | **None currently.** The approved artifact is the *protocol shape* (P7.4.6 Policy B: bounded count + min span + max gap + max window), not any number. Every number in P7.4.6 is `OWNER DECISION REQUIRED — MEASUREMENT REQUIRED`. | `HISTORICAL`, `VERIFIED` |
| Which are inherited assumptions? | The temporal `min_consistent_frames = 3` and `window_frames = 10` (`src/config.py`), explicitly labelled "initial engineering starting points… NOT calibrated" in their own docstring. | `SOURCE-REVIEWED` |
| Which remain hard-coded? | All 15 `LivenessConfig` fields are hard-coded *declarations with no value*. Nothing is hard-coded to a number anywhere in the product. | `SOURCE-REVIEWED` |
| Which lack evidence? | All 15. | — |
| Is the existing protocol sufficient for the target operating conditions? | **No.** It requires a measured frame-period distribution per device class and a displacement distribution from real genuine and presented faces. Neither exists. | P7.4.6 + §5.2 |
| Can the implementation be meaningfully calibrated with the available data? | **No.** The only real data is one subject's three stills. Calibration requires labelled temporal sequences. | §5 |
| Would additional permitted data or owner decisions be required? | **Yes, both**: (a) an authorized protocol with consented participants and a defined attack set, and (b) owner decisions on the acceptable false-reject/false-accept trade, since no data can choose it for them. | `PROPOSED` |

**Calibration status of the component as a whole: `UNCALIBRATED`.** Not "provisional", not "approximately tuned" — there is no configuration and no measurement. Passing 189 tests says the machine works; it says nothing about where its thresholds should sit.

**Nothing was changed.** No threshold, no default, no configuration instance, no `LIVENESS` constant.

---

## 9. Attack-scenario and known-limitations review

Each entry: (1) original claim, (2) available evidence, (3) evidence type, (4) status, (5) residual risk, (6) further validation needed.

| # | Original claim | Evidence now | Type | Status | Residual risk | More validation? |
|---|---|---|---|---|---|---|
| L-1 | Rigid static-image detection is limited: only a *genuinely motionless* presentation is `SPOOF` | §7.2 measures the exact boundary: at the fixture floor, 1 px of motion flips `SPOOF`→`LIVE`. Source has exactly one `SPOOF` producer. | `SYNTHETIC` + `SOURCE-REVIEWED` | **Confirmed, and stronger than documented** — the fixture family is effectively "any motion = LIVE" | A printed photo held by hand is expected `LIVE` | Yes — needs real prints and real hands |
| L-2 | Replay attacks are not reliably detected | No replay sample exists. Mechanism makes it certain: a video replay produces geometric variation inside the band. | `SOURCE-REVIEWED` (design), `NOT MEASURED` (empirical) | **Confirmed by construction; unverified empirically** | High: a replay is expected to authorize attendance | Yes — consented replay set |
| L-3 | Moved printed photos are not reliably detected | Same mechanism as L-2. | `SOURCE-REVIEWED`, `NOT MEASURED` | **Confirmed by construction** | High | Yes |
| L-4 | Mask / 3-D presentation limitations | No sample. A mask's geometry varies like a face's. | `SOURCE-REVIEWED`, `NOT MEASURED` | **Open, unquantified** | High | Yes |
| L-5 | Motionless genuine subjects are falsely rejected | §7.2 shows `SPOOF` requires *below* the floor; a genuinely still user necessarily falls there. | `SYNTHETIC` (arithmetic) + `SOURCE-REVIEWED` | **Confirmed as a necessary consequence**; rate unknown | Availability: a still user cannot check in | Yes — real subjects |
| L-6 | Missing / unreliable landmarks → `UNKNOWN` | Path verified: `landmarks_missing`, `landmarks_invalid` (count ≠ 5, outside slack box, degenerate eye pair). Real availability rate unknown. | `SOURCE-REVIEWED` + `EXECUTED` (tests) + `SYNTHETIC` | **Path confirmed; rate `NOT MEASURED`** | If the detector's 5-point set is often absent, attendance is denied | Yes — real frame landmark availability |
| L-7 | Temporal reset behaviour when liveness is disabled | `liveness_config=None` → no service, no observations, no reset coupling; the temporal verifier behaves exactly as pre-P7.3. | `SOURCE-REVIEWED` + `EXECUTED` (B-01/A-25 class tests) | **Confirmed** | none material | No |
| L-8 | Timing coupling between recognition and liveness observations | P7.4.6: the loop timestamps at read, so the liveness interval is the **whole previous frame's processing period**, recognition included. §7.3 measures the consequence. | `HISTORICAL` + `EXECUTED` (§7.3) | **Confirmed and quantified**: at the N=100 period no window is feasible | Denial of service for large enrollments | Partly done; needs device measurement |
| L-9 | Lack of real-world biometric calibration | §5, §7.1 | `EXECUTED` | **Confirmed: `NOT MEASURED`** | The stage's accuracy is unknown in both directions | Yes — the central blocker |
| L-10 | Stage is unreachable from shipped entry points | `tools/`: 0 references; `backend/`: 0 references; `run_live` default `None`. | `EXECUTED` (grep) | **Confirmed at HEAD** | No production protection *and* no production exposure | No (this is a design property) |
| L-11 | `min_observations < 3` makes attendance impossible | No validator enforces `>= 3`; the temporal verifier needs 3 matched frames inside one window and resets when a window opens. | `HISTORICAL` (P7.4.6) + `SOURCE-REVIEWED` | **Confirmed, still unguarded** | A plausible-looking config silently disables attendance | Proposal §12-R2 |
| L-12 | No real-frame liveness run has ever been executed | Confirmed: every test uses synthetic observations and doubles. | `EXECUTED` (suite composition) + `VERIFIED` | **Confirmed** | The component has never seen a face | Yes |

**Prohibited claims remain prohibited:** nothing here supports "spoof-proof", "anti-spoofing", "replay-resistant", "PAD", "biometric security", or any accuracy figure. The honest one-line scope from P7.4.1 still holds verbatim: *a still presentation that does not move may be rejected; a moving replay will not be.*

---

## 10. Runtime and integration validation

| Contract | Method | Result | Label |
|---|---|---|---|
| Recognition → liveness integration | source read of `run_live` ordering (detect → policy → quality → crop → recognize → **liveness observe** → verifier sync → gate → attendance) | order as documented; liveness never sees pixels | `SOURCE-REVIEWED` |
| `LIVE`/`SPOOF`/`UNKNOWN` handling | gate matrix tests + source | only `LIVE` + matching `track_id` + successful consumption allows attendance | `EXECUTED` + `SOURCE-REVIEWED` |
| Single-use `LIVE` | `consume_live` clears before returning; two-call test | `[True, False]`; state `IDLE` after first | `EXECUTED` |
| TTL expiration | boundary tests with injected monotone clock; non-finite/backwards/stalled guards | expires at the boundary as specified; a stalled clock bounded by frame time | `EXECUTED` |
| Track/window binding | `result.track_id == liveness.track_id` in the gate | stale result from a previous window is refused | `EXECUTED` |
| Temporal reset requirement | new window opening resets the verifier streak | verified by the wiring tests | `EXECUTED` |
| Missing frames / stalls / failures | `frame_gap_exceeded`, `window_timeout`, `internal_error` paths + §7.3 | measured: stalls beyond the gap bound kill the window | `EXECUTED`, `SYNTHETIC` |
| Liveness disabled mode | `liveness_config=None` parity tests | no service constructed; attendance identical to pre-P7.3 | `EXECUTED` |
| Attendance decision boundary | gate is the only attendance path; one `update`, one durable `process` | verified in source and tests | `SOURCE-REVIEWED` + `EXECUTED` |
| Failure isolation | exceptions → `UNKNOWN`; clock failure → refusal; capacity/bounded execution is in the eligibility path, not liveness | fail-closed everywhere | `SOURCE-REVIEWED` |
| Behaviour on a real camera | — | **`NOT TESTED`** (unauthorized) | — |

No camera was opened, no employee data was used, no attendance record was created or read.

---

## 11. Findings and severity assessment

| ID | Severity | Finding | Evidence |
|---|---|---|---|
| **F-P75-01** | **MEDIUM** | **No liveness configuration exists in the product.** 15 parameters, zero values, no default, no instance; CLI and backend have no liveness reference. The stage cannot run outside tests, so there is no deployed configuration whose behaviour could be calibrated or validated. | `SOURCE-REVIEWED`, `EXECUTED` |
| **F-P75-02** | **HIGH** (for the calibration objective) | **No liveness dataset of any kind.** FAR / FRR / GAR / spoof-detection rate are `NOT MEASURED`; the only real biometric data is one subject's three stills, unusable for temporal features and not authorized for this use. | `EXECUTED`, §5 |
| **F-P75-03** | **MEDIUM** | **`static_ratio_floor` is the sole FAR/FRR trade and is unmeasured.** At the fixture value the `SPOOF`/`LIVE` boundary is 1 px per 100 px of face, i.e. effectively "any motion is live". The displacement distribution that would justify any value does not exist. | `SYNTHETIC` §7.2 |
| **F-P75-04** | **MEDIUM** | **Timing parameters can be jointly unsatisfiable while passing validation.** Measured: at the P7.1 N=100 period (0.5058 s) the fixture family produces no decision — `frame_gap_exceeded` at the first gap, and the 2.0 Hz rate floor is unreachable (`1/0.5058 = 1.977`). No constructor invariant catches this. | `EXECUTED` §7.3, §7.6 |
| **F-P75-05** | **LOW** | **Very high frame rates disable the window.** At a 0.02 s period every frame is dropped by `min_observation_interval_s`; no decision is ever produced. `NOT MEASURED` for real devices, but the arithmetic is exact. | `SYNTHETIC` §7.3 |
| **F-P75-06** | **LOW** | **Reason codes under-report large motion.** At 30 px steps the continuity check refuses first, so the result is `track_broken`, not `excessive_motion`. Diagnostics by reason code will mis-attribute capture problems. | `SYNTHETIC` §7.5 |
| **F-P75-07** | **LOW** | **`min_observations < 3` is not rejected by any validator**, although it makes attendance structurally impossible (temporal streak needs 3 frames inside one window). | `SOURCE-REVIEWED` + `HISTORICAL` |
| **F-P75-08** | **INFO** | **189 liveness tests pass** in 8.80 s. This is evidence about the code, not about liveness accuracy; it must never be quoted as an accuracy result. | `EXECUTED` |
| **F-P75-09** | **LOW** | **Real biometric material with PII sits unencrypted under `data/`** (one subject: 3 stills, 1 embedding, full name in `employee.json`), with no consent artifact in the repository. Not used here; relevant to any future validation protocol. | `EXECUTED` |

No finding is a defect in the decision contract. F-P75-02 and F-P75-03 are the two that decide whether this feature can ever move beyond "uncalibrated deterrent".

---

## 12. Proposed remediation

**Nothing below is implemented. All items are `PROPOSED` and require explicit owner authorization.**

### R1 — Decide the calibration path (owner decision, no code)

*Finding:* F-P75-02, F-P75-03. *Minimum action:* choose between (a) an authorized consented validation study with a defined presentation protocol, (b) accepting the stage as a permanent uncalibrated deterrent that stays disabled, or (c) removing it. *Impacted code:* none. *Risk of acting:* a study carries privacy obligations; the other options accept a known limitation. **Recommendation: (b) until a study is authorized** — the stage being disabled is the current, safe state.

### R2 — Guard the parameter coupling (small source change)

*Finding:* F-P75-04, F-P75-07. *Proposed minimum change:* in `LivenessConfig.__post_init__`, add three invariants: `min_observations >= 3`, and a declared-period-relative check supplied by the caller (`max_frame_gap_s > declared_period`, `min_observation_rate_hz < 1/declared_period`), or, if no period is supplied, at minimum document the relation in the docstring and reject `min_observations < 3`.
*Impacted code:* `src/config.py` (`__post_init__`), `tests/test_liveness.py::test_config_rejects_each_invariant_violation`. *Risk:* rejects configurations that currently construct successfully — all existing fixtures use `min_observations=3`, so no test breaks, but it is still a behaviour change to a validated type and therefore needs authorization. *Not implemented.*

### R3 — Record the coupling in operations documentation (documentation only)

*Finding:* F-P75-04, F-P75-05. *Minimum action:* state that `max_frame_gap_s` must exceed the measured frame period and that `min_observation_interval_s` must be below it. *Impacted code:* none. *Not implemented* (belongs to the P8.4 documentation step).

### R4 — Reason-code fidelity for large motion (informational)

*Finding:* F-P75-06. *Proposed:* no change. The current ordering is correct (a broken track genuinely is broken); only the *diagnostic* interpretation needs the caveat. Recorded here so a future reader does not treat `excessive_motion` as a motion histogram.

---

## 13. Residual risks

1. **The feature's accuracy is unknown in both directions** while it is disabled. If it is enabled with any plausible configuration before calibration, it will admit moving replays (L-2, L-3) and reject still genuine users (L-5) at rates nobody has measured.
2. **The fixture-family numbers are seductive.** They are exact, they make tests deterministic, and they look like a working configuration. They are not: at `static_ratio_floor = 0.002` the barrier is one pixel, and at the N=100 period the family cannot decide at all.
3. **Parameter coupling is a silent failure mode.** A configuration can be constructed, pass every invariant, be enabled, and deny all attendance. F-P75-04 is measured, not hypothetical.
4. **Real landmark availability is unknown.** If the detector omits the 5-point set often, `UNKNOWN (landmarks_missing)` dominates and the stage becomes an attendance blocker rather than a deterrent.
5. **`data/` holds real biometrics and PII with no consent artifact**, which constrains any future study design.
6. **Documentation drift risk:** several older documents describe the component as if a configuration existed. Nothing in this checkpoint prevents a future reader from copying fixture values into a configuration; that is the single most likely way this codebase acquires a bad threshold.

---

## 14. Verification results and test counts

| Command | Result | Exit | Label |
|---|---|---|---|
| `pytest tests/test_liveness.py tests/test_liveness_integration.py tests/test_liveness_live_wiring.py tests/test_liveness_logging_privacy.py tests/test_temporal_verification.py -q` | **189 passed** in 8.80 s | 0 | `EXECUTED` |
| `python tmp/p7_5_liveness/measure_sensitivity.py` | ran to completion; JSON written | 0 | `EXECUTED` |
| static-floor sweep | 8 floors × 8 displacements = 64 decisions | — | `EXECUTED`, `SYNTHETIC` |
| period sweep | 10 periods | — | `EXECUTED`, `SYNTHETIC` |
| rate-floor sweep | 7 floors at a fixed 5.0 Hz achieved rate | — | `EXECUTED`, `SYNTHETIC` |
| motion-ceiling sweep | 7 step sizes | — | `EXECUTED`, `SYNTHETIC` |
| feasibility arithmetic | 5 periods | — | `EXECUTED` |
| `grep liveness tools/run_integration_demo.py` | 0 matches | — | `EXECUTED` |
| `grep -r liveness backend/` | 0 matches | — | `EXECUTED` |
| full test suite | **not run** — no source change to validate; the liveness-scoped suites cover the subject | — | `NOT TESTED` |

Sensitivity results are reproducible from the committed script and its JSON (`tmp/p7_5_liveness/sensitivity.json`); repeated runs produced identical output (`VERIFIED`).

---

## 15. Source change inventory and hashes

Baseline captured at HEAD `f8e2447`. **Every production and test file is unchanged.**

| File | SHA-256 | Status |
|---|---|---|
| `src/liveness.py` | `08cb323b30abaaf8a3221f3dbd4b6c8d470baafe9d9f6e504106212abbec69b8` | unchanged |
| `src/temporal_verification.py` | `bde415d5b42681b61f6ebce5959813f9395bbed9b3ec8e204e83a1356c76e115` | unchanged |
| `src/config.py` | `5b45c826acb19bcc52cd2d915ee5214dec9b5a42d86b829c4793488023b6fe93` | unchanged |
| `src/face_recognition.py` | `c5ce8d15f66bc327f035010e5b7cd482702f5617aea9d4cfb15b5b3f9b2be5f9` | unchanged |
| `tests/test_liveness.py` | `3ae0d6cf1474f54563f278ec12b08de0533146f9150bc424806d5d4810bb1745` | unchanged |
| `tests/test_liveness_integration.py` | `59c115861e78d798d3fc1c15887c83b6e728d5731b05be969ae81c580569ce5f` | unchanged |
| `tests/test_liveness_live_wiring.py` | `1aaad9f96dd18ad5a83e5a709167ee1366a33611292ba1851fed026cee11b282` | unchanged |
| `tests/test_liveness_logging_privacy.py` | `edd951778b152211907b5c5f559ed9323a05fb76aad4aa3aab94aaf65eaa7111` | unchanged |
| `tests/test_temporal_verification.py` | `e7b44555d2e6326160fa045feb2b23ce20f61e1f33f24d8adfbbd0bd86608ee8` | unchanged |

**Created by this checkpoint:** `docs/PHASE7_5_LIVENESS_CALIBRATION_AND_LIMITATIONS_VALIDATION_REPORT.md`, `tmp/p7_5_liveness/measure_sensitivity.py`, `tmp/p7_5_liveness/sensitivity.json`.

No threshold, default, configuration instance, dependency, attendance/recognition/DB/audit/RBAC/API/frontend file was touched.

---

## 16. Git and working-tree state

| Item | Value |
|---|---|
| Branch | `main` |
| HEAD at preflight | `f8e2447505870b201ce049a68fdff34475332869` |
| HEAD at end | unchanged |
| `git status --short` at preflight | `M tests/test_provision_negative_schema_cases.py`; `?? docs/PHASE7_4_15_…REPORT.md` |
| `git status --short` at end | the same two entries, plus this report and the two `tmp/p7_5_liveness/` artifacts |
| Pre-existing owner work | preserved byte-for-byte; the P7.4.15 test edit was **not** touched |
| Git writes | **none** |

---

## 17. Privacy and safety confirmation

- **No camera was opened.** No frame was captured, read or decoded. No image file was opened; only directory listings and JSON metadata were read.
- **No biometric processing:** the employee embedding was never loaded, no sample PNG was read, no similarity computation was run.
- **No employee attendance action:** nobody was checked in or out; no journal or database write occurred; no DB connection was made.
- **No external service:** nothing was uploaded, no network call was made.
- **Synthetic inputs only** for every measurement: invented integers for a box and five landmarks.
- **Person-level data touched:** one employee record's metadata (ID, name, timestamps, sharpness values) was read for inventory purposes. This report deliberately does **not** reproduce the name.
- **Nothing deleted:** no dataset, artifact, report, log or test material was removed. `data/` is untouched.
- **No destructive operation** of any kind.
- **No production-readiness claim is made.**

---

## 18. Final checkpoint disposition

**PASS WITH FINDINGS.**

The checkpoint's inventory, architecture review, limitation review, integration review and evidence assessment objectives are **complete and verified**: every one of the 15 parameters is inventoried as unconfigured, the decision contract is reconstructed from source, the 12 documented limitations are re-examined individually with their evidence type stated, and the integration gate is verified.

The **calibration objective is `INCONCLUSIVE`**. The stop condition "dataset provenance or permitted use cannot be established" is met: the only real biometric material in the repository is a single subject's three enrollment stills with no consent artifact, which cannot support any temporal liveness measurement. FAR, FRR, GAR and spoof-detection rate are therefore reported as **`NOT MEASURED`** — not estimated, not substituted with synthetic results, and not inferred from the 189 passing tests.

What this checkpoint adds beyond prior documentation is **measurement**: the `SPOOF`/`LIVE` boundary of the fixture family sits at one pixel per 100 pixels of face; the timing parameters are jointly unsatisfiable at the measured N=100 frame period, in two independent ways; a 50 fps input silently produces no decision at all; and large displacements are reported as `track_broken` rather than `excessive_motion`. These are properties of the configuration family, measured through the real service, and they are the concrete reasons a calibration decision cannot be made from the repository's current evidence.

No source, test, configuration or threshold was changed. Four remediation items are proposed in §12 and none is implemented.

**P7.6 has not been started. The owner-approved ten-step roadmap is unchanged. This checkpoint stops here for owner review.**

*Nothing in this report may be read as biometric security, liveness accuracy, or production-readiness evidence.*
