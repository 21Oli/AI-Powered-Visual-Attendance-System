# Phase 7.3 — Basic Liveness Implementation Report

**Checkpoint:** P7.3 — Liveness Implementation
**Phase:** Phase 7 — Advanced Liveness & Optimization
**Date:** 2026-11-28
**Status:** IMPLEMENTED — awaiting independent review
**Basis:** the accepted P7.2 architecture ([docs/PHASE7_2_LIVENESS_ARCHITECTURE.md](PHASE7_2_LIVENESS_ARCHITECTURE.md)), implemented without redesign
**Not authorized / not started:** P7.4 validation, any optimization (O1–O7)

Evidence labels: `SOURCE-VERIFIED`, `TEST-VERIFIED`, `PREVIOUSLY-REPORTED`,
`INFERRED`, `NOT-VERIFIED`, `BLOCKED`.

---

## 1. Preflight

### 1.1 Git baseline

| Item | Value |
|---|---|
| Branch | `main` |
| HEAD | `a5bc1299a86a34760829b82f8d906c14676677fd` |
| Modified (tracked) | `DEVELOPMENT_STATUS.md`, `PROJECT_PLAN.md` |
| Untracked (pre-existing) | `docs/PHASE7_1_CV_BASELINE_REPORT.md`, `docs/PHASE7_2_LIVENESS_ARCHITECTURE.md`, `docs/PHASE7_ADVANCED_LIVENESS_OPTIMIZATION_PLAN.md`, `tools/benchmark_cv_pipeline.py`, `tmp/p7_1_benchmark/` |

Identical to the accepted P7.2 baseline: same commit, same modified/untracked
sets. Nothing was staged, committed, stashed or reset at any point.

### 1.2 Architecture re-read and drift check

Re-read against the current source (`camera.py`, `face_detection.py`,
`quality.py`, `face_embedding.py`, `face_recognition.py`,
`temporal_verification.py`, `attendance.py`, `config.py`, `integration_demo.py`,
`unknown_face_handler.py`) and the relevant test modules. No drift since P7.2:
`FaceDetection.landmarks` is still optional/int-quantized/5-point,
`TemporalVerifier` is still frame-count based with no `reset()` call site in
`src/`, the live loop is still strictly sequential with no timestamps on frames,
and attendance is still the sole cooldown/duplicate authority with a separate
non-biometric operator path.

### 1.3 Environment

Windows 10 19045, Intel i5-6300U 2.40 GHz (4 logical CPUs), 7.88 GiB RAM,
Python 3.14.7, OpenCV 5.0.0, NumPy 2.5.3, CPU only. `pytest.ini` is the only
test config; **no linter and no type checker are configured in this repository**
(see §15.4).

---

## 2. What was implemented

| File | Change |
|---|---|
| `src/liveness.py` | **new** — the complete liveness component (~1,060 lines incl. documentation) |
| `src/config.py` | **modified** — `LivenessConfig` added to `__all__` and defined (no defaults, no instance) |
| `src/integration_demo.py` | **modified** — opt-in liveness wiring in `run_live` + four composition helpers |
| `tests/test_liveness.py` | **new** — 58 unit/sequence/state-machine tests |
| `tests/test_liveness_integration.py` | **new** — 25 gate/pipeline/attendance-isolation tests |

Nothing else changed. No recognition, quality, detection, embedding, attendance,
persistence, audit, API, database, frontend, Docker, `.env` or dependency
change (`git status` in §15.1).

### 2.1 Component surface (`src/liveness.py`)

```python
LivenessStatus                         LIVE | SPOOF | UNKNOWN
LivenessState                          IDLE | COLLECTING | LIVE | SPOOF | UNKNOWN
LivenessObservation(frozen)            observed_at, box, landmarks, face_count,
                                       quality_accepted, recognition_matched_id,
                                       recognition_status
LivenessResult(frozen)                 status, reason_code, observations,
                                       window_span_s, track_id, decided_at

LivenessService(*, config, monotonic_clock=time.monotonic)
    .observe(observation) -> LivenessResult | None
    .record_rejected_frame(observed_at, *, face_count, reason) -> LivenessResult | None
    .consume_live() -> bool
    .reset(reason=REASON_RESET) -> None
    .state -> LivenessState
    .track_id -> int
    .observations -> int
```

Conventions copied deliberately from the approved components: frozen dataclasses,
explicit enums instead of booleans, `LivenessInputError(ValueError)` for caller
contract breaches, no import side effects, no camera/model/file/network access,
log lines carrying counters and codes only.

**`LivenessResult` carries no identity, no geometry, no score and no
`confidence` field** — P7.2 §7.1 forbade a confidence value because a heuristic
staticness ratio is not a calibrated probability.

---

## 3. Decision contract

### 3.1 The three outcomes, as implemented

