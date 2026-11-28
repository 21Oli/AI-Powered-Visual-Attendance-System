# Phase 7.3 — Independent Source-Level Audit Report

**Audit target:** P7.3 — Basic Liveness Implementation
**Audit type:** Independent source, security, integration and regression review
**Authorization:** READ-ONLY (no implementation, no fixes, no calibration, no optimization)
**Date:** 2026-11-28
**Baseline audited:** HEAD `a5bc1299a86a34760829b82f8d906c14676677fd` (unchanged)

---

## 1. Executive summary

The P7.3 implementation was audited directly from source, not from its report. The
report's claims about the component surface, the decision contract, the state
machine, the temporal window, single-use authorization, the attendance gate and
the verifier reset are **true of the code as it exists**.

No attendance-authorization bypass, no replayable `LIVE`, no fail-open path and
no biometric data leak was found. The gate is a three-term conjunction whose
default is closed (`src/integration_demo.py:1464-1470`), consumption destroys the
state before returning (`src/liveness.py:755-779`), and every capture/exception
path produces `UNKNOWN`.

Two MEDIUM findings concern **verification**, not the security contract: the real
`run_live` liveness wiring is never executed by a test (the integration suite
re-implements the composition), and a **pre-existing** defect in the durable live
path makes the durable + liveness composition unreachable (therefore unverified).
Neither can create an attendance event.

**Decision: `SOURCE AUDIT PASS WITH FINDINGS`.** P7.3 remains suitable for its
current acceptance status (uncalibrated, disabled by default); it is not
validated liveness and must not be enabled before P7.2a and P7.4.

---

## 2. Audit scope and authorization

Authorized: reading all source/tests/docs, read-only Git inspection, offline
tests, compile checks, creating this report.
Not performed: any source/test/config/dependency change, any camera access, any
biometric data use, any attendance/journal/database mutation, any Git write, any
calibration/threshold change, any optimization, any P7.4 work.

---

## 3. Workspace preflight

| Item | Value |
|---|---|
| Branch / HEAD | `main` / `a5bc1299a86a34760829b82f8d906c14676677fd` (`Add Final employee-lifecycle probe…`, 2026-11-27) |
| Staged | none |
| Modified (tracked) | `DEVELOPMENT_STATUS.md`, `PROJECT_PLAN.md`, `README.md`, `src/config.py`, `src/integration_demo.py` |
| Untracked | `src/liveness.py`, the two liveness test modules, four Phase 7 docs, `tools/benchmark_cv_pipeline.py`, `tmp/p73_verify/`, `tmp/p7_1_benchmark/` |
| Baseline hashes | `src/liveness.py 040131db…`, `src/config.py 3d9b0d36…`, `src/integration_demo.py df4ba162…`, `tests/test_liveness.py 5de49314…`, `tests/test_liveness_integration.py bc4cd197…` |
| Hashes after audit | **identical to the values above** |

The workspace matches the accepted P7.3 checkpoint exactly; no change between the
P7.3 report and this audit affects any conclusion. Tooling: `pytest.ini` only —
**no linter and no type checker exist** in this repository.

---

## 4. Source files inspected

Primary: `src/liveness.py` (1,093 lines, read in full), `src/config.py:500-700`
(`LivenessConfig`), `src/integration_demo.py:804-1634` (`run_live` + four
helpers).
Dependencies read for contract confirmation: `src/face_detection.py` (landmark
contract), `src/temporal_verification.py:305-340` (`reset`, `streak_frames`),
`src/config.py:362-415` (temporal minima), `src/attendance.py` (call-site
semantics via `tests/test_liveness_integration.py`).
Tests: `tests/test_liveness.py` (58 tests, full), `tests/test_liveness_integration.py`
(25 tests, full), `tests/test_durable_live_mode.py:60-180,430-540`.
Docs: P7.2 architecture (status/ordering/deviation note), P7.3 implementation
report (§11 findings, §12 tests, §13 privacy, §14 performance, §15 verification,
§16 limitations, §19 status), `PHASE7_ADVANCED_LIVENESS_OPTIMIZATION_PLAN.md`
status, `DEVELOPMENT_STATUS.md`, `PROJECT_PLAN.md`, `README.md`.
Evidence harness: `tmp/p73_verify/measure_liveness_overhead.py`, `liveness_overhead.json`.

