# Phase 7.4.2 — Synthetic Contract Validation Report

**Checkpoint:** P7.4.2 — Synthetic Contract Validation
**Subject:** `src/liveness.py`, its `LivenessConfig`, and its integration wiring in
`src/integration_demo.py`
**Nature:** software-contract validation with synthetic, non-biometric inputs only
**Date:** 2026-11-29
**Status:** **PASS WITH FINDINGS**

**This checkpoint validates software behaviour and contract consistency only.** It
does not establish biometric accuracy, presentation-attack-detection effectiveness,
security effectiveness, calibrated thresholds, or production readiness.

---

## 1. Executive summary

The existing liveness implementation was validated against its documented software
contracts using the repository's own deterministic, hardware-free test suites. No
source, configuration, test, or data file was modified; no new test was added; no
camera, model, image or biometric material was used.

**Headline results**

| Suite | Command | Result |
|---|---|---|
| `tests/test_liveness.py` | `.venv/Scripts/python.exe -m pytest tests/test_liveness.py` | 74 passed |
| `tests/test_liveness_integration.py` | (same invocation, three files) | 25 passed |
| `tests/test_liveness_live_wiring.py` | (same invocation, three files) | 10 passed |
| **Liveness subtotal** | three files in one run | **109 passed, 0 failed, exit 0, 7.08 s** |
| Full offline suite | `.venv/Scripts/python.exe -m pytest -q` | **4250 passed, 1 failed, 43 skipped, 297.32 s, exit 1** |

The single full-suite failure is
`tests/test_provision_negative_schema_cases.py::test_cli_refuses_a_wrong_target_before_connecting`,
the pre-existing Phase 6 **F3** environment-coupled case already disclosed in
`docs/PHASE6_DOCKER_DEPLOYMENT.md` (~line 799). It is unrelated to liveness and is
not introduced by this checkpoint.

**No CRITICAL or HIGH finding was identified.** The contract behaviours exercised
(state machine, `LIVE`, `SPOOF`, `UNKNOWN`, single-use consumption, boundaries,
track/identity binding, integration gating) match their documented contracts.
Two previously recorded low-severity issues were re-exercised with direct evidence:

* **AUD-08 (re-confirmed, LOW):** a backwards or stalled injected clock does **not**
  expire an unconsumed `LIVE`; a raising clock does fail closed. Demonstrating this
  at runtime (not only by reading `>` in `_expire`) is a new piece of evidence for a
  known finding, not a new defect.
* **AUD-06 (unchanged, LOW):** the rejection recorder still maps a rejection to a
  reason code by `face_count`, so a face-count-policy rejection that carried exactly
  one detection would be labelled `quality_rejected`. Cosmetic; no decision effect.

**Acceptance recommendation:** `PASS WITH FINDINGS` for synthetic software contract
validation. This does not mean the liveness feature is safe, accurate, spoof-
resistant, or ready for production.

---

## 2. Checkpoint scope and authorization

### 2.1 Authorized and performed

Read-only source inspection; execution of the existing liveness unit/integration/
wiring tests; execution of the offline full test suite; collection of reproducible
evidence; two temporary probe scripts placed **outside the repository** (in the
system temp directory) to obtain direct runtime evidence for boundary, `SPOOF`,
reset and `AUD-08` clock behaviour; creation of this report.

### 2.2 Not authorized and not performed

No source, configuration, test, fixture, or data modification. No new test added to
the repository. No threshold change, parameter sweep, or calibration. No camera,
webcam, video, photograph, recorded footage, employee data, enrollment image, real
embedding, production attendance data, or previously collected biometric dataset. No
human-subject or biometric-accuracy test. No claim of PAD effectiveness. No new
dependency. No Docker, deployment, frontend or backend product change. No attendance
record, audit journal, database, or embedding mutation. No Git operation of any kind
(no stage, commit, push, pull, fetch, switch, reset, stash, clean, rebase, amend).

### 2.3 Isolation guarantees relied upon

* The liveness unit tests are deterministic: synthetic integer/float geometry and an
  injected clock; no files, network, camera or model.
* The wiring tests monkeypatch `CameraService`, `FaceDetector`, `FaceQualityAssessor`,
  `FaceEmbedder`, the recognizer, `LivenessService` (a spy), and `AttendanceEngine`
  (a recording double), and use `tmp_path` for settings. No durable attendance is
  written and no real camera is opened.
* The probes construct `LivenessService` directly with a synthetic clock and
  synthetic observations. They import only `src.config` and `src.liveness`.

---

## 3. Preflight repository baseline

| Item | Value | Tag |
|---|---|---|
| Repository root | `C:\Users\olibe\Desktop\AI-Powered-Visual-Attendance-System` | EXECUTED |
| Project | AI-Powered Visual Attendance System | EXECUTED |
| Branch | `main` | EXECUTED |
| HEAD | `161d869adaae90b30020cf42de218b287fb87f02` | EXECUTED |
| Working tree at start and end | unchanged (list below) | EXECUTED |
| Git writes | none | EXECUTED |