**`LIVE`** — a complete window: `observations >= min_observations`,
`window_span_s >= min_window_s`, effective rate
`(observations - 1) / span >= min_observation_rate_hz`, maximum normalized
displacement inside `[static_ratio_floor, max_motion_ratio]`, no invalidating
event, geometry structurally plausible. Single-use, TTL-bounded, `track_id`-bound.

**`SPOOF`** — exactly one condition (`static_sequence`): a *complete* window whose
maximum normalized displacement stayed below `static_ratio_floor`. Nothing else
can produce it. `TEST-VERIFIED` by
`test_static_sequence_is_spoof`, `test_blur_or_missing_landmarks_never_yields_spoof`,
`test_motion_alone_is_not_spoof_and_excess_is_unknown`.

**`UNKNOWN`** — everything else, fail closed: face lost, multiple faces, quality
rejected, landmarks missing/invalid, track broken, identity changed/ambiguous,
timestamp regression, frame gap, window timeout, observation rate too low,
excessive motion, reset, internal error.

### 3.2 Published reason codes (19)

`variation_observed`, `static_sequence`, `insufficient_observations`*,
`window_too_short`*, `window_timeout`, `face_lost`, `multiple_faces`,
`quality_rejected`, `landmarks_missing`, `landmarks_invalid`, `track_broken`,
`identity_changed`, `identity_ambiguous`, `timestamp_regression`,
`frame_gap_exceeded`, `observation_rate_low`, `excessive_motion`, `reset`,
`internal_error`.

\* **Reserved and never emitted**: no decision is taken below the minimum
observation count or minimum span, so `observe()` cannot reach those branches.
They stay in the published vocabulary for a future explicit `finalize()` path.
Recorded here rather than silently dropped (P7.2 §7.5 listed them).

`LivenessResult.__post_init__` rejects any code outside
`LIVENESS_REASON_CODES`, so the vocabulary cannot drift silently.

### 3.3 Authorization rule

`LIVE` is necessary but **not sufficient**: attendance additionally requires a
`VERIFIED` temporal result (unchanged) and the single-use consumption
(`consume_live()`). `SPOOF`, `UNKNOWN`, `None` and any exception all deny.

---

## 4. Temporal contract (frame-rate independent)

Implemented exactly as P7.2 §8: the window is **seconds + fractions of face
height**, never frame counts, never pixels.

| Rule | Implementation |
|---|---|
| Monotonic frame time | `observation.observed_at`, captured by the caller at frame read (`run_live`: `frame_observed_at = monotonic()` **before** detection) |
| Service clock | injected `monotonic_clock`, used for TTL expiry only |
| Timestamp ordering | `now < last_at` ⇒ `UNKNOWN (timestamp_regression)`; equal timestamps are coalesced, not rejected |
| Burst suppression | gap `< min_observation_interval_s` ⇒ the observation is **dropped entirely** (no evidence, no timing credit), so many frames in a few milliseconds cannot satisfy the window |
| Minimum count | `min_observations` |
| Minimum span | `min_window_s` |
| Maximum span | `max_window_s` ⇒ `UNKNOWN (window_timeout)` |
| Maximum gap | `max_frame_gap_s` ⇒ `UNKNOWN (frame_gap_exceeded)` (dropped frames, camera stall) |
| Effective rate | `(count - 1) / span >= min_observation_rate_hz` at decision time |
| Stale evidence | cannot exist: no state outlives one window, and TTLs are clock-bounded |

Verified: `test_many_frames_in_a_burst_cannot_satisfy_the_window`,
`test_window_uses_seconds_not_frame_counts`, `test_maximum_window_timeout`,
`test_frame_gap_breaks_the_sequence`, `test_observation_rate_floor_is_enforced`,
`test_duplicate_timestamps_are_coalesced_not_rejected` (`TEST-VERIFIED`).

### 4.1 Thresholds — **none invented**

| Parameter | Value in `src/config.py` |
|---|---|
| every field of `LivenessConfig` | **required constructor argument, no default** |
| project-wide constant | **does not exist** (`src.config` exports no `LIVENESS`) |
| pipeline default | stage **disabled** (`run_live(liveness_config=None)`) |

This is deliberate and is the checkpoint's principal blocker: P7.2 §15 left
every value `TBD — REQUIRES EMPIRICAL VALIDATION`, and §4.4 of the P7.3
authorization forbids inventing one. The mechanism is complete, validated and
tested; the numbers are a reviewed configuration decision that has not been made
(finding **F5**).

Test files use a clearly-labelled `FIXTURE_CONFIG` whose docstring states it is
not an engineering threshold — the only place any number appears.

---

## 5. State machine

`IDLE → COLLECTING → LIVE | SPOOF | UNKNOWN`; `reset` from any state lands in
`IDLE`; `RESET` is a transition, not a state; there is no `ERROR` state.

