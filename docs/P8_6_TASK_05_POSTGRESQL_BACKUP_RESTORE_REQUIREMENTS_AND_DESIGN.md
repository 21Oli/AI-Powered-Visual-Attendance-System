# P8.6 Task 05 — PostgreSQL Backup and Restore Requirements and Design

**Status:** DESIGN — the stage A1a / level L1 foundation of `tools/db_backup.py` is implemented for offline synthetic-only use (Task 06A) and **technically verified with documented findings (Task 06A-F), owner acceptance pending (Task 06A-G, 2026-12-11)**; no backup operation, restore or later stage is implemented
**Task:** P8.6 Task 05 (revised by Task 05A) — PostgreSQL Backup and Restore Requirements and Design
**Finding under design:** R-07 (Medium) — No PostgreSQL dump/restore tooling
**Date of design:** 2026-12-08
**Revision:** 2026-12-11 (Task 06A-G — correction of the status record: the Task 06A-F ledger entry claimed owner acceptance before the owner had confirmed it, so the current status is A1a/L1 implemented and technically verified with documented findings and **owner acceptance PENDING**; the earlier A1a/L1 authorization and the approved Option A process control stay in force, every later Track A stage and every Track B stage stays NOT AUTHORIZED, R-07 stays OPEN and encryption Option A/B stays unresolved; technical verification is not acceptance, not backup-operation authorization and not production readiness)
**Previous revisions:** 2026-12-10 (historical record, corrected in Task 06A-G: Task 06A-F stated that the owner **accepted** the stage A1a / level L1 offline backup CLI foundation with its documented findings, recorded in `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md`, and that A1a/L1 was the only authorized and accepted stage while every later Track A stage and every Track B stage stayed unauthorized, R-07 stayed OPEN and encryption Option A/B stayed unresolved; that acceptance wording does not establish owner acceptance and the acceptance remains pending); 2026-12-10 (Task 06A — the owner authorization for stage A1a at level L1 is recorded in §5.12.2, §5.12.3 and §15 item 19, and the L1 foundation is implemented in `tools/db_backup.py` with offline synthetic tests; every other stage and level stays unauthorized); 2026-12-10 (Task 05O — Track B prerequisite correction: the supported PostgreSQL version range (item 10) is a prerequisite of every Track B stage for the version gate of §8.2, and the role and grant export decision (item 11) is a prerequisite of stage B3 only; Track A is unchanged and no decision is recorded; see §17); 2026-12-10 (Task 05N — prerequisite-scope correction: level L3 is stated as inheriting every L2 prerequisite, items 10 and 11 are stated as level L4 prerequisites, items 15 and 18 as Track B prerequisites only, and item 14 as the retention-time immutability confirmation that leaves §5.11 immutability in force for an L2 artifact; no decision is recorded); 2026-12-10 (Task 05M — consistency corrections to Task 05L: the authorization is stated as a **proposed** process control outside the tools, pending §15 item 19 (§5.12.3); item 14 is stated as an A2 prerequisite at L3 and above only; §15 item 19 lets the owner record that no stage or level is authorized); 2026-12-10 (Task 05L — consolidated design-review corrections: the stage prerequisite lists name §15 items 4, 14 and 20, the Windows ACL refusal is stated for backup as well as restore, and three cross-references and one exit-code bullet are corrected; no decision is recorded); 2026-12-09 (Task 05I — level L1 needs the explicit owner authorization of §15 item 19 and no other item; the L1 status stays `NOT AUTHORIZED`); 2026-12-09 (Task 05G — four authorization levels that separate synthetic-only work from real-data backup, fixed Option A backup sequence, current-revision wording); 2026-12-09 (Task 05F — conditional encryption behavior and manifest encryption record); 2026-12-09 (Task 05E — fail-closed SSL client-key policy, separate backup/restore authorization tracks and restore-isolation safety wording); 2026-12-09 (Task 05D — encrypted SSL client-key handling and allowlist read-integrity alignment); 2026-12-09 (Task 05C — SSL credential separation, credential-mode resolution, child-process environment and allowlist ownership/TOCTOU corrections); 2026-12-09 (Task 05B — credential resolution, allowlist integrity, restore isolation and backup-immutability corrections); 2026-12-09 (Task 05A — security and consistency corrections)
**Document path:** `docs/P8_6_TASK_05_POSTGRESQL_BACKUP_RESTORE_REQUIREMENTS_AND_DESIGN.md`

This document is a requirements and technical design. The design itself implements nothing; Task
06A implements only the stage A1a / level L1 foundation of `tools/db_backup.py` (§5.12.2), which
opens no connection, starts no subprocess and writes no artifact. `tools/db_restore.py` does not
exist. No database is touched and R-07 stays OPEN. Every policy below is a **proposal** for owner
review unless stated otherwise; no policy in this document is approved.

---

## 1. Executive summary

R-07 is confirmed and open. The repository has no PostgreSQL dump or restore tooling; the only
backup/recovery capability is a file-level byte-for-byte copy of durable artifacts validated in
P8.3 (16/16 checks, synthetic data). The metadata database (users, sessions, employees) is
explicitly `NOT VERIFIED` for dump/restore in the operations runbook and configuration
documentation.

Task 05 resolves the policy questions raised by Task 04 and proposes a concrete, minimal,
implementation-ready design for two operator CLIs (`tools/db_backup.py`, `tools/db_restore.py`)
that follow the repository's existing patterns (lazy imports, sanitized output, target
discipline, exit-code contracts, opt-in integration tests). Task 05A corrects four review
findings: a credential-handling contradiction, a non-empty restore override, target safety
that relied only on "not the application/test DSN", and an ambiguously stated encryption
policy. Task 05B corrects four further review findings: the credential source was conflated
with the masked DSN that must never carry the secret, the allowlist had no ownership or
integrity rule, the empty-target check had no definition and no isolation from concurrent
clients, and the backup destination rules contradicted each other about overwriting. Task 05C
corrects five further review findings: the database password and the SSL private-key password
were treated as one secret, an absent password was not distinguished from a declared
passwordless connection, the child-process environment was not specified, the allowlist
ownership model relied on a plain file outside the project, and the allowlist read was not
protected against time-of-check/time-of-use change. Task 05D corrects two further review
findings: an encrypted SSL client key could still demand a passphrase when `sslpassword` is
absent or blank, and the allowlist read-integrity wording in §5.9.2 check 10 described a
different sequence from the one in §5.9.5. Task 05E corrects three further review findings: the
client-key rule still accepted a key whose header showed no encryption marker, which is not
evidence of an unencrypted key; the document blocked all implementation in §15 while §18
allowed synthetic-data backup work, without saying which decision unlocked which; and §5.10.2
described a real-target restore as safe under an operational precondition while §18 forbade
that description. Task 05F corrects one further inconsistency: §7.2 described an unencrypted
artifact and a fixed `encrypted: false` manifest value as the initial-version behaviour, which
preselected Option B even though §5.2 states that neither option is selected. §7.2 and §7.3 now
follow whichever policy the owner selects and assume neither. Task 05G corrects three further
review findings: §5.2 allowed separately authorized synthetic-data development while Track A
stage A1 required the encryption decision; the order of archive validation, encryption, hashing
and promotion in §7.2 was not fixed, and `encryption_verified` was conditional although a
successful Option A backup needs verified encryption; and §18 still described the document as
consistent after Task 05E. §5.12.1 now defines four authorization levels, §7.4 fixes the ordered
Option A sequence, and the current-revision statements name Task 05G. Task 05H corrects three
further review findings: §7.4 wrote and re-checked the manifest before plaintext cleanup and
promotion while §7.2, §5.11.7 and §9 said a failure never writes a manifest; "promote the
artifact and the manifest atomically" named no atomicity boundary; and level L1 still required
the credential and child-environment decisions although an offline stage starts no subprocess and
handles no secret. §7.5 now defines the staged, published and abandoned manifest states, the
failure behaviour of all nine sequence stages and one directory-level publication operation with
its preconditions and limits; §5.12.2 states that L1 needs only the owner authorization of §15
item 19, and the current-revision statements name Task 05H. Task 05I corrects one further review
finding: §5.12.2, the Track A table, §6, §15 and §18 said that L1 needs "no §15 item", which read
as if stage A1a were authorized by itself. L1 now needs the explicit owner authorization recorded
under §15 item 19 and no other item, its status stays `NOT AUTHORIZED`, and no level, stage or
encryption decision is granted. Task 05L applies the findings of the Task 05K review as
documentation corrections: it proposes the owner authorization as a process control outside the
tools, pending §15 item 19 (§5.12.3), completes the stage prerequisite lists for items 4, 14 and 20, states the
Windows ACL refusal for backup as well as restore, defines the artifact that sits beside exit 9,
names the record of an Option B written acceptance, defines the `--verify-only` gate set,
attaches the destination approval to item 1, and corrects three cross-references and one
exit-code bullet. It records no owner decision and changes no authorization status. Task 05M
corrects four consistency defects left by Task 05L: the process-control model is marked as a
proposal and not as a settled rule (§5.12.3), item 14 is stated as an A2 (L3 and above)
prerequisite only (§5.12, §15), §15 item 19 states that the owner may record that no stage or
level is authorized, and the disposition counts and severity labels of the Task 05L report are
corrected. Task 05M records no decision either.

**Recommendation: NEEDS OWNER DECISIONS.** The only authorized work is Track A stage A1a at level
L1, which the owner authorized under §15 item 19 on 2026-12-10. Its implementation is technically
verified with the documented findings (Task 06A-F), and **owner acceptance is pending**
(Task 06A-G). No other level, stage or Track B stage is authorized
(§5.12.1), and technical verification is not an acceptance and does not authorize a backup
operation. The design is
implementation-ready only per track, once the owner confirms the policy defaults in §6 and
resolves the items in §15 that the track names.

---

## 2. Task 04 assessment traceability

All ten gaps from Task 04 are carried forward and mapped to this design:

| Task 04 gap | Description | Addressed in |
|---|---|---|
| G1 | No PostgreSQL dump tool | §7.2, §16 step 3 |
| G2 | No PostgreSQL restore tool | §8, §16 step 4 |
| G3 | No dump artifact validation | §7.2 (verification step), §10 level 3 |
| G4 | No isolated restore verification | §10 levels 4–5, §12 |
| G5 | No failure handling or exit codes | §11 |
| G6 | No credential-safe invocation pattern | §5.8, §7.2, §8.3, §9 |
| G7 | No scope definition | §5.5 |
| G8 | No retention/scheduling/offsite guidance | §5.1, §5.3, §5.4 |
| G9 | No post-restore verification procedure | §10 |
| G10 | Database backup not integrated into checklist | §13 |

Task 04 report: `docs/P8_6_TASK_04_POSTGRESQL_BACKUP_RESTORE_ASSESSMENT_REPORT.md`
(SHA-256 `ba250163dd97720892733af5a17ceda9fd5f167217e681489abe2d133797e085`).

---

## 3. Existing architecture and constraints

- **Database:** PostgreSQL (application DSN `ATTENDANCE_DATABASE_URL`; dedicated test DSN
  `ATTENDANCE_TEST_DATABASE_URL`; test-only teardown DSN `ATTENDANCE_TIER2_CLEANUP_DATABASE_URL`).
  No defaults; required. DSNs are parsed by `src/db.parse_dsn` (credentials masked).
- **Target discipline:** `src/db_target.normalized_target_identity` collapses local host
  aliases and compares `(dbname, host, port)`; `tools/run_migrations.py` refuses the test DSN
  and fails closed on ambiguous identity. This pattern must be reused by any restore tool.
- **Existing CLI convention:** `tools/run_migrations.py` takes **no DSN argument**. It reads
  `ATTENDANCE_DATABASE_URL` only, refuses a target that matches the test DSN, and prints only
  dbname/host/port. The restore design follows this convention rather than accepting a DSN in
  `argv` (§8.1).
- **Migrations:** forward-only (`tools/run_migrations.py` status/apply); epilog states
  operational rollback is restore from a verified backup. The migration ledger table
  `schema_version` records applied versions.
- **Data scope:** PostgreSQL holds identity/session/employee metadata only. Attendance
  journals, audit journals/manifests/archives, embeddings, face samples and employee
  manifests are file-based under `DATA_DIR` and are recovered by the separate file-level
  procedure (runbook §8–§9). A database dump is **not** a complete recovery.
- **Platform:** Windows is the development and test platform; POSIX behaviour is
  `NOT VERIFIED` unless existing evidence supports it.
- **Dependencies:** no new dependency may be added without owner authorization; the design
  uses the PostgreSQL client binaries (`pg_dump`, `pg_restore`) already present on the
  validated host (PostgreSQL 18.6).
- **Patterns to follow:** lazy imports, sanitized output, stable exit codes, opt-in
  integration tests, no database provisioning in ordinary test runs, loopback-only disposable
  instances for validation.

---

## 4. Requirements specification

### 4.1 Functional requirements

- **FR-1** A backup CLI produces a PostgreSQL dump of the application metadata database into
  an operator-specified destination.
- **FR-2** A restore CLI restores a verified dump into an explicitly identified, distinct
  target database.
- **FR-3** The backup tool resolves its DSN from `ATTENDANCE_DATABASE_URL`; the restore tool
  resolves its target from a dedicated environment variable or a target file. Neither tool
  accepts a DSN, password, or secret on the command line. No hardcoded defaults.
- **FR-4** Both CLIs reuse `normalized_target_identity` to compare the target against the
  configured application, test and teardown DSNs. This comparison is a **necessary but not
  sufficient** condition (§5.9).
- **FR-5** A dump artifact is accompanied by a manifest recording file names, sizes,
  SHA-256, PostgreSQL server/client versions, timestamp and schema version.
- **FR-6** A backup is not reported successful until its artifact passes an integrity check.
- **FR-7** Restore requires an empty, positively identified target. There is no override, no
  force flag, and no automatic drop, recreate, truncate or cleanup.
- **FR-8** Post-restore validation checks schema version, required tables and a read-only
  query.
- **FR-9** Console output never contains credentials, DSNs with passwords, password-file
  contents, driver text, or personal data.
- **FR-10** Exit codes are stable and consistent across both tools (§11).
- **FR-11** *(Task 05A)* No password-bearing DSN, password, or secret is passed in a tool's
  argument vector or in a `pg_dump`/`pg_restore` argument vector. Credentials travel to the
  subprocess only through a restricted temporary password file (preferred) or another
  owner-approved mechanism (§5.8, §8.3).
- **FR-12** *(Task 05A)* Restore refuses any target whose normalized identity is not an exact
  match for an entry in an owner-controlled disposable-target allowlist (§5.9).
- **FR-13** *(Task 05A)* Before a destructive restore, the tool prints the sanitized target
  identity and requires an operator confirmation that matches it exactly.
- **FR-14** *(Task 05A)* Restore fails closed when the target identity cannot be established,
  and never drops, recreates, truncates or deletes a target database or a partially restored
  target.
- **FR-15** *(Task 05A; made conditional by Task 05F; ordered by Task 05G)* No tool claims
  encryption at rest. Under Option A every artifact is encrypted with the owner-approved
  mechanism, an unencrypted completed artifact is never written outside an approved protected
  temporary location, and an encryption or verification failure fails closed with no unencrypted
  fallback (§5.2, §7.2, §7.4). Under Option B an unencrypted artifact may be written only to an
  owner-approved restricted local destination, and only after the owner records written
  acceptance. While neither option is selected, no artifact is described as protected or
  encrypted and the tool assumes neither policy (§5.2, §7.2).
- **FR-16** *(Task 05B)* The tools separate four data items: the original credential-bearing
  source, the sanitized representation used for output, the actual password secret, and the
  mechanism that carries the secret to the subprocess. A masked or sanitized DSN is never
  treated as a source of the secret (§5.8).
- **FR-17** *(Task 05B)* The disposable-target allowlist has an identified owner, an
  administrative change process, and fail-closed integrity checks (existence, file type,
  path resolution, content, duplicates, protected entries, permission evidence). Neither
  tool may create or modify it (§5.9.1, §5.9.2).
- **FR-18** *(Task 05B)* Restore defines "empty" as an exact, enumerated object set
  (§5.10.1) and verifies an exclusive-access precondition (§5.10.2). Where exclusive access
  cannot be guaranteed, the tool does not describe the restore as safe and the prerequisite
  stays open.
- **FR-19** *(Task 05B)* A completed backup artifact is immutable. The backup tool never
  writes into a non-empty destination, never replaces an existing artifact, and has no
  overwrite option (§5.11).
- **FR-20** *(Task 05C)* The database authentication password and the SSL private-key password
  (`sslpassword`) are separate secrets with separate handling. The libpq password file supplies
  the database password only. A configuration that requires `sslpassword` is refused in the
  initial version until an owner-approved mechanism exists (§5.8.6).
- **FR-21** *(Task 05C)* Each run selects exactly one credential mode before any subprocess
  starts: tool-supplied password, or no tool-supplied password. The mode is decided from the
  original source, never from a sanitized mapping. An absent password is not treated as proof
  that the connection is safe, and an ambiguous or foreign credential source is refused
  (§5.8.7).
- **FR-22** *(Task 05C)* Every subprocess environment is built from an empty base with an
  explicit allowlist. No `PG*` connection variable is inherited, so an inherited variable can
  never change the target identity or supply a credential (§5.8.8).
- **FR-23** *(Task 05C)* The allowlist has a named administrative identity that differs from
  the identity that runs the tools, a protected directory and parent path, an atomic reviewed
  change process, and a read path that pins the opened file's identity (§5.9.1, §5.9.4,
  §5.9.5). Restore is refused where the platform cannot provide these properties.
- **FR-24** *(Task 05D; strengthened by Task 05E)* No SSL client key is accepted in the
  initial version. A run is refused (exit 2) when the original source carries `sslpassword`
  (empty or not), when `sslkey` or `sslcert` is set, when `sslkey` is unset and a key file
  exists at the platform default path, or when client-key material cannot be positively
  excluded. An absent encryption marker is never treated as proof of an unencrypted key. The
  database password is never reused as the key passphrase, no interactive prompt is permitted,
  and no passphrase is placed in `argv`, the child environment, a log, an error, a manifest or
  the password file (§5.8.10).
- **FR-25** *(Task 05E; levels added by Task 05G)* Backup implementation and restore
  implementation have separate authorization tracks with separate prerequisites (§5.12). No
  authorization label is applied without an explicit owner decision, and synthetic-data backup
  work never authorizes restore work. Synthetic-only development, controlled validation on a
  disposable synthetic database, real metadata backup and production use are four separate
  authorization levels (§5.12.1); the first two need no encryption decision and neither of them
  authorizes real data.
- **FR-26** *(Task 05E)* No real-target restore safety claim is made until the owner approves
  an isolation approach and controlled testing validates it. Where that isolation cannot be
  established, the restore refuses or stays unapproved for real-target use (§5.10.2).
- **FR-27** *(Task 05F)* The backup manifest records the owner's selected encryption policy,
  whether encryption was actually applied and verified to that artifact, and the approved
  mechanism identifier where one exists. It records no key, passphrase or credential, and it
  does not record `encrypted: false` as a universal initial-version value while the policy is
  unresolved (§5.2, §7.3).
- **FR-28** *(Task 05G)* Under Option A the backup follows one fixed sequence: dump into the
  protected temporary location, validate the plaintext archive inside that location, encrypt
  with the owner-approved mechanism, verify the final encrypted artifact, compute SHA-256 and
  size of that same retained artifact, write and verify the manifest, then promote the artifact
  and the manifest into the final immutable location (§7.4). An artifact is reported as a
  completed backup only when every step succeeded, the manifest hashes the artifact that is
  retained, and `encryption_verified` is `true` for every promoted Option A artifact.
- **FR-29** *(Task 05H)* A manifest exists in exactly three states: **staged** (inside this run's
  staging directory, never evidence of a backup), **published** (inside the final backup
  directory, after the publication of FR-30 succeeded) and **abandoned** (left in a staging
  directory of a failed or interrupted run, read by nothing). A manifest is evidence of a
  completed backup only when it is published together with the artifact it lists, and no staged
  or abandoned manifest may be presented, logged or reported as a completed backup (§7.5.1).
- **FR-30** *(Task 05H)* A backup is published by one directory-level operation: the staging
  directory that holds the verified final artifact and the staged manifest is renamed to the
  destination path, which must not exist and must be on the same filesystem or volume. A run
  whose publication fails or whose outcome is uncertain is not reported as a completed backup,
  is not retried and is not deleted by the tool. Restore accepts a directory as a backup only
  when the manifest and every artifact it lists are present with matching size and SHA-256, and
  refuses a staging directory (§7.5.2, §7.5.4, §8.2).

### 4.2 Non-functional requirements

- **NFR-1** No new runtime dependencies; use `pg_dump`/`pg_restore` via `subprocess`.
- **NFR-2** Lazy imports so importing the module touches no database code.
- **NFR-3** No database is provisioned or deleted during an ordinary test run.
- **NFR-4** All future database integration tests use a disposable instance bound to
  loopback on a verified-unused port.
- **NFR-5** Windows behaviour is specified; POSIX behaviour is marked `NOT VERIFIED` unless
  supported by existing evidence.
- **NFR-6** *(Task 05A)* A security control (file permissions, allowlist match, password-file
  cleanup) is treated as satisfied only when the tool has **verified** it at run time. An
  unverified platform behaviour must cause a refusal, not a warning.

---

## 5. Policy decision register

Each row is a **proposed default** requiring owner confirmation. Nothing here is approved.

| Decision | Proposed default | Evidence / basis | Status |
|---|---|---|---|
| Retention | 7 daily / 4 weekly / 3 monthly; no automated pruning | Proposed policy (§5.1) | Requires owner confirmation |
| Encryption | **Unresolved:** Option A (mandatory encryption) or Option B (deferred, owner-accepted limitation) (§5.2) | Security recommendation; runbook §8.2 requires protecting backups as sensitive | **REQUIRES OWNER DECISION — neither option is selected** |
| Scheduling | Manual CLI only initially; scheduling deferred | Proposed scope (§5.3) | Requires owner confirmation |
| Offsite storage | Deferred; prohibited until encryption is implemented and accepted (Option A) or explicitly risk-accepted | Proposed scope (§5.4) | Requires owner confirmation |
| Dump scope | Complete application metadata DB (schema + data); excludes file-level artifacts | Architecture evidence (`src/config.py`, `.env.example` describe DB as metadata only) | Requires owner confirmation |
| Version policy | PostgreSQL 18.x only; cross-major restore prohibited | Task 03 evidence (18.6) | Requires owner confirmation |
| Roles/grants | Database objects only in the dump; roles/grants documented as separate handling | PostgreSQL recovery analysis | Requires owner confirmation |
| Restore target | Empty database only; no non-empty override of any kind (§5.9) | Safety requirement | Requires owner confirmation |
| Restore authorization | Owner-controlled disposable-target allowlist plus identity confirmation (§5.9) | Safety requirement (new in Task 05A) | **REQUIRES OWNER APPROVAL — mechanism does not exist today** |
| Allowlist ownership and integrity | Owner-only changes outside both tools; fail-closed content, path and permission checks (§5.9.1, §5.9.2) | Safety requirement (new in Task 05B) | **REQUIRES OWNER APPROVAL — administrative mechanism does not exist today** |
| Restore isolation | No real-target safety claim until the owner approves isolation and controlled testing validates it; preferred design is an isolated disposable instance reachable only by the restore process; otherwise refuse or stay unapproved (§5.10.2) | Safety requirement (new in Task 05B, restated in Task 05E) | **UNRESOLVED — owner must choose isolation approach; real-target restore NOT AUTHORIZED** |
| Completed backup artifacts | Immutable; non-empty destination refused; no overwrite option (§5.11) | Safety requirement (new in Task 05B) | Requires owner confirmation |
| Credential handling | Restricted temporary libpq password file for the database password only; the secret comes from the original source, never from a masked DSN; no secrets in `argv` (§5.8) | `src/db.py` masks passwords; existing CLIs take no DSN argument | **REQUIRES OWNER APPROVAL — mechanism does not exist today** |
| SSL client keys | **All client-key material refused** in the initial version: `sslpassword` (empty or not), `sslkey` or `sslcert` set, or an unset `sslkey` that resolves to an existing default key file; an absent encryption marker is never accepted as proof (§5.8.10) | `src/db.py` masks `sslpassword`; no preflight check can establish that a key cannot ask for a passphrase | **REQUIRES OWNER DECISION — refusal policy proposed, no mechanism** |
| Implementation authorization | Two independent tracks (backup, restore) with separate prerequisites; only Track A stage A1a at level L1 is authorized (2026-12-10), implemented and technically verified with documented findings (Task 06A-F) and pending owner acceptance (Task 06A-G), and every other stage needs its own decision (§5.12) | Task 05E consistency correction; authorization recorded in Task 06A; implementation verified in Task 06A-F; owner acceptance pending (Task 06A-G) | **PARTIALLY AUTHORIZED — A1a / L1 only, implemented and technically verified, owner acceptance pending; every other stage requires an owner decision** |
| Authorization levels | Four levels: L1 synthetic-only development, L2 controlled validation on a disposable synthetic database, L3 real metadata backup, L4 production-capable operation; L1 and L2 need no encryption decision and neither authorizes real data (§5.12.1); L1 needs the owner authorization of §15 item 19 and no other item (§5.12.2) | Safety requirement (new in Task 05G; L1 prerequisites in Task 05H; authorization requirement clarified in Task 05I; implementation verified in Task 06A-F; owner acceptance pending, Task 06A-G) | **AUTHORIZED FOR SYNTHETIC-DATA DEVELOPMENT ONLY — stage A1a / level L1 recorded 2026-12-10, implemented and technically verified, owner acceptance pending; no other stage or level authorized** |
| Manifest lifecycle | A manifest is staged, published or abandoned; it is evidence of a completed backup only after publication with its artifact (§7.5.1) | Safety requirement (new in Task 05H) | **REQUIRES OWNER APPROVAL — no implementation evidence** |
| Backup publication boundary | One directory-level rename of a verified staging directory; the destination must not exist; the same filesystem or volume is required; durability, cleanup success and recovery from an ambiguous outcome are not claimed (§7.5.2) | Safety requirement (new in Task 05H) | **REQUIRES OWNER APPROVAL — platform rename behaviour NOT VERIFIED** |
| Allowlist read integrity | One read from one pinned handle, then a path identity and metadata recheck; no claim that a single hash or read detects every concurrent modification (§5.9.2 check 10, §5.9.5) | Safety requirement (new in Task 05C, aligned in Task 05D) | **REQUIRES OWNER APPROVAL — no implementation evidence** |

