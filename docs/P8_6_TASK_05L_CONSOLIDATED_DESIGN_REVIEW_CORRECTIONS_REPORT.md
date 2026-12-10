# P8.6 Task 05L — Consolidated Final Design-Review Corrections Report

**Status:** DOCUMENTATION CORRECTION ONLY — NO IMPLEMENTATION, NO AUTHORIZATION, NO ACCEPTANCE
**Task:** P8.6 Task 05L — consolidated corrections to the findings of the Task 05K review
**Finding under design:** R-07 (Medium) — No PostgreSQL dump/restore tooling — **OPEN**
**Date:** 2026-12-10
**Report path:** `docs/P8_6_TASK_05L_CONSOLIDATED_DESIGN_REVIEW_CORRECTIONS_REPORT.md`
**Corrected by Task 05M (2026-12-10):** the disposition counts (§1), the severity labels (§1, §8),
the item 14 scope (§6), the authorization sequence and the readiness statement (§8). No finding
status and no owner decision changed.
**Corrected by Task 05N (2026-12-10):** the prerequisite scope labels in §6 (items 10, 11, 15 and
18, and the item 14 row) and the readiness sequence in §8. No finding status and no owner
decision changed.
**Corrected by Task 05O (2026-12-10):** the Track B scope in the §6 rows for items 10 and 11 and
the Track B list in §8, plus one check in §7. No finding status and no owner decision changed.

This task corrects documentation only. It records no owner decision, authorizes no track, stage
or level, closes no finding, and starts no implementation. R-07 stays **OPEN**. Task 06 stays
**NOT AUTHORIZED**. The Task 05 design is **not accepted**.

---

## 1. Verdict

Four High, seven Medium and three Low findings of the Task 05K review were reviewed one by one.
The 14 findings have four dispositions, and each finding appears in exactly one of them.

| Disposition | Count | Findings |
|---|---|---|
| Corrected in the design document | 10 | H-2, H-3, H-4, M-2, M-3, M-4, M-5, M-6, M-7, L-3 |
| Clarified but still open | 2 | H-1, M-1 |
| Recorded without editing | 1 | L-1 (a historical committed report) |
| Partially corrected; the remaining part is intentionally unchanged | 1 | L-2 ((a) and (b) corrected; (c) left as it is) |
| **Total** | **14** | |

Owner decisions are **not** findings and are not counted here. Four decisions are associated with
these findings. They stay unresolved and no finding status depends on them for this count.

| Associated owner decision | Related finding | Finding severity |
|---|---|---|
| §15 item 19 — how authorization is enforced | H-1 | High |
| §15 item 16 — the allowlist comparison inputs and the enforcement mechanism | M-1 | Medium |
| §15 item 1 — the restricted destination approval | M-7 | Medium |
| §15 items 5 and 12 — the Windows credential and allowlist scope | H-4 | High |

No Critical defect was found by the review, and none was added. No `NOT AUTHORIZED` label, no
`NOT VERIFIED` statement, no §15 item status and no exit code meaning was weakened.

---

## 2. Preflight: baseline and hashes

| Item | Value |
|---|---|
| Branch | `main` |
| HEAD | `dea51588a5ce2d9b63d8a0a101c9813f6a394ba3` |
| `git status --short` before the edit | ` M` design document, ` M` owner ledger, `??` Task 05K report |
| Git index | empty |
| Design document before | 2,701 lines / 209,376 bytes, SHA-256 `0f8083e623029ae98d01e7dde389ad60f27e1d783bbe3fce440ceeaf5319bee2`, blob `f33d066bfac1c6a325b8f8871ad7ff54f73eefcf` |
| Ledger before | 933 lines / 60,298 bytes, SHA-256 `3789bf4aabe946f83c5e92217d23833ca3f55f7e55649eab0ed43c6e234ac090`, blob `181e6dd2ea9d42f2987de7a566e3c9349188a12a` |
| Task 05K report before | 1,022 lines / 63,522 bytes, SHA-256 `dc7a6611f3ccb5e3f0c01f0de725c0ecb919a85555f73d1b64c1e6359396f458` |
| Task 06 report | 117 lines / 9,063 bytes, SHA-256 `290f52ccd9ee3359d1ec313c0fcbbbe5a06400107ee21bf389143561adf1c486`, blob `2868900c1d06474100ae530135ec00e2739731ef` |

