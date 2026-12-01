# Phase 7 — P7.4.10a Eligibility Authority Decision Record

**Project:** AI-Powered Visual Attendance System
**Phase:** 7 — Advanced Liveness & Optimization
**Checkpoint:** P7.4.10a — Recognition Eligibility Authority Decision Record
**Mode:** READ-ONLY DECISION DOCUMENTATION
**Date:** 2026-11-30
**Executor:** Freebuff
**Predecessor:** P7.4.10 — Recognition Eligibility Remediation Design (`COMPLETE WITH FINDINGS`)
**Predecessor:** P7.4.9 — Recognition Eligibility Authority Review (`COMPLETE WITH FINDINGS`)
**Re-authorization:** second issue of this checkpoint, re-baselined to `9f5d759d…` (first issue stopped at preflight, `BLOCKED`, no files changed)
**Amended:** P7.4.10b — Owner Decision Resolution & Approval Record, 2026-11-30. All nine decisions are now recorded `OWNER-APPROVED`; see §16 for the amendment, the field-level change list, and the preserved P7.4.10a statuses.
**Further amended:** P7.4.10c — Mid-Run Eligibility Failure Policy Closure, 2026-11-30. F-P7410B-01 is now resolved as an **owner-approved policy decision** (mid-run eligibility failure behaviour, including mandatory temporal/liveness evidence invalidation); see §17. Implementation remains **unverified**.

> **Document contract.** This record documents decisions; it does not make them. Every statement about existing code is `SOURCE-VERIFIED` (read at the hashes in §5). Every engineering position is labelled `ENGINEERING-RECOMMENDATION`. Every owner position is one of `OWNER-APPROVED`, `OWNER-REJECTED`, `PENDING`, `DEFERRED`.
>
> **Amendment notice (P7.4.10b).** As delivered by P7.4.10a, this record documented **zero** approvals: all nine decisions were `PENDING` with owner decision `NOT PROVIDED` and evidence `NONE`. P7.4.10b §3 supplies explicit owner approvals for all nine. Those prior statuses remain recorded verbatim in §16.2 rather than being erased; the decision fields in §7, the summary in §6, the status table in §8.2 and the gate in §11 have been updated in place as P7.4.10b §4 authorizes.
>
> **Approval is not implementation.** An `OWNER-APPROVED` decision resolves policy. It implements no code, closes no source-level defect, proves no timeout enforcement, validates no camera timing, and performs no calibration. Findings that require code or measurement remain `OPEN` (§16.7).
>
> No test, benchmark, database query, camera, biometric or attendance access occurred in either checkpoint.

---

## 1. Checkpoint metadata

| Item | Value |
|---|---|
| Checkpoint | P7.4.10a — Eligibility Authority Decision Record |
| Authorization | decision-record preparation only; one new file; read-only (P7.4.10a) · decision resolution, in-place amendment + one new report (P7.4.10b) |
| Branch | `main` (`SOURCE-VERIFIED`) |
| HEAD | `9f5d759d88f78ed144764b2a512157c8517d924f` (`SOURCE-VERIFIED`) |
| Working tree | clean — 0 modified, 0 untracked, 0 staged (`SOURCE-VERIFIED`) |
| Target file | absent before creation (`SOURCE-VERIFIED`) |
| Decisions in scope | 9 (D-P7410-01 … D-P7410-09) |
| Owner-approved | **9** — all nine approved in P7.4.10b (§16). At P7.4.10a delivery: 0 |
| Owner-rejected | 0 |
| Pending | **0** — at P7.4.10a delivery: 9 |
| Deferred | 0 |
| Implementation authority | **`NOT AUTHORIZED`** — the policy gate is complete (§16.6), but P7.4.11 still requires its own owner authorization |
| Git operations | read-only inspection only (`rev-parse`, `status`, `log`, `diff`, `cat-file`, `ls-files`, `reflog`) |

**Scope boundary stated once:** as delivered (`P7.4.10a`), this document could unblock nothing by itself — it recorded that nothing was approved and what an approval would have to say. After the `P7.4.10b` amendment it records nine explicit approvals and their exact wording; it still authorizes no checkpoint.

---

## 2. Updated baseline and re-authorization evidence

### 2.1 Baseline change

| Item | Value | Evidence |
|---|---|---|
| Previous authorized baseline | `161d869adaae90b30020cf42de218b287fb87f02` | P7.4.9 / P7.4.10 metadata; re-authorization §2 |
| Current authorized baseline | `9f5d759d88f78ed144764b2a512157c8517d924f` | `git rev-parse HEAD` (`SOURCE-VERIFIED`) |
| Relationship | `161d869a` is a direct ancestor of `9f5d759d` | `git merge-base --is-ancestor` → true (`SOURCE-VERIFIED`) |
| Commits added | exactly 1 | `git reflog`: `9f5d759 HEAD@{0}: commit: feat(liveness): Enhance rejection handling and logging for policy violations` (`SOURCE-VERIFIED`) |
| Owner acknowledgement | recorded in re-authorization §2: *"Baseline change acknowledged: Yes"* | authorization text |
| Instruction | do not reset, restore, revert, rewrite or alter the previous commit | re-authorization §2 |

### 2.2 What the intervening commit contains

`git diff --name-status 161d869a..9f5d759` (`SOURCE-VERIFIED`): 3 modified top-level docs, 10 added Phase 7 documents, 1 modified plan, `src/integration_demo.py` and `src/liveness.py` modified, 3 test files modified, 1 test file added.

The commit **is** the previously-uncommitted delta against which P7.4.9 and P7.4.10 were performed. It therefore changes the commit boundary, not the reviewed content.

### 2.3 Why the previous attempt stopped, and why that was correct

The first issue of P7.4.10a recorded HEAD `9f5d759d` against an authorized `161d869a` and a clean tree against an authorized `8 modified · 12 untracked`, and stopped without creating the record, as its §2 required. This record inherits that preflight evidence rather than discarding it: no file changed in the stopped attempt, which is confirmed in §3 row 4.

### 2.4 Re-verification that no reviewed content drifted

| File in the commit range | Reviewed version equals committed version? | Evidence |
|---|---|---|
| `src/integration_demo.py` | **Yes** — 1,666 L, `db9f9b32…365c04`, identical to the P7.4.10 §3.1 hash | `sha256sum`; content hash matches P7.4.10 |
| `src/liveness.py` | Yes — outside the eligibility change surface | not re-hashed; not cited by any decision |
| `tests/*`, top-level docs, other Phase 7 docs | Yes — outside the eligibility change surface | not re-hashed; not cited by any decision |

**Conclusion (`DERIVED`, not an owner decision):** the nine decisions can be documented against `9f5d759d` with the same source facts P7.4.10 recorded, because every eligibility-cited file is byte-identical to its reviewed state.

---

## 3. Preflight

| # | Condition | Result | Evidence |
|---|---|---|---|
| 1 | Branch is `main` | **PASS** | `git rev-parse --abbrev-ref HEAD` → `main`; tracking `main...origin/main` |
| 2 | HEAD equals `9f5d759d88f78ed144764b2a512157c8517d924f` | **PASS** | `git rev-parse HEAD` → exact match |
| 3 | Working tree clean | **PASS** | `git status --porcelain` → empty; `--untracked-files=all` → empty |
| 4 | Previous attempt created no report or other change | **PASS** | target path absent on disk; `git ls-files` lists no `7_4_10A` path; tree clean |
| 5 | P7.4.10 report exists | **PASS** | 540 L / 52,722 B |
| 6 | P7.4.9 report exists | **PASS** | 475 L / 54,531 B |
| 7 | P7.4.10 SHA-256 equals `061e5fe0…88ead8` | **PASS** | exact match, §4 |
| 8 | P7.4.9 SHA-256 equals `26f1c140…4a34` | **PASS** | exact match, §4 |
| 9 | Target decision-record path absent | **PASS** | `ls` → *No such file or directory* |
| 10 | Nothing staged | **PASS** | `git diff --cached --name-only` → 0 |

No stop condition was triggered. Nothing was repaired, reverted, regenerated or rewritten.

---

## 4. Reference report hashes

| Document | Lines | Bytes | SHA-256 (measured) | Expected | Match |
|---|---:|---:|---|---|---|
| `docs/PHASE7_4_10_RECOGNITION_ELIGIBILITY_REMEDIATION_DESIGN.md` | 540 | 52,722 | `061e5fe09c325fea07450a86b1ac130245f38583b6a0af07c2b7c3b95d88ead8` | `061e5fe09c325fea07450a86b1ac130245f38583b6a0af07c2b7c3b95d88ead8` | **PASS** |
| `docs/PHASE7_4_9_RECOGNITION_ELIGIBILITY_AUTHORITY_REVIEW.md` | 475 | 54,531 | `26f1c14091d3ae327bcf8a4c3c500ed338836db52d07b814f0aaac8c95814a34` | `26f1c14091d3ae327bcf8a4c3c500ed338836db52d07b814f0aaac8c95814a34` | **PASS** |

Both reports are additionally tracked in `9f5d759d` (`git ls-files`), so their reviewed content is now committed as well as present on disk.

---

## 5. Source verification status

Hashes below are **full SHA-256 values**, measured in this checkpoint and compared to the values P7.4.10 §3.1 recorded. The authorization supplied abbreviated prefixes as identification hints only; no match is claimed on an abbreviated hash.

| Source file | Lines | Full SHA-256 (measured) | Full expected value available? | Status |
|---|---:|---|---|---|
| `src/employee_repository.py` | 347 | `17d138689986154467b7a6d9d0ee4c94519231b84b1da4721d5816c5c0348a8a` | Yes — P7.4.10 §3.1 | **MATCH** |
| `src/db_employee_repository.py` | 218 | `44dada8d7269a16fe547710ec7e3e541d9a15a3458f6b03a8434736180622425` | Yes — P7.4.10 §3.1 | **MATCH** |
| `src/db.py` | 295 | `6b180afbb4f401f53aa673c8fcbbed01c983e0b810ae69158377c8881e48dbdd` | Yes — P7.4.10 §3.1 | **MATCH** |
| `src/face_recognition.py` | 719 | `18e6a167c7a1fde131e43c8cb5004550f31ddd2b1354ca70047dc6d0a97dd87e` | Yes — P7.4.10 §3.1 | **MATCH** |
| `src/attendance.py` | 1,254 | `8b66c8b8abb0bd128b18223a6f76f97720d304eb5319e1048c888a3a0851b2e2` | Yes — P7.4.10 §3.1 | **MATCH** |
| `src/api_service.py` | 581 | `2377ec3c47559200757974208eca6df40bc6ca8594777e27baaa6bbc5abea37f` | Yes — P7.4.10 §3.1 | **MATCH** |
| `src/config.py` | 1,599 | `5b45c826acb19bcc52cd2d915ee5214dec9b5a42d86b829c4793488023b6fe93` | Yes — P7.4.10 §3.1 | **MATCH** |
| `src/integration_demo.py` | 1,666 | `db9f9b32efc432a6c88827236d450bf6e9e33a7ce63da73a83363778c8365c04` | Yes — P7.4.10 §3.1 | **MATCH** |
| `tools/run_integration_demo.py` | 303 | `f2621172eba5d1b59c86ef22c79846a1dbfeeb9e9488040e4f343b20dc1aa12c` | Partially — see note | **PREVIOUSLY REPORTED MATCH — FULL HASH NOT AVAILABLE FOR COMPARISON** |

**Note on the last row.** P7.4.10 §3.1 deliberately recorded **no hash** for the CLI (`— (not previously hashed; read-only)`), and its §18.2 deviation 3 acknowledges this. The full value above was first measured during the stopped P7.4.10a preflight (in-conversation evidence, not a document), and is reproduced identically here. No full expected value exists in a predecessor report, so this row is recorded with the authorization's prescribed label rather than being claimed as a match. Its line count (303) agrees with P7.4.10.

**Interpretation.** All eight files for which a full predecessor hash exists are byte-identical to the reviewed baseline. No source file was edited in this checkpoint.

---

## 6. Decision summary table

All nine are now `OWNER-APPROVED` (P7.4.10b §3). The recommendation column is preserved as the P7.4.10a `ENGINEERING-RECOMMENDATION`; where the owner's answer matched it, the recommendation is superseded rather than reused as evidence.