| Transition | Condition | Code |
|---|---|---|
| `IDLE → COLLECTING` | first usable observation | opens window, `track_id += 1` |
| `COLLECTING → COLLECTING` | usable observation, minima not met | `None` |
| `COLLECTING → LIVE` | minima met, displacement in band | sets `_live_at` |
| `COLLECTING → SPOOF` | minima met, displacement below static floor | terminal |
| `COLLECTING → UNKNOWN` | any invalidating event (§6) | terminal |
| `IDLE` + unusable frame | no window existed | **`None`**, no fabricated decision |
| `LIVE` + new observation | never extends | `UNKNOWN (reset)` |
| terminal + new observation | discards the answer, opens a fresh window | `None` |
| any + `reset()` | silent transition | `IDLE` |
| `LIVE` + `live_ttl_s` elapsed | expiry | `IDLE` |
| `SPOOF`/`UNKNOWN` + `terminal_ttl_s` elapsed | expiry | `IDLE` |
| any + exception | fail closed | `UNKNOWN (internal_error)` |

`TEST-VERIFIED` by the state tests in `tests/test_liveness.py` (initial state, all
three terminal paths, single-use, expiry, reset, non-extension, exception
conversion, terminal reported once).

One deliberate behavioural detail: a terminal result is **reported once**. If a
caller keeps feeding observations without resetting, the next observation
silently opens a new window rather than deadlocking (P7.2 §9.5 pseudocode).

---

## 6. Identity and track binding

Geometric only (P7.2 §10.1), evaluated between consecutive accepted observations:

- centroid displacement / face height `<= track_centroid_ratio`
- box IoU `>= track_iou_floor`
- inter-ocular distance change / face height `<= track_scale_drift`

Recognition identity is a **consistency requirement, never the binding**: at most
one matched employee ID per window. The first non-`None` matched ID becomes the
window's reference; a different ID ⇒ `identity_changed`, a non-`MATCHED` status
or a `matched` status without an ID ⇒ `identity_ambiguous`.

| Event | Behaviour | `TEST-VERIFIED` |
|---|---|---|
| Face A opens the window | `track_id += 1`, evidence starts at zero | `test_idle_to_collecting_on_first_observation` |
| Face A disappears | `UNKNOWN (face_lost)`, window cleared, verifier reset | `test_face_disappearance_terminates_and_reappearance_starts_over` |
| Face A reappears | new window from zero, new `track_id` | same |
| Face B appears | new window, no carried evidence | same |
| Track discontinuity (jump) | `UNKNOWN (track_broken)`, no evidence transfer | `test_track_discontinuity_terminates_the_window`, `test_new_track_does_not_inherit_old_evidence` |
| Identity changes mid-window | `UNKNOWN (identity_changed)` | `test_identity_change_terminates_the_window` |
| Non-matched inside the window | `UNKNOWN (identity_ambiguous)` | `test_non_matched_recognition_inside_the_window_is_ambiguous` |
| Two faces | `UNKNOWN (multiple_faces)` (single-face policy authoritative) | `test_multiple_faces_fail_closed` |

**Anti-transplant guarantee:** evidence cannot authorize a face it was not
collected from, because (a) a new window always starts empty, (b) every
invalidation clears everything, (c) the temporal verifier is reset on every
non-`LIVE` outcome **and** on every new window, and (d) a `LIVE` result is bound
to its `track_id` and refused if the service has moved on.

---

## 7. Reset rules (all accepted conditions)

| Event | Outcome | Reset |
|---|---|---|
| Face disappears (0 detections) | `UNKNOWN (face_lost)` | full |
| Multiple faces (>1) | `UNKNOWN (multiple_faces)` | full |
| Quality gate rejection | `UNKNOWN (quality_rejected)` | full |
| Missing landmark set | `UNKNOWN (landmarks_missing)` | full |
| Wrong count / implausible geometry | `UNKNOWN (landmarks_invalid)` | full |
| Track discontinuity | `UNKNOWN (track_broken)` | full |
| Identity change / ambiguity | `UNKNOWN (identity_changed/ambiguous)` | full |
| Timestamp regression | `UNKNOWN (timestamp_regression)` | full |
| Frame gap exceeded | `UNKNOWN (frame_gap_exceeded)` | full |
| Window timeout | `UNKNOWN (window_timeout)` | full |
| Rate below floor | `UNKNOWN (observation_rate_low)` | full |
| Excessive motion | `UNKNOWN (excessive_motion)` | full |
| Explicit reset / consumed `LIVE` | silent / single-use | full |
| Application restart | nothing persisted ⇒ `IDLE` by construction | n/a |
| Internal exception | `UNKNOWN (internal_error)` | full |

Reset clears counts, span, running extrema, identity reference, TTL stamps and
the window deque — **no partial credit, no decay, no carry-forward**
(`test_reset_clears_everything`).

**Ordinary capture failure is never `SPOOF`.** Only the static-sequence rule can
produce `SPOOF`; blur, occlusion, low fps, dropped frames, camera stalls and
excessive motion are all `UNKNOWN`.

---

## 8. Single-use authorization

`LivenessService.consume_live()` is the only way to authorize, and it clears the
state **before** returning `True`. Evidence:

