# Phase 7.2a — Threshold Calibration Design & Evidence Strategy

**Checkpoint:** P7.2a — Threshold Calibration Design & Evidence Strategy (design-only)
**Subject:** the existing Phase 7.3 basic-liveness component (`src/liveness.py`) and its
`LivenessConfig` (`src/config.py`)
**Authorization:** read-only inspection + this design document. No calibration, no
experiment, no threshold change, no code change, no biometric data.
**Git:** read-only — no stage/commit/push/fetch/checkout/reset/stash/clean/rebase.
**Date:** 2026-11-28
**Predecessor checkpoint:** P7.4.1 — `P7.4.1 VALIDATION PLAN — COMPLETE WITH FINDINGS`
**Companion reports:** `docs/PHASE7_2_LIVENESS_ARCHITECTURE.md`,
`docs/PHASE7_3_SOURCE_AUDIT_REPORT.md`, `docs/PHASE7_3_R1_AUDIT_REMEDIATION_REPORT.md`,
`docs/PHASE7_4_1_LIVENESS_VALIDATION_PLAN.md`

**Evidence legend used throughout**

| Tag | Meaning |
|---|---|
| **VERIFIED** | Checked twice, or checked against an independent record (hash, file, log) |
| **SOURCE-REVIEWED** | Established by reading the current source, not by running it |
| **HISTORICAL** | Asserted by an earlier accepted document, not re-derived here |
| **PROPOSED** | A plan, criterion or procedure that has not been executed or agreed |
| **NOT MEASURED** | A quantity for which no data exists; never to be estimated here |
| **NOT TESTED** | Behaviour that no test or run exercises |
| **ILLUSTRATIVE ONLY** | A worked example; not a project target, not a recommendation |

---

## 1. Executive summary

This document is a **design and evidence strategy** for a future, separately
authorized calibration of the basic geometry-based liveness component introduced in
Phase 7.3. It is strictly **design-only**: it specifies how each `LivenessConfig`
value would be measured, what evidence would be required to justify it, how
independent evaluation would be structured, and what must be decided by the owner
before any number is chosen. **No value is proposed, no sweep is run, no
threshold is changed, no camera is opened, and no biometric material is touched.**

The starting position, verified from source, is that **no liveness threshold has a
value anywhere in the repository** (`LivenessConfig` declares 15 fields with no
defaults and `src.config` exports no `LIVENESS` instance; `src/liveness.py`
contains no threshold constant). The component cannot run unless a caller supplies
an explicitly reviewed configuration. The constants that do appear in
`tests/test_liveness*.py` are **test fixtures** chosen to make arithmetic exact;
they are not recommendations and must not be copied into a configuration (carried
forward from P7.4.1 §12.1).

The design's three substantive conclusions:

1. **Contract verification comes first.** Calibration of a component whose
   contract is not yet formally evidenced (Level 1 of the P7.4.1 framework) is
   not meaningful. The software-contract matrix (P7.4.1 §8.1 A-01..A-25,
   B-01..B-15) must be executed and passed before any threshold is measured, and
   three open findings (AUD-06 mislabel, AUD-08 stalled clock, F-P741-08
   timing/threshold coupling) must be dispositioned, because each changes what can
   validly be measured.

2. **The most consequential parameter is `static_ratio_floor`.** It is the single
   value that determines whether a genuine but motionless or micro-moving user is
   rejected as `SPOOF` (P7.2 §15). Its calibration requires real human
   displacement distributions, not synthetic geometry, and it sets the false-reject
   rate directly. No other parameter has this one-to-one link to an availability
   outcome.

3. **Timing coupling is a first-class calibration constraint, not a
   post-hoc check.** The P7.1 baseline measures ≈184.8 ms/frame at N=1 (≈5.4 fps)
   and ≈505.8 ms at N=100 (≈2.0 fps). `max_frame_gap_s` below the real
   accepted-observation period invalidates **every** window (`frame_gap_exceeded`);
   `min_consistent_frames = 3` (`src/config.py:378`) must fit inside one window.
   A calibration that ignores this silently disables attendance rather than
   weakening it (F-P741-08). These couplings are carried into §5 and §10 as
   mandatory checks.

**Checkpoint result: `P7.2a CALIBRATION DESIGN — COMPLETE WITH FINDINGS`** (§20).
No experiment was run; no value was chosen; no biometric data was accessed.

---

## 2. Scope and authorization

### 2.1 Authorized in this checkpoint

Read-only inspection of source, tests, configuration and documentation; threshold
dependency analysis; parameter sensitivity design; calibration methodology design;
proposed statistical evaluation framework; risk analysis; test protocol design;
proposed sample requirements and limitations; documentation of recommendations;
creation of this single calibration design report.

### 2.2 Explicitly not authorized and not performed

No source, configuration or test modification. No threshold or configuration
value change. No parameter sweep, optimization or calibration execution. No
genuine-person or spoof-person experiment. No camera access. No collection,
capture, storage, inspection or processing of biometric data (images, crops,
embeddings, landmark sets from real faces, employee records). No use of employee
attendance data for calibration. No enabling of the liveness stage. No attendance
logic, journal, database, Docker or `.env` change. No dependency install/upgrade.
No Git write of any kind (stage/commit/push/pull/fetch/switch/reset/stash/clean/
rebase/amend).

### 2.3 Deliberate non-goals

* This document proposes **no** threshold values, ranges or "reasonable defaults".
  Selecting values without data would repeat the error P7.2/P7.3 refused to make.
* It does not propose a stronger liveness architecture (texture, depth,
  challenge-response, device attestation). That is Phase 7.5+ territory.
* It does not propose methods to defeat or bypass the component.
* It does not declare the project calibration-ready (§12 and §20 state this
  explicitly).

---
## 3. Preflight and drift findings

### 3.1 Repository identity and state

| Item | Value | Tag |
|---|---|---|
| Repository root | `C:\Users\olibe\Desktop\AI-Powered-Visual-Attendance-System` | **VERIFIED** |
| Project identity | AI-Powered Visual Attendance System (CV attendance pipeline + FastAPI backend + web dashboard) | **VERIFIED** |
| Branch | `main` | **EXECUTED** |
| HEAD at checkpoint start | `161d869adaae90b30020cf42de218b287fb87f02` — "Add  CV pipeline baseline benchmark tool and results" | **EXECUTED** |
| HEAD at checkpoint end | `161d869adaae90b30020cf42de218b287fb87f02` — unchanged | **EXECUTED** |
| Git writes performed | none | **VERIFIED** |

### 3.2 Pre-existing workspace modifications (not repaired)

The working tree carried uncommitted changes from the prior P7.4.1 checkpoint at
the start of this checkpoint. These are recorded, not repaired, and were not
touched by this checkpoint:

| Path | State | Origin |
|---|---|---|
| `DEVELOPMENT_STATUS.md` | modified (tracked) | P7.4.1 status entry |
| `PROJECT_PLAN.md` | modified (tracked) | P7.4.1 plan entry |
| `docs/PHASE7_4_1_LIVENESS_VALIDATION_PLAN.md` | untracked | P7.4.1 deliverable |

This checkpoint adds exactly one new untracked file:
`docs/PHASE7_2A_THRESHOLD_CALIBRATION_DESIGN.md`. No other file is created,
modified, staged or committed. `DEVELOPMENT_STATUS.md`, `PROJECT_PLAN.md` and
`README.md` are deliberately left untouched per §16 of the brief.

### 3.3 Source-baseline drift check

The accepted P7.3-R1 baseline digests (recorded in the P7.4.1 plan §3.2) were
re-compared against the current files:

| File | Baseline digest (MD5) | Current digest (MD5) | Result |
|---|---|---|---|
| `src/liveness.py` | `040131db75693022abf03a1d46fd7f78` | `040131db75693022abf03a1d46fd7f78` | **identical** |
| `src/config.py` | `3d9b0d36a8ef0e1e70550cc3e45b2da3` | `3d9b0d36a8ef0e1e70550cc3e45b2da3` | **identical** |
| `src/integration_demo.py` | `622c4401ad652b5e5bb26f1b72d8743a` | `622c4401ad652b5e5bb26f1b72d8743a` | **identical** |

