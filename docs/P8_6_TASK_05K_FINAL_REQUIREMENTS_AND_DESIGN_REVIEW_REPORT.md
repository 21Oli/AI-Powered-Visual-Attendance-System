# P8.6 Task 05K — Final PostgreSQL Backup/Restore Requirements and Design Review

**Status:** REVIEW ONLY — NO IMPLEMENTATION, NO AUTHORIZATION, NO ACCEPTANCE
**Task:** P8.6 Task 05K — independent read-only final requirements and design review
**Finding under review:** R-07 (Medium) — No PostgreSQL dump/restore tooling — **OPEN**
**Date of review:** 2026-12-10
**Report path:** `docs/P8_6_TASK_05K_FINAL_REQUIREMENTS_AND_DESIGN_REVIEW_REPORT.md`

This report reviews the current working-tree revision of the Task 05 design. It creates no
owner approval, closes no finding, authorizes no track, stage or level, and starts no
implementation. R-07 stays **OPEN**. Task 06 stays **NOT AUTHORIZED**.

---

## 1. Executive summary

The Task 05 design is a coherent, unusually careful requirements document. After Task 05I it
contains no direct internal contradiction on the points that earlier reviews found: the
encryption policy is stated conditionally and selects neither option, the credential path is
split into four separate data items with a fail-closed refusal policy, the restore path has
seven cumulative gates plus an allowlist that is explicitly *not* claimed to be a security
boundary where the platform cannot prove the separation, and the backup publication boundary is
stated as one directory rename with four properties that are separately claimed or not claimed.

The document is **ready for the owner's twenty policy decisions**. It is **not yet ready for
final design acceptance**, because this review found four High issues and seven Medium issues
that are documentation and dependency defects, not owner policy choices:

- **H-1** No mechanism is defined for the tools to learn which authorization level is recorded,
  although §11 exit 2 and two §12 test rows require a refusal "not permitted by the recorded
  authorization level".
- **H-2** The Track A stage prerequisites omit §15 item 20 (publication mechanism) and item 14
  (immutability confirmation), while §16 step 3 requires publication validation at level L2.
- **H-3** The Track B prerequisite list and §16 step 5 omit §15 item 4 (target source name),
  although §8.1 and §5.8.9 depend on `ATTENDANCE_RESTORE_TARGET_DATABASE_URL`.
- **H-4** On the only validated platform (Windows), §5.8.3 makes every password-authenticated
  backup a refusal until an ACL mechanism is implemented, so Track A cannot run there. The
  document says this about restore but not about backup.

All twenty §15 decisions are unresolved. None is approved, deferred or inferred by this review.
The recommended next action is for the owner to record decisions in the order given in §15 of
this report, and to authorize one documentation-only correction task for the High issues before
final design acceptance.

---

## 2. Review scope and method

Reviewed in full: every section of
`docs/P8_6_TASK_05_POSTGRESQL_BACKUP_RESTORE_REQUIREMENTS_AND_DESIGN.md` (2,701 lines), with
particular attention to §1, §2, §3, §4.1 (FR-1–FR-30), §4.2, §5.1–§5.12.2, §6, §7.1–§7.5.4,
§8.1–§8.3, §9, §10, §11, §12, §13, §14, §15 (items 1–20), §16, §17 and §18.

Consulted for consistency: `docs/P8_6_TASK_04_POSTGRESQL_BACKUP_RESTORE_ASSESSMENT_REPORT.md`,
`docs/P8_6_TASK_06_POSTGRESQL_BACKUP_IMPLEMENTATION_READINESS_REPORT.md`,
`docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md`, `docs/CONFIGURATION_AND_LIMITATIONS.md`,
`docs/OPERATIONS_RUNBOOK.md`, and the Git history for committed versus working-tree state.

Method: read-only inspection; section-by-section cross-reference; a formal check that every
FR/NFR identifier is present and that internal cross-references name an existing target; a
comparison of the design's authorization claims against the ledger; and an extraction of every
§15 item followed by a mapping of each item to the stages and levels that depend on it.

Limits of the method: no PostgreSQL instance was contacted, no `pg_dump` or `pg_restore` was
run, no platform filesystem property was measured, and no encryption mechanism was evaluated.
Every statement about platform behaviour in this report repeats the design's own `NOT VERIFIED`
status and does not convert it into evidence. No biography, biometric data or private file was
read.

No file other than this report was created, changed or deleted.

---

## 3. Repository preflight and document identity

| Item | Value |
|---|---|
| Repository path | `C:/Users/olibe/Desktop/AI-Powered-Visual-Attendance-System` |
| Branch | `main` |
| HEAD | `dea51588a5ce2d9b63d8a0a101c9813f6a394ba3` |
| `git status --short` at preflight | ` M docs/P8_6_TASK_05_POSTGRESQL_BACKUP_RESTORE_REQUIREMENTS_AND_DESIGN.md`, ` M docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` |
| Git index | empty (`git diff --cached` produced no output) |
| Untracked files | none |
| Design document | 2,701 lines / 209,376 bytes, SHA-256 `0f8083e623029ae98d01e7dde389ad60f27e1d783bbe3fce440ceeaf5319bee2`, blob `f33d066bfac1c6a325b8f8871ad7ff54f73eefcf` |
| Committed design document at HEAD | blob `52f88e460ec93c2fd761c6cb6468f87d24664ed7`, 2,701 lines — the Task 05I revision, containing §7.5.2 and 16 Task 05I references |
| Owner ledger | 933 lines / 60,298 bytes, SHA-256 `3789bf4aabe946f83c5e92217d23833ca3f55f7e55649eab0ed43c6e234ac090`, blob `181e6dd2ea9d42f2987de7a566e3c9349188a12a` |
| Task 04 assessment | present, 297 lines, SHA-256 `ba250163dd97720892733af5a17ceda9fd5f167217e681489abe2d133797e085` |
| Task 05 design readiness report | **not present** under any name in `docs/`; no earlier Task 05 readiness report exists |
| Task 06 readiness report | present and committed at HEAD; content dated 2026-12-09 against HEAD `46b2919` (see L-1) |

The working-tree design document matches the accepted Task 05J state: Task 05J changed only the
two closing lists in §13 and §16, and those two statements name Task 05I in the text read here.

---

## 4. Task 05J baseline confirmation

The ledger entry `## P8.6 Task 05J — owner acceptance (2026-12-10)` accepts Task 05J and only
Task 05J. It states that the acceptance scope is the two historical-reference corrections in §13
and §16, that the accepted evidence is the handoff and the reviewed two-hunk diff, that the
document metadata is *reported handoff metadata*, and that the entry does not accept the Task 05
design, does not close R-07, does not authorize any Track A or Track B stage, and does not
authorize Task 06.

This review confirms that position and adds nothing to it:

- Task 05J is a documentation-only correction. It carries no design authority.
- The Task 05 design remains unaccepted. The ledger has no Task 04, Task 05 or R-07 entry.
- The uncommitted state of the design document and the ledger is the Task 05J change only; the
  Task 05I design revision is committed at HEAD.

---

## 5. Overall design assessment

**Strengths.**

1. Requirements are traceable. Every one of the ten Task 04 gaps maps to named sections, and
   FR-1 to FR-30 plus NFR-1 to NFR-6 are numbered and cross-referenced.
2. The design separates four credential data items, states which may be printed, and makes the
   masked DSN explicitly useless as a secret source. This closes a real class of defect.
