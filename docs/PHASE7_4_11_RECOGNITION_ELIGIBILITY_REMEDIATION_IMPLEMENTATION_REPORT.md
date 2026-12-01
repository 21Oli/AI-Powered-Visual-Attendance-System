# Phase 7 — P7.4.11 Recognition Eligibility Remediation Implementation

**Project:** AI-Powered Visual Attendance System
**Phase:** 7 — Advanced Liveness & Optimization
**Checkpoint:** P7.4.11 — Recognition Eligibility Remediation Implementation
**Date:** 2026-11-30
**Executor:** Freebuff
**Scope:** implement, test, verify and document authoritative PostgreSQL employee eligibility for live recognition and attendance
**Predecessors:** P7.4.8 review · P7.4.9 authority review · P7.4.10 remediation design · P7.4.10a decision record · P7.4.10b owner approvals · P7.4.10c mid-run policy closure

> **No production-readiness claim.** This checkpoint implements approved policy and proves it with deterministic, injected tests. It does **not** claim real-camera validation, scientific calibration, FAR/FRR, spoof robustness, or production readiness. No camera was opened, no biometric data was read, no PostgreSQL server was contacted for a measurement, and no performance figure here is a real database latency.

---

## 1. Verdict

**`PASS WITH FINDINGS`**

Every implementation criterion in P7.4.11 §17 is met: PostgreSQL is the sole current active-status authority, the batch lookup exists and replaced the per-candidate loop, the three approved timeouts are enforced (not merely declared), there is no fallback/no retry/no cross-call cache, both gates revalidate, live DB-less startup refuses, the environment-DSN wiring defect (F-P7410-01) is fixed, and mid-run failures reject the frame, invalidate temporal **and** liveness evidence, keep the loop alive, and emit sanitized feedback.

**Findings carried open (none are regressions):**

| ID | Severity | Finding |
|---|---|---|
| **F-P7411-01** | Low | The owner approved "configurable with validated bounds" but specified **no numeric range**. Only structural invariants are enforced (positive, finite, statement ≤ total, connect ≤ total). No upper bound was invented. |
| **F-21 / Phase 6 F3** | Low | The pre-existing full-suite failure (`test_cli_refuses_a_wrong_target_before_connecting`) is unchanged and unrelated (§15). |
| **F-P7411-02** | Info | No real PostgreSQL timing was measured; the 3 s budget versus the ~333 ms temporal window is analysed structurally, not empirically (§12). |
| **F-P7411-03** | Info | `AttendanceEngine(active_status=None)` still delegates gating upward (documented pre-P7.4.11 contract). Every wired path — live loop, durable live loop, API operator path — supplies an authority; a future guard could make `None` a startup error. |

---

## 2. Preflight

| Item | Value | Evidence |
|---|---|---|
| Branch | `main` (tracking `origin/main`) | `git rev-parse --abbrev-ref HEAD` (`EXECUTED`) |
| HEAD | `9f5d759d88f78ed144764b2a512157c8517d924f` | `git rev-parse HEAD` (`EXECUTED`) |
| `git status` before work | 0 staged, 0 modified, **3 untracked** docs | `git status --porcelain` (`EXECUTED`) |
| P7.4.10 design | present (`docs/PHASE7_4_10_RECOGNITION_ELIGIBILITY_REMEDIATION_DESIGN.md`) | `ls` (`VERIFIED`) |
| P7.4.10a record | present, 9/9 decisions `OWNER-APPROVED` | `grep -c` → **9** (`VERIFIED`) |
| P7.4.10b report | present | `ls` (`VERIFIED`) |
| P7.4.10c report | present | `ls` (`VERIFIED`) |
| F-P7410B-01 | **POLICY RESOLVED — IMPLEMENTATION UNVERIFIED** | `grep` (3 occurrences) (`VERIFIED`) |
| Approved timeouts | 2 s / 250 ms / 3 s recorded in the record (§7.5, §16.4) | `grep` (`VERIFIED`) |
| DB-less refusal policy | D-P7410-08 recorded (§16.5) | (`VERIFIED`) |
| Pre-existing changes preserved | yes — nothing reverted, deleted or cleaned | (`VERIFIED`) |

**No stop condition was triggered**: no approval missing or contradictory; no decision-record drift; the P7.4.10c report exists; no migration or schema change was required; the approved timeouts were enforceable with the existing connection layer; the work stayed inside scope; no timeout bound had to be invented (see F-P7411-01, which reports the gap rather than filling it).