### 5.1 Retention (proposed)

- **Daily:** one backup per calendar day, retained for 7 days.
- **Weekly:** the first backup of each ISO week, retained for 4 weeks.
- **Monthly:** the first backup of each calendar month, retained for 3 months.
- Retention is calculated from the backup's recorded timestamp (UTC) in its manifest, not
  from filesystem mtime.
- Retention applies only to backups whose manifest and integrity checks pass; a failed or
  incomplete backup is never counted toward retention and must not be silently deleted.
- Deletion failures are reported and leave the backup in place; the tool never deletes a
  backup that a restore or validation operation is currently using (detected by a lock file
  or an explicit in-use marker).
- **No automatic deletion is implemented in the initial version.** Retention is documented
  policy only until a later task implements pruning.

### 5.2 Encryption (unresolved — two explicit alternatives)

The review found the earlier wording ambiguous: it described encryption as a proposed default
while also allowing unencrypted backups. The two positions are incompatible. The owner must
choose one. **This document selects neither.**

#### Option A — Encryption mandatory

- Every backup artifact must be encrypted before it is written outside an approved protected
  temporary location; no unencrypted artifact may leave that location.
- The owner must approve the encryption mechanism **and** any dependency it needs. The
  repository has no encryption dependency and no key-management infrastructure today.
- The owner must also approve: key storage location, who may read the key, recovery when the
  key is lost, key rotation, and the rule that keys are never stored next to or inside the
  backup directory.
- If a passphrase-based mechanism is approved, the passphrase is handled exactly like a
  database password (§5.8): never in `argv`, never logged, handed to the subprocess through a
  restricted mechanism.
- The owner must also approve a **verification procedure** for the final encrypted artifact. If
  no acceptable procedure can be approved, Option A cannot be completed and no backup under it
  is reported as successful (§7.4, §15 item 2).
- The order is fixed (§7.4): dump into the protected temporary location, validate the plaintext
  archive there, encrypt, verify the encrypted artifact, hash and size the retained artifact,
  write and verify the manifest, then promote into the immutable location. Plaintext never
  leaves the protected location, and a verification failure fails closed. The manifest written
  in that sequence is staged until it is published with its artifact, and no staged manifest is
  evidence of a completed backup (§7.5.1).
- Until the mechanism is implemented **and** tested, the tooling makes no encryption claim and
  the artifact is not considered protected.
- Option A blocks the initial implementation until the dependency or external tool is
  approved.

#### Option B — Encryption deferred

- The initial tooling may write **unencrypted** artifacts only to a local destination that the
  owner has approved as restricted.
- The owner must explicitly accept the limitation in writing before the tool is used on any
  non-synthetic data. The written acceptance is recorded as an entry in
  `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` that quotes the exposure accepted and the destination
  approved under §15 item 1; no other record form is defined, and the manifest field of §7.3 is
  written only after that entry exists (Task 05L).
- The documented exposure risks are: anyone who can read the destination can read all
  metadata (user names, employee identifiers, session records); a copied artifact stays
  readable forever; backup media disposal is uncontrolled.
- **Windows ACL verification limitation:** the repository contains no evidence that this
  project can create or verify a restrictive Windows ACL. `os.chmod` on Windows does not
  produce POSIX-style protection. Any ACL step in the implementation is therefore
  `NOT VERIFIED` until a test proves it, and the tool must refuse rather than claim
  protection (§NFR-6). POSIX modes are likewise `NOT VERIFIED` for this project.
- Under Option B the tooling must **not** state or imply "encrypted at rest", "protected
  backup", or equivalent.
- Offsite, removable-media, cloud, network-share or otherwise unprotected storage stays
  **prohibited** until encryption is implemented and accepted.

#### If neither option is selected (Task 05F; boundary defined in Task 05G)

- The decision stays unresolved. It is item 1 in §15, and silence is not a choice.
- The implementation assumes neither policy. It does not encrypt by default, and it does not
  treat the absence of encryption as an accepted state.
- No real application metadata backup is authorized in this state (§5.12, level L3 and stage A2).
- **Synthetic-data authorization is separate from this decision (Task 05G).** The four levels in
  §5.12.1 keep it separate. Coding and offline tests on synthetic data (L1) need no encryption
  option. Controlled validation on a disposable synthetic database (L2) needs its own recorded
  owner authorization. Neither level is permission to back up real data, and neither is
  permission to retain or store a synthetic artifact where the selected policy would forbid a
  real one: an L2 artifact stays in a disposable location that the run removes, and no artifact
  from L1 or L2 is retained, copied or moved off the host.
- **Neither level reaches real data.** Real application metadata, employee information,
  credentials, production databases and production backup destinations stay out of L1 and L2,
  and a real-data backup needs level L3, which owns the encryption decision.
- No artifact, manifest field, log line or document may describe an artifact as encrypted,
  protected, or encrypted at rest while this state holds.

### 5.3 Scheduling (proposed)

- Initial implementation supports manual CLI execution only.
- No scheduled tasks, services, cron jobs, or background processes are created by the tool.
- Documentation will describe how an administrator could schedule backups safely in a future
  phase (e.g. Task Scheduler on Windows, cron on POSIX), including credential handling and
  quiescence requirements.

### 5.4 Offsite storage (proposed)

- Initial implementation uses a configurable local backup destination only.
- Remote/offsite storage is outside initial scope; the resulting disaster-recovery limitation
  (local-only, single-host) is documented explicitly.
- Offsite storage remains prohibited until the encryption question (§5.2) is resolved in favour
  of an accepted mechanism.
- A future offsite integration must conform to an interface boundary: a destination path/URI
  provided by the operator, with the tool writing to a local staging directory first and
  handing off to an operator-supplied transport. No cloud SDK integration is implemented
  in the initial version.

### 5.5 Dump scope (proposed)

- **Included:** complete application metadata database — schema and data for all application
  tables (users, sessions, employees, schema_version).
- **Migration metadata:** the `schema_version` ledger is included as part of the database
  dump, preserving migration state. No separate migration export is needed.
- **Roles and grants:** the dump covers database objects only. Roles, grants and ownership
  are **not** included in a standard `pg_dump` of a single database. Recreating them requires
  a separate, explicitly documented procedure (`pg_dumpall --roles-only` or equivalent) or
  manual DDL. This must be documented as a limitation and, if required, handled by a
  separate tool.
- **Global objects:** PostgreSQL cluster-level objects (tablespaces, roles) are not included.
- **Excluded:** local biometric files, attendance JSONL, audit JSONL/manifests/archives,
  embedding files, employee manifests. These belong to the separate file-level recovery
  procedure (runbook §8–§9). A database backup does **not** replace the file-level backup.

This scope is verified against `src/config.py` and `.env.example`, which describe the
database as "identity/session/employee metadata only — never attendance journals or
embeddings."

### 5.6 PostgreSQL version compatibility (proposed)

- **Supported server versions:** PostgreSQL 18.x (the version validated in Task 03:
  18.6). No claim of compatibility with other major versions is made without evidence.
- **Client versions:** `pg_dump`/`pg_restore` from the same major version as the server
  (18.x). Cross-major-version dumps are not supported in the initial version.
- **Enforcement:** the backup manifest records server version (`SELECT version()`) and
  client version (`pg_dump --version`). Restore refuses the artifact if the recorded server
  major version does not match the target server's major version.
- **Metadata recorded:** server version string, client version string, dump format, timestamp
  (UTC), schema version, database name, host/port (sanitized), the SHA-256 and byte size of
  each retained artifact (§7.4), and the manifest encryption record of §7.3.
- **Cross-major restore:** prohibited in the initial version. If the owner wishes to support
  it, it requires explicit validation evidence.

### 5.7 Roles, privileges and ownership (proposed)

- The dump contains database objects only; role definitions and grants are not included.
- Restore uses a dedicated administrative connection (a role with sufficient privileges to
  create/restore objects, e.g. the database owner), not the application role, and never a
  superuser unless the owner approves that explicitly.
- After restore, the application role must be recreated or its grants reapplied; the runbook
  must document this step.
- Least-privilege access is maintained: the application role remains `NOSUPERUSER`,
  `NOCREATEDB`, `NOCREATEROLE`.
- If role export is required, it is a separate, explicitly documented procedure and not part
  of the initial dump/restore tool.

### 5.8 Credential handling (Task 05A; corrected by Task 05B — proposed, requires owner approval)

The earlier draft required `--target-dsn DSN` while also prohibiting credentials in process
arguments. That is a contradiction: a DSN normally carries a password, and process arguments
are readable by other processes of the same user and are commonly captured by shell history
and process monitors. §5.8.1–§5.8.5 give the authoritative detail, §5.8.6–§5.8.8 cover SSL
credentials, credential modes and the child environment, §5.8.9 summarizes the rules, and
§5.8.10 covers encrypted client keys when `sslpassword` is absent or blank.

#### 5.8.1 Four distinct data items (Task 05B)

The Task 05A text was still imprecise. It said the DSN is parsed with `src.db.parse_dsn`
"with the password masked or removed" and then expected the real password to be available for
the password file. Both cannot be true: `parse_dsn` returns the `password` key with the literal
value `***` — masked, not removed (`_redact` in `src/db.py`). The secret cannot be recovered
from that mapping. Task 05B therefore separates four items.

| # | Item | Lifetime | Printed, logged or recorded in the manifest |
|---|---|---|---|
| 1 | **Original credential-bearing source** — the target environment variable value, the `--target-file` contents, or `ATTENDANCE_DATABASE_URL` for backup | read once into a local variable; never stored in settings, a dataclass, a returned dict, or module state | **Never** |
| 2 | **Sanitized representation** — the mapping from `src.db.parse_dsn` and the tuple from `src.db_target.normalized_target_identity` | may be kept for the run | **The only representation that may be printed, logged or recorded** |
| 3 | **Database authentication password** — the `password` value taken from item 1 | one short-lived local variable inside the function that writes the password file; never returned or serialised | **Never** |
| 3a | **SSL private-key password** — the `sslpassword` value, a different secret with no password-file mechanism (§5.8.6) | not kept: a target that needs it is refused before any subprocess starts | **Never** |
| 3b | **Certificate and key paths** — `sslcert`, `sslkey`, `sslrootcert` values | filesystem paths, not secrets, like `passfile` which `src/db.py` deliberately does not mask | Paths may be shown and recorded; the tool never reads the key file or records its contents |
| 4 | **Handoff mechanism** — the protected temporary password file plus `PGPASSFILE` | the file path only | Path printed **only** when it could not be removed |

Rules that follow from the table:

- No structure that is printed, logged or written to a manifest ever holds item 1 or item 3.
- `parse_dsn` output is used for identity, comparison, display and for building the
  password-free conninfo. It is **not** used to obtain a password (§8.3 step 2).
- A `password` key that reads `***` proves only that item 1 carried a password value. A
  missing `password` key proves only that it did not. Neither case says that authentication
  will succeed.
- The four items are implemented in one function boundary, so a later change cannot pass the
  sanitized mapping where the secret is expected.
- Items 3 and 3a are never combined into one value, one file or one option. The password file
  has no field for a private-key passphrase (§5.8.6), and the tool does not pretend otherwise.

#### 5.8.2 How the secret is obtained (proposed; not implemented)

1. Read item 1 from exactly one source: the target environment variable or `--target-file`
   (restore), or `ATTENDANCE_DATABASE_URL` (backup). If two restore sources are set and
   normalize differently, refuse (exit 2).
2. Compute item 2 with `src.db.parse_dsn` and `src.db_target.normalized_target_identity`. A
   parse error or a `None` identity is a refusal (exit 2).
3. Compute item 3 (the database password) separately, from item 1 only, in one step, with the
   driver's public `psycopg.conninfo.conninfo_to_dict` (imported lazily — the same public API
   `src/db.py` already uses; no new dependency and no driver internals). Keep `password` in a
   local variable for the length of one subprocess call. If the same mapping reports
   `sslpassword`, stop: that configuration is refused (§5.8.6), and the value is never written
   anywhere.
4. If that import or call fails, refuse (exit 2). There is no fallback that guesses or
   reconstructs a password.
5. Build the subprocess conninfo from item 2 with `password` removed. A source that carries
   `sslpassword` was already refused in step 3, and a certificate or key *path* is not a secret
   (§5.8.6). Item 1 is never passed to a child process.
6. Check the client-key material (§5.8.10) before anything is created or started: any
   `sslpassword`, `sslkey` or `sslcert`, and any default key file found while `sslkey` is unset,
   is a refusal here (exit 2). The check adds no secret and no partial file.

**Implementation prerequisite.** No code in this repository reads a password for subprocess
use today, and the `psycopg` import is lazy by design. This sequence is a **design**: status
`NOT IMPLEMENTED` and `NOT TESTED`. If the implementation task cannot establish it without
weakening FR-9 or FR-11, it must stop and ask the owner instead of inventing another path.

#### 5.8.3 Temporary password file (retained proposal)

If this mechanism is retained, the file must satisfy every rule below.