3. Refusals are the default. NFR-6 requires a control to be verified at run time, and an
   unverifiable control causes a refusal rather than a warning.
4. The design states what it does *not* claim: durability, cleanup success, recovery from an
   ambiguous publication, exclusivity of a restore target, POSIX behaviour and Windows ACL
   behaviour are each named as unclaimed or `NOT VERIFIED`.
5. Authorization is layered: two independent tracks, four levels, and one recorded
   authorization per stage, so a low-level authorization cannot be read as a higher one.

**Weaknesses.**

1. The authorization-level framework is described but has no input path into the tools, while
   the exit-code contract and two test rows assume the tools enforce it (H-1).
2. Stage prerequisite lists and §16 step lists are incomplete for items 4, 14 and 20 (H-2, H-3).
3. The Windows ACL gap is treated as a restore blocker only, although it also blocks every
   password-authenticated backup on the validated host (H-4).
4. Several operational inputs are named but never defined: the administrative identity the
   allowlist checks compare against, the protected allowlist directory, and the approval of the
   backup destination (M-1, M-7).
5. One historical report (Task 06) now states the opposite of §5.12.2 on the L1 prerequisite
   (L-1). It is a historical document, but a reader can mistake it for current.

**Counts.** 30 functional requirements, 6 non-functional requirements, 20 unresolved owner
decisions, 20 findings in this review (4 High, 7 Medium, 3 Low, 6 Informational), 0 Critical.

---

## 6. Findings and evidence

Severity classes: Critical design defect, High design risk, Medium design gap, Low documentation
issue, Informational limitation, Owner decision required. "Blocks acceptance" means blocks final
Task 05 design approval, not the owner's policy decisions.

### H-0 — no Critical design defect found

No Critical defect is recorded. The design contains no statement that would authorize a
destructive or unprotected operation, no credential in `argv`, no overwrite path, no non-empty
restore path and no production claim. Every `NOT VERIFIED` item is either refused or explicitly
not claimed. The findings below are gaps and consistency defects.

### H-1 — Authorization level has no input path into the tools

- **ID:** F-05K-H1. **Severity:** High design risk. **Owner decision required:** yes, for the
  mechanism.
- **Sections:** §5.12.1, §5.12.2, §11 (exit 2), §12 (two L1 rows), §7.1, §8.1.
- **Evidence:** §11 exit 2 includes "a backup or restore that the recorded authorization level
  does not permit (§5.12.1)". §12 contains "*(05H; 05I)* Level L1 offline test with no §15 item
  19 authorization recorded → … the run is refused as not authorized (§5.12.2)". §7.1 and §8.1
  define no argument or environment variable that carries the level, and §5.12 says the document
  "applies none of them".
- **Impact:** the tool cannot both have no level input and refuse a run for lacking a level. As
  written, either the refusal is documentation-only (the tool never enforces it) or an
  unapproved input is required. A self-declared `--authorization-level` flag would let the
  operator grant the level to itself — the very thing §5.6 and §15 item 19 forbid.
- **Required resolution:** state that level enforcement is a process control outside the tool
  and remove the enforcement language from §11 and §12, or define an owner-controlled input that
  the tool can read and that the operator cannot forge. This is a documentation correction plus
  a possible new owner decision.
- **Blocks final acceptance:** yes. **Blocks Track A:** A1a only as wording; **Track B:** B1 as
  wording.

### H-2 — Track A prerequisites omit items 14 and 20

- **ID:** F-05K-H2. **Severity:** High design risk. **Owner decision required:** yes (items 14,
  20).
- **Sections:** §5.12 Track A table, §5.11 item 8, §7.5.2, §15 items 14 and 20, §16 step 3.
- **Evidence:** the Track A table gives A1a → item 19; A1b → items 5 and 17; A2 → items 1 and 2;
  A3 → items 7–11; A4 → evidence and acceptance. §16 step 3 requires "Validate the publication
  boundary of §7.5.2 on the supported platform before any artifact is published … (§15 item 20)".
  §15 item 20 asks the owner to approve that boundary; §15 item 14 asks the owner to confirm
  completed artifacts stay immutable.
- **Impact:** a stage can be recorded as authorized while the publication mechanism it must use
  is unapproved. §5.11 item 8 says a future overwrite capability is item 14, yet no stage lists
  it, so the immutability confirmation is never scheduled.
- **Required resolution:** add item 20 to A1b (publication validation) and A2, and item 14 to A2
  or A3 in both §5.12 and §16, or state explicitly that publication is outside Track A until
  approved.
- **Blocks final acceptance:** yes. **Blocks Track A:** A1b and above; **Track B:** no.

### H-3 — Track B prerequisites omit §15 item 4

- **ID:** F-05K-H3. **Severity:** High design risk. **Owner decision required:** yes (item 4).
- **Sections:** §5.12 Track B table, §5.8.9 item 2, §8.1, §15 item 4, §16 step 5.
- **Evidence:** §8.1 requires `ATTENDANCE_RESTORE_TARGET_DATABASE_URL` or `--target-file`, and
  §5.8.9 calls the variable name a proposal: "the name is not an existing contract". §15 item 4
  is exactly "approve `ATTENDANCE_RESTORE_TARGET_DATABASE_URL`, or choose a target file only".
  The Track B prerequisite table lists items 3, 5, 6, 12, 13, 15, 16, 17, 18, and §16 step 5
  repeats that list. Item 4 is absent from both.
- **Impact:** the restore tool's target source is used before the owner has approved its name or
  its file alternative, and the gap is invisible in the prerequisite table that the owner uses
  to decide what to record.
- **Required resolution:** add item 4 to the Track B table and to §16 step 5.
- **Blocks final acceptance:** yes. **Blocks Track A:** no; **Track B:** B1.

### H-4 — The Windows ACL gap also blocks backup, not only restore

- **ID:** F-05K-H4. **Severity:** High design risk. **Owner decision required:** yes (item 12
  scope; item 5).
- **Sections:** §5.8.3 (Permissions), §5.8.4, §5.9.2 check 9, §9, §14, §18, §13.
- **Evidence:** §5.8.3 requires the password file's ACL to be "set and then read back and
  verified before the secret is written. If that verification is not available, the tool
  **refuses** and writes nothing (exit 2)." §14 adds: "no evidence in this repository shows that
  a restrictive Windows ACL can be applied and verified. The tool must refuse rather than assume
  it." §5.9.2, §9, §14 and §18 state the restore consequence. No section states the backup
  consequence.
- **Impact:** on the validated Windows host, every backup whose DSN carries a database password
  is refused. Track A can therefore never reach L2 or L3 there until an ACL mechanism exists,
  even if items 1, 2, 5, 17 and 19 are recorded. The document's recommendation implies the
  opposite by describing backup as gated only by policy decisions.
- **Required resolution:** state the backup consequence in §5.8.3, §14 and §18, and record it
  as a prerequisite for level L2, or approve a different password-file protection mechanism
  under item 5.
- **Blocks final acceptance:** yes. **Blocks Track A:** L2 and above; **Track B:** B1 and above.

### M-1 — The allowlist checks compare against inputs that are never defined

- **ID:** F-05K-M1. **Severity:** Medium design gap. **Owner decision required:** yes (item 16).
- **Sections:** §5.9.1, §5.9.2 checks 3 and 9, §5.9.5, §15 item 16.
- **Evidence:** check 9 refuses when "the file or directory owner is not the administrative
  identity recorded for this deployment, where the platform reports an owner", and check 3
  refuses a path that "resolves outside the owner directory". §5.9.1 says "No person is named
  here; the runbook names the account."
