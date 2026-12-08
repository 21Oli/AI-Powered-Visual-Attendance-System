# P8.6 Task 05 — PostgreSQL Backup and Restore Requirements and Design

**Status:** DESIGN ONLY — NO IMPLEMENTATION
**Task:** P8.6 Task 05 — PostgreSQL Backup and Restore Requirements and Design
**Finding under design:** R-07 (Medium) — No PostgreSQL dump/restore tooling
**Date of design:** 2026-12-08
**Document path:** `docs/P8_6_TASK_05_POSTGRESQL_BACKUP_RESTORE_REQUIREMENTS_AND_DESIGN.md`

This document is a requirements and technical design. It does not implement `tools/db_backup.py`
or `tools/db_restore.py`, does not modify any existing file, does not touch the database, and
does not close R-07.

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
discipline, exit-code contracts, opt-in integration tests). Every policy below is a **proposed
default** for owner review, not an approved requirement. Several decisions require explicit
owner confirmation and are listed in §15.

**Recommendation: NEEDS OWNER DECISIONS.** The design is implementation-ready once the owner
confirms the policy defaults in §6.

---

## 2. Task 04 assessment traceability

All ten gaps from Task 04 are carried forward and mapped to this design:

| Task 04 gap | Description | Addressed in |
|---|---|---|
| G1 | No PostgreSQL dump tool | §7.2, §16 step 2 |
| G2 | No PostgreSQL restore tool | §8, §16 step 3 |
| G3 | No dump artifact validation | §7.2 (verification step), §10 level 3 |
| G4 | No isolated restore verification | §10 levels 4–5, §12 |
| G5 | No failure handling or exit codes | §11 |
| G6 | No credential-safe invocation pattern | §7.2, §8, §9 |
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
- **FR-2** A restore CLI restores a verified dump into an explicitly named, distinct target
  database.
- **FR-3** Both CLIs resolve the DSN from `ATTENDANCE_DATABASE_URL` (backup) and an explicit
  target DSN argument (restore); no hardcoded defaults.
- **FR-4** Both CLIs reuse existing target-identity comparison to prevent targeting the
  configured application or test database during restore.
- **FR-5** A dump artifact is accompanied by a manifest recording file names, sizes,
  SHA-256, PostgreSQL server/client versions, timestamp and schema version.
- **FR-6** A backup is not reported successful until its artifact passes an integrity check.
- **FR-7** Restore refuses a non-empty or ambiguous target by default.
- **FR-8** Post-restore validation checks schema version, required tables and a read-only
  query.
- **FR-9** Console output never contains credentials, DSNs with passwords, driver text, or
  personal data.
- **FR-10** Exit codes are stable and consistent across both tools (§11).

### 4.2 Non-functional requirements

- **NFR-1** No new runtime dependencies; use `pg_dump`/`pg_restore` via `subprocess`.
- **NFR-2** Lazy imports so importing the module touches no database code.
- **NFR-3** No database is provisioned or deleted during an ordinary test run.
- **NFR-4** All future database integration tests use a disposable instance bound to
  loopback on a verified-unused port.
- **NFR-5** Windows behaviour is specified; POSIX behaviour is marked `NOT VERIFIED` unless
  supported by existing evidence.

---

## 5. Policy decision register

Each row is a **proposed default** requiring owner confirmation. Nothing here is approved.

| Decision | Proposed default | Evidence / basis | Status |
|---|---|---|---|
| Retention | 7 daily / 4 weekly / 3 monthly | Proposed policy (Task 05 §3.1) | Requires owner confirmation |
| Encryption | Encrypted at rest outside an approved protected temporary location | Security recommendation; runbook §8.2 requires protecting backups as sensitive | Requires owner confirmation |
| Scheduling | Manual CLI only initially; scheduling deferred | Proposed scope (Task 05 §3.3) | Requires owner confirmation |
| Offsite storage | Deferred; configurable local destination initially | Proposed scope (Task 05 §3.4) | Requires owner confirmation |
| Dump scope | Complete application metadata DB (schema + data); excludes file-level artifacts | Architecture evidence (`src/config.py`, `.env.example` describe DB as metadata only) | Requires owner confirmation |
| Version policy | Explicit supported PostgreSQL versions recorded in manifest | Compatibility design | Requires owner confirmation |
| Roles/grants | Database objects only in the dump; roles/grants documented as separate handling | PostgreSQL recovery analysis | Requires owner confirmation |
| Restore target | Empty disposable database only | Safety recommendation | Requires owner confirmation |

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

### 5.2 Encryption (proposed)

- A backup artifact must be encrypted at rest when stored outside an explicitly approved
  protected temporary location.