**Pre-existing working-tree entries (preserved, not repaired)**

```
 M DEVELOPMENT_STATUS.md
 M PROJECT_PLAN.md
?? docs/PHASE7_2A_THRESHOLD_CALIBRATION_DESIGN.md
?? docs/PHASE7_4_1_LIVENESS_VALIDATION_PLAN.md
```

`DEVELOPMENT_STATUS.md` and `PROJECT_PLAN.md` carry the pre-existing P7.4.1 edits;
`docs/PHASE7_4_1_LIVENESS_VALIDATION_PLAN.md` and
`docs/PHASE7_2A_THRESHOLD_CALIBRATION_DESIGN.md` are untracked deliverables of the
two preceding checkpoints. This checkpoint's only new file is this report.

---

## 4. Source baseline comparison

| File | Accepted P7.3-R1 baseline (MD5) | Current (MD5) | Result |
|---|---|---|---|
| `src/liveness.py` | `040131db75693022abf03a1d46fd7f78` | `040131db75693022abf03a1d46fd7f78` | **MATCH** |
| `src/config.py` | `3d9b0d36a8ef0e1e70550cc3e45b2da3` | `3d9b0d36a8ef0e1e70550cc3e45b2da3` | **MATCH** |
| `src/integration_demo.py` | `622c4401ad652b5e5bb26f1b72d8743a` | `622c4401ad652b5e5bb26f1b72d8743a` | **MATCH** |

**Source baseline: VERIFIED.** The tested source is byte-identical to the accepted
P7.3-R1 baseline. No unauthorized newer source exists to test.

---

## 5. Test environment

| Item | Value |
|---|---|
| OS | Windows (Git Bash shell) |
| Interpreter | `.venv/Scripts/python.exe` — Python 3.14.7 |
| pytest | 9.1.1 |
| Working directory | repository root |
| Config | `pytest.ini`: `testpaths = tests`, `pythonpath = .`, tier2 marker opt-in |
| Network / external services | none used |
| Camera / model / biometric input | none |

**Interpreter note (environmental, recorded for reproducibility).** An initial run
used the system interpreter (`python`, same 3.14.7) which does not have `argon2`
installed. That produced 20 collection errors (`ModuleNotFoundError: No module
named 'argon2'`), 6 failures (four `test_api_guard` cases whose server child import
fails on `argon2`, `test_environment.py::test_running_inside_virtualenv`, and the
pre-existing F3 case), and 3652 passed / 43 skipped. That run is **discarded as an
environment-mismatched measurement**; `test_environment.py` itself requires the
`.venv` interpreter. All authoritative numbers in this report come from the `.venv`
run. No dependency was installed to change this.

---

## 6. Test inventory

| File | Tests | Coverage area |
|---|---|---|
| `tests/test_liveness.py` | 74 | Decision component: state machine, LIVE/SPOOF/UNKNOWN, single-use, TTL/boundaries, track/identity, input validation |
| `tests/test_liveness_integration.py` | 25 | Observation builder, attendance gate, enabled/disabled, cooldown, event schema, no-state-created, operator path |
| `tests/test_liveness_live_wiring.py` | 10 | `run_live` wiring with offline doubles: disabled, LIVE, SPOOF, UNKNOWN, recognition failure, invalid-after-LIVE, track change, durable gating |
| **Total** | **109** | |

Additional one-off synthetic probes (temporary, outside the repo, not added to the
suite):

| Probe | Purpose |
|---|---|
| `%TEMP%/p742_contract_probe.py` | Direct runtime evidence for IDLE→COLLECTING, incomplete window, static SPOOF, LIVE, reset, malformed landmarks, frame-gap, no-face |
| `%TEMP%/aud08_probe.py` | Direct runtime evidence for TTL boundary, just-past, backwards clock, stalled clock, raising clock |

The probes use the same test-fixture configuration values that the suite uses
(`min_observations=3`, `min_window_s=0.30`, `static_ratio_floor=0.002`,
`live_ttl_s=0.50`, …). **They are test fixtures, not engineering thresholds** and are
not recommendations.

---

## 7. Validation matrix

| ID | Category | Cases exercised | Result |
|---|---|---|---|
| A | State machine | IDLE→COLLECTING, valid completion, LIVE, SPOOF, UNKNOWN, reset, new window, cleanup after terminal | **PASS** |
| B | LIVE contract | Requirements, single emission, no extension, single use, expiry, reset, no inheritance | **PASS** |
| C | SPOOF contract | Only static-sequence produces SPOOF; incomplete/invalid/other do not | **PASS** |
| D | UNKNOWN contract | Landmarks, invalid observations, insufficient, frame gap, track, identity, internal error; gate blocks | **PASS** |
| E | Single-use consumption | First consume, second, expired, post-reset, stale, cross-window | **PASS** |
| F | TTL and clock | Before/at/after boundary, reset pending, raising clock, **stalled/backwards clock (AUD-08)** | **PASS WITH FINDING (AUD-08)** |
| G | Boundaries / input validation | Exact equality on both sides of each documented bound; non-finite timestamps; regression | **PASS** |
| H | Track and identity binding | Continuity, change, discontinuity reset, matched/absent status, missing context | **PASS** |
| I | Integration wiring | Enabled/disabled, LIVE, SPOOF, UNKNOWN, recognition failure, invalid-after-LIVE, track change, durable gating | **PASS** |