- **Impact:** the tool has no defined place to read the expected owner account or the protected
  directory. Two checks that decide a refusal cannot be implemented from the design as written.
- **Required resolution:** name the input (for example a required `--allowlist` path whose parent
  is the protected directory, plus a configured expected-owner value), or state that the checks
  are performed against the file's own reported owner only.
- **Blocks final acceptance:** yes. **Blocks Track A:** no; **Track B:** B1.

### M-2 — A published backup can coexist with exit 9, and its standing is not defined

- **ID:** F-05K-M2. **Severity:** Medium design gap. **Owner decision required:** no.
- **Sections:** §5.8.3 (Cleanup failure, Verification), §7.5.3 stages 8 and 9, §11 code 9, §5.11.
- **Evidence:** §5.8.3 says a password file that cannot be confirmed removed "downgrades the
  result to exit 9", even when the dump and publication succeeded. §7.5.3 stage 9 reports exit 9
  for a published directory with a mismatch.
- **Impact:** an operator can find a complete published backup beside exit 9. The design says
  exit 9 is never a completed backup, but it also says the published directory must not be
  deleted by the tool. The correct treatment of that artifact (usable, quarantine, re-verify) is
  not stated.
- **Required resolution:** one sentence per case: a credential-cleanup failure leaves the
  published backup intact but not attested; a post-publication mismatch requires owner
  quarantine. The restore tool's hash check already covers integrity, so name it as the
  acceptance path.
- **Blocks final acceptance:** no; it is a clarification. **Track A:** A1b and above.

### M-3 — Recoverability proof depends on Track B, which is unauthorized

- **ID:** F-05K-M3. **Severity:** Medium design gap. **Owner decision required:** no, but it is
  a scheduling fact the owner must see.
- **Sections:** §10 levels 4–5, §5.12 Track A, FR-6, §18.
- **Evidence:** FR-6 requires an integrity check before success; §10 distinguishes archive
  listing from restore ("archive listing is **not** proof of restoration"), and levels 4–5
  restore into an isolated disposable database. Restore is Track B and unauthorized at every
  stage.
- **Impact:** a level L3 backup can be complete and integrity-verified but not proven
  restorable. §18 does not say that Track A cannot reach a "verified recoverable backup" claim
  on its own.
- **Required resolution:** state in §10 and §18 that recoverability evidence requires a Track B
  capability, so the owner can decide whether to authorize restore earlier.
- **Blocks final acceptance:** no. **Track A:** L3 claim wording.

### M-4 — L2 publish-then-remove behaviour is not specified

- **ID:** F-05K-M4. **Severity:** Medium design gap. **Owner decision required:** no.
- **Sections:** §5.12.1 (L2 row), §5.11 items 3 and 5, §7.5.2, §16 step 3.
- **Evidence:** the L2 row says the destination is "a disposable directory that the run
  removes; no artifact is copied, retained, published or moved off the host", which says
  "published" is not allowed. §16 step 3 requires validating the publication boundary at L2, and
  the §12 L2 row expects no retained artifact.
- **Impact:** either L2 publishes (contradicting "not published") or it cannot validate §7.5.2
  (contradicting §16 step 3). The sequence for a disposable published-then-deleted directory is
  undefined.
- **Required resolution:** state that at L2 the tool publishes into a disposable destination,
  that this publication is authorized only for the validation run, and that the run removes the
  directory; or move publication validation to A2.
- **Blocks final acceptance:** no, if the wording is fixed. **Track A:** A1b.

### M-5 — Option B "written acceptance" has no record form

- **ID:** F-05K-M5. **Severity:** Medium design gap. **Owner decision required:** yes (item 1).
- **Sections:** §5.2 Option B, §6 row "Encryption approach", §15 item 1, §7.3.
- **Evidence:** Option B requires "The owner must explicitly accept the limitation in writing
  before the tool is used on any non-synthetic data", and FR-15 says "only after the owner
  records written acceptance".
- **Impact:** no document, ledger field or manifest field is designated as the record. The
  manifest writes `encryption_policy: "B"` only "after the owner records that decision", but the
  record location is undefined.
- **Required resolution:** name the record (the acceptance ledger entry, with the accepted risk
  text) so both the manifest rule and the ledger point to the same artifact.
- **Blocks final acceptance:** no. **Track A:** L3.

### M-6 — `--verify-only` has no defined gate set

- **ID:** F-05K-M6. **Severity:** Medium design gap. **Owner decision required:** no.
- **Sections:** §8.1, §8.2, §12.
- **Evidence:** §8.1 defines `--verify-only` as "Validate artifacts, manifest and target gates
  without restoring". §12 says `--dry-run` and `--verify-only` "never write and print the same
  identity string", but the empty-target and activity gates need a connection.
- **Impact:** it is unclear whether `--verify-only` connects to the target. If it does, it opens
  a connection in a mode whose name implies no side effects; if it does not, "target gates"
  cannot all run.
- **Required resolution:** state which gates run without a connection and which are deferred,
  and say plainly whether `--verify-only` connects.
- **Blocks final acceptance:** no. **Track B:** B1.

### M-7 — The backup destination approval has no owner decision item

- **ID:** F-05K-M7. **Severity:** Medium design gap. **Owner decision required:** yes, and it
  needs a new item or an explicit attachment to item 1.
- **Sections:** §5.2, §5.12.1 L3 and L4 ("an owner-approved restricted destination"), §15.
- **Evidence:** levels L3 and L4 require "an owner-approved restricted destination". No §15 item
  asks the owner to approve a destination path, its protection requirement or its retention
  interaction.
- **Impact:** a required owner approval exists in the level rules but is absent from the
  decision register, so it cannot be recorded and cannot be tracked.
- **Required resolution:** add the destination approval to item 1 (as part of the encryption
  choice) or add a separate item. This review does not renumber the register.
- **Blocks final acceptance:** yes, as a register completeness defect. **Track A:** L3.

### L-1 — The Task 06 readiness report states the corrected L1 rule

- **ID:** F-05K-L1. **Severity:** Low documentation issue. **Owner decision required:** no.
- **Sections:** Task 06 report §1, §2, §3 row 3, §5.
- **Evidence:** the committed Task 06 report says "Even level L1, which needs no §15 item, is not
  authorized by the owner" and "The smallest coherent start is level L1, which the design says
  needs no §15 item". It also records HEAD `46b2919`, 2,623 lines and blob `c440cca4`, and says
  the Task 05H revision is uncommitted.
- **Impact:** every one of those statements is now stale. The L1 wording is exactly what Task
  05I corrected; the current design says L1 needs the item 19 authorization and no other item.
  The report is historical and may keep its conclusions, but a reader can take it as current.
- **Required resolution:** do not rewrite the report. Add a later note only if the owner asks;
  otherwise rely on §5.12.2 and the ledger. This review records the difference and repairs
  nothing.
- **Blocks final acceptance:** no.

### L-2 — Cross-reference defects

- **ID:** F-05K-L2. **Severity:** Low documentation issue.
- **Evidence:** (a) §13 says "Windows restore is refused until ACL verification is implemented
  (§5.8.7, §5.9.1, §15 items 12 and 18)"; §5.8.7 is credential-mode resolution and contains no
  ACL rule — §5.9.1 and §5.9.2 check 9 do. (b) §7.2 and §5.11 cite "§5.11.3", "§5.11.5",
  "§5.11.6", "§5.11.7" although §5.11 is a numbered list, not subsections, so those numbers are
  list items. (c) §7.5.3 refers to "stages 1–7" in §12 while the table has nine stages.
