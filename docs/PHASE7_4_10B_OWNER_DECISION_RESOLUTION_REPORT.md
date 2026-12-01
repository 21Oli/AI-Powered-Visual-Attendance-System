# Phase 7 — P7.4.10b Owner Decision Resolution & Approval Record

**Project:** AI-Powered Visual Attendance System
**Phase:** 7 — Advanced Liveness & Optimization
**Checkpoint:** P7.4.10b — Owner Decision Resolution & Approval Record
**Mode:** DECISION-RECORD / DOCUMENTATION ONLY
**Date:** 2026-11-30
**Executor:** Freebuff
**Predecessor:** P7.4.10a — Eligibility Authority Decision Record (`COMPLETE WITH FINDINGS`, now amended in place)
**Predecessor:** P7.4.10 — Recognition Eligibility Remediation Design (`COMPLETE WITH FINDINGS`, unmodified)
**Predecessor:** P7.4.11 attempt — Recognition Eligibility Remediation Implementation (`BLOCKED` at preflight on the unresolved D-P7410-04/D-P7410-08 decisions; 0 files changed)

> **Document contract.** This report records work, not policy. Every owner position it states is transcribed from the explicit approvals in the P7.4.10b authorization §3. No application code, test, configuration, schema, migration, dependency, database, camera, biometric or attendance/audit artifact was read for business content, changed, or executed in this checkpoint. No Git mutation of any kind occurred. **P7.4.11 is not authorized by this checkpoint.**

---

## 1. Verdict

**`PASS WITH FINDINGS`**

The checkpoint's completion criteria are met: all nine decisions are recorded as `OWNER-APPROVED` with their explicit values; D-P7410-04's five sub-items and D-P7410-08's refusal posture are fully recorded; the decision record and this report agree; the implementation gate verifies as policy-ready; technical findings remain open and correctly classified; the document-only scope was preserved; and no Git mutation occurred.

**One new finding is recorded** (F-P7410B-01): D-P7410-03's *mid-run* sub-choice — withhold the frame or end the run after a **transient** eligibility refusal — is not stated in the approvals. D-P7410-08 settles only the **startup** case. It is recorded as open rather than filled by inference, and it does not block the policy gate.

---

## 2. Preflight baseline

| Item | Value | Evidence |
|---|---|---|
| Branch | `main`, tracking `origin/main`, up to date | `git rev-parse --abbrev-ref HEAD` (`EXECUTED`) |
| HEAD | `9f5d759d88f78ed144764b2a512157c8517d924f` | `git rev-parse HEAD` (`EXECUTED`) |
| `git status` | `?? docs/PHASE7_4_10A_ELIGIBILITY_AUTHORITY_DECISION_RECORD.md` — 0 staged, 0 modified | `git status --porcelain` (`EXECUTED`) |
| P7.4.10a decision record present | Yes — 540 L / 63,802 B, SHA-256 `684d0cd1…b8e97` | `wc`, `sha256sum` (`EXECUTED`) |
| P7.4.10 design present | Yes — 540 L / 52,722 B, SHA-256 `061e5fe0…88ead8` | `sha256sum` (`EXECUTED`) |
| Decision IDs and sub-items | 9 decisions, D-P7410-01…09; D-P7410-04 has 5 sub-items; D-P7410-05 has 2 halves | §7 and §15 of P7.4.10a (`VERIFIED`) |
| Findings F-P7410A-01…06 | All six present in P7.4.10a §14.1 | (`VERIFIED`) |
| Change since the blocked P7.4.11 attempt | **None.** No source, test or document was modified by that attempt (it stopped at preflight), and no source hash drifted | `git status`; nine-file `sha256sum` comparison (`VERIFIED`) |
| Pre-existing untracked files | Preserved — the P7.4.10a record is the only one, and it is amended in place, not replaced | (`VERIFIED`) |

**Stop conditions checked (P7.4.10b §2):** decision record present and of expected content — **no stop**; decision IDs match the approvals exactly (nine IDs, D-P7410-04's five sub-items, D-P7410-05's two halves) — **no stop**; no conflicting decision discovered — **no stop**; all nine approvals transcribable without interpretation — **no stop**, with one sub-choice recorded as F-P7410B-01 rather than invented; the record could be updated without modifying unrelated content — **no stop** (§16.8 lists every field changed, and §16.8 "Not changed" lists the untouched sections).