| ID | Decision (short title) | Recommendation at P7.4.10a | Owner decision | Status at P7.4.10a | Status now |
|---|---|---|---|---|---|
| **D-P7410-01** | Eligibility authority | PostgreSQL `employee.is_active` sole authority | **PostgreSQL sole authority** (recognition *and* attendance) | `PENDING` | **`OWNER-APPROVED`** |
| **D-P7410-02** | Manifest inactive / DB active | DB wins (eligible) | **DB wins (eligible)** subject to all independent integrity checks; DB inactive ⇒ ineligible | `PENDING` | **`OWNER-APPROVED`** |
| **D-P7410-03** | Database failure posture | Withhold the frame, keep the loop alive, log loudly; no fallback | **Fail closed**, typed `EligibilityUnavailable`, no fallback, no retry | `PENDING` | **`OWNER-APPROVED`** |
| **D-P7410-04** | Database timeout bound | Finite bounded waits, fail closed — no numeric value proposed | **2 s connect · 250 ms statement · 3 s total · configurable · typed fail-closed, no retries** | `PENDING` | **`OWNER-APPROVED`** |
| **D-P7410-05** | Attendance gate + residual race | Both gates; residual accepted and documented | **Both gates**; residual race **accepted** and documented | `PENDING` | **`OWNER-APPROVED`** |
| **D-P7410-06** | Replica policy | Primary read only | **Primary only**; no replica in this remediation | `PENDING` | **`OWNER-APPROVED`** |
| **D-P7410-07** | Cross-call status cache | None for status; TTL only for embeddings | **No cross-call status cache**; call-scoped snapshot only | `PENDING` | **`OWNER-APPROVED`** |
| **D-P7410-08** | Offline recognition | No silent fallback; explicit loud flag or refusal | **Refuse to start** when DB eligibility cannot be enforced; **no bypass flag** | `PENDING` | **`OWNER-APPROVED`** |
| **D-P7410-09** | `DB_DESIGN.md` §9.1 correction | Yes, in a separate documentation unit | **Correct §9.1** to match D-P7410-01/02 | `PENDING` | **`OWNER-APPROVED`** |

**Totals now:** `OWNER-APPROVED` 9 · `OWNER-REJECTED` 0 · `PENDING` 0 · `DEFERRED` 0. **Totals at P7.4.10a delivery:** `OWNER-APPROVED` 0 · `OWNER-REJECTED` 0 · `PENDING` 9 · `DEFERRED` 0.

**Why all nine were `PENDING` at delivery, and what changed.** No option for any decision appeared in the material authorized for P7.4.10a; that re-authorization stated the framework and explicitly forbade inferring approval. P7.4.10b §3 then supplied an explicit approval for each decision, including five numeric/semantic values for D-P7410-04. The approval source is recorded per decision in field 10 of §7 and consolidated in §16.1.

---

## 7. Decision records

Nine records. Every field required by the authorization is present in each. Status labels are drawn only from the authorized set.

### 7.1 D-P7410-01 — Eligibility authority

| Field | Content |
|---|---|
| **1. Decision ID** | `D-P7410-01` |
| **2. Exact question** | Which source is authoritative for employee active status during recognition and attendance: PostgreSQL `employee.is_active`, the enrollment manifest, or another explicitly defined authority? |
| **3. Rationale** | Today two stores each hold a notion of active status and each has exactly one writer: the API deactivation route writes only PostgreSQL, while `enrollment._persist` writes only the manifest, and no reconciliation exists between them (F-P749-01/F-P749-04). Recognition consults the manifest when no `active_lookup` is injected (`face_recognition.py:_resolved_active` :628–651), while the operator check-out path already authorizes from the database row (`api_service.py` :458–470). Choosing an authority is therefore not a code preference but the resolution of an unresolved question about which store owns the fact. `DERIVED` from P7.4.9 §4–§6. |
| **4. Options** | (a) PostgreSQL `employee.is_active` is the sole authority. (b) The enrollment manifest remains authoritative. (c) A different, explicitly defined authority (for example a third store, or a defined precedence rule naming both). |
| **5. Engineering recommendation** | **(a) PostgreSQL is the sole authority** (`ENGINEERING-RECOMMENDATION`, unapproved). It is already the record the only human-authorized status change mutates and the store the operator path already trusts; choosing it makes the remediation a composition change rather than the introduction of a second writer. Manifest `is_active` is demoted to enrollment-time metadata and never consulted for an authorization decision when a lookup is present. |
| **6. Security implications** | Under (a), a deactivated employee stops being a recognition candidate and stops being able to produce an event — closing F-P749-01. Under (b), the API deactivation has no effect on recognition, which is the present defect; (b) cannot remediate F-P749-01 at all without giving the HTTP process a filesystem write mandate. Option (c) moves the question without answering it and cannot be verified by the existing test surfaces. |
| **7. Availability implications** | (a) couples recognition to database availability: an outage stops eligibility decisions, where the manifest-only path today keeps recognising from disk. (b) preserves availability at the cost of correctness. (c) depends entirely on the authority chosen. This coupling is the acknowledged price of (a) and is governed additionally by D-P7410-03/04/06/08. |
| **8. Owner decision** | **`OWNER-APPROVED`** — option **(a)**: PostgreSQL `employee.is_active` is the sole authoritative source for current employee **recognition eligibility and attendance eligibility**. The enrollment manifest is **not** the current active-status authority. |
| **9. Approval status** | `OWNER-APPROVED` (was `PENDING` at P7.4.10a delivery — §16.2) |
| **10. Approval evidence** | P7.4.10b §3, "D-P7410-01 — Active eligibility authority", 2026-11-30: explicit owner approval. The P7.4.10a evidence entry was `NONE` (§16.2). |
| **11. Implementation impact** | Determines whether a repository read is a required dependency of `recognize` and of both live engine branches, and whether `_resolved_active` keeps its manifest fallback. Under (a) the manifest value becomes irrelevant whenever a lookup is supplied — already the code's behaviour, so no change to `_resolved_active` is needed (`SOURCE-VERIFIED` P7.4.10 §6.1/§6.6). Under (b) F-P749-01 remains open and the remediation has no subject. |
| **12. Required verification** | V6 (manifest `true` / DB `false` ⇒ excluded, manifest value not read) and V17 (existing active-employee behaviour unchanged) from P7.4.10 §14; for (c), a new verification row would have to be authored, since no existing row describes a third authority. Tests are **proposed, not executed**. |

### 7.2 D-P7410-02 — Manifest inactive, database active

| Field | Content |
|---|---|
| **1. Decision ID** | `D-P7410-02` |
| **2. Exact question** | When the manifest records `is_active: false` but PostgreSQL records `is_active: true`, which value governs eligibility? |
| **3. Rationale** | This is the one state in which the two authorities disagree in the *permissive* direction. Under a DB-authority contract it cannot arise from supported tooling — the enrollment CLI never passes `is_active` (F-P749-07), so a manifest cannot be written inactive by the supported path — but it can exist in data. Choosing an answer changes observable behaviour for a security-relevant state, which is why it cannot be settled by implementation convenience. `DERIVED`. |
| **4. Options** | (a) PostgreSQL wins; the employee remains eligible if all other integrity checks pass. (b) Manifest wins; the employee is excluded. (c) Any disagreement fails closed pending reconciliation. |
| **5. Engineering recommendation** | **(a) DB wins (eligible)** (`ENGINEERING-RECOMMENDATION`, unapproved). Rationale in P7.4.10 §8: under (b) a stale manifest permanently locks out an employee who has been reactivated in the authority — and because no reactivation path exists at all (F-P749-02), such an employee could not be recovered through supported tooling. Option (c) is fail-closed and defensible but introduces a third state (disagreement) whose reconciliation path does not exist. P7.4.10 records that (a) *widens* eligibility relative to today; that widening is explicitly flagged as a security-relevant direction change. |
| **6. Security implications** | (a) is the permissive direction: an employee whose enrolled metadata says inactive can still produce attendance events if the DB says active. (b) and (c) are fail-closed and reduce or eliminate that exposure, at the cost of locking out a legitimately reactivated employee. (c) additionally requires a reconciliation mechanism that does not exist today. |
| **7. Availability implications** | None of the three changes availability; all three already require a successful DB read, so the availability posture is set by D-P7410-03/08, not here. Under (c), a disagreement is a per-decision refusal that persists until reconciled — an operational support load rather than an outage. |
| **8. Owner decision** | **`OWNER-APPROVED`** — option **(a)**: when the manifest indicates inactive and PostgreSQL indicates active, **PostgreSQL active status wins**, and the employee may be eligible for recognition **provided** the independent manifest, enrollment, embedding and integrity requirements all pass. When PostgreSQL indicates inactive the employee is **ineligible regardless of manifest state**. Missing or corrupt enrollment/biometric records remain **fail-closed**. |
| **9. Approval status** | `OWNER-APPROVED` (was `PENDING` — §16.2) |
| **10. Approval evidence** | P7.4.10b §3, "D-P7410-02 — Manifest/database disagreement", 2026-11-30: explicit owner approval. Prior evidence entry: `NONE` (§16.2). |
| **11. Implementation impact** | (a) requires no special case: the filter is `status is True` from the DB, and the manifest value is not read (`SOURCE-VERIFIED` P7.4.10 §6.6). (b) requires reading and trusting the manifest for one class of decision, i.e. reintroducing a second authority for that class. (c) requires a comparison step, a disagreement outcome, and a reconciliation owner — none of which exist. |
| **12. Required verification** | V7 (manifest `false` / DB `true`, *"policy per D-P7410-02; assertion records the chosen answer"*) — the row is explicitly parameterised on this decision, so it cannot be written before the decision. V1/V6 as controls. **Proposed, not executed.** |

### 7.3 D-P7410-03 — Database failure posture

| Field | Content |
|---|---|
| **1. Decision ID** | `D-P7410-03` |
| **2. Exact question** | What must happen when the authoritative eligibility lookup cannot be completed — refuse the decision, fall back to the manifest, or enter an explicitly authorized offline mode? And what does the live loop do with a refusal? |
| **3. Rationale** | Once the DB is the authority (D-P7410-01), its unavailability is a decision-state, not an edge case. Today the recognizer's failure handling has no representation for *"eligibility could not be determined"* — `NO_CANDIDATES` and `UNKNOWN` both exist and would silently absorb that meaning (F-P7410-05). Separately, the engine's `active_lookup` contract lets exceptions propagate, and the live loop's handler ends the run; whether an unavailable DB should stop the run or withhold one frame is an operational trade-off the executor cannot choose. `SOURCE-VERIFIED` + `DERIVED`. |
| **4. Options** | (a) Fail closed: reject the recognition decision; a typed eligibility failure distinct from `UNKNOWN` and `NO_CANDIDATES`. (b) Fall back to manifest status. (c) Permit an explicitly separate, owner-authorized offline mode with its own security contract. Plus a sub-choice that P7.4.10 records as part of this decision: on refusal, **withhold the frame and keep the loop alive**, or **stop the run**. |
| **5. Engineering recommendation** | **No implicit fallback** (`ENGINEERING-RECOMMENDATION`, unapproved). A failed authoritative lookup must not produce an eligible employee; (b) is rejected as a security regression that reinstates the defect. P7.4.10's specific recommendation for the loop is *"withhold the frame, keep the loop alive, log loudly"*, with *"stop the run"* as the recorded alternative. Both parts remain unapproved. |
| **6. Security implications** | (b) fails **open**: a manifest that cannot be updated by deactivation becomes the decision input precisely when the authority is unreachable — the worst combination. (a) fails **closed** and is the only option that preserves the authority contract under failure. (c) is only as safe as its separate contract; without one it is (b) under another name. |
| **7. Availability implications** | This decision *is* the availability policy. (a)+withhold keeps the camera loop running but produces no eligibility decisions for the outage duration; (a)+stop ends attendance capture. Neither is free; the choice is operational and belongs to the owner (R1/R2 in P7.4.10 §16). |
| **8. Owner decision** | **`OWNER-APPROVED`** — option **(a), fail closed**: when authoritative eligibility cannot be obtained from PostgreSQL — do **not** fall back to manifest active status; do **not** classify the failure as an ordinary unknown-person or no-candidates result; raise/return the typed eligibility-unavailability outcome (`EligibilityUnavailable`, or approved equivalent); **no automatic retry**; the lookup failure must not authorize recognition or attendance. |
| **9. Approval status** | `OWNER-APPROVED` (was `PENDING` — §16.2) |
| **10. Approval evidence** | P7.4.10b §3, "D-P7410-03 — Database failure posture", 2026-11-30: explicit owner approval. Prior evidence entry: `NONE` (§16.2). |
| **11. Implementation impact** | Requires a new typed error (P7.4.10 §17 item 5) and a rewrite of the live loop's error handling in both engine branches. Under (a)+withhold, the loop continues with a distinct status-specific console line; under (a)+stop, the existing handler behaviour is kept. The distinction between *recognition failure* and *attendance refusal* (`INACTIVE_EMPLOYEE`) must survive in logs and console output (P7.4.10 §8). |
| **12. Required verification** | V4 (DB unavailable ⇒ typed `EligibilityUnavailable`, no decision, no event), V5 (timeout-shaped failure ⇒ same, bounded), V20 (one failure then healthy ⇒ next call succeeds, no poisoned state), V19 (privacy of failure logging). **Proposed, not executed.** |