**Discrepancies between the Task 05K report and the files, found in preflight.** None in the
metadata: every hash, line count and blob ID in the review report matches the working tree. One
difference in a finding: the review's **L-2 (c)** says that "§7.5.3 refers to 'stages 1–7' in §12
while the table has nine stages" is a defect. The §12 row reads "the destination absent after
stages 1–7", and that is correct: stages 1–7 never create the destination, stage 8 is the
publication rename and stage 9 is post-publication verification (§7.5.3). The finding is
**recorded and not corrected**, because a change would make a correct sentence wrong.

---

## 3. Finding-by-finding disposition

Legend: **C** corrected, **O** clarified but still open, **R** recorded without editing,
**P** partially corrected with the remaining part intentionally unchanged. A need for an owner
decision is shown in the text and is not a disposition of its own.

| ID | Underlying issue | Class | Sections affected | Correction made | Disposition |
|---|---|---|---|---|---|
| H-1 | The tools have no input that carries the authorization level, although §11 exit 2 and two §12 rows require a refusal for a level the tool cannot read | Process/control gap plus documentation inconsistency | §1, §5.12.3 (new), §11, §12, §15 item 19, §18 | New §5.12.3 **proposes** that the owner record is a process control outside the tools, pending §15 item 19; no argument, environment variable, configuration value or file declares a level; the removed clause no longer appears in exit 2; the §12 row now states that the run must not be started, and that the L1 boundaries still hold if it is started | **O** — the enforcement mechanism is item 19 and is open |
| H-2 | Track A prerequisites omitted §15 items 14 and 20 while §16 step 3 required the §7.5.2 publication validation | Missing design requirement (stage prerequisites) | §5.12 Track A table, §5.12.2, §15 preamble, §16 steps 1 and 4, §18 | Item 20 is now a prerequisite of A1b and A2, and item 14 of A2, in the table, the §16 steps, the §15 preamble and §18 | **C** |
| H-3 | Track B prerequisites and §16 step 5 omitted §15 item 4 (target source name) | Missing design requirement | §5.12 Track B table, §16 step 5 | Item 4 is now a row in the Track B prerequisite table and is named in §16 step 5 | **C** |
| H-4 | The Windows ACL refusal blocks every password-authenticated **backup**, not only restore | Documentation inconsistency | §5.8.3, §14, §18 | A new §5.8.3 bullet and a §14 addition state the backup consequence (L2 and above); §18 states that Track A cannot reach L2 on the validated host until an ACL mechanism exists | **C** — the mechanism choice stays with items 5 and 12, which are unresolved |
| M-1 | Checks 3 and 9 compare against an expected owner and a protected directory that the design never names | Missing design requirement plus owner decision | §5.9.1, §5.9.2 check 9, §15 item 16 | §5.9.1 names the two values as required deployment inputs; check 9 repeats it; item 16 now must name both; a check that cannot be performed is a refusal, not a pass | **O** — item 16 is unresolved |
| M-2 | A published backup can coexist with exit 9 and its standing was undefined | Missing design requirement (failure behaviour) | §5.8.3 | A new bullet defines the artifact as "published, run unconfirmed": complete, unattested, not a completed backup; acceptance path is the §7.5.4 hash check; the owner quarantines | **C** |
| M-3 | Recoverability evidence needs a restore, which is Track B and unauthorized | Missing design requirement (scheduling fact) | §10, §18 | §10 states that levels 4–5 need Track B and that Track A alone cannot claim a verified recoverable backup; §18 repeats it | **C** |
| M-4 | The L2 row said "not published" while §16 step 3 required a publication validation | Documentation inconsistency | §5.12.1 | The L2 destination is now "a disposable destination directory the tool publishes into and the run removes; nothing is copied elsewhere, retained or moved off the host" | **C** |
| M-5 | The Option B written acceptance had no record form | Missing design requirement | §5.2, §15 item 1, §7.3 (reference) | The acceptance ledger entry is named as the only record form, with the accepted exposure and the approved destination quoted in it; the manifest field follows that entry | **C** |
| M-6 | `--verify-only` had no defined gate set | Missing design requirement | §8.1, §8.2 | The argument row and a new §8.2 bullet state that it opens no connection; gates 1–4 and 6 run; gates 5 and 7 are reported **not run**; `--dry-run` treats the target gates the same way | **C** |
| M-7 | The required "owner-approved restricted destination" had no register item | Missing design requirement (register completeness) | §5.12 Track A table, §6, §15 item 1 | The approval is attached to item 1 in §15 and in a new §6 row, and the A2 row cites it; the register is not renumbered | **C** — the approval itself stays with item 1, which is unresolved |
| L-1 | The committed Task 06 report states the corrected L1 rule and an older repository state | Documentation inconsistency in a historical report | §13 | The report is **not rewritten**. §13 now records it as a historical snapshot of 2026-12-09, names the stale values and states that §5.12.2 and §15 item 19 are current | **R** — recorded only; the owner may later ask for a note in that file |
| L-2 | (a) §13 cited §5.8.7 for the ACL rule; (b) `§5.11.3`–`§5.11.7` name list items, not subsections; (c) the "stages 1–7" citation | Documentation inconsistency | §7.2, §7.5.2, §7.5.4, §12, §13, §15 item 20 | (a) now cites §5.8.3 and §5.9.2 check 9; (b) every live citation now reads "§5.11 item N"; (c) left unchanged because it is accurate; the historical §1 and §17 text that quotes the old form is unchanged | **P** — **C** for (a) and (b); (c) intentionally unchanged |
| L-3 | One bullet under "Any one is exit 2" named a condition that §5.9 and §5.10.2 give as exit 3 | Documentation inconsistency (exit-code contract) | §5.10.1 | The bullet now names exit 3, and the list header states the exception | **C** |