---

## 5. Contract and state machine

Verified by tracing every branch of `LivenessService._observe`
(`src/liveness.py:822-1000`):

- `LivenessStatus` has exactly three members (`live`/`spoof`/`unknown`, liveness.py:169-186);
  `LivenessState` has exactly five (`idle`/`collecting`/`live`/`spoof`/`unknown`, 189-207).
  `RESET` is a transition (`reset()` → `_reset_internal`), not a state; there is no `ERROR`.
- `LIVE` is produced on exactly one code path (liveness.py:988-1000) after:
  usable evidence, landmark count and plausibility, sequence continuity, identity
  consistency, `count >= min_observations`, `span >= min_window_s`, effective rate,
  in-band displacement, and a successful clock read. No early return can reach it.
- `SPOOF` has exactly one producer (`REASON_STATIC_SEQUENCE`, liveness.py:968-973),
  reachable only after the same window-completion guards; blur, missing/invalid
  landmarks, quality rejection, multiple faces, gaps, rate and excess motion all
  terminate as `UNKNOWN` *before* that line.
- Everything else terminates as `UNKNOWN`; the outer handler converts any
  unexpected exception to `UNKNOWN (internal_error)` (liveness.py:696-706).
- `IDLE` + unusable frame returns `None` — no fabricated decision for a window that
  never opened (liveness.py:826-833).
- An unconsumed `LIVE` cannot be extended: a usable frame while `LIVE` terminates
  the window with `RESET` (liveness.py:876-882).

State transitions match P7.2 §9.1. No malformed or foreign result type can be
interpreted as authorization because the gate checks the `LivenessStatus` enum
identity and calls the service, never a boolean field.

---

## 6. Temporal and timestamp audit

Time-based, not frame-count-based: threshold comparisons use
`observed_at` deltas only (liveness.py:903-975). `deque(maxlen=max_observations)`
bounds memory; it never grants credit.

| Condition | Implementation | Boundary | Tested |
|---|---|---|---|
| minimum count | `count < min_observations` → continue (liveness.py:958-963) | inclusive at exactly `min` | source-reviewed; **no exact-boundary test** (AUD-05) |
| minimum span | `span < min_window_s` → continue | inclusive | covered in spirit (`test_minimum_temporal_span_is_enforced` crosses it); exact equality not tested |
| maximum gap | `gap > max_frame_gap_s` → `UNKNOWN` | equality accepted | crossing covered; equality not |
| maximum window | `span > max_window_s` → `UNKNOWN (window_timeout)` | equality accepted | crossing covered (`test_maximum_window_timeout`) |
| minimum rate | `(count-1)/span < min_observation_rate_hz` → `UNKNOWN` | equality accepted | crossing covered (`test_observation_rate_floor_is_enforced`) |
| burst floor | `gap < min_observation_interval_s` → dropped entirely (no evidence, no timing credit) | — | covered (`test_many_frames_in_a_burst_cannot_satisfy_the_window`) |

Additional source-verified properties: timestamp regression terminates
(`REASON_TIMESTAMP_REGRESSION`); duplicate timestamps are coalesced; `span <= 0`
can never pass (`REASON_OBSERVATION_RATE_LOW`); a raising clock at decision time
yields `UNKNOWN (internal_error)` rather than `LIVE` (liveness.py:975-985 —
covered by `test_exception_fails_closed_as_unknown`); stale observations cannot be
re-used because every terminating path clears the window.

**Clock nuance (AUD-08):** expiry uses `clock() - anchor > ttl`
(liveness.py:1059-1085). A *raising* clock fails closed (tested); a clock that
stalls or goes backwards never expires an unconsumed `LIVE`. Single-use
consumption still bounds this, and production uses `time.monotonic`.

---

## 7. Identity and track binding