### 7.4 D-P7410-04 — Database timeout bound

| Field | Content |
|---|---|
| **1. Decision ID** | `D-P7410-04` |
| **2. Exact question** | What maximum database connection wait, statement wait, and total eligibility-lookup budget is permitted inside the live camera loop; are those values configurable; and what is the outcome when a bound is exceeded? |
| **3. Rationale** | **Nothing bounds a database connect or statement anywhere in the current code** (F-P7410-02; `SOURCE-VERIFIED` `db.py` :283 `_connect` and the surrounding path set no timeout, and elapsed time is only reported after a failure). Adding an authority lookup without a bound would let one frozen TCP connection freeze the frame loop — converting a liveness/optimization problem into a head-of-line stall. Any finite number is a policy value with operational consequences, so it cannot be chosen by the executor. |
| **4. Options** | (a) Finite, bounded waits with fail-closed outcome. (b) No bound (status quo — unbounded wait). (c) A bound applied only at connection, or only at statement. Where possible, P7.4.10 notes the DSN conninfo passthrough supports `connect_timeout`/`statement_timeout` (`SOURCE-VERIFIED` `db.py:_make_conninfo`), so (a) is reachable without a new dependency. |
| **5. Engineering recommendation** | **(a) finite, bounded timeouts with fail-closed behaviour** (`ENGINEERING-RECOMMENDATION`, unapproved). **No numeric values are proposed in this record and none may be inferred from it.** P7.4.10 makes the same choice in direction only, and explicitly records that any finite bound is a policy value. |
| **6. Security implications** | Indirect but real: an unbounded wait is indistinguishable from a hung process to an operator, and any fallback introduced to avoid it (see D-P7410-03(b)) would fail open. A bounded wait is what makes fail-closed *usable*, because it bounds how long the loop may be stuck before the typed refusal is produced. |
| **7. Availability implications** | Direct and quantitative. The bound determines whether a degraded database costs one frame or the whole session. Too tight a value converts transient latency into systematic refusals (attendance loss); too loose a value stalls the loop. This is why the number is an owner decision rather than an implementation detail. |
| **8. Owner decision** | **`OWNER-APPROVED`** — all five sub-items, recorded verbatim in field 11 below and in §16.4: connection **2 seconds**, statement **250 milliseconds**, total budget **3 seconds**, **configurable** with validated bounds, outcome typed fail-closed with **no automatic retries**. |
| **9. Approval status** | `OWNER-APPROVED` (was `PENDING` — §16.2) |
| **10. Approval evidence** | P7.4.10b §3, "D-P7410-04 — Database timeout policy", 2026-11-30: explicit owner approval with numeric values and units. Prior evidence entry: `NONE` — no value, unit or configurability statement existed (§16.2). |
| **11. Implementation impact** | The five sub-items the authorization requires be recorded separately are now all **set** (`OWNER-APPROVED`, P7.4.10b §3): |
| | • Connection timeout — **2 seconds** |
| | • Query / statement timeout — **250 milliseconds** |
| | • Total lookup time budget — **3 seconds**, and the implementation must **enforce** the budget, not merely declare it |
| | • Configurable vs fixed — **Configurable**, using the approved defaults above and validated bounds |
| | • Timeout outcome — typed `EligibilityUnavailable`; **fail closed**; **no automatic retries** |
| | Implementation may now begin on this axis. These are **policy defaults, not measurements**: they prove no database latency and no camera-loop suitability, and real performance validation remains outstanding (§16.4). Any *additional* numeric bound that existing infrastructure strictly requires must be recorded as an implementation constraint needing separate owner approval rather than invented. |
| **12. Required verification** | V5 (timeout-shaped failure ⇒ same handling as unavailable, **bounded**, no retry loop). A numeric bound can now be asserted by a test because a value exists — but **no such test has been written or run**. P7.4.10 §17 records that D-P7410-04 *"may be decided during implementation but must be settled before verification"*; P7.4.11 §7 was stricter and required it before P7.4.11 (F-P7410A-04). **Settled by approval on 2026-11-30 (§16.4). Proposed, not executed.** |

### 7.5 D-P7410-05 — Attendance authorization and residual race

| Field | Content |
|---|---|
| **1. Decision ID** | `D-P7410-05` |
| **2. Exact question** | Should active status be enforced during recognition only, at attendance state mutation only, or at both — and does the owner accept the residual race between the attendance-time eligibility read and the durable append, which cannot be closed in the current architecture? |
| **3. Rationale** | Temporal verification requires 3 consistent frames inside a 10-frame window (`SOURCE-VERIFIED` `config.py` :378–382), so a recognition-only gate authorizes an event on evidence up to several frames old, and the liveness stage adds frames when enabled (F-P7410-07). `_refuse_inactive` already exists and runs before every policy gate and before any state mutation (`SOURCE-VERIFIED` `attendance.py` :604, :880–903) but is inert when `active_lookup=None` (:884–885), which is what the live loop supplies today. The residual race is structural: closing it would need a transaction spanning PostgreSQL and an append-only journal with its own fsync discipline, which the architecture forbids (F-P7410-06). |
| **4. Options** | (a) Recognition-only check. (b) Attendance-only check. (c) Both recognition and attendance checks. Independently: accept the residual race as a documented limitation, or reject it (which requires an architecture change that does not exist). |
| **5. Engineering recommendation** | **(c) both gates, with the residual race explicitly accepted and documented** (`ENGINEERING-RECOMMENDATION`, unapproved). The two gates answer different questions at different times — *"may this employee compete for an identity at T"* versus *"may this established identity produce an event at T+k"* — and the attendance gate's answer, not the recognition-time answer, is what authorizes the event. **This does not eliminate concurrency races**; it bounds the stale-authorization window to one `get()` round trip and leaves a residual bounded by append latency. |
| **6. Security implications** | (a) leaves the temporal window open: an employee deactivated mid-streak can still produce an event, which is the security-relevant half of F-P749-01. (b) alone enforces at the right moment but lets a deactivated employee participate in scoring and extend streaks, and produces a late refusal rather than exclusion. (c) is the only option that both excludes early and authorizes late. Rejecting the residual race is not a security improvement available within the architecture — it is a demand for a cross-store transaction. |
| **7. Availability implications** | (c) adds one `get()` per VERIFIED decision (rare) at the moment an event would be created, so a database outage at that instant refuses a single event rather than degrading continuously — but it also means an unavailable DB blocks attendance events that recognition alone would have produced. The behaviour of that refusal on unavailability is D-P7410-03 and applies identically at both gates. |
| **8. Owner decision** | **`OWNER-APPROVED`** — option **(c)**: enforce authoritative eligibility (1) at recognition eligibility filtering **and** (2) again at the attendance authorization boundary, immediately before attendance mutation or durable event creation. Inactive or nonexistent employees are refused; database lookup failures fail closed; **no attendance event and no attendance-state mutation may occur on an eligibility refusal**. The residual race between the final database status check and the durable append is **accepted** and must be documented; **no cross-store atomicity claim may be made**. |
| **9. Approval status** | `OWNER-APPROVED` (was `PENDING`, both parts unanswered — §16.2) |
| **10. Approval evidence** | P7.4.10b §3, "D-P7410-05 — Attendance eligibility gate and residual race", 2026-11-30: explicit owner approval of **both** halves (gate placement and residual-race acceptance). Prior evidence entry: `NONE` (§16.2). |
| **11. Implementation impact** | (c) requires wiring the authority into **both** live engine branches (durable and non-durable) at construction: P7.4.10 §17 item 4. Because `DurableAttendanceService.process` calls the engine's `update()` and persists only a returned event, gating inside the engine covers the durable path without a separate change. (a) requires only the recognizer change; (b) leaves recognition untouched. Accepting the residual requires a documented limitation in `ARCHITECTURE.md`, not code. |
| **12. Required verification** | V13 (deactivation between recognition and attendance ⇒ `INACTIVE_EMPLOYEE`, no event, **no cooldown consumption**), V11 (exactly 1 `get()` per VERIFIED decision, 0 on non-VERIFIED), V18 (existing attendance protections unchanged), V22 (operator check-out unchanged). **Proposed, not executed.** |

### 7.6 D-P7410-06 — Database replica policy

| Field | Content |
|---|---|
| **1. Decision ID** | `D-P7410-06` |
| **2. Exact question** | May recognition eligibility reads be served from a PostgreSQL replica, and if so under what formally defined consistency guarantee? |
| **3. Rationale** | Replication lag is a stale-read source with the same shape as the manifest problem: under lag a deactivated employee remains eligible for the lag duration, and the system has no way to signal that a read was stale (`SOURCE-VERIFIED` P7.4.9 §7; P7.4.10 §10 records the replica case as an owner decision). The design presumes a primary read; if a deployment uses replicas, the acceptable staleness bound becomes a policy the executor cannot choose. |
| **4. Options** | (a) Primary database only. (b) Replica allowed with a formally defined and approved consistency guarantee (for example synchronous commit, a bounded lag threshold, or a read-your-writes token). (c) Replica prohibited until separately reviewed and approved. |
| **5. Engineering recommendation** | **(a) primary read only** (`ENGINEERING-RECOMMENDATION`, unapproved). P7.4.10 §15 records exactly this. The re-authorization §5 frames the same position more weakly: *"Do not assume replica reads are safe without an explicit freshness guarantee."* Both point the same way, but they are not the same statement — see §14, F-P7410A-03. **A replica is not assumed safe, and no freshness guarantee exists.** |
| **6. Security implications** | (b) without a guarantee is a fail-open path that is invisible in normal operation: the system reports success while authorizing from stale data, exactly the failure mode F-P749-01 describes. (a) and (c) foreclose it. Under (b) an approved guarantee, the security property would be the guarantee itself — which does not exist in this repository today. |
| **7. Availability implications** | (b) is sometimes adopted precisely to keep recognition available during primary degradation; that benefit is what makes it attractive and what makes it unsafe without a bound. (a)/(c) accept that eligibility is only as available as the primary. This interacts with D-P7410-03/08: a replica does not remove the need for a failure posture. |
| **8. Owner decision** | **`OWNER-APPROVED`** — option **(a)**: use the **primary** PostgreSQL database for authoritative active-status reads. **Do not introduce a replica in this remediation.** |
| **9. Approval status** | `OWNER-APPROVED` (was `PENDING` — §16.2) |
| **10. Approval evidence** | P7.4.10b §3, "D-P7410-06 — Database target", 2026-11-30: explicit owner approval, stated as a prohibition on replicas rather than as a permission-with-guarantee. Prior evidence entry: `NONE` (§16.2). |
| **11. Implementation impact** | (a) is the default of a single DSN resolution (`SOURCE-VERIFIED` `db.py` :267 re-resolves `load_settings().database_url` per connection), so it requires no code. (b) requires a second DSN, a routing decision, and a claim about freshness that must be verifiable — none exist. (c) requires nothing beyond (a) plus a review gate. |
| **12. Required verification** | V16 (every connection requested read-only and verified — `SOURCE-VERIFIED` `db_employee_repository.py` :101–121, :155–175 enforces and reads back read-only). A replica-specific row does not exist in the P7.4.10 §14 matrix and would have to be authored if (b) were approved. **Proposed, not executed.** |

### 7.7 D-P7410-07 — Cross-call cache and staleness

