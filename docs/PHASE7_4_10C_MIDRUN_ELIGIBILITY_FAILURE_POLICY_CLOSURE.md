# Phase 7 — P7.4.10c Mid-Run Eligibility Failure Policy Closure

**Project:** AI-Powered Visual Attendance System
**Phase:** 7 — Advanced Liveness & Optimization
**Checkpoint:** P7.4.10c — Mid-Run Eligibility Failure Policy Closure
**Mode:** POLICY CLOSURE / DOCUMENTATION ONLY
**Date:** 2026-11-30
**Executor:** Freebuff
**Closes:** **F-P7410B-01** (recorded by P7.4.10b §1/§8) — resolved here as an **owner-approved policy decision**
**Predecessors:** P7.4.10a decision record (amended in place, now §17) · P7.4.10b resolution report (**immutable**, unmodified) · P7.4.10 design (unmodified)

> **Document contract.** This report records a policy decision and the documentation work that records it. Every owner position it states is transcribed from the explicit approval in P7.4.10c §1. **Owner approval is not implementation evidence.** No application source, test, configuration, schema, migration, dependency, database, camera, biometric, attendance or audit artifact was changed or executed. No Git mutation occurred. **P7.4.11 is not authorized by this checkpoint.**

---

## 1. Verdict

**`PASS`**

Every completion criterion in P7.4.10c §10 is met:

* F-P7410B-01 is formally resolved as a **policy decision** with `OWNER-APPROVED` status and a recorded source.
* The exact approved behaviour is documented as eight normative requirements plus six explicit confirmations.
* **Temporal/liveness evidence invalidation is mandatory**, with the recovery precondition stated unambiguously.
* **Startup and mid-run failure are correctly distinguished** and neither is generalised into the other.
* Decisions D-P7410-01 … D-P7410-09 remain consistent; **no contradiction was found** and no prior decision was altered.
* The technical implementation is explicitly marked **unverified**, and the finding is **not** closed.
* The decision record and this report agree; document-only scope respected; no Git mutation occurred.

**Findings:** none new. One carried finding (F-P7410B-01) moves from `OPEN` to `POLICY RESOLVED — IMPLEMENTATION UNVERIFIED`. All other findings keep their prior status — none was re-examined, so none was re-dispositioned.

---

## 2. Preflight baseline

| Item | Value | Evidence |
|---|---|---|
| Branch | `main`, tracking `origin/main` | `git rev-parse --abbrev-ref HEAD` (`EXECUTED`) |
| HEAD | `9f5d759d88f78ed144764b2a512157c8517d924f` | `git rev-parse HEAD` (`EXECUTED`) |
| `git status` | 2 untracked, **0 staged, 0 modified** | `git status --porcelain` (`EXECUTED`) |
| P7.4.10a decision record | 755 L / 92,307 B / `630b40a5…72b868d2` | `wc`, `sha256sum` (`EXECUTED`) |
| P7.4.10b resolution report | 293 L / 23,420 B / `eb0bd732…e4e9a8` | `wc`, `sha256sum` (`EXECUTED`) |
| P7.4.10 design | 540 L / 52,722 B / `061e5fe0…5d88ead8` | `sha256sum` (`EXECUTED`) |
| Decisions 01–09 still recorded `OWNER-APPROVED` | **Yes — 9 of 9** | `grep -c` on the §7.1–§7.9 approval-status fields (`VERIFIED`) |
| F-P7410B-01 present, wording as reported | **Yes** — 8 occurrences in the record (front matter is 9th via §17), 6 in the P7.4.10b report | `grep -n` (`VERIFIED`) |
| Source drift or unrelated changes | **None** — 0 modified tracked files; no source hash re-dated | `git status` (`VERIFIED`) |
| Pre-existing untracked files | Preserved (both), none deleted or replaced | (`VERIFIED`) |

**Stop conditions checked (P7.4.10c §2):** record present — **no stop**; P7.4.10b report present — **no stop**; F-P7410B-01 present and materially identical to its recorded wording — **no stop**; no previously approved policy conflicts with this decision — **no stop** (§6 below verifies each of the nine); no new changes affecting scope — **no stop**; a document-only amendment is possible without touching unrelated files — **no stop** (only the decision record was amended; the P7.4.10b report and every predecessor were left untouched).

---

## 3. Owner authorization source