| Claim | Test | Result |
|---|---|---|
| first consume succeeds | `test_gate_accepts_one_fresh_live_result` | pass |
| second consume fails | `test_live_is_single_use`, `test_gate_rejects_a_reused_live_result` | pass |
| expired `LIVE` cannot be consumed | `test_expired_live_cannot_be_consumed`, `test_gate_rejects_an_expired_live_result` | pass |
| `LIVE` from track A cannot authorize track B | `test_gate_rejects_a_result_from_an_earlier_window` | pass |
| a previous sequence cannot authorize a new one | `test_second_window_cannot_reuse_the_first_authorization` | pass |
| `LIVE` cannot survive a reset | `test_reset_invalidates_a_live_authorization` | pass |
| an exception never produces `LIVE` | `test_exception_inside_liveness_blocks_attendance`, `test_consume_live_fails_closed_when_the_clock_breaks` | pass |
| observing after `LIVE` does not extend it | `test_observing_after_live_never_extends_it` | pass |

No reusable boolean flag exists anywhere: the gate is
`status is LIVE and track_id matches and consume_live()` (`src/integration_demo.py::_liveness_allows_attendance`),
and `consume_live()` is a one-shot state transition.

A broken clock cannot authorize: at the decision point a clock failure returns
`UNKNOWN (internal_error)` instead of `LIVE`, and `consume_live()` returns
`False` after clearing state (found by a failing test and fixed — see §12).

---

## 9. Integration path

Implemented in `src/integration_demo.py::run_live`, **opt-in**:

```python
run_live(..., liveness_config: LivenessConfig | None = None)
```

`None` (the default) means the stage does not exist in the run: no service, no
observations, no console lines, byte-identical behaviour to pre-P7.3
(`TEST-VERIFIED` by `test_liveness_disabled_preserves_existing_behaviour` and the
unchanged demo suites, 91 tests).

Actual per-frame order (liveness enabled), reflecting P7.2 §6.2's interleaved
architecture:

```text
read_frame ──► frame_observed_at = monotonic()          # frame-read instant
   └► detect ──► assess_frame_faces (single-face policy)
        ├─ no face / multiple faces → print + record_rejected_frame → UNKNOWN → verifier.reset
        └─ assess_face
             ├─ rejected → print + record_rejected_frame(quality) → UNKNOWN → verifier.reset
             └─ ACCEPT → crop → recognize(crop)
                          ├─ liveness.observe(observation with THIS frame's recognition)
                          ├─ apply: non-LIVE → verifier.reset(); new window → verifier.reset()
                          └─ verifier.update(recognition)
                               └─ VERIFIED → gate(consume LIVE ∧ track match)
                                    ├─ allowed → attendance.update / durable_service.process
                                    └─ denied  → print "attendance withheld (liveness)"
```

### 9.1 Deviations from the P7.2 sketch (all deliberate, all recorded)

1. **Intra-frame order**: the P7.2 §12.3 sketch called `observe()` before
   `recognize()`. The implementation recognizes first, then observes, so the
   observation carries *this* frame's recognition outcome — which P7.2 §10.3's
   identity-consistency rule requires. The architecture (interleaved, both per
   frame, gate after both) is unchanged; only the order inside one iteration
   differs. Consequence: liveness never sees a recognition result from an
   earlier frame, and no stale identity can leak into a window.
2. **`LivenessState` enum** added. P7.2's API sketch returned
   `LivenessStatus | None`; that conflates `COLLECTING` with `IDLE`. The accepted
   §9.1 five-state machine is modelled directly instead.
3. **`record_rejected_frame()`** added beyond the minimal P7.2 §12.2 surface, so
   the two upstream rejection paths cannot fabricate a box or landmarks.
4. **New-window verifier reset** added (`_apply_liveness_result`), implementing
   the P7.2 §10.4 membership rule rather than only per-frame invalidation.
5. **`landmark_box_slack`** added to the config (implied by P7.2 §5.1's
   "landmarks inside a bounded multiple of the box" but absent from the §15
   table). It remains `TBD` like every other value.

### 9.2 Consequences worth stating plainly

- A `LIVE` result must be consumed **on the frame that produced it**. If the
  temporal streak is not yet `VERIFIED` at that instant, the window is spent;
  the next observation opens a new one. This is fail-closed and self-healing, at
  the cost of one extra window in the worst case.
- Because a new window resets the temporal streak, a second attendance event
  (e.g. check-out) requires a fresh full window each time. Cooldown semantics are
  unaffected (they live in `AttendanceEngine`).

---

## 10. Attendance isolation