**Pre-edit source hashes** were taken from `HEAD` (the tree was clean, so they are the reviewed baseline) — `src/face_recognition.py` `18e6a167…`, `src/attendance.py` `8b66c8b8…`, `src/db.py` `6b180afb…`, `src/employee_repository.py` `17d13868…`, `src/api_service.py` `2377ec3c…`, `src/integration_demo.py` `db9f9b32…`, `tools/benchmark_cv_pipeline.py` `51bb6790…`, `DB_DESIGN.md` `e70b4bf4…`, and the five affected test modules (`d2ade49b…`, `28b359cc…`, `dec4c5ab…`, `7abc524…`, `92fe2afe…`, `196abcd3…`). They match the hashes recorded in P7.4.10b/§11.1, so **no source drift** had occurred.

---

## 3. Decisions verified

| Decision | Verified in code / docs |
|---|---|
| **D-P7410-01** PostgreSQL is the sole current active-status authority | `face_recognition._is_eligible` requires `db_active is True`; the manifest's `is_active` is type-checked and ignored |
| **D-P7410-02** disagreement rules | DB active + manifest inactive → eligible; DB inactive → ineligible; corrupt/missing enrollment stays fail-closed |
| **D-P7410-03** typed fail-closed posture | `EligibilityUnavailable` (never `False`, never "unknown", never "no candidates"); no fallback, no retry |
| **D-P7410-04** timeouts 2 s / 250 ms / 3 s, configurable, no retries | `EligibilityTimeouts` defaults; `open_connection(connect_timeout=…, statement_timeout_ms=…)`; total budget enforced *during* the call |
| **D-P7410-05** both gates | recognition filter + `AttendanceEngine._refuse_inactive` at the mutation boundary; accept residual race (documented) |
| **D-P7410-06** primary only | no replica path added |
| **D-P7410-07** no cross-call cache | one snapshot per decision; service stores no status; proven by `test_no_state_is_retained_between_calls` and `test_no_snapshot_is_cached_across_decisions` |
| **D-P7410-08** DB-less live refusal | `run_live` aborts before opening a camera (test asserts zero camera opens) |
| **D-P7410-09** `DB_DESIGN.md` §9.1 | corrected premise + resolved divergence bullet |
| **P7.4.10c** mid-run policy | frame rejected, temporal **and** liveness evidence reset, loop continues, sanitized status, fresh evidence required, no attendance call, no retry, no fallback |

---

## 4. Implementation summary

| File | Change | Why |
|---|---|---|
| `src/eligibility.py` | **new** (415 L) — `EligibilityUnavailable`, `EligibilityInputError`, `EligibilityTimeouts`, `EligibilityService`, `open_postgres_eligibility` | One typed, sanitized, bounded batch authority shared by both gates |
| `src/employee_repository.py` | + `active_status(employee_ids)` and `_ACTIVE_STATUS_SQL` | One parameterized `= ANY(%s)` statement for the whole candidate set |
| `src/db.py` | + `resolve_dsn()`, + optional `connect_timeout` / `statement_timeout_ms` on `open_connection` | Bounded waits that travel with one connection only; a single resolution rule callers can ask without reading `AppSettings.database_url` |
| `src/face_recognition.py` | per-ID `active_lookup` → batch `active_status_lookup`; one snapshot per decision; DB-authority eligibility; manifest status ignored | D-P7410-01/02/03/07 and the N-per-candidate defect |
| `src/attendance.py` | `active_lookup` → batch `active_status`; `_refuse_inactive` refuses inactive **and** nonexistent, and propagates typed unavailability before any mutation | D-P7410-05 revalidation at the mutation boundary |
| `src/integration_demo.py` | live: DB-less startup refusal, authority wired into recognizer + both engine constructions, mid-run failure handling; smoke: explicit in-memory authority double | D-P7410-08, P7.4.10c, and F-P7410-01 |
| `src/api_service.py` | operator engine's authority became the batch contract (answers for the one ID it is asked about) | keep one engine code path |
| `tools/benchmark_cv_pipeline.py` | injected synthetic authority for its own fixture employees | benchmark measures CV cost, not eligibility |
| `DB_DESIGN.md` | §9.1 corrected (premise + divergence bullet) | D-P7410-09 |
| tests (5 modified, 3 new, 1,544 new lines) | contract updates + new suites | §11 |

**Contracts changed (deliberate, coherent, no legacy fallback left):**