- Track binding is geometric (`_continuity_holds`, liveness.py:518-556): centroid
  displacement ≤ `track_centroid_ratio`, IoU ≥ `track_iou_floor`, inter-ocular
  drift ≤ `track_scale_drift`; any failure terminates with `REASON_TRACK_BROKEN`.
- Identity binding is an additional consistency rule (`_identity_refusal`,
  liveness.py:1002-1018): every supplied recognition must be `MATCHED` with an id,
  and the id must equal the window's first matched id. Otherwise
  `identity_ambiguous` / `identity_changed`.
- Because the pipeline observes **after** recognition on the same frame, the
  window's identity sees that frame's own recognition outcome; no frame's
  recognition is ever applied to another frame's observation.
- Face loss, multi-face, and quality rejection terminate the window
  (`record_rejected_frame`, liveness.py:708-750); reappearance opens a new track
  id with no carried evidence (tested).
- Cross-identity authorization was reasoned about independently: a `LIVE` window's
  identity must be constant, and a `VERIFIED` temporal result requires a
  consecutive same-id streak that is reset whenever a liveness window opens
  (`_apply_liveness_result`, src/integration_demo.py:1380-1420), so a `VERIFIED`
  identity B cannot be paired with a `LIVE` window bound to A.
- Gaps recorded, not defects: the opening observation is not itself identity-checked
  (AUD-11); identity binding is inert if a caller supplies no recognition status
  (AUD-10, documented contract); track ids are per-instance (AUD-09).

---

## 8. Single-use authorization audit

`consume_live()` (liveness.py:755-779) is the only minting point:

1. `_expire()` runs first; a raising clock → log, `_reset_internal()`, `False`.
2. State must be exactly `LivenessState.LIVE`, else reset and `False`.
3. `_reset_internal()` **clears state before** returning `True`.

Therefore: two consumers cannot both succeed; consumption without a `LIVE` state
returns `False`; consumption after `reset()` returns `False`; expired results
cannot be consumed; a stale result from an earlier window cannot be consumed
because it does not exist any more.

Gate (`_liveness_allows_attendance`, src/integration_demo.py:1464-1470) is the
only production consumer:

```
result is not None
and result.status is LivenessStatus.LIVE
and result.track_id == liveness.track_id
and liveness.consume_live()
```

There is no boolean flag, no cached verdict, and no second consumer anywhere in
`src/` (verified by searching `consume_live`, `LivenessService(`, `LivenessStatus.`
across `src/`: one construction site, one gate, one helper user). No consume is
called on any rejection path, so a `LIVE` is never burned before the gate.

---

## 9. Attendance integration and bypass analysis

Actual order in `run_live` (src/integration_demo.py:1057-1240):
read → timestamp → detect → face-count policy → quality → crop → recognize →
**liveness observe** → verifier sync (may reset) → recognition branch →
`verifier.update` → (if `VERIFIED`) liveness gate → attendance/durable.

- `attendance.update(...)` occurs **once** in the loop, inside the gated `else`;
  `durable_service.process(...)` likewise. No other attendance call exists in live mode.
- `UNKNOWN`/`SPOOF`/missing result ⇒ the withheld branch prints
  `attendance withheld (liveness)` and no attendance object is touched.
- `run_live(liveness_config=None)` constructs no service, records no observation
  and prints nothing — the disabled path is structurally identical to pre-P7.3.
- Configuration absence is the disable switch; there is no partial initialisation
  and no default configuration to fall back to.
- `LivenessConfig` invariants are validated at construction (config.py:630-697), so
  an invalid enabled configuration fails at startup, not mid-run.
- Operator checkout remains a separate non-biometric path (`attendance.operator_checkout`
  with `OperatorAuthorization`), untouched and uncovered by liveness (tested).
- Cooldown remains `AttendanceEngine`'s authority; event schema is unchanged
  (`event_id, employee_id, event_type, occurred_at`) and asserted.

**Composition findings:** the durable branch is unreachable in the live loop
because of a pre-existing `attendance = None` overwrite (AUD-02), so the durable +
liveness gate is only verified "by construction"; the loop's liveness wiring is
never executed by a test (AUD-01). Neither creates a bypass: both directions deny.