| Requirement | Status |
|---|---|
| `UNKNOWN` blocks attendance | `TEST-VERIFIED` (`test_unknown_status_blocks_attendance`) |
| `SPOOF` blocks attendance | `TEST-VERIFIED` (`test_spoof_blocks_attendance_and_clears_the_streak`) |
| exceptions block attendance | `TEST-VERIFIED` (`test_exception_inside_liveness_blocks_attendance`) |
| reset invalidates pending authorization | `TEST-VERIFIED` (`test_reset_invalidates_a_live_authorization`, `test_gate_rejects_a_result_from_an_earlier_window`) |
| cooldown remains authoritative | `TEST-VERIFIED` (`test_attendance_cooldown_is_unchanged_by_liveness`: created → suppressed) |
| duplicate suppression unchanged | same test |
| journal schema unchanged | `TEST-VERIFIED` (`test_attendance_event_schema_is_unchanged`: exactly `event_id, employee_id, event_type, occurred_at`) |
| event type values unchanged | `TEST-VERIFIED` (`check_in`, `check_out`) |
| operator (non-biometric) path untouched | `TEST-VERIFIED` (`test_operator_checkout_path_is_untouched_by_liveness`) |
| liveness creates no attendance state | `TEST-VERIFIED` (`test_liveness_never_creates_attendance_state_on_its_own`) |

`src/liveness.py` imports neither `src.attendance` nor
`src.temporal_verification` nor `src.face_recognition`; it only *consumes* the
observation contract. No attendance code was modified.

---

## 11. The eight P7.2 findings — traceability

The register is the six findings recorded in the P7.2 checkpoint report §M plus
the two unresolved questions carried forward in the P7.2 architecture §19
(b, c). Nothing is merged, reinterpreted or dropped.

| ID | Finding | Resolution required | Implementation approach | Test / evidence | Status |
|---|---|---|---|---|---|
| **F1** | Replayed video, hand-moved print and 3-D masks are not reliably detectable | Honest disclosure; no spoof-resistance claim | Module docstring states the limitation in its own section; attack matrix §16 of P7.2 restated; no `LIVE` claim of genuineness anywhere | Doc review; `LIVE` naming kept literal ("this sequence varied") | **DEFERRED — documented, unfixable in this approach** |
| **F2** | A genuine motionless user may be falsely rejected (`SPOOF`); FRR unmeasured | Narrow the rule and make rejection recoverable | Exactly one `SPOOF` condition; `static_ratio_floor` isolated as the single tuning knob; terminal TTL + next-frame new window make retry automatic; console line is informational, not an accusation | `test_static_sequence_is_spoof`, `test_terminal_result_is_reported_once_then_a_new_window_opens` | **PARTIALLY ADDRESSED — FRR deferred to P7.4** |
| **F3** | `TemporalVerifier.reset()` had no call site; a streak survived face disappearance (defect D-1) | Reset the verifier whenever a sequence is invalidated | `_apply_liveness_result()` resets on every non-`LIVE` terminal **and** on every new window | `test_spoof_blocks_attendance_and_clears_the_streak` asserts the streak restarts; `test_second_window_cannot_reuse_the_first_authorization` | **ADDRESSED (liveness path only)** — legacy disabled path intentionally unchanged |
| **F4** | Landmarks are optional and integer-quantized (±1 px) | Treat absence as normal; normalize all distances | `landmarks=None` ⇒ `UNKNOWN (landmarks_missing)`; every distance divided by face height; plausibility tolerates detector points outside the box via `landmark_box_slack` | `test_blur_or_missing_landmarks_never_yields_spoof`, `test_observation_builder_preserves_absent_landmarks` | **ADDRESSED (mechanism)** — real-world frequency deferred |
| **F5** | All thresholds are `TBD`; satisfiability at the measured ~5 fps is unknown | Do not invent values; keep the mechanism threshold-independent | No defaults, no project-wide instance, stage disabled by default; window logic is time-based so satisfiability is measurable | `test_config_has_no_defaults`, `test_no_project_wide_liveness_configuration_exists`, `test_config_rejects_each_invariant_violation` | **BLOCKED for enablement** — needs P7.2a calibration |
| **F6** | `README.md` still said "Phase 7 … UNLOCKED — NOT STARTED" | Correct the stale status line | Updated the README status block to the current Phase 7 position | Doc review | **ADDRESSED (documentation only)** |
| **F7** | Landmark *assignment* consistency across frames is unverified | Document the assumption; fail closed if it breaks | Assumption documented in `_normalized_max_displacement`; a re-ordered set produces a large displacement ⇒ `EXCESSIVE_MOTION`/`TRACK_BROKEN` (`UNKNOWN`), never a false `LIVE` | Doc review; reasoning from `test_motion_alone_is_not_spoof_and_excess_is_unknown` | **NOT RESOLVED — documented; measurement deferred to P7.4** |
| **F8** | Distribution of zero-displacement windows for genuine users is unknown | Measure before fixing `static_ratio_floor` | Guarded by the above: no value shipped, so no unvalidated behaviour can reach production | `test_config_has_no_defaults` | **NOT RESOLVED — deferred to P7.4** |

No finding is claimed resolved by code alone where the claim needs measurement.

---

## 12. Tests and results

### 12.1 New tests (83)