Nine of nine categories were exercised. One category (F) produced a confirmed
low-severity deviation that is a previously recorded finding (AUD-08), not a new
defect and not a failure of the implemented contract as documented (the contract
documented for TTL is time-relative; the deviation concerns clock monotonicity).

---

## 8. Detailed results — A. State machine

| Expected | Actual | Test case(s) | Result | Evidence |
|---|---|---|---|---|
| A fresh service is `IDLE` with no observations | `IDLE` | `test_idle_to_collecting_on_first_observation` (prefix) | PASS | test run + probe 1 |
| First valid observation moves to `COLLECTING`, returns no result | `state=collecting`, `result=None` | `test_idle_to_collecting_on_first_observation`; probe 1 | PASS | probe output line 1 |
| A complete valid window yields `LIVE` | `live / variation_observed` | `test_collecting_to_live_and_single_use`; probe 4 | PASS | probe output line 4 |
| A complete static window yields terminal `SPOOF` | `spoof / static_sequence` | `test_terminal_spoof_expires_after_ttl`; probe 3 | PASS | probe output line 3 |
| Degraded evidence yields `UNKNOWN` | `unknown / reason` | `test_exception_fails_closed_as_unknown`, boundary tests; probes 6, 7 | PASS | probe output lines 6, 7 |
| Terminal result is reported once, then a new window opens | one report, then `COLLECTING` | `test_terminal_result_is_reported_once_then_a_new_window_opens` | PASS | test run |
| Reset returns to `IDLE` and clears everything | `IDLE`, zero observations, no displacement/identity/anchors | `test_reset_clears_everything`; probe 5 | PASS | test run + probe 5 |
| No invalid transition produces a false `LIVE` | No test drives a `LIVE` except through the complete-valid path | all negative-path tests | PASS | test run |
| Service instances share no state | independent | `test_service_instances_share_no_state` | PASS | test run |

## 9. Detailed results — B. LIVE contract

| Expected | Actual | Test case(s) | Result | Evidence |
|---|---|---|---|---|
| `LIVE` only after the required observations and complete window | emitted exactly at completion | `test_minimum_observation_count_exactly_met_decides`, `test_minimum_span_exactly_met_decides`; probe 4 | PASS | test run + probe |
| A `LIVE` result is not extended by later observations | new window starts; old result not refreshed | `test_observing_after_live_never_extends_it` | PASS | test run |
| `LIVE` is consumable exactly once | first `True`, second `False` | `test_live_is_single_use`; probe 4 | PASS | test run + probe (`consume2=False`) |
| An expired `LIVE` cannot be consumed | `False` | `test_expired_live_cannot_be_consumed`; probe B | PASS | test run + probe B |
| Reset invalidates a pending `LIVE` | `False`, `IDLE` | `test_reset_invalidates_a_live_authorization`; probe 5 | PASS | test run + probe 5 |
| A new window cannot inherit an old `LIVE` | rejected | `test_gate_rejects_a_result_from_an_earlier_window`; `test_second_window_cannot_reuse_the_first_authorization` | PASS | test run |
| `LIVE` expiry returns the service to `IDLE` | `IDLE` | `test_live_expiry_returns_the_service_to_idle` | PASS | test run |
| Consume without a `LIVE` is `False` | `False` | `test_consume_without_live_is_false` | PASS | test run |

## 10. Detailed results — C. SPOOF contract

| Expected | Actual | Test case(s) | Result | Evidence |
|---|---|---|---|---|
| A complete window whose max normalized displacement stays below `static_ratio_floor` yields `SPOOF (static_sequence)` | `spoof / static_sequence` | `test_displacement_just_below_the_static_floor_is_spoof`; probe 3 | PASS | test run + probe 3 |
| Exactly at the floor is `LIVE`, not `SPOOF` (strict comparison) | `live` | `test_static_ratio_floor_exactly_met_is_live_not_spoof` | PASS | test run |
| An incomplete static sequence does not produce `SPOOF` | still `COLLECTING`, no result | `test_minimum_observation_count_one_below_never_decides`; probe 2 | PASS | test run + probe 2 |
| Invalid observations do not become `SPOOF` | `UNKNOWN (landmarks_invalid)` | `test_rejected_frame_reason_must_be_an_upstream_rejection`; probe 6 | PASS | test run + probe 6 |
| Reset/new window clears the prior sequence | state cleared | `test_reset_clears_everything`; probe 5 | PASS | test run |
| Other adverse conditions yield `UNKNOWN`, not `SPOOF` | `UNKNOWN` with specific codes | frame-gap and excessive-motion tests; probe 7 | PASS | test run + probe 7 |