---

## 4. What changed in the design document

Only one file changed:
`docs/P8_6_TASK_05_POSTGRESQL_BACKUP_RESTORE_REQUIREMENTS_AND_DESIGN.md`.

| Area | Change |
|---|---|
| Header | A new `**Revision:**` line for Task 05L; Task 05I moved into `**Previous revisions:**` |
| §1 | One paragraph that lists the Task 05L corrections and states that no decision is recorded |
| §5.2 Option B | The record form of the written acceptance |
| §5.8.3 | Backup consequence of the ACL gap; the "published, run unconfirmed" artifact beside exit 9 |
| §5.9.1, §5.9.2 check 9 | The two required allowlist comparison inputs |
| §5.10.1 | Exit 3 for a foreign backend, plus the exception in the list header |
| §5.12.1 | L2 destination is published into and removed by the run |
| §5.12.2 | Item 20 named as an L2 prerequisite |
| §5.12 Track A | Item 20 at A1b and A2; item 14 at A2; the "items not needed" paragraph corrected |
| §5.12 Track B | New row for §15 item 4 |
| §5.12.3 (new) | How a recorded authorization is applied: a **proposed** process control pending §15 item 19, no tool input, no enforcement claim |
| §6 | New row for the destination approval, attached to item 1 |
| §7.2, §7.5.2, §7.5.4, §12 | `§5.11 item N` citations |
| §8.1, §8.2 | `--verify-only` gate set |
| §10 | Recoverability needs Track B |
| §11 | The level clause removed from exit 2, with a note on what exit 2 covers |
| §12 | The corrected L1 authorization row |
| §13 | §5.8.3 and check 9 cited; the Task 06 report recorded as historical |
| §14 | The backup consequence of the Windows ACL gap |
| §15 | Preamble updated for items 20 and 14; items 1, 16 and 19 extended (no status change) |
| §16 | Steps 1, 4 and 5 updated; Task 05L added to the "no step is executed by" list |
| §17 | New "Correction history (Task 05L)" section; the section title now ends at Task 05L |
| §18 | The L2 prerequisite list, the internal-consistency sentence and a new Task 05L paragraph |
| Final verification | Four new checks for the corrections above |

No requirement identifier was added, removed, renumbered or given a new status. FR-1 to FR-30 and
NFR-1 to NFR-6 are unchanged. The exit-code numbering 0–9 is unchanged. The seven restore gates,
the six publication preconditions and the nine failure stages are unchanged.

---

## 5. Owner-decision protection

- No encryption option was selected. §5.2 and §7.2 still select neither Option A nor Option B.
- No mechanism, retention count, schedule, offsite rule, version range, credential mechanism,
  isolation approach or allowlist policy was chosen.