| File | Count | Coverage |
|---|---|---|
| `tests/test_liveness.py` | 58 | contract/statuses/reason codes, result shape and repr (no identity), input validation, config invariants and frozen-ness, temporal rules (count, span, burst, timeout, gap, regression, duplicate timestamps, rate, "seconds not frames"), static vs varied vs excessive motion, plausibility, all state transitions, terminal persistence/expiry, exception → `UNKNOWN`, single-use/expiry/reset invalidation, identity and track binding, bounded window, purity, instance isolation |
| `tests/test_liveness_integration.py` | 25 | observation builder, gate matrix (fresh/reused/expired/wrong-track/non-LIVE/none), disabled-path parity, enabled-path gating, `SPOOF`/`UNKNOWN`/exception blocking, streak clearing, single-use consumption, second-window independence, cooldown unchanged, identity change, event-schema preservation, operator path, no project-wide config |

`83 passed in 1.27 s`.

Two defects were found and fixed by these tests during implementation:

1. `LIVE` could be emitted while the injected clock raised at decision time (it
   fell back to the frame timestamp). Now a clock failure at the decision point
   returns `UNKNOWN (internal_error)` — the P7.3 §4.6 rule "exceptions never
   result in `LIVE`". Caught by `test_exception_inside_liveness_blocks_attendance`.
2. An initial `state` property leaked a string sentinel from an enum-typed API.
   Replaced with the explicit `LivenessState` enum (deviation 2, §9.1).

### 12.2 Regression suites

| Suite | Result |
|---|---|
| `test_liveness.py` + `test_liveness_integration.py` | **83 passed** |
| Related CV/temporal/attendance/config: `test_temporal_verification`, `test_attendance_engine`, `test_face_detection`, `test_quality`, `test_face_recognition`, `test_face_embedding`, `test_unknown_face_handler`, `test_config` | **598 passed** |
| `test_integration_demo`, `test_run_integration_demo_cli` | **91 passed** |
| Full offline suite | see §12.3 |

### 12.3 Full offline suite

```text
1 failed, 4224 passed, 43 skipped in 283.78s (0:04:43)
EXIT:1
```

**The single failure is pre-existing and unrelated to liveness:**

```text
tests/test_provision_negative_schema_cases.py::test_cli_refuses_a_wrong_target_before_connecting
  expected 'target_database_mismatch' in stderr, received 'provision-negative: target_forbidden_database'
```

This is exactly the Phase 6 acceptance finding **F3** — recorded in
`docs/PHASE6_DOCKER_DEPLOYMENT.md` §… ("4,141 passed, 1 failed, 43 skipped") and
the `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` entry, where the same test and the
same `target_database_mismatch` / `target_forbidden_database` messages are named
as an environment-coupled failure caused by the workspace `.env` naming a
forbidden database. It is **reported, not hidden, not repaired and not
reclassified** (the Phase 7 plan explicitly forbids absorbing it). No liveness
module, test or configuration touches the provisioning CLI.

The count difference from Phase 6 (4,141 → 4,224 passed) is the 83 new liveness
tests; skips are unchanged at 43.

---

## 13. Privacy and security review

| Requirement | Evidence |
|---|---|
| No images or crops persisted | the component never receives an image; `LivenessObservation` has no pixel carrier (`test_observation_carries_no_pixels_or_vectors`) |
| No landmarks or vectors logged | log statements emit status, reason code, observation count and rounded span only; verified by reading every `_logger` call in `src/liveness.py` and by captured test output |
| No identity-linked traces persisted | nothing is written anywhere; `recognition_matched_id` lives only in the bounded window and is cleared on reset |
| No network calls | `src/liveness.py` imports `math`, `time`, `collections`, `dataclasses`, `enum`, `typing`, `src.config`, `src.logging_setup` only |
| No secrets | none read, none logged |
| No bypassable default path | `LIVE is necessary but not sufficient`; the gate is one `and`; the stage is absent unless a caller supplies a config |
| No fail-open exception handling | exceptions become `UNKNOWN`; the gate denies `None`, `UNKNOWN`, `SPOOF`; a broken clock denies |
| No stale authorization | single-use + TTL + `track_id` binding + reset-on-invalidate (`§8` table) |
| Attendance/journal untouched | §10 table; no attendance module modified |

---

## 14. Performance

### 14.1 Measured component overhead (`SOURCE-VERIFIED`, measured this checkpoint)

Measured with `tmp/p73_verify/measure_liveness_overhead.py` (temporary,
untracked, isolated harness: synthetic observations, synthetic configuration,
log directory redirected into that folder, no camera/model/image/employee data).
Observations are pre-built **before** timing, so the figures are
`LivenessService.observe()` cost only. 20 batches × 100 windows × 4 observations
= 2,000 windows / 8,000 observations per run.

