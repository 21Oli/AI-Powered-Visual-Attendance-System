# Phase 7.4.5 — Bounded Findings Remediation Report

**Checkpoint:** P7.4.5 — Bounded Findings Remediation
**Baseline:** `main` @ `161d869adaae90b30020cf42de218b287fb87f02` (unchanged; matched the approved P7.4.4 baseline)
**Date:** 2026-11-29
**Disposition:** **COMPLETE WITH FINDINGS**

**Label system:** `EXECUTED` (run in this checkpoint), `SOURCE-VERIFIED` (read from
the current source), `HISTORICAL` (recorded by an earlier checkpoint, not
re-executed here), `PROPOSED`, `NOT TESTED`, `NOT MEASURED`, `NOT AUTHORIZED`.

---

## 1. Executive summary

Three authorized findings were remediated with minimal, targeted changes, and the
status documents were reconciled:

| Item | Outcome |
|---|---|
| **F-01** — rejection reason classification | **FIXED.** A face-count-policy refusal is now reported as `face_policy_rejected`, never as `quality_rejected`. The true root cause was deeper than the audit described: `record_rejected_frame()` accepted a `reason` and then **discarded it**, so `_observe()` re-derived the code from `face_count`. The reason now travels with the observation and is used verbatim. |
| **F-02(a)** — clock assumption | **FIXED (enforced, not merely documented).** TTL expiry now rejects a non-finite or backwards clock, and a clock that has stalled since `LIVE` was issued cannot keep an unconsumed `LIVE` valid beyond `live_ttl_s` **of frame time**. Single-use semantics are unchanged. |
| **F-07** — privacy logging assertion | **ADDED.** Eight `caplog`-based tests assert that no employee ID, box or landmark coordinate appears in any liveness log record (live, spoof, unknown, rejected-frame, reset, decision-time clock failure, consume-time clock failure), while diagnostic codes/counts/spans still appear. |
| **Documentation** | **RECONCILED.** `README.md`, `DEVELOPMENT_STATUS.md`, `PROJECT_PLAN.md` and the optimization plan's P7.3 status line now describe the actual Phase 7 state; P7.4.4 is named the Findings Disposition & Readiness Gate; the stale "83 tests" and "P7.4 not started" claims are corrected. Historical reports were **not** rewritten. |

**Verification (`EXECUTED`).** Targeted liveness family: **138 passed**
(85 + 35 + 10 + 8). Adjacent modules (liveness, temporal verification,
integration demo, durable live mode, config): **437 passed in 16.32 s**. Full
offline suite: **4,279 passed, 1 failed, 43 skipped in 253.97 s, exit 1** — the
single failure is the pre-existing Phase 6 F3 environment-coupled test,
unchanged and out of scope. `py_compile` exit 0; `git diff --check` exit 0.

**No CRITICAL or HIGH finding exists before or after this checkpoint.** Two
MEDIUM findings (F-05 timing coupling, F-06 no enablement path), four LOW and
eleven INFO items remain open; **7 findings are closed** by this checkpoint.

**Not changed:** no threshold, no default, no attendance rule, journal format,
cooldown, recognition behaviour, RBAC, audit infrastructure, schema, dependency,
Docker file or deployment configuration. The liveness stage remains **disabled by
default** and **uncalibrated**; calibration, real-world validation and production
readiness remain **NOT MET**.

---

## 2. Checkpoint objective and authorization

**Objective.** Execute exactly four items from the accepted P7.4.4 findings
register: F-01, F-02(a), F-07 and documentation reconciliation.

**Authorized and used.** Read-only inspection; minimal source modification for
F-01/F-02(a); targeted test additions; `caplog` privacy tests; documentation
reconciliation; focused tests; full offline regression; `py_compile` and
`git diff --check`; one report at the authorized path.

**Not authorized and not performed.** No threshold or calibration-parameter
change; no calibration, sweep, benchmark or optimization; no F-02 items beyond
sub-item (a); no F-05(ii) timestamp-semantics change; no F-06 enablement; no F-08
gate-adjacent change; no attendance-rule, journal, checkout, cooldown or
recognition change; no RBAC, audit, authentication, schema or security-policy
change; no dependency change; no camera, biometric, employee or real attendance
data; no human-subject testing; no Docker/deployment change or container start;
no Git write of any kind (no stage, commit, push, pull, fetch, switch, reset,
stash, clean, rebase, amend, branch creation).

---

## 3. Preflight and baseline verification