* `FaceRecognitionService(active_lookup: Callable[[str], bool])` → `active_status_lookup: Callable[[Sequence[str]], Mapping[str, bool]]`, called **once** per decision.
* `AttendanceEngine(active_lookup=…)` → `AttendanceEngine(active_status=…)`, same batch shape.
* `open_connection(dsn)` gained **optional** keyword bounds; existing calls are byte-identical in behaviour.
* `run_live(..., eligibility=None)` — a composition/injection seam, **not** an operator bypass flag (there is no CLI flag, and `None` means "build the real service or refuse").

---

## 5. Batch lookup architecture

```
recognition decision
  └── FaceRecognitionService.recognize
        └── active_status_lookup(all candidate IDs)        ← ONE call
              └── EligibilityService.active_status
                    └── EmployeeRepository.active_status
                          └── SELECT employee_id, is_active
                              FROM employee WHERE employee_id = ANY(%s)
```

| Property | Value |
|---|---|
| Connections per recognition decision | **1** (0 when the candidate set is empty) |
| Statements per recognition decision | **1** |
| Connections per attendance decision | **1** (the boundary revalidation, VERIFIED frames only) |
| Per-employee round trips | **none** — asserted by `test_one_connection_and_one_statement_for_many_ids` |
| Parameterization | bound array parameter; SQL is static text (`test_query_is_parameterized_never_interpolated`) |
| Missing IDs | absent from the mapping — never silently `False`; both are ineligible at the call sites |
| Empty input | no connection, no statement (`test_empty_input_never_opens_a_connection`) |
| Failure | whole batch fails closed; no partial authorization (`test_batch_failure_is_atomic`) |
| Snapshot lifetime | one decision; discarded immediately; nothing cached |
| Read mode | repository composed `read_only=True` (server-enforced by its existing contract) |

---

## 6. Timeout enforcement

| Layer | Approved value | Mechanism | Test |
|---|---|---|---|
| Connect | **2 s** | libpq `connect_timeout=2` in *this* connection's conninfo | `test_bounds_travel_with_the_connection_conninfo` |
| Statement | **250 ms** | session `options='-c statement_timeout=250'` on *this* connection only | same test |
| Total budget | **3 s** | daemon worker + `join(remaining)` on a monotonic deadline; a late result is discarded | `test_total_budget_is_enforced_while_the_lookup_runs`, `test_a_late_result_is_discarded` |

* The budget is enforced **while the lookup runs** — the service returns at the deadline, not after the reader returns.
* A late result cannot authorize anything: the timed-out frame raises `EligibilityUnavailable` and the live loop discards it.
* No automatic retry exists anywhere: one attempt per frame (asserted).
* Bounds never persist beyond the eligibility connection — `connect_timeout` is per-connect and `statement_timeout` is a session setting; `test_no_bounds_by_default` proves unrelated connections are unaffected.
* Configuration: `EligibilityTimeouts` (frozen, validated) with the approved defaults. **No numeric upper bound was invented** (F-P7411-01).

---

## 7. Recognition eligibility behaviour matrix

| Database status | Manifest | Integrity checks | Outcome |
|---|---|---|---|
| active | active | pass | **eligible** |
| active | **inactive** | pass | **eligible** (D-P7410-02 — `test_database_active_wins_over_inactive_manifest`) |
| active | present but corrupt/contradictory | fail | **raises** `ManifestIntegrityError` (fail closed) |
| **inactive** | any | not consulted | **ineligible** (`test_database_inactive_is_excluded`) |
| **absent** (nonexistent) | any | not consulted | **ineligible** (`test_nonexistent_database_employee_is_ineligible`) |
| not looked up (no authority) | any | — | **raises** `EligibilityUnavailable` (`test_no_authority_configured_refuses_to_decide`) |
| lookup failed/timed out | any | — | **raises** `EligibilityUnavailable`; whole decision fails (`test_authority_failure_fails_the_whole_decision`) |

Ineligible candidates are excluded from the candidate set (never returned as a decision), so an all-ineligible set yields `NO_CANDIDATES` — never a "recognized but denied" identity, and never manifest-derived eligibility.

---

## 8. Attendance revalidation

`AttendanceEngine._refuse_inactive` calls the authority with `(employee_id,)` immediately before the check-in/check-out policy gates:

| Case | Result | Side effects |
|---|---|---|
| active | proceeds to the existing attendance rules | unchanged policy |
| inactive | `INACTIVE_EMPLOYEE`, `event=None` | **none** (no anchor, no open-session marker) |
| nonexistent | `INACTIVE_EMPLOYEE`, `event=None`, reason says "does not exist" | **none** |
| authority unavailable | `EligibilityUnavailable` propagates **before** mutation | **none** |
| non-mapping / non-bool answer | `AttendanceInputError` | **none** |