**Assessment: no material drift.** The accepted P7.3-R1 implementation is the
byte-identical content now committed. The audit's line references remain valid
and are reused below. HEAD advanced `a5bc129` → `161d869` between P7.3-R1 and
P7.4.1 by committing the reviewed content (recorded as F-P741-01, informational);
no source content changed.

### 3.4 Sources read for this checkpoint

`src/liveness.py` (1,093 lines, in full); `src/config.py` (LivenessConfig
504–669, TemporalVerificationConfig 362–415); `src/integration_demo.py`
(`run_live`, `_liveness_observation`, `_apply_liveness_result`,
`_record_liveness_rejection`, `_liveness_allows_attendance`); `src/quality.py`,
`src/face_detection.py` (contracts); tests `test_liveness.py`,
`test_liveness_live_wiring.py`, `test_liveness_integration.py` (structure only,
not executed); `docs/PHASE7_1_CV_BASELINE_REPORT.md`,
`docs/PHASE7_2_LIVENESS_ARCHITECTURE.md`,
`docs/PHASE7_3_LIVENESS_IMPLEMENTATION_REPORT.md`,
`docs/PHASE7_3_SOURCE_AUDIT_REPORT.md`,
`docs/PHASE7_3_R1_AUDIT_REMEDIATION_REPORT.md`,
`docs/PHASE7_4_1_LIVENESS_VALIDATION_PLAN.md`. No camera, model, biometric or
attendance data was opened.

---

## 4. Verified parameter inventory

All 15 `LivenessConfig` fields are declared at `src/config.py:523–569` inside
`LivenessConfig` (`src/config.py:504`), with invariants at
`src/config.py:571–669`. Decision boundaries live in `src/liveness.py`
(`_observe` at `:822–1000`, `_expire` at `:1059–1085`, `_continuity_holds` at
`:518–556`, `_geometry_plausible` at `:488–516`, `_identity_refusal` at
`:1002–1018`). Verified against the digest-identical audited source.

Every field's **current value is `not configured`** (TBD). There is no default,
no project-wide instance, and no `LIVENESS` constant exported by `src.config`.
The fixture values used in `tests/test_liveness*.py` are **test fixtures**, not
recommendations, and are not reproduced here as candidate values.

### 4.1 User-configurable parameters (LivenessConfig)

| # | Parameter | Current value | Source | Purpose | Unit | Dependency | Decision influence | Too permissive risk | Too strict risk | Evidence required | Synthetic eval? | Human eval? | Status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `min_observations` | **not configured** (TBD) | `config.py:523` | Minimum valid observations inside one window before any `LIVE`/`SPOOF` decision | count (int, ≥2) | `max_observations`, `min_window_s`, `min_observation_rate_hz`, `max_window_s` | `count < min` → no decision (`None`, still collecting); below 2 impossible by construction | A decision from too little evidence; spoof acceptance | Windows never complete at achievable fps; denial | Reachability at the measured ~2–5 fps; displacement distribution | Yes (reachability arithmetic) | No for the path; yes for the rate | Provisional / unvalidated |
| 2 | `max_observations` | **not configured** (TBD, P7.2 §15 suggests ~2–3× min) | `config.py:526` | Hard cap on retained observations in one window (bounded memory) | count (int) | `min_observations` (must be ≥) | Only caps the deque; never grants credit | Larger memory footprint (still bounded) | Window truncation before completion; denial | Memory measurement; window sizing | Yes (memory) | Partly | Provisional / unvalidated |
| 3 | `min_window_s` | **not configured** (TBD) | `config.py:530` | Minimum temporal span before a decision; prevents a burst of frames deciding | seconds (float, >0) | `min_observation_interval_s` (< min), `max_window_s` (≥), `max_frame_gap_s` (≤ max) | `span < min` → no decision | Decision from a very short sequence | Unattainable with slow frames; denial | Frame-period distribution; reachability | Yes (time arithmetic) | No for arithmetic; yes for real periods | Provisional / unvalidated |
| 4 | `max_window_s` | **not configured** (TBD) | `config.py:534` | Hard window duration; exceeding it without meeting minima yields `UNKNOWN` | seconds (float, >0) | `min_window_s` (≤), `max_frame_gap_s` (≤), AUD-14 (≥3 matched frames) | `span > max` → `UNKNOWN (window_timeout)` (equality accepted) | A window can drag; slower feedback; stale evidence | Premature timeouts; false rejects | Frame-period distribution; reachability of 3 matched frames | Yes (time arithmetic) | Partly | Provisional / unvalidated |
| 5 | `min_observation_interval_s` | **not configured** (TBD) | `config.py:537` | Burst coalescing; observations closer than this are dropped entirely (no evidence, no timing credit) | seconds (float, ≥0) | `min_window_s` (must be <) | `gap < min` → frame dropped, no count credit | Duplicate frames inflate count → easier `LIVE` | All frames dropped; no window; denial | Real frame-period distribution; burst behaviour | Yes (arithmetic) | Partly (needs a real period) | Provisional / unvalidated |
| 6 | `max_frame_gap_s` | **not configured** (TBD) | `config.py:540` | Maximum gap between two accepted observations; longer gap breaks sequence continuity | seconds (float, >0) | `max_window_s` (≤); real accepted-observation period (must exceed) | `gap > max` → `UNKNOWN (frame_gap_exceeded)` (equality accepted) | A stalled sequence still counts (false accept path) | **Every window invalidated** if below the real frame period (F-P741-08) | Measured period distribution (≈185–506 ms) | Yes (arithmetic) | **Yes — must exceed worst real period** | Provisional / unvalidated |
| 7 | `min_observation_rate_hz` | **not configured** (TBD) | `config.py:544` | Minimum effective observation rate `(count-1)/span` at decision time | Hz (float, >0) | `min_observations`, `min_window_s`, real fps | `(count-1)/span < min` → `UNKNOWN (observation_rate_low)` (equality accepted) | Sparse sequences treated as evidence | Unreachable on slow hardware; denial | Frame-period distribution at target device | Yes (arithmetic) | Partly | Provisional / unvalidated |
| 8 | `static_ratio_floor` | **not configured** (TBD) | `config.py:548` | Staticness floor (fraction of face height); a complete window whose max normalized displacement stays **below** this is the single accepted `SPOOF` condition | ratio (float, ≥0) | `max_motion_ratio` (floor ≤ ceiling) | `max_disp < floor` → `SPOOF (static_sequence)` (strict) | Still presentations pass → **false accepts** | Genuine users rejected → **false rejects** (most consequential value, P7.2 §15) | Real displacement distribution for genuine and still presentations | Arithmetic only | **Yes — the most consequential value** | Provisional / unvalidated |
| 9 | `max_motion_ratio` | **not configured** (TBD) | `config.py:551` | Excessive-motion ceiling (fraction of face height); above this the sequence is `UNKNOWN` | ratio (float, ≥0) | `static_ratio_floor` (floor ≤ ceiling) | `max_disp > max` → `UNKNOWN (excessive_motion)` (strict) | Fast motion treated as evidence | Normal motion rejected; false rejects | Real displacement distribution | Yes (arithmetic) | Yes | Provisional / unvalidated |
| 10 | `track_centroid_ratio` | **not configured** (TBD) | `config.py:554` | Track-continuity bound: maximum face-centroid displacement per accepted observation | ratio (float, ≥0) | IoU and scale-drift siblings; `_continuity_holds` | `centroid_gap > ratio` → `UNKNOWN (track_broken)` (strict) | Unrelated faces treated as one track (evidence mixing) | Head turns break the window; false rejects | Real centroid-jitter distribution | Yes (arithmetic) | Yes | Provisional / unvalidated |
| 11 | `track_iou_floor` | **not configured** (TBD, 0..1) | `config.py:557` | Track-continuity bound: minimum bounding-box IoU between consecutive accepted observations | ratio (float, [0,1]) | centroid and scale-drift siblings | `iou < floor` → `UNKNOWN (track_broken)` (strict) | Cross-face evidence mixing | Jitter breaks the window; false rejects | Real box-stability distribution | Yes (arithmetic) | Yes | Provisional / unvalidated |
| 12 | `track_scale_drift` | **not configured** (TBD) | `config.py:560` | Track-continuity bound: maximum change in inter-ocular distance per accepted observation | ratio (float, ≥0) | centroid and IoU siblings | `drift > bound` → `UNKNOWN (track_broken)` (strict) | Scale change unnoticed | Distance changes break the window; false rejects | Real inter-ocular-drift distribution | Yes (arithmetic) | Yes | Provisional / unvalidated |
| 13 | `landmark_box_slack` | **not configured** (TBD) | `config.py:563` | Single-frame structural plausibility slack: landmarks must lie within the box expanded by this fraction of its own width/height | ratio (float, ≥0) | `_geometry_plausible`; `_LANDMARK_COUNT` | landmark outside slack-expanded box → `UNKNOWN (landmarks_invalid)` (inclusive bounds) | Implausible geometry accepted (false evidence) | Valid landmarks rejected under jitter (false rejects) | Real landmark-in-box distribution | Yes (arithmetic) | Yes | Provisional / unvalidated |
| 14 | `live_ttl_s` | **not configured** (TBD, "short") | `config.py:566` | Lifetime of a `LIVE` result: single-use and expires, so a stale positive result can never authorize a later decision | seconds (float, >0) | frame period; gate latency; `terminal_ttl_s` | `clock - live_at > ttl` → expired (equality consumable) | Stale positive authorization (security) | `LIVE` expires before the gate reads it (denial) | Gate latency distribution; frame period | Yes (arithmetic) | Partly | Provisional / unvalidated |
| 15 | `terminal_ttl_s` | **not configured** (TBD) | `config.py:569` | Lifetime of an unconsumed terminal `SPOOF`/`UNKNOWN` result before returning to `IDLE` | seconds (float, >0) | `live_ttl_s`; frame period | `clock - terminal_at > ttl` → `IDLE` (equality retained) | Stale answer lingers; repeated decisions | Repeated decisions for one sequence | Frame period; retry cadence | Yes (arithmetic) | Partly | Provisional / unvalidated |