| Item | Value | Label |
|---|---|---|
| Repository root | `C:\Users\olibe\Desktop\AI-Powered-Visual-Attendance-System` | `EXECUTED` |
| Branch | `main` | `EXECUTED` |
| HEAD | `161d869adaae90b30020cf42de218b287fb87f02` | `EXECUTED` |
| HEAD vs approved baseline | **identical** — no discrepancy, no stop condition | `EXECUTED` |
| `git status --short` before work | `M DEVELOPMENT_STATUS.md`, `M PROJECT_PLAN.md`, and the five untracked Phase 7 documents (P7.2a, P7.4.1, P7.4.2, P7.4.3, P7.4.4) | `EXECUTED` |
| P7.4.4 report present | yes — 74,112 bytes | `EXECUTED` |
| P7.4.5 report path | **absent** (no collision; created once) | `EXECUTED` |
| Interpreter | `.venv/Scripts/python.exe`, Python 3.14.7, pytest 9.1.1 | `EXECUTED` |
| Source baseline | `src/liveness.py 040131db…`, `src/config.py 3d9b0d36…`, `src/integration_demo.py 622c4401…`, `tests/test_liveness.py f20a078b…` | `EXECUTED` |

**Baseline rule satisfied.** Branch, HEAD and the relevant source baseline matched
the accepted P7.4.4 baseline exactly; every pre-existing modification and
untracked file was preserved.

**Stop-condition review (before implementation).** No file needed overwriting; no
threshold or policy change was required; no attendance, security or audit
behaviour needed to change; no camera or biometric data was required; no new
dependency was needed; no broad architectural change was required. The one
design decision that mattered — whether the fix could stay inside
`src/integration_demo.py` — is documented in §5 as a deliberate, bounded scope
extension rather than a silent workaround.

---

## 4. Original findings and their references

| Finding | Original ID(s) | Severity (P7.4.4) | Original evidence | Location |
|---|---|---|---|---|
| F-01 | AUD-06 / F-P741-04 / P742-02 | LOW | Audit §17; `_record_liveness_rejection` mapping `face_count == 1 → quality_rejected` | `src/integration_demo.py` (helpers), `src/liveness.py` (`record_rejected_frame`, `_observe`) |
| F-02 | AUD-08 / F-P741-05 / P742-01 / P742-03 | LOW | Audit §6/§8 (expiry uses `>`); P7.4.2 §13.2 runtime probe (backwards/stalled clock kept `LIVE` consumable) | `src/liveness.py` (`_expire`, `consume_live`) |
| F-07 | F-P741-09 | LOW | Audit §12; P7.4.2 §21 (no log-content assertion existed) | `src/liveness.py` (seven log sites), tests |
| Doc items | F-09, F-15, F-22, F-23 | LOW / INFO | P7.4.4 §5.1 | `README.md`, `DEVELOPMENT_STATUS.md`, `PROJECT_PLAN.md`, optimization plan |

P7.4.4 recorded the option space: `OD-01` (fix vs caveat), `OD-02` (accept with
assumption vs harden), `OD-05` (add privacy assertion), `OD-11` (numbering). This
checkpoint's authorization selects remediation and assertion, so those options
were implemented as authorized. **No owner decision was recorded as approved
beyond the items this checkpoint was told to remediate.**

---

## 5. F-01 — analysis, root cause, fix, tests

### 5.1 Source analysis (`SOURCE-VERIFIED`)

The audit located the mislabel in `_record_liveness_rejection`
(`src/integration_demo.py`), which chose the reason from `face_count`:

```
face_count == 1 → quality_rejected
face_count  > 1 → multiple_faces
otherwise      → face_lost
```

Reading the service showed the **deeper root cause**: `record_rejected_frame()`
accepted a `reason` argument, validated it against three codes, and then **never
used it**. It built a `LivenessObservation` carrying only `face_count` /
`quality_accepted`, and `_observe()` re-derived the reason:

```
face_count != 1            → multiple_faces / face_lost
not quality_accepted       → quality_rejected
landmarks is None          → landmarks_missing
otherwise                  → landmarks_invalid
```

So changing only the helper would have changed **nothing observable**: the
`quality_rejected` code was produced inside the service. That is why the audit
observed the mapping at the helper while the actual decision lived one layer
down.

**Triggering condition.** The wrong classification is reachable only when the
face-count policy refuses a frame that carried **exactly one** detection. Under
the shipped single-face policy a one-detection frame is accepted
(`"exactly one face (accept)"`, `src/integration_demo.py:566-570`), so the
mislabel is currently **unreachable** — it is a latent classification defect, not
a live one. It matters for per-`reason_code` metrics and operator diagnosis.

### 5.2 Fix (`SOURCE-VERIFIED`)

Minimal, additive, and on the single existing decision path:

1. `src/liveness.py` — new stable reason code
   `REASON_FACE_POLICY_REJECTED = "face_policy_rejected"`, added to
   `LIVENESS_REASON_CODES` (documented as additive-only) and to a new
   `REJECTION_REASONS` frozenset (the four codes a caller may state).