| Item | Value |
|---|---|
| Instrument | **P7.4.10c authorization §1**, "F-P7410B-01 — Mid-run eligibility failure behavior" |
| Status stated | **`OWNER-APPROVED` / `POLICY RESOLVED`** |
| Date | **2026-11-30** |
| Nature | policy decision; documentation only; no code, no tests, no database, no deployment, no authorization of P7.4.11 |
| Recorded in | decision record **§17.1** (source), **§17.2** (eight requirements), **§17.3** (lifecycle distinction), **§17.4** (evidence invalidation), **§17.5** (consistency), **§17.6** (findings) |

The approval is transcribed, not interpreted. Where this checkpoint needed a mechanism (how the engine resets its evidence), it recorded the choice as an implementation matter with explicit constraints rather than inventing a design (§17.4 requirement 6).

---

## 4. Approved policy summary

| # | Requirement | Recorded as |
|---|---|---|
| 1 | **Reject the current frame** for recognition **and** attendance | §17.2(1) |
| 2 | **Reset/invalidate** temporal and liveness verification state; no evidence may bridge the outage | §17.2(2), §17.4 |
| 3 | **Keep the camera loop running** — a transient failure must not end the session | §17.2(3) |
| 4 | **Fail closed** — no authorization, no attendance event, no attendance-state mutation | §17.2(4) |
| 5 | **No fallback** to enrollment-manifest active status | §17.2(5) |
| 6 | **No automatic retry** of the failed lookup for the same frame | §17.2(6) |
| 7 | **Sanitized operator feedback** — no DSN, SQL, employee identifier, exception internals, biometric or other sensitive data | §17.2(7) |
| 8 | **Recovery requires fresh eligibility checks *and* fresh evidence**; no pre-outage evidence reused | §17.2(8), §17.4(3) |

**This closes the loop half of D-P7410-03.** That decision's approval fixed the *posture* (fail closed, typed `EligibilityUnavailable`, no fallback, no retry) and left the loop's mid-run behaviour unstated — the gap F-P7410B-01 recorded. The owner now decides **withhold the affected frame and keep the loop alive**, which is P7.4.10 §15's recommended alternative and explicitly **not** "stop the run". It refines D-P7410-03 inside its approved posture; it does not revise it.

---

## 5. Decision-record amendment

`docs/PHASE7_4_10A_ELIGIBILITY_AUTHORITY_DECISION_RECORD.md` was **amended by a clearly labelled addendum**, not by destructive edits. All P7.4.10a content and all P7.4.10b content remain in place.

| Location | Change |
|---|---|
| Front matter | `Further amended:` line added for P7.4.10c (2026-11-30), naming F-P7410B-01 as policy-resolved and implementation as unverified |
| §12.1 closing paragraph | retained as the P7.4.10b state of the question; now points to §17 as its resolution |
| §13.4 (dependency closure) | "one sub-choice remained partial" → now settled by P7.4.10c §17.3; no dependency remains partial |
| §14.1 amendment note | F-P7410B-01 recorded as subsequently resolved as a policy decision, still implementation-unverified |
| §14.2 deviation 8 | note added: the earlier silence was filled by explicit owner approval, not interpretation |
| §14.3 disposition bullet | F-P7410B-01 marked policy-resolved by P7.4.10c §17, implementation outstanding |
| §15 item 5 | replaced: F-P7410B-01 is settled, and P7.4.11 must *implement and verify* rather than re-choose it |
| §16.7 findings table | F-P7410B-01 status → **POLICY RESOLVED — IMPLEMENTATION UNVERIFIED**, with `OWNER-APPROVED` by P7.4.10c §1 |
| **§17 (new)** | the full amendment: source, eight requirements, lifecycle distinction, evidence-invalidation obligations, consistency matrix, findings disposition, proposed verification rows, and scope boundary |

**Historical content preserved:** every earlier status, the P7.4.10a `PENDING`/`NOT PROVIDED`/`NONE` table (§16.2), the six F-P7410A findings and their dispositions, the deviations, and the earlier dispositions. No finding was removed or rewritten.

**Policy resolution ≠ implementation completion.** The record states in §17.6 and §17.8 that nothing is implemented, tested or measured, and that closing F-P7410B-01's technical half requires demonstrated behaviour.

---

## 6. Consistency check against D-P7410-01 … D-P7410-09