- **Impact:** a reader following a cross-reference can land on an unrelated rule.
- **Required resolution:** correct the §13 reference, and either promote the §5.11 list to
  subsections or cite "§5.11 item N". No behavioural change.
- **Blocks final acceptance:** no.

### L-3 — Duplicate gate statement returns two exit codes for one condition

- **ID:** F-05K-L3. **Severity:** Low documentation issue.
- **Evidence:** §5.9 gate 5 ("Empty-target verification … is a refusal") does not name the code;
  §8.2 gives exit 2 for a non-empty target and exit 3 for a foreign backend. §5.10.1 says "Any
  one is exit 2, before the restore starts" but its final bullet is "Another backend is connected
  to the target (§5.10.2)", which §5.9 gate 7 and §5.10.2 give as exit 3.
- **Impact:** one bullet assigns exit 2 to a condition that two other sections assign exit 3.
- **Required resolution:** change that bullet to name exit 3. No behavioural change, but the
  exit-code contract must stay exact.
- **Blocks final acceptance:** no.

### Informational limitations (deliberate; not defects)

- **I-1** Directory-rename atomicity on NTFS and POSIX is `NOT VERIFIED` (§7.5.2, §14). The
  design requires validation and does not substitute another mechanism.
- **I-2** Windows ACL creation/verification, Windows handle identity, and the no-console
  OpenSSL failure behaviour are `NOT VERIFIED` (§5.8.3, §5.8.10, §5.9.2, §5.9.5).
- **I-3** No real-target restore safety claim is made, and none can be made from the design
  (§5.10.2, FR-26).
- **I-4** `pg_dump` is not on `PATH` in the inspected environment; PostgreSQL 18.x is the only
  supported version, on the strength of Task 03 evidence (§5.6).
- **I-5** A hard process kill can leave a password file, a staging directory or plaintext behind
  (§5.8.3, §7.5.3, §14). Stated, mitigated, not eliminated.
- **I-6** The synthetic-data boundary is a policy label, not a data check (§14). An operator can
  point an L2 run at real data; only L3 and the owner's authorization stand against it.

---

## 7. Backup requirements review

| Requirement area | Verdict |
|---|---|
| Scope: full metadata schema and data | Clear. §5.5 includes users, sessions, employees and `schema_version`; excludes every file-based artifact and says a dump is not a complete recovery. |
| Exclusions and inclusions | Clear, with one documented gap: roles, grants and ownership are not in a single-database `pg_dump` (§5.5, §5.7, §15 item 11). |
| Version compatibility | Clear. PostgreSQL 18.x only; cross-major restore prohibited; server and client versions recorded; mismatch exit 7. |
| Roles, ownership and grants | Clear as a limitation. A dedicated administrative connection, never superuser without explicit approval; application role stays `NOSUPERUSER`. |
| Required metadata | Complete: versions, timestamp, schema version, sanitized identity, artifact list with size and SHA-256, format, encryption record (§5.6, §7.2, §7.3). |
| Retention 7 / 4 / 3 | Stated as policy with no automated pruning (§5.1). Consistency condition: retention depends on a manifest and a passing integrity check, and no lock mechanism is defined for "in use" (§5.1 last two bullets). |
| Manual CLI, no scheduling | Clear (§5.3). |
| Local storage, deferred offsite | Clear, and offsite is prohibited until encryption is accepted (§5.4). |
| Immutability and overwrite refusal | Clear and consistent across §5.11, §7.2, §7.5.2, §12. |
| Completeness and integrity verification | Clear: existence, SHA-256, archive listing, restore validation, application validation (§10). |
| Successful dump versus recoverable backup | Distinguished correctly: archive listing is not proof of restoration, and only levels 4–5 prove recoverability (§10). See M-3 for the scheduling consequence. |

Assumptions in this area that still need owner approval: retention counts and pruning scope
(item 7); scheduling responsibility (item 8); offsite requirement (item 9, blocked by item 1);
version range (item 10); role/grant export (item 11); immutability confirmation (item 14); the
approved destination (M-7); the publication mechanism (item 20).

---

## 8. Encryption and credential review

**Encryption.** Option A and Option B are both described in full, and neither is selected
(§5.2, §6, §15 item 1). Option A requires a mechanism, a dependency, key storage, access,
recovery, rotation, separation from artifacts and a verification procedure — all owner decisions
(item 2). Option B requires a written acceptance and permits only an owner-approved restricted
local destination. While neither is selected, the design assumes neither policy, writes no
manifest encryption record, does not write `encrypted: false` as a default, and authorizes no
real-data backup. This is correct and self-consistent. The unencrypted-local-artifact exposure
risk is stated accurately: anyone who can read the destination can read all metadata, and a copy
stays readable forever (§5.2).

**Credential handling.** The design separates the credential-bearing source, the sanitized
representation, the database password, and the handoff mechanism (§5.8.1). No secret enters
`argv` (FR-11, §5.8.9), the temporary password file carries the database password only and is
created exclusively with verified permissions or refused (§5.8.3, §5.8.4), cleanup runs in
`finally` and a failed removal is reported by path with exit 9 (§5.8.3). Mode M1 and M2 are
separated and M2 is explicitly not a passwordless guarantee (§5.8.7). The child environment is
built from an empty base with an explicit allowlist, and every `PG*` variable is removed
(§5.8.8, FR-22). Server-side certificate verification (`sslmode`, `sslrootcert`, `sslcrl`,
`sslcrldir`) remains supported (§5.8.10 item 9).

**SSL client keys.** No client key is accepted: `sslpassword` (present or empty), `sslkey`,
`sslcert`, or a default key file found while `sslkey` is unset is a refusal before any
subprocess (§5.8.10). The document states plainly what it cannot determine and rejects marker
inspection as an acceptance test. This is sound.

**Residual exposure.** Logs, errors and manifests are sanitized by rule (FR-9, §9, §8.3 step 9).
Process inspection is addressed by keeping the secret out of `argv` and the child environment.
Temporary files are the remaining exposure, and the design reports rather than hides it (I-5).
Windows ACL verification is the blocking consequence (H-4).

---

## 9. Artifact lifecycle and publication review

The three manifest states are defined with what may read each (§7.5.1). A staged manifest is
never evidence; a published manifest is evidence only with the artifact it lists; an abandoned
manifest is read by nothing. No field acts as a completion marker. Publication is one
directory-level rename with six preconditions (§7.5.2), the destination must not exist, the
volume must match, and the staging directory must contain exactly the listed files.

Four properties are separated honestly: atomic visibility is claimed as a design requirement;
durability is not claimed; cleanup is best effort; recovery from an ambiguous outcome is not
solved. An uncertain publication is exit 9, with both paths, no retry and no deletion (§7.5.2).
The nine-stage failure table in §7.5.3 assigns one exit code per stage and one artifact outcome,
and §7.5.4 gives restore a content-based test (manifest plus every listed artifact with matching
size and SHA-256).

Demonstrated-by-design properties: refusal of an existing destination; refusal of a staging
directory; refusal of an unaccounted entry; refusal of a cross-volume staging directory; no
publication after a verification failure; no overwrite path. Unverified properties: rename
atomicity, rename behaviour when the destination appears concurrently, durability, cleanup
success, and Windows handle identity. Two findings apply: M-2 (published artifact beside exit 9)
and M-4 (L2 publish-then-remove).