---

## 3. Owner approvals and their source

Every approval below is transcribed from **P7.4.10b authorization §3** (2026-11-30), which marks each decision **Status: OWNER-APPROVED**. No approval is inferred from a recommendation, a prior disposition, or this checkpoint.

| ID | Approved option | Approved policy (abbreviated; full text in record §16.3) |
|---|---|---|
| D-P7410-01 | (a) | PostgreSQL `employee.is_active` sole authority for recognition **and** attendance eligibility; manifest is not the current active-status authority |
| D-P7410-02 | (a) | DB active wins over manifest-inactive (subject to all independent integrity checks); DB inactive ⇒ ineligible; missing/corrupt biometrics fail closed |
| D-P7410-03 | (a) | Fail closed; typed `EligibilityUnavailable`; no manifest fallback; not `UNKNOWN`/`NO_CANDIDATES`; no automatic retry |
| D-P7410-04 | (a) + values | 2 s connect · 250 ms statement · 3 s total (enforced) · configurable with validated bounds · typed fail-closed, no retries |
| D-P7410-05 | (c) + accepted residual | Both gates (recognition filtering, attendance authorization boundary); inactive/nonexistent refused; no event/state mutation on refusal; residual race accepted and documented; no cross-store atomicity claim |
| D-P7410-06 | (a) | Primary only; no replica in this remediation |
| D-P7410-07 | (a) | No cross-call status cache; call-scoped snapshot within one decision only |
| D-P7410-08 | (a) | Refuse to start when DB eligibility cannot be enforced; no implicit offline mode; no manifest fallback; no bypass flag |
| D-P7410-09 | (a) | Correct `DB_DESIGN.md` §9.1 to match D-P7410-01/02; no unrelated DB design content |

**Sourcing discipline.** The approval instrument is solely the authorization's §3. Where an approval coincides with the P7.4.10a engineering recommendation (01, 02, 05, 06, 07, 09), that coincidence is recorded as agreement, **not** used as evidence — record §9 carries this note.

---

## 4. Decision-record changes

`docs/PHASE7_4_10A_ELIGIBILITY_AUTHORITY_DECISION_RECORD.md` was **amended in place**, as P7.4.10b §4 directs, rather than re-issued. Because that record's own §13.2 permits either a re-issue or "an amendment unit [that] appends an explicit correction that names the field changed", the amendment does both: statuses change in place, and the prior statuses are preserved verbatim with a field-level change list.

| Area | Change |
|---|---|
| Front matter | `Amended:` line added; the document contract now carries an amendment notice and states that approval is not implementation |
| §1 metadata | Owner-approved `0 → 9`; Pending `9 → 0`; implementation authority restated (policy gate complete, P7.4.11 still not authorized) |
| §6 summary | Recommendation column preserved as the P7.4.10a position; owner decision and status columns updated; a **historical status** column added (all `PENDING`) |
| §7.1–§7.9, fields 8/9/10 | `NOT PROVIDED` → the approved option and policy; `PENDING` → `OWNER-APPROVED`; evidence → P7.4.10b §3; the prior entry retained as a cross-reference to §16.2 |
| §7.4 fields 11/12 | The five sub-items move from `NOT PROVIDED` to approved values with units; enforcement obligation and "policy defaults, not measurements" caveat recorded |
| §8.2 | Nine-row status table → `OWNER-APPROVED`; the "no entry exists" note replaced by the amendment note |
| §9 | Supersession note: recommendations are not approval evidence |
| §11.1 | Gate `0 of 5` → `5 of 5 satisfied`; P7.4.11 remains `NOT AUTHORIZED` |
| §11.2 / §11.3 | 06/07/08/09 reclassified as settled; "0 before, 0 after" corrected to "0 before P7.4.10b, 9 after" |
| §12.1 (new) | All ten owner questions answered, plus F-P7410B-01 |
| §13.4 (new) | Dependency closure verified |
| §14 | Six finding statuses re-dispositioned; technical findings kept `OPEN`; deviations 6–8 added; historical disposition preserved and labelled |
| §15 | Next unit is now P7.4.11 — recommended, not granted |
| §16 (new) | The amendment: source, preserved statuses, approved policies, timeout policy, DB-less policy, gate verification, findings disposition, reference corrections, field-level change list, and the "what approval does not do" boundary |