| Run | per-observation p50 | p95 | max | per-window p50 | p95 | max |
|---|---|---|---|---|---|---|
| 1 | 33.46 µs | 53.89 µs | 78.37 µs | — | — | — |
| 2 | 22.87 µs | 31.82 µs | 39.64 µs | — | — | — |
| 3 (full) | **22.85 µs** | 35.14 µs | 50.56 µs | **91.38 µs** | 140.57 µs | 202.23 µs |

All 2,000 windows closed as `LIVE` in every run (the synthetic sequence is the
varied one), so the measurement includes the decision path, not only
accumulation.

**Against the P7.2 proposed budget** (`PROPOSED — NOT YET MEASURED` there):

| Proposed target | Measured | Verdict |
|---|---|---|
| ≤ 0.05 ms (50 µs) per observation | 22.9–33.5 µs p50 | **met** |
| ≤ 0.1 ms (100 µs) per window close | 91.4 µs p50 for a 4-observation window | **met, narrowly** |
| 0 additional detector calls / inference / model loads | structurally zero (no such call exists in the module) | **met by construction** |
| ≤ 8 KiB additional memory per window | a bounded deque (`maxlen`) of frozen 7-field records, no image data | **met by construction, not measured** |
| ≈ 0 change to end-to-end latency | 91 µs per window vs a measured 185 ms frame ⇒ ≈0.05 % | **met arithmetically** |

**Honest caveats:** run-to-run variance at this scale is large (p50 22.9 vs
33.5 µs across runs), so the defensible reading is "tens of microseconds", not a
specific figure; the numbers come from one 4-core mobile-class CPU under a
CPython 3.14 build; and the per-window p95 (140 µs) and max (202 µs) exceed the
100 µs proposal, so the budget is met **at the median only**. No optimization was
performed or needed on this evidence, and none was authorized.

**What this is not:** not an end-to-end pipeline latency, not a robustness or
accuracy measure, and not a threshold-calibration result — the configuration
values were synthetic test values (no shipped default exists).