---

## 10. Restore safety review

The seven gates are cumulative and ordered (§5.9): positive identification, distinctness from
the three configured DSNs, allowlist membership, local-host scope, empty-target verification,
operator confirmation, exclusive-access precondition. There is no `--force`,
`--allow-non-empty`, `--skip-checks` or weakening environment variable (§5.9, §8.1).

`REVOKE CONNECT` and `pg_stat_activity` are correctly described as defence in depth and not as
proof of isolation: the database owner and superusers can still connect, and a session that
arrives after the check is not detected (§5.10.2). The five elements are tabulated with what each
does and does not establish, and element 5 (evidence that no other client can modify the target
during the restore) is the only safety property. The preferred design is an isolated disposable
loopback instance reachable only by the restore process. The empty-target definition is
enumerated and refuses "tables exist but are empty", template databases, extra extensions, large
objects and replication slots (§5.10.1).

Windows restore is refused while ACL and handle verification are `NOT VERIFIED` (§5.9.1,
§5.9.2 check 9, §5.9.5), and an administrative promise is explicitly not accepted. Real-target
restore stays **PRODUCTION USE NOT AUTHORIZED** until item 13 is approved and validated
(§5.10.2, §5.12, FR-26). This review confirms that prohibition and does not relax it.

Findings that apply: M-1 (undefined expected owner and protected directory), M-6 (`--verify-only`
gate set), L-3 (exit 2 versus exit 3 for a foreign backend).

---

## 11. Track A and Track B authorization review

**Track A (backup).** Five stages: A1a/L1 offline synthetic coding and unit tests; A1b/L2
controlled validation on a disposable synthetic database; A2/L3 real metadata; A3/L4
production-capable; A4/L4 production-ready. Every stage is `NOT AUTHORIZED`.

The A1a/L1 rule is now unambiguous (§5.12.1, §5.12.2, §15 item 19): it needs one recorded owner
authorization naming stage A1a and level L1, and no other §15 item and no encryption decision.
The document states what "no §15 item" means — no prerequisite beyond that authorization — and
states what L1 does not permit: any connection, any external subprocess, a password or target
file for a run that could reach a database, any retained artifact, and any claim that a mechanism
works. An A1a/L1 record unlocks nothing else. This is correct and consistent across §1, §5, §6,
§12, §15, §16, §17 and §18.

**Track B (restore).** Independent, stricter, and unauthorized at every stage. Every named
prerequisite stays a prerequisite (item 3, item 12, item 16, item 5, item 13, item 6, items 15
and 18, item 17). B3 is `PRODUCTION USE NOT AUTHORIZED`. Track A completion implies nothing for
Track B.

**Cross-track inference.** The design double-guards it: §5.12 states it in prose, §5.12.2 states
it for L1, §15 item 19 records each stage separately, and §16 opens with the same rule. This
review found no path by which one record covers another stage. The defects are in the
*completeness* of the prerequisite lists (H-2, H-3) and in how a level is enforced (H-1), not in
the separation itself.

---

## 12. Complete 20-item owner decision register

Every item is **UNRESOLVED — NOT RECORDED**. No ledger entry records any of them. The ledger's
Task 05J entry records only the Task 05J documentation correction and states that it approves no
encryption, retention, backup, restore or operational decision.

### Item 1 — Encryption: Option A or Option B

- **Design subject:** "Encryption: Option A (mandatory) or Option B (deferred with written
  acceptance)?" (§15 item 1; §5.2; §6).
- **Decision required:** select exactly one option. Silence is not a choice (§5.2).
- **Options:** A — every artifact encrypted before it leaves the protected location, with an
  approved mechanism, key management and a verification procedure. B — unencrypted artifacts
  permitted only at an owner-approved restricted local destination, after a written acceptance
  of the stated exposure.
- **Consequences:** A blocks implementation until a mechanism and dependency are approved and
  makes an encryption or verification failure a failed backup; it also requires a verification
  procedure that must exist. B allows a first working backup sooner but leaves metadata readable
  by anyone who can read the destination, keeps offsite storage prohibited, and needs a written
  risk acceptance on record (M-5).
- **Sections depending on it:** §5.2, §5.4, §5.12.1 (L3), §6, §7.2, §7.3, §7.4, §9, §12, §14,
  §16 step 1, §18, FR-15, FR-27.
- **Blocks:** Track A at L3 and above. Not L1 or L2. Track B only through the artifact record it
  reads.
- **Prerequisite for:** L3, L4. Not L1 or L2.
- **What the owner must decide explicitly:** one of the two options, in writing, and — if A —
  the mechanism, dependency, key handling and verification procedure (item 2).

### Item 2 — Encryption mechanism, dependency and verification procedure (Option A only)

- **Design subject:** the mechanism, its dependency, key storage, access, recovery, rotation,
  separation from artifacts, the verification procedure used by §7.4 step 4, and the manifest
  field set of §7.3.
- **Decision required:** approve each element, or state that Option A cannot be completed.
- **Options:** a library or an external tool; a passphrase or a key file; the verification method
  (for example a decrypt-and-compare test); the manifest fields as proposed or changed.
- **Consequences:** without an approved verification procedure, no Option A backup can ever be
  reported successful, because `encryption_verified: true` cannot be produced. With one, the
  sequence of §7.4 becomes executable.
- **Sections:** §5.2, §7.3, §7.4, §12, §15, §16 step 1.
- **Blocks:** Track A at L3 under Option A. Track B only through the artifact record.
- **Prerequisite for:** L3 under Option A.
- **What the owner must decide explicitly:** the mechanism, its dependency, the key-handling
  rules and the verification procedure. If the owner cannot approve a procedure, the owner must
  say so, because that makes Option A incomplete.

### Item 3 — Allowlist mechanism, format and location

- **Design subject:** approve the owner-controlled disposable-target allowlist as the
  authorization gate, with its file format and location.
- **Decision required:** approve or reject the gate and its format and location.
- **Options:** plain text or JSON of normalized `dbname@host:port` entries, outside the project
  tree in an administrator-controlled directory; or another mechanism the owner names.
- **Consequences:** without it, restore has no positive target authorization beyond "not the
  configured DSNs", and the design's own gate 3 cannot run. With it, the owner accepts the
  maintenance obligation the file implies.
- **Sections:** §5.9 gate 3, §5.9.1, §5.9.2, §8.1, §8.2, §12.
- **Blocks:** Track B at every stage. Not Track A.
- **Prerequisite for:** B1 and above.
- **What the owner must decide explicitly:** that this gate exists, and its format and location.

### Item 4 — Target source name

- **Design subject:** approve `ATTENDANCE_RESTORE_TARGET_DATABASE_URL`, or choose a target file
  only.
- **Decision required:** approve the variable name, the file alternative, or both.
- **Options:** environment variable; `--target-file`; both with the "both set and disagree is a
  refusal" rule.
- **Consequences:** the tool's configuration surface is fixed by this choice, and `.env.example`
  may document the name only after approval. Item 4 is missing from the Track B prerequisite
  list (H-3), so the dependency is currently untracked.
- **Sections:** §5.8.9 item 2, §8.1, §8.2, §8.3 step 1, §13.
- **Blocks:** Track B at every stage. Not Track A.
- **Prerequisite for:** B1 and above.
- **What the owner must decide explicitly:** the exact name or the file-only choice.