**Preserved, not rewritten:** §2, §3, §4, §5, §10, §12's original question table, §13.1–§13.3, and all of §7's fields 1–7 and 11–12 except the two fields listed above.

---

## 5. Timeout policy (D-P7410-04) — approved values

| Sub-item | Approved value | Unit | Enforcement obligation |
|---|---|---|---|
| Connection timeout | **2** | seconds | Bound the connect; a timeout is an availability-class failure, never a status |
| Statement / query timeout | **250** | milliseconds | Bound the single `= ANY(%s)` status read |
| Total eligibility lookup budget | **3** | seconds | Must be **enforced**, not merely declared |
| Fixed vs configurable | **Configurable** | — | Approved defaults above, with validated bounds |
| Timeout outcome | Typed `EligibilityUnavailable` | — | Fail closed; **no automatic retries** |

**Approved rationale:** the status query is expected to be narrow and indexed; connection and statement timeouts bound the primary failure modes; the total budget bounds the whole operation; configurability gives operational flexibility; retries are prohibited because they compound recognition-loop latency; and database delay must not invalidate or contaminate liveness/temporal evidence or create stale attendance authorization.

**Two honest qualifiers.**

1. **These are policy defaults, not measurements.** No database latency, no camera-loop suitability and no enforcement has been validated. All are `NOT MEASURED` in this checkpoint.
2. **The budget exceeds the temporal evidence window.** At `target_fps = 30` the window is 10 frames ≈ **333 ms**; 3 s is roughly 9× that. The approved rationale's last clause ("database delay must not … create stale attendance authorization") is therefore an **implementation obligation**, not something the numbers settle. Reconciling the budget with the evidence window is implementation work.

**No additional numeric bound is approved.** Any further bound that the existing infrastructure strictly requires must be recorded as an implementation constraint requiring separate owner approval, never invented.

---

## 6. DB-less recognition policy (D-P7410-08)

| Situation | Approved behaviour | Explicitly forbidden |
|---|---|---|
| No DSN on the live recognition path | **Refuse to start**, clearly and safely, at the composition boundary | Silent permissive start; implicit offline recognition |
| Database unreachable at startup | **Refuse to start** | Continuing on manifest active status |
| `settings.database_url is None` while the environment supplies a DSN (F-P7410-01) | Build the authority from the connection layer | Gating eligibility on `settings.database_url` — would disable the fix on a correctly configured machine |
| Operator wants recognition without a database | Not available in this checkpoint | Any bypass flag or acknowledgment switch |

The approval selects **refusal** (option (a)) over the "explicit loud flag" alternative (option (c)) that P7.4.10 §15 also listed. The composition boundary must fail closed; the composition contract is therefore decided, and the recognizer's per-candidate hook wiring must follow it.

---

## 7. Dependency gate verification

| # | Gate item | Result |
|---|---|---|
| 1 | D-P7410-01 approved | **YES** |
| 2 | D-P7410-02 approved | **YES** |
| 3 | D-P7410-03 approved | **YES** |
| 4 | D-P7410-04 approved **with all five sub-items** | **YES** (§5 above) |
| 5 | D-P7410-05 approved (both halves) | **YES** |
| 6 | D-P7410-06 approved | **YES** |
| 7 | D-P7410-07 approved | **YES** |
| 8 | D-P7410-08 approved | **YES** (§6 above) |
| 9 | D-P7410-09 approved | **YES** |
| — | Dependency 01 ← 02, 01 ← 03, 01+03 ← 05, 01+02 ← 09, 03 ↔ 08 | **all satisfied; no contradiction** (03 governs per-lookup failure, 08 adds the startup refusal; both fail closed) |

**Gate result: `POLICY APPROVAL COMPLETE — IMPLEMENTATION MAY BE AUTHORIZED BY OWNER IN A SEPARATE CHECKPOINT.`**