---

## 10. TemporalVerifier reset review

Reset call sites added by P7.3, both in `_apply_liveness_result`
(src/integration_demo.py:1380-1420):

1. any terminal non-`LIVE` result → `verifier.reset()` (closes P7.2 D-1);
2. `previous_track is not None and liveness.track_id != previous_track` → `verifier.reset()`
   (no streak spans two windows).

Timing relative to the verifier update is correct: the reset happens before
`verifier.update(...)` in the same iteration, and the membership reset fires on the
frame that opens the new window, so the invalidating frame's recognition cannot
carry a pre-invalidation streak forward. `test_spoof_blocks_attendance_and_clears_the_streak`
asserts `verifier.streak_frames == 1` after the `SPOOF`, i.e. real state, not a helper return.

With liveness disabled, no reset site runs: `_apply_liveness_result` is never
called, so legacy behaviour (D-1 on the disabled path) is provably unchanged.
No unrelated state is reset (`reset()` clears the window, streak id, streak count
and last reason only — `src/temporal_verification.py:312-324`).

**Coupling (AUD-14):** `TemporalVerificationConfig.min_consistent_frames = 3`
(config.py:378) means attendance requires ≥3 matched frames *inside one liveness
window*; a calibration that cannot fit them makes attendance impossible (denial,
not bypass). This must be an explicit P7.2a constraint.

---

## 11. Fail-closed and exception-safety review

- Python pitfalls checked: `observed_at` rejects `bool`, non-numeric and non-finite
  values; `box`/`landmarks` are type- and sign-checked ints, so **NaN/inf cannot
  enter the geometry path**; `LivenessConfig` rejects non-finite values; `None`
  handling is explicit throughout; enum identity (`is`) is used, never truthiness.
- `observe()` catches every non-`LivenessInputError` exception and returns
  `UNKNOWN (internal_error)` after clearing the window; `consume_live()` and the
  `state` property guard the clock separately.
- Partial state updates before an exception are harmless because the terminating
  path resets (`_terminate` → terminal state, `_reset_internal` on next frame/expiry).
- No `LIVE` can survive an exception: `_state` is only set to `LIVE` on the single
  success path, after the clock read succeeded.
- Input-contract breaches raise (`LivenessInputError`) rather than fail "soft";
  in the pipeline that aborts the session with no attendance call — fail closed
  (AUD-16). Unreachable with the detector's validated landmark contract
  (`src/face_detection.py:127,341-355`).
- Log privacy: seven log statements total; none interpolates an observation,
  box, landmark, id or embedding (status/reason/count/rounded span only).

---

## 12. Privacy review

Verified: no image, crop, embedding, landmark, trajectory or employee id is
logged by `src/liveness.py`; `LivenessResult` has no identity and no geometry in
its fields (`test_result_carries_no_identity_and_no_geometry`); nothing is
persisted, serialized or written to disk; evidence lives in a bounded in-memory
deque and is cleared on reset/expiry. `LivenessObservation` *does* contain box and
landmarks (necessary) and its default `repr()` includes them, but it is never
logged; `LivenessInputError` messages can embed an offending coordinate
(AUD-12). The pipeline's new withheld line prints `verification.employee_id`,
matching the pre-existing `VERIFIED {id}` lines — no new class of disclosure.

---

## 13. Test quality and coverage assessment

83 tests confirmed (58 + 25), all meaningful, no trivial padding. They assert real
state (`streak_frames`, `state`, `observations`, `track_id`, decision objects),
use the real `TemporalVerifier` and real `AttendanceEngine`, and contain no
mocking of the code under test.

Strong: gate matrix (fresh/reused/expired/wrong-track/non-LIVE/none), single-use,
reset invalidation, TTL, terminal-once semantics, identity change, track break,
burst coalescing, rate guard, timeout, spoof-vs-capture-failure separation,
disabled-path parity, attendance schema/cooldown/operator-path preservation,
`MATCHED_STATUS` drift guard, reason-code set integrity.