2. `src/liveness.py` — `LivenessObservation` gains
   `rejection_reason: str | None = None`, validated to `None` or a member of
   `REJECTION_REASONS`. It carries a **reason code string**, never geometry.
3. `src/liveness.py` — `record_rejected_frame()` passes the stated reason into
   the observation (instead of discarding it), and validates against
   `REJECTION_REASONS`.
4. `src/liveness.py` — `_observe()` uses `observation.rejection_reason` **first**
   in the unusable-frame branch, so a stated reason is authoritative; the old
   inference remains only for callers that supply no reason (a plain `observe()`
   with unusable evidence).
5. `src/integration_demo.py` — `_face_policy_rejection_reason(face_count)` maps a
   policy refusal to `face_lost` (0), `multiple_faces` (>1) or
   `face_policy_rejected` (1); `_record_liveness_rejection()` takes the reason
   from its call site; the quality call site passes
   `REASON_QUALITY_REJECTED`.

**Preserved.** Statuses remain exactly `LIVE` / `SPOOF` / `UNKNOWN`; thresholds,
decision criteria, gate behaviour, attendance authorization and single-use
semantics are untouched. `SPOOF` still has exactly one producer.

### 5.3 Tests (`EXECUTED`, all passing)

`tests/test_liveness.py` (2):

- `test_face_policy_rejection_reason_is_a_published_code`
- `test_rejection_reason_field_is_validated` — a non-code is rejected; every
  `REJECTION_REASONS` member is accepted.

