# Phase 7.4.1 — Liveness Validation Protocol & Evaluation Plan

**Checkpoint:** P7.4.1 — Validation protocol and evaluation plan (planning only)
**Subject:** the existing Phase 7.3 basic-liveness component
**Authorization:** read-only inspection + this plan. No implementation, no execution, no calibration.
**Git:** read-only — no stage/commit/push/fetch/checkout/reset/stash/clean/rebase.
**Date:** 2026-11-28
**Predecessor checkpoint:** P7.3-R1 — `P7.3-R1 COMPLETE — ACCEPTED WITH FINDINGS`

**Evidence legend used throughout**

| Tag | Meaning |
|---|---|
| **EXECUTED** | A command or measurement was actually run during this checkpoint |
| **SOURCE-REVIEWED** | Established by reading the current source, not by running it |
| **VERIFIED** | Checked twice, or checked against an independent record (hash, file, log) |
| **PROPOSED** | A plan, criterion or procedure that has not been executed or agreed |
| **NOT TESTED** | Behaviour that no test or run exercises |
| **NOT MEASURED** | A quantity for which no data exists; never to be estimated here |

---

## 1. Executive summary

The Phase 7.3 liveness stage is a small, deterministic, in-memory **decision
component** with a fail-closed contract: it returns `LIVE`, `SPOOF` or `UNKNOWN`,
and only a single-use, TTL-bounded `LIVE` from the same observation window as a
`VERIFIED` identity can authorize one attendance decision. That contract is
implemented in `src/liveness.py` and wired into the desktop demo pipeline
`run_live` only. It is **not** a presentation-attack-detection (PAD) system, it is
**not calibrated**, and it is **not reachable from any shipped entry point** —
`tools/run_integration_demo.py` never supplies a `LivenessConfig`, and the
FastAPI backend contains no liveness reference at all.

Consequently this plan separates two things that are easy to confuse:

1. **Software contract validation** — can be performed offline, today, entirely
   with synthetic non-biometric sequences, against behaviour the source already
   defines. Most of the test matrix in §8 is of this kind.
2. **Real-world performance validation** — false-accept and false-reject rates,
   robustness to lighting/camera/distance, and resistance to any presentation
   attack. **None of this can be measured with synthetic data**, and none of it
   may be claimed from the existing 109 passing tests.

The plan therefore proposes a four-level acceptance framework (§13) in which only
Level 1 (software correctness) and part of Level 2 (reproducibility) have any
current evidence, Level 3 (operational readiness) has *no product surface to
measure*, and Level 4 (real-world validation) requires separate owner
authorization, a data-governance approval, and human participants.

**Nothing was executed, measured, calibrated or collected in this checkpoint.**
The only command run was a re-execution of the existing offline liveness test
modules to confirm that the current committed tree still matches its recorded
evidence (109 passed, §5).

**Checkpoint result: `P7.4.1 VALIDATION PLAN — COMPLETE WITH FINDINGS`** (§14).

---

## 2. Scope and authorization

### 2.1 Authorized in this checkpoint

Read-only inspection of source, tests, configuration and documentation; analysis
of validation gaps; design of the evaluation methodology, test matrix, metrics
and acceptance framework; this report; a concise checkpoint entry in the existing
status documents.

### 2.2 Explicitly not authorized and not performed

No application, test or configuration change. No threshold value, no default, no
`LIVENESS` instance. No camera access, no camera-related script, no synthetic or
real face capture, no biometric material read, produced, stored or processed. No
genuine-person or spoof-person experiment. No calibration. No enabling of the
stage, no change of its disabled-by-default status. No optimization or
performance tuning. No dependency install/upgrade/removal. No database, schema,
attendance-record, journal or audit-file change. No Docker operation. No `.env`
or credential change. No Git write of any kind.

### 2.3 What "planning only" means operationally

Every procedure below is written so that a future checkpoint can execute it
without re-deriving the design. Nothing below has been run. Where a number would
be needed to make a decision, this document names the number as
**NOT MEASURED** and assigns the decision to the owner (§16) rather than
inventing a value.

### 2.4 Deliberate non-goals

* This plan does not propose thresholds, and does not treat the constants used
  inside the test fixtures as recommended values.
* This plan does not propose a stronger liveness architecture (texture, depth,
  challenge-response, device attestation). That is Phase 7.5+ territory and is
  unauthorized.
* This plan does not propose methods to defeat or bypass the component.

---

## 3. Preflight findings

### 3.1 Repository identity and state

| Item | Value | Tag |
|---|---|---|
| Repository root | `C:\Users\olibe\Desktop\AI-Powered-Visual-Attendance-System` | **VERIFIED** |
| Project identity | AI-Powered Visual Attendance System (CV attendance pipeline + FastAPI backend + web dashboard) | **VERIFIED** |
| Branch | `main` | **EXECUTED** |
| HEAD at checkpoint start | `161d869adaae90b30020cf42de218b287fb87f02` — "Add  CV pipeline baseline benchmark tool and results" | **EXECUTED** |
| HEAD at checkpoint end | `161d869adaae90b30020cf42de218b287fb87f02` — unchanged | **EXECUTED** |
| `git status --porcelain` at start and end | *empty* (clean working tree, nothing staged) | **EXECUTED** |
| Git writes performed | none | **VERIFIED** |

### 3.2 Drift since the accepted P7.3-R1 checkpoint

The R1 report recorded HEAD `a5bc1299a86a34760829b82f8d906c14676677fd` with the
Phase 7 artifacts **untracked**. The current HEAD is one commit later:
`161d869` ("Add  CV pipeline baseline benchmark tool and results"), whose diff
*contains* those same artifacts (`src/liveness.py`, the three liveness test
modules, the five Phase 7 documents, `src/config.py`, `src/integration_demo.py`,
`tools/benchmark_cv_pipeline.py`, `tmp/p7_1_benchmark/`, `tmp/p73_verify/`).
That is the owner committing the reviewed work, not new work.

Content drift was checked rather than assumed, by comparing the current file
digests with the audit/R1 baseline digests:

| File | Audit/R1 baseline | Current | Result |
|---|---|---|---|
| `src/liveness.py` | `040131db…` | `040131db75693022abf03a1d46fd7f78` | **identical** |
| `src/config.py` | `3d9b0d36…` | `3d9b0d36a8ef0e1e70550cc3e45b2da3` | **identical** |
| `src/integration_demo.py` | `622c4401…` | `622c4401ad652b5e5bb26f1b72d8743a` | **identical** |

**Assessment: no material drift.** The accepted P7.3-R1 implementation is the
byte-identical content now committed. The audit's line references remain valid
and are reused below. The validation plan does not need to be rebuilt against a
new baseline. Recorded as finding **F-P741-01** (informational).

### 3.3 Discrepancies recorded, not repaired