### Item 5 — Credential mechanism

- **Design subject:** approve the temporary libpq password file, or name an approved
  alternative.
- **Decision required:** approve a mechanism that satisfies FR-9 and FR-11.
- **Options:** the temporary `PGPASSFILE` file of §5.8.3; an operator-owned pre-provisioned
  `.pgpass`; a Windows credential-store entry; another approved mechanism.
- **Consequences:** the chosen mechanism decides whether a run can proceed on Windows at all,
  because the ACL verification of §5.8.3 is `NOT VERIFIED` (H-4). It also decides the refusal
  set for `passfile=` and `service=`.
- **Sections:** §5.8.1–§5.8.5, §5.8.7, §7.2, §8.2, §8.3, §12, §16 step 13.
- **Blocks:** Track A at L2 and above; Track B at every stage.
- **Prerequisite for:** L2, L3, L4; B1 and above.
- **What the owner must decide explicitly:** the mechanism, and for the password file also its
  protection requirement on Windows.

### Item 6 — Empty-target-only policy

- **Design subject:** confirm that no non-empty restore is permitted in any phase.
- **Decision required:** confirm or reject the absolute rule.
- **Options:** confirm (no override, no force flag, no phase exception); reject, which would
  require a new design for a non-empty restore.
- **Consequences:** confirming keeps restore limited to freshly provisioned empty targets and
  keeps every restoration into a used database impossible. Rejecting would reopen the whole
  restore safety design.
- **Sections:** §5.9 gate 5, §5.10.1, §5.10.3, §8.2, §12, FR-7, FR-18.
- **Blocks:** Track B. Not Track A.
- **Prerequisite for:** B1 and above.
- **What the owner must decide explicitly:** whether the rule is absolute.

### Item 7 — Retention counts and pruning

- **Design subject:** retention counts and whether automated pruning is in scope.
- **Decision required:** confirm 7 daily / 4 weekly / 3 monthly and confirm that pruning is out
  of scope initially.
- **Options:** confirm; change the counts; put pruning in the initial scope.
- **Consequences:** pruning in scope needs an implementation of deletion, a lock or in-use
  marker, and a failure policy, none of which the design specifies. Confirming keeps retention
  documentary only.
- **Sections:** §5.1, §5.12.1 (L4), §6, §15, §16 step 4.
- **Blocks:** Track A at L4 for a production-capable claim. Not L1–L3.
- **Prerequisite for:** L4. Not L1–L3.
- **What the owner must decide explicitly:** the counts and the pruning scope.

### Item 8 — Scheduling responsibility

- **Design subject:** manual versus OS-level scheduling.
- **Decision required:** confirm manual CLI only for the initial version.
- **Options:** manual only; named OS scheduling with the operator's own credentials.
- **Consequences:** OS scheduling would require a credential source that survives unattended
  runs and would interact with the password-file lifetime and the retention tooling. Manual only
  keeps the credential exposure bounded to one run.
- **Sections:** §5.3, §5.12.1 (L4), §6.
- **Blocks:** Track A at L4. Not L1–L3.
- **Prerequisite for:** L4.
- **What the owner must decide explicitly:** whether any automated schedule exists in scope.

### Item 9 — Offsite storage requirement

- **Design subject:** whether offsite storage is required, and when.
- **Decision required:** confirm that offsite is prohibited until encryption is implemented and
  accepted (Option A), or record an explicit risk acceptance.
- **Options:** prohibit until Option A; accept the risk and permit a named destination;
  defer entirely.
- **Consequences:** offsite with unencrypted artifacts widens the exposure from one host to every
  location the copy reaches. Deferring keeps the documented single-host disaster-recovery
  limitation.
- **Sections:** §5.4, §5.2, §6, §14.
- **Blocks:** Track A at L4 only. It is blocked by item 1.
- **Prerequisite for:** L4.
- **What the owner must decide explicitly:** whether offsite is in scope and under what
  protection.

### Item 10 — Supported PostgreSQL version range

- **Design subject:** the supported server version range.
- **Decision required:** confirm PostgreSQL 18.x only, with cross-major restore prohibited.
- **Options:** 18.x only; add a specific additional major version with validation evidence.
- **Consequences:** widening the range needs validation evidence for the added version; keeping
  18.x only means a server upgrade requires a new decision.
- **Sections:** §5.6, §5.7, §6, §11 (exit 7), §14.
- **Blocks:** Track A at L3 and above for a claim of supported operation; Track B from B1 for the
  version gate.
- **Prerequisite for:** L3, L4; B1.
- **What the owner must decide explicitly:** the range, and the evidence that would justify
  widening it.

### Item 11 — Role and grant export

- **Design subject:** whether role/grant export is required in the initial version.
- **Decision required:** confirm that roles, grants and ownership are a separate documented
  procedure, or require a tool.
- **Options:** separate procedure only; add a roles-only export; add a full cluster export.
- **Consequences:** restoring into a fresh cluster without roles leaves objects owned by a
  missing role. A separate procedure is a manual operational risk; a tool is new scope.
- **Sections:** §5.5, §5.7, §6, §14.
- **Blocks:** Track A at L3 for a complete-recovery claim; Track B at B3 for a fresh-cluster
  restore.
- **Prerequisite for:** L3, L4; B3.
- **What the owner must decide explicitly:** whether the manual procedure is acceptable.

### Item 12 — Allowlist administration mechanism

- **Design subject:** the owner-only administrative change process, the file location outside the
  project tree, and how Windows protection is confirmed.
- **Decision required:** approve the process and the location, and decide what happens while
  Windows ACL verification is unavailable.
- **Options:** approve §5.9.4 with Windows restore refused; approve a Windows ACL mechanism after
  a test; approve a location inside the project tree with an explicit risk statement.
- **Consequences:** approving with the Windows refusal keeps restore unavailable on the only
  validated platform. Approving a location the runtime account can write would remove the
  separation the checks rely on.
- **Sections:** §5.9.1, §5.9.2 check 9, §5.9.4, §5.9.5, §9, §14.
- **Blocks:** Track B at every stage.
- **Prerequisite for:** B1 and above.
- **What the owner must decide explicitly:** the account model, the location, and the Windows
  answer.

### Item 13 — Restore isolation approach

- **Design subject:** approve an isolated disposable instance plus the controlled test that
  validates it, or record that no real-target restore is approved.
- **Decision required:** choose the isolation approach and its validation, or record the
  prohibition explicitly.
- **Options:** isolated disposable loopback instance reachable only by the restore process
  (preferred); another approach with evidence; no real-target restore at all.
- **Consequences:** without it, no real-target restore safety claim is permitted, and B3 stays
  `PRODUCTION USE NOT AUTHORIZED`. The documented `REVOKE CONNECT` and activity check are not a
  substitute.
- **Sections:** §5.10.2, §5.12 Track B, §9, §14, §16 step 8, FR-26.
- **Blocks:** Track B from B2 for a real target; B3 entirely.
- **Prerequisite for:** B2, B3.
- **What the owner must decide explicitly:** the approach, the test that validates it, or the
  prohibition.

### Item 14 — Backup overwrite in a future phase

- **Design subject:** confirm that completed artifacts stay immutable, and that any overwrite or
  pruning capability is a separate authorized change.
- **Decision required:** confirm immutability.
- **Options:** confirm; authorize a future overwrite capability (not designed here).
- **Consequences:** confirming means a mistaken destination wastes a run. The confirmation is
  currently missing from every stage prerequisite list (H-2).