This is a statement about the **policy gate only**. It is **not** authorization to implement: `P7.4.11` remains `NOT AUTHORIZED` and requires its own owner act. Nor does the gate mean any implementation requirement is satisfied — the timeout policy is approved but unenforced, and F-P7410B-01 remains open.

---

## 8. Prior findings disposition

| Finding | At P7.4.10a | Now | Basis |
|---|---|---|---|
| F-P7410A-01 (predecessor cites D-P7410-03 for the TTL) | `OPEN` | **CORRECTED BY RESTATEMENT** | Re-verified at `P7.4.10:315` vs `:450`; P7.4.10 left unmodified |
| F-P7410A-02 ("§11 R2"; R2 is in §16) | `OPEN` | **CORRECTED BY RESTATEMENT** | Re-verified at `P7.4.10:235` vs `:461` |
| F-P7410A-03 (D-P7410-06 wording divergence) | `OPEN` | **CLOSED BY OWNER APPROVAL** | Approval states a prohibition on replicas |
| F-P7410A-04 (gate inconsistency) | `OPEN` | **RESOLVED IN PRACTICE** | Stricter rule applied; 04 approved before implementation; predecessor text unrepaired |
| F-P7410A-05 (04 not actionable) | `OPEN` | **POLICY RESOLVED — ENFORCEMENT UNVERIFIED** | Values supplied; nothing enforces or measures them |
| F-P7410A-06 (dependency risk) | `OPEN` | **ADDRESSED** | All nine approved; closure verified |
| **F-P7410B-01** (mid-run loop behaviour after a transient refusal) | — | **NEW — `OPEN`** | D-P7410-03's two-part question had its posture half answered, not its loop half; D-P7410-08 covers startup only |
| F-P749-01 (two stores, no reconciliation) | `OPEN` (High) | **`OPEN`** | Approval implements nothing |
| F-P7410-01 (live `AppSettings()` carries no DSN) | `OPEN` (High) | **`OPEN`** | No code changed |
| F-P7410-02 (no connect/statement timeout in code) | `OPEN` (High) | **`OPEN`** | Re-verified: zero `timeout` occurrences in `db.py`, `employee_repository.py`, `db_employee_repository.py`. Approval supplies a value to enforce; it enforces nothing |
| F-P7410-03 (no batch read; one connection per call) | `OPEN` (Medium) | **`OPEN`** | Pattern unchanged |

**Rule applied:** a policy approval closes **decision** gaps only. No technical finding was closed merely because the policy is approved.

---

## 9. Internal reference corrections

Both defects claimed in P7.4.10a were **re-verified against the source text** before correction (`EXECUTED`/`VERIFIED`):

| Defect | Wrong text | Location | Correct reference | Confirming evidence |
|---|---|---|---|---|
| F-P7410A-01 | *"must carry an explicitly approved TTL (D-P7410-03)"* | `P7.4.10:315` (§11) | **D-P7410-07** | P7.4.10 §15 `:450` assigns the TTL to D-P7410-07; this record's §7.7 governs the same subject |
| F-P7410A-02 | *"today nothing bounds it — §11 R2"* | `P7.4.10:235` (§8, V5 row) | **§16 R2** | R2 is defined at `P7.4.10:461`, inside §16 "Risks and trade-offs"; §11 is "Snapshot and cache contract" |

**How they are corrected.** By **restatement** in the amended record (§16.8), which names the wrong text, the location, and the correct reference. **P7.4.10 is not modified**: it is a delivered artifact outside this checkpoint's change surface, and rewriting a delivered report would destroy the evidence that the defect existed. A reader of P7.4.10 alone still sees the wrong citation — that residual is stated rather than hidden.

---

## 10. Files changed

| Path | Change | Rationale |
|---|---|---|
| `docs/PHASE7_4_10A_ELIGIBILITY_AUTHORITY_DECISION_RECORD.md` | **Amended in place** | Record the nine explicit owner approvals, the five timeout sub-items and the DB-less refusal posture, preserve the P7.4.10a statuses, and restate the two corrected cross-references — as P7.4.10b §4 directs |
| `docs/PHASE7_4_10B_OWNER_DECISION_RESOLUTION_REPORT.md` | **Created** | This checkpoint report (P7.4.10b §7) |