`tests/test_liveness_integration.py` (10 cases, via a recording subclass that
observes the real service's result):

| Test | Assertion |
|---|---|
| `test_face_policy_reason_is_chosen_by_path_not_by_counts_alone[0/1/2/3]` | 0 → `face_lost`; 1 → `face_policy_rejected`; 2 and 3 → `multiple_faces` |
| `test_policy_rejection_with_one_detection_is_not_a_quality_rejection` | result is `UNKNOWN`, reason is `face_policy_rejected`, and explicitly **not** `quality_rejected` (the AUD-06 case) |
| `test_quality_rejection_keeps_its_own_reason` | the quality path still reports `quality_rejected` |
| `test_face_count_rejections_are_unchanged[0/2/5]` | `face_lost` / `multiple_faces` / `multiple_faces` — no adjacent regression |
| `test_rejected_frame_without_an_open_window_still_reports_nothing` | no window ⇒ `None`, no fabricated decision |

**One existing test updated** (`tests/test_liveness.py::test_observation_carries_no_pixels_or_vectors`):
the asserted field set of `LivenessObservation` now includes `rejection_reason`.
The assertion is still an exact set equality, and the added field is a reason
string — this keeps the privacy envelope strict rather than loosening it.

---

## 6. F-02(a) — analysis, fix, tests

### 6.1 Clock analysis (`SOURCE-VERIFIED`)

- Window ordering/spans use the caller's `observed_at` (frame read time).
- TTL uses the injected `monotonic_clock`, read in `_expire()`, which runs at the
  start of every `_observe()` and in `consume_live()` / `state`.
- Expiry was `clock() - anchor > live_ttl_s` with **no** validation of the clock:
  a raising clock already failed closed (`consume_live` catches it), but a
  **stalled** clock made elapsed time 0 forever, and a **backwards** clock made it
  negative — neither could ever expire an unconsumed `LIVE`. A `nan` reading
  likewise fails every comparison.
- Production passes `time.monotonic` (`src/integration_demo.py:1048-1053`), which
  is non-decreasing, so the exposure is confined to injected clocks — precisely
  the harnesses used for testing and calibration.

### 6.2 Fix (`SOURCE-VERIFIED`) — enforcement, not just documentation

`_expire(self, *, observed_at: float | None = None)` now, in order:

1. reads the clock (a raising clock still propagates → callers fail closed);
2. **rejects a non-finite reading** (`nan`/`inf` cannot bound an interval) →
   `_reset_internal()`;
3. **rejects a backwards reading** against the highest reading previously seen
   (`_last_clock_read`, deliberately not cleared by reset, because it describes
   the clock rather than the window) → `_reset_internal()`;
4. applies the unchanged TTL comparison `now - live_at > live_ttl_s`;
5. if the clock has **not advanced at all** since `LIVE` was issued
   (`now == _live_at`), bounds freshness with the frame timeline:
   `observed_at - _live_decided_at > live_ttl_s` → `_reset_internal()`.

**Why the frame-timeline fallback.** With a frozen clock there is no other time
source; without it, an unconsumed `LIVE` could stay valid indefinitely while the
loop keeps running. The fallback is deliberately narrow: it applies only when the
clock has not moved at all, so a legitimate advancing clock is governed solely by
the unchanged TTL rule.

**Preserved.** `LIVE` remains single-use (state cleared before `consume_live()`
returns `True`); no TTL, window or observation value changed; no threshold or
configuration value changed; `_reset_internal()` clears `_live_decided_at` but
retains `_last_clock_read`.

### 6.3 Tests (`EXECUTED`, all passing)

`tests/test_liveness.py` (9):

| Test | Behaviour asserted |
|---|---|
| `test_clock_moving_backwards_fails_closed_and_clears_live` | backwards step ⇒ `IDLE`, `consume_live() is False` |
| `test_clock_moving_backwards_below_an_advanced_reading_fails_closed` | a plausible but lower reading after progress ⇒ fail closed |
| `test_non_finite_clock_reading_fails_closed` | `nan`, `+inf`, `-inf` ⇒ `IDLE`, consume `False` |
| `test_stalled_clock_cannot_extend_live_past_ttl_of_frame_time` | frozen clock, rejected frame 0.7 s later ⇒ expired, no decision, consume `False` |
| `test_stalled_clock_live_cannot_be_replaced_by_a_new_usable_frame` | frozen clock, usable frame past TTL ⇒ old LIVE gone, new `COLLECTING`, consume `False` |
| `test_stalled_clock_inside_ttl_keeps_the_normal_live_path` | inside TTL the ordinary "LIVE cannot be extended" rule fires, not the fallback |
| `test_single_use_is_preserved_when_the_clock_then_moves_backwards` | consume once `True`, then backwards clock ⇒ `False` |
| `test_reset_invalidates_a_live_before_any_clock_anomaly` | reset wins regardless of a later anomaly |
| `test_forward_clock_progression_still_consumes_inside_ttl` | normal progression is unaffected |

**Pre-existing TTL coverage retained** (`HISTORICAL`, re-run `EXECUTED`):
`test_live_ttl_exactly_at_the_boundary_remains_consumable` (equality consumable) and
`test_live_ttl_just_beyond_the_boundary_expires`, plus the raising-clock tests.

**Residual, deliberately not over-engineered.** A clock that freezes permanently
with **no further frames** leaves an unconsumed `LIVE` in memory; it can still be
consumed exactly once, cannot authorize a second decision, and any subsequent
frame either expires it (past TTL of frame time) or closes it with `RESET`. There
is no second time source to distinguish "long freeze" from "immediate consume" at
consume time, and inventing one (wall clock, counter heuristics) was rejected as a
larger, riskier change outside this sub-scope. See §17.

---

## 7. F-07 — logging/privacy analysis and tests

### 7.1 What is logged (`SOURCE-VERIFIED`)

`src/liveness.py` has exactly seven logging statements: `_logger.exception` at
the internal-error, decision-clock and consume-clock boundaries; `_logger.debug`
for window open, window close, reset and the stalled-clock expiry. Every argument
is a status value, a reason code, an observation count, a rounded span or a track
id. No observation, box, landmark, employee ID, embedding, crop or score is
interpolated anywhere. `LivenessResult` carries no identity and no geometry.

Two pre-existing nuances remain (unchanged, recorded as AUD-12/F-11): the
default `repr()` of `LivenessObservation` includes box/landmarks and is never
logged, and `LivenessInputError` messages can embed an offending coordinate.

### 7.2 Tests (`EXECUTED`, all passing) — `tests/test_liveness_logging_privacy.py` (new, 8 tests)

Synthetic sentinels only: employee ID `EMP-PRIVACY-SENTINEL-7F31`, box
`(50003, 30011, 120, 120)` and a five-point landmark set whose coordinates are
impossible for any supported resolution. A fixture temporarily enables propagation
for **only** the `src.liveness` logger and detaches its handlers, so `caplog`
records the component without writing `data/logs` or stderr; handlers,
propagation and level are restored in teardown. No global logging configuration is
changed and no logging framework is added.

| Test | Asserts |
|---|---|
| `test_live_window_logs_codes_counts_and_span_only` | `window opened`, `status=live`, `observations=4`, `span=`, `track_id=` present; **no** ID and **no** coordinate present |
| `test_spoof_window_logs_only_status_and_reason` | `status=spoof`, `reason=static_sequence`; no sensitive values |
| `test_unknown_window_logs_only_status_and_reason` | `status=unknown`, `reason=landmarks_missing`; no sensitive values |
| `test_rejected_frame_logs_no_identity_or_geometry` | `reason=face_policy_rejected` logged; no sensitive values |
| `test_reset_logs_only_the_reason` | `liveness state reset (reason=reset)`; no sensitive values |
| `test_clock_failure_at_decision_time_logs_no_sensitive_values` | `clock failed at decision time; failing closed`, result `UNKNOWN internal_error`, no sensitive values (traceback included in the scanned text) |
| `test_clock_failure_during_consume_logs_no_sensitive_values` | `clock failed during consume; failing closed`, consume `False`, no sensitive values |
| `test_observation_contract_has_no_pixel_or_embedding_field` | the observation contract has no field named for a crop, frame, image, embedding, vector or score |

**Not tested:** log output of other modules (`run_live` prints a withheld line
containing the employee ID, matching pre-existing `VERIFIED` lines), file rotation
contents, and any real-data path. Those are outside F-07's scope.

---

## 8. Documentation reconciliation performed

Scope: current-status documents only. **No historical report was rewritten.**

| Document | Change | Rationale |
|---|---|---|
| `README.md` | Status paragraph now lists P7.1–P7.4.5 and states the liveness stage is uncalibrated, disabled and unverified on real faces; the Phase 6 paragraph no longer hard-codes the old 4,141-test count but points to `DEVELOPMENT_STATUS.md` | F-09 (stale "awaiting review / P7.4 not started") and F-23 |
| `DEVELOPMENT_STATUS.md` | Phase-table row 7 rewritten; new entries for P7.2a, P7.4.2, P7.4.3, P7.4.4 (explicitly named the Findings Disposition & Readiness Gate) and P7.4.5; the "next checkpoint sequence" paragraph replaced with the actual sequence and the `OD-01`–`OD-12` gate; the historical P7.3 "83 new tests" sentence now says so explicitly and points to the current counts | F-15, F-22, F-23 |
| `PROJECT_PLAN.md` | Phase 7 status line, five new checkpoint bullets, corrected sequence block, and the false "no Phase 7 implementation, test or source change has been performed" sentence replaced | Stale status; F-15 parenthetical |
| `docs/PHASE7_ADVANCED_LIVENESS_OPTIMIZATION_PLAN.md` | Only the P7.3 status line: now records audit + R1 remediation + synthetic validation, keeps "uncalibrated, disabled", and points to `DEVELOPMENT_STATUS.md` | The line claimed "awaiting review", which is no longer true |

**Deliberately unchanged.** `docs/PHASE7_1…`, `PHASE7_2…`, `PHASE7_3…`,
`PHASE7_3_R1…`, `PHASE7_4_1…`, `PHASE7_2A…`, `PHASE7_4_2…`, `PHASE7_4_3…`,
`PHASE7_4_4…` and `docs/PHASE6_DOCKER_DEPLOYMENT.md` are historical records and
were not edited. Where a historical statement is now stale (for example P7.4.1's
sequence, which assigns "P7.4.4" to the constrained pilot), the current-status
documents now state the forward numbering and reference the historical
discrepancy (P7.4.4 finding F-22 / `OD-11`), rather than rewriting history.

**Counts reconciled only where verifiable:** liveness-family test files are
**85 / 35 / 10 / 8 = 138** collected cases (`EXECUTED`). The full-suite count is
**4,279 passed** in this run (`EXECUTED`), not the 4,250 recorded at P7.4.2/3 —
the difference is exactly the 29 tests added here.

**No readiness overstatement.** Calibration, controlled real-world validation and
production readiness are still recorded **NOT MET**; no threshold value exists;
the stage is still disabled by default.

---

## 9. Files changed and why

| File | Change | Why |
|---|---|---|
| `src/liveness.py` | New `REASON_FACE_POLICY_REJECTED`, `REJECTION_REASONS`, `LivenessObservation.rejection_reason`, stated-reason branch in `_observe`, reason passed by `record_rejected_frame`, monotonic/non-finite/stalled-clock enforcement in `_expire`, `_live_decided_at` + `_last_clock_read`, docstrings | F-01, F-02(a) |
| `src/integration_demo.py` | `_face_policy_rejection_reason()`, explicit `reason` parameter on `_record_liveness_rejection()`, two call sites updated, import | F-01 |
| `tests/test_liveness.py` | 11 new tests; one existing test's expected field set extended | F-01, F-02(a) |
| `tests/test_liveness_integration.py` | 10 new cases (4 parametrised + 4 + 3 minus overlap) via a recording subclass | F-01 |
| `tests/test_liveness_logging_privacy.py` | **new**, 8 tests | F-07 |
| `README.md`, `DEVELOPMENT_STATUS.md`, `PROJECT_PLAN.md`, `docs/PHASE7_ADVANCED_LIVENESS_OPTIMIZATION_PLAN.md` | status/numbering/count reconciliation | F-09, F-15, F-22, F-23 |
| `docs/PHASE7_4_5_BOUNDED_FINDINGS_REMEDIATION_REPORT.md` | **new** — this report | checkpoint output |

**Unchanged (verified):** `src/config.py` (`3d9b0d36…` — no threshold, no default),
`src/attendance.py` (`82aa6fb8…`), `src/temporal_verification.py`
(`17ca1c60…`), `requirements.txt` (`1258db27…`), every other `src/` module, every
other test module, `pytest.ini`, `.env`, Docker files, migrations, frontend and
backend.

---

## 10. Diff summary

`git diff --stat` (`EXECUTED`, tracked files):

```
 DEVELOPMENT_STATUS.md                              |  74 ++++++++++-
 PROJECT_PLAN.md                                    |  64 ++++++++--
 README.md                                          |  14 +-
 docs/PHASE7_ADVANCED_LIVENESS_OPTIMIZATION_PLAN.md |   7 +-
 src/integration_demo.py                            |  41 ++++--
 src/liveness.py                                    | 142 ++++++++++++++++++---
 tests/test_liveness.py                             | 115 +++++++++++++++++
 tests/test_liveness_integration.py                 | 125 ++++++++++++++++++
 8 files changed, 530 insertions(+), 52 deletions(-)
```

Plus one new untracked test module (`tests/test_liveness_logging_privacy.py`,
283 lines) and one new report. Of the 530 insertions, roughly 370 are test code
and documentation; the production change is ~150 added lines across two files,
almost all of it comments and docstrings.

**Shape of the production diff:** one new reason constant and one new frozenset;
one optional dataclass field with validation; one new branch in the unusable-frame
path; one helper in the orchestrator; one rewritten `_expire`; two new instance
attributes. No refactor, no reordering of the pipeline, no signature change to any
public entry point. `run_live(...)` is unchanged.

---

## 11. Targeted test commands and results (`EXECUTED`)

| Command | Result |
|---|---|
| `.venv/Scripts/python.exe -m pytest tests/test_liveness.py tests/test_liveness_integration.py tests/test_liveness_live_wiring.py tests/test_liveness_logging_privacy.py -q` | **138 passed in 1.59 s** |
| `.venv/Scripts/python.exe -m pytest tests/test_liveness.py tests/test_liveness_integration.py tests/test_liveness_live_wiring.py tests/test_liveness_logging_privacy.py tests/test_temporal_verification.py tests/test_integration_demo.py tests/test_durable_live_mode.py tests/test_config.py -q` | **437 passed in 16.32 s** |
| `pytest <file> --collect-only -q` per liveness module | 85 / 35 / 10 / 8 → **138** |

No failures, no skips, no warnings surfaced in these runs. Durations are from the
recorded runs above.

---

## 12. Full regression results (`EXECUTED`)

```
.venv/Scripts/python.exe -m pytest -q
1 failed, 4279 passed, 43 skipped in 253.97s (0:04:13)
EXIT=1
```

- **Baseline comparison:** P7.4.3 recorded 4,250 passed / 1 failed / 43 skipped.
  Passing rose by exactly **29** — the tests added here — with the failing and
  skipped counts unchanged.
- **The single failure is the known, pre-existing Phase 6 F3**
  (`tests/test_provision_negative_schema_cases.py::test_cli_refuses_a_wrong_target_before_connecting`):
  it expects `target_database_mismatch` and receives
  `target_forbidden_database` because the workspace `.env` names the application
  database. It is documented at `docs/PHASE6_DOCKER_DEPLOYMENT.md:799-805`, is
  unrelated to liveness, and was **not** repaired, altered or concealed.
- **No new failure appeared**, and no test was weakened, skipped or removed to
  obtain a count.

---

## 13. Lint / type / compile results

| Check | Result |
|---|---|
| `py_compile` on the five changed/added Python files | **exit 0** |
| `git diff --check` | **exit 0** (no whitespace errors) |
| Lint | **not available** — no linter is configured in this repository |
| Type checking | **not available** — no type checker is configured in this repository |
| Formatter | **not available** — not configured; no formatting tool was introduced |

Nothing was installed or configured to make these checks available.

---

## 14. Security and attendance-gate regression assessment

| Property | Status after P7.4.5 | Evidence |
|---|---|---|
| Gate default closed | **unchanged** — `result is LIVE AND track matches AND consume_live()` | `SOURCE-VERIFIED` (`_liveness_allows_attendance`), live-wiring suite passes |
| Single-use `LIVE` | **unchanged** — state cleared before `True`; new tests re-assert it under clock anomalies | `EXECUTED` |
| No replay / no reuse across windows | **unchanged** — track binding + window reset | existing tests pass |
| Fail-closed on exceptions | **strengthened** — non-finite and backwards clocks now reset instead of merely not expiring | `EXECUTED` |
| One attendance authority | **unchanged** — no attendance code touched | `SOURCE-VERIFIED`, `src/attendance.py` digest identical |
| Attendance schema / journal / cooldown / operator path | **unchanged** | digests + full suite |
| No unauthorized attendance in the real loop | **unchanged** — 10 live-wiring tests pass; no new attendance call site | `EXECUTED` |
| Privacy: no biometric payload in logs | **asserted** for the first time | 8 new tests |
| Stage disabled by default | **unchanged** — `run_live(liveness_config=None)`, no file-based switch | `SOURCE-VERIFIED` |
| Thresholds | **unchanged** — `src/config.py` digest identical | `EXECUTED` |

The F-02 change narrows behaviour (more fail-closed cases) and cannot open an
authorization path: every new branch calls `_reset_internal()`, which clears
`LIVE` before any caller can consume it.

---

## 15. Remaining open findings

Closed by this checkpoint (**7**): F-01, F-02, F-07, F-09, F-15, F-22, F-23.

Still open (**17**), with P7.4.4 severities:

| F-ID | Severity | Item | Disposition path |
|---|---|---|---|
| F-05 (AUD-14 / F-P741-08 / P743-01) | **MEDIUM** | Timing / frame-gap coupling; a gap bound below the real period denies every window | `OD-03` owner timing policy; calibration constraint |
| F-06 (F-P741-03) | **MEDIUM** | No product enablement path | `OD-08` scope decision; harness-only route |
| F-03 (AUD-09) | LOW | Per-instance `track_id` compared as an int (unreachable with one service) | `OD-10` accept/harden |
| F-04 (AUD-10) | LOW | Identity rule inert without recognition status (documented contract) | `OD-10` |
| F-08 (P743-02) | LOW | `LIVE` consumed before the attendance write; no retry path | `OD-04` design decision |
| F-21 (P742-05 / Phase 6 F3) | LOW | One pre-existing full-suite failure | `OD-09`; out of scope here |
| F-10…F-14, F-16…F-20, F-24 | INFO | Accepted trade-offs, coverage gaps, evidence caveats, interpreter caveat, untracked evidence | `OD-10`, `OD-12` |

**Counts:** CRITICAL 0, HIGH 0, MEDIUM 2, LOW 4, INFO 11.

---

## 16. Deviations from authorization

Recorded explicitly rather than absorbed:

1. **F-01 required a bounded public-contract extension.** The authorization allows
   the minimum source change to resolve F-01; that minimum was not the helper but
   the observation contract plus one reason code, because the service discarded the
   stated reason. `rejection_reason` is an optional, validated, additive field and
   `face_policy_rejected` is an additive reason code (the module documents reason
   codes as "stable, additive-only"). No status value or decision rule changed.
   One existing test's expected field set was updated accordingly.
2. **F-02(a) was implemented as enforcement, not only as a documented assumption.**
   P7.4.4 described option (a) as "assumption + tests"; this checkpoint's own
   requirement — "cannot indefinitely extend authorization" — cannot be met by a
   comment, so the bounded `_expire` guards were implemented. No TTL, window,
   threshold or configuration value changed, and no second clock source was
   introduced.
3. **`README.md` was edited.** It was not in the "inspect at minimum" list, but it
   carried the stale status that F-09 records and is a current-status document.
   No other document outside the listed scope was touched.

No other deviation: no prohibited file, finding, threshold, dependency, Docker
artefact or Git state was modified.

---

## 17. Unresolved issues and limitations

1. **A frozen clock with no further frames** leaves an unconsumed `LIVE` in
   memory. It is single-use, cannot authorize a second decision, and any later
   frame expires (past TTL of frame time) or closes it with `RESET`. Detecting a
   freeze at consume time would require a second time source — a larger change
   explicitly outside F-02(a).
2. **F-02 is bounded, not absolute.** A hostile clock that advances plausibly but
   falsely cannot be distinguished from a real one; the guarantee is "no
   extension from a stalled, backwards or non-finite reading", not "trustworthy
   time in adversarial conditions".
3. **F-01's mislabel was already unreachable** under the shipped policy; the test
   proves the classification, not a real-world occurrence.
4. **F-07 is asserted for `src.liveness` only.** The orchestrator's withheld line
   prints the employee ID, as pre-existing `VERIFIED` lines do; that is a wider
   privacy question, not a liveness-log defect.
5. **F-17 unchanged:** in-loop `LIVE` expiry (FP-13) and double consumption
   (FP-14) remain unreachable without changing behaviour; unit evidence only.
6. **No lint/type/format tooling** exists, so static verification is limited to
   `py_compile` and `git diff --check`.
7. **No real-world evidence** was produced or implied: no camera, no biometric
   data, no accuracy, FAR/FRR, PAD effectiveness or real-FPS claim
   (`NOT MEASURED`).
8. **Historical reports still contain their original statements** (for example
   P7.4.1's use of "P7.4.4" for the pilot, P7.4.2/3's pre-fix counts). This is
   intentional; the current-status documents carry the correction and the
   reference.

---

## 18. Git status and confirmation of no Git writes

`EXECUTED`, read-only:

| Item | Value |
|---|---|
| Branch | `main` |
| HEAD | `161d869adaae90b30020cf42de218b287fb87f02` — **unchanged** |
| Staged | none |
| Modified (tracked) | `DEVELOPMENT_STATUS.md`, `PROJECT_PLAN.md`, `README.md`, `docs/PHASE7_ADVANCED_LIVENESS_OPTIMIZATION_PLAN.md`, `src/integration_demo.py`, `src/liveness.py`, `tests/test_liveness.py`, `tests/test_liveness_integration.py` |
| Untracked | the five pre-existing Phase 7 documents, plus `tests/test_liveness_logging_privacy.py` and this report |
| Git writes | **none** — no stage, commit, push, pull, fetch, switch, reset, stash, clean, rebase, amend, branch creation or index operation |

No attendance journal, audit journal, database, embedding store or model file was
written; `data/attendance` does not exist. No camera was opened. No file outside
the listed changes was created or removed, and no temporary file remains in the
repository (the full-suite log was written to the system temp directory).

---

## 19. Acceptance matrix

### F-01

| Criterion | Result |
|---|---|
| Classification defect reproduced or source-confirmed | **MET** — source-confirmed, and the deeper discard-the-reason root cause found (`SOURCE-VERIFIED`) |
| Minimal correction implemented | **MET** — one reason code, one validated field, one branch, one helper |
| Targeted regression tests added and passed | **MET** — 12 cases |
| Adjacent rejection classifications remain correct | **MET** — `face_lost`, `multiple_faces`, `quality_rejected` asserted |

### F-02(a)

| Criterion | Result |
|---|---|
| Clock assumptions inspected | **MET** — §6.1 |
| Bounded correction implemented | **MET** — non-finite, backwards, stalled-in-frame-time |
| Stalled/backwards clock behaviour tested | **MET** — 6 tests |
| TTL expiration and exact boundary tested | **MET** — new + retained boundary tests |
| `LIVE` single-use preserved | **MET** — asserted directly |
| Reset behaviour verified | **MET** |
| No TTL authorization extension due to clock anomalies | **MET for observed time** — frame-time bound; residual in §17.1 |

### F-07

| Criterion | Result |
|---|---|
| Liveness logging reviewed | **MET** — seven sites, all documented |
| Synthetic sentinel values used | **MET** — impossible ID and coordinates |
| `caplog` assertions added and passed | **MET** — 8 tests |
| Failure paths included | **MET** — decision-time and consume-time clock failures |

### Documentation

| Criterion | Result |
|---|---|
| Current checkpoint numbering reconciled | **MET** — P7.4.4 named as the findings gate |
| Current status docs accurate | **MET** — README, DEVELOPMENT_STATUS, PROJECT_PLAN, optimization plan |
| Historical evidence clearly labelled | **MET** — historical reports untouched and referenced |
| Counts reconciled only when verifiable | **MET** — 138 liveness tests, 4,279 full-suite passes |
| No readiness overstatement | **MET** — calibration/real-world/production still NOT MET |

### Regression

| Criterion | Result |
|---|---|
| Targeted suites pass | **MET** — 138 and 437 |
| Full regression executed | **MET** — 4,279 passed / 1 failed / 43 skipped |
| New regressions investigated | **MET** — none; the only failure is the documented pre-existing one |
| Known baseline failure reported accurately | **MET** — unchanged, not repaired, not concealed |

---

## 20. Final checkpoint disposition and recommended next step

**Disposition: `COMPLETE WITH FINDINGS`.**

All four authorized items are complete and verified; the residual findings,
limitations and the two MEDIUM items are unchanged and recorded. This checkpoint
does **not** authorize calibration, real-world testing, optimization, enablement
or deployment, and it does not authorize P7.4.6.

**Recommended next step (proposal only).** The blocking item is **`OD-03` (timing
policy)**: no threshold set can be judged admissible until the gap bound and the
three-frame-in-window constraint are tied to a measured frame period. A sensible
order is:

1. owner decisions `OD-01`…`OD-12` recorded (most now have a concrete outcome from
   this checkpoint, except `OD-03`, `OD-04`, `OD-06`–`OD-09`, `OD-12`);
2. a calibration-protocol approval checkpoint that changes no code;
3. calibration execution on authorized data;
4. only then any enablement discussion (F-06).

Calibration readiness remains **NOT MET**, and liveness remains **disabled by
default, uncalibrated, and unverified on real faces**.

---

**End of report — P7.4.5 `COMPLETE WITH FINDINGS`.**