**Scope note:** this validates the *software condition* that maps to a static-
sequence label. It is **not** evidence of presentation-attack detection
effectiveness and must not be read as such.

## 11. Detailed results — D. UNKNOWN contract

| Expected | Actual | Test case(s) | Result | Evidence |
|---|---|---|---|---|
| Missing landmarks → `UNKNOWN (landmarks_missing)` | as expected | `test_missing_landmarks_*` (unit), `test_observation_builder_preserves_absent_landmarks` | PASS | test run |
| Malformed/implausible landmarks → `UNKNOWN (landmarks_invalid)` | `unknown / landmarks_invalid` | unit tests; probe 6 | PASS | test run + probe 6 |
| Insufficient observations → no premature decision / `UNKNOWN (insufficient_observations)` | no decision below minimum | `test_minimum_observation_count_one_below_never_decides`, `test_minimum_span_one_step_below_never_decides` | PASS | test run |
| Frame gap violation → `UNKNOWN (frame_gap_exceeded)` | `unknown / frame_gap_exceeded` | `test_maximum_frame_gap_exceeded_by_a_tiny_step_is_rejected`; probe 7 | PASS | test run + probe 7 |
| Window overrun → `UNKNOWN (window_timeout)` | as expected | `test_maximum_window_duration_exceeded_times_out` | PASS | test run |
| Observation rate low → `UNKNOWN (observation_rate_low)` | as expected | `test_minimum_observation_rate_just_below_is_rejected` | PASS | test run |
| Excessive motion → `UNKNOWN (excessive_motion)` | as expected | unit tests | PASS | test run |
| Track discontinuity → `UNKNOWN (track_broken)` | as expected | `test_track_discontinuity_terminates_the_window` | PASS | test run |
| Identity change / ambiguity → `UNKNOWN (identity_changed / identity_ambiguous)` | as expected | `test_identity_change_terminates_the_window`, `test_non_matched_recognition_inside_the_window_is_ambiguous`, `test_matched_status_without_an_id_is_ambiguous` | PASS | test run |
| Internal error → `UNKNOWN (internal_error)` (fail closed) | as expected | `test_exception_fails_closed_as_unknown` | PASS | test run |
| Timestamp regression → `UNKNOWN (timestamp_regression)` | as expected | `test_timestamp_regression_boundary_is_strictly_backwards` | PASS | test run |
| `UNKNOWN` cannot pass the attendance gate | gate returns `False` | `test_gate_rejects_unknown_and_spoof`, `test_unknown_status_blocks_attendance`, `test_unknown_withholds_attendance` | PASS | test run |

## 12. Detailed results — E. Single-use LIVE consumption

| Expected | Actual | Test case(s) | Result | Evidence |
|---|---|---|---|---|
| A valid `LIVE` is consumed once | `True` then `False` | `test_live_is_single_use`, `test_collecting_to_live_and_single_use`; probes 4/A | PASS | test run + probe |
| A second consumption is rejected | `False` | same | PASS | test run + probe (`consume2=False` in every case) |
| Consumption after expiry is rejected | `False` | `test_expired_live_cannot_be_consumed`; probe B | PASS | test run + probe B |
| Consumption after reset is rejected | `False` | `test_reset_invalidates_a_live_authorization`; probe 5 | PASS | test run + probe 5 |
| Invalidation cannot leave a consumable stale result | state cleared on reset/expiry | `test_reset_clears_everything`, `test_live_expiry_returns_the_service_to_idle` | PASS | test run |
| A previous `LIVE` cannot authorize a subsequent window | gate refuses | `test_gate_rejects_a_result_from_an_earlier_window` | PASS | test run |
| The gate consumes exactly once at integration level | one attendance update | `test_authorization_is_consumed_exactly_once`, `test_live_is_consumed_once_and_authorizes_one_update` | PASS | test run |

## 13. Detailed results — F. TTL and clock behaviour

### 13.1 Suite coverage

| Expected | Actual | Test case(s) | Result |
|---|---|---|---|
| Before expiry: consumable | `True` | `test_live_is_single_use` (immediate consume) | PASS |
| Exactly at expiry: still consumable (`<=`) | `True` | `test_live_ttl_exactly_at_the_boundary_remains_consumable` | PASS |
| Just beyond expiry: not consumable | `False` | `test_live_ttl_just_beyond_the_boundary_expires` | PASS |
| Terminal `SPOOF`/`UNKNOWN` expires after `terminal_ttl_s` | `IDLE` after expiry | `test_terminal_spoof_expires_after_ttl` | PASS |
| Reset while a result is pending | cleared | `test_reset_invalidates_a_live_authorization` | PASS |
| A raising clock fails closed during `consume_live` | `False`, `IDLE` | `test_consume_live_fails_closed_when_the_clock_breaks` | PASS |

### 13.2 Direct probe output (`%TEMP%/aud08_probe.py`, fixture config, `live_ttl_s=0.50`)