**Nothing else changed.** No source, test, configuration, schema, migration, dependency, `DB_DESIGN.md`, `ARCHITECTURE.md`, `DEVELOPMENT_STATUS.md` or `CHANGELOG.md` edit. In particular `DB_DESIGN.md` §9.1 was **not** corrected here: D-P7410-09 is approved, but performing it is implementation-unit work (P7.4.11 §10), and editing it now would misrepresent documentation work as done.

---

## 11. Hash verification

### 11.1 Target documents

| Document | Lines | Bytes | SHA-256 | Note |
|---|---:|---:|---|---|
| `docs/PHASE7_4_10A_ELIGIBILITY_AUTHORITY_DECISION_RECORD.md` | 755 | 92,307 | `630b40a5d3057358871d10971cedd37297685a8f5af99186a0784592c2b868d2` | post-amendment value; the pre-amendment value was `684d0cd154ac9168fcdb53897f72793255f191e4ef9d861f4f774e40933b8e97` (540 L / 63,802 B, P7.4.10a delivery) |
| `docs/PHASE7_4_10B_OWNER_DECISION_RESOLUTION_REPORT.md` | this file | — | not self-hashed | a file cannot contain its own digest; reported in the completion message |

### 11.2 Unmodified references

| Document | SHA-256 | Compared to | Match |
|---|---|---|---|
| `docs/PHASE7_4_10_RECOGNITION_ELIGIBILITY_REMEDIATION_DESIGN.md` | `061e5fe09c325fea07450a86b1ac130245f38583b6a0af07c2b7c3b95d88ead8` | P7.4.10a §4 | **PASS** |
| `docs/PHASE7_4_9_RECOGNITION_ELIGIBILITY_AUTHORITY_REVIEW.md` | `26f1c14091d3ae327bcf8a4c3c500ed338836db52d07b814f0aaac8c95814a34` | P7.4.10a §4 | **PASS** |

### 11.3 Post-amendment measurement

| Item | Value |
|---|---|
| Amended record — lines / bytes / SHA-256 | recorded below after the final write |
| Pre-amendment record | 540 L / 63,802 B / `684d0cd1…b8e97` |

| Item | Value |
|---|---|
| Amended record — lines | **755** (was 540) |
| Amended record — bytes | **92,307** (was 63,802) |
| Amended record — SHA-256 | `630b40a5d3057358871d10971cedd37297685a8f5af99186a0784592c2b868d2` |
| Structure | 16 top-level sections; §7 holds nine decision records each with 12 fields; §16.1–§16.9 hold the amendment |
| Approval-status fields verified | **9 of 9** `| **9. Approval status** | \`OWNER-APPROVED\`` (§7.1–§7.9) |
| Conflict markers / leftover scaffolding / trailing whitespace | **none** |
| Timeout values cross-checked | a single value set — 2 s / 250 ms / 3 s — appearing identically in §6, §7.4, §12.1, §16.2, §16.3, §16.4 and §16.6; no conflicting value anywhere |

**Source files are unchanged**, verified in this checkpoint: all nine eligibility-relevant source hashes equal the P7.4.10/P7.4.10a baseline (see §12).

---

## 12. Scope / privacy review

| Check | Result |
|---|---|
| Application source edited | **No** — nine source hashes re-measured and identical: `employee_repository.py` `17d13868…`, `db_employee_repository.py` `44dada8d…`, `db.py` `6b180afb…`, `face_recognition.py` `18e6a167…`, `attendance.py` `8b66c8b8…`, `api_service.py` `2377ec3c…`, `config.py` `5b45c826…`, `integration_demo.py` `db9f9b32…`, `tools/run_integration_demo.py` `f2621172…` |
| Tests created / modified / executed | **No** |
| Database opened or queried | **No** |
| Schema / migration touched | **No** |
| Docker used | **No** |
| Camera or biometric data accessed | **No** |
| Configuration or dependency changed | **No** |
| Attendance or audit journal touched | **No** |
| Credentials, DSNs, SQL, employee IDs, embeddings, images or PII read, printed or written | **No** — the only content handled is decision text, policy wording and document metadata |
| Unrelated reports modified | **No** — P7.4.9, P7.4.10, `DB_DESIGN.md`, `ARCHITECTURE.md`, `DEVELOPMENT_STATUS.md`, `CHANGELOG.md` all untouched |
| Sensitive values introduced into the documents | **No** — the only numbers added are the approved policy values and document statistics |
| Git mutation (stage/commit/push/pull/fetch/switch/reset/stash/clean/rebase/amend) | **No** |
| P7.4.11 implementation performed | **No** |