### 4.2 Internal decision thresholds and constants (not part of LivenessConfig)

These are not user-configurable liveness parameters but materially affect liveness
decisions or its coupling with the rest of the pipeline. Omitting them from the
inventory would make the dependency analysis in §5 incomplete.

| # | Constant | Current value | Source | Purpose | Unit | Dependency / influence | Synthetic eval? | Human eval? | Status |
|---|---|---|---|---|---|---|---|---|---|
| 16 | `_LANDMARK_COUNT` | 5 (fixed) | `liveness.py` (module constant) | Canonical 5-point landmark set required for plausibility | count | `_geometry_plausible`, `_continuity_holds` eye-distance; YuNet contract | Yes | No | Fixed by detector contract |
| 17 | `MATCHED_STATUS` | `"matched"` | `liveness.py` (module constant, duplicated to avoid recognition import) | Recognition status value the observation contract expects; drift-guarded by test | string | `_identity_refusal` | Yes | No | Fixed by recognition contract |
| 18 | `TemporalVerificationConfig.min_consistent_frames` | 3 (default) | `config.py:378` | Consecutive consistent `MATCHED` frames required for a `VERIFIED` identity | count | AUD-14: must fit inside one liveness window | Yes (arithmetic) | Partly | Provisional (existing default) |
| 19 | `TemporalVerificationConfig.window_frames` | 10 (default) | `config.py:382` | Bounded recognition evidence retained by the verifier | count | Not directly coupled to liveness | Yes | No | Provisional (existing default) |
| 20 | Quality thresholds (`min_sharpness` 50.0, brightness 40–220, `min_face_size_px` 80, `pose_yaw_tolerance` 0.15, `pose_pitch_tolerance` 0.35, `pose_policy` "optional") | existing defaults | `config.py` (QualityConfig) | Upstream gate that decides which frames reach liveness; `UNKNOWN` rate is dominated by it | mixed | M-06/M-07; liveness receives only accepted faces | Yes (path) | Yes (rates) | Existing, explicitly provisional |
| 21 | Detector confidence | 0.5 | `config.py` (FaceProcessingConfig) | Detection floor; affects whether landmarks exist at all | ratio | M-07 landmark availability | Yes (path) | Yes (rates) | Existing, explicitly provisional |
| 22 | `REASON_VARIATION_OBSERVED` … `REASON_INTERNAL_ERROR` (19 codes) | stable strings | `liveness.py` | Machine-readable outcome vocabulary; reason-code distributions are a metric input | string | M-03 breakdown; biased by AUD-06 | Yes | No | Fixed vocabulary (additive-only) |

### 4.3 Configuration invariants enforced at construction (src/config.py:571–669)

These constraints travel with any calibration and must be checked for every
candidate set; an invalid set fails at startup rather than mid-run:

* `min_observations >= 2`; `max_observations >= min_observations`.
* `min_window_s <= max_window_s`; `max_frame_gap_s <= max_window_s`.
* `min_observation_interval_s < min_window_s` (otherwise the window can never fill).
* `static_ratio_floor <= max_motion_ratio` (otherwise no sequence could ever be `LIVE`).
* `track_iou_floor` in `[0, 1]`; all float fields finite and non-negative (or strictly
  positive where listed); `min_observation_rate_hz > 0`.

A calibration that produces a set violating any of these is not a calibration
result; it is a construction error and must be rejected before measurement.

---

## 5. Parameter dependency matrix

Interactions that make a threshold appear reasonable in isolation but fail when
combined with another parameter. All entries are derived from source logic only;
no code was run to test combinations.

| # | Parameter A | Parameter B | Dependency | Potential conflict | Evaluation requirement |
|---|---|---|---|---|---|
| 1 | `min_observations` | `min_window_s` | Both gate the decision point (`count >= min` AND `span >= min`) | A high count with a short span is unreachable; a low count with a long span admits bursts | Joint reachability at the real frame period |
| 2 | `min_observations` | `min_observation_rate_hz` | Rate is `(count-1)/span`; minima interact | Meeting count and span while failing rate yields `UNKNOWN (observation_rate_low)` | Joint reachability; rate floor must be ≤ achievable rate |
| 3 | `min_window_s` | `max_window_s` | `min <= max` enforced | A min near max leaves almost no decision band; timeouts dominate | Joint reachability and timeout rate |
| 4 | `max_frame_gap_s` | `max_window_s` | `gap <= max` enforced | Gap bound below the real period invalidates every window (F-P741-08) | Gap bound must exceed worst real accepted-observation period (≈506 ms at N=100) |
| 5 | `max_frame_gap_s` | real frame period (P7.1) | Gap bound vs. measured period | If gap < period, **every** window terminates `frame_gap_exceeded` | Period distribution must be measured first (P7.1: ≈184.8 ms N=1, ≈505.8 ms N=100) |
| 6 | `min_observation_interval_s` | `min_window_s` | `interval < min` enforced | If interval is too large, all frames are dropped; if too small, bursts inflate count | Real burst behaviour and period distribution |
| 7 | `static_ratio_floor` | `max_motion_ratio` | `floor <= ceiling` enforced | If floor ≈ ceiling, no sequence can be `LIVE` (empty band) | Displacement distribution must leave a non-empty band |
| 8 | `static_ratio_floor` | real landmark jitter | Floor vs. noise floor | A noise floor above the floor makes `SPOOF` unreachable; below it makes `LIVE` unreachable for still users | Real displacement distribution for genuine and still presentations |
| 9 | `static_ratio_floor` | `max_motion_ratio` (user motion) | Band defines `LIVE` | Fast motion → `UNKNOWN (excessive_motion)`; slow motion → `SPOOF` | Real user-motion displacement distribution |
| 10 | `live_ttl_s` | frame period / gate latency | TTL must outlive the pipeline's own decision latency | A TTL shorter than the frame period expires `LIVE` before the gate reads it | Gate latency distribution |
| 11 | `live_ttl_s` | `terminal_ttl_s` | Both are safety nets | Inconsistent lifetimes create windows where a stale terminal answer or a stale `LIVE` can be observed | Consistent, defensible lifetime policy |
| 12 | `max_observations` | `min_observations` | Cap must accommodate the window | A cap below the required count truncates before completion | Window sizing from period and rate |
| 13 | `min_consistent_frames` (temporal, =3) | `max_window_s` (liveness) | AUD-14: 3 matched frames must fit inside one liveness window | If the window cannot admit 3 matched frames, attendance is impossible (denial) | Window must admit ≥3 matched frames at the real period (≈0.55 s at N=1, ≈1.5 s at N=100) |
| 14 | `track_centroid_ratio` / `track_iou_floor` / `track_scale_drift` | real head motion and jitter | Continuity bounds | Too tight → `track_broken` on normal motion; too loose → evidence mixing across faces | Real continuity distributions (centroid, IoU, inter-ocular drift) |
| 15 | `landmark_box_slack` | real landmark-in-box distribution | Plausibility slack | Too tight → `landmarks_invalid` under jitter; too loose → implausible geometry accepted | Real landmark-in-box distribution |
| 16 | AUD-08 stalled clock | `live_ttl_s` / `terminal_ttl_s` | Expiry uses `clock - anchor > ttl` | A stalled or backwards clock never expires an unconsumed `LIVE` | Monotone-clock assumption must be stated (§7.4 of this doc) |
| 17 | AUD-06 mislabel | `quality_rejected` reason code | Face-count policy rejection with one detection is labelled `quality_rejected` | Reason-code distributions (M-03) are biased until AUD-06 is dispositioned | Disposition before reason-code metrics are reported |