- **Sections:** §5.11, §5.11 item 8, §6, §14.
- **Blocks:** Track A at L2 and above, because a published artifact is immutable by rule.
- **Prerequisite for:** L2, L3, L4.
- **What the owner must decide explicitly:** whether immutability is final.

### Item 15 — SSL private-key password

- **Design subject:** approve the refusal of every `sslpassword` configuration, or approve a
  mechanism, or confirm that no deployment uses an encrypted client key.
- **Decision required:** one of those three.
- **Options:** refusal (current proposal); a mechanism such as a credential-store entry with key
  handling and tests; confirmation that no such deployment exists.
- **Consequences:** refusal blocks restore for any deployment with an encrypted client key.
- **Sections:** §5.8.6, §8.3 step 4, §12, §14.
- **Blocks:** Track A at L1 for a real subprocess (L2) and Track B at every stage that connects.
- **Prerequisite for:** L2, L3, L4; B1 and above.
- **What the owner must decide explicitly:** the policy for `sslpassword`.

### Item 16 — Allowlist administrative identity

- **Design subject:** name the administrative account that may edit the allowlist, the runtime
  account, and how the separation is enforced on the actual platform.
- **Decision required:** name both accounts and the enforcement mechanism.
- **Options:** a dedicated administrator plus a runtime service account with a verified ACL; a
  POSIX owner/group model; the current Windows refusal.
- **Consequences:** the checks in §5.9.2 compare against an identity the design never defines
  (M-1). Naming the accounts makes those checks implementable.
- **Sections:** §5.9.1, §5.9.2 check 9, §5.9.4, §9.
- **Blocks:** Track B at every stage.
- **Prerequisite for:** B1 and above.
- **What the owner must decide explicitly:** the two identities and the enforcement mechanism.

### Item 17 — Child-environment allowlist

- **Design subject:** approve the exact variable set of §5.8.8 after it is proven sufficient on
  the validated host, or name accepted additions.
- **Decision required:** approve the set, after the host test.
- **Options:** the set as written (`PATH`, `SYSTEMROOT`, `WINDIR`, `PGPASSFILE`, `PGAPPNAME`);
  the set plus named additions.
- **Consequences:** the test to prove sufficiency needs a subprocess run, which itself needs this
  approval. The owner can approve the set as a hypothesis and require confirmation in the L2 run.
- **Sections:** §5.8.8, §12, §14, §16 step 13.
- **Blocks:** Track A at L2 and above; Track B at every stage that connects.
- **Prerequisite for:** L2, L3, L4; B1 and above.
- **What the owner must decide explicitly:** the set, and whether the host test is a condition of
  the approval or part of it.

### Item 18 — SSL client keys

- **Design subject:** approve the refusal of every client key, or approve a mechanism with a
  preflight check that positively establishes the key cannot ask for a passphrase, or confirm
  that no deployment uses a client certificate.
- **Decision required:** one of those three.
- **Options:** refusal (current proposal); a tested preflight check or agent mechanism; a
  confirmation of no client certificates.
- **Consequences:** refusal blocks any deployment that uses mutual TLS. The design explicitly
  rules out accepting a key because no encryption marker was found.
- **Sections:** §5.8.10, §8.2, §9, §12, §14, §16 step 15.
- **Blocks:** Track A at L2 and above; Track B at every stage that connects.
- **Prerequisite for:** L2, L3, L4; B1 and above.
- **What the owner must decide explicitly:** the client-key policy.

### Item 19 — Implementation authorization per track, per stage and per level

- **Design subject:** record which Track A stage and which Track B stage, if any, are authorized,
  as separate entries.
- **Decision required:** record each stage separately, or record none.
- **Options:** authorize nothing (current state); authorize A1a/L1 only; authorize a named set of
  stages, each with its own prerequisites met.
- **Consequences:** A1a/L1 needs this entry and no other item; every later stage needs its own
  entry plus its prerequisites. A record for one stage covers only that stage.
- **Sections:** §5.12, §5.12.1, §5.12.2, §15 item 19, §16 step 1, §18.
- **Blocks:** every stage of both tracks. Nothing can start without its own entry.
- **Prerequisite for:** L1, L2, L3, L4; B1, B2, B3.
- **What the owner must decide explicitly:** for each stage, authorized or not; the current
  answer is `not recorded` for all eight entries (A1a/L1, A1b/L2, A2/L3, A3/L4, A4/L4, B1/L1,
  B2/L2, B3/L3–L4).
- **Note:** the level-enforcement gap (H-1) means the *record* exists in the ledger but the tool
  has no defined way to read it. The owner should know this before authorizing A1a.

### Item 20 — Backup publication mechanism

- **Design subject:** approve one directory-level rename as the only publication step with the
  preconditions of §7.5.2, and approve the validation that must show the platform behaviour. Also
  confirm whether a post-publication verification step is required, and that the destination must
  not exist rather than be empty.
- **Decision required:** approve the mechanism, the validation, and the post-publication check.
- **Options:** approve as written; require a different mechanism (not proposed here); require or
  forbid the post-publication verification.
- **Consequences:** if the platform validation fails, no publication mechanism is selected and
  the whole backup path stops at the last step. The mechanism is currently absent from the Track
  A prerequisite lists (H-2).
- **Sections:** §5.11, §7.4 step 7, §7.5.2, §7.5.3, §14, §16 step 3.
- **Blocks:** Track A at L2 and above, because publication is how a backup becomes evidence;
  Track B indirectly, because restore needs a published backup.
- **Prerequisite for:** L2, L3, L4.
- **What the owner must decide explicitly:** the mechanism, its validation, and the
  post-publication check.

---

## 13. Dependency matrix

Legend: **P** = prerequisite; **–** = not required; **?** = required by the text but missing
from the stage prerequisite list (finding).

| §15 item | L1 / A1a | L2 / A1b | L3 / A2 | L4 / A3–A4 | B1 | B2 | B3 |
|---|---|---|---|---|---|---|---|
| 1 Encryption option | – | – | P | P | – | – | – |
| 2 Mechanism and verification (Option A) | – | – | P | P | – | – | – |
| 3 Allowlist mechanism | – | – | – | – | P | P | P |
| 4 Target source name | – | – | – | – | **?** | ? | ? |
| 5 Credential mechanism | – | P | P | P | P | P | P |
| 6 Empty-target-only | – | – | – | – | P | P | P |
| 7 Retention / pruning | – | – | – | P | – | – | – |
| 8 Scheduling | – | – | – | P | – | – | – |
| 9 Offsite (blocked by 1) | – | – | – | P | – | – | – |
| 10 Version range | – | – | P | P | P | P | P |
| 11 Role/grant export | – | – | P | P | – | – | P |
| 12 Allowlist administration | – | – | – | – | P | P | P |
| 13 Restore isolation | – | – | – | – | – | P | P |
| 14 Immutability confirmation | – | **?** | ? | ? | – | – | – |
| 15 SSL private-key password | – | P | P | P | P | P | P |
| 16 Allowlist identity | – | – | – | – | P | P | P |
| 17 Child environment | – | P | P | P | P | P | P |
| 18 SSL client keys | – | P | P | P | P | P | P |
| 19 Stage authorization | P | P | P | P | P | P | P |
| 20 Publication mechanism | – | **?** | ? | ? | – | – | – |

Reading the matrix: items 5, 10, 15, 17, 18 and 19 gate the first database-touching work. Items 1
and 2 gate real data. Items 7–9 gate a production-capable claim. Track B additionally needs items
3, 6, 12, 13 and 16, and — as a defect — item 4.