Verified by `tests/test_attendance_eligibility_gate.py` (10 tests), including the check-out path and the operator-authorized path (`decision.reason_code == "employee_inactive"` with empty anchor maps).

**Accepted residual race (documented, not claimed atomic):** the status read and the durable attendance append are separate stores. An employee deactivated between the two can still have one event recorded. No cross-store atomicity is claimed anywhere; it is stated in the engine docstring and here.

---

## 9. Integration wiring

* `run_live` resolves the authority **before any hardware acquisition**:
  `resolve_dsn(settings.database_url)` → explicit DSN, else `ATTENDANCE_DATABASE_URL` re-read now. **It never gates on `settings.database_url`** (that was F-P7410-01).
* Unresolvable DSN → loud `ABORTED` message naming `ATTENDANCE_DATABASE_URL`, `return 0`, **no camera open** (`test_live_refuses_to_start_without_an_authoritative_source`).
* The one authority instance reaches **both** gates: `active_status_lookup=` on the recognizer and `active_status=` on the (durable and non-durable) attendance engines (`test_one_authority_reaches_recognition_and_the_attendance_boundary`, `test_durable_mode_wires_the_attendance_boundary_too`).
* Environment-configured DSN with `AppSettings().database_url is None` → the real service is built from the environment (`test_environment_dsn_is_honoured_when_settings_field_is_none`, which asserts the service is constructed with `dsn=None` and the refusal branch is not taken).
* No operator bypass flag exists; no offline mode; no new secret-bearing variable is introduced (the existing `ATTENDANCE_DATABASE_URL` is only *read*, never printed).
* Smoke mode injects an explicit in-memory double, documented as a fixture-only authority — live mode never uses it.

---

## 10. Mid-run failure behaviour (P7.4.10c)

On `EligibilityUnavailable` inside the live loop:

1. the frame is **rejected** (`recognition = None`; no branch, no unknown-face observation, no attendance call);
2. `verifier.reset()` clears the streak **and** the evidence window; `liveness.reset()` clears liveness state and the track id;
3. the loop **continues** to the next frame;
4. a sanitized line is printed: `[frame N] eligibility unavailable: frame rejected, temporal/liveness evidence reset, session continues (EligibilityUnavailable)` — class name only, no DSN/SQL/ID/exception text;
5. no retry for that frame; no manifest fallback;
6. recovery requires a fresh successful lookup **and** fresh evidence, because all prior evidence is gone.

A summary line reports the outage count and restates the recovery rule.

**Timing analysis (structural, not measured).** The temporal window is 10 frames (~333 ms at 30 fps) but the approved budget is 3 s. The loop is synchronous: while a lookup runs, no frame is processed and no evidence accumulates, so a slow result cannot extend a window or retroactively authorize an earlier frame. The frame a lookup authorizes is the frame that was just captured, and its status check happens **after** that capture (the only possible order). On failure the evidence is discarded entirely, so no pre-outage evidence can bridge the outage. This is the narrowest safe integration; no policy was weakened. Real timing is **NOT MEASURED** (F-P7411-02).

---

## 11. Tests

### 11.1 Exact commands

```
# targeted, before the full run
.venv/Scripts/python.exe -m pytest -q tests/test_face_recognition.py \
    tests/test_attendance_engine.py tests/test_operator_checkout.py \
    tests/test_enrollment_bridge.py tests/test_db.py tests/test_employee_repository.py

.venv/Scripts/python.exe -m pytest -q tests/test_integration_demo.py \
    tests/test_liveness_live_wiring.py tests/test_run_integration_demo_cli.py \
    tests/test_durable_live_mode.py

# new suites
.venv/Scripts/python.exe -m pytest -q tests/test_eligibility_service.py \
    tests/test_attendance_eligibility_gate.py tests/test_live_eligibility_wiring.py

# full suite
.venv/Scripts/python.exe -m pytest -q
```

### 11.2 Results

| Run | Result |
|---|---|
| Baseline, before any edit | **1 failed, 4,279 passed, 43 skipped** in 448.47 s (failure = F-21 / Phase 6 F3) |
| New suites (3 files, 69 tests) | **69 passed** |
| Targeted affected suites | green after the contract updates (§11.3) |
| Full suite, after the changes | **1 failed, 4,354 passed, 43 skipped** in 268.54 s — the single failure is F-21 / Phase 6 F3, the pre-existing, declared one |
| Attendance-path suites re-run after the final docstring edit | **145 passed** |

### 11.3 Tests changed and why