### 5.1 Impossible or infeasible combinations (source-level logic only)

These are ruled out by `LivenessConfig.__post_init__` or by the pipeline's
measured behaviour; no code was run:

* `min_observations < 2` — rejected at construction (one observation cannot
  evidence variation).
* `max_observations < min_observations` — rejected.
* `min_window_s > max_window_s` — rejected.
* `max_frame_gap_s > max_window_s` — rejected.
* `min_observation_interval_s >= min_window_s` — rejected (the window can never
  fill).
* `static_ratio_floor > max_motion_ratio` — rejected (no sequence could ever be
  `LIVE`).
* `track_iou_floor` outside `[0, 1]` — rejected.
* Any non-finite float field — rejected.
* `max_frame_gap_s` below the real accepted-observation period — not rejected at
  construction, but makes attendance impossible (F-P741-08); this is the
  **silent-disable** failure mode and is the most dangerous combination because
  it passes validation and denies every user.
* `min_consistent_frames = 3` not fitting inside `max_window_s` at the real period
  — not rejected at construction, but makes attendance impossible (AUD-14).
* `live_ttl_s` shorter than the pipeline's decision latency — not rejected at
  construction, but expires `LIVE` before the gate reads it.
* `static_ratio_floor` at or above the genuine-user displacement noise floor —
  not rejected at construction, but makes `SPOOF` unreachable for still users
  (false rejects) or makes `LIVE` unreachable (false rejects on the other side).

---

## 6. Calibration methodology proposal

No execution is described here; only the structure of a future authorized
calibration, organized so it can be reviewed and approved before any data is
collected.

### Step 1 — Contract verification (before any measurement)

Establish that the implementation correctly enforces its intended decision contract
before attempting to calibrate anything. This is P7.4.1 Level 1 (software
correctness) plus the open findings:

* Software-contract matrix: P7.4.1 §8.1 (A-01..A-25) and §8.2 (B-01..B-15)
  executed as a machine-readable harness, with per-case JSON evidence, a
  configuration digest, and an environment record. Pass criterion: 100 % pass, or
  every deviation explained.
* Open findings to disposition **before** calibration:
  * **AUD-06** (face-count policy rejection mislabelled `quality_rejected`) —
    before any reason-code metric (M-03) is reported. Either fix or document the
    caveat in every report.
  * **AUD-08** (stalled/backwards clock never expires an unconsumed `LIVE`) —
    before any TTL claim under a non-monotone clock. Either restrict claims to
    monotone clocks or obtain authorization to change the comparison.
  * **F-P741-08** (timing/threshold coupling) — before any threshold selection;
    the gap bound and the 3-frame-in-window constraint must be checked for every
    candidate set.
  * **AUD-01** (real `run_live` wiring never executed) and **AUD-05** (no
    exact-boundary tests) — before Level 1 is declared achieved.

### Step 2 — Define objectives (separate, not jointly optimizable)

* **Reduce false acceptance** (M-04): fewer non-genuine presentation windows
  ending `LIVE`. Dominated by `static_ratio_floor` and the band.
* **Reduce false rejection** (M-05a/M-05b): fewer genuine windows ending
  `SPOOF` or `UNKNOWN`. Dominated by `static_ratio_floor`, the continuity bounds,
  and the quality gate.
* **Reduce `UNKNOWN` outcomes** (M-03): fewer windows with insufficient/invalid/
  interrupted evidence. Dominated by `min_observations`, `min_window_s`,
  `max_frame_gap_s`, `min_observation_rate_hz`, and upstream quality.
* **Preserve reliable attendance operation**: attendance remains reachable at the
  measured frame periods (AUD-14, F-P741-08).
* **Maintain acceptable latency**: time-to-`LIVE` within a stated budget.

These objectives conflict: tightening `static_ratio_floor` reduces false accepts
but increases false rejects; loosening `max_frame_gap_s` improves reachability but
admits stalled sequences. **They cannot all be optimized simultaneously**, and the
owner must state the priority order (D1).

### Step 3 — Define the evaluation population

A future dataset must account for, at minimum:

* Different users (motion habits, face geometry, skin tone, age).
* Different facial movement patterns (normal, exaggerated, deliberate stillness,
  micro-motion).
* Different lighting and camera conditions (daylight, indoor, backlit, low light;
  ≥2 devices where available).
* Different camera frame rates and resolutions (5/10/15/30 fps; 1280×720 and
  640×360).
* Motion variability and landmark stability (jitter magnitude is
  device-dependent).
* Genuine motionless users (the principal availability risk).
* Observation interruptions (face leaves, stall, dropped frames).

No such data is collected or accessed in this checkpoint.

### Step 4 — Data separation

Proposed future separation, with **no reuse** of samples across roles:

* **Development data** — used to explore behaviour and build the harness; never
  used to claim performance.
* **Calibration data** — used to select parameter values.
* **Validation data** — used to assess candidate configurations after selection;
  must be disjoint from calibration data.
* **Final held-out test data** — used once, for the final report; never used for
  selection or tuning.

Reusing the same samples to both tune and claim performance would invalidate any
reported rate. This separation is a precondition for D5.

### Step 5 — Calibration procedure (high level, no execution)

1. Fix the software baseline (contract tests pass; findings dispositioned).
2. Measure the **frame-period distribution** on the target device(s) before
   touching any threshold (P7.1 methodology, extended).
3. Measure the **displacement distribution** (max normalized displacement per
   window) for genuine users under normal, exaggerated, and deliberately
   motionless conditions, and for still presentations.
4. Measure the **continuity distributions** (centroid displacement, IoU,
   inter-ocular drift) under normal motion, head turns, and jitter.
5. Measure the **landmark availability and in-box distributions**.
6. Propose candidate parameter sets with **evidence attached to each value** (which
   distribution, which percentile, which rationale).
7. Review candidate sets against the trade-off framework (§9) and the timing
   constraints (§10) before any owner approval.
8. Record everything: software version, configuration version, environment, test
   protocol version, dataset composition, execution metadata, metric definitions,
   deviations, results, reviewer approval.

### Step 6 — Independent evaluation

Final performance is assessed on data **not** used to select the parameters
(validation + held-out sets), by a reviewer who did not perform the calibration,
using the metrics in §7 with their stated limitations. The evaluation reports
per-mechanism outcomes, not a single aggregate rate.

### Step 7 — Reproducibility

Every future evaluation records: software version (commit digest), configuration
version (config digest), environment (OS, CPU, Python, OpenCV, NumPy, model
digests), test protocol version, dataset composition (participant/condition
counts), test execution metadata (clocks, harness version), metric definitions,
deviations, results (counts, rates, reason-code distributions), and reviewer
approval. These are the same fields P7.4.1 §11.2 and §13 Level 2 require.

---

## 7. Metrics and definitions