- No Track A or Track B stage was authorized, and no level was authorized. Every label stays
  `NOT AUTHORIZED` or `PRODUCTION USE NOT AUTHORIZED`.
- §15 item 19 still lists every stage as **not recorded**. Item 1, item 16 and item 19 gained a
  description of what the owner must decide; none of them gained a decision.
- §15 item 1 now also covers the destination approval. That is an attachment, not a new item, and
  it records no choice.
- Task 05J acceptance is unchanged and is not read as acceptance of the Task 05 design.
- R-07 stays OPEN. No finding was closed.

---

## 6. Outstanding owner decisions

All twenty §15 items remain **UNRESOLVED — NOT RECORDED**. The following need explicit owner input
before the design can be accepted or any stage can start.

| Item | Decision still needed | Blocks |
|---|---|---|
| 1 | Option A or Option B, **plus** the restricted destination for L3 and L4, and under Option B the written acceptance in the ledger | L3, L4 |
| 2 | Option A mechanism, dependency, key handling and verification procedure | L3 under Option A |
| 3 | Allowlist mechanism, format and location | Track B, all stages |
| 4 | Target source name, or the target-file-only choice | Track B, all stages |
| 5 | Credential mechanism, plus the Windows protection requirement | L2 and above; Track B |
| 6 | Empty-target-only policy as an absolute rule | Track B, all stages |
| 7 | Retention counts and pruning scope | L4 |
| 8 | Manual-only scheduling responsibility | L4 |
| 9 | Offsite scope and protection | L4 |
| 10 | Supported PostgreSQL version range | L4 (stage A3); every Track B stage, for the version gate of §8.2 |
| 11 | Role and grant export | L4 (stage A3); stage B3 only |
| 12 | Allowlist administration process, location and the Windows answer | Track B, all stages |
| 13 | Restore isolation approach and its validating test | B2, B3 |
| 14 | Immutability confirmation for artifacts that are retained (a stage A2 prerequisite only) | Stage A2 (level L3 and above); L2 retains no completed artifact, while §5.11 rule 1 still covers its artifact until the run removes it (Task 05N) |
| 15 | `sslpassword` policy | Track B, all stages; not a Track A prerequisite (Task 05N) |
| 16 | The administrative and runtime identities, the expected owner and the protected directory the checks compare against, and the enforcement mechanism | Track B, all stages |
| 17 | Child-environment allowlist and its host test | L2 and above; Track B |
| 18 | SSL client-key policy | Track B, all stages; not a Track A prerequisite (Task 05N) |
| 19 | Each stage and level record, **plus** whether authorization enforcement is a process control or a tool input | Every stage |
| 20 | Publication mechanism, its validation and the post-publication verification | A1b, A2 |

Two decisions are new only in their **scope**, not in number: item 19 now also asks how
authorization is enforced, and item 1 now also covers the destination.

The "Blocks" column states the design's scope, not a new decision (Task 05N). Track A level L2 is
items 5, 17 and 20, and level L3 is every L2 item plus items 1, 2 (Option A), 14 and 20; the Track
A stage table states that Track A needs neither item 15 nor item 18, because the backup path
refuses client-key material before the child starts (§5.8.10). Items 7–11 belong to stage A3,
which is level L4, so level L3 does not need item 10 or item 11. A listed prerequisite is not a
decision and is not an authorization.

Track B is separate from those levels (Task 05O). The supported version range (item 10) is a
prerequisite of every Track B stage, because the version gate of §8.2 is part of the code under
test. The role and grant export decision (item 11) is a prerequisite of stage B3 only, because
only a real-target restore into a fresh cluster has no roles or grants (§5.7, §5.12).

The Task 05K review read item 18 as blocking Track A at L2 and above. The design's Track A table
and its "does not need" paragraph say otherwise, and this report follows the design. A stricter
scope would need the Track A table in §5.12 to change first. Task 05N does not make that change
and does not treat either reading as approved.

---

## 7. Consistency checks performed