| Decision | Approved policy | Consistent? | Why |
|---|---|---|---|
| D-P7410-01 | PostgreSQL sole authority | **Yes** | a failed lookup yields no authorization; no other store is consulted |
| D-P7410-02 | DB active wins; DB inactive ⇒ ineligible; biometric loss fail-closed | **Yes** | 02 governs *successful* disagreement; 17.2 governs *absent* answers — disjoint cases |
| D-P7410-03 | Fail closed, typed, no fallback, no retry | **Yes — extended, not altered** | 17.2 supplies the loop behaviour 03 left open; posture, typing and the two prohibitions are unchanged |
| D-P7410-04 | 2 s connect · 250 ms statement · 3 s total · configurable bounds · no retries | **Yes** | a timeout is one way eligibility "cannot be obtained", so 17.2 governs its handling; **no value or bound changed** |
| D-P7410-05 | Both gates; no event and no state mutation on refusal; residual race accepted | **Yes** | 17.2(4) restates it for the failure case; the accepted race is untouched |
| D-P7410-06 | Primary only; no replica | **Yes** | no read path added |
| D-P7410-07 | No cross-call status cache | **Yes** | evidence invalidation *discards* state and caches nothing (§17.4 requirement 4) |
| D-P7410-08 | Refuse to start without DB eligibility | **Yes** | startup refusal untouched; 17.3 keeps the two conditions distinct |
| D-P7410-09 | Correct `DB_DESIGN.md` §9.1 | **Yes** | unaffected; still implementation work |

**Required confirmations (P7.4.10c §4):**

| Confirmation | Result |
|---|---|
| Startup DB failure remains a refusal to start | **Confirmed** |
| Mid-run DB failure rejects the frame without stopping the loop | **Confirmed** |
| DB failure invalidates/resets liveness and temporal evidence | **Confirmed** |
| No recognition/attendance authorization from the affected frame | **Confirmed** |
| Recovery requires fresh eligibility checks **and** fresh evidence | **Confirmed** |
| No manifest fallback · no automatic retry · sanitized operator warnings | **Confirmed** |

**No contradiction was found**, therefore nothing was silently altered. If one had been found, this checkpoint would have reported it instead of reconciling it by edit.

---

## 7. Startup failure vs mid-run failure

| Condition | Timing | Approved behaviour | Source |
|---|---|---|---|
| No DSN / eligibility cannot be enforced | **startup** (composition boundary) | **Refuse to start** — the session never begins | D-P7410-08 (§16.5) |
| Lookup fails or times out | **mid-run** (running session) | **Reject the frame**, invalidate temporal/liveness evidence, **keep the loop alive**, sanitized status | D-P7410-03 posture + **P7.4.10c** loop behaviour |
| No bypass flag exists in either case | both | Refusal; no operator switch | D-P7410-08 |

The two must not absorb each other: a startup refusal may not be softened into "start anyway and reject frames", and a mid-run refusal may not escalate into "stop the run". Both fail closed; only the lifecycle boundary differs.

---

## 8. Temporal/liveness reset requirement

Recorded as **normative** in §17.4, in these terms:

1. A lookup failure **invalidates** temporal/liveness state **before** the next frame is processed.
2. Evidence accumulated **before** the failure must not be counted, reused, or combined with evidence collected after it.
3. Attendance resumes **only** when (a) an authoritative lookup succeeds **and** (b) **new** evidence satisfies temporal verification from scratch — 3 consistent frames inside the 10-frame window (`src/config.py` :378–382).
4. The reset is **not** a cache and is not licence for one: D-P7410-07 still prohibits retaining status across calls.
5. No attendance-state mutation (cooldown anchor, check-in anchor, open-session record) for the affected frame — consistent with D-P7410-05.
6. **The mechanism is deliberately not specified.** Reset, epoch, or per-identity invalidation are implementation choices **provided** 1–3 hold; the choice must be argued in the implementation report.

**Consequence worth stating plainly:** because the temporal window is 10 frames (~333 ms at 30 fps), invalidating evidence on every eligibility failure means a flapping database produces a permanent "collecting" state rather than stale authorizations. That is the intended, fail-closed trade-off — and it is `NOT MEASURED` how often a real deployment would hit it.

---

## 9. Findings disposition

| Finding | Before | Now | Basis |
|---|---|---|---|
| **F-P7410B-01** | `OPEN` — policy gap; `PENDING` a decision | **POLICY RESOLVED — IMPLEMENTATION UNVERIFIED**; owner decision `OWNER-APPROVED` | P7.4.10c §1, 2026-11-30 |
| F-P7410A-01 / -02 | `CORRECTED BY RESTATEMENT` | **unchanged** | not re-examined |
| F-P7410A-03 / -04 / -06 | `CLOSED` / `RESOLVED IN PRACTICE` / `ADDRESSED` | **unchanged** | not re-examined |
| F-P7410A-05 | `POLICY RESOLVED — ENFORCEMENT UNVERIFIED` | **unchanged** | no enforcement or measurement performed |
| F-P749-01 (High) | `OPEN` | **`OPEN`** | no code changed |
| F-P7410-01 (High) | `OPEN` | **`OPEN`** | no code changed |
| F-P7410-02 (High) | `OPEN` | **`OPEN`** | no code changed |
| F-P7410-03 (Medium) | `OPEN` | **`OPEN`** | no code changed |