Every metric below carries numerator, denominator, unit of analysis,
interpretation, what it does **not** measure, required data, and current status.
Undefined quantities are marked **NOT MEASURED**; none is estimated. A **window**
is one observation sequence handled by one `LivenessService` instance; a
**decision attempt** is one window reaching a terminal result. Rates are per
decision attempt, never per frame (frames are not independent observations of the
same phenomenon).

### 7.1 Decision-outcome metrics

| ID | Metric | Numerator | Denominator | Unit of analysis | What it measures | What it does not measure | Required data | Current status |
|---|---|---|---|---|---|---|---|---|
| M-01 | LIVE decision rate | Windows ending `LIVE` | Windows reaching a decision | window | Share of completed evidence windows producing a positive result, for a defined input population | Genuineness; meaningless without a defined population | Synthetic sequences or controlled sessions | **NOT MEASURED** (synthetically exercisable) |
| M-02 | SPOOF decision rate | Windows ending `SPOOF` | Windows reaching a decision | window | Share of windows whose max normalized displacement stayed below `static_ratio_floor` while structurally plausible | Attack-detection rate (one condition only; capture failures excluded by design) | Synthetic or controlled sessions | **NOT MEASURED** |
| M-03 | UNKNOWN decision rate | Windows ending `UNKNOWN` | Windows reaching a decision | window | Share of windows with insufficient/invalid/interrupted/ambiguous evidence; split by `reason_code` | Root cause without AUD-06 disposition (reason-code bias) | Synthetic or controlled sessions | **NOT MEASURED** |
| M-06 | Failure-to-acquire / invalid-observation rate | Frames reported as rejected (face lost, multiple faces, quality rejected) or invalid (missing/invalid landmarks) | Frames submitted to the pipeline | frame | Share of frames that cannot contribute evidence | Liveness behaviour (dominated by upstream quality gate and detector) | Real or synthetic frames | **Partly** — paths exercisable synthetically; realistic rates need a camera |
| M-07 | Landmark availability rate | Frames whose detection carried 5 valid landmarks | Frames with an accepted detection | frame | Whether the 5-point contract is populated in this deployment | Liveness behaviour (detector-dependent) | Real frames | **NOT MEASURED** on real frames |
| M-09 | Observation-window completion rate | Windows reaching a terminal decision | Windows opened | window | Whether windows actually complete rather than being invalidated or timing out | — | Synthetic or controlled sessions | **NOT MEASURED** |
| M-10 | Reset correctness | Scripted reset events producing `IDLE` with zero residual observations, displacement, identity reference, anchors, and an incremented track counter | Scripted reset events | reset event | Whether invalidation truly discards credit | — | Synthetic tests (state introspection available: `state`, `observations`, `track_id`) | **NOT TESTED** (testable synthetically) |
| M-14 | Decision consistency / repeatability | Runs of an identical input sequence producing byte-identical result tuples | Repeated runs | run | Determinism of the component for a fixed sequence | Timing determinism (timestamps are inputs) | Synthetic sequences | **NOT MEASURED** (testable) |

### 7.2 Security metrics

| ID | Metric | Numerator | Denominator | Unit of analysis | What it measures | What it does not measure | Required data | Current status |
|---|---|---|---|---|---|---|---|---|
| M-04 | False Acceptance Rate (FAR) | Non-genuine presentation windows ending `LIVE` | Non-genuine presentation windows attempted | window (presentation attempt) | Rate at which an attack is not rejected | Anything without a defined attack set, presentation protocol, and ground truth per attempt | Defined attack set + consented presentations | **NOT MEASURED** |
| M-05a | False Rejection Rate, decision (FRR_dec) | Genuine windows ending `SPOOF` or `UNKNOWN` | Genuine windows attempted | window (genuine attempt) | Rate at which a real user gets no positive decision | Operational impact (depends on retry policy) | Consented participants + defined "attempt" + UNKNOWN policy (D6) | **NOT MEASURED** |
| M-05b | False Rejection Rate, attendance (FRR_att) | Genuine attempts producing **no** attendance decision | Genuine attempts where identity would otherwise have been `VERIFIED` | attempt | Operationally meaningful rejection: the user is not recorded | — | As M-05a plus a running attendance composition | **NOT MEASURED** |
| M-11 | Expiration correctness | TTL boundary cases behaving as specified (`<=` consumable, `>` expired) for `live_ttl_s` and `terminal_ttl_s` | TTL boundary cases exercised | boundary case | Whether stale results can be reused | Valid only for a monotone non-decreasing clock (AUD-08) | Synthetic injected clocks | **NOT TESTED** (testable) |
| M-12 | Single-use enforcement | Double consumptions that succeed | Double-consumption attempts | attempt | Must be exactly **0** | — | Synthetic tests | **NOT TESTED** (testable) |
| M-13 | Attendance gate enforcement | Attendance/durable calls made without a consumed `LIVE` | Attendance calls attempted under liveness | call | Must be exactly **0** | — | Composition-level tests with doubles | **NOT TESTED** (testable) |

Presentation-attack-specific performance (P1 static print, P2 screen, P3 replay, P4
moved print, mask, virtual camera) is **not** a single metric here; it is
reported as per-presentation outcome distributions (LIVE/SPOOF/UNKNOWN counts) per
P7.4.1 §8.4 and §10.2, with the prohibited-claims list (P7.4.1 §10.3) attached.
No FAR/FRR figure may be quoted for any presentation class without an approved
protocol.

### 7.3 Operational metrics

| ID | Metric | Numerator | Denominator | Unit of analysis | What it measures | What it does not measure | Required data | Current status |
|---|---|---|---|---|---|---|---|---|
| M-08 | Liveness processing latency | Wall-clock time in `observe()` | Observation or window | observation / window | Cost added per frame by the component | In-loop figure (existing figure is isolated, single-machine, CPython 3.14) | In-loop measurement under `run_live`-style loops | **Partly** — isolated p50 22.85 µs/observation, 91.38 µs/window close (HISTORICAL); in-loop **NOT MEASURED** |
| (new) Observation completion time | Time from first observation to terminal decision | Windows reaching a decision | window | User-facing wait for a result | — | Controlled sessions | **NOT MEASURED** |
| (new) Window invalidation rate | Windows terminating as `UNKNOWN` due to interruption | Windows opened | window | How often evidence is lost mid-window | — | Controlled sessions | **NOT MEASURED** |
| (new) Camera/environment failure rate | Frames or sessions failing due to capture (read failure, stall, no face) | Frames or sessions | frame / session | Capture robustness | Liveness behaviour | Real capture sessions | **NOT MEASURED** |
| (new) Attendance denial rate attributable to liveness | Attendance attempts denied because liveness did not return consumed `LIVE` | Attendance attempts under liveness | attempt | Operational impact of the stage | Whether the denial was correct | Controlled sessions with attendance composition | **NOT MEASURED** |

### 7.4 Metric distinctions that must survive into any report

* A **software test pass rate** (109/109) is evidence about the code, not about
  liveness accuracy.
* **Synthetic** sequences exercise geometry and timing; they contain no face,
  skin, texture, screen, paper or depth, so they cannot bound FAR or FRR.
* A rate from a **non-representative** sample (one volunteer, one camera, one
  lighting condition) is a **pilot observation**, not a security estimate.
* An unmeasured metric is reported as **NOT MEASURED** — never as an estimate, a
  range, or an extrapolation from the test suite.

---

## 8. Statistical planning framework

### 8.1 Why sample size must be selected before examining results

Selecting sample size after seeing the data (or after a pilot "looks good") biases
the estimate and invalidates confidence intervals. The size must be fixed in the
protocol, with the analysis plan, before any data is collected. This is a
precondition for D6.

### 8.2 Why individual frames cannot be treated as independent user attempts

Frames within one window are serially correlated (same face, same device, same
lighting, same window). Treating frames as independent inflates the effective
sample size and produces misleadingly narrow intervals. The unit of analysis for
security and usability metrics is the **window** (or the **attempt**), not the
frame. This is stated in §7 and in P7.4.1 §7.

### 8.3 Why repeated attempts from the same person may be correlated

A person's motion habits, face geometry, and device use are stable across
attempts. Clustering by participant must be accounted for (e.g., participant-level
aggregation or mixed models) when computing intervals. Ignoring clustering
understates uncertainty.