- Encryption keys must never be stored alongside backup files.
- Secrets must never appear in command-line arguments, logs, reports, or exception messages.
- The repository has no existing encryption dependency or key-management infrastructure.
  Implementing encryption requires either an owner-approved dependency (e.g. a Python
  cryptography library) or an external tool (e.g. `gpg`, Windows DPAPI). This is a
  **missing requirement** that must be resolved by the owner; an insecure substitute (e.g.
  base64, XOR, or storing the key next to the artifact) is not acceptable.
- Until encryption is available, the documented default is: backups are written to a
  protected directory with restricted permissions and the absence of encryption is recorded
  as a limitation.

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
  (UTC), schema version, database name, host/port (sanitized), artifact SHA-256 list.
- **Cross-major restore:** prohibited in the initial version. If the owner wishes to support
  it, it requires explicit validation evidence.

### 5.7 Roles, privileges and ownership (proposed)

- The dump contains database objects only; role definitions and grants are not included.
- Restore uses a dedicated administrative connection (a role with sufficient privileges to
  create/restore objects, e.g. the database owner or a superuser), not the application role.
- After restore, the application role (`p86t03_app`-equivalent) must be recreated or its
  grants reapplied; the runbook must document this step.
- Least-privilege access is maintained: the application role remains `NOSUPERUSER`,
  `NOCREATEDB`, `NOCREATEROLE`.
- If role export is required, it is a separate, explicitly documented procedure and not part
  of the initial dump/restore tool.

---

## 6. Owner decision register

| Decision | Proposed default | Evidence | Status |
|---|---|---|---|
| Retention policy | 7 daily / 4 weekly / 3 monthly | Proposed policy | Requires owner confirmation |
| Encryption at rest | Encrypted outside approved protected temp location; key separate | Security recommendation | Requires owner confirmation (missing dependency) |
| Scheduling | Manual CLI initially | Proposed scope | Requires owner confirmation |
| Offsite storage | Deferred; local destination initially | Proposed scope | Requires owner confirmation |
| Dump scope | Full metadata DB; excludes file-level artifacts | Architecture evidence | Requires owner confirmation |
| Version policy | PostgreSQL 18.x only; cross-major prohibited | Task 03 evidence (18.6) | Requires owner confirmation |
| Roles/grants handling | Separate procedure; not in initial dump | PostgreSQL recovery analysis | Requires owner confirmation |
| Restore target | Empty disposable database only | Safety recommendation | Requires owner confirmation |
| Encryption dependency | Owner must approve a cryptography dependency or external tool | No existing dependency | Requires owner confirmation |

No decision is marked APPROVED. All are proposals.

---

## 7. Backup CLI design

**Proposed path:** `tools/db_backup.py`

### 7.1 Arguments

| Argument | Required | Description |
|---|---|---|
| `--destination DIR` | Yes | Explicit backup destination directory |
| `--label TEXT` | No | Optional human-readable label recorded in the manifest |
| `--overwrite` | No | Allow overwriting an existing non-empty destination |
| `--dry-run` | No | Validate configuration and target without dumping |
| `--json` | No | Emit machine-readable summary |

### 7.2 Design

- **Configuration and DSN resolution:** read `ATTENDANCE_DATABASE_URL` via
  `src.config.load_settings()`; refuse if unset (exit 2). No default DSN.
- **Backup destination validation:** the destination must be an explicit, absolute or
  project-relative path; the tool refuses a destination that is empty/unset, resolves to
  the project root or `DATA_DIR`, or escapes via `..`/symlink. The destination is created if
  absent; an existing non-empty destination requires `--overwrite`.
- **Database target validation:** parse the DSN with `src.db.parse_dsn`; record dbname/host/port
  only. Refuse if the DSN is missing, malformed, or ambiguous (exit 2).
- **PostgreSQL client executable discovery:** locate `pg_dump` on `PATH` (and a configured
  override env var, e.g. `PG_DUMP_PATH`, if the owner approves). Fail with a clear, sanitized
  message if not found (exit 2).
- **Secure credential handling:** credentials are passed to `pg_dump` via the `PGPASSWORD`
  environment variable (or a temporary connection file) in the subprocess environment, never
  on the command line. The subprocess environment is constructed explicitly and does not
  inherit unrelated secrets.
- **Backup format:** custom format (`-Fc`) by default for compactness and parallel restore;
  directory format (`-Fd`) as an option for very large databases.
- **Temporary-file handling:** dump to a temporary file within the destination's filesystem,
  then atomically rename into place. On interruption, the temporary file is removed and no
  partial artifact is reported as complete.