Weak or missing (each a finding): no test of the real `run_live` wiring (AUD-01);
`_record_liveness_rejection` untested (AUD-01); no exact-boundary assertions
(AUD-05); `test_window_uses_seconds_not_frame_counts` overclaims in its docstring
(AUD-04); no test of the stalled-clock expiry nuance (AUD-08); no durable +
liveness test (unreachable, AUD-02); no log-content assertion (privacy is by
inspection).

---

## 14. Architecture deviations review

| # | Deviation | Implemented at | Necessary? | Consequence | Verdict |
|---|---|---|---|---|---|
| 1 | recognize → observe (rather than observe → recognize) | integration_demo.py:1155-1175 | Yes — the §10.3 identity rule needs this frame's recognition | none adverse; ordering is recorded | **acceptable**, documented |
| 2 | public `LivenessState` enum instead of `LivenessStatus \| None` | liveness.py:189-207 | Yes — removes a sentinel and makes state inspectable/typed | slight duplication of values with `LivenessStatus` (coupling at liveness.py:1024) | **acceptable**, documented |
| 3 | required explicit thresholds, no defaults, no `LIVENESS` instance | config.py:504-697; `__all__` unchanged except the class | Yes — the anti-invention rule | stage cannot be enabled accidentally; enablement needs P7.2a | **acceptable**, documented and tested |
| 4 | verifier reset on every new liveness window | integration_demo.py:1410-1417 | Yes — the membership rule (§10.4) | couples attendance feasibility to window length (AUD-14) | **acceptable**, documented |

A fifth recorded deviation (`record_rejected_frame()` beyond the minimal API) is
also present (liveness.py:708-750) and is a safety improvement, not a risk.
Documentation matches source for all five.

---

## 15. Performance evidence review

The harness exists and matches the report: synthetic observations and configuration,
log directory redirected, observations **pre-built before timing**, warm-up
excluded, 20 × 100 × 4 = 2,000 windows / 8,000 observations, service reset between
windows, decision path actually reached (`live_closes: 2000` in
`tmp/p73_verify/liveness_overhead.json`). No camera, model, biometric data or
optimization is involved.

The JSON values reproduce the report's table exactly (p50 22.846 µs/observation,
91.383 µs/window; p95 35.142 / 140.569; max 50.559 / 202.234). The report's
"met at the median only" verdict is therefore supported, and its caveats
(variance, single mobile-class CPU, not end-to-end) are honest.

Two method notes (AUD-15): `one_window()` includes `service.reset()` inside the
timed region (slightly conservative, undisclosed); and "p95" is an order statistic
over only 20 batch values, i.e. a weak tail estimate — the report already treats it
as a caveat rather than a claim.

---

## 16. Documentation consistency review

Consistent and accurate: `README.md:10-13` (P7.3 implemented, awaiting review,
uncalibrated, disabled by default; P7.4 not started), `PROJECT_PLAN.md:106-159`
(P7.3 complete, review next, P7.4/optimization not authorized),
`PHASE7_3_LIVENESS_IMPLEMENTATION_REPORT.md` §11/§12/§13/§14/§15/§16/§19 (findings,
numbers, NOT-VERIFIED tooling, limitations, status block),
`PHASE7_2_LIVENESS_ARCHITECTURE.md:6-23` (implementation note + five deviations).

Inconsistent: `DEVELOPMENT_STATUS.md:18` still states Phase 7 is
"IN PROGRESS (design/measurement only) — **no liveness code**, no optimization"
while `DEVELOPMENT_STATUS.md:199-231` records P7.3 complete and describes the code.
This contradicts the source and the rest of the same file (AUD-07).

No document presents the thresholds as validated, the liveness stage as enabled,
P7.4 as started, or optimization as authorized — all verified.

---

## 17. Findings register