### 8.4 Why results should be analysed by participant and condition

Aggregate rates hide which conditions dominate. Per-mechanism reporting (P7.4.1
§9.5) is required: a single aggregate FRR cannot distinguish a threshold
problem from a detector problem from a quality-gate problem, and each has a
different owner and fix.

### 8.5 Why confidence intervals are needed

Point estimates without intervals cannot support a decision about whether a rate
is acceptable. Every reported rate must carry an interval appropriate to its
sampling design and unit of analysis.

### 8.6 How small sample sizes can create misleadingly favourable rates

With few attempts, an attack that succeeds rarely can easily show zero successes
by chance, and a genuine user who is occasionally rejected can show zero
rejections. Small samples cannot distinguish "rare" from "absent".

### 8.7 How zero observed errors does not prove zero error risk

Zero errors in *n* attempts bounds the error rate at approximately `3/n` (rule of
three) at 95 % confidence, but does not establish zero risk. Any claim of "zero
FAR" requires the sample size and the bound to be stated, and even then it is a
statistical bound, not a proof. **ILLUSTRATIVE ONLY** — the rule of three is a
standard planning tool, not a project target.

### 8.8 Why security and usability metrics may require different sample populations

Security metrics need non-genuine presentations (attack set) and a defined
protocol; usability metrics need genuine users across conditions. The two
populations, attempt definitions, and consent requirements differ. They should not
be conflated into one study.

### 8.9 Why demographic representation and condition coverage matter

A rate measured on one volunteer, one camera, one lighting condition is a pilot
observation, not a security estimate (P7.4.1 R-03, R-06). Condition coverage
(light, distance, device, fps, motion style) must be declared with every figure.

### 8.10 Illustrative formula (ILLUSTRATIVE ONLY)

For a binomial proportion with *n* independent attempts and *x* observed events,
an approximate 95 % confidence interval is

```
p_hat = x / n
SE    = sqrt( p_hat * (1 - p_hat) / n )
CI    = p_hat ± 1.96 * SE
```

**ILLUSTRATIVE ONLY.** This is a standard planning formula, not a project target.
It assumes independent attempts (§8.2 warns they are not, within a window) and a
large enough *n* for the normal approximation. The project's required sample size
is **not** chosen here (D6); choosing it requires the owner's acceptable-risk
input (D7) and the planned analysis design. No dataset or performance estimate is
fabricated in this document.

---

## 9. Threshold trade-off analysis

### 9.1 Framework for assessing parameter trade-offs

A future owner review compares candidate configurations using, at minimum:

* **Security risk from permissive thresholds** — `static_ratio_floor` too low lets
  still presentations pass (`LIVE`); `max_motion_ratio` too high admits excessive
  motion; `track_*` too loose mixes evidence across faces; `landmark_box_slack`
  too large accepts implausible geometry; `live_ttl_s` too long reuses stale
  positives; `max_frame_gap_s` too large admits stalled sequences.
* **Attendance usability from strict thresholds** — `static_ratio_floor` too high
  rejects genuine micro-motion; `max_motion_ratio` too low rejects normal motion;
  continuity bounds too tight break windows on head turns/jitter; `min_*` too high
  makes windows unreachable at real fps; `live_ttl_s` too short expires `LIVE`
  before the gate.
* **UNKNOWN as a separate outcome** — every tightening that produces more
  `UNKNOWN` is a usability cost, not a security gain, and must be reported as
  such (M-03, M-05a/b).
* **Human fallback procedures** — `operator_checkout` remains the documented
  recourse when the camera path cannot establish liveness (P7.2 §4.3).
* **User retries** — `SPOOF`/`UNKNOWN` must be framed as "retry, move
  naturally", never as an accusation (P7.2 §4.3).
* **Operational lockout** — a configuration that makes attendance unreachable
  (silent-disable) is worse than no liveness at all.
* **Systematic failure across conditions** — a threshold that works on one
  device/lighting but fails on another is not calibrated.
* **Measurement uncertainty** — point estimates without intervals are not
  decision-grade (§8.5).
* **Performance constraints** — time-to-`LIVE` and frame-period reachability
  (§10).

### 9.2 Why a threshold must not be selected based only on

* **Best aggregate score** — hides which condition/mechanism dominates and
  invites overfitting to the test set.
* **Lowest error on a small dataset** — small samples cannot distinguish rare
  from absent (§8.6, §8.7).
* **Synthetic test success** — synthetic geometry contains no face, skin,
  texture or depth; it exercises arithmetic, not liveness (§7.4).
* **Performance on the calibration dataset** — the calibration set is where
  parameters were chosen; reporting on it is circular. Independent validation data
  is required (Step 4).
* **A single camera** — device-specific jitter and period invalidate
  generalization (R-06).
* **A single environment** — lighting and distance dominate availability.
* **A single participant group** — motion habits and face geometry vary;
  demographic and condition coverage must be declared (§8.9).

### 9.3 Recommended comparison process (without automated selection)

Candidate configurations are compared by a human reviewer using the framework
above, with per-mechanism outcome tables and stated intervals, across multiple
devices/conditions/participants. **Automated threshold selection is not the
authority**; the owner approves the final set (D12). No optimizer or search
procedure is authorized by this document.

---

## 10. Timing and performance constraints

### 10.1 Historical baseline (P7.1, HISTORICAL — not a current guarantee)

| Stage | p50 | Notes |
|---|---|---|
| Detection, 1280×720 | ≈141 ms | dominates the frame |
| Detection, 640×360 | 35–42 ms | accuracy not evaluated |
| Quality `assess_face` | 0.6–0.9 ms (240 px), 4.5–4.8 ms (400 px) | |
| SFace embed | ≈41 ms | |
| `recognize()` N=1 / 10 / 100 | 41 / 69 / 361 ms | 4 file opens per candidate |
| Temporal update | ≈5 µs | |
| Full-frame projection (derived) | ≈184.8 ms at N=1 (≈5.4 fps); ≈505.8 ms at N=100 (≈2.0 fps) | derived arithmetic, not measured |
| Liveness component (isolated) | p50 22.85 µs/observation, 91.38 µs/window close | HISTORICAL, single mobile-class CPU |

### 10.2 How timing constraints affect calibration

* **`max_frame_gap_s`** must exceed the real accepted-observation period, or every
  window terminates `frame_gap_exceeded` (silent disable). The period is
  ≈184.8 ms (N=1) to ≈505.8 ms (N=100); the gap bound must be set above the
  worst case that the deployment must support.
* **Window completion**: `max_window_s` must admit at least 3 matched frames
  (AUD-14) at the real period (≈0.55 s at N=1, ≈1.5 s at N=100).
* **`min_observations`**: must be reachable at the slowest supported rate.
* **`min_observation_rate_hz`**: must be bounded below by detection-bound
  throughput; otherwise every window fails `observation_rate_low`.
* **`min_window_s`**: must exceed the frame period at the slowest supported rate.
* **`min_observation_interval_s`**: must be below the real period or all frames
  are dropped.
* **`live_ttl_s`**: must outlive the pipeline's own decision latency or `LIVE`
  expires before the gate reads it.
* **Frame rate**: the window logic is time-based, so injected clocks cover frame-rate
  variation exactly in synthetic tests; real achievable fps on the target device
  remains unknown until measured.
* **CPU load**: P7.1 measured 217–222 % CPU; liveness adds O(1) arithmetic and
  must not be tempted to add detector passes (rejected in P7.2 §14.4).
* **User experience**: time-to-`LIVE` is ≈ window duration in the interleaved
  design; the window must be as short as evidence allows.
* **False `UNKNOWN` outcomes**: slow frames push windows toward `window_timeout`,
  `frame_gap_exceeded` and `observation_rate_low` — all availability failures.

No benchmark or optimization is performed in this checkpoint.

---

## 11. Existing findings and blocker analysis

Each known finding is classified against calibration. No finding is fixed here.