- **Artifact integrity checks:** after `pg_dump` exits 0, run a verification step
  (`pg_restore --list` for custom format, or file checks) and compute SHA-256 of every
  artifact. Write the manifest only after verification succeeds.
- **Metadata manifest:** JSON file recording server version, client version, timestamp (UTC),
  schema version (queried read-only from the database), database name, host/port (sanitized),
  artifact list with sizes and SHA-256, and format.
- **Sanitized output:** only dbname/host/port, counts, sizes, hashes, and status. Never
  credentials, DSNs, or personal data.
- **Exit-code contract:** §11.
- **Failure and interruption behaviour:** on any failure, the destination is left in a state
  where no artifact is reported as complete; partial files are removed or clearly marked
  incomplete; the manifest is not written.

The design prevents accidental backup of an unintended database by requiring an explicit DSN
(no default) and by recording and displaying the sanitized target before dumping.

---

## 8. Restore CLI design

**Proposed path:** `tools/db_restore.py`

### 8.1 Arguments

| Argument | Required | Description |
|---|---|---|
| `--backup DIR` | Yes | Backup directory containing the manifest and artifacts |
| `--target-dsn DSN` | Yes | Explicit target database DSN (must be distinct from application and test DSNs) |
| `--verify-only` | No | Validate artifacts and manifest without restoring |
| `--dry-run` | No | Validate configuration, target safety and compatibility without restoring |
| `--json` | No | Emit machine-readable summary |

### 8.2 Design

- **Explicit backup artifact selection:** the operator names the backup directory; no
  implicit "latest" selection in the initial version.
- **Manifest and integrity verification:** read the manifest, verify every listed artifact
  exists, is non-empty, and matches its recorded SHA-256. Refuse on any mismatch (exit 6).
- **PostgreSQL version compatibility checks:** compare the manifest's server major version
  with the target server's major version; refuse on mismatch (exit 7).
- **Explicit target database selection:** the target DSN is a required argument; there is no
  default.
- **Strong target-safety checks:** reuse `src.db_target.normalized_target_identity` to
  ensure the target is not the configured application database, not the configured test
  database, and not ambiguous. Refuse otherwise (exit 2). Additionally, verify the target
  database is empty (no user tables) or require an explicit `--allow-non-empty` flag that is
  documented as dangerous. **No force flag bypasses target-safety checks.**
- **Credential handling:** same as backup (subprocess environment, never command line).
- **Restore execution:** invoke `pg_restore` against the target; capture exit status; refuse
  to proceed if the restore reports errors.
- **Post-restore validation:** run the minimum checks in §10. Refuse (exit 8) if any fail.
- **Sanitized output:** only target dbname/host/port, counts, status. Never credentials.
- **Exit-code contract:** §11.
- **Failure and interruption behaviour:** on failure, the tool reports the state and leaves
  the target database for inspection; it does not attempt automatic cleanup or rollback.

The initial restore design never silently overwrites an existing database.

---

## 9. Security and safety design

- **No credentials in process arguments, logs, or error messages:** DSNs are parsed and
  masked; only dbname/host/port are displayed.
- **No accidental production targeting:** explicit DSN argument required; target identity
  compared against configured application and test DSNs; ambiguous identity fails closed.
- **No implicit use of the user's existing PostgreSQL:** no default DSN; no localhost
  fallback.
- **No destructive restore:** empty target required by default; no bypass flag for
  target-safety.
- **No symlink/path traversal:** backup and destination paths are resolved and checked to
  remain within the configured/approved directory.
- **Safe handling of incomplete backups:** manifest written only after verification; partial
  files are not reported as complete.
- **Safe handling of interrupted operations:** temporary files are removed; no partial
  artifact is reported as complete.
- **Restricted backup directory permissions:** on platforms that support it (Windows ACLs,
  POSIX modes), the tool requests restricted permissions; on Windows this is best-effort and
  documented as such. POSIX behaviour is `NOT VERIFIED`.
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
3. **Archive validation:** `pg_restore --list` (or equivalent) succeeds against the dump.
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

---

## 11. Exit-code contract

Stable across both tools:

| Code | Meaning |
|---|---|
| 0 | Success |
| 1 | Unexpected internal error |
| 2 | Invalid arguments / configuration refusal (missing DSN, unsafe target, ambiguous identity, missing executable) |
| 3 | Contention (advisory lock held) |
| 4 | Database unavailable / connection or authentication failure |
| 5 | Backup or restore operation failure |
| 6 | Integrity / manifest failure |
| 7 | Version incompatibility |
| 8 | Post-restore validation failure |
| 9 | Unconfirmed outcome (e.g. interrupted, cleanup failed) |