| Field | Content |
|---|---|
| **1. Decision ID** | `D-P7410-07` |
| **2. Exact question** | May an employee's active status be cached or preloaded across recognition calls, and if so under what invalidation and bounded-staleness contract? |
| **3. Rationale** | A cache of *status* is a second authority with a delay: no filesystem signal can carry a database change and no cross-process notification channel exists (`SOURCE-VERIFIED` P7.4.9 §7), so nothing in the current architecture could invalidate a `true` after a deactivation. P7.4.10 §11 states the property directly: status *"must never exist"* as a cross-call cache. A **call-scoped** snapshot is a different object — it lives for one method call, is built all-or-nothing, and is discarded on exception — and is not cross-call caching. |
| **4. Options** | (a) Prohibit cross-call active-status caching. (b) Permit it only with explicit invalidation and a bounded staleness guarantee. (c) Another owner-approved consistency mechanism. |
| **5. Engineering recommendation** | **(a) prohibit cross-call active-status caching** (`ENGINEERING-RECOMMENDATION`, unapproved). P7.4.10 §15 recommends *"None for status; TTL for embeddings"* — the embedding half is a separate question with a legitimate filesystem identity signal (O5), and is not part of this remediation. The re-authorization §5 agrees on the status half and adds that *"A call-scoped snapshot is not cross-call caching."* |
| **6. Security implications** | (b) makes every deactivation ineffective until expiry — the deactivated employee remains an eligible candidate for the whole TTL, with no signal that the decision rests on stale data. That reintroduces F-P749-01 with a timer attached. (a) means every decision rests on a read taken in the same call. |
| **7. Availability implications** | (b) reduces per-frame database dependency to once per TTL, which is precisely its appeal when the authority is slow or remote; (a) keeps a one-round-trip-per-call dependency, governed by D-P7410-04. Under (a) an outage affects every call; under (b) it is masked until expiry and then arrives as a burst. |
| **8. Owner decision** | **`OWNER-APPROVED`** — option **(a)**: **no cross-call employee active-status cache**. A call-scoped/batch snapshot is allowed **within a single recognition decision only**. No process-wide, global, long-lived or cross-recognition eligibility caching. |
| **9. Approval status** | `OWNER-APPROVED` (was `PENDING` — §16.2) |
| **10. Approval evidence** | P7.4.10b §3, "D-P7410-07 — Eligibility caching", 2026-11-30: explicit owner approval. Prior evidence entry: `NONE` (§16.2). |
| **11. Implementation impact** | Under (a): no cache object, no TTL configuration, no invalidation hook; the snapshot lifetime is one call and must not be retained as an instance attribute (P7.4.10 §11 properties 1–6). Under (b): a new cache with an invalidation contract that has no implementation path today, plus an approved TTL — which would itself be an unpriced policy value like D-P7410-04. |
| **12. Required verification** | V12 (deactivation between calls ⇒ next call excludes, current call unaffected, **no cross-call leakage**), V15 (status read every call; snapshot discarded after return; no instance-level retention), V11 (query-count bounds). **Proposed, not executed.** |

### 7.8 D-P7410-08 — Offline recognition mode

| Field | Content |
|---|---|
| **1. Decision ID** | `D-P7410-08` |
| **2. Exact question** | Should camera recognition continue when PostgreSQL is unavailable — in particular, what happens to the live demo when no database is configured at all? |
| **3. Rationale** | The live CLI constructs `run_live(settings=AppSettings(), …)` (`SOURCE-VERIFIED` `tools/run_integration_demo.py` :283–287), and `AppSettings.database_url` defaults to `None` with no environment read (`SOURCE-VERIFIED` `config.py` :1453, :1569) — while `open_connection` re-resolves the DSN from `load_settings()` per connection (`db.py` :267). So on a correctly configured machine the recognizing process's *settings* say "no database" and the *connection layer* finds one. Any eligibility wiring gated on `settings.database_url` would refuse to recognize on a working installation — a silent total failure of the fix (F-P7410-01, High). Whether a DB-less run should refuse loudly or continue is therefore a decision that must precede implementation, not a runtime detail. |
| **4. Options** | (a) No offline recognition: eligibility cannot be established, so recognition refuses. (b) A separate, explicitly authorized offline mode with independent security controls (its own contract, its own logging, its own operator signal). (c) Another explicitly documented policy — for example an explicit loud flag that an operator must pass, acknowledging that eligibility is not enforced. |
| **5. Engineering recommendation** | **No implicit offline fallback** (`ENGINEERING-RECOMMENDATION`, unapproved); the DB absence must be an explicit, loud outcome at the composition boundary rather than a silent permissive start. P7.4.10 §15 records the alternatives as *"explicit loud flag or refusal"* and deliberately leaves the choice open, because it determines whether the demo can run without a database at all. |
| **6. Security implications** | (a) is fail-closed and cannot produce unattributed eligible employees. (b) is only as safe as its separate contract; without one it is the manifest-authority defect wearing a flag. (c) shifts the risk to an operator action that is visible and auditable — but it means an operator can enable an unenforced-eligibility mode, which is itself a security policy the owner must own. |
| **7. Availability implications** | This decision sets what "available" means for the demo and for any deployment without a database. (a) makes a database a hard prerequisite for recognition; (b)/(c) preserve demonstrability at the cost of the authority contract. It also governs developer experience and test isolation (R7 in P7.4.10 §16): DB-backed paths must not leak into the offline suite. |
| **8. Owner decision** | **`OWNER-APPROVED`** — live recognition **must refuse to start** when authoritative database eligibility cannot be enforced. No implicit offline recognition mode; no fallback to manifest active status; **no operator flag to bypass the database eligibility requirement in this checkpoint**; the composition boundary must fail clearly and safely. |
| **9. Approval status** | `OWNER-APPROVED` (was `PENDING` — §16.2) |
| **10. Approval evidence** | P7.4.10b §3, "D-P7410-08 — DB-less live recognition", 2026-11-30: explicit owner approval, stated as **refusal** (option (a)), not as a loud operator flag (option (c)). Prior evidence entry: `NONE` (§16.2). |
| **11. Implementation impact** | Determines the behaviour of composition when no repository can be built: refuse at startup (V21), or continue with an explicit acknowledged mode. It also fixes whether `run_live` gains a required dependency or an optional one — which changes both engine branches and the CLI contract. **Settled by approval: refusal, with no bypass flag** (§16.5), so `run_live` gains a required eligibility dependency and V21 asserts the explicit refusal. |
| **12. Required verification** | V21 (DSN unset on the live path ⇒ explicit refusal with a clear message at the composition boundary; **must not** start silently permissive, **must not** gate on `settings.database_url`), V17 (existing behaviour unchanged), V4/V20 (failure handling). For option (b)/(c), a new row asserting the offline mode's own controls would have to be authored. **Proposed, not executed.** |

### 7.9 D-P7410-09 — `DB_DESIGN.md` §9.1 correction