| Finding | Source | Blocks calibration design? | Blocks calibration execution? | Blocks operational readiness? | Requires code repair? | Requires test repair? | Can remain a documented limitation? |
|---|---|---|---|---|---|---|---|
| AUD-06 (face-count policy rejection labelled `quality_rejected`) | `integration_demo.py:1128–1147` | **Yes** — reason-code metrics (M-03) are biased until dispositioned | Yes, for reason-code metrics | No | Optional (distinguish policy vs quality rejection) | Yes | Yes, with caveat |
| AUD-08 (TTL expiry uses `>`; stalled/backwards clock never expires unconsumed `LIVE`) | `liveness.py:755–779, 1059–1085` | **Yes** — for any TTL claim under a non-monotone clock | Yes, for TTL claims under stalled clocks | No (production uses `time.monotonic`) | Optional (change comparison) | Yes (stalled-clock test) | Yes, with monotone-clock assumption |
| AUD-09 (per-instance `track_id` scoping) | `liveness.py:369–372` | No | No | No (single instance in pipeline) | Optional (bind gate to result/service pair) | No | Yes |
| AUD-10 (identity rule inert when recognition status is absent) | `liveness.py:1002–1018` | No (documented contract) | No | No | Optional | Partly (existing test) | Yes |
| AUD-11 (opening observation not identity-checked) | `liveness.py:884–900` | No | No | No | No | No | Yes — accepted trade-off |
| AUD-12 (privacy nuance: repr/error messages can embed coordinates) | `liveness.py:290–390` | No | No | No | No (do not log observations) | Partly | Yes |
| AUD-13 (window evidence retained in memory until reset/expiry) | `liveness.py:640–670, 1087–1093` | No | No | No | No | Bounded-window test exists | Yes — in-memory only |
| AUD-14 (3 matched frames must fit in one liveness window) | `config.py:378`; `integration_demo.py:1410–1417` | **Yes** — timing/threshold coupling | Yes — attendance reachability | Yes | No | Indirectly | Yes, as a constraint |
| AUD-15 (overhead harness includes reset in timed region; p95 over 20 batches) | `tmp/p73_verify/measure_liveness_overhead.py` | No | No | No | No | No | Yes — disclose in next measurement |
| AUD-16 (observe re-raises LivenessInputError; aborts session) | `liveness.py:693–706` | No | No | No | No | Partly | Yes — fail-closed |
| F-P741-03 (no production enablement path: no CLI flag, no backend reference) | `tools/run_integration_demo.py:283`; `backend/` | No (design can proceed) | No (execution runs in-process) | **Yes** — Level 3 has no product surface | Yes, if Level 3 is wanted | No | Yes — declared limitation |
| F-P741-08 (timing/threshold coupling: gap bound below period invalidates every window) | P7.1 baseline; `config.py` | **Yes** — first-class calibration constraint | Yes | Yes | No | No | Yes, as a constraint |
| F-P741-09 (privacy logging assertion not covered by tests) | audit §12; test inventory | No | No | No | No | Yes (add log-content assertion) | Yes |

**Summary:** calibration design is **not blocked** by any finding; calibration
execution is blocked on AUD-06 (for reason-code metrics), AUD-08 (for TTL claims
under non-monotone clocks) and F-P741-08/AUD-14 (for any threshold selection).
Operational readiness remains blocked on F-P741-03 (no product surface).

---

## 12. Calibration readiness gate

Proposed checklist. **No condition is declared met by this document** except where
it is a property of this document itself (inventory, dependencies). Classify
each as: R = required before calibration; H = required before human validation;
P = required before production integration; A = advisory.

| # | Condition | Class | Status |
|---|---|---|---|
| 1 | Source baseline is stable (digests verified, HEAD unchanged) | R | **Met at design time** (§3.3) — re-verify at execution time |
| 2 | Configuration is understood (all 15 fields + internal constants inventoried) | R | **Met** by this document |
| 3 | All parameters are inventoried (§4) | R | **Met** by this document |
| 4 | Parameter dependencies are documented (§5) | R | **Met** by this document |
| 5 | Software contract tests pass (P7.4.1 Level 1, A/B matrix) | R | **Not met** — not yet executed |
| 6 | Critical lifecycle findings resolved or dispositioned (AUD-06, AUD-08, AUD-14/F-P741-08) | R | **Not met** — pending owner decision |
| 7 | Test protocol is reviewed | R | **Not met** — pending |
| 8 | Data governance is approved | H | **Not met** — pending |
| 9 | Privacy safeguards are approved | H | **Not met** — pending |
| 10 | Participant consent process is defined (if applicable) | H | **Not met** — pending |
| 11 | Dataset partitioning is specified (development/calibration/validation/held-out) | R (for values) / H (for humans) | **Not met** — proposed in §6 Step 4 |
| 12 | Metrics and sample-size plan are approved | R | **Not met** — pending (D6, D7) |
| 13 | Operational fallback strategy is defined | P | Proposed: `operator_checkout` remains recourse; retry wording |
| 14 | Threshold review process is established | R | Proposed: human reviewer, per-mechanism tables, owner approval (D12) |
| 15 | Project owner approval is recorded | R | **Not met** — pending |

**This document does not declare the project calibration-ready.** Meeting the
checklist items above requires separate authorization and execution; writing the
checklist is not evidence that any item is satisfied.

---

## 13. Owner decision register

All decisions remain `PENDING`. Recommended postures are conservative and contain
no arbitrary values.

| ID | Decision question | Why it matters | Options / trade-offs | Recommended default posture | Owner | Status |
|---|---|---|---|---|---|---|
| D1 | Calibration objective prioritization | The five objectives conflict and cannot be jointly optimized; priority order changes which threshold is tightened | Prioritize FAR reduction vs FRR reduction vs UNKNOWN reduction vs reachability vs latency | Conservative: usability/reachability first (no silent disable), then FAR, then latency; explicit written priority | Project owner | PENDING |
| D2 | Meaning of `UNKNOWN` for operational metrics (M-05a vs M-05b) | Changes the FRR denominator and therefore every reported rate | Count `UNKNOWN` as a rejection (M-05a) or only count attendance denials (M-05b) | Conservative: report both, with the distinction stated | Project owner | PENDING |
| D3 | Whether human participant evaluation is in scope at all | Ethics, consent, employment context | In scope (with governance) vs synthetic-only (no real-world rates) | Conservative: synthetic-only until governance approved; human study is a separate checkpoint | Project owner | PENDING |
| D4 | Privacy/data retention requirements | Personal data governance | Zero image retention (proposed) vs authorized retention with disposal plan | Conservative: zero image retention, aggregated metrics only | Project owner | PENDING |
| D5 | Data partitioning approval | Prevents circular tuning/claiming | Approve the development/calibration/validation/held-out separation (§6 Step 4) | Conservative: strict separation, no reuse | Project owner | PENDING |
| D6 | Minimum statistical confidence requirements | Determines sample size and interval method | Confidence level and interval type; clustering by participant | Conservative: participant-level analysis, stated intervals, no point estimates alone | Project owner | PENDING |
| D7 | Acceptable false acceptance risk | The engineer must not invent acceptance numbers | Any numeric target for FAR/presentation outcomes | Conservative: no numeric target set by engineering; owner states risk appetite (or none) | Project owner | PENDING |
| D8 | Acceptable false rejection/attendance denial risk | Same as D7 for usability | Numeric target for FRR_att / denial rate | Conservative: no numeric target set by engineering | Project owner | PENDING |
| D9 | Operational fallback when liveness cannot produce `LIVE` | Defines user-facing behaviour | Retry with motion prompt vs `operator_checkout` vs deny | Conservative: retry prompt + `operator_checkout` recourse; never deny silently | Project owner | PENDING |
| D10 | Disposition of AUD-06 and AUD-08 | Changes what can be validly measured | Fix before validation (recommended) vs document as limitation | Conservative: fix AUD-06 before reason-code metrics; state monotone-clock assumption for AUD-08 before any TTL claim | Project owner | PENDING |
| D11 | Whether production integration is a future objective | Product scope; F-P741-03 | Enablement path (CLI/config) vs in-process-only | Conservative: no enablement path until Level 3 evidence exists | Project owner | PENDING |
| D12 | Who has authority to approve threshold selection | Risk ownership | Single owner vs review board | Conservative: project owner, with independent review (D13) | Project owner | PENDING |
| D13 | Whether independent evaluation/review is required | Assurance | Independent reviewer vs self-review | Conservative: independent review required before any value is accepted | Project owner | PENDING |