```
A at boundary  (+ttl)      : live_at=0.60 now=1.10 consume1=True  consume2=False state=idle [AS-EXPECTED]
B just past    (+ttl+0.001): live_at=0.60 now=1.10 consume1=False consume2=False state=idle [AS-EXPECTED]
C backwards    (-100s)     : live_at=0.60 now=-99.40 consume1=True  consume2=False state=idle [DEVIATES]
D stalled      (+0s)       : live_at=0.60 now=0.60 consume1=True  consume2=False state=idle [DEVIATES]
E raising clock: consume1= False state= idle [AS-EXPECTED]
```

(Line B prints the same `now` as A because `0.60 + 0.501` rounds to `1.10` at two
decimals; the underlying comparison is exact and the result differs from A.)

### 13.3 AUD-08 — non-monotone clock (re-confirmed, LOW)

**Observation.** `_expire()` tests `float(self._clock()) - self._live_at >
live_ttl_s` (`src/liveness.py:1059–1085`). If the injected clock **stalls** or moves
**backwards**, the difference never exceeds the TTL, so an unconsumed `LIVE` remains
consumable (cases C and D above). A clock that **raises** is caught in
`consume_live()` and fails closed (case E), which the suite covers.

**Why this is bounded.** Single-use consumption still holds (every case returns
`False` on the second call), production passes `time.monotonic` (non-decreasing),
and a stale `LIVE` can only exist if the clock itself misbehaves. The docstring's
"broken clock" wording covers the raising case only, which is the wording gap the
audit recorded.

**Disposition for this checkpoint:** recorded and evidenced; **not fixed** (no
remediation authorized); no claim is made that clock behaviour is fully safe. The
mitigating assumptions (monotone clock, single use) must be stated wherever a TTL
guarantee is claimed.

## 14. Detailed results — G. Boundaries and input validation

| Expected | Actual | Test case(s) | Result |
|---|---|---|---|
| Zero displacement meets neither floor nor ceiling ambiguously | zero displacement < floor → `SPOOF`; at floor → `LIVE` | `test_displacement_just_below_the_static_floor_is_spoof`, `test_static_ratio_floor_exactly_met_is_live_not_spoof` | PASS |
| Minimum observation count: exactly met decides | decides | `test_minimum_observation_count_exactly_met_decides` | PASS |
| One below the minimum: never decides | no result | `test_minimum_observation_count_one_below_never_decides` | PASS |
| Minimum span: exactly met decides / one step below does not | as expected | `test_minimum_span_exactly_met_decides`, `test_minimum_span_one_step_below_never_decides` | PASS |
| Max frame gap: exactly met accepted / tiny step over rejected | as expected | `test_maximum_frame_gap_exactly_met_is_accepted`, `test_maximum_frame_gap_exceeded_by_a_tiny_step_is_rejected` | PASS |
| Max window: exactly met accepted / over times out | as expected | `test_maximum_window_duration_exactly_met_is_accepted`, `test_maximum_window_duration_exceeded_times_out` | PASS |
| Observation rate: exactly met accepted / just below rejected | as expected | `test_minimum_observation_rate_exactly_met_is_accepted`, `test_minimum_observation_rate_just_below_is_rejected` | PASS |
| Non-finite timestamps rejected | `LivenessInputError` | `test_every_non_finite_timestamp_is_rejected` | PASS |
| Timestamp regression is strictly backwards | rejected only for real regression | `test_timestamp_regression_boundary_is_strictly_backwards` | PASS |
| Observation not mutated by `observe()` | unchanged | `test_observe_does_not_mutate_the_observation` | PASS |

No threshold value was changed or invented; all bounds are the fixture values.

## 15. Detailed results — H. Track and identity binding

| Expected | Actual | Test case(s) | Result |
|---|---|---|---|
| Stable track + stable identity stays `LIVE` | `LIVE` | `test_stable_track_and_identity_stay_live` | PASS |
| Track discontinuity terminates the window | `UNKNOWN (track_broken)` | `test_track_discontinuity_terminates_the_window` | PASS |
| A new track does not inherit old evidence | window restarts | `test_new_track_does_not_inherit_old_evidence` | PASS |
| Identity change terminates the window | `UNKNOWN (identity_changed)` | `test_identity_change_terminates_the_window` | PASS |
| Non-matched recognition inside the window is ambiguous | `UNKNOWN (identity_ambiguous)` | `test_non_matched_recognition_inside_the_window_is_ambiguous` | PASS |
| `MATCHED` without an id is ambiguous | `UNKNOWN (identity_ambiguous)` | `test_matched_status_without_an_id_is_ambiguous` | PASS |
| Identity rule inert when no status supplied (documented contract) | inert (AUD-10) | `test_identity_blind_mode_is_inert_when_not_supplied` | PASS |
| Face disappearance terminates; reappearance starts over | restarts | `test_face_disappearance_terminates_and_reappearance_starts_over` | PASS |
| Multiple faces fail closed | `UNKNOWN`/no decision | `test_multiple_faces_fail_closed` | PASS |
| Observation builder carries only permitted fields | no biometric payload | `test_observation_builder_carries_only_permitted_fields` | PASS |