**What this measures:** the liveness stage only, in isolation, with synthetic
observations, on the reference machine. It is **not** an end-to-end pipeline
figure, adds no claim about recognition or detection, and no optimization was
performed (P7.1's O1/O6 remain unimplemented and unauthorized).

### 14.2 Why no end-to-end re-measurement

The P7.1 baseline covers the unchanged stages (detection 141 ms, embedding 41 ms,
`recognize()` 42/69/361 ms at N = 1/10/100). Liveness adds no inference, no
allocation of image data and no I/O, so a full re-run would re-measure unchanged
code; §14.1 measures the only thing that changed.

### 14.3 Threshold values

None. See §4.1 — every value is `TBD — REQUIRES EMPIRICAL VALIDATION`, and no
satisfiability claim at ~5 fps can be made until calibration (F5).

---

## 15. Verification

### 15.1 Git and scope

| Check | Result |
|---|---|
| HEAD | `a5bc1299a86a34760829b82f8d906c14676677fd` (unchanged) |
| Staged | none |
| Commits | none |
| Branch switches / stash / reset / clean | none |
| Files changed | `src/config.py`, `src/integration_demo.py` |
| Files added | `src/liveness.py`, `tests/test_liveness.py`, `tests/test_liveness_integration.py`, this report |
| Files updated | `DEVELOPMENT_STATUS.md`, `PROJECT_PLAN.md`, `README.md`, `docs/PHASE7_2_LIVENESS_ARCHITECTURE.md`, `docs/PHASE7_ADVANCED_LIVENESS_OPTIMIZATION_PLAN.md` |
| `src/attendance.py`, `src/temporal_verification.py`, `src/face_recognition.py`, `src/quality.py`, `src/face_detection.py`, `src/face_embedding.py`, `src/camera.py` | **unchanged** |
| `requirements.txt`, `.env`, Dockerfiles, compose, `migrations/`, `frontend/` | **unchanged** |
| Optimization code (caching, downscaling, sampling, threads) | **none added** |

### 15.2 Code quality checks

| Check | Result |
|---|---|
| `py_compile` on `src/liveness.py`, `src/config.py`, `src/integration_demo.py` | pass |
| Import smoke (no side effects, no camera/model touch) | pass |
| Linting | **NOT VERIFIED — no linter is configured in this repository** (no `ruff`/`flake8`/`pyproject` tooling) |
| Type checking | **NOT VERIFIED — no type checker is configured** (`mypy`/`pyright` absent) |

### 15.3 Data and runtime integrity

| Check | Result |
|---|---|
| Camera opened | no |
| Real employee records / embeddings read | no |
| Attendance or audit records written | no |
| Database accessed or migrated | no |
| Journal files created | no (tests use the in-memory engine only) |
| `data/` modified | no new attendance/embedding artefacts; `data/logs/app.log` is appended by the project's existing logging setup when any `src` module is imported, exactly as the pre-existing suite already does |
| Benchmark results altered | no (`tmp/p7_1_benchmark/` untouched) |
| Temporary verify artefacts | `tmp/p73_verify/` (log only, untracked) |

---

## 16. Limitations

1. **Not replay-resistant.** Video replay, hand-held photos and 3-D masks pass
   (F1). No wording in the code or docs claims otherwise.
2. **Motionless genuine users can be rejected** (`SPOOF`), and FRR is unmeasured
   (F2, F8).
3. **The stage cannot be enabled** until thresholds are calibrated (F5): there is
   no default configuration and the pipeline default is off. Anyone enabling it
   must supply a reviewed `LivenessConfig` and accepts unvalidated behaviour.
4. **Landmark availability** makes `UNKNOWN` the common outcome on faces the
   detector sees without landmarks (F4); this is fail-closed but will look like
   friction in operation.
5. **Landmark ordering is assumed stable** across frames (F7). A reordering
   produces `UNKNOWN`, never a false `LIVE`, but it also cannot be detected
   precisely today.
6. **`LIVE` must be consumed on the frame that produced it** (§9.2); a window can
   be spent without an attendance decision.
7. **Legacy defect D-1 remains on the disabled path**: with liveness off, a
   temporal streak still survives face disappearance exactly as before. Fixing
   that is a separate change to `src/temporal_verification.py` and was not
   authorized here.
8. **No multi-face support** and none designed (single-face policy is
   authoritative).
9. **The `run_live` loop itself is not exercised by tests** (it needs a camera).
   Its logic is covered through the extracted helpers plus the simulated
   `Pipeline` in `tests/test_liveness_integration.py`; the literal loop wiring is
   `SOURCE-VERIFIED` by reading, not `TEST-VERIFIED`. Reported as such.

---

## 17. Acceptance criteria

| Criterion | Status |
|---|---|
| Preflight completed | met (§1) |
| Git baseline verified | met (§1.1, §15.1) |
| P7.2 architecture preserved | met (with five recorded deviations, §9.1) |
| Eight findings traced and dispositioned | met (§11) |
| `LivenessService` implemented | met (§2) |
| `LIVE`/`SPOOF`/`UNKNOWN` contract implemented | met (§3) |
| Temporal window correctly implemented | met (§4) |
| Timestamp validation implemented | met (§4) |
| Identity/track binding implemented | met (§6) |
| Reset rules implemented | met (§7) |
| Single-use authorization implemented | met (§8) |
| Static-sequence logic within accepted limits | met (§3.1) |
| Liveness integrated into the pipeline | met (§9) — opt-in, caller-supplied config |
| `TemporalVerifier.reset()` issue addressed or blocked | **addressed on the liveness path**, explicitly blocked on the legacy path (§11 F3, §16.7) |
| Attendance cannot bypass liveness | met (§10) |
| Existing attendance rules unchanged | met (§10) |
| All focused tests pass | met — 83 (§12) |
| Existing regression suite results reported | met — 598 + 91 + full suite (§12) |
| Privacy/security review completed | met (§13) |
| No optimization implemented | met (§15.1) |
| Documentation complete | met (§18) |
| Git/data/runtime integrity verified | met (§15) |
| Unverified claims explicitly identified | met (§15.2 lint/type, §16) |

---

## 18. Documentation updated

- **new** `docs/PHASE7_3_LIVENESS_IMPLEMENTATION_REPORT.md` (this file)
- `docs/PHASE7_2_LIVENESS_ARCHITECTURE.md` — implementation-status note added;
  the accepted design text is otherwise unchanged
- `docs/PHASE7_ADVANCED_LIVENESS_OPTIMIZATION_PLAN.md` — P7.3 marked implemented
- `DEVELOPMENT_STATUS.md` — Phase 7 block extended
- `PROJECT_PLAN.md` — roadmap and Phase 7 section updated
- `README.md` — stale Phase 7 status line corrected (finding F6)

---

## 19. Next checkpoint and authorization boundary

**P7.3 ends here.** Not started: P7.4 validation, any real-biometric capture, any
camera use, any live attendance test, and every optimization (O1–O7).

Recommended next step, in this order:

1. **Owner review of this implementation** (the four substantive items are: the
   intra-frame ordering, the `LivenessState` enum, the absent default
   configuration, and the new-window verifier reset).
2. **P7.2a Threshold Calibration Design** — the blocker for enabling the stage
   (F5): define *how* each `TBD` value would be measured, with what data.
3. **P7.4 Liveness Validation** — only after (1) and (2), with consented or
   licensed data and no attendance writes.

**Position at the end of this checkpoint:**

- `P7.1 — BASELINE: COMPLETE — ACCEPTED WITH FINDINGS`
- `P7.2 — LIVENESS ARCHITECTURE: COMPLETE — ACCEPTED WITH FINDINGS`
- `P7.3 — LIVENESS IMPLEMENTATION: COMPLETE — AWAITING INDEPENDENT REVIEW (uncalibrated; stage disabled by default)`
- `P7.4 — LIVENESS VALIDATION: NOT STARTED`
- `OPTIMIZATION IMPLEMENTATION: NOT AUTHORIZED`