| ID | Severity | Category | Location | Description | Tests detect | Recommended action |
|---|---|---|---|---|---|---|
| AUD-01 | **MEDIUM** | Verification gap | `tests/test_liveness_integration.py:98-203`; `src/integration_demo.py:1128-1147, 1435-1462` | The integration suite re-implements the composition in a `Pipeline` class; no test passes `liveness_config` to `run_live`, and `_record_liveness_rejection` is uncovered. The production wiring is source-verified only. | No | Add one offline `run_live` test (injected camera/window doubles + liveness config) that proves withheld-then-created ordering, and one test for the rejection helper's reason mapping. |
| AUD-02 | **MEDIUM** | Confirmed defect (pre-existing) | `src/integration_demo.py:1049-1052`, branch at `1104` | `attendance` is unconditionally set to `None`, then rebuilt only when `durable_service is None`; the frame branch tests `attendance is None`, so durable live mode prints "blocked (sface.onnx missing)" for every accepted frame and never processes attendance. Present at HEAD; untested because the durable live double yields 0 frames (`tests/test_durable_live_mode.py:473-505`). Consequence for P7.3: the durable + liveness composition is unreachable and therefore unverified. No bypass (denial). | No | Fix the guard (track the engine independently of `durable_service`) in a separate, authorized checkpoint; then re-derive the liveness gate coverage. |
| AUD-03 | **LOW** | Confirmed defect (latent) | `src/integration_demo.py:1168-1188` | P7.3's restructuring left `durable_outcome` assigned only inside the attendance-permitted `else` while the follow-up print tests only `durable_service is not None`. Currently masked by AUD-02; once AUD-02 is fixed, a withheld frame in durable mode raises `UnboundLocalError` (crash, fail-closed) or prints a stale outcome. | No | Initialise `durable_outcome = None` per iteration and guard the print on it. |
| AUD-04 | **LOW** | Test quality | `tests/test_liveness.py` (`test_window_uses_seconds_not_frame_counts`) | The "slow" service is fed the identical 0.1 s sequence and asserted `LIVE`, so the docstring claim ("never decides at 1 Hz") is not exercised; the sparse sub-case is what actually tests the rate guard. | n/a | Correct the docstring or feed the genuinely slow sequence. |
| AUD-05 | **LOW** | Test gap | `src/liveness.py:903-975` | No test asserts behaviour at exactly `min_observations`, `min_window_s`, `max_frame_gap_s`, `max_window_s`, `min_observation_rate_hz` or `static_ratio_floor`. Source review confirms correct inclusive/exclusive semantics. | No | Add boundary-equality tests. |
| AUD-06 | **LOW** | Observability | `src/integration_demo.py:1128-1147` | A frame rejected by the face-count policy with one detection is reported to liveness as `quality_rejected` (`face_count == 1` mapping), mislabelling the reason code. | No | Distinguish policy rejection from quality rejection when adding AUD-01's test. |
| AUD-07 | **LOW** | Documentation discrepancy | `DEVELOPMENT_STATUS.md:18` vs `:199-231` | Phase table still claims "no liveness code" while the same file records P7.3 complete. | n/a | Reconcile the phase-table cell. |
| AUD-08 | **LOW** | Potential risk / doc nuance | `src/liveness.py:755-779, 1059-1085` | TTL expiry uses a `>` comparison against `_live_at`; a stalled or backwards injected clock never expires an unconsumed `LIVE`. A raising clock does fail closed (tested). The docstring's "broken clock" claim covers only the raising case. | No | Add a stalled-clock test and state the assumption (`monotonic` must be non-decreasing). |
| AUD-09 | **LOW** | Potential risk | `src/liveness.py:369-372`; gate `src/integration_demo.py:1469` | `track_id` is per-instance and starts at 1, and the gate compares integers only, so a result object from service A can satisfy the track check for service B (B still consumes its own `LIVE`). Not reachable with the single-instance pipeline. | No | Optionally bind the gate to the result/service pair (identity/instance check) if a second instance ever appears. |
| AUD-10 | **LOW** | Defense-in-depth | `src/liveness.py:1002-1018` | The identity-consistency rule is inert when `recognition_status is None`; guaranteed identity binding therefore rests on a caller contract. The pipeline always supplies it; documented in P7.2 §10.3/§12.2. | Partly (`test_identity_blind_mode_is_inert_when_not_supplied`) | Keep as documented contract, or require status in the pipeline constructor path. |
| AUD-11 | INFO | Accepted trade-off | `src/liveness.py:884-900` | The opening observation's identity is stored without applying `_identity_refusal`, so an unmatched opening frame can contribute one observation. No identity can change later in the window, and attendance still needs a `VERIFIED` streak. | No | None required; note it in the calibration design. |
| AUD-12 | INFO | Privacy nuance | `src/liveness.py:290-390`; `src/integration_demo.py:1214` | `LivenessObservation.__repr__` includes box/landmarks (never logged); `LivenessInputError` messages can embed a coordinate; the withheld console line prints the employee id like the pre-existing `VERIFIED` lines. No images/embeddings/vectors are logged or persisted. | Partly (repr/field tests) | Do not log observations; keep the existing "counts and codes only" rule for new lines. |
| AUD-13 | INFO | Accepted trade-off | `src/liveness.py:640-670, 1087-1093` | Window evidence (box + landmarks) is retained in memory, bounded by `max_observations`, until reset/expiry. In-memory only; nothing serialized. | Bounded-window test exists | None. |
| AUD-14 | INFO | Validation gap | `src/config.py:378`; `src/integration_demo.py:1410-1417` | Attendance requires ≥3 matched frames inside one liveness window; a calibration that cannot fit them makes attendance impossible (fail-closed denial). | Indirectly | Must be an explicit constraint in P7.2a. |
| AUD-15 | INFO | Evidence caveat | `tmp/p73_verify/measure_liveness_overhead.py` | `reset()` is inside the timed window; "p95" is an order statistic over 20 batches. Report already limits its verdict to the median. | n/a | Disclose both in the next measurement. |
| AUD-16 | INFO | Contract convention | `src/liveness.py:693-706` | `observe()` re-raises `LivenessInputError`; in the pipeline that aborts the session (fail-closed, no attendance). Unreachable with the detector's validated geometry contract. | Partly | None. |