No real employee identity or biometric matching was used; "identity" is a synthetic
string constant.

## 16. Detailed results — I. Integration wiring

All wiring tests use offline doubles and `tmp_path`; no camera, no durable
attendance write, no external service.

| Expected | Actual | Test case(s) | Result |
|---|---|---|---|
| Liveness disabled: stage never constructed, behaviour unchanged | no service, existing path | `test_liveness_disabled_never_constructs_the_stage`, `test_liveness_disabled_preserves_existing_behaviour` | PASS |
| Liveness enabled: attendance requires a consumed `LIVE` | withheld otherwise | `test_liveness_enabled_requires_live_before_attendance` | PASS |
| `LIVE`: exactly one attendance update, consumed once | one update | `test_live_is_consumed_once_and_authorizes_one_update`, `test_authorization_is_consumed_exactly_once` | PASS |
| `SPOOF`: attendance withheld, streak cleared, no attendance call | withheld | `test_spoof_blocks_attendance_and_clears_the_streak`, `test_spoof_withholds_and_never_calls_attendance` | PASS |
| `UNKNOWN`: attendance withheld | withheld | `test_unknown_status_blocks_attendance`, `test_unknown_withholds_attendance` | PASS |
| Recognition failure: withheld, identity not reused | withheld | `test_recognition_failure_withholds_and_never_reuses_identity` | PASS |
| Invalid observation after `LIVE` cannot reuse the prior `LIVE` | withheld | `test_invalid_observation_cannot_reuse_the_previous_live` | PASS |
| Track change: withheld until a new window passes | withheld | `test_track_change_withholds_until_a_new_window_passes`, `test_identity_change_mid_window_blocks_attendance` | PASS |
| Durable mode processes only after liveness; `SPOOF` never calls the service | gated | `test_durable_mode_processes_only_after_liveness`, `test_durable_spoof_never_calls_the_durable_service`, `test_withheld_frame_does_not_report_a_previous_durable_outcome` | PASS |
| Exception inside liveness blocks attendance | withheld | `test_exception_inside_liveness_blocks_attendance` | PASS |
| Gate rejects missing result / non-`LIVE` status | `False` | `test_gate_rejects_missing_results`, `test_gate_never_returns_true_for_a_non_live_status` | PASS |
| Attendance cooldown unchanged by liveness | unchanged | `test_attendance_cooldown_is_unchanged_by_liveness` | PASS |
| Attendance event schema and type values unchanged | unchanged | `test_attendance_event_schema_is_unchanged`, `test_attendance_event_type_values_are_unchanged` | PASS |
| Liveness never creates attendance state on its own | none created | `test_liveness_never_creates_attendance_state_on_its_own` | PASS |
| Operator-checkout path untouched | unchanged | `test_operator_checkout_path_is_untouched_by_liveness` | PASS |
| No project-wide liveness configuration exists | none | `test_no_project_wide_liveness_configuration_exists` | PASS |

**Durable attendance safety:** the durable cases use `RecordingEngine` (a double
that records calls) via monkeypatch; no database, journal, or store is touched. No
attendance or audit mutation occurred during this checkpoint.

---

## 17. Test execution results

### 17.1 Liveness suites (authoritative)

```
.venv/Scripts/python.exe -m pytest tests/test_liveness.py \
    tests/test_liveness_integration.py tests/test_liveness_live_wiring.py -q -p no:cacheprovider
...
109 passed in 7.08s          EXIT=0
```

| Metric | Value |
|---|---|
| Collected | 109 |
| Passed | 109 |
| Failed | 0 |
| Skipped | 0 |
| Errors | 0 |
| Exit code | 0 |
| Duration | 7.08 s |

### 17.2 Full offline suite (authoritative, `.venv`)

```
.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider
...
1 failed, 4250 passed, 43 skipped in 297.32s (0:04:57)     EXIT=1
```

| Metric | Value |
|---|---|
| Passed | 4250 |
| Failed | 1 (pre-existing F3) |
| Skipped | 43 |
| Errors | 0 |
| Exit code | 1 |
| Duration | 297.32 s |

### 17.3 Discarded environment-mismatched run (system interpreter)

`python -m pytest --continue-on-collection-errors -q`: **6 failed, 3652 passed, 43
skipped, 20 errors, 258.86 s**. Cause: `argon2` absent from the system interpreter;
it affects only API/auth imports (`test_api_guard`, `test_environment`,
`test_provision_negative_schema_cases`, and 20 collection errors). Not used for any
conclusion in this report. No dependency was installed to "fix" it.

---

## 18. Failure analysis