- **Format:** one libpq password-file line, `host:port:dbname:user:password`, with `:` and
  `\` escaped as `\:` and `\\`. UTF-8, one trailing newline.
- **Scope:** the file carries the database authentication password only. It has no field for
  an SSL private-key passphrase, and none is ever written into it (§5.8.6).
- **Creation:** an unpredictable name in the system temporary directory, opened exclusively
  (`O_CREAT | O_EXCL`) so a pre-existing file or symbolic link is never reused. An existing
  path is a refusal.
- **Permissions:** restricted at creation, not after writing — `os.open` mode `0o600` on
  POSIX. On Windows `os.chmod` does not give POSIX-style protection, so the ACL must be set
  and then read back and verified before the secret is written. If that verification is not
  available, the tool **refuses** and writes nothing (exit 2). This is `NOT VERIFIED` for
  this repository today (§5.2, §14).
- **Backup consequence of the ACL gap (Task 05L).** The refusal above applies to the backup
  path as well as the restore path. On a host where the ACL cannot be set and read back, every
  backup whose DSN carries a database password is refused (exit 2) at level L2 and above, so
  Track A cannot reach L2, L3 or L4 there until an ACL mechanism is implemented and tested or
  §15 item 5 approves another credential mechanism (§14, §18).
- **Handoff:** the path reaches the child only through the child environment variable
  `PGPASSFILE`. It is never in `argv` and never in a conninfo string.
- **Non-interactive:** every subprocess runs with `--no-password` (`-w`), so a missing or
  rejected database password fails at once instead of prompting on a console the operator may
  not be watching. This flag does not cover an OpenSSL client-key passphrase; that case is
  refused before the child starts (§5.8.10).
- **No inheritance:** the child environment is built from an empty base (§5.8.8). It holds
  `PGPASSFILE`, the platform path variables the executable needs, and nothing else that could
  carry a credential. An inherited `PGPASSWORD` is never passed.
- **Cleanup:** deletion runs in a `finally` block that wraps the subprocess call, so it runs
  on success, on a non-zero exit, and on a raised exception.
- **Cleanup failure:** if deletion fails, the tool reports the path and the failure, sets
  exit 9 (unconfirmed outcome), and never prints the contents. The path is printed in this
  one case only; it is never retried with a different mechanism.
- **Verification:** the tool confirms the file is gone before it reports exit 0. A file it
  cannot confirm as removed downgrades the result to exit 9.
- **A published artifact beside exit 9 (Task 05L).** A cleanup or verification failure that
  downgrades the result to exit 9 does not remove a published backup and does not invalidate it.
  The published directory stays complete and **unattested**: the tool reports that the artifact
  was published and that the run is unconfirmed, and it never describes that artifact as a
  completed backup. The acceptance path is the restore tool's content check of §7.5.4 (manifest
  plus every listed artifact with matching size and SHA-256); an artifact that fails that check,
  or that the operator cannot attribute to this run, is quarantined by the owner, never deleted
  or repaired by the tool (§7.5.3 stage 9).

**Documented residual risk.** A `finally` block cannot run after a hard process kill
(`TerminateProcess`, container stop, power loss). Task 03 observed a Windows console control
event ending the process with exit code 3 rather than a Python clean exit, so cleanup must not
rely on signal handlers alone. Mitigations: the file exists only for one subprocess lifetime;
its path is reported when removal fails; the tool refuses to start if it cannot create the
file safely. The risk is reduced, not zero (§14).

#### 5.8.4 If secure creation cannot be verified

The tool refuses before any subprocess starts: exit 2, one sanitized line, and no partial file
left behind where the platform allows removal. It does not fall back to `PGPASSWORD`, to a
password in `argv`, or to an unverified file.

#### 5.8.5 Rejected alternatives

Password in `argv`; password in a long-lived inherited `PGPASSWORD`; base64 or otherwise
obfuscated passwords; writing the password into the manifest, a log, the backup directory, or
a project file; recovering a password from `parse_dsn` output or from any masked DSN. A
different owner-approved mechanism (for example an operator-owned pre-provisioned `.pgpass`,
or a Windows credential-store entry) is acceptable only if approved before implementation and
only if it satisfies FR-9 and FR-11.

#### 5.8.6 Database password and SSL private-key password are separate (Task 05C)

A PostgreSQL password file holds `host:port:dbname:user:password`. It has no field for an SSL
private-key passphrase, and libpq does not read one from it. Task 05B named `sslpassword`
together with `password`, which implied that one mechanism covers both. It does not.

- **What the password file supplies:** the database authentication password only. No code path
  writes `sslpassword` into it.
- **What libpq does with `sslpassword`:** when an encrypted client key needs a passphrase, the
  client asks for it. This repository has no non-interactive mechanism that supplies it, and no
  test evidence for one. Every subprocess runs with `--no-password`, so an interactive prompt
  cannot be served; in an unattended run it would block or fail. A refusal is better than a
  hang.
- **The initial version refuses these configurations.** If the original source or the driver's
  mapping carries `sslpassword`, the tool refuses with exit 2 before any subprocess starts. It
  does not prompt, does not pass the value in `argv`, does not write it to a file, and does not
  fall back to `PGPASSWORD` or a service file.
- **Client certificate and key paths are not secrets.** `sslcert`, `sslkey` and `sslrootcert`
  are filesystem paths, in the same sense as `passfile` (`src/db.py` masks `password` and
  `sslpassword` and deliberately does not mask `passfile`). The tool may show and record these
  paths. It never reads the key file, never copies it, and never records its contents. Only the
  key's passphrase is a secret.
- **`sslmode` is a policy choice, not a credential.** A target that requires `sslmode=verify-full`
  with a client certificate is supported. If it also needs a key passphrase, the run is refused
  as above.
- **Fail-closed reporting:** one sanitized line names the unsupported configuration class (for
  example "SSL private-key password is not supported in this version") and the exit code. It
  never names the value, the DSN, or the key path's contents.
- **No claim.** This document does not claim that a secure `sslpassword` mechanism exists. A
     future mechanism (for example a Windows credential-store entry, or an owner-approved key
   whose passphrase is not needed) must be designed, approved and tested separately (§15 item
   15).
- **An absent or blank `sslpassword` is not the same as an unencrypted key.** That case is
  defined separately in §5.8.10, because the parameter's absence proves nothing about the key
  file.

#### 5.8.7 Credential mode resolution (Task 05C)

An absent password is not proof that the server needs none, and it is not proof that a
passwordless connection is safe. The tool selects exactly one mode before any subprocess starts
and reports the mode name only.

| Mode | Selected when | What the tool does |
|---|---|---|
| **M1 — tool-supplied password** | item 1 carries a non-empty `password` | writes the §5.8.3 file, sets `PGPASSFILE` to it, runs with `--no-password`, deletes the file in `finally` |
| **M2 — no tool-supplied password** | item 1 has no `password` key, or an empty one | sets `PGPASSFILE` to a path that does not exist, runs with `--no-password`, and lets the server decide |
| **Refusal** | item 1 carries `sslpassword`; any client-key material is present (§5.8.10); a foreign credential source is requested; or the mode is ambiguous | exit 2 with one sanitized line, before any subprocess |

Rules:

- **Detection never uses the sanitized mapping.** A `password` value of `***` means only "a
  password was supplied". M1 versus M2 is decided from item 1, in the same step that produces
  the secret.
- **M2 is not a passwordless guarantee.** Under M2 the server may accept the connection by
  `trust`, `peer`, certificate, or an integrated mechanism. If it asks for a password,
  `--no-password` makes libpq fail at once and the tool reports exit 4 with a stable message.
  The output says "no tool-supplied password"; it never says the connection is passwordless or
  safe.
- **No unintended credential source.** In both modes the tool sets `PGPASSFILE` explicitly, so
  libpq cannot fall back to the operator's default `~/.pgpass`. `PGSERVICE`, `PGSERVICEFILE`
  and `PGPASSWORD` are absent from the child environment (§5.8.8), so a service file or an
  inherited password cannot supply a credential by accident. A `PGPASSFILE` that points at a
  path the tool did not create is refused.
- **A `passfile=` or `service=` parameter inside item 1 is refused** (exit 2). Those parameters
  name a credential source the tool does not control, and accepting them would make the chosen
  mode meaningless. This is in addition to the existing `hostaddr`/`service` identity refusal
  (§5.9).
- **Ambiguity is refused.** For example: both target sources set with different content; a
  password present together with a requested external credential source; a driver mapping that
  reports a password item 1 does not contain; or an unreadable target file. The tool never
  picks one interpretation and continues.
- **Redaction.** Diagnostics name the mode, the target identity and the exit code. They never
  name a credential source or a path the tool created, except an unremoved file (§5.8.3).
- **Verification status:** `NOT IMPLEMENTED`. Two behaviours need a test on the validated host:
  that a nonexistent `PGPASSFILE` with `--no-password` fails instead of prompting, and that the
  §5.8.8 variable set is complete for `pg_dump`/`pg_restore` on Windows.

#### 5.8.8 Child-process environment (Task 05C)

The child environment is built from an empty base. It is not the parent's environment with a few
entries removed, because a removal list goes stale and because a parent environment can hold
secrets the tool never sees.

**Passed (allowlist):**

- `PATH` — needed to resolve `pg_dump`/`pg_restore` and their DLLs. The executable is resolved
  to an absolute path before the child starts.
- `SYSTEMROOT` and `WINDIR` on Windows — required by the loader.
- `PGPASSFILE` — set by the tool to the §5.8.3 file (M1) or to a nonexistent path (M2).
- `PGAPPNAME` — a fixed, non-secret label, so a server-side session can be identified.

No locale, timezone or client-encoding variable is passed; the tool fixes its own decoding.

**Never passed, even when the parent has them:** `PGPASSWORD`, `PGSERVICE`, `PGSERVICEFILE`,
`PGHOST`, `PGHOSTADDR`, `PGPORT`, `PGDATABASE`, `PGUSER`, `PGOPTIONS`, `PGSSLMODE`, `PGSSLCERT`,
`PGSSLKEY`, `PGSSLROOTCERT`, `PGSSLCRL`, `PGSSLCRLDIR`, `PGSSLNEGOTIATION`, `PGREQUIRESSL`,
`PGCHANNELBINDING`, `PGGSSENCMODE`, `PGKRBSRVNAME`, `PGTARGETSESSIONATTRS`, `PGCONNECT_TIMEOUT`,
`PGCLIENTENCODING`, `PGTZ`, `PGDATESTYLE`, `PGSYSCONFDIR`, and any other variable whose name
starts with `PG`.

- **Why this matters:** libpq falls back to these variables for any parameter missing from the
  conninfo. An inherited `PGDATABASE` or `PGPORT` could silently change the target; an inherited
  `PGPASSFILE` or `PGSERVICEFILE` could supply another credential. The identity is therefore
  carried in the argument conninfo (host, port, dbname, user, `sslmode`, `options`), and no
  connection parameter is left to a variable.
- **Not relying on precedence:** libpq gives conninfo parameters priority over environment
  variables, but the design does not depend on that rule. The variables are absent.
- **No secret in `argv`:** the conninfo holds no password. The only secret reaches the child
  through the `PGPASSFILE` file.
- **Verification status:** `NOT VERIFIED` until an offline test runs the tool with a
  deliberately wrong parent `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER` and `PGPASSWORD`, and
  shows that the child ignores all of them and that `pg_dump --version` still runs. The set
  above must then be shown to be sufficient on the validated Windows host.

#### 5.8.9 Summary of the rules

1. **No DSN in `argv`.** Neither tool accepts `--target-dsn`, `--password`, or any equivalent.
2. **Target source.** The restore target comes from an environment variable
   (`ATTENDANCE_RESTORE_TARGET_DATABASE_URL`, proposed name) or from a target file named by
   `--target-file PATH`. Both are proposals; the name is not an existing contract and
   `.env.example` documents it only in the implementation task. The value read from that
   source is data item 1 (§5.8.1): it may carry a password and is never printed, logged, or
   copied into any structure that is printed or serialized.
3. **Non-secret parameters.** Because the target is not in `argv`, all connection parameters
   (host, port, dbname, user) come from the same environment variable or target file. Nothing
   in `argv` is used to build a connection string. The target file must be a regular file,
   not a symbolic link, junction or reparse point, not a directory, and not readable by other
   accounts; otherwise it is refused (exit 2).
4. **Secret resolution and handoff (corrected by Task 05B; SSL separation in Task 05C).** The
   password is never taken from the sanitized representation (§5.8.1). It is read once from
   the original source (§5.8.2) and handed to the subprocess only through a protected
   temporary libpq password file (§5.8.3). The file carries the database password only; a
   target that needs an SSL private-key password is refused (§5.8.6). The file is created with
   restrictive permissions and verification, contains one escaped
   `host:port:dbname:user:password` line, is passed by path through `PGPASSFILE`, is removed in
   a `finally` block, and is never printed. If secure creation or permission verification
   fails, the tool refuses before any subprocess starts (§5.8.4).
5. **Residual risk (documented, not hidden).** A hard process kill (`TerminateProcess`,
   container stop, power loss) cannot run cleanup and can leave the file behind. Task 03
   observed that a Windows console control event terminates the application with exit code 3
   rather than a Python-level clean exit, so cleanup must not rely on signal handlers alone.
   Mitigation: the file exists only for the subprocess lifetime; the tool reports an
   unremoved file path so an operator can delete it; the implementation must also refuse to
   start if it cannot create the file safely.
6. **No interactive prompt in unattended runs.** Subprocesses are invoked with
   `--no-password` (`-w`) so a missing database password fails immediately instead of waiting
   on a prompt. The flag is not claimed to suppress an OpenSSL client-key passphrase request;
   a key that could need a passphrase is refused before the child starts (§5.8.10).
7. **Explicitly rejected alternatives.** Password in `argv`; password in an inherited
   environment variable that the tool does not own (e.g. a long-lived `PGPASSWORD` in the
   shell); base64 or obfuscated passwords; writing the password into the manifest, log, or
   backup directory.
8. **Alternative mechanism.** If the owner prefers a different secure mechanism (e.g. an
   existing Windows credential store or a pre-provisioned `.pgpass` owned by the operator),
   it must be approved before implementation and must satisfy FR-9 and FR-11.
9. **No SSL key passphrase.** The database password is not an SSL key passphrase. No SSL
   client key is accepted in the initial version, with or without `sslpassword` (§5.8.10).

#### 5.8.10 SSL client keys (Task 05D; strengthened by Task 05E — proposed, requires owner approval)

§5.8.6 refuses a configuration that carries `sslpassword`. That is not the whole problem. libpq
and OpenSSL can ask for a private-key passphrase when an encrypted client key is used and no
`sslpassword` was given — the parameter is absent, or it is present but empty. `--no-password`
(`-w`) suppresses the **database** password prompt only. The design does not rely on it for an
OpenSSL passphrase request, and does not claim that it prevents one.

Task 05D then accepted a key when an inspection found no encryption marker. Task 05E removes
that acceptance. An absent marker proves nothing, and no preflight check available today can
establish that a configured key cannot ask for a passphrase. The initial version therefore
accepts **no** client key. A key is refused, not inspected and cleared.

**The four items stay separate; the key file is added to the list.**

| Item | Secret? | Handling |
|---|---|---|
| Database authentication password | Yes | §5.8.3 password file, reachable only through `PGPASSFILE` |
| SSL private-key passphrase (`sslpassword` or a prompt) | Yes | never accepted: refusal (§5.8.6, this section) |
| Client certificate and key file paths (`sslcert`, `sslkey`, `sslrootcert`) | No | a run that sets `sslcert` or `sslkey` is refused; `sslrootcert` may be shown and recorded; the tool never reads the key's bytes |
| Server certificate verification (`sslmode`, `sslrootcert`, `sslcrl`, `sslcrldir`) | No | policy configuration, carried in the conninfo |

**Fail-closed rule — the initial version accepts no SSL client key at all. Every run in which
a client key could be used is refused (exit 2):**

1. **Explicit `sslpassword`.** Present with a value, or present and empty, is a refusal
   (unchanged from §5.8.6). An empty value is not a safe value: it states that the operator
   expected the client to ask.
2. **Explicit `sslkey`.** A run with `sslkey` set is refused whatever the file contains. The
   tool does not open the key to decide: the option states that the operator intended a client
   key, and no available check can establish that the key cannot ask for a passphrase. If the
   file is also missing, unreadable or not a regular file, the refusal is the same (exit 2).
3. **Explicit `sslcert` without `sslkey`.** Refused. libpq pairs a client certificate with a
   private key, taken from `sslkey` or from the default path, so the same uncertainty applies.
4. **Unspecified `sslkey`.** The tool resolves the platform default key path —
   `%APPDATA%\postgresql\postgresql.key` on Windows, `~/.postgresql/postgresql.key` on POSIX,
   as libpq documents (`LIBPQ DOCUMENTED — NOT VERIFIED IN THIS REPOSITORY`). If a file exists
   there, the run is refused: an unspecified path is never taken as evidence of an unencrypted
   key. If no file exists there, no client key is in play and the run may continue.
5. **Marker inspection is not an acceptance test.** The tool may inspect the file header for a
   recognized OpenSSL encryption marker, but only to classify the refusal message. A key
   without a recognized marker is **not** accepted. An absent marker proves nothing about
   encryption, and an unrecognized or unsupported format adds an unknown rather than a
   permission. No configuration in the initial version is cleared by an inspection.
6. **The database password is never reused as the key passphrase.** No retry, no fallback, no
   "try the password", no second guess.
7. **No interactive prompt.** The tool never reads a passphrase. The child is started without a
   console and with its standard input attached to an empty stream, so a passphrase request
   cannot be served there. This does **not** prove that every OpenSSL build fails at once
   instead of blocking; that behaviour is `NOT VERIFIED` here. A child that blocks must be ended
   by the operator, and the run then ends as exit 9 with the target reported as untouched and
   possibly partial.
8. **No place for a passphrase.** It never enters `argv`, the child environment (§5.8.8), a
   log, an error message, a manifest, or the password file, which has no field for it.
9. **Server certificate verification stays supported.** `sslmode` (`require`, `verify-ca`,
   `verify-full`), `sslrootcert`, `sslcrl` and `sslcrldir` are policy configuration, not
   client-key material, and stay in the conninfo. A target that needs only server verification
   and no client certificate is unaffected.
10. **One sanitized line for the refusal**, naming the class only — for example "SSL client
    keys are not supported in this version" — with the exit code. It never names the key path's
    contents, the DSN or the value.
11. **Future support is a separate decision.** A mechanism that is verified before use — a
    preflight check with established, testable behaviour that positively establishes the key
    cannot require a passphrase, a credential-store entry, or an agent — must be designed,
    approved and tested separately (§15 item 18). No product, mechanism or inspection rule is
    selected here.

**What the tool can determine before the subprocess starts:** whether the original source or the
driver's mapping carries `sslpassword`; whether `sslkey` or `sslcert` is set; whether the
effective key path exists and is a regular file; and whether the file begins with a recognized
OpenSSL encryption marker.

**What it cannot determine:** whether a key in a format it does not recognize is encrypted;
whether a key it reads as unencrypted is in fact encrypted by another means, because the marker
test inspects the file header and is **not** a cryptographic proof; whether libpq would pair the
configured certificate with a key at another path; whether a given OpenSSL build prompts instead
of failing; and whether the server would accept a client certificate at all.

Because none of that can be established with testable behaviour today, the policy is **refusal,
not detection**. No acceptance case exists: the only permitted configuration is one with no
client-key material in play. If a later task specifies a preflight check that positively
establishes the key cannot require a passphrase, that is a new owner decision (§15 item 18), not
a reading of this section.

**Verification status:** `NOT IMPLEMENTED` and `NOT TESTED`. The default-path resolution, the
refusal messages and the no-console behaviour need tests on the validated Windows host (§12,
§16 step 15).

**Scope of this section.** The `PGPASSWORD` variable is therefore **not** the proposed default.
It appears in this document only as a rejected option and as a fallback the owner may choose
explicitly. §5.8.1–§5.8.8 and §5.8.10 are the authoritative description of the four data items,
the secret-resolution sequence, the password-file rules, the SSL separation, the credential
modes, the child environment, the client-key rule and the refusal behaviour; §5.8.9 is a summary
and adds no rule of its own.

### 5.9 Restore-target authorization (Task 05A, extended by Task 05C — proposed, requires owner approval)

Comparing the target with the application and test DSNs is necessary but not sufficient. A
database with a different name is not thereby disposable: it may be a second application
database, a colleague's working copy, or a production instance that is simply not configured
in this environment.

The corrected policy is a set of cumulative gates. All must pass, in this order.

1. **Positive identification.** The target DSN must parse and produce a non-`None`
   `normalized_target_identity`. `None` (missing dbname or host, `hostaddr`/`service`
   rerouting, unparseable port) is a refusal, never a pass (FR-14).
2. **Protection of configured databases.** The normalized target must differ from the
   normalized identities of `ATTENDANCE_DATABASE_URL`, `ATTENDANCE_TEST_DATABASE_URL` and
   `ATTENDANCE_TIER2_CLEANUP_DATABASE_URL`. If any configured DSN cannot be normalized, the
   restore is refused (fail closed), matching the migration CLI.
3. **Allowlist membership (new).** The normalized `(dbname, host, port)` tuple must exactly
equal an entry in an owner-maintained disposable-target allowlist whose ownership, change
process, integrity and read rules are in §5.9.1, §5.9.2, §5.9.4 and §5.9.5. The allowlist:
   - is a plain text or JSON file whose path is passed with `--allowlist PATH` (a path is not
     a secret, so `argv` is acceptable here);
   - contains only normalized identities the owner has declared disposable;
   - is **not** created, edited, or inferred by either tool;
   - must not contain any entry equal to the application, test or teardown identity — the
     tool refuses to run if it does, so the allowlist can never authorize a protected target;
   - is a new mechanism: it does not exist in the repository today and needs owner approval.
4. **Host scope.** For the initial version the target host must be the local server token
   produced by `normalized_target_identity`. A remote target is refused unless the owner
   approves remote restore explicitly.
5. **Empty-target verification.** After connecting, the tool verifies the target's objects
   against the exact allowed set in §5.10.1. Any object outside that set, or any doubt, is a
   refusal.
6. **Operator confirmation.** The tool prints the sanitized identity as
   `dbname@host:port` and requires `--confirm-target dbname@host:port` with a byte-for-byte
   match. A mismatch is a refusal. `--dry-run` prints the same string and performs no
   restore.
7. **Exclusive-access precondition (new in Task 05B).** The tool refuses (exit 3) when
   `pg_stat_activity` shows another backend on the target (§5.10.2). Its output states that
   exclusivity is an operator precondition, not a guarantee.

No gate may be skipped, combined, or disabled by a flag. There is no `--force`, no
`--allow-non-empty`, no `--skip-checks`, and no environment variable that weakens these gates.
A missing allowlist file, an empty allowlist, an unreadable or malformed allowlist, an
allowlist that violates §5.9.2, or a duplicated or ambiguous entry is a refusal (exit 2), not
a warning.

#### 5.9.1 Allowlist ownership and authorization (Task 05B; rewritten by Task 05C)

**Administrative identity (Task 05C).** The allowlist is created, replaced and modified only
by a named administrative account, one that the operator uses for administration and never for
running the application or the backup/restore tools. The deployment owner authorizes that
account. No person is named here; the runbook names the account.

**Two required inputs (Task 05L).** §5.9.2 check 3 and check 9 compare against two values that
the tool must read: the **protected allowlist directory** and the **administrative identity
recorded for this deployment**. Both are deployment inputs that §15 item 16 must name. Until
that item is recorded the design defines no default for either, and a check that cannot be
performed is a refusal (§NFR-6), never a pass.

**Runtime identity.** The tools run as a different, less privileged account: the account that
runs the application and the tests. That account has **read-only** access to the allowlist and
no write access to its directory or to any parent directory in the protected chain.

**Are the identities distinct?** Yes, and the requirement is explicit: if the tool runs as the
same account that may edit the allowlist — including an administrator account used
interactively — then the allowlist is **not** an authorization source for that run. The tool
detects the case it can detect (the running identity owns the file, or the platform reports
write access for it) and refuses (§5.9.2 check 9). It cannot detect every administrative
equivalence, which is why the separation is a deployment requirement and an owner decision
(§15 item 12).

**How the separation is established.** On POSIX: a dedicated owner or group on the file and
its directory, with mode bits that deny group/other write and deny write to the runtime
account. On Windows: an access-control entry that grants the runtime account read and denies
write, delete, rename and take-ownership. Windows ACL creation and verification remain
`NOT VERIFIED` in this repository, so on Windows the tool refuses the restore rather than
accepting an administrative promise (§5.9.2 check 9, §5.9.3).

**Approval of changes.** Each change is approved by the deployment owner through the process in
§5.9.4. Neither tool can approve a change, and no option exists for that (`--add-target`,
`--approve-target` and equivalents are absent).

**Where the boundary actually comes from.** From the operating system's access control on the
file, its directory and the parent path — not from the file being outside the project tree.
Location helps, but a path the runtime account can rename or replace is not a boundary.

**Location.** The file lives outside the project tree, in an administrator-controlled
directory with a protected parent chain, and its path is recorded in the runbook. A path inside
the project tree requires explicit owner approval, because the application account can normally
write there.

**Tools never write it.** No create, append, repair, rewrite, normalize-in-place, temporary
copy, replace or delete. A run that needs an unlisted target stops and reports that the
owner must add it.

**Auditability.** Each change is a deliberate, reviewable owner action. §5.9.4 defines the
review record and the kept copy. No automated audit trail exists today, and none is claimed.

#### 5.9.2 Allowlist integrity checks (Task 05B; strengthened by Task 05C; check 10 aligned in Task 05D — fail closed, before any connection)

Each check below is a refusal (exit 2), not a warning, and each runs before any connection to
the target:

1. **Missing argument or missing file.** `--allowlist` is required; an absent file is a
   refusal.
2. **Unexpected file type.** A directory, device, FIFO, socket or other non-regular file is
   refused. On Windows a reparse point (symlink or junction) is refused; on POSIX a symbolic
   link is refused, including a symlinked parent component that changes the resolved path.
3. **Path resolution.** The path is resolved to an absolute real path first. A path that
   escapes its documented location through `..`, a symlinked component, or a relative path
   resolving outside the owner directory is refused.
4. **Empty or whitespace-only content** is refused.
5. **Malformed content.** A line that is not a valid normalized identity, an unknown field, a
   duplicate key, a trailing partial line, or invalid UTF-8 is refused. The parser is strict:
   one unacceptable line makes the whole file invalid.
6. **Duplicate or conflicting entries.** The same normalized identity twice, or one identity
   written in two representations that normalize to the same tuple, is refused.
7. **No usable entries.** Zero entries after parsing is refused (implied by 4 and 5, restated
   for clarity).
8. **Protected identity present.** Any entry equal to the normalized application, test or
   teardown identity makes the whole file invalid, and the tool refuses before it prints any
   target identity.
9. **Ownership and permission evidence (strengthened in Task 05C).** Each condition below is a
   refusal (exit 2):
   - the file is writable by group or others, or its directory (or a parent in the protected
     chain) is writable by group or others (POSIX `st_uid`, `st_gid`, mode bits);
   - the running identity **owns** the file, or the platform reports that the running identity
     can write, delete, rename, replace or take ownership of it, or of its directory, or of a
     parent in the chain. A POSIX group/other write-bit check alone is **not** enough, because
     the file's owner can always change it;
   - the file or directory owner is not the administrative identity recorded for this
     deployment, where the platform reports an owner;
   - the directory chain contains a component writable by the runtime identity.
   On Windows, a verified ACL is required for the same conclusion. This repository has no
   mechanism today that creates and then **reads back** that ACL from Python, so the Windows
   case is `NOT VERIFIED` and the tool **refuses the restore**. An administrative promise is not
   accepted in place of verification: restore does not run on Windows until an ACL mechanism is
   implemented and tested (§15 item 12).
   The expected owner and the protected directory that this check and check 3 compare against are
   the two inputs named in §5.9.1 and approved under §15 item 16 (Task 05L); the tool has no
   built-in default for either.
10. **Read failure or unstable content (rewritten in Task 05D).** An I/O error, a short read, or
    a file that ends before its reported length is refused. The content, its length and its
    SHA-256 come from **one** handle, opened once (§5.9.5 steps 1–3); the tool does not read
    the file twice and does not compare two reads. Immediately before use the path is rechecked
    against that handle's identity and metadata, and any difference is a refusal (exit 2). This
    check establishes only the facts listed in §5.9.5. It does not prove that no concurrent
    modification happened, and it does not close the replacement window after the recheck.

**Remaining limitation, stated plainly.** A plain file in a directory that the running
account can write is not an authorization boundary. If the deployment cannot guarantee that
the application and CLI account has no write access to the allowlist and its directory — and
Windows ACL verification is `NOT VERIFIED` today — the allowlist reduces the chance of an
accident but does not stop a deliberate attacker who already runs code as that account. That
limitation is **open**: the prerequisite is a secure administrative deployment mechanism
approved by the owner (§15 item 12). On Windows, and on any deployment where the checks in
check 9 cannot be completed, the tool refuses the restore instead of running with a weaker
guarantee. On POSIX the checks are reported, and the tool states which ones it could not
verify; a check it could not perform is a refusal, never a pass (§NFR-6).

#### 5.9.3 Identity matching (Task 05B)

- Comparison uses `src.db_target.normalized_target_identity` on both sides; never raw string
  comparison of two DSNs.
- The compared tuple is `(dbname, host, port)` exactly as that function returns it: `dbname`
  as written, `host` lower-cased with the four local aliases collapsed to `_local_server_`,
  and `port` as an integer with libpq's default 5432 applied.
- Nothing else is normalized. `dbname` is not lower-cased (connection database names are
  case-sensitive), a trailing dot is not stripped from a host name, and `db.example.com` and
  `db.example.com.` are not treated as equal. Different spellings do not match by accident.
- The allowlist stores exactly that tuple form, `dbname@host:port`, with `_local_server_` for
  the local server, so an entry compares byte-for-byte after normalization.
- `user` is excluded from identity: different credentials never make a different database, and
  a user name is never accepted as a tie-breaker.
- An identity that the function returns as `None` — missing `dbname` or `host`, `hostaddr` or
  `service` rerouting, unparseable or out-of-range port — is a refusal for the target and for
  any allowlist entry.
- The `--confirm-target` string is the same `dbname@host:port` text. It is an operator
  safeguard against a mistaken target. It is **not** proof that the target is safe, it is not
  an authorization mechanism, and it never replaces a gate.

#### 5.9.4 Allowlist change process (Task 05C — not implemented)

The owner performs each step; no tool in this repository performs any of them.

1. **Create or update away from the live path.** The administrator writes the new content to a
   new file in the same protected directory, with the final ownership and permissions set
   before the file is visible under the live name.
2. **Validate before promoting.** The administrator checks the same rules the tool checks
   (§5.9.2): regular file, no duplicates, no protected identity, every line a normalizable
   `dbname@host:port` identity.
3. **Replace atomically.** The file is replaced on the same volume in one operation
   (`os.replace` on POSIX; `ReplaceFile`/`MoveFileEx` with replace semantics on Windows), so no
   reader can see a partially written file. A truncate-and-rewrite of the live file is not
   permitted.
4. **Review and record.** The change is reviewed by the owner and recorded in a change log
   outside this repository: date, administrator, reason, added and removed identities, and the
   SHA-256 of the new file.
5. **Keep the previous copy.** The replaced file is retained as an administrative copy (for
   example `allowlist.previous`) in the same protected directory, for rollback and comparison.
   The tools never read this copy; only the live path is an authorization source.
6. **Detect change during a run.** If the file changes between the first read and the final
   recheck, the run is refused (exit 2) and the operator is told to confirm which version is
   current. The tool does not merge, retry or "use the newest".

These procedures are proposals. Nothing here is automated, and nothing is executed by Task 05C.

#### 5.9.5 Allowlist read integrity and TOCTOU (Task 05C; aligned with check 10 in Task 05D)

A single hash, or a single read, does not stop a time-of-check/time-of-use change. The design
orders the steps so the window is as small as the platform allows, and it states what is left
over. §5.9.2 check 10 and the steps below describe the **same** sequence; the earlier wording
in check 10 ("content that changes between two reads") meant this final recheck, not a second
content read.

**Five separate facts, not one "integrity check":**

- **Content integrity of the opened file** — the bytes validate against §5.9.2 checks 4–8 and
  §5.9.3, and their length and SHA-256 were computed from the same handle. A hash proves only
  what those bytes were; it proves nothing about the file at the path now.
- **Identity of the opened file** — device and inode, or volume serial and file ID, read from
  the handle and not from the path.
- **Path identity at the final recheck** — the path still resolves to that same identity, with
  the same size and modification time, immediately before use.
- **Residual replacement window after the recheck** — between the recheck and the first use the
  path could still be replaced. The tool alone cannot detect that.
- **Operating-system permission controls** — the runtime identity cannot create, rename,
  replace or delete the file or any component of its directory chain. This is what makes the
  residual window unavailable to that identity; it is a deployment prerequisite whose Windows
  verification is `NOT VERIFIED` (§5.9.1, §5.9.2 check 9).

1. **Open safely.** The path is resolved first, then the file is opened **without following
   links**: `O_NOFOLLOW` with `O_CLOEXEC` on POSIX; on Windows, a handle opened with reparse
   points not followed (`FILE_FLAG_OPEN_REPARSE_POINT`) and then checked to be a regular file.
   A link, junction or reparse point in the final component is a refusal, in addition to
   §5.9.2 check 2.
2. **Pin the opened object.** The tool reads the identity and metadata of the **open handle**,
   not of the path: device and inode on POSIX; volume serial and file ID on Windows. It also
   takes size, modification time and, where available, the owner and permission data.
3. **Read from that handle.** The content, its length and its SHA-256 come from the same handle.
   The file is read once; no second open is used to validate the first.
4. **Validate content.** §5.9.2 checks 4–8 and §5.9.3 matching run on that content.
5. **Recheck before use.** Immediately before the connection, the tool re-stats the path and
   compares device/inode (or file ID), size and modification time with step 2. A difference is
   a refusal (exit 2).
6. **Keep the identity, not just the name.** After the recheck, the restore uses the already
   validated identity and the already validated allowlist content. It does not re-read the
   file later in the run.

**What this guarantees:** the content the tool validates is the content of the object it
opened, and that object was still at the path at the recheck. A replacement after the recheck
(the fourth fact above) is not detectable by the tool alone, and no hash or single read is
claimed to detect every concurrent modification. The TOCTOU race is reduced, not eliminated.

**What remains a deployment prerequisite:** protection of the directory (and its parents) so
that the runtime identity can neither replace nor redirect the file (§5.9.1, §5.9.2 check 9).
With that protection the remaining window is not available to the runtime identity. Without it,
TOCTOU cannot be excluded, and the restore is refused rather than described as safe. Windows
handle-identity behaviour is `NOT VERIFIED` here, so Windows restore stays refused until it is
tested.

### 5.10 Empty restore target and isolation (Task 05B; isolation position restated in Task 05E — proposed, requires owner approval)

#### 5.10.1 Definition of an acceptable empty target

A newly created PostgreSQL database is not empty in the raw object sense: it always contains
the system catalogs, the `public` schema and the `plpgsql` extension. "Zero objects" would
therefore reject a legitimate fresh database. The acceptable object set is enumerated.

**Allowed in the target — nothing else:**

- System schemas `pg_catalog`, `information_schema`, `pg_toast`, and their objects.
- The `public` schema itself, with no objects inside it.
- The `plpgsql` extension, which PostgreSQL installs by default and requires.
- Default privileges, default tablespaces, and the database's own `pg_database` row.

**Refusal conditions. Any one is a refusal before the restore starts: exit 2 for every
condition below except the last, which is exit 3 (contention, §5.10.2):**

- Any relation in a non-system schema: table, partitioned table, view, materialized view,
  foreign table, sequence, index other than a system index, or composite type.
- Any non-system schema other than `public`.
- Any object inside `public`.
- Any installed extension other than `plpgsql`.
- Any large object (`pg_largeobject_metadata` not empty).
- Any application table by name, with or without rows: `users`, `sessions`, `employees`,
  `schema_version`.
- "Tables exist but are empty" — refused, because a non-system table exists. An empty table
  is not an empty database.
- Any event trigger, publication, subscription, or logical replication slot on the database.
- The target is `template0`, `template1` or `postgres`, or its `pg_database.datistemplate` is
  true.
- The target cannot be enumerated: a query error, a missing privilege, a statement timeout, or
  an unreadable catalog is a refusal, never a pass.
- Another backend is connected to the target — **exit 3**, not exit 2 (§5.9 gate 7, §5.10.2).

The check runs as one read-only `REPEATABLE READ` snapshot so all catalog reads agree. It takes
no lock on any user object, and it creates nothing.

#### 5.10.2 Isolation from concurrent clients

A successful emptiness check is a point-in-time observation. Another session can create a
table between the check and `pg_restore`. PostgreSQL offers no supported mechanism that gives
one session exclusive write control over a whole database for a multi-statement restore
window; `pg_restore --single-transaction` makes the restore atomic but does not stop other
sessions from writing. This design therefore does **not** claim that a query, a confirmation
prompt, or an application-level check removes the race.

Required precondition (owner administrative step, verified where the platform allows):

1. The owner provisions a **fresh** database for the restore and keeps it unused: no
   application connection string points at it and no test or colleague session uses it.
2. The owner runs `REVOKE CONNECT ON DATABASE <target> FROM PUBLIC` and grants `CONNECT` only
   to the restore role, so an unrelated role cannot attach. This is defence in depth, not a
   guarantee: the database owner and superusers can still connect.
3. Immediately before the restore the tool queries `pg_stat_activity` for other backends on
   the target and refuses with exit 3 (contention) if any are present.
4. The tool states in its output that exclusivity is an operator precondition, not a
   guarantee.

**Residual limitation.** A session that connects after step 3, or during `pg_restore`, is not
detected. A target damaged by that interference is preserved, not repaired. Automatic
cleanup, retry, drop or recreate stay prohibited (FR-7, FR-14, §5.10.3).

**Unresolved prerequisite (§15 item 13) — no real-target safety claim.** No evidence available
today shows a supported mechanism that gives one session exclusive write control over a
database for a multi-statement `pg_restore`. The Task 05E position is strict: **no real-target
restore safety claim is permitted until the owner approves an isolation approach and
controlled testing validates that approach.** The administrative precondition above does not
become a safety claim by being documented, and the tool never upgrades it into one.

The five elements are separate and are not substitutes for each other:

| # | Element | What it establishes | What it does not |
|---|---|---|---|
| 1 | Empty-target validation (§5.10.1) | The object set is acceptable at the snapshot | That the target stays empty |
| 2 | `REVOKE CONNECT ON DATABASE ... FROM PUBLIC` | An unrelated role cannot attach by default | That the database owner or a superuser cannot attach |
| 3 | `pg_stat_activity` check | No other backend was present when the check ran | That a backend cannot connect afterwards |
| 4 | Operational isolation of a disposable instance | The instance is reachable only by the restore process, for this operation | Anything about a shared instance |
| 5 | Evidence that other clients cannot modify the target during the restore | The actual safety property | — |

Elements 1–3 are checks the tool performs. Element 4 is a deployment property. Element 5 is
evidence, and it exists only when 1–4 are combined and tested. A check, a prompt or a grant
never produces element 5 on its own, and the design does not claim that `REVOKE CONNECT` or the
activity check removes the race between the check and `pg_restore`.

**Preferred design.** The restore runs against an isolated disposable PostgreSQL instance,
bound to loopback on a verified-unused port, started for this operation, and reachable only by
the restore process (the Task 03 pattern). The connection restrictions and the activity check
stay as additional defence in depth, not as replacements.

**If that guarantee cannot be established** for a run, the tool refuses the operation (exit 2,
isolation not established) or the restore stays explicitly unapproved for real-target use. Until
§15 item 13 is decided and validated, every restore on a real target is **PRODUCTION USE NOT
AUTHORIZED** (§5.12).

#### 5.10.3 Failure behavior (unchanged, restated)

No `DROP DATABASE`, no `DROP SCHEMA`, no `TRUNCATE`, no deletion of application rows, no
`CREATE DATABASE` rollback, no force or overwrite flag, and no automatic cleanup of a
partially restored target. After a failed or interrupted restore the tool reports the target
as possibly partial and stops. The operator must assess the target and provision a new clean
target before another attempt. The used target stays on the allowlist until the owner removes
it; the tools never edit the allowlist.

### 5.11 Backup artifact immutability (Task 05B — proposed, requires owner approval)

The earlier draft contained an `--overwrite` argument that "allows writing into an existing
non-empty destination", while other sections said a completed artifact is never overwritten
and a collision is rejected. Both rules cannot hold. The corrected policy:

1. A completed backup artifact — the dump plus its manifest — is **immutable**.
2. An existing artifact is **never overwritten, replaced or merged**. There is no
   `--overwrite` and no `--force`, and no environment variable permits writing into a
   non-empty destination.
3. `--destination` must be absent when the backup starts. An existing path is refused (exit 2)
   whatever it holds — an empty directory, a completed backup, a staging directory from an
   earlier run — and nothing inside it is touched. Publication creates the destination
   (§7.5.2).
4. Unique names are the supported way to keep several backups: one directory per backup,
   named by the operator or by a documented timestamp scheme, for example
   `backups/attendance-2026-12-09T101500Z/`.
5. The tool writes into a staging directory it creates for this run — a sibling of the
   destination in the destination's parent directory, for example `.incomplete-<random>` — and
   publishes it with one directory-level rename, only after verification — under Option A only
   after every step of §7.4 succeeded (§7.5.2). Publication fails rather than overwrites when the
   destination path exists, and the staging directory is never on a different volume.
6. A staging directory left by a **previous, interrupted** run is never adopted, deleted or
   reused: the tool refuses (exit 2) and reports its path so the operator can inspect and
   delete it deliberately.
7. On its own failure the tool removes only the files it created in this run and never publishes
   a manifest. A manifest may exist inside this run's staging directory, but a published
   manifest exists only after a successful publication, so an incomplete backup is never
   mistaken for a complete one, and a cleanup failure is reported rather than hidden (§7.5.1,
   §7.5.3).
8. A future overwrite capability, if the owner wants one, is a separate owner decision
   (§15 item 14) and is not part of this design.
9. **Immutability applies at every level; item 14 confirms the retention-time policy
   (Task 05N).** Rule 1 covers every completed artifact, including one that level L2 publishes
   into its disposable destination and the run then removes (§5.12.1). That artifact is never
   modified between publication and removal, and rules 2, 3 and 6 hold at L1 to L4 alike, so no
   level has an overwrite path. §15 item 14 asks the owner to confirm that completed artifacts
   stay immutable where they are **retained**, and whether a future overwrite or pruning
   capability is wanted. That question can arise only where an artifact is kept, which is level
   L3 and above. Item 14 is therefore a prerequisite of stage A2 and not of a run that retains
   nothing — and that is not an exemption: an L2 artifact is immutable while it is published.

### 5.12 Implementation authorization tracks (Task 05E — approved for stage A1a / level L1 only; every other stage needs owner approval)

§15 previously said that implementation must not begin until every owner decision is resolved,
while §18 said the backup tool could be built and tested on synthetic data. Both cannot govern.
Task 05E separates the two tracks. Task 05G adds the levels that separate synthetic-only work
from real-data work (§5.12.1). **The only authorized work is stage A1a at level L1 (owner decision 2026-12-10), implemented and
technically verified with the documented findings of Task 06A-F, and its owner acceptance is
pending (Task 06A-G), and no other level is authorized.** Verification adds no scope, and an
accepted L1 foundation would still not be a backup operation or production readiness.

**Status labels used in this section.** They describe the framework; this document applies none
of them.

| Label | Meaning |
|---|---|
| NOT AUTHORIZED | The activity may not start |
| OWNER DECISION REQUIRED | A named decision in §15 must be recorded first |
| AUTHORIZED FOR SYNTHETIC-DATA DEVELOPMENT ONLY | Coding and offline tests on synthetic data may run; no real data; no production claim |
| AUTHORIZED FOR CONTROLLED VALIDATION | A disposable loopback-only instance may be used under the Task 03 discipline |
| PRODUCTION USE NOT AUTHORIZED | The tool must not be used on real data or on a real target |

#### 5.12.1 Authorization levels (Task 05G)

Four levels separate synthetic work from real-data work. They are cumulative: a higher level
includes the lower one. **Only level L1, for stage A1a, is authorized (2026-12-10); its implementation is technically
verified with the documented findings of Task 06A-F, and owner acceptance is pending (Task
06A-G). No other level is authorized, and this document applies none of them.**

| Level | Activity | Database | Destination | Encryption decision needed |
|---|---|---|---|---|
| **L1 — synthetic-only development** | coding and offline unit tests | none: no connection and no subprocess that connects | none: no artifact is written or retained | No — item 1 is not a prerequisite |
| **L2 — synthetic-data controlled validation** | running the tool against a disposable synthetic database | one disposable, loopback-only instance with synthetic data only, under the Task 03 discipline | a disposable destination directory the tool publishes into and the run removes; nothing is copied elsewhere, retained or moved off the host (Task 05L) | No — item 1 is not a prerequisite |
| **L3 — real application metadata backup** | a backup of the real metadata database | the application database | an owner-approved restricted destination | **Yes** — item 1, plus item 2 under Option A |
| **L4 — production-capable backup operation** | scheduled or operator production use | the application database | the approved destination, with retention | Yes, plus the operational decisions |

Rules:

- **L1 and L2 never touch real data.** They exclude real application metadata, employee
  information, credentials, production databases and production backup destinations. A
  disposable database that carries copied real records is real data and is refused.
- **L1 and L2 do not authorize a real-data backup.** Neither level grants any part of L3 or L4,
  and the encryption decision stays open while they run.
- **L2 needs its own explicit authorization.** A general synthetic-data authorization does not
  cover a validation run. Each run needs a recorded owner authorization that names the
  disposable instance, and it uses a database whose objects are synthetic only.
- **A retained artifact needs L3 and the encryption decision.** Under Option A an artifact
  written outside a protected temporary location must be encrypted, so no artifact from L1 or L2
  is retained. Under Option B a retained artifact needs the recorded written acceptance. While
  neither option is selected, L1 and L2 artifacts are destroyed at the end of the run.
- **L1 is not automatically authorized.** Level L1 needs its own explicit owner authorization
  recorded under §15 item 19. It needs no other item in §15, no encryption decision and no
  further approval. That is all the phrase "L1 needs no §15 item" means: no additional
  prerequisite beyond the item 19 authorization. It never means that L1 is authorized, that
  publishing this document is approval, or that silence is consent (§5.12.2).
- **An L1 authorization unlocks only L1.** A recorded A1a/L1 authorization does not authorize
  stage A1b, level L2, L3 or L4, and it does not authorize any Track B stage. Every later stage
  needs its own recorded authorization (§5.12.2, §15 item 19).
- **The labels are not approvals.** No level is applied without an explicit owner decision
  (§15 item 19). No level other than L1 at stage A1a is authorized today.

#### 5.12.2 Level L1 authorization and minimum prerequisites (Task 05H; corrected by Task 05I)

**The authorization prerequisite.** Stage A1a at level L1 needs one owner decision: an explicit
authorization recorded under §15 item 19 that names stage A1a and level L1. It needs no other
item in §15 and no encryption decision.

**The current status: `AUTHORIZED FOR SYNTHETIC-DATA DEVELOPMENT ONLY`, for stage A1a at level
L1 only (recorded 2026-12-10); the implementation is technically verified with the documented
findings of Task 06A-F, and `VERIFIED — A1a/L1 — OWNER ACCEPTANCE PENDING`.** §15 item 19
records the authorization, and the Task 06A-G ledger entry records that acceptance is pending.
Both cover stage A1a only:
A1b, A2, A3, A4 and every Track B stage remain not recorded and not authorized. The wording
"L1 needs no §15 item" that Task 05H used is corrected here. It meant
that L1 needs no prerequisite beyond the item 19 authorization. It never meant that L1 is
authorized by itself, and it did not mean that publishing or reviewing this design, or silence
from the owner, is approval.

| L1 requirement | Status |
|---|---|
| Explicit owner authorization for stage A1a at level L1, recorded under §15 item 19 | **Recorded 2026-12-10 — stage A1a / level L1 only** |
| Any other §15 item | None |
| Encryption option (item 1) or encryption mechanism and verification (item 2) | None |
| Credential mechanism (item 5) and child environment (item 17) | None at L1; both are required at L2 |
| A recorded per-run authorization naming a disposable instance | None at L1; required at L2 |

Task 05G made §15 items 5 and 17 prerequisites of stage A1a. Item 5 approves the mechanism that
carries a password to `pg_dump` or `pg_restore`. Item 17 approves the exact variable set a child
process receives. Both concern a real subprocess and a real secret. An offline stage creates no
password file for a real credential, starts no subprocess and handles no secret, so neither
decision gates it. Task 05H therefore removes them from L1 and keeps them at L2 and above.

**What L1 permits — only these activities:**

- Writing the backup module code: argument parsing, path checks, the sanitized-output helpers,
  the manifest object and the exit-code table.
- Unit tests with synthetic values, in a temporary directory the test itself creates.
- Offline assertions on constructed values: an argument vector that is asserted to hold no
  secret, an environment mapping that is built and inspected, a manifest object that is written
  to a test directory and parsed back, and a refusal table.
- A unit test that writes a synthetic placeholder value to a test-owned file to exercise the
  password-file format or its removal path, provided the value is fixed, no real credential is
  read, and no subprocess is started. Such a test is not evidence that the mechanism of §5.8.3 is
  approved, and it does not replace §15 item 5.

**What L1 does not permit — each needs its own recorded authorization:**

- A connection to any PostgreSQL instance, local or remote.
- A call to `pg_dump`, `pg_restore` or any encryption tool as a subprocess.
- Creation of a password file, a target file or an allowlist for a run that could reach a
  database, or with a real value taken from `ATTENDANCE_DATABASE_URL` or a target source.
- Any artifact or manifest that describes a real database, and any retained artifact at all.
- Any claim that a mechanism works. Level L1 code is `NOT TESTED` against a real subprocess.

**Why items 5 and 17 move to L2.** L2 is the first level that starts a real subprocess with a
real credential, so it is the first level where the handoff mechanism and the child environment
take effect. Stage A1b now names both items and item 20, because the L2 run validates the
publication boundary of §7.5.2 (Task 05L). Level L3 keeps every L2 prerequisite, because stage
A2 requires A1b complete, and adds item 1, plus item 2 under Option A; stage A2 also needs
item 20 for its own publication step and the immutability confirmation of item 14, because a
completed artifact is retained only from L3 (§5.12; Task 05M, clarified in Task 05N). Level L4
keeps every L3 prerequisite and adds items 7–11. Nothing in L2, L3 or L4 is weakened by this
change.

**Track B prerequisite scope.** Every prerequisite in the Track B table is a prerequisite of stage
B1 when its row names no later stage, because a restore writes to a database and every gate is part
of the code under test. The version range (item 10) is required at every Track B stage, because
the version gate of §8.2 is part of that code. The role and grant export decision (item 11) is
required at stage B3 only, because only a real-target restore into a fresh cluster depends on it
(§5.7; Task 05O). Level L1 in §5.12.1 bounds the data and the artifacts a run may touch; it does
not mean that every activity labelled L1 is free of owner decisions. An A1a/L1 authorization under §15 item 19 does
not authorize any Track B stage. No stage and no level is authorized by this task.

#### Track A — backup CLI (`tools/db_backup.py`)

| Stage | Level | Prerequisite decisions | Proposed label today |
|---|---|---|---|
| A1a — synthetic-only coding and offline tests, no database connection, no subprocess and no credential | L1 | **§15 item 19 only** — an explicit owner authorization naming stage A1a and level L1; no other item and no encryption decision; the L1 boundaries of §5.12.2 apply | AUTHORIZED FOR SYNTHETIC-DATA DEVELOPMENT ONLY — implemented and technically verified with documented findings (Task 06A-F, 2026-12-10), owner acceptance pending (Task 06A-G, 2026-12-11) |
| A1b — controlled validation against a disposable synthetic database | L2 | A1a complete, plus §15 items 5, 17 and 20 (the publication mechanism must be approved before the boundary of §7.5.2 is validated), plus a recorded owner authorization for the run, a disposable loopback-only instance, and a disposable destination the run removes | NOT AUTHORIZED |
| A2 — handling real application metadata | L3 | A1b complete, so items 5, 17 and 20 stay in force, plus the encryption decision (item 1) and, if Option A, its mechanism and verification procedure (item 2), plus an owner-approved restricted destination (§5.2, §15 item 1), plus the immutability confirmation of item 14 for retained artifacts (Task 05L; Task 05N) | NOT AUTHORIZED |
| A3 — a backup represented as production-capable | L4 | A2 complete, plus items 7, 8, 9, 10 and 11, plus host evidence for §5.8.8 | NOT AUTHORIZED |
| A4 — backup operations production-ready | L4 | A3 complete, plus recorded validation evidence and owner acceptance | NOT AUTHORIZED |

Track A does not need items 3, 4, 6, 12, 13, 15, 16 or 18. A backup never writes to a database
and never reads the allowlist, so no stage needs item 3 or item 12. Items 4, 6 and 13 do not
apply to it, including at level L2, which connects to a disposable database only. Item 20 is a
prerequisite of stages A1b and A2, and item 14 of stage A2 (Task 05L); before Task 05L no stage
listed them, while §16 step 3 already required the publication validation of §7.5.2. Items 15 and
18 are prerequisites of every Track B stage only (Task 05N): the backup path refuses any client
key and any `sslpassword` before the child starts (§5.8.6, §5.8.10), so that refusal needs no
owner decision, and no Track A level names either item.

#### Track B — restore CLI (`tools/db_restore.py`)

Stricter, because a restore writes to a database. **Every item below is a prerequisite of a Track
B stage, and no Track A stage unlocks any of them.** An item is a prerequisite of stage B1 unless
its row names a later stage (Task 05O).

| Prerequisite | Decision |
|---|---|
| Target authorization | §15 item 3 (allowlist mechanism, format and location) |
| Target source | §15 item 4 (the `ATTENDANCE_RESTORE_TARGET_DATABASE_URL` name, or the target-file choice) |
| Allowlist administration and integrity | §15 item 12 |
| Administrative identity separation | §15 item 16 |
| Credential handling | §15 item 5 |
| Restore isolation | §15 item 13, then validated by controlled testing |
| Empty-target validation demonstrated | §15 item 6, plus §16 step 12 against a real PostgreSQL 18 database |
| Client-key policy | §15 items 15 and 18 |
| Child environment | §15 item 17 |
| Version compatibility | §15 item 10 (supported PostgreSQL version range). The version gate of §8.2 compares the manifest's server major version with the target's and refuses a mismatch (exit 7, §5.6). Required at every Track B stage: stage B1 codes and tests the gate, and stages B2 and B3 run it (Task 05O) |
| Role and grant export | §15 item 11. Stage B3 only: the dump holds no role or grant, so a real-target restore into a fresh cluster needs the decision on a separate role/grant procedure (§5.7). Stages B1 and B2 do not need it (Task 05O) |
| Windows restore | Prohibited while Windows ACL and handle verification are `NOT VERIFIED` (§5.9.1, §5.9.2 check 9, §5.9.5) |

| Stage | Prerequisite | Proposed label today |
|---|---|---|
| B1 — coding and offline tests (L1) | Every prerequisite above except item 11, which stage B3 adds (Task 05O) | NOT AUTHORIZED |
| B2 — controlled validation on a disposable loopback instance (L2) | B1, plus approved isolation and demonstrated empty-target validation | NOT AUTHORIZED |
| B3 — restore on a real target (L3 and L4 equivalent) | B2, plus §15 item 11 (role and grant export), plus validated isolation evidence and owner acceptance | PRODUCTION USE NOT AUTHORIZED |

**Nothing in this section authorizes work.** Track A completion does not imply Track B, and no
level of §5.12.1 unlocks a Track B stage that the table above does not name. No label is applied
without an explicit owner decision recorded in §15 (item 19). A record for stage A1a covers only
stage A1a; stage A1b and every Track B stage need their own record.

#### 5.12.3 How a recorded authorization is applied (Task 05L)

The authorization of §5.12.2 is an **owner record**. The owner approved on 2026-12-10 that the
record is a **process control outside the tools**, and that model governs both tools (Task 05M).
Neither tool has an authorization-level input today, and no tool technically enforces the ledger
authorization.

- Neither tool has an argument, an environment variable, a configuration value or a file that
  declares a level or a stage. Neither tool reads the acceptance ledger. There is no
  `--authorization-level` and no equivalent, and none may be added without a new owner decision
  (§15 item 19).
- The operator starts a run only when a record covers the stage and the level the run operates
  at. That obligation is the control, and the tool cannot verify that it was met.
- If a run starts without a covering record, the technical boundaries of its level still hold —
  at L1, the boundaries of §5.12.2 — but the run is not authorized and its output is not
  authorization evidence.
- Exit 2 covers only refusals the tool can establish technically (§11). "Not permitted by the
  recorded authorization level" is not one of them, so Task 05L removes that clause from §11 and
  corrects the matching test row in §12.
- A tool-enforced, owner-controlled level input is **not designed**. Whether to add one, and how
  it would be protected from an operator granting the level to itself, is part of §15 item 19 and
  stays an owner decision.
- So §15 item 19 had two possible answers: the process control, or a tool-enforced,
  owner-controlled input that does not exist yet. The owner selected the process control on
  2026-12-10, so a run is authorized only by the owner's record and not by the tool. A
  tool-enforced level input remains a separate owner decision and is not designed.

---

## 6. Owner decision register

| Decision | Proposed default | Evidence | Status |
|---|---|---|---|
| Retention policy | 7 daily / 4 weekly / 3 monthly; no pruning | Proposed policy | Requires owner confirmation |
| Encryption approach | **Option A (mandatory) or Option B (deferred with written acceptance)** — no default chosen | §5.2 | **REQUIRES OWNER DECISION** |
| Encryption mechanism/dependency (only if Option A) | None proposed; the owner must approve the mechanism, its dependency and the verification procedure for the final encrypted artifact | No existing dependency | **REQUIRES OWNER DECISION** |
| Option A ordered sequence | Dump, plaintext archive validation, encryption, verification of the encrypted artifact, SHA-256 and size of the retained artifact, manifest, promotion; verification failure fails closed (§7.4) | §7.4 (new in Task 05G) | **REQUIRES OWNER APPROVAL — verification procedure is part of item 2** |
| Manifest encryption fields | Only what the selected policy requires: the policy record, whether encryption was applied and verified, and the approved mechanism identifier; no secret; no universal `encrypted: false` (§7.3) | §5.2, §7.3 | **REQUIRES OWNER DECISION — follows §15 item 1** |
| Scheduling | Manual CLI initially | Proposed scope | Requires owner confirmation |
| Offsite storage | Prohibited until encryption is accepted | Proposed scope | Requires owner confirmation |
| Dump scope | Full metadata DB; excludes file-level artifacts | Architecture evidence | Requires owner confirmation |
| Version policy | PostgreSQL 18.x only; cross-major prohibited | Task 03 evidence (18.6) | Requires owner confirmation |
| Roles/grants handling | Separate procedure; not in initial dump | PostgreSQL recovery analysis | Requires owner confirmation |
| Restore target | Empty database only; no override | Safety requirement | Requires owner confirmation |
| Restore authorization | Allowlist + identity confirmation + empty-target check + exclusive-access precondition | §5.9 (new mechanism) | **REQUIRES OWNER APPROVAL** |
| Target DSN source | Environment variable or target file; never `argv` | §5.8 | **REQUIRES OWNER APPROVAL** |
| Credential handoff | Temporary restricted libpq password file via `PGPASSFILE`; secret read from the original source only | §5.8.1–§5.8.4 (new mechanism) | **REQUIRES OWNER APPROVAL** |
| Allowlist file format and location | Plain text/JSON normalized identities; owner-maintained | §5.9 (new mechanism) | **REQUIRES OWNER APPROVAL** |
| Allowlist ownership and change process | Owner-only administrative edits outside both tools; no CLI write path | §5.9.1 (new mechanism) | **REQUIRES OWNER APPROVAL** |
| Allowlist integrity verification | Fail-closed file-type, path, content, duplicate, protected-entry and permission checks; Windows ACL `NOT VERIFIED`, so restore is refused there until a verified mechanism exists | §5.9.2 (new mechanism) | **REQUIRES OWNER APPROVAL — Windows restore refused** |
| Allowlist identity separation | Administrative identity edits the file; the tool identity has read-only access and cannot replace, rename, delete or redirect it (§5.9.1) | Safety requirement (new in Task 05C) | **REQUIRES OWNER APPROVAL — mechanism does not exist today** |
| Allowlist TOCTOU handling | Open without following links, pin the opened file's identity, validate content from that handle, recheck metadata (§5.9.5; §5.9.2 check 10 describes the same sequence) | Safety requirement (new in Task 05C, aligned in Task 05D) | **REQUIRES OWNER APPROVAL — no implementation evidence** |
| Allowlist read-integrity wording | One read from one pinned handle, then a path identity and metadata recheck; no claim that a hash detects every concurrent modification (§5.9.2 check 10, §5.9.5) | Internal consistency correction (Task 05D) | **REQUIRES OWNER APPROVAL — no implementation evidence** |
| SSL credentials | Database password and `sslpassword` handled separately; a target that requires `sslpassword` is refused (§5.8.6) | No existing mechanism in the repository | **REQUIRES OWNER DECISION — no `sslpassword` mechanism proposed** |
| SSL client keys | **No client key is accepted in the initial version:** `sslpassword` (empty or not), `sslkey` or `sslcert` set, or a default key file present while `sslkey` is unset is exit 2; an absent encryption marker is never accepted as proof (§5.8.10) | No preflight check can establish that a key cannot ask for a passphrase; no test evidence in the repository | **REQUIRES OWNER DECISION — refusal policy proposed, no mechanism** |
| Child-process environment | Empty base plus an explicit variable allowlist; all `PG*` variables removed (§5.8.8) | libpq environment fallback documented by PostgreSQL | **REQUIRES OWNER APPROVAL — needs host verification** |
| Restore isolation | No real-target safety claim until the owner approves isolation and controlled testing validates it; preferred design is an isolated disposable instance reachable only by the restore process; otherwise refuse or stay unapproved | §5.10.2 (new mechanism, restated in Task 05E) | **UNRESOLVED — owner must choose an approach; real-target restore NOT AUTHORIZED** |
| Empty-target definition | Enumerated allowed object set (system catalogs, `public` schema with no objects, `plpgsql`) | §5.10.1 (new in Task 05B) | Requires owner confirmation |
| Completed backup artifacts | Immutable; non-empty destination refused; no overwrite option | §5.11 (new in Task 05B) | Requires owner confirmation |
| Implementation authorization | Two independent tracks (backup, restore) with separate prerequisites; only Track A stage A1a at level L1 is authorized (2026-12-10), implemented and technically verified with documented findings (Task 06A-F) and pending owner acceptance (Task 06A-G), and every other stage needs its own decision | §5.12 (new in Task 05E); A1a/L1 recorded in Task 06A; implementation verified in Task 06A-F; owner acceptance pending (Task 06A-G) | **PARTIALLY AUTHORIZED — A1a / L1 only, implemented and technically verified, owner acceptance pending; every other stage requires an owner decision** |
| Synthetic-data authorization boundary | Four levels: L1 synthetic-only development, L2 controlled validation on a disposable synthetic database, L3 real metadata backup, L4 production-capable operation; L1 and L2 need no encryption decision and neither authorizes real data; L1 needs the §15 item 19 owner authorization and no other item | §5.2, §5.12.1 (new in Task 05G), §5.12.2 (new in Task 05H, authorization rule clarified in Task 05I) | **PARTIALLY RECORDED — stage A1a / level L1 authorized 2026-12-10; no other level authorized** |
| Manifest lifecycle | A manifest is staged, published or abandoned; it is evidence of a completed backup only after publication with its artifact, and no field acts as a completion marker | §7.5.1 (new in Task 05H) | **REQUIRES OWNER APPROVAL — no implementation evidence** |
| Backup publication boundary | One directory-level rename of a verified staging directory on the same volume; the destination must not exist; atomic visibility is a design requirement, while durability, cleanup success and recovery from an ambiguous outcome are not claimed | §7.5.2 (new in Task 05H) | **REQUIRES OWNER APPROVAL — platform rename behaviour `NOT VERIFIED`** |
| Backup destination approval (Task 05L) | Levels L3 and L4 require an owner-approved restricted destination; the approval is recorded as part of §15 item 1 and is not a separate register item | §5.2, §5.12.1, §15 item 1 | **REQUIRES OWNER DECISION — attached to item 1** |

No decision other than the stage A1a / level L1 authorization is marked APPROVED (§15 item 19, 2026-12-10). All other rows are proposals.

---

## 7. Backup CLI design

**Proposed path:** `tools/db_backup.py`

### 7.1 Arguments

| Argument | Required | Description |
|---|---|---|
| `--destination DIR` | Yes | Explicit backup destination directory |
| `--label TEXT` | No | Optional human-readable label recorded in the manifest |
| `--dry-run` | No | Validate configuration and target without dumping |
| `--json` | No | Emit machine-readable summary |

No argument accepts a DSN, user, or password. There is **no** `--overwrite`, no `--force`,
and no option that permits writing into a non-empty destination: a completed artifact is
immutable (§5.11). To keep several backups, use a new directory for each one.

### 7.2 Design

- **Configuration and DSN resolution:** read `ATTENDANCE_DATABASE_URL` via
  `src.config.load_settings()`; refuse if unset (exit 2). No default DSN, no `argv` DSN.
- **Backup destination validation:** the destination must be an explicit, absolute or
  project-relative path; the tool refuses a destination that is empty/unset, resolves to
  the project root or `DATA_DIR`, or escapes via `..`/symlink (§9). The destination is the
  directory that publication creates (§7.5.2), so it must not exist at the start: an existing
  path is refused (exit 2) whatever it holds — an empty directory, a completed backup, a
  manifest, a staging directory from an earlier run (§5.11 items 3 and 6). The tool creates nothing
  at the destination path before publication, and its parent directory must already exist.
- **Database target validation:** parse the DSN with `src.db.parse_dsn`; record dbname/host/port
  only. Refuse if the DSN is missing, malformed, or ambiguous (exit 2).
- **PostgreSQL client executable discovery:** locate `pg_dump` on `PATH` (and a configured
  override env var, e.g. `PG_DUMP_PATH`, if the owner approves). Fail with a clear, sanitized
  message if not found (exit 2).
- **Secure credential handling:** the DSN is read from `ATTENDANCE_DATABASE_URL` into a local
  variable (data item 1), never into settings, a log or a manifest. The sanitized mapping comes
  from `src.db.parse_dsn` (data item 2). The database password is read separately from item 1
  (§5.8.2) and written to a protected temporary libpq password file (§5.8.3), which reaches
  `pg_dump` only through `PGPASSFILE`. The mode is fixed before the subprocess starts: M1 or M2
  (§5.8.7). A DSN that carries `sslpassword` is refused (exit 2), because no supported
  mechanism supplies it (§5.8.6). Any client-key configuration is then refused under §5.8.10
  before `pg_dump` starts: `sslkey`, `sslcert` or `sslpassword` set (empty or not), or an unset
  `sslkey` that resolves to an existing default key file. The database password is never used as
  a key passphrase. The `pg_dump` argument vector carries a password-free conninfo
  built from item 2 with `password` and `sslpassword` removed, and the child environment is
  built from an empty base (§5.8.8).
- **Backup format:** custom format (`-Fc`) by default for compactness and parallel restore;
  directory format (`-Fd`) as an option for very large databases.
- **Encryption (conditional — Task 05F):** the tool implements the owner's selected policy and
  never chooses one.
  - **If Option A is selected:** every artifact must be encrypted with the owner-approved
    mechanism before it leaves the approved protected temporary location. An unencrypted
    completed artifact is never written outside that location. If the approved mechanism is
    unavailable or fails, the backup fails closed (exit 5): there is no fallback to an
    unencrypted artifact. The final encrypted artifact is then verified with the approved
    verification procedure, and a verification failure also fails closed (exit 6). No artifact
    is described as protected or encrypted until encryption has been applied **and** verified.
    §7.4 fixes the whole order.
  - **If Option B is selected:** the tool may write an unencrypted artifact, but only to a local
    destination the owner has approved as restricted, and only after the owner records written
    acceptance before any non-synthetic data is used. The manifest records `encrypted: false` for
    that artifact. The tool does not describe the artifact as encrypted, protected, or encrypted
    at rest. Offsite, removable-media, cloud and network-share storage stay prohibited.
  - **If neither option is selected:** the decision is unresolved, the tool assumes neither
    policy, and no real application metadata backup is authorized (§5.2, §5.12). A separate
    synthetic-data authorization is not permission to back up real data, and levels L1 and L2
    retain no artifact (§5.12.1).
  - This design names no encryption library, command, dependency or key-management mechanism.
    Option A needs the separate owner decision in §15 item 2.
- **Temporary-file handling:** dump and encrypt inside a staging directory that this run creates
  as a sibling of the destination, then publish that directory with one rename after
  verification (§7.5.2). Publication fails rather than overwrites when the destination exists,
  and it is not attempted when the staging directory and the destination are on different
  volumes. On interruption only this run's files are removed, no partial artifact is reported as
  complete, and a staged manifest is never presented as a backup (§5.11 items 5–7, §7.5.3).
- **Artifact integrity checks:** after `pg_dump` exits 0, validate the archive **before** any
  encryption step (`pg_restore --list` for custom format, or the file checks for the chosen
  format). Under Option A the plaintext validation, the encryption, the verification, the hash
  and the manifest follow the fixed order of §7.4. Under Option B the SHA-256 and size of the
  retained artifact are computed before the manifest is written. The manifest is written only
  after the checks for the policy in force succeed.
- **Metadata manifest:** JSON file recording server version, client version, timestamp (UTC),
  schema version (queried read-only from the database), database name, host/port (sanitized),
  artifact list with sizes and SHA-256, format, and the encryption record of §7.3. The
  encryption record follows the owner's selected policy and states what was actually applied to
  this artifact. It is not fixed at `false`, and it holds no secret (§5.2).
- **Sanitized output:** only dbname/host/port, counts, sizes, hashes, and status. Never
  credentials, DSNs, password-file paths (except an unremoved-file warning), or personal data.
- **Exit-code contract:** §11.
- **Failure and interruption behaviour:** on any failure, no artifact is reported as complete;
  only the files this run created are removed; no manifest is published, and a staged manifest
  stays inside this run's staging directory (§7.5.1, §7.5.3); a staging directory from a previous
  run is left untouched and reported (§5.11 item 6); the temporary password file is removed, and a
  removal failure is reported by path without its contents. A cleanup failure is reported with
  exit 9 and is never described as a success.

### 7.3 Manifest encryption record (Task 05F — proposed, not an implemented contract)

Every manifest description in this document (FR-5, FR-27, §5.6, §7.2) records encryption through
this section. The field names are **proposals**. They are not a finalized implementation
contract, and the owner may change them together with the policy decision (§15 items 1 and 2).

| Proposed field | Value | Written when |
|---|---|---|
| `encryption_policy` | `"A"` or `"B"` | only after the owner records that decision; absent while it is unresolved |
| `encrypted` | `true` or `false` — what was **applied** to this artifact | only when a policy is selected; never a fixed initial-version value |
| `encryption_mechanism` | the owner-approved mechanism identifier, for example a tool name and version string | only under Option A, and only for an approved mechanism |
| `encryption_verified` | `true` only after the approved verification step passed; `true` for every promoted Option A artifact, which never carries `false` or a missing value | after step 4 of §7.4, before the manifest is written |

Rules:

- **Four separate facts.** The owner's selected policy, whether encryption was applied to this
  artifact, the mechanism identifier, and the verification status stay distinct. A value in one
  field never stands in for another, and no field is inferred from a neighbouring field.
- **Unresolved policy.** While the owner has selected neither option, the manifest writes no
  policy, no `encrypted` value and no mechanism. `encrypted: false` is **not** a universal
  initial-version value (§5.2).
- **No secrets.** A manifest holds no key, passphrase, password, credential, key path or other
  secret. It holds the mechanism identifier only. A key reference is a separate owner decision
  and is not part of this design.
- **Fail closed.** Under Option A, if the manifest cannot state that encryption was applied and
  verified to this artifact, the backup is not reported as complete (exit 5 for a mechanism
  failure, exit 6 for a verification, manifest or integrity failure) and the manifest is not
  written (§5.11 item 7, §7.4).
- **The hash describes the retained artifact.** Every SHA-256 and byte size in the manifest
  describes the artifact that is promoted and kept, not a plaintext or intermediate file
  (§7.4).
- **A record is not proof.** The restore tool compares the record with the policy the
  implementation is configured for and refuses a mismatch (exit 6). It never treats
  `encrypted: true` as evidence that an artifact is protected (§8.2).

### 7.4 Option A ordered backup sequence (Task 05G — proposed, not implemented)

This subsection applies **only if the owner selects Option A**. It fixes the order that §7.2
leaves open. Every step is a proposal: the mechanism, the verification procedure and the
protected location are owner decisions (§15 items 1 and 2).

| Step | Action | Location | Result if it fails |
|---|---|---|---|
| 1 | Create the dump with `pg_dump`, in the format chosen in §7.2 | the protected temporary location created for this run | exit 5; no manifest; this run's files removed |
| 2 | Validate the **plaintext** archive (`pg_restore --list`, or the file checks for the chosen format) | the same protected location; the archive does not move | exit 6; no encryption attempt; this run's files removed |
| 3 | Encrypt the validated archive with the owner-approved mechanism | input and output both inside the protected location | exit 5; no promotion; the plaintext is removed |
| 4 | Verify the **final encrypted artifact** with the owner-approved verification procedure | the protected location | exit 6; no promotion; nothing is reported as complete |
| 5 | Compute SHA-256 and byte size of that same encrypted artifact | the protected location | exit 6; no manifest |
| 6 | Write the **staged** manifest with the §7.3 record, then read it back and re-check it against the artifact (a staged manifest is not evidence, §7.5.1) | the protected location | exit 6; no publication; the staged manifest is removed with this run's staging data |
| 7 | Remove the plaintext archive, then publish the staging directory with one directory-level rename, so the encrypted artifact and the staged manifest become the completed backup together (§7.5.2) | staging directory renamed to the destination; fails rather than overwrites (§5.11) | exit 9 if plaintext removal fails; exit 2 if the destination exists; exit 9 if the publication outcome is uncertain |

Answers to the review questions:

- **Is plaintext archive validation performed before encryption?** Yes. Step 2 runs on the
  plaintext archive, inside the protected temporary location, before step 3.
- **Is the final encrypted artifact verified after encryption?** Yes. Step 4 verifies the
  encrypted output, not the plaintext input.
- **Does the manifest SHA-256 refer to the final encrypted artifact?** Yes. Step 5 hashes the
  artifact that step 7 promotes, and the manifest records that hash and that size. The manifest
  holds no hash of a plaintext or intermediate file.
- **Must `encryption_verified` be true for every successful Option A backup?** Yes. A promoted
  Option A artifact always carries `encryption_verified: true`; `false` and an absent value are
  both refusals for a promoted artifact (§7.3).
- **What happens if encryption succeeds but verification fails?** The run fails closed with exit
  6. No manifest is written, nothing is promoted, the plaintext is removed, and the run is
  reported as a failure rather than an unverified backup. There is no unencrypted fallback.
- **Can an incomplete or unverified artifact be promoted or reported as a completed backup?**
  No. Only step 7 publishes, and it runs only after steps 2–6 succeeded. A staging directory
  from an interrupted run is refused and reported, never adopted (§5.11 item 6).
- **Is the manifest written at step 6 a completed backup?** No. It is a staged manifest. It
  becomes evidence only when step 7 publishes it together with the artifact it lists, and a
  failure at step 6, 7 or 8 leaves no published manifest (§7.5.1, §7.5.3).

Additional rules:

- **Plaintext never leaves the protected location.** Steps 1–6 all run inside it. The plaintext
  is removed in step 7, and a removal failure is exit 9 with the path reported (never the
  contents).
- **Nothing is claimed before verification.** No log line, manifest field, JSON summary or
  operator message describes the artifact as encrypted or protected until step 4 passed.
- **The sequence does not vary at run time.** No option, environment variable or fallback skips
  a step or reorders steps 2–7.
- **The protected location is the staging directory of §7.5.1.** Under Option A it must also meet
  the owner's protection requirement (§5.2), and it holds the plaintext archive in progress and
  the staged manifest until publication.
- **Status:** `NOT IMPLEMENTED` and `NOT TESTED`. The verification procedure is part of §15
  item 2; if the owner cannot approve one, Option A stays incomplete and no backup under it is
  reported as successful.

### 7.5 Manifest lifecycle, failure atomicity and publication boundary (Task 05H — proposed, not implemented)

Task 05G left two gaps. §7.4 wrote and re-checked the manifest at step 6 and promoted at step 7,
while §7.2, §5.11.7 and §9 said a failure never writes a manifest. And "promote the artifact and
the manifest atomically" named no atomicity boundary. This subsection defines both. It applies to
every policy; §7.4 fixes the order under Option A.

#### 7.5.1 Three manifest states, and when a manifest is evidence

| State | Where it exists | Is it a backup? | What may read it |
|---|---|---|---|
| **Staged manifest** | only inside the staging directory this run created, next to its artifact | **No.** Provisional, never evidence | only the run that wrote it, for the read-back check of step 6 |
| **Published manifest** | inside the final backup directory, after the publication of §7.5.2 succeeded | part of a completed backup only together with the artifact it lists | the restore tool, the operator, retention |
| **Abandoned manifest** | inside a staging directory left by a failed or interrupted run | **No** | nothing: the tool refuses that directory and reports its path |

- A manifest becomes evidence of a completed backup in exactly one moment: when the publication
  of §7.5.2 succeeds with the artifact it describes. Nothing earlier counts, and no exit code,
  log line or summary may present a staged manifest as a backup.
- A staged manifest records the artifact by name, size and SHA-256 exactly as §7.3 requires. It
  carries no "complete" flag, so no field can be mistaken for a completion marker: the
  directory and the publication result decide that (§7.5.2).
- A staged manifest is never written into the final backup directory, is never copied there on
  its own, and is never renamed there on its own.
- A failure at any stage in §7.5.3 leaves no published manifest. A run that fails after the staged
  manifest was written leaves that manifest inside the staging directory only.

#### 7.5.2 The publication boundary

A backup is published by one directory-level operation: the staging directory that holds both the
final artifact and the staged manifest is renamed to the destination path. The destination is
therefore one directory per backup (§5.11 item 4), and the rename is the only step that makes the
backup visible.

Preconditions, all checked before the rename:

1. Both files are completely written and verified inside the staging directory: the archive and
   encrypted-artifact verifications of §7.4 steps 2 and 4, and the hash, size and manifest
   read-back of steps 5 and 6. Under Option B the equivalent checks of §7.2 apply.
2. Plaintext cleanup has completed: under Option A the plaintext archive was removed. If it could
   not be removed, the run has already failed with exit 9 and does not publish.
3. The staging directory and the destination share one filesystem or volume: the tool compares
   the device identity (POSIX `st_dev`) or the volume serial of both parents (Windows) and
   refuses (exit 2) when they differ or cannot be read. It never falls back to a copy and never
   moves data across a volume.
4. The destination path does not exist. An existing path is refused (exit 2), whatever it holds,
   and nothing in it is modified. The tool has no overwrite, no merge and no retry that replaces
   an entry (§5.11).
5. The destination's parent directory exists, is a directory, and is writable by the runtime
   identity.
6. The staging directory contains exactly the files the manifest lists. Any other entry, including
   a second manifest, is a refusal (exit 2): the run does not publish a directory it does not
   fully account for.

The destination is not valid before the rename succeeds. There is no partially published backup:
before the rename the destination does not exist, and after a successful rename it holds the
complete pair.

**Four separate properties, and what this design claims:**

| Property | Claim | Basis |
|---|---|---|
| Atomic visibility of the published backup | **Claimed as a design requirement.** A reader sees the destination either absent or complete with both files | a single rename of one directory on one volume |
| Durability after a crash or power loss | **Not claimed.** The rename is not a flush, and neither file nor either parent directory is synced | no flush design exists and no test evidence exists |
| Cleanup of staging data | **Best effort only.** Staging data is removed on failure where the filesystem permits; a removal failure is reported by path with exit 9 | cleanup can fail; see §7.5.3 |
| Recovery from an ambiguous publication outcome | **Not solved.** If the rename reports an error but the destination name now exists, the tool cannot tell what happened | no verified platform behaviour |

**Platform status.** Whether the directory rename is atomic, and what it does when the destination
appears between the check and the rename, is `NOT VERIFIED` for Windows and for POSIX. The
implementation must validate it on the supported platform before any claim is made, and the owner
must approve that validation (§15 item 20). If the validation fails, publication is an unresolved
design decision: this document does not substitute another mechanism. A copy followed by a
rename, or a two-file promotion, would each need an explicit owner decision, and none is proposed
here.

**Ambiguous outcome.** When the outcome is uncertain the tool stops, reports exit 9, names the
destination and the staging path, and states that the state is unverified. It does not retry the
publication, does not delete the destination, and does not report a completed backup. A retry
could publish a second directory or replace a good backup, so the operator inspects the paths and
decides. The restore tool refuses a directory it cannot verify (§8.2).

#### 7.5.3 Failure behaviour at each stage

| # | Failing stage | Staged manifest may exist | Temporary artifact may exist | In the final backup directory | Required cleanup or recovery | Run reported successful |
|---|---|---|---|---|---|---|
| 1 | Dump creation | no | a partial dump, in the staging directory only | nothing; the destination was never created | remove this run's staging data; report the path if removal fails | **no** — exit 5 |
| 2 | Plaintext archive validation | no | the plaintext archive, in staging only | nothing | remove this run's staging data; report a removal failure | **no** — exit 6 |
| 3 | Encryption | no | the plaintext archive and a partial encrypted output, in staging only | nothing | remove the partial output and the plaintext; report a removal failure | **no** — exit 5 |
| 4 | Encrypted-artifact verification | no | the encrypted output, in staging only | nothing | remove this run's staging data; report a removal failure | **no** — exit 6 |
| 5 | Hashing or size calculation | no | the encrypted output, in staging only | nothing | remove this run's staging data; report a removal failure | **no** — exit 6 |
| 6 | Staged manifest write or read-back | **yes**, staged only | the encrypted output, in staging only | nothing | remove the staged manifest and the staging data, then report exit 6; a removal failure is reported by path and raises the code to exit 9 | **no** — exit 6 |
| 7 | Plaintext cleanup | yes, staged only | the encrypted output and the plaintext, in staging only | nothing; the destination is still absent | report exit 9 with the staging path: the plaintext could not be removed, so nothing is published; the tool does not retry | **no** — exit 9 |
| 8 | Publication (the directory rename) | yes, staged only until the rename succeeds | yes, in the staging directory | either the complete directory or nothing; an ambiguous result is possible | no retry; report exit 9 with both paths when the outcome is uncertain, exit 2 when the destination exists | **no** — exit 2 or 9 |
| 9 | Post-publication verification | yes, published inside the destination | no | the complete directory, with a hash or read-back mismatch | the tool does not delete a published directory; it reports exit 9 with the path and the mismatch, and the owner quarantines or removes it | **no** — exit 9 |

Rules that hold at every stage:

- No failed run is reported as a completed backup, and no exit-0 path exists after a failure.
- No incomplete or unverified artifact is treated as a valid backup, and none is published.
- A staged manifest is never accepted as a completed manifest, and a published manifest is accepted
  only with the artifact it lists.
- No manifest states `encryption_verified: true` unless step 4 of §7.4 succeeded. The staged
  manifest is written after step 4, so the field is truthful when it appears, and a missing field
  is a refusal for a promoted Option A artifact (§7.3, §8.2).
- The fail-closed policy is unchanged: there is no unencrypted fallback, no retry with relaxed
  checks, and no publication after a verification failure.
- A cleanup failure is reported explicitly, with the path and exit 9. The tool never states that
  cleanup succeeded when it did not, and it never deletes a path it cannot attribute to this run.
- Residual data can remain. A filesystem that refuses deletion, a read-only volume, a file lock or
  a hard process kill can leave a staging directory, a plaintext archive or a password file. The
  tool reports what it could not remove and does not promise that a failed run leaves nothing
  behind (§14).
- Post-publication verification is required only if the approved design requires it. This document
  proposes it, because it is cheap and it turns a silent corruption into exit 9. The owner
  approves or rejects it with §15 item 20.

#### 7.5.4 How restore distinguishes a completed backup

- The restore tool accepts a backup directory only when it holds the manifest, every artifact the
  manifest lists, and a matching size and SHA-256 for each (§8.2). A manifest alone is not a
  backup, and an empty artifact list is a refusal.
- A backup whose publication outcome was ambiguous is not distinguishable by content alone.
  Restore therefore relies on the hash comparison: a truncated, missing or extra artifact is
  exit 6, and a manifest that lists nothing is exit 6.
- A staging directory (the `.incomplete-` naming of §5.11 item 5) is refused (exit 2) and reported by
  path. The restore tool never adopts, renames, repairs, completes or deletes staging data, and it
  never reconstructs a manifest.
- No restore behaviour, isolation policy or authorization is changed by this subsection. Restore
  stays NOT AUTHORIZED.

The design prevents accidental backup of an unintended database by requiring an explicit DSN
(no default) and by recording and displaying the sanitized target before dumping. It prevents
accidental destruction of an earlier backup by refusing an existing destination and by never
replacing an artifact (§5.11, §7.5.2).

---

## 8. Restore CLI design

**Proposed path:** `tools/db_restore.py`

### 8.1 Arguments

| Argument | Required | Description |
|---|---|---|
| `--backup DIR` | Yes | Backup directory containing the manifest and artifacts |
| `--target-file PATH` | Conditional | File containing the target conninfo; required when `ATTENDANCE_RESTORE_TARGET_DATABASE_URL` is unset |
| `--allowlist PATH` | Yes | Owner-maintained disposable-target allowlist (§5.9) |
| `--confirm-target IDENTITY` | Yes (unless `--dry-run`/`--verify-only`) | Must equal the printed `dbname@host:port` exactly |
| `--verify-only` | No | Validate the backup artifacts, the manifest and the target gates that need no connection, without restoring and without opening a connection (§8.2) |
| `--dry-run` | No | Validate configuration, target safety and compatibility without restoring |
| `--json` | No | Emit machine-readable summary |

There is **no** `--target-dsn`, no `--allow-non-empty`, no `--force`, and no
`--skip-checks`. A DSN, user, password, or secret is never accepted in `argv`. An `--allowlist`
that fails any check in §5.9.2 is refused before any connection. There is no option that adds
or approves an allowlist entry.

### 8.2 Design

- **Explicit backup artifact selection:** the operator names the backup directory; no
  implicit "latest" selection in the initial version.
- **Completed-backup identification (Task 05H):** a directory is a backup only when it holds the
  manifest and every artifact that manifest lists, with matching size and SHA-256. A manifest
  without its artifact, an artifact without a manifest, an empty artifact list, and a staging
  directory named `.incomplete-…` (§7.5.2) are each refused (exit 6, or exit 2 for a staging path)
  and the path is reported. The restore tool never adopts, renames, repairs, completes or deletes
  staging data, and it relies on the hash comparison rather than on any completion field (§7.5.4).
- **Manifest and integrity verification:** read the manifest, verify every listed artifact
  exists, is non-empty, and matches its recorded SHA-256. Refuse on any mismatch (exit 6). The
  encryption record (§7.3) is compared with the policy this implementation is configured for. A
  mismatch, a missing record where the selected policy requires one, or an artifact recorded as
  unencrypted under Option A is refused (exit 6). A promoted Option A artifact whose record is
  missing or shows `encryption_verified: false` is also refused (exit 6). The record is never
  treated as proof that the artifact is protected.
- **PostgreSQL version compatibility checks:** compare the manifest's server major version
  with the target server's major version; refuse on mismatch (exit 7).
- **Explicit target identification:** the target comes from
  `ATTENDANCE_RESTORE_TARGET_DATABASE_URL` or `--target-file`; there is no default and no
  localhost fallback. If both are set and disagree, the restore is refused (exit 2).
- **`--verify-only` gate set (Task 05L):** `--verify-only` opens no connection and starts no
  subprocess. Gates 1–4 of §5.9 (positive identification, distinctness, allowlist membership,
  local-host scope) and gate 6 (operator confirmation, as a printed identity) run. Gate 5
  (empty-target verification) and gate 7 (exclusive-access precondition) need a connection, so
  they are reported as **not run**, and the output never implies that the target is empty,
  exclusive or safe. `--dry-run` treats the target gates the same way and performs no restore.
- **Target authorization:** apply every gate in §5.9 in order — positive identification,
  distinctness from all configured DSNs, allowlist membership, local-host scope, empty-target
  verification, operator confirmation, exclusive-access precondition. Any failure is exit 2,
  except a foreign backend on the target, which is exit 3.
- **Empty-target requirement:** after connecting, the tool refuses unless the target's objects
  are within the exact allowed set of §5.10.1. "No user tables" alone is not the test: a
  surviving schema, sequence, extension, large object or migration table is also a refusal.
  Ambiguous state (a query error, an insufficient privilege to enumerate objects, a template
  database) is a refusal. There is no override of any kind. The tool never drops or recreates
  the database and never issues `DROP`, `TRUNCATE`, or `CREATE DATABASE`.
- **Isolation precondition:** before the restore the tool checks `pg_stat_activity` for other
  backends on the target and refuses (exit 3) when any exist. It states in its output that
  exclusivity is an operator precondition, not a guarantee, and it makes no real-target safety
  claim (§5.10.2). Where the approved isolation approach (§15 item 13) cannot be established for
  the run, the restore is refused (exit 2).
- **Credential handling:** as in §5.8. The target value is read once into a local variable;
  the sanitized mapping comes from `parse_dsn`; the database password is read separately from
  the original value (§5.8.2). `pg_restore` receives a password-free conninfo in its argument
  vector, and the password only through `PGPASSFILE`, and is invoked with `--no-password`.
  Refused: any `sslpassword`, and any client key at all — `sslkey` or `sslcert` set, or a
  default key file present while `sslkey` is unset — because no preflight check can establish
  that the key cannot ask for a passphrase (§5.8.6, §5.8.10). The child environment is built
  from an empty base (§5.8.8).
- **Restore execution:** invoke `pg_restore` against the target; capture exit status; refuse
  to proceed if the restore reports errors. `--exit-on-error` (`-e`) is required so a partial
  restore is detected rather than ignored.
- **Post-restore validation:** run the minimum checks in §10. Refuse (exit 8) if any fail.
- **Sanitized output:** only target dbname/host/port, counts, status. Never credentials.
- **Exit-code contract:** §11.
- **Failure and interruption behaviour:** on failure, the tool reports that the target state
  may be partial and leaves the target for inspection. It does not attempt automatic cleanup,
  rollback, drop, or retry. The temporary password file is still removed.

### 8.3 Credential resolution sequence (Task 05A; corrected by Task 05B)

1. Resolve the raw target value (data item 1) from the environment variable, else from
   `--target-file`. If neither exists, exit 2. If both exist and normalize differently, exit 2.
   The value is kept in a local variable and never placed in settings, a log or a manifest.
2. Compute the sanitized mapping (data item 2) with `src.db.parse_dsn` and the identity with
   `src.db_target.normalized_target_identity`. `parse_dsn` returns `password` as `***` — it is
   masked, not removed — so this step yields the display form and the identity, and never the
   secret. A parse error or a `None` identity is exit 2. Every gate in §5.9 that needs no
   connection runs here.
3. Build the subprocess conninfo from item 2 **without** `password` (host, port, dbname, user,
   `sslmode` if present, and any `options`). `sslpassword` never enters the conninfo: a source
   that carries it is refused in step 4.
4. Read the database password (data item 3) from item 1 only, with a lazy
   `psycopg.conninfo.conninfo_to_dict` call (§5.8.2). If that fails, exit 2. If the same
   mapping reports `sslpassword`, exit 2 (§5.8.6) — the value is not written anywhere. Do not
   look for a secret anywhere else; a masked value is never used and never guessed. A
   `passfile=` or `service=` parameter in item 1 is also a refusal (§5.8.7).
5. Fix the credential mode (§5.8.7) and build the child environment from an empty base
   (§5.8.8). No `PG*` variable is inherited. The client-key check of §5.8.10 also runs here,
   before any subprocess: any client-key configuration is refused (exit 2).
6. In mode M1: create the password file per §5.8.3, verify its protection, set `PGPASSFILE` for
   the child, run the subprocess, and delete the file in `finally`. If protection cannot be
   verified, refuse before the subprocess starts (§5.8.4).
7. In mode M2: set `PGPASSFILE` to a path that does not exist, so libpq cannot fall back to the
   operator's default passfile, and run with `--no-password`. If the server then asks for a
   password, the run fails with exit 4. The tool never says the connection is passwordless.
8. If the password file cannot be removed after the subprocess ends, report its path, set exit
   9, and never print its contents. Confirm removal before reporting exit 0.
9. Sanitize every error path. The child's stderr is captured and filtered: the tool reports the
   exit status and a stable message, and never the raw stderr when it may contain a conninfo.

---

## 9. Security and safety design

- **No credentials in process arguments, logs, or error messages:** neither tool accepts a DSN
  in `argv`; DSNs are parsed and masked; only dbname/host/port are displayed; the password file
  is never read into a log or message (FR-9, FR-11, §5.8).
- **No accidental production targeting:** explicit target source required; seven cumulative
  authorization gates (§5.9), including an owner-controlled allowlist, an empty-target check, an
  exclusive-access precondition and an operator confirmation of the printed identity; ambiguous
  identity fails closed.
- **No implicit use of the user's existing PostgreSQL:** no default DSN; no localhost
  fallback; a target not on the allowlist is refused even if it is reachable.
- **No destructive restore:** empty target required, with no bypass; no `DROP`, `TRUNCATE`, or
  `CREATE DATABASE`; a failed target is preserved for inspection.
- **No symlink/path traversal:** backup, destination and allowlist paths are resolved and
  checked; a symlinked destination is refused.
- **Safe handling of incomplete backups:** a manifest is staged only after verification and is
  published together with its artifact by one directory-level operation; a staged manifest is
  never evidence of a completed backup, and partial files are not reported as complete (§7.5).
- **Publication is one operation with stated limits (Task 05H):** the destination either does not
  exist or holds the complete pair. Atomic visibility is a design requirement, while durability
  after a crash, cleanup of staging data and recovery from an ambiguous outcome are **not**
  claimed; an uncertain outcome is reported as exit 9 with both paths (§7.5.2).
- **Safe handling of interrupted operations:** temporary artifact files are removed; no
  partial artifact is reported as complete; the password file is removed in `finally`, and an
  unremovable file is reported by path (never by content).
- **Restricted backup directory permissions:** the tool requests restricted permissions and
  **verifies** them; Windows ACL behaviour is `NOT VERIFIED` in this repository and must be
  proven by a test before any protection is claimed (§NFR-6, §5.2). POSIX behaviour is
  `NOT VERIFIED`.
- **Encryption:** no claim is made. Under Option A nothing may leave the protected location
  unencrypted, the fixed order of §7.4 applies, and an encryption or verification failure fails
  closed; under Option B the unencrypted limitation must be owner-accepted and stated in the
  documentation (§5.2). While neither option is selected, the tool assumes neither policy,
  writes no manifest encryption record, and describes no artifact as protected (§7.2, §7.3).
- **Allowlist integrity:** the tool applies every check in §5.9.2 before it connects: file
  type, resolved path, strict content, no duplicates, no protected identity, and the permission
  evidence the platform reports. It refuses to run when the allowlist contains an identity
  equal to any configured application, test or teardown database. Neither tool creates, edits,
  repairs or deletes the allowlist or a copy of it (§5.9.1).
- **Allowlist is read once and pinned:** the content is validated from the opened handle, and
  the path is rechecked against that handle's identity before use. A change during the run is
  a refusal, not a merge (§5.9.5).
- **Allowlist limitation stated, not hidden:** a file the running account can write is not an
  authorization boundary, and a file the running account owns is not one either. Where the
  platform cannot prove the separation — Windows ACL verification is `NOT VERIFIED` — the tool
  refuses the restore instead of trusting an administrative promise (§5.9.1, §5.9.2, §14).
- **Database password and SSL key password are separate:** the password file carries the
  database password only; a target needing `sslpassword` is refused (§5.8.6). Neither value
  appears in `argv`, a log, an exception or a manifest.
- **No SSL client key is accepted, and none is inferred safe:** `--no-password` is not claimed
  to suppress an OpenSSL passphrase request. `sslpassword` (empty or not), `sslkey`, `sslcert`,
  or an unset `sslkey` that resolves to an existing default key file is refused before the child
  starts. An absent encryption marker is never treated as proof. No passphrase is reused,
  prompted, logged or stored (§5.8.10).
- **No real-target restore safety claim:** the elements in §5.10.2 are separate. The tool never
  states that the empty-target check, `REVOKE CONNECT` or the activity check makes a real target
  safe, and it refuses (exit 2) where the approved isolation approach cannot be established.
  Windows restore stays refused while ACL and handle verification are `NOT VERIFIED`.
- **Authorization is tracked, not implied:** backup and restore have separate tracks (§5.12).
  Only stage A1a at level L1 is authorized (2026-12-10), and neither tool claims a wider
  authorization than it holds.
- **Child environment is not inherited:** only `PATH`, `SYSTEMROOT`/`WINDIR`, `PGPASSFILE` and a
  fixed `PGAPPNAME` are passed; every other `PG*` variable is absent, so an inherited variable
  cannot change the target or supply a credential (§5.8.8).
- **Unresolved credentials are not treated as safe:** a run without a tool-supplied password is
  reported as "no tool-supplied password", and an authentication failure is exit 4, never a
  success or a silent fallback (§5.8.7).
- **Clear separation:** database backups and file-level backups are separate artifacts with
  separate procedures; documentation states both are required.
- **No biometric data in PostgreSQL backups:** repository evidence establishes that the
  database holds metadata only (`.env.example`, `src/config.py`).
- **No exactly-once claim:** the tool makes no claim of atomic or exactly-once backup or
  restore.

---

## 10. Validation and recovery strategy

Validation levels (distinct; archive listing is **not** proof of restoration):

1. **Artifact existence:** expected files exist and are non-empty.
2. **Integrity validation:** SHA-256 of every artifact matches the manifest.
3. **Archive validation:** `pg_restore --list` (or equivalent) succeeds against the dump. Under
   Option A this runs on the plaintext archive inside the protected location, before encryption,
   and the encrypted artifact is verified separately afterwards (§7.4).
4. **Restore validation:** dump restores successfully into an isolated disposable database.
5. **Application validation:** restored database passes schema, migration and connectivity
   checks.

Minimum post-restore checks:

- Expected database schema present (required tables exist).
- Migration ledger consistency: `schema_version` matches the expected version.
- Representative synthetic records present (count checks only, no real data).
- Application database connectivity: a read-only query succeeds.
- No unexpected schema downgrade or migration execution (the tool does not apply
  migrations; the operator runs `tools/run_migrations.py status` afterwards).

All future tests use synthetic data only.

**Recoverability needs Track B (Task 05L).** Validation levels 4 and 5 need a restore, and every
restore stage is Track B (§5.12). A Track A backup can therefore be complete and integrity-checked
at validation levels 1–3 and still not be proven restorable. A claim of a verified recoverable backup needs a
Track B capability, so the owner must decide whether to authorize a restore stage before that claim
is made (§18).

---

## 11. Exit-code contract

Stable across both tools:

| Code | Meaning |
|---|---|
| 0 | Success |
| 1 | Unexpected internal error |
| 2 | Invalid arguments / configuration refusal (missing DSN, unsafe or unapproved target, ambiguous identity, ambiguous credential mode, unsupported or any present SSL client-key material, restore isolation not established, target not on allowlist, allowlist integrity or ownership failure, allowlist changed during the run, confirmation mismatch, missing executable, unverifiable permission control, an existing backup destination path, staging on a different volume or filesystem, an unaccounted entry in the staging directory (§7.5.2)) |
| 3 | Contention (advisory lock held, or another backend connected to the restore target) |
| 4 | Database unavailable / connection or authentication failure |
| 5 | Backup or restore operation failure (includes an encryption mechanism failure under Option A, §7.4) |
| 6 | Integrity / manifest failure (includes a plaintext archive validation failure or an encrypted-artifact verification failure, §7.4) |
| 7 | Version incompatibility |
| 8 | Post-restore validation failure |
| 9 | Unconfirmed outcome (e.g. interrupted, cleanup failed, plaintext removal failed, an ambiguous publication outcome, a failed post-publication verification, target state uncertain) |

Each code has one consistent meaning across both tools. Security refusals use exit 2, never a
success or warning code.

Exit 2 lists only refusals the tool can establish technically. The owner authorization of §15
item 19 is proposed as a process control outside the tools (§5.12.3), pending that item, and is
not an exit-code condition (Task 05L; Task 05M).

---

## 12. Test and acceptance matrix

### Backup

- Valid disposable database → exit 0, manifest present, integrity passes.
- Missing configuration → exit 2.
- Invalid DSN → exit 2.
- Unreachable PostgreSQL → exit 4.
- Authentication failure → exit 4.
- Missing PostgreSQL client executable → exit 2.
- Invalid backup destination → exit 2.
- Non-empty destination → exit 2; the existing content is unchanged (§5.11).
- Existing final artifact name → exit 2; the earlier artifact is not replaced (§5.11 item 5).
- Staging directory from an earlier interrupted run → exit 2; it is reported and untouched
  (§5.11 item 6).
- Collision with a file the tool would create → exit 2, never a silent overwrite.
- Interrupted backup → no complete artifact reported; exit 9.
- Incomplete artifact handling → exit 6.
- Checksum mismatch → exit 6.
- Manifest mismatch → exit 6.
- Secret redaction → no credentials in output.
- *(05A)* Argument injection check: no code path accepts a DSN, user, or password in `argv`;
  passing such an argument is rejected by the parser (exit 2).
- *(05A)* Password-file lifecycle: file exists only during the subprocess, is unreadable by
  other users where the platform allows verification, and is removed on success.
- *(05A)* Password-file cleanup on failure and on interruption.
- *(05A)* Unverifiable permission control → refusal, not a warning.
- *(05B)* Credential separation: a masked `parse_dsn` result is never passed where a secret is
  required; an offline test asserts the secret is read from the original value only.
- *(05B)* The secret, the original DSN value and the password-file contents never appear in
  stdout, stderr, the manifest or an exception message.
- *(05B)* An interrupted run leaves no manifest and does not report a complete artifact.
- *(05C)* A DSN carrying `sslpassword` → exit 2 before any subprocess; the value never reaches a
  file, `argv`, or a message.
- *(05C)* A DSN carrying `passfile=` or `service=` → exit 2; the tool does not accept a
  credential source it does not control.
- *(05C)* Mode M1: `PGPASSFILE` names the tool's file. Mode M2: `PGPASSFILE` names a nonexistent
  path, and the operator's own `~/.pgpass` is not read.
- *(05C)* Poisoned parent environment (`PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`,
  `PGPASSWORD`, `PGSERVICE` set to wrong values) → the child ignores all of them and the
  sanitized target identity is unchanged.
- *(05C)* Certificate and key paths appear in output; the key file's contents never do.
- *(05D)* Explicit non-empty `sslpassword` → exit 2 before any subprocess, for backup and for
  restore.
- *(05D)* Explicit empty `sslpassword` (`sslpassword=`) → exit 2; an empty value is not treated
  as safe.
- *(05D)* Encrypted client key without any `sslpassword` → exit 2; the run is refused before the
  child starts.
- *(05E)* Unencrypted PEM client key with an explicit `sslkey` → exit 2. No client key is
  accepted in the initial version, so the Task 05D "permitted path" is removed; the key's
  contents never appear.
- *(05E)* Unsupported or unrecognized key format → exit 2.
- *(05E)* `sslcert` set with `sslkey` unset → exit 2; the default key path may carry the key.
- *(05D)* Missing, unreadable, non-regular or unrecognized-format key file → exit 2.
- *(05D)* `sslkey` unset and a key file present at the platform default path → exit 2; `sslkey`
  unset and no file there → the run continues.
- *(05D)* No interactive passphrase prompt: the run never reads a passphrase, the child has no
  console, and a passphrase request cannot be served.
- *(05D)* No passphrase in `argv`, the child environment, the manifest, a log or an error; the
  password file has no passphrase field and contains the database password only.
- *(05D)* A key that is in fact encrypted with no recognizable marker fails without prompting
  and without reusing the database password; the outcome is reported, never described as safe.
- *(05F)* Manifest encryption record under Option A: with an approved mechanism available and
  applied, the record states the policy, `encrypted: true`, the mechanism identifier and the
  verification status, and holds no secret. This row is conditional; Task 05F selects neither
  option and executes no test.
- *(05F)* Manifest encryption record under Option B: with written acceptance recorded, the record
  states the policy and `encrypted: false`, and the output makes no protection claim. Also
  conditional on an owner decision.
- *(05F)* Policy unresolved: no manifest encryption record is written, `encrypted: false` does
  not appear as a default, and a real-data backup is refused as not authorized.
- *(05F)* Option A selected and the approved mechanism unavailable or failing → fail closed, no
  completed artifact, no manifest written.
- *(05G; authorization rule in 05I)* Level L1 offline test, run only after an owner authorization
  for stage A1a is recorded under §15 item 19: no database connection, no artifact written, and no
  encryption option needed (§5.12.1, §5.12.2).
- *(05G)* Level L2 validation run against a disposable synthetic database, with a recorded owner
  authorization and a disposable destination that the run removes → the artifact is not
  retained, and no protection claim is printed. This row is conditional; Task 05G executes no
  test.
- *(05G)* Option A order: the plaintext archive is validated before encryption, the manifest
  SHA-256 and size match the promoted encrypted artifact, and `encryption_verified` is `true`
  (§7.4). Conditional on the owner's decision.
- *(05G)* Option A, encryption succeeds but verification fails → exit 6, no manifest, nothing
  promoted, plaintext removed, and the run is not reported as a completed backup. Conditional.
- *(05H)* Failure injected at each stage of §7.5.3 in turn → no completed backup reported, no
  published manifest, and the destination absent after stages 1–7.
- *(05H)* A staged manifest exists after stage 6 and is asserted absent from the final directory;
  a partial artifact and a manifest alone are refused by restore (exit 6).
- *(05H)* A staged file that cannot be removed → the path is reported, the exit code is 9, and the
  output never states that cleanup succeeded.
- *(05H)* Publication into an existing destination path → exit 2; an empty existing directory and
  a completed backup are both refused, and the existing content is unchanged.
- *(05H)* Staging directory on a different volume from the destination → exit 2, no rename, no
  copy, and no partial publication.
- *(05H)* A staging directory holding an entry the manifest does not list → exit 2, nothing
  published.
- *(05H)* An error reported by the rename while the destination now exists → exit 9, both paths
  reported, no retry, no deletion, and no completion claim.
- *(05H; 05I; corrected in 05L)* Level L1 offline test with no §15 item 19 authorization
  recorded → the run must not be started, because the authorization is, in the proposed model, a
  process control that the tool cannot read (§5.12.3). If such a run is started anyway, the L1 boundaries of §5.12.2 still
  hold: no connection, no subprocess, no password file for a real credential and no artifact, and
  the tool makes no authorization claim. A passing test is not evidence that the credential
  mechanism is approved.

### Restore

- Valid backup and approved target → exit 0.
- Missing backup → exit 2.
- Corrupted backup → exit 6.
- Invalid manifest → exit 6.
- Unsupported PostgreSQL version → exit 7.
- Missing target database → exit 2/4.
- **Non-empty target → exit 2, with no override accepted** (05A).
- Target with an application table present but zero rows → refused (`§5.10.1`); an empty table
  is not an empty database (05B).
- Target containing only system catalogs, `public` with no objects and `plpgsql` → accepted
  (05B).
- Target with a non-`plpgsql` extension, a non-system schema, a sequence, a large object or a
  replication slot → exit 2 (05B).
- Target named `template0`, `template1` or `postgres`, or flagged as a template → exit 2 (05B).
- Another backend connected to the target → exit 3 (05B).
- Unsafe target (application, test or teardown DSN) → exit 2.
- Target not on the allowlist → exit 2 (05A).
- Missing, empty, unreadable, or malformed allowlist → exit 2 (05A).
- Allowlist that is a directory, a symbolic link, a junction or a reparse point → exit 2 (05B).
- Allowlist that resolves outside its documented location, or through a symlinked component →
  exit 2 (05B).
- Allowlist with duplicate entries, an entry in a second spelling that normalizes to the same
  tuple, or a trailing partial line → exit 2 (05B).
- Allowlist writable by group or others where POSIX mode bits report it → exit 2 (05B).
- Windows allowlist whose ACL cannot be verified → the restore is refused (05C); an
  administrative confirmation is not accepted in its place (05B, 05C).
- Allowlist owned by, or writable by, the identity that runs the tool → exit 2 (05C).
- Allowlist directory or a parent in its protected chain writable by the runtime identity →
  exit 2 (05C).
- Allowlist replaced, truncated or redirected between the read and the recheck → exit 2, no
  connection (05C).
- Allowlist that is a link, junction or reparse point in its final path component → exit 2
  (05C), in addition to the 05B checks.
- Platform cannot report the ownership or permission evidence needed for check 9 → refusal,
  not a warning (05C).
- Allowlist containing a protected identity → refusal before any connection (05A).
- Allowlist that the tool would have to create or edit to proceed → exit 2; the tool never
  writes it (05B).
- Ambiguous target identity (`hostaddr`/`service`, missing dbname) → exit 2 (05A).
- Remote target → exit 2 in the initial version (05A).
- Confirmation string mismatch → exit 2 before any write (05A).
- `--dry-run` and `--verify-only` never write and print the same identity string (05A).
- Authentication failure → exit 4.
- Interrupted restore → exit 9, target preserved, state reported as possibly partial.
- Failed post-restore validation → exit 8, target preserved.
- Secret redaction → no credentials in output.
- *(05A)* No credential in the `pg_restore` argument vector: asserted in an offline test that
  inspects the constructed argument list.
- *(05D)* Restore with `sslpassword` (empty or not), or with a client key that could need a
  passphrase → exit 2 before any connection; the same client-key rules apply as in the backup
  flow.
- *(05E)* Restore where the approved isolation approach cannot be established for the run →
  exit 2, before the connection, and no safety claim is printed.
- *(05E)* Restore output never turns the empty-target check, `REVOKE CONNECT` or the
  `pg_stat_activity` check into a statement that the target is safe.
- *(05F)* Manifest encryption record disagrees with the configured policy, or records an
  unencrypted artifact under Option A → exit 6, no connection. `encrypted: true` alone is not
  accepted as evidence of protection.
- *(05G)* Option A artifact whose record is missing or shows `encryption_verified: false` → exit
  6, no connection (§7.4, §8.2). Conditional on the owner's decision.
- *(05H)* Backup directory holding a manifest without its artifact, or an artifact without a
  manifest → exit 6, no connection.
- *(05H)* Backup path that is a staging directory (`.incomplete-…`) → exit 2 and reported; it is
  never adopted, renamed or repaired (§7.5.4).

### Integration

- Backup a disposable synthetic database.
- Restore to a separate disposable database listed in a test allowlist.
- Compare schema and expected synthetic records.
- Verify migration ledger.
- Verify application connectivity.
- Confirm the source database was not modified.
- Confirm cleanup of task-created resources, including the temporary password file.

All integration tests use an isolated PostgreSQL instance bound to loopback on a verified-unused
port. The user's existing instance on port 5432 is never used. Task 05A itself does not execute
these tests.

---

## 13. Documentation plan

Existing documentation to be updated (in a future implementation task, not now):

- `docs/OPERATIONS_RUNBOOK.md` — replace "NOT VERIFIED tooling" with the actual procedure;
  update §8, §9, §13.5; document the allowlist, the confirmation step, and the encryption
  decision.
- `docs/CONFIGURATION_AND_LIMITATIONS.md` — add the new tools and the new environment variable
  to the consumer table; move "production backup/restore" out of the unverified list once
  validated; state the encryption limitation in the owner's chosen form.
- `CHANGELOG.md` — record the new capability.
- `.env.example` — document `ATTENDANCE_RESTORE_TARGET_DATABASE_URL` only if the owner approves
  that name, with a clearly fake placeholder.
- A dedicated guide, e.g. `docs/POSTGRESQL_BACKUP_RESTORE.md`, covering procedure, allowlist
  location, ownership and change process, confirmation, credential handling, retention,
  encryption/key management and the manifest encryption record (§7.3), the ordered Option A
  backup sequence and its verification step (§7.4), the authorization levels (§5.12.1), version
  compatibility, failure recovery, the empty-target and isolation preconditions, verification,
  disaster-recovery limitations, and operational responsibilities.

`docs/AUDIT_JOURNAL_DESIGN.md` is updated only if directly relevant (it is not expected to
be).

- The runbook must also record the administrative identity for the allowlist, the credential
  mode a normal run uses, the client-key refusal policy (§5.8.10), and the fact that Windows
  restore is refused until ACL verification is implemented (§5.8.3, §5.9.1, §5.9.2 check 9, §15
  items 12 and 18). It must also record that no SSL client key is accepted, that no restore on a
  real target is authorized until isolation is approved and validated (§5.10.2), and which Track A
  and Track B stages are authorized (§5.12).

No documentation is modified by Task 05A, Task 05B, Task 05C, Task 05D, Task 05E, Task 05F,
Task 05G, Task 05H, Task 05I, Task 05J, Task 05L, Task 05M or Task 05N except this document and
the Task 05L report.

**Historical reports (Task 05L).**
`docs/P8_6_TASK_06_POSTGRESQL_BACKUP_IMPLEMENTATION_READINESS_REPORT.md` (dated 2026-12-09) is a
committed historical snapshot. It names HEAD `46b2919`, blob `c440cca4` and 2,623 lines, it
describes the Task 05H revision as uncommitted, and it states that level L1 "needs no §15 item".
Every one of those statements is now stale: the Task 05I revision is committed, and L1 needs the
§15 item 19 authorization and no other item (§5.12.2). The report is not rewritten, because its
conclusions belong to the state it records. A reader must take §5.12.2 and §15 item 19 as current
and the report as a record of 2026-12-09.

---

## 14. Risks and limitations

- **Encryption is unresolved:** no cryptography library is currently in the project. Option A
  needs an owner-approved dependency or external tool; Option B leaves artifacts readable by
  anyone who can read the destination. Until the owner decides, offsite storage is prohibited.
  The backup design does not preselect Option B: §7.2 and §7.3 follow the selected policy, and
  while no policy is selected no real-data backup is authorized (§5.2, §5.12).
- **The Option A verification procedure is undecided:** §7.4 requires a verification step before
  anything is promoted. If the owner cannot approve a procedure, no Option A backup can be
  reported as successful; the sequence is then incomplete, not relaxed.
- **The synthetic-data boundary is a policy label, not a data check:** levels L1 and L2 rely on
  the owner's recorded authorization and on an environment whose `ATTENDANCE_DATABASE_URL` names
  a disposable synthetic database. The tools cannot prove that a database holds only synthetic
  data, so an operator who points an L2 run at the application database defeats the boundary.
  Level L3 and the encryption decision are the only real-data authority (§5.12.1).
- **Windows permission control is unverified:** no evidence in this repository shows that a
  restrictive Windows ACL can be applied and verified. The tool must refuse rather than assume
  it. The refusal blocks the restore path **and** the backup path (Task 05L): on the validated
  Windows host every backup whose DSN carries a database password is refused at level L2 and
  above (§5.8.3), so Track A cannot reach L2, L3 or L4 there until an ACL mechanism is
  implemented and tested, or until §15 item 5 approves another credential mechanism.
- **Target authorization is new:** the allowlist mechanism does not exist today; it is a
  proposal, and the safety it provides is only as good as the owner's maintenance of the file.
- **Allowlist integrity is not fully enforceable today:** the tool can reject a missing,
  malformed, duplicated, mislocated or (on POSIX) broadly writable file, and it can refuse when
  the running identity owns or can write the file. It cannot prove on Windows that the file is
  protected, and a plain file the running account can write is not an authorization boundary.
  The administrative control is a deployment prerequisite (§5.9.2). On Windows the current
  behavior is a refusal, so restore is unavailable there until an ACL mechanism is implemented
  and tested.
- **Allowlist TOCTOU is reduced, not eliminated:** the read is pinned to the opened file and
  rechecked before use, but a replacement between the recheck and the restore cannot be
  detected by the tool alone. It depends on directory protection (§5.9.5).
- **No SSL private-key password mechanism exists:** a target that needs `sslpassword` is
  refused. This blocks restore for any deployment that uses an encrypted client key, and it is
  an owner decision (§15 item 15).
- **No SSL client key is supported in the initial version:** every `sslpassword`, `sslkey` or
  `sslcert` configuration is refused, as is a default key file found while `sslkey` is unset
  (§5.8.10). This blocks any deployment that uses client certificates, and it is an owner
  decision (items 15 and 18). The marker inspection is a classification aid only, never an
  acceptance test; the default key path comes from platform documentation (`NOT VERIFIED`
  here), and whether an OpenSSL build fails at once instead of blocking when no console exists
  is `NOT VERIFIED`.
- **Child-environment allowlist is unverified on the host:** the minimal variable set in §5.8.8
  must be proven sufficient for `pg_dump`/`pg_restore` on the validated Windows host. Until
  then, an unexpected loader or locale dependency is possible.
- **Credential mode M2 is not a safety claim:** a run with no tool-supplied password relies on
  server-side authentication that the tool cannot inspect. Its output says so.
- **Restore isolation is not established:** PostgreSQL offers no supported mechanism that
  gives one session exclusive write control over a database for a multi-statement
  `pg_restore`. The empty-target check, `REVOKE CONNECT` and the `pg_stat_activity` check are
  separate measures; none is a safety claim, and a session that connects later is not detected.
  Real-target restore stays PRODUCTION USE NOT AUTHORIZED until the owner approves an isolation
  approach and controlled testing validates it (§5.10.2, §5.12).
- **Neither implementation track and no authorization level is authorized:** backup and restore
  are governed separately (§5.12), and synthetic work is separated from real-data work by levels
  L1–L4 (§5.12.1). No owner decision is recorded, so no stage and no level may start, and
  synthetic-data backup work would not unlock restore work.
- **Empty-target definition is a proposal:** the allowed object set in §5.10.1 must be
  confirmed against a real freshly created PostgreSQL 18 database in the implementation task.
  A catalog difference would make the tool refuse a legitimate target rather than damage one,
  but it would still block restore until corrected.
- **Backup immutability is conservative:** a completed artifact is never replaced, so a
  mistaken destination name wastes a run and needs a new directory. This is deliberate; an
  overwrite capability is a separate owner decision (§15 item 14).
- **Publication atomicity and durability are not verified (Task 05H):** one directory rename is the
  only publication step, so a reader sees the destination absent or complete. That is a design
  requirement, not a measured property. Whether the rename is atomic on NTFS or on a POSIX
  filesystem, and what it does when the destination appears at the same moment, is `NOT VERIFIED`.
  Neither file nor either parent directory is synced, so durability after a power loss is not
  claimed (§7.5.2).
- **A failed run can leave data behind (Task 05H):** staging data, a plaintext archive or the
  temporary password file can survive a deletion failure, a read-only volume, a file lock or a
  hard process kill. The tool reports every path it could not remove and never claims a cleanup
  that did not happen (§7.5.3).
- **An ambiguous publication outcome needs a human decision (Task 05H):** the tool does not retry
  and does not delete a published directory, because either action could remove or duplicate a
  good backup. The operator inspects the reported paths and decides (§7.5.2).
- **A staged manifest is evidence of nothing (Task 05H):** the completion of a backup is decided by
  the publication result and by the hash comparison of the artifact, not by a field inside the
  manifest. A reader who accepts a manifest without its artifact is outside this design (§7.5.1).
- **Residual credential exposure:** a hard process kill can leave the temporary password file
  on disk. The file is short-lived and reported when it cannot be removed, but the risk is not
  zero.
- **Windows-only validation:** POSIX behaviour (permissions, locking, atomic rename
  semantics) is `NOT VERIFIED`.
- **No production evidence:** all future validation is on a developer host with synthetic
  data.
- **Scope limitation:** a database dump does not cover file-level artifacts; both backup
  streams are required for a complete recovery.
- **Role/grant gap:** restoring into a fresh cluster requires manual role/grant recreation
  unless a separate procedure is added.
- **No exactly-once guarantee:** interrupted operations may leave partial artifacts or a
  partially restored database, which is preserved rather than cleaned up.

---

## 15. Unresolved owner decisions

All items in §6 remain unresolved. No item is approved, and silence is not approval.
Implementation follows the two independent tracks in §5.12 and the four levels in §5.12.1:
backup work at level L1 needs only item 19 in this list (§5.12.2); level L2 needs items 5, 17 and
20, plus a recorded owner authorization for the validation run, and no encryption decision; level
L3 needs every L2 item as well, plus item 1, item 2 under Option A, item 20 and item 14; level L4
needs every L3 item as well and adds items 7–11. Stage A1b needs item 20, and stage A2 needs
items 20 and 14 (Task 05L; clarified by Task 05M and Task 05N). Item 14 applies to stage A2
(level L3 and above) only, because it confirms the retention-time immutability policy and level
L2 retains no completed artifact; it does not exempt an L2 artifact from the immutability rule of
§5.11, which holds at every level (Task 05N). Items 15 and 18 are prerequisites of every Track B
stage only, and the Track A table names neither (§5.12). Restore work needs every item that track
lists. In particular:

1. **Encryption:** Option A (mandatory) or Option B (deferred with written acceptance)? This item
   also approves the restricted destination that levels L3 and L4 require (§5.12.1): its path, its
   protection requirement and its interaction with retention. Task 05L attaches that approval here
   instead of renumbering the register; under Option B the written acceptance is recorded in
   `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` (§5.2).
2. **Encryption mechanism, dependency and verification procedure** (only if Option A),
   including key storage, access, recovery, rotation, separation from artifacts, the verification
   procedure that step 4 of §7.4 uses, and the manifest field set that records it (§7.3).
3. **Allowlist mechanism:** approve the owner-controlled disposable-target allowlist as the
   authorization gate, and approve its file format and location.
4. **Target source name:** approve `ATTENDANCE_RESTORE_TARGET_DATABASE_URL`, or choose a target
   file only.
5. **Credential mechanism:** approve the temporary libpq password file, or name an approved
   alternative.
6. **Empty-target-only policy:** confirm that no non-empty restore is permitted in any phase.
7. **Retention counts** and whether automated pruning is in scope.
8. **Scheduling responsibility** (manual vs. OS-level).
9. **Offsite storage requirement** (blocked by decision 1).
10. **Supported PostgreSQL version range.**
11. **Whether role/grant export is required** in the initial version.
12. **Allowlist administration mechanism** (Task 05B): approve the owner-only administrative
    change process, the file location outside the project tree, and how Windows protection is
    confirmed, given that ACL verification is `NOT VERIFIED` today. Until this is approved the
    allowlist is a safety aid, not an authorization boundary.
13. **Restore isolation approach** (Task 05B; restated in Task 05E): approve an isolated
    disposable instance that only the restore process can reach, together with the controlled
    test that will validate it, or record explicitly that no real-target restore is approved.
    The documented operational precondition alone is not a safety claim (§5.10.2). No hard
    exclusivity guarantee is available today.
14. **Backup overwrite in a future phase** (Task 05B): confirm that completed artifacts stay
    immutable. If the owner ever wants an overwrite or retention-pruning capability, it is a
    separate, explicitly authorized change. This is a prerequisite of stage A2 only (level L3
    and above), where a completed artifact is retained; level L2 publishes into a disposable
    destination that the run removes (Task 05M, §5.12.1).
15. **SSL private-key password** (Task 05C): approve the refusal of every configuration that
    needs `sslpassword`, or approve a mechanism for it (for example a Windows credential-store
    entry) together with its key handling, or confirm that no deployment uses an encrypted
    client key. No mechanism is proposed.
16. **Allowlist administrative identity** (Task 05C): name the administrative account that may
    edit the allowlist, the runtime account that runs the tools, and how the separation is
    enforced on the actual platform. Windows enforcement needs an ACL mechanism that this
    repository does not have yet (§5.9.1). The two values that §5.9.2 check 3 and check 9 compare
    against — the administrative identity recorded for the deployment and the protected allowlist
    directory — are inputs this item must name (Task 05L, §5.9.1); the tool defines no default for
    either.
17. **Child-environment allowlist** (Task 05C): approve the exact variable set in §5.8.8 after
    it is proven sufficient on the validated host, or name the additions the owner accepts.
18. **SSL client keys** (Task 05D; strengthened in Task 05E): approve the initial version's
    refusal of every client key — `sslpassword`, `sslkey`, `sslcert`, and a default key file
    when `sslkey` is unset (§5.8.10) — or approve a mechanism that includes a preflight check
    with established, testable behaviour, or confirm that no deployment uses a client
    certificate at all. Accepting a key because no encryption marker was found is not an option
    this design offers.
19. **Implementation authorization per track, per stage and per level** (Task 05E; extended in
    Task 05G; clarified in Task 05I): record which Track A stage and which Track B stage, if any,
    are authorized, using the labels in §5.12 and the levels in §5.12.1. Record each one as a
    separate entry, so that an authorization for **stage A1a at level L1** cannot be read as an
    authorization for A1b, A2, A3, A4 or any Track B stage:
    - Track A — `A1a / L1`: **recorded 2026-12-10 — AUTHORIZED FOR SYNTHETIC-DATA
      DEVELOPMENT ONLY**; `A1b / L2`: **not recorded**; `A2 / L3`: **not recorded**;
      `A3 / L4`: **not recorded**; `A4 / L4`: **not recorded**.
    - Track B — `B1 / L1`: **not recorded**; `B2 / L2`: **not recorded**; `B3 / L3–L4`: **not
      recorded**.

    Only the `A1a / L1` entry carries an approving date, because the owner supplied 2026-12-10 for
    that entry alone; every other entry carries no approving name, date or label. The owner may
    also record explicitly that **no stage and no level is authorized**; that is a complete answer
    to this item and not an omission (Task 05M). No authorization may be inferred
    from Task 05J acceptance, from acceptance of this design, from a previous revision of this
    document, or from an entry that names no stage and no level. Stage
    A1a needs this entry and no other item in this list (§5.12.2). Track A work does not authorize
    Track B, level L1 or L2 does not authorize a real-data backup, and a record for one stage or
    level never covers another.

    The owner recorded on 2026-12-10 that authorization enforcement is a **process control outside
    the tools**, as §5.12.3 proposes (Task 05L). No tool-enforced level input is approved or
    designed, and an input the operator can declare for itself is not permitted.
20. **Backup publication mechanism** (Task 05H): approve one directory-level rename as the only
    publication step together with its preconditions of §7.5.2, and approve the validation that
    must show the platform behaviour: that the rename is atomic on the supported filesystem,
    that it refuses an existing destination, and that it reports an ambiguous outcome. Also
    confirm whether a post-publication verification step is required, and confirm that the
    destination must not exist rather than be empty at the start (§5.11 item 3). Windows and POSIX
    rename behaviour is `NOT VERIFIED` today; if the validation fails, no publication mechanism
    is selected.

---

## 16. Implementation task breakdown (future, not authorized)

The sequence follows the two tracks of §5.12. No step is authorized today, and a Track A step
does not unlock a Track B step.

**Track A — backup CLI**

1. Owner records the Track A stage and level that are authorized (§5.12.1). Level L1 needs item
   19 only, recorded for stage A1a (§5.12.2); level L2 needs items 5, 17 and 20; level L3 needs
   every L2 item as well, plus item 1 and item 2 (mechanism and verification procedure) when
   Option A is chosen; level L4 adds items 7–11. No step
   below may start until the authorization for the stage it belongs to is recorded.
2. Implement `tools/db_backup.py` per §7 and §5.8, with all client-key material refused per
   §5.8.10, the ordered Option A sequence of §7.4, and the manifest encryption record of §7.3
   filled only from the policy the owner selected.
3. Add offline unit tests at level L1 and, only after a recorded L2 authorization, run
   controlled validation against a disposable synthetic database with a disposable destination
   that the run removes; no artifact is retained (§12). Validate the publication boundary of
   §7.5.2 on the supported platform before any artifact is published: one directory rename, the
   same-volume check, the destination-exists refusal and the ambiguous-outcome report (§15
   item 20).
4. Owner resolves items 7, 8, 9, 10 and 11 before any backup is represented as
   production-capable. Item 14 (immutability confirmation) is a prerequisite of stage A2, and
   item 20 of stages A1b and A2 (Task 05L, §5.12).

**Track B — restore CLI (independent of Track A)**

5. Owner records the Track B stage that is authorized and resolves §15 items 3, 4, 5, 6, 10, 12,
   13, 15, 16, 17 and 18. Item 10 (supported version range) is needed at every stage for the
   version gate of §8.2, and item 11 (role and grant export) before stage B3 (§5.12; Task 05O).
6. Implement `tools/db_restore.py` per §8 with every gate in §5.9.
7. Add offline unit tests and opt-in integration tests per §12, including the credential,
   allowlist and client-key cases.
8. Execute controlled validation on a disposable loopback instance (Task 03 isolation
   discipline) and record the isolation evidence that §5.10.2 requires.
9. Update documentation per §13, including the owner's encryption decision.
10. Record evidence and seek owner acceptance before any production-use claim.
11. Owner provisions the allowlist and the isolation arrangement of §5.9.1 and §5.10.2 before
    the restore tool is run against any target at all.
12. Verify the empty-target object set (§5.10.1) against a freshly created PostgreSQL 18
    database before relying on it.
13. Prove the §5.8.8 child-environment allowlist on the validated host, including the poisoned
    parent-environment test, and confirm the M1/M2 behavior of §5.8.7.
14. Implement and test the allowlist ownership/permission and handle-identity checks (§5.9.2
    check 9, §5.9.5) on the target platform before restore is enabled there.
15. Implement and test the client-key refusal path of §5.8.10 on the target platform: default
    key path resolution, refusal of `sslkey`, `sslcert` and `sslpassword`, and the no-console
    failure behaviour.

No step is executed by Task 05A, Task 05B, Task 05C, Task 05D, Task 05E, Task 05F, Task 05G,
Task 05H, Task 05I or Task 05L.

---

## 17. Correction history (Task 05A to Task 05O)

Task 05A is a documentation-only correction. It changes no code, no test, no ledger, and no
other document.

| Correction | Sections changed | Reason |
|---|---|---|
| **A — Credential-safe target** | §3, §4.1 (FR-3, FR-11), §4.2 (NFR-6), §5 table, §5.8 (new), §6, §7.1–§7.2, §8.1–§8.3, §9, §11, §12, §14, §15, §16 | Removed `--target-dsn` and every other secret-bearing argument; added a definable credential path (restricted temporary libpq password file via `PGPASSFILE`, `--no-password` subprocesses, guarded cleanup); stated that Windows ACL handling is unverified |
| **B — Empty target only** | §4.1 (FR-7, FR-14), §5 table, §5.9, §6, §8.1–§8.2, §9, §12, §15, §16 | Removed `--allow-non-empty` and all non-empty overrides; made the empty-target rule uniform; preserved failed targets instead of deleting them |
| **C — Stronger target safety** | §4.1 (FR-4, FR-12, FR-13, FR-14), §5 table, §5.9 (new), §6, §8.1–§8.2, §9, §11, §12, §14, §15 | Added the owner-controlled allowlist, exact identity matching, allowlist-integrity refusal, local-host scope, and printed-identity confirmation; recorded that DSN inequality alone is not proof of disposability |
| **D — Encryption policy** | §1, §4.1 (FR-15), §5 table, §5.2 (rewritten), §5.4, §6, §7.2, §9, §14, §15, §16 | Replaced the ambiguous "encrypted, but unencrypted allowed" default with two explicit alternatives; neither is selected; no encryption claim is permitted until implemented and tested |
| Consistency audit | Whole document | Removed stale references to `--target-dsn`, `--allow-non-empty`, `PGPASSWORD` as the default, and the single-value encryption default; aligned exit codes, tests and owner decisions |

Unchanged: the Task 04 traceability mapping (§2), the architecture description (§3) except the
added CLI-convention bullet, retention/scheduling/scope/version/role policies (§5.1, §5.3–§5.7),
validation levels (§10), the exit-code numbering (§11), and the documentation plan (§13) except
the added allowlist and encryption references.

### Correction history (Task 05B)

Task 05B is also documentation-only. It leaves every Task 05A correction in place and changes no
code, test, ledger or other document.

| Correction | Sections changed | Reason |
|---|---|---|
| **A — Credential resolution** | §1, §4.1 (FR-16), §5 table, §5.8 (heading, item 2–item 4, new §5.8.1–§5.8.5), §6, §7.2, §8.2, §8.3 (rewritten), §9, §12, §14 | The text treated the masked `parse_dsn` output as a source of the real password. The four data items, the secret-resolution sequence, the password-file rules, the refusal path and the `NOT VERIFIED` Windows ACL state are now separated and explicit |
| **B — Allowlist integrity** | §4.1 (FR-17), §5 table, §5.9 (gate 3, closing paragraph, new §5.9.1–§5.9.3), §6, §8.1–§8.2, §9, §11, §12, §14, §15, §16 | Added owner, change process, permission separation, ten fail-closed integrity checks, and normalization rules; stated the remaining "plain file is not a boundary" limitation and the Windows gap |
| **C — Empty target and isolation** | §4.1 (FR-18), §5 table, §5.9 (gates 5 and 7), new §5.10, §6, §8.2, §9, §11, §12, §14, §15, §16 | Replaced "no user tables" with an enumerated allowed object set that accepts a fresh database, added the `pg_stat_activity` and `REVOKE CONNECT` precondition, and refused to claim that a check removes the race |
| **D — Backup overwrite** | §4.1 (FR-19), §5 table, new §5.11, §6, §7.1–§7.2, §9, §11, §12, §14, §15, §16 | Removed `--overwrite` everywhere; completed artifacts are immutable, non-empty destinations and previous staging directories are refused, and a future overwrite is an owner decision |
| Consistency audit | Whole document | Reconciled every `parse_dsn`, password, `PGPASSFILE`, `--no-password`, target-source, allowlist, `--allow-non-empty`, `overwrite`, empty-target, disposable, concurrent, isolation, R-07, `NOT VERIFIED` and encryption occurrence; gate count is now seven in §5.9, §8.2 and §9; exit codes and tests match the corrected rules |

Unchanged by Task 05B: the Task 05A correction history and its row set, the `--allow-non-empty`
and `--target-dsn` prohibitions, the two encryption alternatives (neither selected), retention,
scheduling, offsite, version, role/grant and dump-scope policies, the exit-code numbering, and the
R-07 status.

### Correction history (Task 05C)

Task 05C is documentation-only. It keeps every Task 05A and Task 05B correction and changes no
code, test, ledger or other document.

| Correction | Sections changed | Reason |
|---|---|---|
| **A — Database password and SSL key password** | §1, §4.1 (FR-20), §5 table, §5.8.1 (rows 3, 3a, 3b), §5.8.2, §5.8.3 (scope), new §5.8.6, §5.8.9, §6, §7.2, §8.2, §8.3, §9, §12, §14, §15, §16 | Task 05B named `password` and `sslpassword` together, which implied one mechanism for both. The password file supplies the database password only; a configuration that needs `sslpassword` is now refused, and certificate/key paths are treated as non-secret paths |
| **B — Credential mode resolution** | §4.1 (FR-21), §5 table, new §5.8.7, §5.8.9, §6, §7.2, §8.2, §8.3 (steps 3–9), §9, §11, §12, §14, §15 | An absent password was not distinguished from a declared passwordless connection, and libpq's own fallbacks could supply a credential the tool did not control. Modes M1/M2/refusal are now explicit, `passfile=` and `service=` are refused, and ambiguity is a refusal |
| **C — Child-process environment** | §4.1 (FR-22), §5 table, new §5.8.8, §5.8.9, §7.2, §8.2, §8.3, §9, §12, §14, §15, §16 | The child environment was only described as "built explicitly". It is now an empty base plus a named allowlist, with every `PG*` variable absent, so no inherited variable can change the identity or supply a credential |
| **D — Allowlist ownership and permissions** | §4.1 (FR-23), §5 table, §5.9.1 (rewritten), §5.9.2 (check 9, closing paragraph), new §5.9.4, §6, §9, §11, §12, §13, §14, §15, §16 | The allowlist was outside the project tree but not owned by a distinct administrative identity. Administrative and runtime identities, directory/parent protection, owner versus write-bit checks, the reviewed atomic change process and the kept previous copy are now required; Windows refuses instead of accepting a promise |
| **E — Allowlist read and TOCTOU** | §4.1 (FR-23), §5.9.3 (confirmation is not authorization), new §5.9.5, §9, §12, §14, §15 | One hash or one read does not prevent a change between check and use. The read is pinned to the opened file's identity, validated from that handle, and rechecked before use; the residual window and its deployment prerequisite are stated |
| Consistency audit | Whole document | Reconciled every `password`, `sslpassword`, `parse_dsn`, `PGPASSFILE`, `PGPASSWORD`, `PGSERVICE`, `PGSERVICEFILE`, `PGHOST`, `PGHOSTADDR`, `PGPORT`, `PGDATABASE`, `PGUSER`, `sslcert`, `sslkey`, `allowlist`, `owner`, `permissions`, `ACL`, `TOCTOU`, `symlink`, `reparse`, `environment`, `child process`, `R-07`, `NOT VERIFIED` and `encryption` occurrence; exit 2 now covers SSL and allowlist-ownership refusals; tests match |

Unchanged by Task 05C: the encryption alternatives (neither selected), retention, scheduling,
offsite prohibition, version policy, dump scope, role/grant policy, empty-target-only restore,
immutable completed artifacts, no destructive restore, the isolation recommendation, the Windows
and POSIX `NOT VERIFIED` statements, and the R-07 status.

### Correction history (Task 05D)

Task 05D is documentation-only. It keeps every Task 05A, Task 05B and Task 05C correction and
changes no code, test, ledger or other document.

| Correction | Sections changed | Reason |
|---|---|---|
| **A — Encrypted SSL client-key handling** | §1, §4.1 (FR-24), §5 table, §5.8 (intro), §5.8.2 (new step 6), §5.8.6 (cross-reference), new §5.8.10, §5.8.9 (item 9), §6, §7.2, §8.2, §8.3 (step 5), §9, §11, §12, §13, §14, §15 (item 18), §16 (step 13), §18 | Task 05C refused `sslpassword` but assumed that an absent or blank value meant no key passphrase. `--no-password` does not suppress an OpenSSL passphrase request. The four credential items stay separate, and a run that could need a key passphrase is now refused, with the default key path handled explicitly and the detection limits stated |
| **B — Allowlist read-integrity consistency** | §5 table, §5.9.2 (check 10), §5.9.5 (five facts, guarantees, TOCTOU statement), §6, §14 | Check 10 described a second content read, while §5.9.5 described one pinned handle plus a path recheck. Both now describe the same sequence, and neither claims that a single read or hash detects every concurrent modification |
| Consistency audit | Whole document | Reconciled `sslpassword`, `sslkey`, `sslcert`, `sslrootcert`, default key path, client key, passphrase, `--no-password`, database password, `PGPASSFILE`, allowlist read, recheck, handle identity, TOCTOU, `NOT VERIFIED`, `R-07` and encryption occurrences; exit 2 now covers encrypted and unverifiable client keys; tests and owner decisions match |

Unchanged by Task 05D: the encryption alternatives (neither selected), retention, scheduling,
offsite prohibition, version policy, dump scope, role/grant policy, empty-target-only restore,
immutable completed artifacts, no destructive restore, the isolation recommendation, the
seven-gate restore sequence, the Windows and POSIX `NOT VERIFIED` statements, and the R-07
status.

### Correction history (Task 05E)

Task 05E is documentation-only. It keeps every Task 05A, 05B, 05C and 05D correction and
changes no code, test, ledger or other document.

| Correction | Sections changed | Reason |
|---|---|---|
| **A — Fail-closed client-key policy** | §1, §4.1 (FR-24), §5 table, §5.8.2 (step 6), §5.8.7 (refusal row), §5.8.9 (item 9), §5.8.10 (rewritten rule list and detection limits), §6, §7.2, §8.2, §8.3 (step 5), §9, §11, §12, §13, §14, §15 (item 18), §16, §18 | Task 05D still accepted a key when an inspection found no encryption marker, which is not evidence of an unencrypted key. The initial version now accepts no client key at all; the marker test may classify a refusal and never clears a run |
| **B — Backup and restore authorization tracks** | §1, §4.1 (FR-25), §5 table, new §5.12, §6, §15 (intro, item 19), §16 (rewritten), §18 | §15 blocked all implementation until every decision was resolved, while §18 allowed synthetic-data backup work. Two independent tracks now state what unlocks what, with explicit status labels, and neither is authorized today |
| **C — Restore isolation and real-target safety** | §1, §4.1 (FR-26), §5 table, §5.10 (heading), §5.10.2 (rewritten), §6, §8.2, §9, §12, §13, §14, §15 (item 13), §18 | One paragraph described a restore as safe under an operational precondition, while §18 forbade that description. No real-target safety claim is permitted until isolation is approved and validated; the five separate elements are tabulated; the isolated disposable instance is the preferred design |
| Consistency audit | Whole document | Reconciled every `sslpassword`, `sslkey`, `sslcert`, marker, client key, authorization, track, isolation, `REVOKE CONNECT`, `pg_stat_activity`, `NOT VERIFIED` and `R-07` occurrence; the Task 05D permitted-key test row was replaced by refusal rows; exit 2 wording, tests and owner decisions match |

Unchanged by Task 05E: the encryption alternatives (neither selected), retention, scheduling,
offsite prohibition, version policy, dump scope, role/grant policy, empty-target-only restore,
immutable completed artifacts, no destructive restore, the seven-gate restore sequence, the
allowlist ownership and read-integrity rules, the database-password mechanism, the child
environment, the Windows and POSIX `NOT VERIFIED` statements, and the R-07 status.

### Correction history (Task 05F)

Task 05F is documentation-only. It keeps every Task 05A to Task 05E correction and changes no
code, test, ledger or other document.

| Correction | Sections changed | Reason |
|---|---|---|
| **A — §7.2 encryption behaviour** | §1, §5.2, §7.2 (encryption bullet, manifest bullet), new §7.3 | §7.2 stated unconditionally that the initial version writes unencrypted artifacts, which preselected Option B while §5.2 said neither option is selected. The behaviour is now conditional on the selected policy, and the unresolved state is stated explicitly |
| **B — Manifest requirements** | §1, §4.1 (FR-15, new FR-27), §5 table, §5.6, §6, §7.2, new §7.3, §8.2, §12, §13 | The manifest was described as always recording `encrypted: false`. The encryption record is now conditional, separates the four facts, holds no secret, and is described as a record rather than proof |
| **C — Consistency** | §1, §5.2, §5.6, §6, §7.2, §7.3, §8.2, §9, §12, §13, §14, §15 item 2, §16, §18 | Reconciled every statement about unencrypted artifacts, `encrypted: false`, encryption at rest, Option A, Option B, artifact protection and backup authorization; §5.2 stays authoritative, §6 stays unresolved, §12 tests are conditional, and no track is authorized |

Unchanged by Task 05F: the client-key refusal policy, the SSL credential separation, the
password-file proposal, the child-environment allowlist, the restore allowlist and isolation
positions, the seven-gate restore sequence, the two authorization tracks, retention, scheduling,
offsite prohibition, version policy, dump scope, role/grant policy, empty-target-only restore,
immutable completed artifacts, the Windows and POSIX `NOT VERIFIED` statements, and the R-07
status. Neither Option A nor Option B is selected.

### Correction history (Task 05G)

Task 05G is documentation-only. It keeps every Task 05A to Task 05F correction and changes no
code, test, ledger or other document.

| Correction | Sections changed | Reason |
|---|---|---|
| **A — Synthetic-data authorization boundary** | §1, §4.1 (FR-25, new FR-28 reference), §5 table, §5.2, §5.12 (new §5.12.1, Track A stages A1a and A1b, Track B level annotations), §6, §14, §15 (intro, item 19), §16, §18 | §5.2 allowed separately authorized synthetic-data development while Track A stage A1 required the encryption decision. The four levels L1–L4 now separate synthetic-only development, controlled synthetic validation, real metadata backup and production use, and no level is authorized |
| **B — Option A ordered sequence** | §1, §4.1 (FR-15, new FR-28), §5 table, §5.2, §5.6, §5.11, §6, §7.2, §7.3, new §7.4, §8.2, §9, §10, §11, §12, §13, §14, §15 item 2, §16, §18 | The order of archive validation, encryption, hashing, manifest and promotion was not fixed, and `encryption_verified` was conditional although a successful Option A backup needs verified encryption. §7.4 fixes the seven steps, answers the six review questions, and makes a verification failure fail closed |
| **C — Current-revision wording** | §13, §16, §17 title, §18, Final verification | §18 still stated that the design was internally consistent "after Task 05E". The current-revision statements now name Task 05G; the Task 05E and Task 05F history entries are unchanged |
| Consistency audit | Whole document | Reconciled every synthetic-only, controlled validation, level, Track A stage, Option A, Option B, plaintext, protected location, encryption verification, `encryption_verified`, artifact hash and size, manifest, promotion, incomplete artifact, `NOT AUTHORIZED`, `PRODUCTION USE NOT AUTHORIZED`, `R-07` and revision-reference occurrence |

Unchanged by Task 05G: the client-key refusal policy, the SSL credential separation, the
password-file proposal, the child-environment allowlist, the restore allowlist and isolation
positions, the seven-gate restore sequence, retention, scheduling, offsite prohibition, version
policy, dump scope, role/grant policy, empty-target-only restore, immutable completed artifacts,
the Windows and POSIX `NOT VERIFIED` statements, and the R-07 status. Neither Option A nor
Option B is selected.

### Correction history (Task 05H)

Task 05H is documentation-only. It keeps every Task 05A to Task 05G correction and changes no
code, test, ledger or other document.

| Correction | Sections changed | Reason |
|---|---|---|
| **A — Manifest creation and failure handling** | §1, §4.1 (new FR-29), §5 table, §5.2, §5.11 (items 3, 5, 7), §6, §7.2 (destination, temporary-file and failure bullets), §7.4 (steps 6–7, answers, additional rules), new §7.5.1, new §7.5.3, §8.2, §9, §11, §12, §14, §17, §18 | §7.4 wrote and re-checked the manifest at step 6 and promoted at step 7, while §7.2, §5.11.7 and §9 said a failure never writes a manifest. The three manifest states are now defined, a staged manifest is never evidence, and every failing stage has a stated artifact, cleanup and reporting outcome |
| **B — Atomic promotion** | §1, §4.1 (new FR-30), §5 table, §5.11 (items 3, 5), §6, §7.2, §7.4 (step 7), new §7.5.2, new §7.5.4, §8.2, §9, §11, §12, §14, §15 (item 20), §16, §17, §18 | "Promote the artifact and the manifest atomically" named no atomicity boundary. Publication is now one directory rename with six preconditions, the destination must not exist, and atomic visibility is separated from durability, cleanup success and recovery from an ambiguous outcome. Platform behaviour is `NOT VERIFIED` and is owner decision 20 |
| **C — L1 prerequisites** | §1, §5 table, §5.12.1 (stage A1a and A1b), new §5.12.2, §6, §12, §15 (intro), §16 (step 1), §18 | Level L1 required §15 items 5 and 17 although an offline stage starts no subprocess, creates no password file for a real credential and handles no secret. L1 now needs no item beyond the owner authorization of §15 item 19, both items are explicit at L2, and L2–L4 are not weakened |
| Consistency audit | Whole document | Reconciled every staged, published and abandoned manifest, completion, publication, promotion, rename, destination, staging, cleanup, residual, plaintext, `encryption_verified`, L1–L4, `NOT AUTHORIZED`, `PRODUCTION USE NOT AUTHORIZED`, Task 05G and Task 05H occurrence; exit codes 2 and 9 cover the new refusals; §7.4, §7.5, §8.2 and §12 describe the same behaviour |

Unchanged by Task 05H: the encryption alternatives (neither selected), the client-key refusal
policy, the SSL credential separation, the password-file proposal, the child-environment
allowlist, the restore allowlist and isolation positions, the seven-gate restore sequence,
retention, scheduling, offsite prohibition, version policy, dump scope, role/grant policy,
empty-target-only restore, immutable completed artifacts, the Windows and POSIX `NOT VERIFIED`
statements, and the R-07 status. Neither Option A nor Option B is selected, and no authorization
level or track is approved.

### Correction history (Task 05I)

Task 05I is documentation-only. It keeps every Task 05A to Task 05H correction and changes no
code, test, ledger or other document.

| Correction | Sections changed | Reason |
|---|---|---|
| **A — L1 authorization prerequisite** | §1, §5 table, §5.12.1, §5.12.2, §6, §12, §15 (intro, item 19), §16 (step 1), §17, §18, Final verification | The document said "L1 needs no §15 item" in several places. Read alone, that statement implies that stage A1a is authorized without a decision. L1 now needs the explicit owner authorization recorded under §15 item 19 and no other item, and the status stays `NOT AUTHORIZED` |
| **B — §15 item 19 records one stage at a time** | §15 item 19, §5.12.1, §5.12.2, §16 (step 1) | Item 19 asked for "the Track A stage" without separating A1a from the later stages. It now lists every Track A and Track B stage as a separate entry, all `not recorded`, so an A1a/L1 authorization cannot be read as an authorization for A1b, L2, L3, L4 or restore |

Unchanged by Task 05I: the encryption alternatives (neither selected), the L2 and L3 and L4
prerequisites, the Track B prerequisites and stages, the client-key refusal policy, the SSL
credential separation, the password-file proposal, the child-environment allowlist, the restore
allowlist and isolation positions, the seven-gate restore sequence, retention, scheduling, offsite
prohibition, version policy, dump scope, role/grant policy, empty-target-only restore, immutable
completed artifacts, the manifest and publication requirements, the Windows and POSIX `NOT
VERIFIED` statements, and the R-07 status. No owner authorization is created or inferred.

### Correction history (Task 05L)

Task 05L is documentation-only. It applies the findings of the Task 05K final requirements and
design review, and it records no owner decision. It keeps every Task 05A to Task 05I correction
and changes no code, test, ledger or other document.

| Correction | Sections changed | Reason |
|---|---|---|
| **H-1 — How a recorded authorization is applied** | §1, new §5.12.3, §11, §12, §15 item 19, §18 | §11 exit 2 and one §12 test row required a refusal for a level the tool has no way to read. Task 05L stated the authorization as a process control outside the tools; Task 05M marks that as a proposal pending item 19. No tool input exists, none is claimed, and whether to add one stays an owner decision |
| **H-2 — Publication and immutability prerequisites** | §5.12 Track A table, §5.12.2, §13 (no change), §15 preamble, §16 steps 1 and 4, §18 | §16 step 3 required the publication validation of §7.5.2 at L2 while no stage listed item 20, and item 14 was scheduled nowhere. Item 20 is now an A1b and A2 prerequisite and item 14 an A2 prerequisite |
| **H-3 — Target source prerequisite** | §5.12 Track B table, §16 step 5 | §8.1 and §5.8.9 depend on the target source name while the Track B prerequisite list omitted item 4 |
| **H-4 — Windows ACL blocks backup too** | §5.8.3, §14, §18 | The document stated the restore consequence only, although the same refusal blocks every password-authenticated backup on the validated host |
| **M-1 — Allowlist comparison inputs** | §5.9.1, §5.9.2 check 9, §15 item 16 | Checks 3 and 9 compare against an expected owner and a protected directory that were never named; both are now named inputs of item 16 |
| **M-2 — Published artifact beside exit 9** | §5.8.3 | An artifact can be published and the run still exit 9; its status, the acceptance path and the quarantine rule are now stated |
| **M-3 — Recoverability needs Track B** | §10, §18 | Levels 4–5 need a restore, and no Track A stage can produce that evidence |
| **M-4 — L2 publish-then-remove** | §5.12.1 | The L2 destination said "not published" while §16 step 3 required a publication validation; L2 now names a disposable destination the tool publishes into and the run removes |
| **M-5 — Option B written acceptance record** | §5.2, §15 item 1, §7.3 (reference only) | The acceptance had no record form; the acceptance ledger entry is now named as the record |
| **M-6 — `--verify-only` gate set** | §8.1, §8.2 | The mode validated "target gates" without saying whether it connects; the gates that run and the gates that are deferred are now listed |
| **M-7 — Destination approval in the register** | §5.12 Track A table, §6, §15 item 1 | Levels L3 and L4 require an approved destination that no register item asked for; the approval is now attached to item 1 without renumbering |
| **L-1 — Stale Task 06 report** | §13 | The committed Task 06 report states the corrected L1 rule and an older repository state; the report is not rewritten and its status is recorded |
| **L-2 — Cross-references** | §7.2, §7.5.2, §7.5.4, §12, §13, §15 item 20 | `§5.11.3`–`§5.11.7` name list items, not subsections, and §13 cited §5.8.7 for an ACL rule that §5.8.3 and §5.9.2 check 9 contain. The §7.5.3 "stages 1–7" citation in §12 is accurate and was left unchanged |
| **L-3 — Exit code for a foreign backend** | §5.10.1 | One bullet under "Any one is exit 2" named a condition that §5.9 gate 7 and §5.10.2 give as exit 3 |

Unchanged by Task 05L: the two encryption options (neither selected), every §15 item status, the
`NOT AUTHORIZED` labels of every stage and level, the seven restore gates, the six publication
preconditions, the nine failure stages, the exit-code numbering apart from the removed clause, the
Windows and POSIX `NOT VERIFIED` statements, and the R-07 status.

### Correction history (Task 05M)

Task 05M is documentation-only. It corrects four consistency defects that Task 05L left, and it
records no owner decision. It changes no code, test, ledger or other document.

| Correction | Sections changed | Reason |
|---|---|---|
| **H-1 — process control marked as a proposal** | §1, §5.12.3, §18, Final verification | §5.12.3 stated process control as settled while §15 item 19 asks the owner to choose between process control and a tool input. It is now a proposed model, pending item 19, and the document says that no tool input exists and no tool enforces the ledger authorization |
| **Item 14 stated once and consistently** | §5.12.2, §15 preamble, §15 item 14 | Two sentences read as if stages A1b and A2 both needed item 14, while the Track A table, §16 step 4 and §18 give item 14 to A2 only. Item 14 is a prerequisite of A2 (L3 and above) only, because L2 retains no completed artifact |
| **Authorization sequence** | §15 item 19 | The item now states that the owner may record explicitly that no stage and no level is authorized, and that no authorization is inferred from Task 05J acceptance, design acceptance, a previous revision or an incomplete entry |
| **Report consistency** | Task 05L report (§1, §3, §6, §7, §8), not this document | The Task 05L report counted owner decisions as findings; the correction is in that report |

Unchanged by Task 05M: the two encryption options (neither selected), every §15 item status, the
`NOT AUTHORIZED` labels of every stage and level, the seven restore gates, the six publication
preconditions, the nine failure stages, the exit-code numbering, the Windows and POSIX `NOT
VERIFIED` statements, and the R-07 status.

### Correction history (Task 05N)

Task 05N is documentation-only. It reconciles the prerequisite scope labels that Task 05M left
inconsistent, and it records no owner decision. It changes no code, test, ledger or other
document.

| Correction | Sections changed | Reason |
|---|---|---|
| **A — L2 and L3 prerequisite sequences** | §5.12 Track A (A2 row, "does not need" paragraph), §5.12.2, §15 preamble, §16 step 1, §18, Task 05L report §6 and §8 | The report counted L3 as item 1, item 2 and item 20 without the L2 items that stage A2 inherits, and it listed items 10 and 11 as L3 items although the Track A table gives them to A3 (L4). Both lists now state the complete set for each level |
| **B — items 15 and 18** | §5.12 Track A, §15 preamble, §18, Task 05L report §6 | The report said both block "L2 and above", while the Track A table says Track A needs neither item. The backup path refuses client-key material before the child starts, so no owner decision gates it. Both items are now Track B prerequisites only |
| **C — item 14 scope** | §5.11 (new rule 9), §5.12 Track A (A2 row), §15 preamble, §18, Task 05L report §6 | Item 14 confirms the immutability policy for artifacts that are retained. The new §5.11 rule 9 states that rule 1 still covers an L2 artifact while it is published, so item 14 is not an exemption for a run that keeps nothing |

Unchanged by Task 05N: the two encryption options (neither selected), every §15 item status and
owner-decision text, the `NOT AUTHORIZED` labels of every stage and level, the seven restore gates,
the six publication preconditions, the nine failure stages, the exit-code numbering, the Windows
and POSIX `NOT VERIFIED` statements, and the R-07 status.

### Correction history (Task 05O)

Task 05O is documentation-only. It corrects the Track B prerequisite scope and records no owner
decision. It changes no code, test, ledger or other document.

| Correction | Sections changed | Reason |
|---|---|---|
| **A — Track B prerequisite scope** | §5.12 Track B (intro, two new rows, B1 and B3 rows), §5.12.2, §16 step 5, §18, Task 05L report §6 and §8 | The Track B table named neither the supported version range (item 10) nor the role and grant export decision (item 11), while the version gate of §8.2 needs an approved range at every restore stage and a real-target restore of §5.7 needs the role/grant answer. Item 10 is now a prerequisite of every Track B stage and item 11 of stage B3 only. Track A is unchanged: both items stay at stage A3 (level L4) |
| **B — checks** | Task 05L report §7 and §9 | The report records the new cross-check and the correction |

Unchanged by Task 05O: the two encryption options (neither selected), every §15 item status and
owner-decision text, the `NOT AUTHORIZED` labels of every stage and level, every Track A
prerequisite, the seven restore gates, the six publication preconditions, the nine failure stages,
the exit-code numbering, the Windows and POSIX `NOT VERIFIED` statements, and the R-07 status.

---

## 18. Recommendation

**NEEDS OWNER DECISIONS. ONLY TRACK A STAGE A1a AT LEVEL L1 IS AUTHORIZED (2026-12-10).**

The design is internally consistent after Task 05I and the Task 05L and Task 05M corrections, and
the remaining gaps are owner decisions and evidence gaps, not contradictions. The two tracks in §5.12 and the four levels in §5.12.1
replace the earlier single "implementation must not begin" rule:

- **Track A (backup):** stage A1a at level L1 is `AUTHORIZED FOR SYNTHETIC-DATA DEVELOPMENT
  ONLY` (2026-12-10); every other stage is NOT AUTHORIZED. Level L1 (synthetic-only development)
  needs that record under §15 item 19 and no other item, and no encryption decision (§5.12.2). Level L2 (controlled validation on a disposable synthetic
  database) needs items 5, 17 and 20 and its own recorded owner authorization. Level L3 needs every
  L2 prerequisite as well, plus item 1 with its destination approval, item 2 under Option A,
  item 20 and item 14. Level L4 keeps all of L3 and adds items 7–11 through stage A3. Items 15 and
  18 are Track B prerequisites only, and a listed prerequisite is not a decision (§5.12). No stage
  is production-ready until validation evidence and owner acceptance exist.
- **Track B (restore):** NOT AUTHORIZED. Every prerequisite in §5.12 applies, including the
  supported version range (item 10) at every stage for the version gate of §8.2 and the role and
  grant export decision (item 11) before stage B3. Real-target
  restore is PRODUCTION USE NOT AUTHORIZED until the isolation approach (item 13) is approved
  and validated by controlled testing. Windows restore stays prohibited while ACL and handle
  verification are `NOT VERIFIED`.

Nothing in this design permits a client key: `sslpassword`, `sslkey`, `sslcert` or a default key
file is a refusal, because no available check can establish that a key cannot ask for a
passphrase (item 18).

Synthetic-data work and real-data work have separate boundaries (§5.12.1). Coding and offline
tests on synthetic data need no encryption option, and a controlled validation run on a
disposable synthetic database needs its own recorded authorization. Neither level permits real
application metadata, employee information, credentials, a production database or a retained
backup artifact, and neither authorizes a real-data backup.

The encryption policy is still unresolved, so the backup design now states its encryption
behaviour conditionally (§7.2, §7.3): under Option A every artifact is encrypted with an approved
mechanism and a failure fails closed; under Option B an unencrypted artifact is permitted only at
an owner-approved restricted destination after written acceptance; while neither option is
selected, no real-data backup is authorized and the manifest records no encryption policy. Under
Option A the order is fixed (§7.4): plaintext archive validation, encryption, verification of the
encrypted artifact, hash and size of that same retained artifact, manifest, then promotion. A
verification failure fails closed, and a promoted artifact always records
`encryption_verified: true`. Task 05G selected neither option and granted no authorization.

Task 05H makes the end of that sequence unambiguous (§7.5). A manifest is staged inside the
staging directory, published with its artifact, or abandoned; only a published manifest with the
artifact it lists is evidence of a completed backup. Publication is one directory-level rename
with six preconditions, the destination must not exist, and a run whose publication fails or is
uncertain is reported as exit 2 or exit 9 and is never retried or deleted by the tool. Atomic
visibility is a design requirement; durability, cleanup success and recovery from an ambiguous
outcome are not claimed, and the platform rename behaviour is `NOT VERIFIED` until owner decision
20 validates it. Level L1 needs the item 19 authorization and no other item, and L2 to L4 keep
every prerequisite they had. Task 05H grants no authorization.

Task 05I corrects the wording that read as an L1 authorization (§5.12.2). Stage A1a is offline
synthetic-only coding and unit testing. It needs one owner record: an authorization for stage A1a
at level L1 under §15 item 19. It needs no other §15 item and no encryption decision, and it may
not connect to a database, start an external subprocess, handle a real credential or secret,
create a retained artifact or use real application data. That record is not present today, so L1
stays `NOT AUTHORIZED`. An A1a/L1 authorization unlocks nothing else: not A1b, not L2, L3 or L4,
and not any Track B stage. Task 05I creates no approval and closes nothing.

Task 05L applies the findings of the Task 05K review to this document and records no owner
decision (§6, §15). The owner authorization is proposed as a process control outside the tools,
pending §15 item 19, and exit 2 no longer claims to refuse a level (§5.12.3, §11). The publication mechanism (item 20)
is a prerequisite of stages A1b and A2, the immutability confirmation (item 14) of stage A2, and
the target source (item 4) of every Track B stage (§5.12, §16). The Windows ACL refusal is stated
for backup as well as restore, so Track A cannot reach L2 on the validated Windows host until the
mechanism exists (§5.8.3, §14). A published backup that sits beside exit 9 is defined (§5.8.3),
recoverability is stated to need Track B (§10), level L2 publishes only into a disposable
destination the run removes (§5.12.1), the Option B written acceptance names its record (§5.2),
`--verify-only` names its gate set (§8.2), the destination approval is attached to item 1 (§15),
and three cross-reference defects and one exit-code bullet are corrected (§5.10.1, §13). No
decision is recorded, no stage, level or track is authorized, R-07 stays OPEN and Task 06 stays
NOT AUTHORIZED.

Task 05N reconciles the prerequisite lists and records no decision. Level L3 is now stated as
inheriting every L2 prerequisite, because stage A2 requires A1b complete (§5.12.2, §15 preamble,
§16 step 1). Items 10 and 11 are stated as level L4 prerequisites, which the Track A stage table
already said, so no section now reads as if level L3 needed them. Items 15 and 18 are named as
Track B prerequisites only. Item 14 is stated as the retention-time immutability confirmation,
while §5.11 rule 1 stays in force for an L2 artifact while it is published (§5.11). The same
scope labels are corrected in the Task 05L report (§6, §7, §8). No §15 item status changed, no
stage or level is authorized, R-07 stays OPEN and Task 06 stays NOT AUTHORIZED.

Task 05M corrects four consistency defects of Task 05L and records no decision either. The
process-control model is a proposal pending §15 item 19 and is not an enforcement rule (§5.12.3).
Item 14 is a prerequisite of stages A2 only, at level L3 and above (§5.12, §15 item 14). §15
item 19 now lets the owner record that no stage and no level is authorized, and it lets no
acceptance or incomplete entry stand as an authorization. The Task 05L report is corrected where
it counted owner decisions as review findings (§5.12.3, §15 item 19).

R-07 remains OPEN. No implementation, test, database operation, or documentation change outside
this file and the Task 05L report was performed by Task 05A, Task 05B, Task 05C, Task 05D,
Task 05E, Task 05F, Task 05G, Task 05H, Task 05I, Task 05L or Task 05M.

---

## Final verification

- Document re-read: yes, after the Task 05B, Task 05C, Task 05D, Task 05E, Task 05F, Task 05G,
  Task 05H and Task 05I edits.
- The password file is never described as supplying `sslpassword`; that case is a refusal.
- A run without a tool-supplied password is described as "no tool-supplied password", never as
  a passwordless or safe connection.
- No `PG*` connection variable is inherited by a child process.
- The allowlist is never described as an authorization boundary on a platform whose ownership
  and permission checks cannot be completed.
- No single hash or single read is claimed to remove the TOCTOU window, and §5.9.2 check 10 and
  §5.9.5 describe the same single-handle read plus path recheck.
- An encrypted SSL client key is refused when a passphrase could be required, including when
  `sslpassword` is absent or blank; the database password is never reused as a key passphrase.
- No SSL client key is accepted at all: `sslpassword`, `sslkey`, `sslcert` and a default key file
  are refusals, and an absent encryption marker is never treated as proof of an unencrypted key.
- Backup and restore authorization are separate tracks (§5.12), only stage A1a at level L1 is
  authorized, and no unresolved owner decision is recorded as approved.
- The synthetic-data boundary is stated once (§5.12.1) and used consistently in §5.2, §5.12,
  §6, §15, §16 and §18: L1 and L2 need no encryption decision, neither authorizes real data or a
  retained artifact, and no level other than L1 at stage A1a is authorized.
- Under Option A the order is fixed (§7.4): plaintext archive validation, encryption,
  verification of the encrypted artifact, SHA-256 and size of the retained artifact, manifest,
  promotion. A verification failure fails closed with exit 6.
- `encryption_verified` is `true` for every promoted Option A artifact, and the manifest
  describes only the artifact that is retained, never a plaintext or intermediate file.
- A manifest is staged, published or abandoned (§7.5.1); only a published manifest with the
  artifact it lists is evidence of a completed backup, and no field acts as a completion marker.
- Publication is one directory-level rename with six stated preconditions (§7.5.2); the
  destination must not exist; atomic visibility is claimed as a design requirement, while
  durability, cleanup success and recovery from an ambiguous outcome are explicitly not claimed.
- All nine sequence stages list whether a staged manifest and a temporary artifact may exist, what
  the final directory holds, the cleanup required and whether the run is reported successful
  (§7.5.3); no failed run is reported as a completed backup and no cleanup failure is reported as
  a success.
- Level L1 needs the item 19 authorization and no other §15 item; that authorization is recorded
  for stage A1a only (2026-12-10), and every other stage and level is `NOT AUTHORIZED`. L2 to L4
  keep every prerequisite they had (§5.12.2), and Track B keeps every prerequisite it had.
- No statement says that L1 is authorized automatically or that L1 needs no owner authorization;
  every "no §15 item" statement now names the item 19 authorization as the one requirement.
- No exit-code or test row claims that the tool enforces an authorization level; §5.12.3
  records the authorization as a process control outside the tools (§15 item 19, 2026-12-10),
  and exit 2 lists only technical refusals.
- Every §15 item that a stage prerequisite table names appears in §5.12, §15 and §16: items 4, 14
  and 20 are no longer missing from any of them. Item 14 is named only for stage A2 (level L3 and
  above), and level L2 retains no completed artifact.
- §15 item 19 states that the owner may record that no stage and no level is authorized, and that
  no authorization is inferred from Task 05J acceptance, design acceptance, a previous revision
  or an incomplete entry.
- Level L2 is items 5, 17 and 20 in every section that states it (§5.12, §5.12.2, §15 preamble,
  §16 step 1, §18), and no section adds item 15 or item 18 to a Track A level (Task 05N).
- Level L3 is stated as every L2 prerequisite plus items 1, 2 (Option A), 14 and 20, and items 7–11
  are stated as level L4 only (Task 05N).
- Track B names the supported version range (item 10) at every stage for the version gate of §8.2
  and the role and grant export decision (item 11) at stage B3 only, in §5.12, §5.12.2, §16 step
  5, §18 and the Task 05L report §6 and §8 (Task 05O).
- Item 14 confirms the retention-time immutability policy; §5.11 rule 1 still covers an L2
  artifact while it is published, so item 14 is not an exemption (§5.11 rule 9, Task 05N).
- The Windows ACL refusal is stated for the backup path as well as the restore path (§5.8.3, §14,
  §18), and level L2 says that its destination is published and then removed by the run.
- `§5.11.N` is cited as a list item everywhere outside the historical records of §1 and §17, and a
  foreign backend is exit 3 in §5.9, §5.10.1 and §5.10.2.
- §15 item 19 lists each Track A and Track B stage separately, all `not recorded`, with no name,
  date or approving label.
- Current-revision statements name Task 05I; the Task 05A to Task 05H correction-history entries
  are unchanged, and Task 05N changes only the prerequisite scope labels and the item 14 wording.
- No real-target restore safety claim appears anywhere; isolation is an open limitation until it
  is approved and validated (§5.10.2).
- `--no-password` is not described as suppressing an OpenSSL client-key passphrase request.
- No `--overwrite` or `--allow-non-empty` option remains anywhere except in the prohibition
  statements and the correction history.
- No password-bearing DSN appears in any CLI example.
- The sanitized `parse_dsn` mapping is never presented as a source of the actual password.
- Exactly seven restore gates are described, consistently in §5.9, §8.2 and §9.
- Completed backup artifacts are immutable in every section that mentions them.
- Encryption, retention, scheduling, offsite storage and version policy are unchanged.
- §5.2 and §7.2 agree: neither Option A nor Option B is selected, and §7.2 implements neither
  policy by assumption (§7.2, §7.3).
- The manifest does not prescribe `encrypted: false` as a universal initial-version value; the
  encryption record is conditional on the selected policy and holds no secret (§7.3).
- Restore isolation and Windows allowlist protection are recorded as open limitations, not as
  guarantees; the empty-target check, `REVOKE CONNECT` and the activity check are listed as
  separate elements, not as a safety claim.
- Every proposed requirement is traceable to repository evidence or labeled as a proposal.
- All unresolved owner decisions are visible (§6, §15).
- No credential, password, or real secret appears in this document.
- No implementation files changed.
- No tests or database operations executed.
- Acceptance ledger untouched.
- R-07 remains OPEN.
- No Git index/history operations occurred.
- No staged changes.

Final document metadata is reported in the task handoff message.