| File | Change |
|---|---|
| `tests/test_face_recognition.py` | helper now injects a batch authority; the obsolete "manifest inactive excludes" cases were replaced by the D-P7410-02 matrix, plus new cases for nonexistent IDs, no authority, authority failure, one-call-per-decision and no-cross-decision-cache |
| `tests/test_attendance_engine.py` | batch `active_status` doubles (3 call sites) |
| `tests/test_operator_checkout.py` | batch `active_status` doubles (2 call sites) |
| `tests/test_enrollment_bridge.py` | recognizer now takes an authority |
| `tests/test_integration_demo.py` | live wiring test injects an authority; the attendance double accepts the new keyword; the inactive-employee case now drives the authoritative path |
| `tests/test_liveness_live_wiring.py` | live wiring tests inject an authority (3 call sites) |

**No assertion was weakened.** Two tests changed *semantics* because the approved policy changed the semantics: "manifest inactive ⇒ ineligible" became "database inactive ⇒ ineligible" (and "database active beats an inactive manifest"). The security-relevant assertions (fail closed, no event on refusal, no state mutation) were strengthened, not relaxed.

### 11.4 Newly introduced failures

**None.** Every failure encountered during this checkpoint was a stale expectation of the pre-P7.4.11 contract, a missing test double capability (`is_open`, `load_events`, `**kwargs`), or a fake detector lacking landmarks; each was repaired within authorized test scope and re-run.

---

## 12. Performance and timing

| Measurement | Value | Class |
|---|---|---|
| Connections per recognition decision | 1 (0 for an empty candidate set) | **EXECUTED** (scripted factory counts) |
| Statements per recognition decision | 1 | **EXECUTED** |
| Connections per attendance decision | 1 | **EXECUTED** |
| Candidate counts exercised | 1–3 per batch | **EXECUTED** |
| Batch elapsed time | not measured as latency — only budget *enforcement* is tested | **NOT MEASURED** |
| Total-budget enforcement | returns at the deadline (≈50 ms budget in the test, reader sleeping 200 ms) | **EXECUTED** (deterministic) |
| Late-result discard | proven (lookup finishing after the deadline is never used) | **EXECUTED** (deterministic) |
| Recognition-path overhead attributable to eligibility | one round trip per decision; no wall-clock figure | **NOT MEASURED** |
| Attendance-boundary overhead | one round trip per VERIFIED frame; no wall-clock figure | **NOT MEASURED** |
| Real PostgreSQL latency | none — no server was contacted | **NOT MEASURED** |
| Real camera pipeline | none — no camera was opened | **NOT TESTED** |

**Budget versus the liveness window.** The approved total budget (3 s) is ~9× the temporal evidence window (10 frames ≈ 333 ms at 30 fps). The structural consequence is analysed in §10: the loop is synchronous, so a slow lookup cannot extend a window, and a failed lookup discards all evidence. **No claim is made that a 3 s database delay is comfortable in a live pipeline** — that needs a real measurement with a real server, which this checkpoint did not perform.

---

## 13. Documentation

| File | Section | Change |
|---|---|---|
| `DB_DESIGN.md` | §9.1 | corrected premise (PostgreSQL is the sole current active-status authority; the manifest is enrollment/integrity metadata), disagreement rules, fail-closed + timeout policy, both gates, residual race, implementation map; the stale "divergence window exists" bullet is marked resolved |
| `src/eligibility.py` | module docstring | the policy it implements, trust/privacy rules, timeout policy |
| `src/face_recognition.py` | module docstring + `_is_eligible` / `_resolve_active_snapshot` | batch authority, DB-only status, no fallback |
| `src/attendance.py` | module docstring + `_refuse_inactive` | boundary revalidation, nonexistent refusal, residual race |
| `src/db.py` | `resolve_dsn`, `open_connection` | single resolution rule, bounded waits |
| `src/integration_demo.py` | `run_live` docstring | DB-less refusal, injection seam, mid-run behaviour |
| this report | — | checkpoint record |