| Failure | Count | Root cause | Related to liveness? | Pre-existing? |
|---|---|---|---|---|
| `test_provision_negative_schema_cases.py::test_cli_refuses_a_wrong_target_before_connecting` | 1 | CLI reports `target_forbidden_database`; test expects `target_database_mismatch` | **No** | **Yes** — Phase 6 F3, documented in `docs/PHASE6_DOCKER_DEPLOYMENT.md` |
| `test_api_guard` (4) + `test_environment` (1) + 20 collection errors | 25 | `argon2` missing under the system interpreter | No | Environmental (interpreter choice), absent under `.venv` |

No liveness test failed in any run. The `.venv` full-suite failure count (1) exactly
matches the documented pre-existing F3 case.

---

## 19. Findings and severity

| ID | Severity | Finding | Effect | Status |
|---|---|---|---|---|
| P742-01 | LOW | `AUD-08` re-confirmed with runtime evidence: a stalled or backwards injected clock leaves an unconsumed `LIVE` consumable (`_expire` uses `>`) | Only under a non-monotone clock; single use still bounds it; production uses `time.monotonic` | Open, not remediated |
| P742-02 | LOW | `AUD-06` unchanged: `_record_liveness_rejection` selects the reason code from `face_count` alone, so a policy rejection carrying exactly one detection would be labelled `quality_rejected` | Cosmetic reason-code accuracy; no decision or authorization effect | Open, not remediated |
| P742-03 | INFO | TTL docstring wording ("broken clock") covers the raising case only, not the stalled/backwards case | Documentation accuracy | Open, not remediated |
| P742-04 | INFO | Full offline suite cannot be run under the system interpreter (`argon2` missing); `.venv` is required | Reproducibility caveat | Environmental |
| P742-05 | INFO | One pre-existing full-suite failure (`F3`) remains | Unrelated to liveness | Pre-existing |

**Counts:** CRITICAL 0, HIGH 0, MEDIUM 0, LOW 2, INFO 3.

No finding was downgraded because the suite passed: P742-01 and P742-02 are
independent of the pass rate and are recorded as open.

---

## 20. Previously known findings — disposition

| Finding | Disposition in this checkpoint |
|---|---|
| **AUD-06** — reason-code classification | **Validated as still present (LOW).** The mapping is `face_count == 1 → quality_rejected`, `> 1 → multiple_faces`, `0 → face_lost` (`src/integration_demo.py:1422–1450`). With the default single-face policy a one-detection frame is accepted by the policy, so the mislabel is currently unreachable; the mapping is still keyed on count rather than path. **Not remediated.** |
| **AUD-08** — TTL / non-monotone clock | **Re-tested safely and re-confirmed (LOW).** Direct probe (§13.2): backwards and stalled clocks keep `LIVE` consumable; raising clock fails closed. **Not remediated**, no claim of full clock safety. |
| **AUD-14** — timing coupling (3 matched frames inside one liveness window) | **Documented only.** Not exercised as a calibration question; no threshold change. The synthetic fixture leaves ample room; no conclusion about a real deployment is drawn. |
| **F-P741-03** — no production enablement path | **Not addressed** (out of scope; no CLI/backend change made). |
| **F-P741-08** — frame-gap/timing coupling | **Not exercised as calibration.** The frame-gap *contract* (violation → `UNKNOWN frame_gap_exceeded`) was validated synthetically; no threshold recommendation is made. |
| **F-P741-09** — privacy logging assertion not covered | **No new coverage added** (no test changes authorized). Observation payloads carry no biometric fields (`test_observation_builder_carries_only_permitted_fields` passes); log-content assertion remains unverified. |

---

## 21. Limitations

* Validation is **software-contract only**. No statement about accuracy,
  robustness, spoof resistance, FAR/FRR, or production readiness follows.
* All numeric values used are **test fixtures**, not calibrated thresholds; the
  component remains uncalibrated and disabled by default (no `LIVENESS` instance).
* Synthetic geometry cannot represent a real face, skin, texture, screen, print or
  depth; passing tests say nothing about real-world behaviour.
* Real frame rates and the timing coupling (F-P741-08, AUD-14) remain unmeasured;
  only injected-clock behaviour was exercised.
* The wiring tests use doubles; real camera/model integration is still unexecuted
  (AUD-01 remains open).
* Lint/type checking is not configured in this repository and was not run.
* The environment-mismatched system-interpreter run is reported but not used.

---

## 22. Privacy and data handling

* No image, frame, crop, video, photograph, embedding, similarity score, employee
  record, enrollment image or attendance record was read, produced, stored or
  processed.
* No camera or capture device was opened; no network or external service was used.
* `LivenessObservation` carries only integers/floats, and the suite asserts the
  observation builder transmits only permitted fields.
* All probe scripts ran from the system temp directory outside the repository and
  used only synthetic coordinate tuples and a synthetic clock.
* Evidence in this report contains no secrets, tokens, cookies, personal data or
  biometric data.

---

## 23. Performance observations (incidental only)

No benchmark or optimization was performed. Incidental figures observed while
running the suites:

| Observation | Value | Note |
|---|---|---|
| 109 liveness tests wall time | 7.08 s | includes process start-up and collection |
| Full offline suite wall time | 297.32 s for 4250 tests | single machine, CPython 3.14.7, `.venv` |
| Isolated liveness component (HISTORICAL) | p50 ≈22.85 µs/observation, ≈91.38 µs/window close | inherited from P7.3, not re-measured |