No CRITICAL or HIGH finding was identified.

---

## 18. Independent acceptance decision

**`SOURCE AUDIT PASS WITH FINDINGS`**

The P7.3 source implements the accepted P7.2 architecture; the security-critical
properties (single-use `LIVE`, closed-by-default gate, identity/track binding,
fail-closed exceptions, unchanged attendance contract, privacy) are genuinely
enforced in code and are not artefacts of the report. The findings are verification
gaps, one pre-existing defect that makes a composition unreachable, and
low-severity hygiene issues — none is an authorization bypass.

This does **not** change the original P7.3 acceptance status, and it is **not**
evidence of real-world spoof resistance: the stage remains uncalibrated and
disabled by default.

---

## 19. Recommended remediation priorities

1. **P7.2a (calibration design):** include the flow-rate constraint from AUD-14 and
   the stalled-clock assumption from AUD-08.
2. **Before enabling liveness:** fix AUD-02 (durable live guard) and AUD-03
   (unbound `durable_outcome`), then add the `run_live` wiring test (AUD-01) and the
   boundary-equality tests (AUD-05).
3. **Housekeeping:** AUD-04, AUD-06, AUD-07.
4. **Optional hardening:** AUD-09, AUD-10.

None of these is authorized by this audit.

---

## 20. Limitations and unverified areas

- No camera, no real biometric data, no live attendance run: recognition-quality
  behaviour, frame-rate satisfiability and FAR/FRR remain unmeasured (P7.4).
- Lint and type checking: **NOT VERIFIED** — not configured in this repository.
- The full offline suite was not re-run during this audit (it needs ~284 s and
  contains one known pre-existing Phase 6 F3 failure). The audited, affected
  subset was run: **529 passed, exit 0** (see §D of the summary), including all 83
  liveness tests.
- `run_live`'s liveness wiring is inspected, not executed (AUD-01); the durable
  composition is unreachable (AUD-02), so it is unverified in either direction.
- Performance figures are the P7.3 harness's, re-read and cross-checked against its
  raw JSON, not re-measured here.