Two dependencies deserve emphasis:

- **Item 19 gates everything, including L1.** No stage may start without its own record. The
  ledger currently records none.
- **Item 20 is a hard prerequisite of publishing any backup.** A backup that cannot be published
  is not a backup under §7.5.1, so no Track A stage above L1 can complete without it.

---

## 14. Documentation consistency review

| Document | Consistent? | Detail |
|---|---|---|
| Task 05 design, §1 to §18 | Mostly | The 20 findings above. No contradiction on encryption, credentials, immutability, isolation or authorization separation. |
| Task 04 assessment | Yes, as history | Its "NEEDS CLARIFICATION" recommendation is superseded by the design's "NEEDS OWNER DECISIONS". Its ten gaps are mapped in §2 of the design, and its hash in §2 matches the file. |
| Task 06 readiness report | **No, as a current statement** | Stale HEAD, line count and blob; states "L1 … needs no §15 item", which §5.12.2 corrects (L-1). Its nine gate failures remain valid, and all nine are still open. |
| Owner acceptance ledger | Yes | No Task 04, Task 05 or R-07 entry; Task 05J accepted alone, with the Task 05 design explicitly not accepted. The ledger's Task 05J metadata matches the working tree. |
| `docs/CONFIGURATION_AND_LIMITATIONS.md` | Yes, as an unvalidated state | Production backup/restore is still listed as `NOT VERIFIED`; the design's §13 plans the update and makes none. |
| `docs/OPERATIONS_RUNBOOK.md` | Yes, as an unvalidated state | §8 states the repository ships no backup command and documents only the file-level procedure; §13 of the design plans the update. |
| Git state | Yes | Design revision 05I committed; 05J edits uncommitted; ledger 05J entry uncommitted; Task 06 report committed. |

No claim of verification exists where none occurred: every unproven property is marked
`NOT VERIFIED`, `NOT IMPLEMENTED` or `NOT TESTED`, and this review found no exception.

---

## 15. Recommended order for resolving owner decisions

The order minimises wasted work and lets a small first step happen safely.

1. **Item 19, for A1a/L1 only.** Record whether stage A1a at level L1 is authorized. This is the
   only decision that can unlock any work today, and it unlocks offline code and unit tests only.
   Decide H-1 first (or record explicitly that level enforcement is a process control) so the
   record and the tool agree.
2. **Item 14 and item 20.** Confirm immutability and the publication boundary, because every
   working backup depends on both. Resolve the H-2 omission at the same time.
3. **Items 1 and 2 together, or item 1 alone for Option B.** This is the largest decision. If
   Option A, item 2 must follow in the same decision, because the verification procedure is part
   of the deliverable. If Option B, name the record for the written acceptance (M-5) and the
   approved destination (M-7).
4. **Item 5 and item 17, with the Windows ACL question (H-4).** A backup cannot run on Windows
   until both are settled, so treat them as one decision round.
5. **Item 4, then items 3, 6, 12, 13 and 16** if restore work is ever to be considered. Item 4 is
   cheap and should be recorded early because it is missing from the current prerequisite list.
6. **Items 7, 8, 9, 10 and 11** before any production-capable claim.
7. **Items 15 and 18** with item 5, because they form the credential policy as a whole.

Before final design acceptance, one documentation-only correction task should resolve H-1,
H-2, H-3, H-4, M-1 to M-7 and L-1 to L-3. That task must not create any approval.

---

## 16. Acceptance criteria for final Task 05 design approval

The design can be accepted only when all of the following are true. This report does not accept
it, and this list does not grant any of them.

1. Every finding H-1 to H-4 is resolved by an explicit design statement, not by omission.
2. Every finding M-1 to M-7 is resolved, either by a design statement or by a recorded owner
   decision.
3. Every finding L-1 to L-3 is corrected or explicitly accepted as a known documentation
   difference.
4. The stage prerequisite tables in §5.12, the §15 introduction and the §16 step lists name the
   same items for the same stage.
5. The exit-code contract in §11 assigns one code to each refusal condition, with no condition
   carrying two codes.
6. Every required owner approval — including the backup destination and the Option B written
   acceptance — has a numbered §15 item or an explicit attachment to one.
7. Every decision the owner records is recorded in `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` with
   the date, the scope and what it does not authorize.
8. The design's status lines, §18 and the recommendation all state the same authorization
   position after the decisions are recorded.
9. No finding in this report is closed by the acceptance; R-07 stays OPEN until a validated tool
   exists and the owner accepts the evidence.
10. The acceptance entry states explicitly that accepting the design authorizes no implementation
    stage, and that each stage still needs its own §15 item 19 record.

---

## 17. Activities still prohibited

Until the owner records otherwise, all of the following remain prohibited. This review did none
of them and authorizes none of them.

1. Writing `tools/db_backup.py` or `tools/db_restore.py`.
2. Any PostgreSQL connection, any `pg_dump`, `pg_restore`, `psql` or migration run.
3. Creating any backup or restore artifact, staging directory, password file or target file.
4. Creating or editing the disposable-target allowlist.
5. Selecting or implementing an encryption mechanism.
6. Any real-data backup, and any backup of the application metadata database.
7. Any restore, on any target, including a disposable one.
8. Any scheduled or unattended backup.
9. Any offsite, removable-media, network-share or cloud copy.
10. Any production-capable or production-ready representation of either tool.
11. Any claim that a mechanism, a platform behaviour or a control is verified.
12. Starting Task 06 or any implementation stage of either track.
13. Treating this report, or the design, as acceptance, approval or authorization.
14. Closing R-07.
15. Recording an owner decision in the ledger without the owner's explicit instruction.

---

## 18. Final recommendation

**READY FOR OWNER DECISIONS — NOT YET READY FOR FINAL DESIGN ACCEPTANCE.**

The design is internally coherent on its safety-critical positions and contains no Critical
defect. The twenty owner decisions are well formed, each with stated options, consequences and
dependencies, and none requires another decision to be understood. The owner can start recording
decisions now, beginning with item 19 for A1a/L1 and item 14 and item 20 for any working backup.

The design is not ready for final acceptance because four High and seven Medium issues remain,
and each is a documentation or dependency defect that a single correction task can fix without
changing any policy. None of them requires a new owner policy decision except M-7 (the missing
destination approval) and part of H-1 (whether level enforcement is a process control or a tool
input).

**Exact next action required from the owner:** review this report, then record in
`docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` whether stage A1a at level L1 is authorized under §15
item 19 — the one decision that can unlock any work — and separately decide whether to authorize
one documentation-only correction task for findings H-1 to H-4, M-1 to M-7 and L-1 to L-3 before
final design acceptance.

R-07 remains **OPEN**. No track, stage or level is authorized. Task 06 remains **NOT
AUTHORIZED**. Task 05 is not accepted. Production readiness remains **NOT VERIFIED**. Release
packaging readiness remains **FAIL**. P8.5 remains pending formal owner acceptance.

---

## Verification of this report

- Files created: this report only.
- Files changed: none. The design document and the ledger were read, not written.
- Commands that could change state: none. No Git command that stages, commits, pushes, resets,
  checks out, stashes, cleans, rebases or amends was run.
- Database contact: none. No backup or restore artifact was created.
- Markdown checks: heading order, table shape and identifier continuity were checked by reading
  the report; no tool that requires installation was used.