These are test-run timings, not in-loop pipeline latency; no conclusion about
production performance is drawn.

---

## 24. Acceptance assessment

| Criterion (Section 10) | Met? |
|---|---|
| Source baseline verified | **Yes** — all three digests match |
| All required synthetic contracts tested | **Yes** — A–I all exercised |
| Expected behaviour matches actual behaviour | **Yes** — except the recorded AUD-08 clock nuance (documented, low) |
| No unresolved material defects within this checkpoint | **Yes** — 0 CRITICAL/HIGH/MEDIUM; 2 LOW already known |
| Evidence complete | **Yes** — commands, counts, test IDs, probe outputs |
| No prohibited activity occurred | **Yes** |

**Result: `PASS WITH FINDINGS`.** The majority of contracts are verified; the
remaining items are the pre-recorded low-severity AUD-06/AUD-08 findings and
environmental notes, none of which invalidates the contract conclusions. This
applies **only** to synthetic software-contract validation.

---

## 25. Recommended next checkpoint (proposal only, not authorized)

**P7.4.3 — In-loop performance and failure-path evidence**, at the owner's
discretion: measure `observe()` inside a `run_live`-style loop with doubles, and
record in-loop latency and failure-path behaviour. Alternatively, the owner may
choose to disposition AUD-06/AUD-08 (a code change requiring separate
authorization) or to proceed to a calibration execution checkpoint per the P7.2a
design. **None of these is authorized by this report.**

---

## 26. Explicit list of work NOT performed

* No source, configuration, test, fixture, or data change.
* No new test added to the repository.
* No threshold change, sweep, calibration, or optimization.
* No remediation of AUD-06, AUD-08, or any other finding.
* No camera, video, photograph, biometric or employee data access.
* No human-subject or biometric-accuracy evaluation.
* No PAD-effectiveness or security-effectiveness claim.
* No attendance, audit, database, embedding, or journal mutation.
* No dependency install/upgrade/removal.
* No Docker, deployment, backend, or frontend change.
* No Git stage/commit/push/pull/fetch/switch/reset/stash/clean/rebase/amend.
* No modification of `README.md`, `DEVELOPMENT_STATUS.md`, `PROJECT_PLAN.md`, or any
  previously untracked deliverable.

---

## 27. Reproducibility

```
# Source identity
git rev-parse HEAD            # 161d869adaae90b30020cf42de218b287fb87f02
md5sum src/liveness.py src/config.py src/integration_demo.py
#  040131db75693022abf03a1d46fd7f78
#  3d9b0d36a8ef0e1e70550cc3e45b2da3
#  622c4401ad652b5e5bb26f1b72d8743a

# Liveness suites
.venv/Scripts/python.exe -m pytest tests/test_liveness.py \
    tests/test_liveness_integration.py tests/test_liveness_live_wiring.py \
    -q -p no:cacheprovider
# 109 passed, exit 0

# Full offline suite
.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider
# 1 failed, 4250 passed, 43 skipped, exit 1 (the failure is the pre-existing F3)

# Probe scripts (outside the repository, deleted after use)
#   %TEMP%/p742_contract_probe.py   -> §8-§10 runtime evidence
#   %TEMP%/aud08_probe.py           -> §13.2 runtime evidence
```

Fixture configuration used by the probes (test values, not thresholds):
`min_observations=3, max_observations=16, min_window_s=0.30, max_window_s=2.00,
min_observation_interval_s=0.02, max_frame_gap_s=0.50, min_observation_rate_hz=2.0,
static_ratio_floor=0.002, max_motion_ratio=0.20, track_centroid_ratio=0.25,
track_iou_floor=0.5, track_scale_drift=0.25, landmark_box_slack=0.5,
live_ttl_s=0.50, terminal_ttl_s=5.00`.

---

## 28. Final evidence summary

| Category | Executed | Verified | Result |
|---|---|---|---|
| A State machine | 9 cases + probe | yes | PASS |
| B LIVE contract | 8 cases + probe | yes | PASS |
| C SPOOF contract | 6 cases + probe | yes | PASS |
| D UNKNOWN contract | 12 cases + probe | yes | PASS |
| E Single-use | 7 cases + probe | yes | PASS |
| F TTL / clock | 6 cases + probe, **AUD-08 confirmed** | yes | PASS WITH FINDING |
| G Boundaries | 10 cases | yes | PASS |
| H Track / identity | 10 cases | yes | PASS |
| I Integration wiring | 17 cases | yes | PASS |
| Full suite | 4294 tests | yes | 4250 passed, 1 pre-existing failure |

**Final status: `PASS WITH FINDINGS`** — synthetic software-contract validation
only. Liveness remains uncalibrated, disabled by default, and not assessed for
biometric accuracy, attack resistance, or production readiness.

No further checkpoint is authorized. No commit or push was performed.