---

## 14. Proposed future checkpoint sequence

**PROPOSED** — each requires its own owner authorization; none may be assumed.

| Step | Checkpoint | Content | Gate to proceed |
|---|---|---|---|
| 1 | **P7.3 sign-off** | Owner accepts P7.3 + R1 as the implemented baseline | Owner decision |
| 2 | **P7.2a calibration design** (this document) | Define how to measure each value; no values chosen | Owner approves the measurement design and data rules |
| 3 | **P7.4.2 synthetic contract execution** | Execute A-matrix and B-matrix as a machine-readable harness; formal Level 1 + Level 2 evidence | 100 % pass, or every deviation explained |
| 4 | **P7.4.3 in-loop performance & failure-path evidence** | Measure `observe()` inside `run_live`-style loops; Level 3 evidence against a harness, missing product surface declared | Latency within stated budget; no fail-open path |
| 5 | **P7.2a calibration execution** (owner-authorized data) | Apply the approved measurement design; propose values with evidence; still no enablement | Owner reviews values and residual uncertainty |
| 6 | **P7.4.4 constrained real-world pilot** (optional, separate authorization) | Consented participants, minimal data, per-mechanism outcome counts; explicitly a pilot | Ethics/governance approval (D3–D5) |
| 7 | **P7.4.5 validation report & decision** | Consolidate Levels 1–4; list unsupported claims; recommend or refuse an enablement proposal | Owner decision |
| 8 | **Enablement decision** | Separate checkpoint; also requires a product enablement path that does not exist today (F-P741-03) | Owner authorization |
| 9 | **P7.5 / optimization** | Still unauthorized | Separate authorization |

Explicitly out of order and forbidden: executing steps 3–7 now; choosing
thresholds before step 2's design is approved; any optimization before
validation.

---

## 15. Risks and limitations

| ID | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| R-01 | A test pass rate is mistaken for liveness accuracy | High | Overstated security claims | §7.4 distinctions; P7.4.1 §10.3 prohibited-claims list; require "NOT MEASURED" |
| R-02 | Synthetic thresholds get promoted to defaults | Medium | Unvalidated behaviour in a real pipeline | §4 fixture warning; no-defaults design retained |
| R-03 | A pilot with one volunteer is presented as an error-rate estimate | High | Misleading acceptance | §13 Level 4 requirements; per-mechanism reporting; sample-size declaration |
| R-04 | Human study collects more data than needed | Medium | Privacy exposure | §6 Step 3 minimization + ephemeral default |
| R-05 | Calibration picks values that make attendance unreachable | Medium | Denial for every user | §5 couplings 1–4 as mandatory checks |
| R-06 | The measurement environment (one 4-core mobile CPU) is treated as general | High | Wrong operational assumptions | Declare environment with every figure; no hardware generalization |
| R-07 | A stalled clock invalidates TTL reasoning | Low in production (`time.monotonic`) | A stale `LIVE` could linger in an exotic harness | Monotone-clock assumption stated; AUD-08 tracked |
| R-08 | Validation expands into optimization | Medium | Scope violation | §14 sequencing; P7.5 explicitly unauthorized |
| R-09 | Progress is claimed without evidence because time passed | Medium | Erosion of the evidence discipline | Evidence tags on every table; no level declared achieved |

Additional limitations of this design itself:

* It cannot establish any rate, because no data exists and none is collected here.
* It cannot resolve the timing/threshold coupling without measurement (F-P741-08).
* It cannot make the project calibration-ready; readiness requires execution and
  owner approval (§12).
* It does not address robust PAD (replay, moved photo, mask), which is
  out of scope for Phase 7 (P7.2 §4.2, §16).

---

## 16. Explicit confirmation that calibration was not executed

No calibration was performed. No parameter sweep, no threshold selection, no
experiment, no genuine-person or spoof-person session, no camera access, no
biometric data collection. No liveness window was driven with any data. The only
operations performed in this checkpoint were read-only repository inspection
(status, branch, HEAD, digests, source reading) and writing this report.

## 17. Explicit confirmation no thresholds were changed

No `LivenessConfig` field, no internal constant, and no other configuration value
was modified. `src/config.py` is byte-identical to the accepted baseline (§3.3).
No default was added; no `LIVENESS` instance was created; no value was proposed
as a replacement.

## 18. Explicit confirmation no biometric data was accessed or collected

No camera was opened. No image, frame, crop, video, landmark set from a real
face, embedding, or employee record was read, produced, persisted or processed.
No biometric dataset was downloaded. `data/embeddings`, `data/employees`,
`data/face_samples` were not opened; `data/attendance` does not exist. Every
sequence discussed in this document is synthetic integer/float geometry that a
future checkpoint would construct in memory.

## 19. Explicit confirmation no code, configuration or tests were modified

No change to `src/`, `tests/`, `backend/`, `frontend/`, `tools/`, `migrations/`,
`models/`, `requirements.txt`, `.env`, `pytest.ini`, Dockerfiles or
`docker-compose.yml`. No dependency was installed, upgraded or removed. No
database, schema, attendance record, attendance journal or audit file was
modified. No Git write of any kind was performed. The only file written by this
checkpoint is `docs/PHASE7_2A_THRESHOLD_CALIBRATION_DESIGN.md`. `README.md`,
`DEVELOPMENT_STATUS.md` and `PROJECT_PLAN.md` were deliberately not modified.

## 20. Recommendation and stop statement

**Recommendation:** The calibration design is ready for owner review. It defines
how each `LivenessConfig` value would be measured, what evidence would justify it,
how independent evaluation would be structured, and what must be decided before
any number is chosen. It does not propose values, does not execute anything, and
does not enable the stage.

**Checkpoint result: `P7.2a CALIBRATION DESIGN — COMPLETE WITH FINDINGS`.** The
"with findings" qualifier reflects that calibration design is complete while
calibration execution remains gated on AUD-06, AUD-08 and F-P741-08/AUD-14 (§11,
§12), and on owner decisions D1–D13 (§13).

**Stop statement:** No calibration, experiment, threshold change, code change,
biometric collection, camera access, or Phase 7.5/optimization work is authorized
by this document. Liveness remains disabled by default and uncalibrated. Await
explicit project-owner authorization for the next checkpoint (P7.3 sign-off →
P7.4.2 synthetic contract execution, per §14).

---

## Appendix A — Files referenced

| File | Role |
|---|---|
| `src/liveness.py` | Component under calibration design (digest-verified) |
| `src/config.py` | `LivenessConfig` (15 fields, no defaults); `TemporalVerificationConfig.min_consistent_frames = 3`; quality/detector thresholds |
| `src/integration_demo.py` | `run_live` wiring; `_liveness_allows_attendance`; `_apply_liveness_result`; `_record_liveness_rejection` |
| `src/quality.py`, `src/face_detection.py` | Upstream contracts feeding liveness |
| `tools/run_integration_demo.py` | CLI — no liveness flag (F-P741-03) |
| `tests/test_liveness.py`, `test_liveness_integration.py`, `test_liveness_live_wiring.py` | Contract evidence (not executed here) |
| `tmp/p73_verify/liveness_overhead.json` | Isolated component latency (HISTORICAL) |
| `docs/PHASE7_1_CV_BASELINE_REPORT.md` | Measured pipeline period (~185–506 ms/frame) |
| `docs/PHASE7_2_LIVENESS_ARCHITECTURE.md` | Contract, threat model, all thresholds TBD |
| `docs/PHASE7_3_SOURCE_AUDIT_REPORT.md` | AUD-01…AUD-16 |
| `docs/PHASE7_3_R1_AUDIT_REMEDIATION_REPORT.md` | Remediation of AUD-01/02/03/05, AUD-04 |
| `docs/PHASE7_4_1_LIVENESS_VALIDATION_PLAN.md` | Validation protocol; metrics; acceptance framework |

## Appendix B — Evidence tags used

`VERIFIED`, `SOURCE-REVIEWED`, `HISTORICAL`, `PROPOSED`, `NOT MEASURED`,
`NOT TESTED`, `ILLUSTRATIVE ONLY` — as defined in the legend at the top of this
document.