Each code has one consistent meaning across both tools.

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
- Existing artifact collision → exit 2 (unless `--overwrite`).
- Interrupted backup → no complete artifact reported; exit 9.
- Incomplete artifact handling → exit 6.
- Checksum mismatch → exit 6.
- Manifest mismatch → exit 6.
- Secret redaction → no credentials in output.

### Restore

- Valid backup → exit 0.
- Missing backup → exit 2.
- Corrupted backup → exit 6.
- Invalid manifest → exit 6.
- Unsupported PostgreSQL version → exit 7.
- Missing target database → exit 2/4.
- Non-empty target database → exit 2 (unless `--allow-non-empty`).
- Unsafe target database (application or test DSN) → exit 2.
- Authentication failure → exit 4.
- Interrupted restore → exit 9.
- Failed post-restore validation → exit 8.
- Secret redaction → no credentials in output.

### Integration

- Backup a disposable synthetic database.
- Restore to a separate disposable database.
- Compare schema and expected synthetic records.
- Verify migration ledger.
- Verify application connectivity.
- Confirm the source database was not modified.
- Confirm cleanup of task-created resources.

All integration tests use an isolated PostgreSQL instance bound to loopback on a verified-unused
port. The user's existing instance on port 5432 is never used. Task 05 itself does not execute
these tests.

---

## 13. Documentation plan

Existing documentation to be updated (in a future implementation task, not now):

- `docs/OPERATIONS_RUNBOOK.md` — replace "NOT VERIFIED tooling" with the actual procedure;
  update §8, §9, §13.5.
- `docs/CONFIGURATION_AND_LIMITATIONS.md` — add the new tools to the DSN consumer table;
  move "production backup/restore" out of the unverified list once validated.
- `CHANGELOG.md` — record the new capability.
- A dedicated guide, e.g. `docs/POSTGRESQL_BACKUP_RESTORE.md`, covering procedure, retention,
  encryption/key management, version compatibility, failure recovery, verification,
  disaster-recovery limitations, and operational responsibilities.

`docs/AUDIT_JOURNAL_DESIGN.md` is updated only if directly relevant (it is not expected to
be).

No documentation is modified by Task 05.

---

## 14. Risks and limitations

- **Missing encryption dependency:** no cryptography library is currently in the project.
  Encryption at rest requires owner approval of a dependency or an external tool.
- **Windows-only validation:** POSIX behaviour (permissions, locking, atomic rename
  semantics) is `NOT VERIFIED`.
- **No production evidence:** all future validation is on a developer host with synthetic
  data.
- **Scope limitation:** a database dump does not cover file-level artifacts; both backup
  streams are required for a complete recovery.
- **Role/grant gap:** restoring into a fresh cluster requires manual role/grant recreation
  unless a separate procedure is added.
- **No exactly-once guarantee:** interrupted operations may leave partial artifacts.

---

## 15. Unresolved owner decisions

All items in §6 remain unresolved. Implementation must not begin until the owner confirms or
revises each default. In particular:

1. Whether encryption is required in the initial version or deferred.
2. Which encryption mechanism/dependency is approved.
3. Retention counts and whether automated pruning is in scope.
4. Scheduling responsibility (manual vs. OS-level).
5. Offsite storage requirement.
6. Supported PostgreSQL version range.
7. Whether role/grant export is required in the initial version.
8. Whether `--allow-non-empty` restore is permitted at all.

---

## 16. Implementation task breakdown (future, not authorized)

1. Owner confirms or revises policy defaults (§6, §15).
2. If encryption is required, owner approves a dependency or external tool.
3. Implement `tools/db_backup.py` per §7.
4. Implement `tools/db_restore.py` per §8.
5. Add offline unit tests and opt-in integration tests per §12.
6. Execute validation against a disposable PostgreSQL instance (Task 03 isolation discipline).
7. Update documentation per §13.
8. Record evidence and seek owner acceptance before claiming remediation.

No step is executed by Task 05.

---

## 17. Recommendation

**NEEDS OWNER DECISIONS.**

The design is implementation-ready once the owner confirms the policy defaults in §6 and §15.
The core gap is unambiguous and the architecture supports a straightforward implementation
following existing repository patterns. Implementation is not authorized by this task.

R-07 remains OPEN. No implementation, test, database operation, or documentation change was
performed by Task 05.

---

## Final verification

- Document re-read: yes.
- Every proposed requirement is traceable to repository evidence or labeled as a proposal.
- All unresolved owner decisions are visible (§6, §15).
- No implementation files changed.
- No tests or database operations executed.
- Acceptance ledger untouched.
- R-07 remains OPEN.
- No Git index/history operations occurred.
- No staged changes.

Final document metadata is reported in the task handoff message.