---

## 13. Git status at completion

```
On branch main
Your branch is up to date with 'origin/main'.

Untracked files:
  docs/PHASE7_4_10A_ELIGIBILITY_AUTHORITY_DECISION_RECORD.md
  docs/PHASE7_4_10B_OWNER_DECISION_RESOLUTION_REPORT.md

nothing added to commit but untracked files present
```

* **0 staged**, **0 modified tracked files**, **2 untracked** — both authorized by this checkpoint.
* The pre-existing untracked P7.4.10a record is preserved (amended, still untracked), not replaced or deleted.
* **No Git mutation occurred**: no stage, commit, push, pull, fetch, checkout, switch, reset, stash, clean, rebase or amend.

---

## 14. Evidence classifications

| Label | Applied to |
|---|---|
| **EXECUTED** | `git rev-parse` / `git status` / `git log`; `sha256sum` on nine sources and three documents; `wc -l -c`; `grep` for the two citation defects, for `timeout` in the DB layer, and for section headers; file reads of the record and design |
| **VERIFIED** | Decision IDs and sub-items match the approvals; all nine prior statuses preserved; D-P7410-04's five sub-items carry correct values and units; no conflicting timeout value anywhere in the amended record; cross-references resolve; the two predecessor defects reproduce at their cited lines; source hashes unchanged |
| **SOURCE-REVIEWED** | Technical context read from source (no timeout in the DB layer; no batch read; `_resolved_active` and `_refuse_inactive` shapes; `AppSettings()` in the live CLI); the 333 ms temporal evidence-window arithmetic from `config.py` :136, :378–382 |
| **OWNER-APPROVED** | D-P7410-01 … D-P7410-09, transcribed from the authorization §3 — policy only |
| **PROPOSED** | Nothing new. Every recommendation in the amended record remains labelled as the P7.4.10a engineering position |
| **NOT TESTED** | Everything behavioural: no test written or run; no eligibility gate, timeout, batch lookup or refusal path exercised |
| **NOT MEASURED** | Database latency, timeout enforcement, query counts, per-frame cost, camera timing, calibration |

**An owner approval is not execution evidence.** No statement in this report treats an approval as proof that anything works.

---

## 15. Recommended next checkpoint

**Recommendation only — not authorization, and no subsequent Phase 7 checkpoint is authorized.**

**`P7.4.11 — Recognition Eligibility Remediation Implementation`**, which the owner may now authorize in a separate checkpoint. The 2 s / 250 ms / 3 s policy, the batched lookup, both gates and the DB-less refusal are all decided, so the implementation has a complete policy input for the first time.

Recommended content of that authorization:

1. **Settle F-P7410B-01 first** — one explicit line on the live loop's behaviour after a *transient* eligibility refusal (withhold the frame and keep the loop alive, or end the run). It is the last unanswered sub-choice and it changes the loop's error handler.
2. **Scope** exactly P7.4.10 §17 (batch `active_status(ids)`, composition wiring on `dsn=None`, per-call snapshot, attendance re-check in both engine branches, typed error + failure posture, V-matrix, documentation including `DB_DESIGN.md` §9.1).
3. **Measure, don't assume** — the approved bounds are policy defaults; the checkpoint should record actual lookup latency and confirm the budget against the 333 ms temporal window rather than asserting suitability.
4. **Enforce, don't declare** the 3 s total budget, and add the timeout test that closes F-P7410A-05's remaining half.
5. **Reach the gate honestly** — P7.4.11 §12 must remain unmet until F-P7410-01/02/03 are fixed and the V-matrix rows are actually executed.