| ID | Severity | Observation | Impact on this plan |
|---|---|---|---|
| **F-P741-02** | LOW | `README.md:10-13` still says P7.3 is "awaiting review" and does not mention P7.3-R1. `DEVELOPMENT_STATUS.md` and `PROJECT_PLAN.md` are current. | Documentation only; no effect on validation design. Not repaired (outside this checkpoint's authorization). |
| **F-P741-03** | **MEDIUM** | **No enablement path exists outside tests.** `run_live(..., liveness_config=None)` is the only switch; `tools/run_integration_demo.py:283` calls `run_live` **without** `liveness_config` and exposes no flag; `backend/` contains zero liveness references. | A future validation harness cannot use the product CLI; it must drive `run_live` in-process (as `tests/test_liveness_live_wiring.py` already does). Level 3 "operational readiness" has no product surface to measure. Drives §9 and §13.4. |
| **F-P741-04** | **MEDIUM** | Open audit finding **AUD-06**: a face-count-policy rejection with one detection is reported to liveness as `quality_rejected`. | Any future metric broken down *by reason code* inherits this mislabel. Reason-code distributions (M-03 breakdown) must be reported with this caveat until AUD-06 is dispositioned. |
| **F-P741-05** | **MEDIUM** | Open audit finding **AUD-08**: TTL expiry uses `clock() - anchor > ttl`, so a stalled or backwards injected clock never expires an unconsumed `LIVE`; only a *raising* clock fails closed (tested). | "Expiration correctness" (M-11) can only be validated for a monotone clock. The clock contract must be an explicit validation assumption (§12.4), and a stalled-clock case must be a **recorded limitation**, not a pass. |
| **F-P741-06** | LOW | Open audit findings AUD-09, AUD-10, AUD-11–16 remain as recorded (per-instance `track_id`; identity rule inert when status not supplied; opening observation not identity-checked; repr/error-message nuances; bounded in-memory evidence; etc.). | Each becomes a stated assumption or an excluded claim in the matrix; none blocks planning. |
| **F-P741-07** | LOW | The P7.3/audit documents say "83 new liveness tests"; the current count is **109** (R1 added 26). The R1 report states this correctly; only the older sentences are stale. | Evidence inventory uses 109 (§5); no behavioural impact. |

No finding prevents reliable planning. No stop condition (§12 of the brief) was
met.

---

## 4. Current implementation, verified from source

Everything in this section is **SOURCE-REVIEWED** against the digest-verified
files, not taken from the earlier reports.

### 4.1 Component surface

| Element | Reality in source | Tag |
|---|---|---|
| Module | `src/liveness.py`, 1,093 lines, standard library only (`math`, `time`, `collections`, `dataclasses`, `enum`, `typing`, `src.config`, `src.logging_setup`) | **SOURCE-REVIEWED** |
| Outcomes | `LivenessStatus` has exactly three members: `LIVE`/`SPOOF`/`UNKNOWN` | **SOURCE-REVIEWED** |
| States | `LivenessState`: `IDLE`/`COLLECTING`/`LIVE`/`SPOOF`/`UNKNOWN`; `RESET` is a transition, not a state; no `ERROR` state | **SOURCE-REVIEWED** |
| Input | `LivenessObservation`: `observed_at`, `box`, `landmarks`, `face_count`, `quality_accepted`, `recognition_matched_id`, `recognition_status`. **No pixels, no crop, no embedding.** | **SOURCE-REVIEWED** |
| Output | `LivenessResult`: `status`, `reason_code`, `observations`, `window_span_s`, `track_id`, `decided_at`. **No identity, no geometry.** | **SOURCE-REVIEWED** |
| Reason codes | 19 published codes in `LIVENESS_REASON_CODES` | **SOURCE-REVIEWED** |
| Configuration | `LivenessConfig`, 15 fields, **no defaults**, no project-wide instance, invariants validated in `__post_init__` | **SOURCE-REVIEWED** |
| Persistence | none — bounded in-memory `deque(maxlen=max_observations)`, cleared on reset/expiry | **SOURCE-REVIEWED** |
| Logging | statuses, reason codes, counts and rounded spans only; no box, landmark, id or embedding | **SOURCE-REVIEWED** |

### 4.2 The single `LIVE` path

`_observe` reaches `LIVE` only after, in order: usable evidence (one face,
quality accepted, landmarks and box present) → landmark count is exactly 5 →
`_geometry_plausible` → not currently `LIVE` (an unconsumed `LIVE` can never be
extended) → timestamp not regressing → `gap <= max_frame_gap_s` → `gap >=
min_observation_interval_s` → `_continuity_holds` (centroid, IoU, inter-ocular
drift) → `_identity_refusal` (if status supplied) → accumulate → `span <=
max_window_s` → `max_displacement <= max_motion_ratio` → `count >=
min_observations` → `span >= min_window_s` → effective rate `>= min_observation_rate_hz` →
`max_displacement >= static_ratio_floor` → clock read succeeds.

No earlier branch can reach it, and `SPOOF` has exactly one producer
(`max_displacement < static_ratio_floor` after all the same window-completion
guards). Everything else is `UNKNOWN`; a non-`LivenessInputError` exception is
converted to `UNKNOWN (internal_error)` after clearing the window.

### 4.3 The attendance gate and its ordering

In `run_live` the per-frame order is: read → `observed_at` → detect → face-count
policy → quality → crop → recognize → **liveness observe** → verifier sync (which
may `reset()`) → recognition branch → `verifier.update` → if `VERIFIED`, the
gate → attendance / durable → unknown-face reporting.

`_liveness_allows_attendance` is a three-term conjunction whose default is closed:
result exists **and** `status is LivenessStatus.LIVE` **and**
`result.track_id == liveness.track_id` **and** `liveness.consume_live()`.
`consume_live()` clears state *before* returning `True`, so a second consumption
is structurally impossible. There is exactly one construction site, one gate and
one consumer in `src/`.

The gate is the only attendance path that changed: `attendance.update(...)` and
`durable_service.process(...)` occur once each, inside the gated `else`. With
`liveness_config=None`, no service is constructed and no observation is recorded
— the disabled path is structurally identical to pre-P7.3.

### 4.4 Where liveness does and does not exist

| Surface | Liveness present? | Evidence |
|---|---|---|
| `src/integration_demo.py:run_live` (desktop demo pipeline) | **Yes**, opt-in by parameter | **SOURCE-REVIEWED** |
| `tools/run_integration_demo.py` (the CLI) | **No** — no flag, no config passed | **SOURCE-REVIEWED** (`:283`) |
| FastAPI `backend/` (attendance API, recording, dashboards) | **No** — zero references | **SOURCE-REVIEWED** |
| Attendance journal / database | **No** interaction by contract | **SOURCE-REVIEWED** |

This is a safety property (the stage cannot be enabled accidentally) but it also
means **there is no operational surface to validate today**: Level 3 evidence
must come from a purpose-built in-process runner, and no "production attendance
is protected" claim can be made at all, because production attendance does not
run this component.

---

## 5. Existing evidence inventory

### 5.1 What exists

| Evidence | Quantity / content | Tag |
|---|---|---|
| `tests/test_liveness.py` | 74 tests: contract, state machine, window, identity/track, single-use, TTL, reset, exception safety, the 16 AUD-05 boundary tests | **VERIFIED** (re-run) |
| `tests/test_liveness_live_wiring.py` | 10 tests driving the **real** `run_live` with doubles only at external boundaries | **VERIFIED** (re-run) |
| `tests/test_liveness_integration.py` | 25 tests at the helper/`Pipeline` level (gate matrix, invalidation, disabled parity) | **VERIFIED** (re-run) |
| Liveness trio, this checkpoint | **109 passed in 3.48 s, exit 0** | **EXECUTED** |
| Full offline suite (P7.3-R1) | 1 failed / 4250 passed / 43 skipped in 303.10 s; the failure is the documented pre-existing Phase 6 F3 environment case | **VERIFIED** (recorded log `tmp/p73_r1_full_suite.log`; **not re-run** here) |
| Component overhead harness | `tmp/p73_verify/measure_liveness_overhead.py` + `liveness_overhead.json`: 20 × 100 windows, synthetic observations, pre-built before timing | **VERIFIED** (artifact exists, values cross-read) |
| Measured component cost | p50 **22.85 µs/observation**, **91.38 µs/window close**; p95 35.14 / 140.57; max 50.56 / 202.23; all 2,000 windows closed `LIVE` | **SOURCE-REVIEWED** (report + JSON agree) |
| P7.1 pipeline baseline | YuNet detection 141.6 ms @1280×720 (35–42 ms @640×360), SFace embed 41 ms, `recognize()` 42/69/361 ms at N=1/10/100, end-to-end ≈184.8 ms/frame (~5.4 fps) at N=1 and ≈505.8 ms (~2.0 fps) at N=100 | **SOURCE-REVIEWED** |
| Source audits | `docs/PHASE7_3_SOURCE_AUDIT_REPORT.md` (16 findings, none critical/high), `docs/PHASE7_3_R1_AUDIT_REMEDIATION_REPORT.md` (5 closed) | **SOURCE-REVIEWED** |
| Architecture | `docs/PHASE7_2_LIVENESS_ARCHITECTURE.md`: threat model, attack matrix, TTL/window contract, all thresholds `TBD` | **SOURCE-REVIEWED** |

### 5.2 What does not exist

| Missing evidence | Consequence |
|---|---|
| Any configured `LivenessConfig` value | No threshold is calibrated; no decision-rate can be attributed to a shipped configuration. The values used in tests are **fixtures**, not recommendations. |
| FAR / FRR of any kind | **NOT MEASURED** — no data exists matching any definition of these rates. |
| Robustness data (lighting, distance, camera, fps) | **NOT MEASURED** |
| Attack-detection data (print, screen, replay, mask, moved print) | **NOT MEASURED** — P7.2 §16 gives design *expectations* only. |
| In-loop end-to-end latency | **NOT MEASURED** — the 91 µs figure is the component in isolation. |
| Any human-participant session | **NOT TESTED** |
| Any real-frame liveness run | **NOT TESTED** — every test uses synthetic observations and doubles. |
| Reason-code distribution data | **NOT MEASURED** |
| Log-content assertions (privacy) | **NOT TESTED** — privacy is established by inspection. |

### 5.3 What the existing evidence does and does not support

Supported: the component behaves as its contract says for the scenarios the 109
tests encode, deterministically, offline, without biometric data.

Not supported: any statement about accuracy, spoof resistance, robustness,
false-accept/false-reject behaviour, production readiness, or behaviour on real
faces. **A test pass rate is not a liveness accuracy.**

---

## 6. Validation objectives

The ten questions from the checkpoint brief, restated as testable objectives with
their evidence route.

| # | Objective | Evidence route | Level |
|---|---|---|---|
| O1 | The component reliably distinguishes its documented static-sequence condition | Synthetic sequences (A-matrix) + speech-act discipline: it can only be claimed as "static geometry detection", never "spoof detection" | 1 |
| O2 | It fails closed for incomplete, invalid or insufficient observations | Synthetic A-matrix (negative cases) + integration B-matrix | 1 |
| O3 | `LIVE`, `SPOOF` and `UNKNOWN` are correctly generated | A-matrix, one test per producer and per suppressor | 1 |
| O4 | Reset, expiration, single-use and window-lifecycle rules behave correctly | A-matrix lifecycle group (A-17…A-21, A-24) | 1 |
| O5 | Integration prevents attendance processing when a valid `LIVE` is unavailable | B-matrix (SPOOF/UNKNOWN/recognition failure/track change/durable) | 1–2 |
| O6 | Which conditions may create false rejection of genuine users | Enumerated from source in §9.4; **rates unmeasured** — requires Level 4 | 3–4 |
| O7 | Which behaviours are assessable with synthetic non-biometric inputs | A-matrix entirely; B-matrix with component doubles; robustness only qualitatively | 1–2 |
| O8 | Which claims require controlled human testing and owner authorization | Everything in §10 that is an outcome distribution over real presentations | 4 |
| O9 | What evidence is required before the feature is ready for further review | §13 acceptance framework, all four levels | 1–4 |
| O10 | Which security claims must remain unsupported | §10.3 — a closed list of prohibited claims | n/a |

---

## 7. Metric definitions

Every metric is defined with numerator, denominator, interpretation, limitations
and whether it can be measured **today** without biometric data. Undefined
quantities are marked **NOT MEASURED**; none is estimated.

A **window** is one observation sequence handled by one `LivenessService`
instance; a **decision attempt** is one window that reaches a terminal result.
Rates are per decision attempt unless stated otherwise — never per frame, because
frames are not independent observations of the same phenomenon.

| ID | Metric | Numerator | Denominator | Interpretation | Limitations | Measurable without biometrics? |
|---|---|---|---|---|---|---|
| **M-01** | LIVE decision rate | Windows ending `LIVE` | Windows reaching a decision | Share of completed evidence windows that produced a positive result, for a given input population | Says nothing about genuineness; meaningless without a defined population | **Yes**, for synthetic populations only (algorithmic behaviour). **No** as a liveness rate. |
| **M-02** | SPOOF decision rate | Windows ending `SPOOF` | Windows reaching a decision | Share of windows whose maximum normalized displacement stayed below `static_ratio_floor` while structurally plausible | One condition only; capture failures are excluded by design | **Yes**, synthetically (geometry). **No** as an attack-detection rate. |
| **M-03** | UNKNOWN decision rate | Windows ending `UNKNOWN` | Windows reaching a decision | Share of windows where evidence was insufficient, invalid, interrupted or ambiguous; further split by `reason_code` | Reason-code split is biased by AUD-06 (F-P741-04) | **Yes**, synthetically, per reason code |
| **M-04** | False acceptance rate (FAR) | Non-genuine presentation windows ending `LIVE` | Non-genuine presentation windows attempted | Rate at which an attack is *not* rejected | Requires a defined attack set, a presentation protocol, and ground truth per attempt; no such data exists | **No.** NOT MEASURED. |
| **M-05a** | False rejection rate, decision (FRR_dec) | Genuine windows ending `SPOOF` or `UNKNOWN` | Genuine windows attempted | Rate at which a real user gets no positive decision | Requires consented participants, a defined "attempt", and a policy on whether `UNKNOWN` counts as a rejection | **No.** NOT MEASURED. |
| **M-05b** | False rejection rate, attendance (FRR_att) | Genuine attempts that produced **no** attendance decision | Genuine attempts where the identity would otherwise have been `VERIFIED` | The operationally meaningful rejection: the user is not recorded | Same requirement as M-05a, plus a running attendance composition | **No.** NOT MEASURED. |
| **M-06** | Failure-to-acquire / invalid observation rate | Frames reported to liveness as rejected (face lost, multiple faces, quality rejected) or as invalid observations (missing/invalid landmarks) | Frames submitted to the pipeline | Share of frames that cannot contribute evidence | Dominated by the upstream quality gate and the detector, not by liveness | **Partly** — synthetic frames can exercise the paths; realistic *rates* need a camera |
| **M-07** | Landmark availability rate | Frames whose detection carried 5 valid landmarks | Frames with an accepted detection | Whether the 5-point contract is actually populated in this deployment | Detector-dependent; **NOT MEASURED** on real frames | **No** for real rates |
| **M-08** | Liveness processing latency | Wall-clock time in `observe()` | Observation or window | Cost added per frame by the component | Existing figure is isolated, single-machine, CPython 3.14; not in-loop | **Yes** (already measured in isolation); in-loop figure **NOT MEASURED** |
| **M-09** | Observation-window completion rate | Windows reaching a terminal decision | Windows opened | Whether windows actually complete rather than being invalidated or timing out | Endpoint-dominated: timeouts count as incomplete | **Yes**, synthetically |
| **M-10** | Reset correctness | Scripted reset events producing `IDLE` with zero residual observations, displacement, identity reference, `LIVE`/terminal anchors and unchanged-to-incremented track counter | Scripted reset events | Whether invalidation truly discards credit | Requires state introspection (available: `state`, `observations`, `track_id`) | **Yes** |
| **M-11** | Expiration correctness | TTL boundary cases behaving as specified (`<=` consumable, `>` expired) for `live_ttl_s` and `terminal_ttl_s` | TTL boundary cases exercised | Whether stale results can be reused | Only valid for a monotone non-decreasing clock (AUD-08) | **Yes**, with an injected monotone clock |
| **M-12** | Single-use enforcement | Double consumptions that succeed | Double-consumption attempts | Must be exactly **0** | None material | **Yes** |
| **M-13** | Attendance gate enforcement | Attendance/durable calls made without a consumed `LIVE` | Attendance calls attempted under liveness | Must be exactly **0** | Composition-level, with doubles at the boundaries | **Yes** |
| **M-14** | Decision consistency / repeatability | Runs of the identical input sequence producing byte-identical result tuples | Repeated runs | Determinism of the component for a fixed sequence | Determinism of *timing* is not claimed (timestamps are inputs) | **Yes** |

### 7.1 Explicit distinctions that must survive into any report

* A **software test pass rate** (109/109) is evidence about the code, not about
  liveness accuracy.
* **Synthetic** sequences exercise geometry and timing; they contain no face,
  skin, texture, screen, paper or depth, so they cannot bound FAR or FRR.
* A rate computed on a **non-representative** sample (one volunteer, one camera,
  one lighting condition) is a **pilot observation**, not a security estimate.
* An unmeasured metric is reported as **NOT MEASURED** — never as an estimate, a
  range, or an extrapolation from the test suite.

---

## 8. Detailed validation test matrix

Data-risk and authorization columns: `NONE` = synthetic numbers only;
`LOW` = device/harness fixtures, no face; `HIGH` = human biometric.
`Auth` column: `P7.4.1` = covered by planning; `EXEC-S` = requires authorization
to execute synthetic offline runs; `EXEC-H` = requires owner authorization,
consent and data-governance approval.

Proposed evidence artifacts follow `tmp/p7_4_<checkpoint>/<TEST-ID>.json` (one
machine-readable record per case: configuration digest, input sequence digest,
result tuple, timings). **PROPOSED** — no such directory exists yet.

### 8.1 A — Software contract validation (synthetic, offline)

| ID | Category | Objective | Test condition | Data type | Expected behaviour | Metric | Method | Risk | Auth | Pass criterion | Evidence |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A-01 | SC | `LIVE` on varied in-band sequence | 4+ observations spanning ≥ `min_window_s`, displacement inside `[static_ratio_floor, max_motion_ratio]` | synthetic ints/floats | `LIVE (variation_observed)`, one result | M-01 | service unit test | NONE | EXEC-S | exact status + reason | JSON + test |
| A-02 | SC | `SPOOF` on rigid sequence | identical box and landmarks across a complete window | synthetic | `SPOOF (static_sequence)`, exactly one producer | M-02 | service unit test | NONE | EXEC-S | exact status + reason | JSON |
| A-03 | SC | Insufficient count never decides | fewer than `min_observations` with span met | synthetic | `None` (still `COLLECTING`) | M-09 | unit test | NONE | EXEC-S | no decision | JSON |
| A-04 | SC | Insufficient span never decides | count met, span below `min_window_s` | synthetic | `None` | M-09 | unit test | NONE | EXEC-S | no decision | JSON |
| A-05 | SC | Sparse sequence rejected | rate `(count-1)/span` below floor | synthetic | `UNKNOWN (observation_rate_low)` | M-03 | unit test | NONE | EXEC-S | exact reason | JSON |
| A-06 | SC | Burst coalescing | gaps below `min_observation_interval_s` | synthetic | frames dropped: no count credit, no decision | M-03/M-09 | unit test | NONE | EXEC-S | observations unchanged | JSON |
| A-07 | SC | Max gap boundary | gap `== max_frame_gap_s`; then `+1e-6` | synthetic | accepted at equality; `frame_gap_exceeded` beyond | M-03 | boundary test | NONE | EXEC-S | both sides | JSON |
| A-08 | SC | Max window boundary | span `== max_window_s`; then exceeded | synthetic | accepted at equality; `window_timeout` beyond | M-03 | boundary test | NONE | EXEC-S | both sides | JSON |
| A-09 | SC | Excessive motion is not an attack | displacement above `max_motion_ratio` | synthetic | `UNKNOWN (excessive_motion)` — never `SPOOF` | M-02/M-03 | unit test | NONE | EXEC-S | status is UNKNOWN | JSON |
| A-10 | SC | Missing landmarks | `landmarks=None` on an open window | synthetic | `UNKNOWN (landmarks_missing)` | M-07 | unit test | NONE | EXEC-S | exact reason | JSON |
| A-11 | SC | Invalid landmarks | 4 or 6 points; points far outside the box; degenerate eye pair | synthetic | `UNKNOWN (landmarks_invalid)` | M-07 | unit test | NONE | EXEC-S | exact reason | JSON |
| A-12 | SC | Timestamp integrity | `±inf`, `nan`, `bool`, regression, duplicate | synthetic | raise `LivenessInputError` / `timestamp_regression` / coalesce | M-03 | unit test | NONE | EXEC-S | exact outcome per case | JSON |
| A-13 | SC | Face loss, multiple faces, quality rejection | `face_count=0`, `face_count=2`, `quality_accepted=False` on an open window | synthetic | `face_lost` / `multiple_faces` / `quality_rejected` | M-03/M-06 | unit test | NONE | EXEC-S | exact reasons | JSON |
| A-14 | SC | Identity consistency | matched id changes mid-window; non-`MATCHED` status; `MATCHED` without id | synthetic | `identity_changed` / `identity_ambiguous` | M-03 | unit test | NONE | EXEC-S | exact reasons | JSON |
| A-15 | SC | Track continuity | centroid jump; IoU below floor; inter-ocular drift above bound | synthetic | `UNKNOWN (track_broken)`, no carried evidence | M-03/M-10 | unit test | NONE | EXEC-S | exact reason + zero observations | JSON |
| A-16 | SC | Unconsumed `LIVE` cannot be extended | usable frame while state is `LIVE` | synthetic | `UNKNOWN (reset)` | M-12 | unit test | NONE | EXEC-S | exact reason | JSON |
| A-17 | SC | Single-use consumption | two consecutive `consume_live()` | synthetic | `True` then `False`, state `IDLE` after first | M-12 | unit test | NONE | EXEC-S | `[True, False]` | JSON |
| A-18 | SC | `LIVE` TTL | consume at exactly `live_ttl_s`; then beyond | synthetic clock | consumable at equality; `False` beyond | M-11 | boundary test | NONE | EXEC-S | both sides | JSON |
| A-19 | SC | Terminal TTL | unconsumed `SPOOF`/`UNKNOWN` beyond `terminal_ttl_s` | synthetic clock | back to `IDLE` | M-11 | unit test | NONE | EXEC-S | state `IDLE` | JSON |
| A-20 | SC | Reset completeness | `reset()` in each of `COLLECTING`, `LIVE`, `SPOOF`, `UNKNOWN` | synthetic | `IDLE`, zero observations, no residual identity/anchor | M-10 | unit test | NONE | EXEC-S | all five invariants | JSON |
| A-21 | SC | Fail-closed on exception | raising clock at decision time and at consume; unexpected internal exception | synthetic | `UNKNOWN (internal_error)`; `consume_live() is False` | M-03/M-12 | unit test | NONE | EXEC-S | never `LIVE`, never `True` | JSON |
| A-22 | SC | Terminal-once then fresh window | usable frames after a terminal result | synthetic | result reported once; next frame opens a new `track_id` | M-14 | unit test | NONE | EXEC-S | one result, new track | JSON |
| A-23 | SC | Boundary equality suite as regression | the 16 AUD-05 boundary cases | synthetic | all inclusive/exclusive semantics preserved | M-14 | regression run | NONE | EXEC-S | 16/16 pass | log |
| A-24 | SC | Determinism | identical sequence replayed 100× | synthetic | byte-identical result tuples | M-14 | repeatability run | NONE | EXEC-S | 100/100 identical | JSON digest |
| A-25 | SC | Disabled-path parity | `run_live` with `liveness_config=None` | doubles at boundaries | no service constructed, zero observations, zero liveness lines | M-13 | integration test | NONE | EXEC-S | absence asserted | log |

### 8.2 B — Integration validation (real `run_live`, doubles at external boundaries)

| ID | Category | Objective | Test condition | Data type | Expected behaviour | Metric | Method | Risk | Auth | Pass criterion | Evidence |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B-01 | INT | Disabled stage | `liveness_config=None`, full chain available | zero-filled frames + doubles | stage absent; attendance unaffected; one update | M-13 | real `run_live` | NONE | EXEC-S | 1 update, no liveness output | log |
| B-02 | INT | `LIVE` authorizes exactly one decision | 4 varied observations then `VERIFIED` | doubles | 1 update, `consumes == [True]`, earlier frame withheld | M-13/M-12 | real `run_live` | NONE | EXEC-S | exact counts | log |
| B-03 | INT | `SPOOF` blocks and clears the streak | rigid sequence | doubles | 0 updates, verifier reset (`streak_frames` back to 1) | M-13/M-10 | real `run_live` | NONE | EXEC-S | 0 updates, real state | log |
| B-04 | INT | `UNKNOWN` blocks | missing landmarks mid-window | doubles | 0 updates, withheld line | M-13 | real `run_live` | NONE | EXEC-S | 0 updates | log |
| B-05 | INT | A used `LIVE` cannot be reused | invalid observation after a successful decision | doubles | 1 update total, no second decision | M-12/M-13 | real `run_live` | NONE | EXEC-S | 1 update | log |
| B-06 | INT | Recognition failure cannot manufacture identity | non-`MATCHED` frames | doubles | 0 updates, `identity_ambiguous` | M-03/M-13 | real `run_live` | NONE | EXEC-S | 0 updates | log |
| B-07 | INT | Track change | box translation beyond continuity bounds | doubles | `track_broken`, withheld, then one update from the new window | M-13/M-09 | real `run_live` | NONE | EXEC-S | 1 update | log |
| B-08 | INT | Durable + `LIVE` ordering | durable composition, `LIVE` | double durable service returning the real engine's decision | exactly 1 `process` call, `event_created` reported, no journal file | M-13 | real `run_live` | NONE | EXEC-S | 1 call, no persistence | log |
| B-09 | INT | Durable + `SPOOF` | durable composition, `SPOOF` | doubles | 0 `process` calls | M-13 | real `run_live` | NONE | EXEC-S | 0 calls | log |
| B-10 | INT | No stale durable outcome | `LIVE` frame reporting `persisted`, then withheld frame | doubles | exactly one `durable:` line | M-13 | real `run_live` | NONE | EXEC-S | one line | log |
| B-11 | INT | Gate matrix | fresh / reused / expired / wrong track / non-`LIVE` / `None` / raising clock | helper-level doubles | allow only the fresh case | M-12/M-13 | helper tests | NONE | EXEC-S | 1 allow, 6 deny | log |
| B-12 | INT | Reason mapping for rejections | face-count policy with 1 detection; quality rejection with 1 detection | doubles | **currently** both map to `quality_rejected` (AUD-06) | M-03 | `_record_liveness_rejection` test | NONE | EXEC-S | records **current** behaviour; expected-behaviour change requires AUD-06 authorization | log |
| B-13 | INT | Temporal membership rule | new window opened while a streak exists | doubles | verifier reset on the opening frame | M-10 | real `run_live` | NONE | EXEC-S | streak counters reset | log |
| B-14 | INT | Operator checkout unaffected | `operator_checkout` path with liveness enabled | doubles | unchanged outcome, no liveness involvement | M-13 | integration test | NONE | EXEC-S | unchanged | log |
| B-15 | INT | Attendance contract preserved | event schema, cooldown, append-only journal | doubles | identical to pre-P7.3 behaviour | M-13 | integration test | NONE | EXEC-S | identical | log |

### 8.3 C — Robustness considerations (analysis; execution gated)

| Condition | What it perturbs | Offline analysis possible? | Requires human/device session? |
|---|---|---|---|
| Lighting changes (daylight, indoor, backlit, low light) | quality gate acceptance → observation availability; possibly landmark precision | No (needs real pixels) | **Yes** |
| Camera variation (≥ 2 devices) | landmark jitter, box stability, exposure | No | **Yes** |
| Resolution change (1280×720 vs 640×360) | detection latency, landmark precision, normalized displacement noise | **Partly** — synthetic sequences can vary box size, but not detector noise | **Yes** for real behaviour |
| Frame-rate variation (5/10/15/30 fps) | observation density, window satisfiability, rate floor | **Yes** — the window is time-based; injectable clocks cover this exactly | No for the algorithmic claim |
| User motion variation (normal vs exaggerated) | `max_motion_ratio` boundary | **Yes** synthetically for the arithmetic; not for realism | **Yes** |
| Deliberately motionless genuine user | `static_ratio_floor` → `SPOOF`; the principal availability risk | No — requires a real person and real jitter | **Yes** |
| Landmark instability / jitter | displacement floor vs noise floor | No — jitter magnitude is a property of real detector+camera | **Yes** |
| Missing landmarks | `UNKNOWN` rate | **Yes** synthetically | No for the path; **Yes** for the rate |
| Observation interruption (face leaves, stall, dropped frames) | window invalidation, resets | **Yes** — fully synthetic | No |
| CPU performance variation | frame period vs `max_frame_gap_s` / `max_window_s` | **Yes** — inject timestamps that model slow frames | **Partly** (real device needed for the actual period) |

The quantitative constraints these conditions imply are derived in §9.2.

### 8.4 D — Threat and limitation analysis (defensive scope only)

| Presentation | Documented design expectation | Measured? | Claim that may **not** be made |
|---|---|---|---|
| Static printed photograph (rigidly held) | may yield `SPOOF` when genuinely motionless | **No** | "detects printed photos" |
| Screen displaying a static photograph | `SPOOF` only if rigid; hand tremor usually defeats it | **No** | "detects screen presentation" |
| Video replay | **not reliably detectable** → likely `LIVE` | **No** | "replay-resistant", "anti-spoofing" |
| Manually moved printed photograph | **not reliably detectable** → likely `LIVE` | **No** | "detects moved photos" |
| 3-D mask | **not reliably detectable** | **No** | "mask detection" |
| Virtual camera / injected frames | passes; no device attestation exists | **No** | "capture integrity" |
| Camera stall / frozen buffer | observationally identical to a still image → `SPOOF` or `UNKNOWN` | **No** | "distinguishes a frozen camera from an attack" |
| Genuine motionless user | `SPOOF` (false reject) — accepted availability risk | **No** | that false rejects do not occur |

The honest one-line scope statement, to be reused verbatim in any future report:
*a still presentation that does not move may be rejected; a moving replay will
not be.*

---

## 9. Robustness assessment

This section assesses — without measuring — how each perturbation named in §8.3
would move the component's behaviour, and states what cannot be assessed offline.
Every entry is **PROPOSED** analysis from source, not a result.

### 9.1 Condition → mechanism → expected direction

| Condition | Mechanism it perturbs | Expected direction | Offline assessable? | What remains unknown |
|---|---|---|---|---|
| Lighting change | quality gate acceptance (and, secondarily, landmark precision) | more `UNKNOWN (quality_rejected)`; possibly `landmarks_invalid` | No | the real distribution of outcomes per lighting class |
| Camera change | landmark jitter and box stability | jitter raises measured displacement → fewer `SPOOF`, possibly more `excessive_motion`; instability raises `track_broken` | No | device-specific jitter magnitude |
| Resolution change | landmark precision, detection latency, normalized displacement noise | same-direction effect as camera change; also changes the frame period | Partly (box size can be synthesized; noise cannot) | real noise at 640×360 vs 1280×720 |
| Frame-rate variation | observation density, window satisfiability, rate floor | below the minima: windows never complete (`UNKNOWN`); above: no change | **Yes** (window logic is time-based; injected clocks are exact) | real achievable fps on the target device |
| User motion variation | `max_motion_ratio`, `static_ratio_floor` | fast motion → `UNKNOWN (excessive_motion)`; slow motion → `SPOOF` | Arithmetic only | the displacement distribution of real users |
| Deliberately motionless genuine user | `static_ratio_floor` | `SPOOF` (false reject) by design | No | how often real users are effectively motionless |
| Landmark instability | displacement floor vs noise floor | a noise floor above `static_ratio_floor` makes `SPOOF` unreachable; below it, makes `LIVE` unreachable for still users | No | the jitter magnitude that separates the two regimes |
| Missing landmarks | observation availability | each missing-landmark frame invalidates an open window → `UNKNOWN` | **Yes** (path) | real availability rate |
| Observation interruption | window lifecycle | invalidation, reset, new `track_id`; no carried evidence | **Yes** | nothing material — this is fully determined by the contract |
| CPU performance variation | frame period vs `max_frame_gap_s` / `max_window_s` / rate floor | slower frames reduce observations per window; beyond the gap bound, every window fails | **Yes** (timestamps can model slow frames) | the real period under production load |

### 9.2 Hard constraints derived from the measured baseline

Two couplings make several parameters interdependent; both are **SOURCE-REVIEWED**
and neither can be resolved without calibration.

1. **Frame period.** The P7.1 baseline measures ≈184.8 ms/frame at N=1 (~5.4 fps)
   and ≈505.8 ms at N=100 (~2.0 fps). If `max_frame_gap_s` is below the real
   accepted-observation period, **every** window terminates with
   `frame_gap_exceeded`: the stage denies all attendance. If
   `min_observation_rate_hz` is above the achievable rate, the same happens via
   `observation_rate_low`. A calibration that ignores the measured period therefore
   silently disables the feature rather than weakening it.
2. **Temporal streak.** `TemporalVerificationConfig.min_consistent_frames = 3`
   (`src/config.py:378`) must be satisfied **inside one liveness window**, so
   `max_window_s` must admit at least three matched frames at the real period
   (≈0.55 s at N=1, ≈1.5 s at N=100) — audit AUD-14.

### 9.3 Enumerated rejection mechanisms (SOURCE-REVIEWED)

`UNKNOWN` can arise from: no face; more than one face; quality rejection (blur,
brightness, size, pose); missing landmarks; invalid or implausible landmarks;
track discontinuity; identity change; identity ambiguity (a non-`MATCHED` frame
inside the window); timestamp regression; frame gap; effective rate below the
floor; window timeout; excessive motion; unconsumed `LIVE` extended; internal
error. `SPOOF` arises from exactly one condition: a complete window whose maximum
normalized displacement never reaches `static_ratio_floor`.

### 9.4 Genuine-user paths to rejection

1. **Deliberate stillness** — the intended `SPOOF` condition; a genuine user who
   holds still is rejected by design.
2. **Incremental micro-motion below the floor** — natural motion smaller than the
   configured floor is indistinguishable from rigidity. The floor's value
   therefore sets the false-reject rate directly (P7.2 §15 calls it the most
   consequential value).
3. **Identity ambiguity inside a window** — a single non-`MATCHED` frame
   invalidates the window; recognition intermittency converts into liveness
   rejection.
4. **Track discontinuity** — head turns, partial occlusion, or detector box
   jitter beyond IoU/centroid/scale bounds break the window.
5. **Slow machines** — the accepted-observation period exceeding
   `max_frame_gap_s`, or three `min_consistent_frames` not fitting inside
   `max_window_s`, makes attendance impossible (denial, not bypass).
6. **Upstream quality** — the quality gate, not liveness, does most of the real
   rejection work; liveness then converts a single rejected frame into a window
   invalidation.

### 9.5 Consequence for the plan

Any future FRR figure must be reported **per mechanism**, not as a single number,
because the mechanisms have different owners (policy, detector, quality gate,
thresholds) and different fixes. A single aggregate FRR would hide which of them
dominates.

---

## 10. Threat coverage and the claims that must remain unsupported

### 10.1 In-scope defensive posture

The component is a **deterrent against casual still-image presentation** built
from the detector's existing 5-point landmarks and box. Its positive decision
means "this observation sequence was usable, continuously bound to one track, and
varied enough". It never means "a real human is present".

### 10.2 Coverage classification (design intent, unmeasured)

The per-presentation table with its design expectations and prohibited claims is
§8.4; it is not restated here.

`MAY DETECT` (rigidly still printed or screen image, only when genuinely
motionless) · `NOT RELIABLY DETECTABLE` (video replay, moved print, 3-D mask) ·
`OUT OF SCOPE` (virtual camera, injected frames, device attestation).

### 10.3 Prohibited claims (closed list)

No Phase 7 document, report, UI string, log line or commit message may state or
imply: spoof-proof, anti-spoofing, PAD-certified, replay-resistant, mask-resistant,
biometric security, identity assurance, FAR/FRR figures without an approved
protocol, or "production-ready liveness". `LIVE` is necessary-but-not-sufficient
for an attendance decision and is **not** a security verdict.

---

## 11. Data governance and privacy plan (for any future authorized execution)

### 11.1 Data sufficiency by category

| Category | Synthetic sufficient? | Human participants needed? |
|---|---|---|
| A (software contract) | **Yes, entirely** | No |
| B (integration) | **Yes, entirely** (doubles at boundaries) | No |
| C — frame-rate, interruption, dropped frames, stalls, box scaling | **Yes** | No |
| C — lighting, camera, distance, landmark jitter, motionless user | No | **Yes** |
| D — any attack-detection claim | No | **Yes**, with a defined attack set and consent |

### 11.2 Rules for any future human session

1. **Separate authorization.** A human study is a new checkpoint with its own
   owner approval; this plan authorizes nothing.
2. **Data minimization.** Only what a metric needs: per-attempt outcome, reason
   code, timing, and the configured parameter digest. Not images.
3. **Ephemeral by default.** Frames stay in memory for the duration of one
   attempt and are discarded; no image, crop, embedding or landmark file is
   written. If an owner ever authorizes retention, it requires an explicit,
   written retention and disposal decision first.
4. **Consent.** Written informed consent per participant, stating purpose
   (software evaluation), that no attendance record will be created, that no
   identity will be enrolled, and how to withdraw.
5. **No production data.** Employee enrollments, attendance records, journals,
   embeddings and the database are **out of bounds**. Calibrating on employee
   attendance data requires a *separate* explicit authorization and is prohibited
   by default.
6. **Separation.** The validation harness runs against a temporary data root and
   a disabled or absent attendance engine; it must never write to
   `data/attendance` or the audit journal.
7. **Access control.** Harness output (JSON, no imagery) lives under the
   checkpoint's `tmp/` evidence directory, readable by the owner only.
8. **Reporting without sensitive content.** Results contain counts, rates,
   reason codes, configuration digests and timings — never an image, embedding,
   employee identifier or participant identity. Participants are referred to by
   opaque session labels.
9. **Retention.** Default: delete the harness output directory once the report is
   accepted, keeping only the aggregated tables in the committed report. Any
   longer retention is an owner decision.
10. **No biometric material in this checkpoint.** None was accessed, produced or
    stored.

---

## 12. Threshold evaluation strategy

### 12.1 The honest starting point

**No liveness threshold has a value.** `LivenessConfig` has no defaults and
`src.config` exports no instance; the stage cannot run unless a caller supplies a
configuration. Every field below is therefore *not configured*, and the "current
value" column says so. The constants used inside `tests/test_liveness*.py` are
**test fixtures** chosen to make arithmetic exact (quarters, `0.1 × k`,
`1/120`); they are **not** recommendations, defaults, or measured values, and
must never be copied into a configuration as if they were.

Three categories stay strictly separated in this table: **(a)** implementation
state (no value exists), **(b)** previously proposed targets (P7.2 §14
performance budget; P7.2 §15 `TBD`), and **(c)** validation recommendations
(what to measure — never a replacement number).

### 12.2 Parameter table

All fields are declared at `src/config.py:520-569` inside `LivenessConfig`
(`src/config.py:504`), with invariants at `src/config.py:571-667`; all decision
boundaries are in `src/liveness.py` (`_observe` at :822-1000, `_expire` at
:1059-1085). Verified against the digest-identical audited source.

| Parameter | Current value | Controls | Boundary behaviour | Risk if too permissive | Risk if too strict | Evaluating metric / tests | Synthetic? | Real calibration required? | Keep unchanged? |
|---|---|---|---|---|---|---|---|---|---|
| `min_observations` | **not configured** (TBD) | evidence quantity before any decision | `count >= min` (inclusive) | a decision from too little evidence | windows never complete at achievable fps | M-09; A-03, A-23 | **Yes** | Yes — reachability at measured ~2–5 fps | **Yes** |
| `max_observations` | **not configured** (TBD ~2–3× min) | bounded memory | deque cap only; never grants credit | larger memory footprint (still bounded) | window truncation before completion | M-08/M-09; A-06 | **Yes** | Partly (memory is measurable) | **Yes** |
| `min_window_s` | **not configured** (TBD) | minimum temporal span | `span >= min` (inclusive) | decision from a very short sequence | unattainable with slow frames | M-09; A-04, A-23 | **Yes** | Yes — must exceed the frame period | **Yes** |
| `max_window_s` | **not configured** (TBD) | hard window duration | `span > max` → `UNKNOWN` (equality accepted) | a window can drag; slower feedback | premature timeouts, false rejects | M-03/M-09; A-08 | **Yes** | Yes | **Yes** |
| `min_observation_interval_s` | **not configured** (TBD) | burst coalescing | `gap < min` → frame dropped entirely | duplicate frames inflate count | all frames dropped; no window | M-09; A-06 | **Yes** | Partly (needs a real period) | **Yes** |
| `max_frame_gap_s` | **not configured** (TBD) | sequence continuity | `gap > max` → `UNKNOWN` (equality accepted) | a stalled sequence still counts | **every window invalidated** if below the real frame period | M-03; A-07; §8.3 | **Yes** | **Yes** — must exceed the worst real period (≈506 ms at N=100) | **Yes** |
| `min_observation_rate_hz` | **not configured** (TBD) | effective rate floor | `(count-1)/span < min` → `UNKNOWN` | sparse sequences treated as evidence | unreachable on slow hardware | M-03; A-05 | **Yes** | Yes | **Yes** |
| `static_ratio_floor` | **not configured** (TBD) | the single `SPOOF` condition | `max_disp < floor` → `SPOOF` (strict) | still presentations pass → **false accepts** | genuine users rejected → **false rejects** | M-02/M-05; A-02, A-09, A-23 | Arithmetic only | **Yes — the most consequential value** | **Yes** |
| `max_motion_ratio` | **not configured** (TBD) | excessive-motion ceiling | `max_disp > max` → `UNKNOWN` | fast motion treated as evidence | normal motion rejected | M-03; A-09 | **Yes** | Yes | **Yes** |
| `track_centroid_ratio` | **not configured** (TBD) | continuity (displacement) | `>` → `track_broken` | unrelated faces treated as one track | head turns break the window | M-03/M-10; A-15 | **Yes** | Yes | **Yes** |
| `track_iou_floor` | **not configured** (TBD, 0..1) | continuity (overlap) | `<` → `track_broken` | cross-face evidence mixing | jitter breaks the window | M-03; A-15 | **Yes** | Yes | **Yes** |
| `track_scale_drift` | **not configured** (TBD) | continuity (inter-ocular drift) | `>` → `track_broken` | scale change unnoticed | distance changes break the window | M-03; A-15 | **Yes** | Yes | **Yes** |
| `landmark_box_slack` | **not configured** (TBD) | single-frame plausibility | landmark outside slack-expanded box → `landmarks_invalid` | implausible geometry accepted | valid landmarks rejected (jitter) | M-07; A-11 | **Yes** | Yes | **Yes** |
| `live_ttl_s` | **not configured** (TBD, "short") | `LIVE` freshness | `clock - live_at > ttl` expires (equality consumable) | stale positive authorization | `LIVE` expires before the gate reads it | M-11/M-12; A-18 | **Yes** | Yes — relative to frame period | **Yes** |
| `terminal_ttl_s` | **not configured** (TBD) | terminal-state lifetime | `>` expires to `IDLE` | stale answer lingers | repeated decisions for one sequence | M-11; A-19, A-22 | **Yes** | Yes | **Yes** |

**Couplings that constrain any future calibration (must travel with it):**

1. `min_observations >= 2`, `max_observations >= min_observations`,
   `min_window_s <= max_window_s`, `max_frame_gap_s <= max_window_s`,
   `min_observation_interval_s < min_window_s`,
   `static_ratio_floor <= max_motion_ratio` — enforced at construction, so an
   invalid set fails at startup rather than mid-run.
2. `TemporalVerificationConfig.min_consistent_frames = 3`
   (`src/config.py:378`) counts frames **inside one liveness window** — the
   window must admit at least three matched frames or attendance is impossible
   (AUD-14).
3. `max_frame_gap_s` must exceed the real accepted-observation period, which the
   P7.1 baseline puts at ≈184.8 ms (N=1) to ≈505.8 ms (N=100) — an unconsidered
   gap bound silently denies every frame (F-P741-08).
4. `live_ttl_s` interacts with the frame period: a TTL shorter than the pipeline's
   own decision latency would expire `LIVE` before the gate reads it.

### 12.3 What this plan does *not* do

It proposes **no** replacement numbers, no ranges, and no "reasonable defaults".
Selecting values without data would be the same error the P7.2/P7.3 checkpoints
refused to make. The recommendation is procedural: measure the displacement
distribution and frame-period distribution first, then choose.

### 12.4 Clock assumption to be stated in any validation report

Window timing uses the caller's `observed_at`; TTL expiry uses the injected
monotonic clock. Expiration correctness (M-11) is only claimable for a
**monotone non-decreasing** clock. A stalled or backwards clock does not expire an
unconsumed `LIVE` (AUD-08, open). A validation report must either (a) restrict
itself to monotone clocks and say so, or (b) obtain authorization to change the
comparison — which this plan does not request.

---

## 13. Proposed acceptance framework

Four levels, deliberately not collapsible into one pass/fail. **No level is
declared achieved by this document.** The "current evidence" column states only
what exists today.

### Level 1 — Software correctness

| Criterion | Proposed test | Current evidence |
|---|---|---|
| State and transition correctness | A-01, A-16, A-22; every reachable transition exercised | Tests exist (P7.3/R1); **not re-declared here** |
| Boundary correctness | A-07, A-08, A-18, A-23 (both sides of every comparison) | 16 boundary tests exist |
| Lifecycle correctness | A-17, A-19, A-20, A-21 | Tests exist |
| Fail-closed behaviour | A-13, A-21; every rejection path ends non-`LIVE` | Tests exist |
| Single-use enforcement | A-17, B-05, B-11 | Tests exist |
| No bypass in attendance integration | B-02…B-10 | 10 real-loop tests exist |

Level 1 is **believed satisfied on the current tests** and is what a P7.4.2
execution checkpoint would formally re-establish with machine-readable evidence.
It says nothing about real-world behaviour.

### Level 2 — Reproducibility and stability

* Repeatable offline tests, deterministic outcomes under injected clocks (A-24).
* Documented environment (OS, Python, OpenCV, NumPy, CPU, model digests).
* No unexplained regressions; the single known full-suite failure (Phase 6 F3,
  environment-coupled) must remain declared, not absorbed.
* Configuration digest recorded with every evidence artifact.

Current evidence: the trio was re-run here at 109 passed in 3.48 s; the component
harness is deterministic by construction. **Partial.**

### Level 3 — Operational readiness

* Latency and resource evidence **in the loop**, not only in isolation.
* Error handling on real capture paths.
* Camera/environment assumptions documented (resolution, distance, lighting,
  expected frame period).
* Deployment conditions identified.

Current evidence: **none for the product**, because liveness has no product
surface (F-P741-03). The isolated 22.85 µs/observation and 91.38 µs/window figures
exist but are not an operational measurement. **Not achieved.**

### Level 4 — Real-world validation

Requirements before any Level 4 claim: separate authorization; approved data
governance (§11); controlled methodology with a defined attempt and a defined
attack set; sufficiently representative participants, devices and conditions; per
mechanism metrics with stated limitations (§9.3); independent owner review.

Current evidence: **none.** FAR and FRR are **NOT MEASURED** and must not be
quoted from any Phase 7 document.

---

## 14. Risks and blockers, with findings

### 14.1 Findings (this checkpoint)

| ID | Severity | Finding | Source evidence | Practical impact |
|---|---|---|---|---|
| **F-P741-01** | INFO | HEAD advanced `a5bc129` → `161d869` by committing the accepted P7.3/R1 content; digests unchanged, tree clean. | §3.2 | None — no re-baselining needed. |
| **F-P741-02** | LOW | `README.md:10-13` is stale (P7.3 "awaiting review", no P7.3-R1 mention). | `README.md` | Documentation inconsistency only. |
| **F-P741-03** | **MEDIUM** | No enablement path outside tests: `tools/run_integration_demo.py:283` passes no `liveness_config`; no CLI flag; `backend/` has zero liveness references. | `tools/run_integration_demo.py`, `backend/` | Validation must run in-process; Level 3 has no product surface; **no production liveness claim is possible**. |
| **F-P741-04** | **MEDIUM** | AUD-06 open: face-count-policy rejection with one detection is labelled `quality_rejected`. | `_record_liveness_rejection` | Reason-code breakdowns (M-03) are biased; must be caveated. |
| **F-P741-05** | **MEDIUM** | AUD-08 open: stalled/backwards clock never expires an unconsumed `LIVE`. | `_expire` (`clock - anchor > ttl`) | M-11 valid only for monotone clocks; must be an explicit assumption. |
| **F-P741-06** | LOW | AUD-09/10/11–16 remain as recorded (per-instance `track_id`; identity rule inert without status; opening observation not identity-checked; repr/error-message nuances). | audit §17 | Become assumptions/excluded claims; none blocks planning. |
| **F-P741-07** | LOW | Older docs say "83 new liveness tests"; current count is 109. | test files | Evidence inventory uses 109. |
| **F-P741-08** | **MEDIUM** | Hard coupling: `max_frame_gap_s` below the real observation period invalidates every window; measured period is ≈185–506 ms, and 3 `min_consistent_frames` must fit inside one window. | P7.1 §, `src/config.py:378` | Any calibration that ignores it silently disables attendance. Must be a first-class calibration constraint. |
| **F-P741-09** | LOW | Privacy is established by inspection; no test asserts log content contains no geometry/identity. | audit §12; test inventory | Add a log-content assertion in a future authorized test checkpoint. |
| **F-P741-10** | INFO | No liveness threshold value exists anywhere in the repository (correct by design). | `src/config.py` | No rate can be attributed to a shipped configuration. |

### 14.2 Risks to the validation programme

| ID | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| R-01 | A test pass rate is mistaken for liveness accuracy | **High** | Overstated security claims | §7.1 distinctions; §10.3 prohibited-claims list; require the words "NOT MEASURED" |
| R-02 | Synthetic thresholds get promoted to defaults | Medium | Unvalidated behaviour in a real pipeline | §12.1 fixture warning; no-defaults design retained |
| R-03 | A pilot with one volunteer is presented as an error-rate estimate | **High** | Misleading acceptance | §13 Level 4 requirements; per-mechanism reporting; sample-size declaration |
| R-04 | Human study collects more data than needed | Medium | Privacy exposure | §11.2 minimization + ephemeral default |
| R-05 | Calibration picks values that make attendance unreachable | Medium | Denial for every user | §12.2 couplings 1–4 as mandatory checks |
| R-06 | The measurement environment (one 4-core mobile CPU) is treated as general | High | Wrong operational assumptions | Declare environment with every figure; no hardware generalization |
| R-07 | A stalled clock invalidates TTL reasoning | Low in production (`time.monotonic`) | A stale `LIVE` could linger in an exotic harness | Monotone-clock assumption stated; AUD-08 tracked |
| R-08 | Validation expands into optimization | Medium | Scope violation | §15 sequencing; P7.5 explicitly unauthorized |
| R-09 | Progress is claimed without evidence because time passed | Medium | Erosion of the evidence discipline | Evidence tags on every table; no level declared achieved |

---

## 15. Recommended sequencing of future checkpoints

**PROPOSED** — each requires its own owner authorization; none may be assumed.

| Step | Checkpoint | Content | Gate to proceed |
|---|---|---|---|
| 1 | **P7.3 sign-off** | Owner accepts P7.3 + R1 as the implemented baseline | Owner decision (D1) |
| 2 | **P7.2a calibration *design*** | Define *how* to measure each `LivenessConfig` value: displacement distribution, frame-period distribution, fixture/permission rules, the AUD-14 flow constraint. **No values chosen.** | Owner approves the measurement design and the data rules |
| 3 | **P7.4.2 synthetic contract execution** | Execute the A-matrix and B-matrix as a machine-readable harness; produce per-case JSON evidence, configuration digest, environment record; formal Level 1 + Level 2 evidence | A-matrix and B-matrix 100 % pass, or every deviation explained |
| 4 | **P7.4.3 in-loop performance & failure-path evidence** | Measure `observe()` inside `run_live`-style loops; failure-path behaviour (read failure, detector exception, quality storm); Level 3 evidence against a *harness*, with the missing product surface declared | Latency within a stated budget and no fail-open path |
| 5 | **P7.2a calibration execution** (owner-authorized data) | Apply the approved measurement design; propose values with evidence; still **no enablement** | Owner reviews values and residual uncertainty |
| 6 | **P7.4.4 constrained real-world pilot** (optional, separate authorization) | Consented participants, minimal data, per-mechanism outcome counts; explicitly a pilot, not a security estimate | Ethics/governance approval (D3–D5) |
| 7 | **P7.4.5 validation report & decision** | Consolidate Levels 1–4 status; list unsupported claims; recommend (or refuse) an enablement proposal | Owner decision |
| 8 | **Enablement decision** | Separate checkpoint; would also require a product enablement path that does not exist today (F-P741-03) | Owner authorization |
| 9 | **P7.5 / optimization** | Still unauthorized | Separate authorization |

Explicitly out of order and forbidden: executing steps 3–7 now; choosing
thresholds before step 2; any optimization before validation.

---

## 16. Owner decisions required

| # | Decision | Why it is the owner's, not the engineer's |
|---|---|---|
| D1 | Accept this plan, and accept that only Levels 1–2 can be evidenced without human data | Scope and evidentiary ambition are policy |
| D2 | Authorize P7.4.2 synthetic execution (offline, no camera) | Executes code and produces evidence |
| D3 | Decide whether any human-participant study is in scope at all | Ethics, consent, employment context |
| D4 | If yes: approve participant count, recruitment, consent text, and the exact data collected | Personal data governance |
| D5 | Approve retention: this plan proposes **zero image retention**, aggregated metrics only | Data-protection decision |
| D6 | Decide whether `UNKNOWN` counts as a false rejection for FRR (M-05a vs M-05b) | Policy, not mathematics — it changes the denominator |
| D7 | Set the acceptable error-rate targets (if any) for any future pilot | The engineer must not invent acceptance numbers |
| D8 | Define the minimum evidence required before an enablement proposal may be made | Risk appetite |
| D9 | Decide whether AUD-06 and AUD-08 are dispositioned before validation (recommended: AUD-06 before reason-code metrics; AUD-08 before any TTL-under-stalled-clock claim) | Changes what can be validly measured |
| D10 | Fix the environment scope (one camera? which resolution? distance range? lighting classes?) | Defines representativeness |
| D11 | Decide whether a product enablement path (CLI/config) should exist at all before Level 3 can be assessed | Product scope; F-P741-03 |
| D12 | Approve the reporting format and audience for any future results | Disclosure control |

---

## 17. No validation experiments were executed

No genuine-person or spoof-person experiment was run. No liveness window was
driven with real data. No calibration was performed and no threshold was
selected, proposed as a value, or changed. The only command executed in this
checkpoint was the existing offline liveness test modules
(`pytest tests/test_liveness.py tests/test_liveness_live_wiring.py
tests/test_liveness_integration.py -q` → **109 passed, exit 0**) to confirm the
committed tree still reproduces its recorded evidence; it opens no camera and
contains no biometric data.

## 18. No biometrics were collected or accessed

No camera was opened. No image, frame, crop, video, landmark set from a real face,
embedding, or employee record was read, produced, persisted or processed. No
biometric dataset was downloaded. `data/embeddings`, `data/employees`,
`data/face_samples` were not opened; `data/attendance` does not exist. Every
sequence discussed in this plan is *synthetic integer and float geometry* that a
future checkpoint would construct in memory.

## 19. No code, configuration or tests were changed

No change to `src/`, `tests/`, `backend/`, `frontend/`, `tools/`, `migrations/`,
`models/`, `requirements.txt`, `.env`, `pytest.ini`, Dockerfiles or
`docker-compose.yml`. No dependency was installed, upgraded or removed. No
database, schema, attendance record, attendance journal or audit file was
modified. The only files written by this checkpoint are
`docs/PHASE7_4_1_LIVENESS_VALIDATION_PLAN.md` (new) and the two concise
status-document entries described in §20.

## 20. Phase 7.5 and optimization remain unauthorized

Phase 7.5 (hardened liveness / any architectural change), every optimization
candidate O1–O7 (embedding cache, detection-resolution reduction, frame sampling,
threading, etc.), and any threshold change are **not authorized**. Liveness remains
**disabled by default** and **uncalibrated**. Nothing in this document authorizes
execution of the protocol it describes; the plan exists so the owner can decide.

---

## Appendix A — Files and digests referenced by this plan

| File | Role in this plan |
|---|---|
| `src/liveness.py` | component under validation (digest-verified against the audited baseline) |
| `src/config.py` | `LivenessConfig` (15 fields, no defaults); `TemporalVerificationConfig.min_consistent_frames = 3` |
| `src/integration_demo.py` | `run_live` wiring, `_liveness_allows_attendance`, `_apply_liveness_result`, `_record_liveness_rejection` |
| `tools/run_integration_demo.py` | CLI — no liveness flag (F-P741-03) |
| `tests/test_liveness.py` (74) | service contract evidence |
| `tests/test_liveness_integration.py` (25) | helper-level gate/wiring evidence |
| `tests/test_liveness_live_wiring.py` (10) | real `run_live` wiring evidence |
| `tmp/p73_verify/liveness_overhead.json` | isolated component latency evidence |
| `docs/PHASE7_1_CV_BASELINE_REPORT.md` | measured pipeline period (~185–506 ms/frame) |
| `docs/PHASE7_2_LIVENESS_ARCHITECTURE.md` | contract, threat model, all thresholds TBD |
| `docs/PHASE7_3_LIVENESS_IMPLEMENTATION_REPORT.md` | implementation record |
| `docs/PHASE7_3_SOURCE_AUDIT_REPORT.md` | AUD-01…AUD-16 |
| `docs/PHASE7_3_R1_AUDIT_REMEDIATION_REPORT.md` | remediation of AUD-01/02/03/05, AUD-04 |

## Appendix B — Status of the brief's ten validation questions

| # | Question | Answer location | Status |
|---|---|---|---|
| 1 | Does it distinguish its documented static-sequence condition? | §8.1 A-02, A-09; §12.2 | Design verified in source; **behaviour evidenced only synthetically** |
| 2 | Does it fail closed? | A-13, A-21, B-04…B-11 | **SOURCE-REVIEWED** + tests |
| 3 | Are the three outcomes correctly generated? | A-01…A-22 | Tests exist |
| 4 | Lifecycle rules (reset/expire/single-use/window)? | A-16…A-22, B-11, B-13 | Tests exist |
| 5 | Does integration prevent processing without `LIVE`? | B-02…B-10 | 10 real-loop tests |
| 6 | Which conditions create false rejection? | §9.4 | Enumerated; **rates NOT MEASURED** |
| 7 | What can synthetic inputs assess? | §11.1, §8.1–8.2 | Defined |
| 8 | What needs controlled human testing? | §11.1, §13.4 | Defined |
| 9 | Evidence required for readiness? | §13 | Four-level framework proposed |
| 10 | Which security claims remain unsupported? | §10.3 | Closed list |