No unrelated documentation was rewritten; `ARCHITECTURE.md`, `DEVELOPMENT_STATUS.md` and `CHANGELOG.md` were deliberately left untouched (the checkpoint protocol records status in `docs/`, and this checkpoint's scope did not require a changelog entry).

---

## 14. Findings

| ID | Status | Detail |
|---|---|---|
| **F-P749-01** (High) | **RESOLVED IN CODE, NOT BEHAVIOURALLY VERIFIED** | The manifest is no longer an active-status authority; DB failure fails closed. Behavioural confirmation still needs a real enrolled employee, matching face, and a running camera loop. |
| **F-P7410-01** (High) | **RESOLVED** | `resolve_dsn()` + wiring that never gates on `settings.database_url`; proven by two tests |
| **F-P7410-02** (High) | **RESOLVED** | connect/statement bounds reach the driver; total budget enforced during the call |
| **F-P7410-03** (Medium) | **RESOLVED** | `active_status` batch, one statement per decision |
| **F-P7410B-01** | **POLICY RESOLVED — IMPLEMENTATION NOW DEMONSTRATED (deterministic)** | frame rejected, both evidence stores reset, loop continues, sanitized output, no attendance call, no retry, fresh evidence required |
| **F-P7410A-05** | **POLICY + ENFORCEMENT IMPLEMENTED, UNMEASURED** | the 3 s budget is enforced; no real latency measurement |
| **F-P7411-01** | **NEW — OPEN (Low)** | no owner-approved numeric upper bound for the configurable timeouts; only structural invariants enforced |
| **F-P7411-02** | **NEW — INFO** | no real PostgreSQL timing; budget-vs-window analysis is structural |
| **F-P7411-03** | **NEW — INFO** | `active_status=None` still delegates gating upward on the engine; every wired path supplies an authority |
| **F-21 / Phase 6 F3** | **OPEN — unchanged** | see §15 |

---

## 15. Known historical failure (carried forward accurately)

`tests/test_provision_negative_schema_cases.py::test_cli_refuses_a_wrong_target_before_connecting`

* Documented in `docs/PHASE6_DOCKER_DEPLOYMENT.md` (~line 799) as **Phase 6 F3**, restated in Phase 7 as **F-21** (P742-05), severity **LOW**, status **OPEN**, explicitly *independent of Phase 7*.
* **Failed in the baseline run of this checkpoint, before any edit** (1 failed, 4,279 passed, 43 skipped), and it is **not** a P7.4.11 regression.
* This checkpoint did **not** modify that test, the provisioning CLI, or any code path it exercises. It is **not** claimed as resolved.
* Its disposition remains owner decision OD-09 (repair expectation vs repair CLI branch vs formally accept); nothing here presumes which.

---

## 16. Privacy / security review

| Check | Result |
|---|---|
| DSNs, credentials, tokens in code, logs or reports | **none** — exception text is never copied into an eligibility message; only the exception *type name* appears (`EligibilityUnavailable(... underlying exception type: X)`), verified by `test_reader_failure_is_typed_and_sanitized` and `test_sanitized_message_has_no_identifier_or_sql` |
| Employee identifiers in operator output | **none** in the eligibility path; the mid-run line prints a frame index, a class name and fixed wording (test asserts `EMP-0042` and the DSN are absent) |
| SQL text exposure | **none** — static SQL, bound parameters; the sanitizer strips the message body |
| Biometric data | **none read, none written, none logged** |
| Camera | **not opened in any test**; the refusal test asserts zero camera opens |
| Attendance/audit journal | **not modified**; the durable wiring test uses an empty in-memory double |
| New secrets or environment variables | **none introduced** — `ATTENDANCE_DATABASE_URL` is only *read* |
| Bypass flags | **none** — no CLI flag, no operator switch, no offline mode |
| Loopback posture | unchanged (no host/bind change) |
| Read-only enforcement | the eligibility repository is composed `read_only=True` (server-enforced by its existing contract) |

---

## 17. Git status

**No Git mutation occurred**: no `add`, `commit`, `push`, `pull`, `fetch`, `switch`, `checkout`, `reset`, `stash`, `clean`, `rebase` or `amend`. The tree holds only working-tree changes.

```
 M DB_DESIGN.md
 M src/api_service.py
 M src/attendance.py
 M src/db.py
 M src/employee_repository.py
 M src/face_recognition.py
 M src/integration_demo.py
 M tests/test_attendance_engine.py
 M tests/test_enrollment_bridge.py
 M tests/test_face_recognition.py
 M tests/test_integration_demo.py
 M tests/test_liveness_live_wiring.py
 M tests/test_operator_checkout.py
 M tools/benchmark_cv_pipeline.py
?? docs/PHASE7_4_10A_ELIGIBILITY_AUTHORITY_DECISION_RECORD.md
?? docs/PHASE7_4_10B_OWNER_DECISION_RESOLUTION_REPORT.md
?? docs/PHASE7_4_10C_MIDRUN_ELIGIBILITY_FAILURE_POLICY_CLOSURE.md
?? docs/PHASE7_4_11_RECOGNITION_ELIGIBILITY_REMEDIATION_IMPLEMENTATION_REPORT.md
?? src/eligibility.py
?? tests/test_attendance_eligibility_gate.py
?? tests/test_eligibility_service.py
?? tests/test_live_eligibility_wiring.py
```

**0 staged.** The three pre-existing untracked checkpoint documents are preserved unmodified.

### 17.1 Hashes (pre-edit → post-edit)

| File | Pre-edit SHA-256 (HEAD) | Post-edit SHA-256 |
|---|---|---|
| `src/face_recognition.py` | `18e6a167c7a1fde131e43c8cb5004550f31ddd2b1354ca70047dc6d0a97dd87e` | `c5ce8d15f66bc327f035010e5b7cd482702f5617aea9d4cfb15b5b3f9b2be5f9` |
| `src/attendance.py` | `8b66c8b8abb0bd128b18223a6f76f97720d304eb5319e1048c888a3a0851b2e2` | `0563a367ab0c5ead1906d8a50cf01258c4be4d9e8b92f57a34905c8b79007d4b` |
| `src/db.py` | `6b180afbb4f401f53aa673c8fcbbed01c983e0b810ae69158377c8881e48dbdd` | `576298b10e4ea3747237064408670a6d7ff6bbf2ce7bea2032cdc3fc843c92ea` |
| `src/employee_repository.py` | `17d138689986154467b7a6d9d0ee4c94519231b84b1da4721d5816c5c0348a8a` | `78ad1ea5c172a971341f9a06c3d414d0b9c3212d677b71ec5e27f7cbc0f89b59` |
| `src/api_service.py` | `2377ec3c47559200757974208eca6df40bc6ca8594777e27baaa6bbc5abea37f` | `a566959c88eca5bbc060bc894880cb80df782e98d0c84eb8179a34c7d9fe4de4` |
| `src/integration_demo.py` | `db9f9b32efc432a6c88827236d450bf6e9e33a7ce63da73a83363778c8365c04` | `dcd2b610d50e65295a8d02e9c431669dc2896592e0f5f12d3b3805c7bdc2a150` |
| `DB_DESIGN.md` | `e70b4bf4c1fbfb76b57f1f52839c8ae1ecc58d7ddfb7d585f7c572baf301a31b` | `5f78e4ab234283b306ef3b28377759381dd189578656382dbab7bb2d862b4566` |
| `tools/benchmark_cv_pipeline.py` | `51bb6790f02f964f65097bf521cf9a2bb6e0601c9cb0a9dfc47a0ec6a1f8332d` | `4515f0e5f364941f666c34d11a682d896bd658844fcf5391e1881cca477ac674` |
| `tests/test_face_recognition.py` | `dec4c5ab9a0f1435e544ae11e6b10150a87689514a8c5ec27e4ea9d6c9931267` | `8e1c4bb6c2d46e2eab443b1d40463e76149af4178361f86a2e89d06235f523f6` |
| `tests/test_attendance_engine.py` | `d2ade49b3d81fcc8e2bea27b3bd472e2e23789130c2c946b57d91e26ab3e497c` | `fae7986977f97eded2c4ddfea5892236b10399468a88466c1fba4bfd4ba5fa6e` |
| `tests/test_operator_checkout.py` | `196abcd3f066d706385ecdfb55a66add1067d7e33f8e763140b5b4ee022dc3b6` | `1dfb1a1d6d771e4824b82e2dc105396d7559eb8751b49809244d37aa052acc5e` |
| `tests/test_enrollment_bridge.py` | `28b359cce74cd946b0dfbc059a5beca6c698379fd84c4fa4c88668a0abf3ee32` | `351db9e2c7c8ff6e6da60da7bc1ffe24d7c25557b0effcf9e82632b3b941f540` |
| `tests/test_integration_demo.py` | `7abc524c28065a2f44b6380d39a629a2c2bbffa20a920496bcd60ffb38d96b59` | `dc0d8e679d5427be82125ec85ad6deb0b100503f993ed8887bb2357dc63ce1d6` |
| `tests/test_liveness_live_wiring.py` | `92fe2afe3b945a983fbf10ea62fb88175021b9203a1638dc99d3a884ddf2107a` | `1aaad9f96dd18ad5a83e5a709167ee1366a33611292ba1851fed026cee11b282` |

### 17.2 New files

| File | Lines | SHA-256 |
|---|---:|---|
| `src/eligibility.py` | 415 | `854590c6f126132d4b950de9829c985472a84563a7520ba7f583740c6ad55973` |
| `tests/test_eligibility_service.py` | 468 | `e1c7980302d158ba7974d2d30be9ea383dad142e572fdc9b3b79c2ee10b83125` |
| `tests/test_attendance_eligibility_gate.py` | 218 | `045cb3539557a9b1885845761a17781358be001e736b4e4d4292824182a2891b` |
| `tests/test_live_eligibility_wiring.py` | 443 | `e34c030cb0dca60a01d358251f3212088f00946ebe107ba6f73efe7af4570a20` |

---

## 18. Evidence classifications

| Label | Applied to |
|---|---|
| **EXECUTED** | the pytest runs (§11); `git rev-parse` / `git status`; `sha256sum` pre- and post-edit; `git show HEAD:` for baseline hashes; `compileall`; greps for leftover hooks, conflict markers and whitespace |
| **VERIFIED** | nine owner approvals still `OWNER-APPROVED`; F-P7410B-01 policy-resolved; approved timeout values transcribed unchanged; pre-edit hashes match the reviewed baseline (no source drift); documentation matches the implemented contracts; no per-ID eligibility hook remains |
| **SOURCE-REVIEWED** | every modified module read around each edit; the live loop's failure path, the engine's gate position relative to policy gates and mutations, the connection scope's read-only enforcement |
| **NOT TESTED** | real camera behaviour; real PostgreSQL connectivity; real-model recognition; any multi-process deployment |
| **NOT MEASURED** | database latency, batch round-trip time, recognition-path overhead, attendance-boundary overhead, outage frequency, calibration |
| **PROPOSED** | the V23–V28 verification rows recorded in the decision record's §17.7 (implemented here as deterministic tests, still not a production measurement) |

Owner approval is policy, not implementation evidence; implementation evidence here is deterministic test behaviour only.

---

## 19. Completion gate

| P7.4.11 §17 criterion | Status |
|---|---|
| PostgreSQL is the sole current active-status authority | **MET** |
| Batch eligibility lookup works | **MET** |
| No N-per-candidate connection/query pattern remains | **MET** |
| Approved timeouts are enforced (2 s / 250 ms / 3 s) | **MET** (enforcement; latencies unmeasured) |
| No automatic retries | **MET** |
| No cross-call cache | **MET** |
| Recognition eligibility is fail-closed | **MET** |
| Manifest disagreement follows approved rules | **MET** |
| Attendance boundary revalidates eligibility | **MET** |
| Attendance refusal has no side effects | **MET** |
| Live DB eligibility correctly wired | **MET** |
| DB-less startup refuses | **MET** |
| Environment-DSN wiring defect resolved (F-P7410-01) | **MET** |
| Mid-run failures reject the current frame | **MET** |
| Temporal/liveness evidence reset on failure | **MET** |
| Camera loop continues | **MET** |
| Operator warnings sanitized | **MET** |
| Recovery requires fresh eligibility and fresh evidence | **MET** |
| Directly affected tests pass | **MET** |
| Full-suite results accurately reported | **MET** (declared F-21 failure carried, not claimed fixed) |
| Documentation matches implementation | **MET** |
| No unrelated changes | **MET** (one benchmark tool + one design doc, both required by the contract change) |
| No Git mutation | **MET** |
| Report created and validated | **MET** |

**Gate: P7.4.11 implementation and test criteria are met for the deterministic scope proven here.** The verdict remains `PASS WITH FINDINGS` because F-P7411-01 (no approved numeric timeout range), F-P7411-02 (no real database timing), and the pre-existing F-21 failure remain open, and because real-camera/hardware behaviour was outside this authorization.

---

## 20. Recommended next checkpoint

**Recommendation only — nothing here is authorized, and no later Phase 7 checkpoint was started.**

1. **Owner decision on the configurable timeout range** (F-P7411-01): approve numeric bounds for `connect_seconds`, `statement_timeout_ms` and `total_seconds`, or confirm that structural validation alone is sufficient. Until then the defaults are the approved values and no ceiling is enforced.
2. **A measurement checkpoint with a real PostgreSQL server** (F-P7411-02): measure batch round-trip latency against the ~333 ms temporal window under normal and degraded conditions, and confirm the 3 s budget is usable in a live pipeline. This requires explicit authorization to contact a database.
3. **Then** real-camera behavioural confirmation of F-P749-01 and of the mid-run path (frame rejection, evidence reset, sanitized operator status) on hardware — a separate authorization, since it involves camera and biometric data.
4. **F-21 / Phase 6 F3** remains an owner decision (OD-09) with no Phase 7 dependency.