**F-P7410B-01's technical half is not closed.** Closing it requires an authorized implementation checkpoint to demonstrate: frame rejected · temporal/liveness state reset · loop continues safely · no recognition or attendance side effect · sanitized warning · recovery requires fresh evidence.

---

## 10. Files changed

| Path | Change | Rationale |
|---|---|---|
| `docs/PHASE7_4_10A_ELIGIBILITY_AUTHORITY_DECISION_RECORD.md` | **amended** — pointers in §1, §12.1, §13.4, §14.1–§14.3, §15, §16.7, plus new **§17** | Record the owner's mid-run eligibility failure policy, resolve F-P7410B-01 as *policy*, and keep implementation explicitly unverified |
| `docs/PHASE7_4_10C_MIDRUN_ELIGIBILITY_FAILURE_POLICY_CLOSURE.md` | **created** | This checkpoint report (P7.4.10c §6) |

**Not changed:** `docs/PHASE7_4_10B_OWNER_DECISION_RESOLUTION_REPORT.md` (**immutable — confirmed unchanged by hash**), `docs/PHASE7_4_10_…DESIGN.md`, `docs/PHASE7_4_9_…REVIEW.md`, `DB_DESIGN.md`, `ARCHITECTURE.md`, `DEVELOPMENT_STATUS.md`, `CHANGELOG.md`, all application source, all tests, all configuration, all migrations.

---

## 11. Hashes and sizes

### 11.1 Documents

| Document | Lines | Bytes | SHA-256 | State |
|---|---:|---:|---|---|
| Decision record | 877 | 104,700 | `fde44ef3cc211239feab1afc5085a624cc2998248449bb010eae4487d2bc489b` | **amended** by P7.4.10c; pre-P7.4.10c value `630b40a5d3057358871d10971cedd37297685a8f5af99186a0784592c2b868d2` (755 L / 92,307 B) |
| P7.4.10b report | 293 | 23,420 | `eb0bd73209fc7003ae37706f3154dbf702c4e569019d4b709034584787e4e9a8` | **unchanged** (measured before and after this checkpoint — identical) |
| P7.4.10 design | 540 | 52,722 | `061e5fe09c325fea07450a86b1ac130245f38583b6a0af07c2b7c3b95d88ead8` | **unchanged** |
| This report | — | — | not self-hashed | digest reported in the completion message |

### 11.2 Immutability proof

The P7.4.10b report was hashed before any edit and again after the amendment: **`eb0bd732…` both times**. The checkpoint did not modify it.

### 11.3 Post-amendment measurement

| Item | Value |
|---|---|
| Amended record — lines / bytes / SHA-256 | recorded below |

| Item | Value |
|---|---|
| Amended record — lines | **877** (was 755) |
| Amended record — bytes | **104,700** (was 92,307) |
| Amended record — SHA-256 | `fde44ef3cc211239feab1afc5085a624cc2998248449bb010eae4487d2bc489b` |
| Structure | 17 top-level sections; §17.1–§17.8 hold the P7.4.10c amendment; §7 still holds nine decision records with all 12 fields |
| Nine approvals re-verified after the amendment | `| **9. Approval status** | \`OWNER-APPROVED\`` → **9 of 9** still present |

---

## 12. Document validation

| Check | Result |
|---|---|
| F-P7410B-01 marked policy-resolved and owner-approved | **YES** — §16.7 row and §17.1–§17.6 |
| Implementation explicitly unverified | **YES** — §17.6, §17.7, §17.8, and this report §9 |
| No contradictions with D-P7410-01 … -09 | **YES** — §17.5 matrix, no decision altered |
| Startup vs mid-run distinction clear | **YES** — §17.3 table plus this report §7 |
| Evidence-reset requirements unambiguous | **YES** — §17.4 requirements 1–3, with the mechanism deliberately left to implementation under stated constraints |
| Both affected documents internally consistent | **YES** — the record's §17 and this report's §4–§9 state the same eight requirements and the same six confirmations |
| Conflict markers / malformed Markdown | **none** — a grep for the three Git conflict-marker token families returned no matches in either affected document; no table row is missing its trailing pipe |
| Stale placeholder text | **none** after the hash fill |
| Trailing whitespace | **none** |
| Unrelated documents changed | **none** |
| P7.4.10b report unchanged | **YES** — hash identical (§11.2) |
| Pre-existing untracked files preserved | **YES** — both present |