| Check | Result |
|---|---|
| Every stage prerequisite table agrees with §15 and the §16 steps | Pass. Items 4, 14 and 20 appear wherever the dependent step requires them |
| Decision register, authorization rules, implementation breakdown, acceptance matrix and summary agree | Pass for the corrected items; §6, §15, §16, §12 and §18 now use the same prerequisite sets |
| The Task 06 report is not presented as current | Pass. §13 records it as historical and names the superseded statements |
| No `?` marker remains in a prerequisite table | Pass. No such marker exists in the document |
| Exit-code contract is exact | Pass. A foreign backend is exit 3 in §5.9, §5.10.1, §5.10.2 and §12; exit 2 no longer mentions a level |
| Live `§5.11.N` citations | Pass. Only the historical records in §1, §17 and the Task 05L history table still quote the old form |
| `NOT VERIFIED` statements | Unchanged, and the backup consequence was added, not removed |
| Cross-track inference | No path added by which one record covers another stage |
| Finding disposition count | Pass. 10 corrected + 2 clarified and open + 1 recorded without editing + 1 partially corrected = 14. Owner decisions are in a separate table and are not counted as findings (Task 05M) |
| Severity labels | Pass. H-1 and H-4 are **High**; M-1 and M-7 are **Medium**. The four owner-decision groups carry no severity label of their own (Task 05M) |
| Item 14 | Pass. §5.12 Track A, §5.12.2, the §15 preamble, §15 item 14, §16 step 4 and §18 all make item 14 a stage A2 (L3 and above) prerequisite only (Task 05M) |
| H-1 wording | Pass. §5.12.3 gives the process control as a proposed model pending §15 item 19, and no section says that the tool enforces the level (Task 05M) |
| L2 prerequisite sequence | Pass. Items 5, 17 and 20 are the Track A L2 set in §5.12, §5.12.2, the §15 preamble, §16 step 1 and §18. No section adds item 15 or item 18 to a Track A level (Task 05N) |
| L3 prerequisite sequence | Pass. Stage A2 requires A1b complete, so L3 now names every L2 item as well as items 1, 2 (Option A), 14 and 20; items 10 and 11 are level L4 only (Task 05N) |
| Item 14 scope | Pass. §5.11 rule 9 states that rule 1 covers every completed artifact, including an L2 artifact while it is published, and that item 14 confirms the retention-time policy for artifacts that are kept (Task 05N) |
| Track B prerequisite table | Pass. Design §5.12 names items 3, 4, 5, 6, 10, 12, 13, 15, 16, 17 and 18 for every stage, with item 10 for the version gate of §8.2, and item 11 for stage B3 only. §16 step 5, §18 and this report use the same assignments (Task 05O) |

---

## 8. Readiness statement

The Task 05 design is **not accepted and not yet ready for acceptance**. The state has five parts,
and they must not be merged.

1. **Corrected by documentation.** Ten review findings are corrected (§1). H-4, M-2 to M-7 and
   L-3 no longer contradict another section. H-2 and H-3 were corrected but still depend on items
   14, 20 and 4, which the owner has not recorded.
2. **Clarified but still open.** H-1 and M-1 stay open. H-1 is a **High** finding: the tools have
   no authorization-level input, and the document now proposes a process control instead of
   claiming one. M-1 is a **Medium** finding: checks 3 and 9 still compare against inputs that the
   owner has not named. Neither finding is resolved, and neither is a mere wording issue.
3. **Owner decisions still unresolved.** All 20 §15 items remain unrecorded. Four decision groups
   are associated with the open and corrected findings: item 19 (H-1), item 16 (M-1), item 1
   destination approval (M-7) and items 5 and 12 Windows scope (H-4). These are decisions, not
   findings, and no severity is assigned to them.
4. **Platform behaviour that remains unverified.** The Windows ACL mechanism is `NOT VERIFIED`,
   and it blocks every password-authenticated backup at L2 as well as every restore. The
   directory rename behaviour of §7.5.2 is `NOT VERIFIED` until item 20 is validated. `pg_dump`
   is not on `PATH`. No backup or restore was run by this task or by Task 05L.
5. **Why the design is not ready.** Acceptance needs a recorded answer to item 19 and the other
   items a track names, plus platform evidence for the ACL and rename behaviour. Documentation
   corrections cannot supply either. So the design stays **not accepted**, R-07 stays **OPEN** and
   Task 06 stays **NOT AUTHORIZED**.

The recommended sequence does not assume an authorization. The owner records **one** of these two
answers under §15 item 19:

- **No stage and no level is authorized.** That is a complete answer. Work stays stopped.
- **A named stage at a named level is authorized**, for example A1a at L1. Every prerequisite
  that stage and level name still applies, and each later stage needs its own record.

No authorization is inferred from Task 05L, Task 05M or Task 05N, from Task 05J acceptance, from
acceptance of this design or from an incomplete ledger entry. After a stage and level are
recorded, the owner resolves the items that stage needs. Each list below is the **complete** set
for that level, because a level includes the level below it and stage A2 requires A1b complete
(§5.12, §5.12.2):

| Track A level and stage | Complete prerequisite set |
|---|---|
| L1 — stage A1a | §15 item 19, recorded for stage A1a at level L1. No other item and no encryption decision |
| L2 — stage A1b | Stage A1a complete, plus items 5, 17 and 20, plus a recorded authorization for the run that names the disposable instance and the disposable destination |
| L3 — stage A2 | Stage A1b complete (so all of L2), plus item 1 with its destination approval, item 2 under Option A, item 20 for the publication step, and item 14 |
| L4 — stages A3 and A4 | Stage A2 complete (so all of L3), plus items 7, 8, 9, 10 and 11, plus host evidence for §5.8.8; stage A4 adds validation evidence and owner acceptance |

Items 3, 4, 6, 12, 13, 15, 16 and 18 are not Track A prerequisites at any level, and items 15 and
18 are prerequisites of every Track B stage only (§5.12). The Track B table makes this list a
prerequisite of stage B1 and of every later stage: items 3, 4, 5, 6, 10, 12, 13, 15, 16, 17 and
18, plus the item 19 entry for the stage. Item 10 is the supported version range that the version
gate of §8.2 needs at every stage. Item 11 (role and grant export) is a stage B3 prerequisite
only, because only a real-target restore into a fresh cluster has no roles or grants (§5.7;
Task 05O). Stage B2 adds approved isolation and demonstrated empty-target validation, and stage B3
adds validated isolation evidence and owner acceptance.

A listed prerequisite is not an owner decision and not an authorization. These lists state what
must be recorded before a run; they record nothing, and no level or stage is authorized today.

No claim is made here that the design is complete, and no High finding is presented as resolved
while its underlying issue is open.

---

## 9. Verification of this task

- Files created: this report only.
- Files changed: `docs/P8_6_TASK_05_POSTGRESQL_BACKUP_RESTORE_REQUIREMENTS_AND_DESIGN.md` only.
- The owner ledger, the Task 05K report, the Task 06 report and every other document are byte
  identical to the preflight state.
- No source file, test, script, migration or configuration was created or changed.
- No PostgreSQL instance was contacted; no `pg_dump`, `pg_restore`, `psql`, migration or
  encryption command was run; no backup or restore artifact was created.
- Nothing was staged, committed, pushed, amended, reset, checked out, stashed or cleaned.
- Exact metadata is reported in the handoff message of this task.

**Correction by Task 05M.** Task 05M changed this report in §1 (the disposition table and a
separate owner-decision table), §3 (the disposition cells), §4 (the §5.12.3 row), §6 (item 14),
§7 (four new checks) and §8 (the readiness statement). It changed no finding status and no owner
decision. The design document changed in the same way where it repeated these points (§1, §5.12.2,
§5.12.3, §15, §17, §18, Final verification). Nothing was staged or committed.

**Correction by Task 05O.** Task 05O corrected the Track B scope. It changed this report in §6
(the "Blocks" cells for items 10 and 11), §7 (one new check) and §8 (the Track B list). It changed
no finding status, no owner decision and no authorization. The design document changed in §5.12
Track B (the intro and two new rows), §5.12.2, §16 step 5, §17, §18 and Final verification.
Nothing was staged or committed.

**Correction by Task 05N.** Task 05N reconciled the prerequisite scope labels. It changed this
report in §6 (the "Blocks" cells for items 10, 11, 15 and 18, and the item 14 row for clarity) and
in §8 (the complete L1 to L4 lists, kept separate from Track B). It added three checks in §7. It
changed no finding status, no owner decision and no authorization. The design document changed in
§5.11 (new rule 9), the Track A table and its "does not need" paragraph, §5.12.2, the §15
preamble, §16 step 1, §17, §18 and Final verification. Nothing was staged or committed.