| Field | Content |
|---|---|
| **1. Decision ID** | `D-P7410-09` |
| **2. Exact question** | Should `DB_DESIGN.md` §9.1 be corrected so that its stated premise about `is_active` and its statement about manifest status reading match the approved authority contract? |
| **3. Rationale** | `DB_DESIGN.md` §9.1 currently asserts: *"Post-enrollment name/status changes are impossible today (nothing writes `is_active` after enrollment), so the manifest cannot currently be stale relative to the database — but recognition keeps reading the manifest's status, so a divergence window exists once DB-backed reads arrive. That is recorded, not resolved, here."* (`SOURCE-VERIFIED` `DB_DESIGN.md` :903–907 at this baseline). The first clause is **already false**: the API deactivation route writes `employee.is_active` in PostgreSQL (F-P749-03). The second clause anticipates this checkpoint's subject and defers it. Leaving both in place means the design record contradicts the code and the remediation. |
| **4. Options** | (a) Correct the documentation to match the approved architecture. (b) Retain the existing text with a justified explanation. (c) Defer the correction to the remediation implementation unit. |
| **5. Engineering recommendation** | **(a) reconcile the documentation with the final approved authority contract** (`ENGINEERING-RECOMMENDATION`, unapproved) — after D-P7410-01/02 are settled, because the correction must describe the *approved* authority, not a recommended one. P7.4.10 §17 lists the `DB_DESIGN.md` §9.1 correction as in scope for the implementation unit. |
| **6. Security implications** | None directly — documentation does not enforce. Indirectly significant: §9.1 is the document an implementer or reviewer would consult to learn who owns `is_active`, and it currently states the opposite of the code's behaviour. A wrong premise in a design record is how the defect survives review. |
| **7. Availability implications** | None. |
| **8. Owner decision** | **`OWNER-APPROVED`** — correct the employee active-status authority premise in `DB_DESIGN.md` §9.1 so it matches D-P7410-01 and D-P7410-02. The text must distinguish (i) PostgreSQL employee active status as the authoritative current eligibility source from (ii) the enrollment manifest's role as enrollment/biometric record and integrity metadata, **not** current active-status authority. Unrelated DB design content must not be modified. |
| **9. Approval status** | `OWNER-APPROVED` (was `PENDING` — §16.2) |
| **10. Approval evidence** | P7.4.10b §3, "D-P7410-09 — `DB_DESIGN.md` §9.1 correction", 2026-11-30: explicit owner approval of option (a). Prior evidence entry: `NONE` (§16.2). `DB_DESIGN.md` was **not** edited in this checkpoint; the correction remains implementation work. |
| **11. Implementation impact** | Under (a) or (c), one documentation edit inside a future authorized unit (P7.4.10 §17 item 7 groups it with `ARCHITECTURE.md` and `DEVELOPMENT_STATUS.md`). Under (b), a recorded justification must explain why a false premise is retained. **`DB_DESIGN.md` was not edited in P7.4.10a** (prohibited by that checkpoint's re-authorization §5/§9) **and was not edited in P7.4.10b either** — D-P7410-09 is approved as policy, but performing the correction is implementation-unit work (P7.4.11 §10). |
| **12. Required verification** | Documentation review: the corrected §9.1 must not claim that nothing writes `is_active` after enrollment, and must state the approved authority and whether manifest status is consulted. No P7.4.10 §14 row covers documentation; V17 guards behavioural regression only. **Proposed, not executed.** |

---

## 8. Owner approval status

### 8.1 What was checked for approval evidence

| Candidate evidence source | Contains an owner decision on D-P7410-01…09? |
|---|---|
| This re-authorization prompt | **No.** It states the option framework, three engineering invariants, prohibitions, and *"Do not infer owner approval"*. It selects no option. |
| P7.4.10 §15 | **No.** A recommendation table, explicitly labelled as requiring owner decisions. |
| P7.4.9 | **No.** Findings and authority analysis; every behavioural direction routed to owner decisions. |
| P7.4.5–P7.4.8 | **No.** Different subject matter (remediation of bounded findings; timing protocol; cost reviews). |
| Baseline acceptance in §2 of the re-authorization | **Not applicable.** It authorizes a commit as the checkpoint baseline; it says nothing about D-P7410-01…09. |
| Working tree / repository state | **No.** No decision file, ledger entry, or signed statement exists (`git ls-files` shows no `7_4_10A` path before this record). |

### 8.2 Status by decision

| Decision | Owner decision | Approval status | Approval evidence | Status at P7.4.10a |
|---|---|---|---|---|
| D-P7410-01 | PostgreSQL sole authority | `OWNER-APPROVED` | P7.4.10b §3 | `PENDING` |
| D-P7410-02 | DB active wins; DB inactive ⇒ ineligible | `OWNER-APPROVED` | P7.4.10b §3 | `PENDING` |
| D-P7410-03 | Fail closed, typed, no fallback, no retry | `OWNER-APPROVED` | P7.4.10b §3 | `PENDING` |
| D-P7410-04 | 2 s / 250 ms / 3 s, configurable, fail closed | `OWNER-APPROVED` | P7.4.10b §3 | `PENDING` |
| D-P7410-05 | Both gates; residual race accepted | `OWNER-APPROVED` | P7.4.10b §3 | `PENDING` |
| D-P7410-06 | Primary only; no replica | `OWNER-APPROVED` | P7.4.10b §3 | `PENDING` |
| D-P7410-07 | No cross-call status cache | `OWNER-APPROVED` | P7.4.10b §3 | `PENDING` |
| D-P7410-08 | Refuse to start without DB eligibility | `OWNER-APPROVED` | P7.4.10b §3 | `PENDING` |
| D-P7410-09 | Correct `DB_DESIGN.md` §9.1 | `OWNER-APPROVED` | P7.4.10b §3 | `PENDING` |

**Amended (P7.4.10b).** All nine rows above now carry `OWNER-APPROVED`, sourced from the explicit approvals in P7.4.10b §3. No signature, approval date, identity or ticket reference beyond the authorizing checkpoint and its date (2026-11-30) is recorded, because none was supplied — none was invented. No decision is `OWNER-REJECTED` and none is `DEFERRED`.

### 8.3 Explicitly not treated as approval

Per re-authorization §6, each of the following was considered and rejected as evidence: the P7.4.10 design recommendation; acceptance of any prior checkpoint (`COMPLETE WITH FINDINGS` × 5); this re-authorization prompt; Freebuff recommendations in this document; recommendations in any previous assistant message; the fact that the baseline commit was accepted.

---

## 9. Engineering recommendations (unapproved)

Every item is `ENGINEERING-RECOMMENDATION`. None is an owner decision, and none may be implemented on the strength of this section.

| ID | Recommendation | Strength of basis | Residual uncertainty |
|---|---|---|---|
| D-P7410-01 | PostgreSQL sole authority | `DERIVED` from F-P749-01 and the existing operator path | Reverses a documented Step-07 semantic where `active_lookup=None` meant manifest |
| D-P7410-02 | DB wins (eligible) | `DERIVED` from F-P749-02 (no reactivation path) | Widens eligibility — security-relevant direction |
| D-P7410-03 | No fallback; withhold frame, keep loop alive, log loudly | `DERIVED` from the failure matrix | Operational trade-off; "stop the run" remains a live alternative |
| D-P7410-04 | Finite bounded timeouts, fail closed | `SOURCE-VERIFIED` that no bound exists (F-P7410-02) | **No numeric value proposed or implied** |
| D-P7410-05 | Both gates; residual race accepted and documented | `SOURCE-VERIFIED` 3-of-10 frame window; `DERIVED` architectural limit | Race cannot be closed; acceptance is the owner's call |
| D-P7410-06 | Primary read only | `DERIVED` from the absence of any freshness guarantee | Re-authorization §5 phrasing is weaker than P7.4.10 §15 — see F-P7410A-03 |
| D-P7410-07 | No cross-call status cache; TTL only for embeddings | `SOURCE-VERIFIED` absence of any invalidation channel | Embedding TTL is a separate, unpriced policy |
| D-P7410-08 | No implicit offline fallback | `SOURCE-VERIFIED` F-P7410-01 settings/DSN mismatch | Refusal vs explicit flag left open deliberately |
| D-P7410-09 | Reconcile the documentation | `SOURCE-VERIFIED` that `DB_DESIGN.md` §9.1 :903–907 is already false | Text must follow the approved contract, which does not yet exist |

**Common caveat (as delivered).** These recommendations describe *directions*. Four of them (04, 06, 07, 08) each required a numeric or contractual value that the record did not contain and must not invent.

**Superseded in part by P7.4.10b.** D-P7410-04 now carries approved values (2 s / 250 ms / 3 s, configurable), and 06/07/08 are approved as prohibitions/refusals. The recommendations above are retained as the P7.4.10a engineering position and are **not** the source of any approval — the source is P7.4.10b §3 (§16.1). Where an approval matches a recommendation, that is agreement, not evidence.

---

## 10. Security and availability implications

### 10.1 Security: what each cluster of decisions controls

| Cluster | Decisions | Security question it settles | Failure mode if decided wrongly |
|---|---|---|---|
| Authority | 01, 02 | Who owns "is this employee active", and which way does a disagreement resolve? | A deactivated employee remains an eligible candidate and can produce an event — F-P749-01 persists |
| Failure posture | 03, 08 | What happens to eligibility when the authority cannot answer? | Fail-open via manifest fallback at exactly the moment the authority is unreachable |
| Freshness | 05, 06, 07 | How old may an authorization be, and from which server? | A stale `true` authorizes an event with no signal that it was stale |
| Enforcement point | 05 | Where is the authorization actually checked? | Recognition-only gating leaves the 3-of-10-frame temporal window open |
| Documentation | 09 | Does the design record describe what the code does? | A false premise survives review and the defect is re-introduced by a future reader |

**One security property is architectural, not decidable:** the residual race between the attendance-time read and the durable append cannot be closed without a cross-store transaction the architecture forbids (F-P7410-06). The owner's choice is to accept it explicitly or to require an architecture change — not to eliminate it by fiat.

### 10.2 Availability: the coupling the owner is buying

| Decision | Availability effect |
|---|---|
| 01(a) | Recognition gains a hard dependency on PostgreSQL |
| 03 | Determines whether an outage costs one frame or the whole session |
| 04 | Determines how long a degraded authority can stall the loop |
| 05(c) | Adds a second dependency point at the moment an event would be created |
| 06 | Determines whether primary degradation is survivable at all |
| 07 | A cache would mask outages until expiry, then deliver them as a burst |
| 08 | Determines whether the system can run with no database at all |

**Net position (`DERIVED`):** the recommended direction trades availability for correctness — it deliberately buys one authority at the cost of availability coupling and one extra round trip per frame (P7.4.10 §16). The alternative that keeps availability by trusting a manifest that deactivation cannot update *is* the defect. This trade-off is the owner's to make, not the executor's.

### 10.3 What cannot be claimed

No latency figure, query count, or added frame cost is asserted anywhere in this record as a measured value. P7.4.10 records the per-frame cost as **`NOT MEASURED`** (R5), and no benchmark was run in this checkpoint.

---

## 11. Implementation-readiness gate

### 11.1 Blocking gate — P7.4.11

**All five blocking decisions are now `OWNER-APPROVED`.** The gate is satisfied as a *policy* gate; authorization to write code remains a separate owner act.

| # | Decision | Required before | Status at P7.4.10a | Status now | Blocks P7.4.11 |
|---|---|---|---|---|---|
| 1 | **D-P7410-01** — Authority | implementation | `PENDING` | **`OWNER-APPROVED`** | no (policy satisfied) |
| 2 | **D-P7410-02** — Manifest/DB disagreement | implementation | `PENDING` | **`OWNER-APPROVED`** | no (policy satisfied) |
| 3 | **D-P7410-03** — Database failure posture | implementation | `PENDING` | **`OWNER-APPROVED`** | no (policy satisfied) |
| 4 | **D-P7410-04** — Timeout policy **and numeric bounds** | implementation | `PENDING` | **`OWNER-APPROVED`** — all five sub-items with units | no (policy satisfied) |
| 5 | **D-P7410-05** — Attendance gate **and** residual-race acceptance | implementation | `PENDING` | **`OWNER-APPROVED`** — both halves | no (policy satisfied) |

**Gate result: 5 of 5 satisfied — `POLICY APPROVAL COMPLETE — IMPLEMENTATION MAY BE AUTHORIZED BY OWNER IN A SEPARATE CHECKPOINT`. P7.4.11 itself remains `NOT AUTHORIZED`.** This record does not grant it (§16.9).

### 11.2 Non-blocking decisions — classification, and its status after approval

| Decision | Classification | Justification |
|---|---|---|
| **D-P7410-06** — Replica policy | **`OWNER-APPROVED` — settled: primary only, no replica** | At P7.4.10a: implementation adds no replica routing — the default is a single per-connection DSN resolution (`db.py` :267), which is primary-only in effect; the decision becomes load-bearing the moment a deployment points the DSN at a replica. **Now settled, so the requirement is satisfied rather than outstanding** (§16.3). |
| **D-P7410-07** — Cross-call cache | **`OWNER-APPROVED` — settled: no cross-call status cache** | The recommended remediation scope excludes every cache (P7.4.10 §17: *"any cache (O5–O7)"* is explicitly out of scope), so the decision could not change this implementation either way. **It is now recorded**, which is the precondition P7.4.10a set for any cache work; O5/O6/O7 remain **blocked** for their own reasons (embedding-cache TTL is still unpriced), not for want of this decision. |
| **D-P7410-08** — Offline recognition | **`OWNER-APPROVED` — settled: refuse to start; no bypass flag** | The remediation touches composition and engine construction, and the live CLI's `AppSettings()`/DSN mismatch (F-P7410-01) means the DB-absent path is on the critical path of the fix itself, so implementation could not avoid choosing refusal vs explicit flag. At P7.4.10a it was recorded as a **strongly recommended sixth** rather than silently promoted above the five mandatory items; **the owner has now decided it explicitly** (§16.5). |
| **D-P7410-09** — Documentation correction | **`OWNER-APPROVED` — settled: correct §9.1, inside the implementation unit** | Documentation only; no behavioural dependency. It must follow, not precede, the approved authority contract. |

### 11.3 What this record does **not** do

As delivered by P7.4.10a it authorized nothing and left every decision unapproved (**0 before, 0 after**). After the P7.4.10b amendment it records nine approvals and one satisfied policy gate (**0 approved before P7.4.10b, 9 after**) — but it still does not authorize P7.4.11, exempt any decision, permit an "implementation to be adjusted later", or allow any decision to be settled by a code comment. Approving a policy is not authorizing a checkpoint (§16.9).

---

## 12. Outstanding owner questions

Each is phrased so a single explicit answer can be transcribed into §8 without interpretation.

| # | Question to the owner | Decision |
|---|---|---|
| Q1 | Do you approve PostgreSQL `employee.is_active` as the sole authority for recognition and attendance eligibility? | D-P7410-01 |
| Q2 | If yes to Q1, when manifest and DB disagree in the permissive direction (manifest inactive, DB active), does the employee remain eligible? | D-P7410-02 |
| Q3 | When the authority cannot be queried, must the decision be refused (fail closed), and must the loop survive the refusal or end the run? | D-P7410-03 |
| Q4 | What connection timeout, statement timeout, and total lookup budget apply — in **numbers with units** — and are they fixed or configurable? | D-P7410-04 |
| Q5 | Is active status enforced at recognition, at attendance mutation, or both? | D-P7410-05 |
| Q6 | Do you accept the residual race between the attendance-time read and the durable append as a documented limitation, given it cannot be closed in the current architecture? | D-P7410-05 |
| Q7 | May eligibility reads ever be served from a replica, and if so under what freshness guarantee? | D-P7410-06 |
| Q8 | Is any cross-call caching of active status permitted? If yes, with what invalidation mechanism and TTL? | D-P7410-07 |
| Q9 | When no database is configured, must recognition refuse, or may an operator enable an explicit acknowledged mode? | D-P7410-08 |
| Q10 | Should `DB_DESIGN.md` §9.1 be corrected, and inside P7.4.11 or in a separate documentation unit? | D-P7410-09 |

**Q4 cannot be answered with a direction.** It requires values. A directional answer ("set some finite bound") would not unblock implementation, because the executor would then be inventing the policy — F-P7410A-05.

### 12.1 All ten questions are now answered (P7.4.10b §3)

| # | Decision | Answer recorded |
|---|---|---|
| Q1 | D-P7410-01 | Yes — PostgreSQL `employee.is_active` is the sole authority for recognition and attendance eligibility |
| Q2 | D-P7410-02 | Yes — manifest inactive + DB active remains eligible, subject to every independent integrity check |
| Q3 | D-P7410-03 | Refuse: fail closed, typed `EligibilityUnavailable`, no fallback, no retry |
| Q4 | D-P7410-04 | **2 seconds** connect · **250 milliseconds** statement · **3 seconds** total · **configurable** with validated bounds · typed fail-closed outcome, no retries |
| Q5 | D-P7410-05 | Both — recognition filtering **and** the attendance authorization boundary |
| Q6 | D-P7410-05 | Accepted — the residual check-to-append race is documented, with no cross-store atomicity claim |
| Q7 | D-P7410-06 | Primary only; no replica in this remediation |
| Q8 | D-P7410-07 | No cross-call status cache; call-scoped snapshot within one decision only |
| Q9 | D-P7410-08 | Refuse to start when DB eligibility cannot be enforced; no implicit offline mode; **no operator bypass flag** |
| Q10 | D-P7410-09 | Yes — correct `DB_DESIGN.md` §9.1 |

**One sub-question the approvals did not settle, recorded rather than resolved:** D-P7410-03 named two sub-choices (posture, and whether the live loop withholds the frame or stops the run). The approval settles the **posture** (fail closed, typed, no retry) and forbids the failure from authorizing recognition or attendance, but it does not state the loop's mid-run behaviour on a *transient* refusal. D-P7410-08 settles the **startup** case (refuse to start). The remaining mid-run question was recorded as **F-P7410B-01** and must not be settled by implication during implementation.

**Resolved subsequently (P7.4.10c).** The paragraph above is retained as the state of the question at P7.4.10b — not as a live gap. P7.4.10c §1 supplies the owner's explicit mid-run policy (frame rejection, temporal/liveness evidence invalidation, loop continuity, fresh evidence before attendance resumes), recorded in §17. The implementation obligation is now defined; its verification is not.

---

## 13. Decision change-control process

### 13.1 How a decision becomes approved

1. The owner states the decision explicitly in an authorized input (a checkpoint authorization, a decision ledger entry, or an equivalently explicit statement).
2. The option is identified by ID and by the wording used, without broadening it.
3. The decision is transcribed into §8 of this record — or into a successor record if this one is closed — with `OWNER-APPROVED`, the exact quoted text, and the date **only if the owner supplied one**.
4. Any additional scope the owner states (e.g. "TLS-only" or "primary plus a named replica") is recorded verbatim as a qualifier, never expanded.
5. Only then may the corresponding row in §11 change.

### 13.2 Rules

* **No inference, ever.** Acceptance of this record, acceptance of a checkpoint disposition, silence, or continued work does not approve anything.
* **Recommendation ≠ approval.** §9 stays marked unapproved even after a decision is approved elsewhere; if the owner's answer differs from the recommendation, the recommendation is superseded and both are recorded.
* **Immutability of delivered evidence.** This file is a delivered artifact. Later changes must not rewrite its recorded statuses; a re-issued record supersedes it, or an amendment unit appends an explicit correction that names the field changed.
* **Rejection is recorded.** `OWNER-REJECTED` requires the same evidence discipline as approval; a rejected direction must not reappear as though it were merely pending.
* **Deferral requires a reason and a trigger.** `DEFERRED` must name why it can wait and what event forces it (e.g. "before any cache work is authorized"). No decision is `DEFERRED` in this record.
* **Numeric values are transcribed, not derived.** No timeout, TTL, or budget may be computed, estimated, or defaulted by an executor.
* **Partial decisions stay partial.** If the owner answers the gate-placement half of D-P7410-05 but not the residual-race half, the decision remains `PENDING` with the answered half recorded as provisional scope.
* **Authorization does not flow backwards.** Approving a decision does not authorize a checkpoint; P7.4.11 requires its own authorization.

### 13.3 Dependency of decisions on one another

| Dependency | Consequence |
|---|---|
| 02 depends on 01 | A disagreement policy is meaningless unless an authority is named first |
| 03 depends on 01 | The failure posture is a property of the chosen authority |
| 05 depends on 01 and 03 | The attendance gate re-reads the same authority and inherits its failure posture |
| 09 depends on 01 and 02 | The documentation must describe the approved contract, not a recommended one |
| 08 interacts with 03 | Both define what happens when no authority is reachable; they must not contradict |

A partial approval set that breaks one of these dependencies is recorded as incomplete rather than as sufficient — F-P7410A-06.

### 13.4 Dependency closure at the P7.4.10b amendment

The closure is now satisfied in full: 01 → 02 → 09, 01 → 03 → 05, 01+03 → 05, and 03 ↔ 08 (both fail closed; 08 adds the startup refusal, 03 governs per-lookup failure). No dependency is answered by implication. At the time of this subsection one sub-choice remained partial — **F-P7410B-01** (mid-run loop behaviour). It is now settled by explicit owner approval in P7.4.10c (§17.3), so no dependency remains partial. Verification detail: §16.6 and §17.5.

---

## 14. Final disposition

### 14.1 Findings from this checkpoint

| ID | Severity | Finding | Evidence | Status |
|---|---|---|---|---|
| **F-P7410A-01** | Info | P7.4.10 §11 states cache rules must carry *"an explicitly approved TTL (D-P7410-03)"*, but the TTL/consistency decision is **D-P7410-07**; §15 assigns it there. A reader following the citation would settle the wrong decision. | P7.4.10 §11 vs §15 (`SOURCE-VERIFIED`) — **re-confirmed at P7.4.10b**: `:315` cites `D-P7410-03`, `:450` assigns the TTL to `D-P7410-07` | **CORRECTED BY RESTATEMENT** in §16.8. The predecessor file is left unmodified (delivered artifact; out of the P7.4.10b change surface). |
| **F-P7410A-02** | Info | P7.4.10 §8 (V5 row) says *"today nothing bounds it — §11 R2"*, but **R2 lives in §16** ("Risks and trade-offs"); §11 is the snapshot/cache contract. | P7.4.10 §8, §11, §16 (`SOURCE-VERIFIED`) — **re-confirmed at P7.4.10b**: `:235` says "§11 R2", R2 is at `:461` (§16) | **CORRECTED BY RESTATEMENT** in §16.8. Predecessor file left unmodified. |
| **F-P7410A-03** | Low | D-P7410-06's recommendation is not stated identically in the two governing texts: P7.4.10 §15 recommends **"Primary read only"**, while re-authorization §5 recommends only *"do not assume replica reads are safe without an explicit freshness guarantee"* — the latter does not exclude a replica that carries an approved guarantee. An owner answer must therefore state **which** of the two it approves (prohibition, or permission-with-guarantee), or the implementation will read the ambiguity in whichever direction suits it. | §7.6 above; P7.4.10 §15; authorization §5 | **CLOSED BY OWNER APPROVAL** — P7.4.10b §3 states a **prohibition** ("Do not introduce a replica in this remediation"), i.e. the P7.4.10 §15 reading. No permission-with-guarantee was approved. |
| **F-P7410A-04** | Low–Medium | The implementation gate is stated inconsistently. P7.4.10 §17: *"D-P7410-01/02/03 must be decided before code … D-P7410-04 may be decided during implementation but must be settled before verification."* Re-authorization §7: D-P7410-04 must be approved before P7.4.11 at all. **This record applies the stricter rule** (§11.1) because the authorization governs the checkpoint, and records the difference rather than smoothing it over. | P7.4.10 §17; authorization §7 | **RESOLVED IN PRACTICE** — the stricter rule was applied and D-P7410-04 is now approved with values *before* any implementation, so neither reading is violated. The textual divergence in P7.4.10 §17 is **not** repaired. |
| **F-P7410A-05** | Medium | D-P7410-04 is answerable *directionally* but not *actionably*: no numeric value, unit, or configurability statement exists in any authorized text. A directional approval would leave the executor to invent the policy value, which is precisely what the decision exists to prevent. This decision cannot be closed by a yes/no. | §7.4 field 11; authorization §5 | **POLICY RESOLVED — ENFORCEMENT UNVERIFIED** — values and units are now supplied (§16.4). No bound has been enforced in code, and no latency or timeout behaviour has been measured; closing this finding requires implementation **and** a test that asserts the bound. |
| **F-P7410A-06** | Low | The nine decisions are not independent (01←02, 01←03, 01+03←05, 01+02←09, 03↔08). A partial approval set can satisfy §11.1's five-item checkbox while leaving a dependent decision unanswerable — for example approving 01 and 05 without 03 leaves the attendance gate with no defined behaviour when the authority is unavailable. The gate must be evaluated on the dependency closure, not on the five rows individually. | §13.3 above | **ADDRESSED** — all nine are approved, so the closure is satisfied with no dependent decision left unanswerable (§13.4, §16.6). The governance rule itself remains in force for future decisions. |

**Amendment note (P7.4.10b).** Approving a policy closes **decision** gaps. It closes no **technical** finding. **F-P749-01 remains `OPEN`** (High): a decision record neither implements nor mitigates it. **F-P7410-01 (High) — live `AppSettings()` carries no DSN — remains `OPEN`**, as do **F-P7410-02 (High) — no connect/statement timeout exists in the code —** and **F-P7410-03 (Medium) — no batch read, one connection per call —**. D-P7410-04's approval gives the implementation a value to enforce; it does not enforce it, and therefore does not close F-P7410-02. F-P749-02…F-P749-09 and F-P7410-01…F-P7410-07 remain as recorded in P7.4.9/P7.4.10.

One new finding was recorded by this amendment: **F-P7410B-01** — the live loop's mid-run behaviour on a transient eligibility refusal (withhold the frame vs end the run) was unstated at that point (§12.1, §16.7).

**Subsequently resolved as a policy decision (P7.4.10c).** The owner has stated the mid-run policy explicitly (§17). The finding's status is now `POLICY RESOLVED — IMPLEMENTATION UNVERIFIED`: the policy gap is closed, the behaviour is not implemented and not tested.

### 14.2 Deviations

1. **Zero approvals recorded.** This is the correct outcome under re-authorization §6, not an omission: no option for any decision appears in the authorized material.
2. **`tools/run_integration_demo.py` has no full predecessor hash.** P7.4.10 §3.1 recorded none (its §18.2 deviation 3 acknowledges this). The full value is recorded in §5 from this checkpoint's own measurement and the stopped attempt's preflight, labelled as the authorization prescribes rather than claimed as a match.
3. **Two predecessor citation defects were found** (F-P7410A-01/02) and are **not** repaired — P7.4.10 is a delivered artifact and is not modified by this checkpoint.
4. **`DB_DESIGN.md` was read but not edited**, as required; §9.1's current text is quoted at :903–907 for D-P7410-09.
5. **No test, benchmark, database query, camera, biometric or attendance access occurred.** All P7.4.10 §14 verification rows are cited as proposed, never as run.

**Deviations introduced by the P7.4.10b amendment:**

6. **The amendment is an in-place amendment, not a re-issued record.** §13.2 offers two mechanisms (supersede, or append an explicit correction naming the changed field). P7.4.10b §4 explicitly requires in-place status changes, so the amendment is applied in place **and** every prior status is preserved verbatim in §16.2 with a field-level change list in §16.8. No historical statement was deleted.
7. **Two predecessor citation defects (F-P7410A-01/02) remain uncorrected in P7.4.10 itself.** They are corrected *by restatement* here (§16.8) because P7.4.10 is a delivered artifact outside the P7.4.10b change surface.
8. **Owner approvals were transcribed, not interpreted.** Where an approval was silent (D-P7410-03's mid-run loop behaviour) the gap was recorded as a finding rather than filled — F-P7410B-01. That silence was later filled by an **explicit owner approval** (P7.4.10c §17), not by interpretation.

### 14.3 Disposition

**As delivered (P7.4.10a): `COMPLETE WITH FINDINGS`.** The following is the disposition at that delivery, preserved unchanged as history:

* Preflight passed in full on the re-authorized baseline (`9f5d759d…`, clean tree, both report hashes exact, target absent).
* All nine decisions recorded with every required field; all nine `PENDING` with owner decision `NOT PROVIDED` and evidence `NONE`.
* All eight fully-hashed eligibility sources byte-identical to the P7.4.10 baseline; the ninth labelled per the authorization's fallback wording.
* **Zero** decisions approved, **zero** numeric values invented, **zero** files other than this one created or modified, **zero** Git writes.
* Six findings recorded — two predecessor citation defects, one recommendation-wording divergence, one gate inconsistency, one actionability gap (timeouts), one dependency risk.
* **P7.4.11 is `NOT AUTHORIZED`.**

**After the P7.4.10b amendment: `AMENDED — POLICY APPROVAL COMPLETE`.**

* All nine decisions now carry `OWNER-APPROVED`, transcribed from P7.4.10b §3, with D-P7410-04's five sub-items recorded in units (§16.4) and D-P7410-08's refusal posture recorded (§16.5).
* The implementation gate reads **5 of 5 satisfied** (§11.1) and the dependency closure is verified (§13.4, §16.6).
* Two predecessor citation defects are corrected by restatement; three findings are closed by the approvals (F-P7410A-03, -04, -06); one is closed at policy level only (**F-P7410A-05** — enforcement unverified); two remain open as documentation defects in the unmodified predecessor (F-P7410A-01/-02).
* One new finding: **F-P7410B-01** (mid-run loop behaviour after a transient refusal) — since resolved as **policy** by P7.4.10c (§17); implementation and its verification remain outstanding.
* **No technical finding was closed by approval.** F-P749-01, F-P7410-01, F-P7410-02 and F-P7410-03 remain `OPEN`.
* **P7.4.11 is still `NOT AUTHORIZED`** and no implementation was performed.

Stopping here as authorized: no eligibility remediation, no timeout or cache implementation, no source or test change, no optimization, no testing, no benchmarking, no deployment, no authorization of P7.4.11.

---

## 15. Next checkpoint recommendation

**Recommendation only — `NOT AUTHORIZED`.**

**As delivered (P7.4.10a) the recommended next unit was a decision-approval input from the owner.** That input has since been supplied (P7.4.10b §3); this section is retained as history and updated below.

**After the P7.4.10b amendment, the recommended next unit is `P7.4.11 — Recognition Eligibility Remediation Implementation`, which the owner may authorize.** It is recommended, not granted:

1. The policy gate is satisfied — `OWNER-APPROVED` on all nine decisions, with D-P7410-04 carrying five values with units (§16.4). **5 of 5, not 0 of 5.**
2. Its scope should be exactly P7.4.10 §17, with the §14 matrix (V1–V13, V15–V19, V21; V14/V20 recommended; V22 regression) as its acceptance gate, plus the timeout rows V4/V5 and the empty/duplicate-ID and batch-count rows V10/V11 that D-P7410-04 and D-P7410-07 now make testable.
3. Its first task should still be **measuring** the per-frame lookup cost: P7.4.10 records that cost as `NOT MEASURED`, and the approved 2 s / 250 ms / 3 s values are policy defaults, not evidence of suitability (§16.4).
4. D-P7410-08 is now settled (refuse to start, no bypass flag), so the DB-absent path must be implemented as a refusal at the composition boundary — never gated on `settings.database_url` (F-P7410-01).
5. **F-P7410B-01 is now settled** (P7.4.10c, §17): a mid-run refusal rejects the affected frame, **invalidates temporal/liveness evidence**, keeps the camera loop alive, and requires fresh successful eligibility checks **and** fresh evidence before attendance can resume. P7.4.11 must **implement and verify** that behaviour — it may not re-choose it.

---

## 16. Amendment — P7.4.10b owner decision resolution

### 16.1 Approval source and authority

| Item | Value |
|---|---|
| Authorizing checkpoint | **P7.4.10b — Owner Decision Resolution & Approval Record**, dated 2026-11-30 |
| Approval instrument | P7.4.10b §3, "Owner-approved decisions" — nine subsections, each marked **Status: OWNER-APPROVED** |
| Nature of the instrument | decision/documentation only; it authorizes no code, no test execution, no deployment, and does not authorize P7.4.11 |
| Decisions covered | D-P7410-01 … D-P7410-09, **all nine** |
| Values supplied | D-P7410-04: five sub-items including three numbers with units and one configurability statement |
| Transcription rule applied | recorded as stated; no broadening, no inference, no computed or defaulted value |

This document is not an approval instrument. §16.2–§16.8 record the approvals that P7.4.10b §3 states.

### 16.2 Preserved P7.4.10a statuses (before → after)

Every status below was recorded at P7.4.10a delivery and is preserved verbatim; none was erased by the amendment.

| Decision | Owner decision at P7.4.10a | Approval status at P7.4.10a | Approval evidence at P7.4.10a | Owner decision now | Status now |
|---|---|---|---|---|---|
| D-P7410-01 | `NOT PROVIDED` | `PENDING` | `NONE` | PostgreSQL sole authority | `OWNER-APPROVED` |
| D-P7410-02 | `NOT PROVIDED` | `PENDING` | `NONE` | DB active wins; DB inactive ⇒ ineligible | `OWNER-APPROVED` |
| D-P7410-03 | `NOT PROVIDED` | `PENDING` | `NONE` | Fail closed, typed, no fallback, no retry | `OWNER-APPROVED` |
| D-P7410-04 | `NOT PROVIDED` | `PENDING` | `NONE` | 2 s / 250 ms / 3 s · configurable · fail closed | `OWNER-APPROVED` |
| D-P7410-05 | `NOT PROVIDED` (both parts unanswered) | `PENDING` | `NONE` | Both gates; residual race accepted | `OWNER-APPROVED` |
| D-P7410-06 | `NOT PROVIDED` | `PENDING` | `NONE` | Primary only; no replica | `OWNER-APPROVED` |
| D-P7410-07 | `NOT PROVIDED` | `PENDING` | `NONE` | No cross-call status cache | `OWNER-APPROVED` |
| D-P7410-08 | `NOT PROVIDED` | `PENDING` | `NONE` | Refuse to start; no bypass flag | `OWNER-APPROVED` |
| D-P7410-09 | `NOT PROVIDED` | `PENDING` | `NONE` | Correct `DB_DESIGN.md` §9.1 | `OWNER-APPROVED` |

### 16.3 Approved decisions — exact policy recorded

| ID | Approved option | Policy as approved |
|---|---|---|
| D-P7410-01 | (a) | PostgreSQL `employee.is_active` is the sole authoritative source for current employee **recognition eligibility and attendance eligibility**. The enrollment manifest is **not** the current active-status authority. |
| D-P7410-02 | (a) | Manifest inactive + DB active ⇒ **DB wins**, eligible only if every independent manifest/enrollment/embedding/integrity requirement passes. DB inactive ⇒ **ineligible regardless of manifest**. Missing or corrupt biometric records remain **fail-closed**. |
| D-P7410-03 | (a) | Authoritative eligibility unobtainable ⇒ **fail closed**: no manifest fallback; not classified as `UNKNOWN` or `NO_CANDIDATES`; raise/return typed `EligibilityUnavailable` (or approved equivalent); **no automatic retry**; the failure must not authorize recognition or attendance. |
| D-P7410-04 | (a) with values | Bounded and configurable: **2 s** connect, **250 ms** statement, **3 s** total budget (**enforced**, not merely declared), configurable with validated bounds, typed fail-closed outcome, **no automatic retries**. |
| D-P7410-05 | (c) + accepted residual | Enforce at (1) recognition eligibility filtering and (2) the attendance authorization boundary immediately before mutation/event creation. Inactive **or nonexistent** ⇒ refused. Lookup failure ⇒ fail closed. **No event and no attendance-state mutation on refusal.** The check-to-append race is **accepted and must be documented**; **no cross-store atomicity claim**. |
| D-P7410-06 | (a) | **Primary** PostgreSQL only for authoritative active-status reads. **No replica** in this remediation. |
| D-P7410-07 | (a) | **No cross-call** employee active-status cache. A call-scoped/batch snapshot is allowed **within a single recognition decision only**. No process-wide, global, long-lived or cross-recognition caching. |
| D-P7410-08 | (a) | Live recognition **must refuse to start** when authoritative DB eligibility cannot be enforced. No implicit offline mode; no manifest fallback; **no operator bypass flag** in this checkpoint; the composition boundary fails clearly and safely. |
| D-P7410-09 | (a) | Correct `DB_DESIGN.md` §9.1 so it matches D-P7410-01/02, distinguishing PostgreSQL authority from the manifest's enrollment/biometric-and-integrity role. No unrelated DB design content. |

### 16.4 Timeout policy (D-P7410-04) — approved values

| Sub-item | Approved value | Unit | Status |
|---|---|---|---|
| Connection timeout | **2** | seconds | `OWNER-APPROVED` |
| Statement / query timeout | **250** | milliseconds | `OWNER-APPROVED` |
| Total eligibility lookup budget | **3** | seconds | `OWNER-APPROVED` — must be **enforced** |
| Fixed vs configurable | **Configurable** | — | `OWNER-APPROVED` — approved defaults above, validated bounds |
| Timeout outcome | Typed `EligibilityUnavailable`; fail closed; no automatic retries | — | `OWNER-APPROVED` |

**Approved rationale, as recorded by the owner:**

* The employee active-status query is expected to be narrow and indexed.
* Connection and statement timeouts bound the primary failure modes.
* The total lookup budget bounds the overall operation.
* Configurability provides operational flexibility.
* Automatic retries are prohibited to avoid compounding recognition-loop latency.
* Database delay must not invalidate or contaminate liveness/temporal evidence or create stale attendance authorization.

**Status of these values: `OWNER-APPROVED` policy defaults — `NOT MEASURED`.** They are not proof of database latency and not proof of camera-loop suitability. Real performance validation remains outstanding, and the approved rationale's last clause (database delay must not contaminate liveness/temporal evidence) is an **implementation obligation**, not a measured property — with a 30 fps `target_fps` the temporal evidence window is 10 frames ≈ 333 ms, which every approved bound exceeds. Reconciling the budget with the evidence window is implementation work, not something approval has settled.

**No further numeric value is approved.** Any additional bound that existing infrastructure strictly requires must be recorded as an implementation constraint needing separate owner approval, never invented.

### 16.5 DB-less live recognition policy (D-P7410-08)

| Situation | Approved behaviour | Forbidden |
|---|---|---|
| No DSN configured in the live recognition path | **Refuse to start**, clearly and safely, at the composition boundary | Silent permissive start; implicit offline recognition |
| Database unreachable at startup | **Refuse to start** | Continuing with manifest active status |
| `settings.database_url` is `None` while the environment supplies a DSN (F-P7410-01) | Build the authority from the connection layer; do **not** gate on `settings.database_url` | Treating the settings field as the authority for "is a database configured" |
| Operator wishes to run without a database | Not available in this checkpoint | Any bypass flag or acknowledgment switch |

**No implicit offline mode, no manifest fallback, no bypass flag.** The policy is **refusal** (option (a)), not the explicit-loud-flag alternative (option (c)) that P7.4.10 §15 also listed.

### 16.6 Dependency closure and gate verification

| Check | Result |
|---|---|
| D-P7410-01 approved | **YES** |
| D-P7410-02 approved | **YES** |
| D-P7410-03 approved | **YES** |
| D-P7410-04 approved with all five sub-items | **YES** (§16.4) |
| D-P7410-05 approved (both halves) | **YES** |
| D-P7410-06 approved | **YES** |
| D-P7410-07 approved | **YES** |
| D-P7410-08 approved | **YES** (§16.5) |
| D-P7410-09 approved | **YES** |
| Dependency 01 ← 02 | satisfied |
| Dependency 01 ← 03 | satisfied |
| Dependency 01 + 03 ← 05 | satisfied |
| Dependency 01 + 02 ← 09 | satisfied |
| Dependency 03 ↔ 08 (no contradiction) | satisfied — 08 adds the **startup** refusal, 03 governs **per-lookup** failure; both fail closed |

**Gate result: `POLICY APPROVAL COMPLETE — IMPLEMENTATION MAY BE AUTHORIZED BY OWNER IN A SEPARATE CHECKPOINT`.**

### 16.7 Findings disposition after approval

| Finding | Status at P7.4.10a | Status now | Justification |
|---|---|---|---|
| F-P7410A-01 | `OPEN` (predecessor citation) | **CORRECTED BY RESTATEMENT** (§16.8) | Verified again at P7.4.10b. P7.4.10 itself unmodified (delivered artifact). |
| F-P7410A-02 | `OPEN` (predecessor citation) | **CORRECTED BY RESTATEMENT** (§16.8) | Verified again. P7.4.10 unmodified. |
| F-P7410A-03 | `OPEN` (divergent 06 wording) | **CLOSED BY OWNER APPROVAL** | Approval states a **prohibition** on replicas, matching P7.4.10 §15. |
| F-P7410A-04 | `OPEN` (gate inconsistency) | **RESOLVED IN PRACTICE** | Stricter rule applied; 04 approved before implementation. Textual divergence unrepaired. |
| F-P7410A-05 | `OPEN` (04 not actionable) | **POLICY RESOLVED — ENFORCEMENT UNVERIFIED** | Values exist now; nothing enforces or measures them yet. |
| F-P7410A-06 | `OPEN` (dependency risk) | **ADDRESSED** | All nine approved; closure verified in §16.6. |
| **F-P7410B-01** | — | **POLICY RESOLVED — IMPLEMENTATION UNVERIFIED** | `OWNER-APPROVED` by **P7.4.10c §1** (2026-11-30): mid-run refusal rejects the frame, invalidates temporal/liveness evidence, keeps the loop alive, fails closed, no fallback, no retry, sanitized operator feedback, fresh evidence before recovery (§17.2–§17.4). **Nothing is implemented or tested**; the technical finding stays open until the behaviour is demonstrated (§17.6). |
| F-P749-01 | `OPEN` (High) | **`OPEN`** | Approval implements nothing. |
| F-P7410-01 | `OPEN` (High) | **`OPEN`** | `AppSettings()` still carries no DSN; no code changed. |
| F-P7410-02 | `OPEN` (High) | **`OPEN`** | Still zero `timeout` occurrences in `db.py` / `employee_repository.py` / `db_employee_repository.py`. Approval supplies a value to enforce; it enforces nothing. |
| F-P7410-03 | `OPEN` (Medium) | **`OPEN`** | No batch read exists; the per-call connection pattern is unchanged. |

**No technical finding was closed by an owner approval.**

### 16.8 Internal reference corrections and field-level change list

**Corrections (predecessor text left unmodified; correct reference restated here):**

| Defect | Wrong reference in P7.4.10 | Correct reference | Restated as |
|---|---|---|---|
| F-P7410A-01 | `:315` — *"an explicitly approved TTL (D-P7410-03)"* | **D-P7410-07** (P7.4.10 §15, `:450`; confirmed by this record §7.7) | Any cross-call cache TTL is governed by **D-P7410-07**, which now prohibits a cross-call status cache outright. |
| F-P7410A-02 | `:235` — *"today nothing bounds it — §11 R2"* | **§16 R2** (P7.4.10 `:461`, "Risks and trade-offs") | The unbounded-wait hazard is risk **R2 in P7.4.10 §16**, and is addressed by D-P7410-04. |

**Fields changed by this amendment (per §13.2's requirement to name each changed field):**

| # | Location | Field | Change |
|---|---|---|---|
| 1 | Front matter | `Amended` line + document contract | amendment notice added; contract's "no owner decision exists" sentence superseded |
| 2 | §1 | Authorization, Owner-approved, Pending, Implementation authority | counts 0→9 and 9→0; policy gate noted; P7.4.11 still not authorized |
| 3 | §1 | Scope-boundary paragraph | restated post-amendment |
| 4 | §6 | summary table + totals + rationale paragraph | recommendation column preserved; owner decision and status columns updated; historical column added |
| 5 | §7.1–§7.9 | fields 8, 9, 10 | owner decision, approval status (`PENDING`→`OWNER-APPROVED`), evidence (source = P7.4.10b §3) |
| 6 | §7.4 | field 11 sub-items, field 12 | five sub-items set with units; enforcement obligation recorded |
| 7 | §8.2 | status table + note | nine rows → `OWNER-APPROVED`; "no entry exists" replaced by the amendment note |
| 8 | §9 | common caveat | supersession note; recommendations are not approval evidence |
| 9 | §11.1 | gate table + result | 0 of 5 → 5 of 5 satisfied; P7.4.11 still `NOT AUTHORIZED` |
| 10 | §11.2 | four classification rows | 06/07/08/09 reclassified as settled |
| 11 | §11.3 | closing paragraph | "0 before, 0 after" → "0 approved before P7.4.10b, 9 after" |
| 12 | §12 | new §12.1 | all ten questions answered; F-P7410B-01 recorded |
| 13 | §13.4 | new subsection | dependency closure verified |
| 14 | §14.1 | six finding statuses + amendment note | statuses re-dispositioned; technical findings kept `OPEN` |
| 15 | §14.2 | deviations 6–8 | amendment mechanism, uncorrected predecessor citations, transcription discipline |
| 16 | §14.3 | disposition | historical `COMPLETE WITH FINDINGS` preserved and labelled; amended disposition added |
| 17 | §15 | recommendation | next unit is now P7.4.11, recommended not granted |
| 18 | §16 | new section | this amendment |

**Not changed:** §2 (baseline), §3 (preflight), §4 (report hashes), §5 (source hashes), §7 fields 1–7 and 11–12 except as listed, §10 (implications), §12's original question table, §13.1–§13.3.

### 16.9 What approval does not do

Owner approval resolves **policy**. It does not:

* implement code, or change any application, test, configuration, schema, migration or dependency file;
* resolve source-level defects — F-P749-01, F-P7410-01, F-P7410-02 and F-P7410-03 remain `OPEN`;
* prove timeout **enforcement** — the values are approved, nothing enforces them;
* validate camera timing, perform calibration, or measure latency (all `NOT MEASURED`);
* close a finding that requires code or measurement;
* authorize `P7.4.11` or any subsequent checkpoint — that requires a separate owner act.

**`P7.4.11` remains `NOT AUTHORIZED` in this document.**

**Not recommended and not authorized:** authorizing P7.4.11 against this record, treating "no owner objection" as approval, or beginning optimization work — O2/O3/O4 and a listing-only O8 remain independently unblocked by P7.4.10, but no optimization checkpoint is authorized by this document.

---

## 17. Amendment — P7.4.10c mid-run eligibility failure policy closure

### 17.1 Authorization source

| Item | Value |
|---|---|
| Authorizing checkpoint | **P7.4.10c — Mid-Run Eligibility Failure Policy Closure**, dated **2026-11-30** |
| Approval instrument | P7.4.10c §1, "F-P7410B-01 — Mid-run eligibility failure behavior", marked **Status: OWNER-APPROVED / POLICY RESOLVED** |
| Subject | behaviour of an already-running camera session when authoritative PostgreSQL eligibility cannot be obtained for a frame |
| Nature | policy decision, documentation only — no code, no test execution, no deployment, no authorization of P7.4.11 |
| Scope of amendment | this record (§17 and the pointers in §1, §12.1, §13.4, §14.1–§14.3, §15, §16.7); the P7.4.10b report is **not** modified |

### 17.2 Approved mid-run behaviour — exact policy

When authoritative PostgreSQL employee eligibility cannot be obtained during a running camera session, the implementation **must**:

| # | Requirement | Normative statement |
|---|---|---|
| 1 | **Reject the frame** | The current frame is rejected for recognition **and** attendance purposes. No recognition decision is produced from it. |
| 2 | **Invalidate evidence** | Temporal and liveness verification state is **reset or invalidated**. No liveness evidence may bridge the database eligibility outage, and previously accumulated temporal evidence must **not** authorize recognition after the outage. |
| 3 | **Keep the loop running** | A transient eligibility failure must **not** unnecessarily terminate the camera session. The loop continues. |
| 4 | **Fail closed** | No recognition authorization, **no attendance event**, and **no attendance state mutation** for the affected frame. |
| 5 | **No fallback** | The enrollment manifest's active status must **not** substitute for PostgreSQL. |
| 6 | **No automatic retry** | The failed eligibility lookup is **not** retried for the same frame. |
| 7 | **Sanitized operator feedback** | A safe, sanitized eligibility-unavailable warning/status is reported. No DSN, SQL, employee identifier, exception internals, biometric information or other sensitive data is exposed. |
| 8 | **Recovery** | Subsequent frames may resume normal processing **only** after authoritative eligibility checks succeed **and** new valid temporal/liveness evidence is established. **No pre-outage evidence may be reused.** |

**This resolves the previously open loop half of D-P7410-03.** D-P7410-03's approval decided the *posture* (fail closed, typed, no fallback, no retry) and left the loop's mid-run behaviour unstated; F-P7410B-01 recorded that gap. The owner now decides it: **withhold the affected frame and keep the loop alive**, which was P7.4.10 §15's recommended alternative and is **not** the "stop the run" option. The decision is a **refinement of D-P7410-03 within its approved posture**, not a change to it.

### 17.3 Startup failure vs mid-run failure — the distinction

| Condition | Timing | Approved behaviour | Source |
|---|---|---|---|
| No DSN / database eligibility cannot be enforced | **startup**, composition boundary | **Refuse to start**; the session never begins | D-P7410-08 (§16.5) |
| Authoritative lookup fails or times out | **mid-run**, running session | **Reject the affected frame**, invalidate temporal/liveness evidence, **keep the loop alive**, report a sanitized status | D-P7410-03 (posture) + **P7.4.10c** (loop behaviour) |
| Authority unimplementable at all | startup | Refuse; no bypass flag | D-P7410-08 |

The two are **not** interchangeable and neither may be extended to cover the other: a startup refusal must never be softened into "start and reject frames", and a mid-run refusal must never escalate into "stop the run". Both fail closed; only the lifecycle boundary differs.

### 17.4 Temporal / liveness evidence invalidation — mandatory

This is a **normative implementation obligation**, not advisory:

1. An eligibility-lookup failure **invalidates** the temporal/liveness state for the session (or for the affected identity, where the engine's state is per-identity) **before** the next frame is processed.
2. Verified or partially collected evidence accumulated **before** the failure must not be counted, reused, or combined with evidence collected after it.
3. Attendance may resume **only** after (a) an authoritative eligibility lookup succeeds **and** (b) **new** evidence satisfies temporal verification (3 consistent frames inside the 10-frame window, `config.py` :378–382) from scratch.
4. The reset is **not** a cache and must not be confused with one: D-P7410-07 prohibits retaining employee **status** across calls, whereas this requirement discards **evidence** accumulated in memory. Neither is a licence to retain either.
5. No attendance state mutation (cooldown anchor, check-in anchor, open-session record) may occur for the affected frame — consistent with D-P7410-05.
6. The mechanism is not specified here. Whether the engine resets, epochs, or invalidates its temporal state is an implementation choice **provided** requirements 1–3 hold; the choice must be argued in the implementation report, not assumed.

### 17.5 Consistency check against D-P7410-01 … D-P7410-09

| Decision | Approved policy | Consistent with P7.4.10c? |
|---|---|---|
| D-P7410-01 | PostgreSQL sole authority | **Yes** — a failed lookup yields no authorization, and no other store is consulted |
| D-P7410-02 | DB active wins; DB inactive ⇒ ineligible; biometric loss fail-closed | **Yes** — unaffected: 02 governs *successful* disagreement, 17.2 governs *absent* answers |
| D-P7410-03 | Fail closed, typed `EligibilityUnavailable`, no fallback, no retry | **Yes — extended, not altered**: 17.2 supplies the loop behaviour 03 left open; the posture, typing, no-fallback and no-retry rules are unchanged |
| D-P7410-04 | 2 s connect · 250 ms statement · 3 s total · configurable · no retries | **Yes** — a timeout is one way the lookup "cannot be obtained", so 17.2 governs its handling; **no timeout value or bound is changed** |
| D-P7410-05 | Both eligibility gates; refusal creates no event and mutates no state; residual race accepted | **Yes** — 17.2(4) restates it for the failure case; the accepted residual race is unaffected |
| D-P7410-06 | Primary only; no replica | **Yes** — no read path is added |
| D-P7410-07 | No cross-call status cache | **Yes** — evidence invalidation discards state; it caches nothing (§17.4(4)) |
| D-P7410-08 | Refuse to start without DB eligibility | **Yes** — startup refusal untouched; 17.3 keeps the two conditions distinct |
| D-P7410-09 | Correct `DB_DESIGN.md` §9.1 | **Yes** — unaffected; still implementation work |

**The six specific confirmations required at P7.4.10c §4:**

| Confirmation | Status |
|---|---|
| Startup DB failure remains a **refusal to start** | **Confirmed** — D-P7410-08 unchanged (§17.3) |
| Mid-run DB failure **rejects the affected frame without stopping the loop** | **Confirmed** — §17.2(1), (3) |
| A DB failure **invalidates/resets** liveness and temporal evidence | **Confirmed** — §17.2(2), §17.4 |
| **No** recognition/attendance authorization from the affected frame | **Confirmed** — §17.2(1), (4) |
| Recovery requires **fresh** eligibility checks **and fresh** evidence | **Confirmed** — §17.2(8), §17.4(3) |
| No manifest fallback; no automatic retry; sanitized warnings | **Confirmed** — §17.2(5), (6), (7) |

**No contradiction was found**, so no prior decision was altered. Nothing in §17 weakens, reinterprets or substitutes for an approved decision.

### 17.6 Findings disposition

| Finding | Status before P7.4.10c | Status now | Evidence |
|---|---|---|---|
| **F-P7410B-01** | `OPEN` (policy gap; `PENDING` a decision) | **POLICY RESOLVED — IMPLEMENTATION UNVERIFIED**, owner decision `OWNER-APPROVED` | P7.4.10c §1, 2026-11-30 (§17.1–§17.2) |
| F-P7410A-01 / -02 (predecessor citations) | `CORRECTED BY RESTATEMENT` | **unchanged** | no independent re-verification attempted here |
| F-P7410A-03 / -04 / -06 | `CLOSED` / `RESOLVED IN PRACTICE` / `ADDRESSED` | **unchanged** | none re-examined |
| F-P7410A-05 | `POLICY RESOLVED — ENFORCEMENT UNVERIFIED` | **unchanged** | still no enforcement or measurement |
| F-P749-01, F-P7410-01, F-P7410-02, F-P7410-03 | `OPEN` | **`OPEN`** | no code changed in P7.4.10c |

**The technical finding behind F-P7410B-01 is not closed.** Approved policy is not implemented behaviour. Closing it requires demonstrating, in an authorized implementation checkpoint, that:

* the current frame is rejected;
* temporal/liveness state is reset or invalidated;
* the camera loop continues safely;
* no recognition or attendance side effect occurs;
* the operator warning is sanitized; and
* recovery requires fresh evidence.

### 17.7 Implementation obligations (nothing implemented)

**`PROPOSED` verification rows for a future implementation checkpoint — not approved as test design, not executed:**

| Row | Scenario | Expected |
|---|---|---|
| V23 | Lookup fails mid-session, then succeeds on the next frame | affected frame produces no decision/event; loop continues; sanitized status emitted; next frame may decide only after fresh evidence |
| V24 | Violation: evidence accumulated pre-failure, lookup recovers | **no** authorization from the carried-over evidence; temporal verification restarts |
| V25 | Attendance-state side effects during the failure frame | no cooldown anchor change, no check-in anchor advance, no open-session mutation, no event |
| V26 | Manifest says active while the lookup fails | **no** fallback: no eligibility granted from manifest status |
| V27 | Sanitization of the operator warning | message carries no DSN, SQL, employee ID, exception internals or biometric detail |
| V28 | Retry attempt on the same frame | none — no second lookup for the same frame |

**Where the implementation must touch code (analysis only, `SOURCE-REVIEWED`):** the loop's error handling in both engine branches (`src/integration_demo.py`), the recognizer's raise path (`src/face_recognition.py:385`, `_resolved_active` :628), the engine's active gate (`src/attendance.py:604`, `_refuse_inactive` :880), and the temporal verifier's state lifecycle. No such change was made here.

### 17.8 What this amendment does not do

It does not implement, test, measure or deploy anything; it does not close F-P7410B-01's technical half; it does not change any timeout value, threshold, model, embedding, schema or journal format; it does not modify the P7.4.10b report or any predecessor report; and it does **not** authorize P7.4.11 or any other checkpoint. **`P7.4.11` remains `NOT AUTHORIZED`.**