---

## 13. Scope / privacy review

| Check | Result |
|---|---|
| Application source changed | **No** — `git status` reports 0 modified tracked files |
| Tests created / modified / run | **No** |
| Database opened or queried | **No** |
| Schema or migration touched | **No** |
| Docker used | **No** |
| Camera or biometric data accessed | **No** |
| Configuration or dependency changed | **No** |
| Attendance or audit journal touched | **No** |
| Credentials, DSNs, SQL, employee IDs, embeddings, images or PII read, printed or written | **No** — only decision text, policy wording and document metadata were handled |
| Unrelated reports modified | **No** |
| Sensitive values introduced | **No** — only the approved policy wording and document statistics |
| Git mutation | **No** |
| P7.4.11 started | **No** |

---

## 14. Final Git status

```
On branch main
Your branch is up to date with 'origin/main'.

Untracked files:
  docs/PHASE7_4_10A_ELIGIBILITY_AUTHORITY_DECISION_RECORD.md
  docs/PHASE7_4_10B_OWNER_DECISION_RESOLUTION_REPORT.md
  docs/PHASE7_4_10C_MIDRUN_ELIGIBILITY_FAILURE_POLICY_CLOSURE.md

nothing added to commit but untracked files present
```

* **0 staged**, **0 modified tracked files**, **3 untracked** — the three authorized decision/report documents.
* The pre-existing untracked files are preserved; the P7.4.10b report is byte-identical to its pre-checkpoint state.
* **No Git mutation occurred**: no stage, commit, push, pull, fetch, checkout, switch, reset, stash, clean, rebase or amend.

---

## 15. Evidence classifications

| Label | Applied to |
|---|---|
| **EXECUTED** | `git rev-parse` / `git status`; `sha256sum` before and after; `wc -l -c`; `grep` for F-P7410B-01 across both documents, for the nine approval-status fields, for section structure and for Markdown/whitespace hygiene |
| **VERIFIED** | Nine decisions still `OWNER-APPROVED`; F-P7410B-01 wording matched its recorded text; P7.4.10b report hash identical before and after; no conflict markers or malformed rows; record and report state the same policy |
| **OWNER-APPROVED** | the mid-run eligibility failure policy (P7.4.10c §1) — **policy only** |
| **SOURCE-REVIEWED** | line references used to describe where implementation would land — `config.py` :378–382 (3-of-10 window), `face_recognition.py` :385/:628, `attendance.py` :604/:880. Read-only; no source was modified |
| **PROPOSED** | verification rows V23–V28 (§17.7) — not approved test design, not executed |
| **NOT TESTED** | all behaviour: frame rejection, evidence reset, loop continuity, sanitization, recovery |
| **NOT MEASURED** | latency, timeout enforcement, camera timing, failure frequency, calibration |

---

## 16. Recommended next checkpoint

**Recommendation only — nothing here is authorized.**

**`P7.4.11 — Recognition Eligibility Remediation Implementation`**, which the owner may authorize in a separate checkpoint. With this closure the implementation has a complete policy input: sole authority, disagreement rule, fail-closed posture, timeout values, both gates, primary-only reads, no caching, DB-less refusal, the §9.1 documentation correction, and now the mid-run behaviour with mandatory evidence invalidation.

Recommended for that authorization:

1. **Implement the mid-run behaviour as decided** — frame rejection with loop continuity and evidence invalidation — and argue the reset mechanism explicitly (§17.4 requirement 6) rather than leaving it implicit.
2. **Verify with V23–V28** (currently `PROPOSED`) alongside the existing V1–V22 expectations, especially V24 (no pre-outage evidence reuse) and V25 (no attendance-state side effect).
3. **Enforce** the 3 s budget and add the timeout test that closes F-P7410A-05's remaining half.
4. **Measure** the real lookup latency against the 333 ms temporal window instead of assuming the approved defaults fit.
5. **Keep P7.4.11 §12 unmet** until F-P7410-01/02/03 are fixed and the verification rows have actually been executed.

**P7.4.11 is not authorized by this checkpoint, and no subsequent Phase 7 checkpoint is authorized.** Awaiting explicit owner authorization.
