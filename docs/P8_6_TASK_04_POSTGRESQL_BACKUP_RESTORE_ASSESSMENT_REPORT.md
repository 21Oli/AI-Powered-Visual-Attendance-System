# P8.6 Task 04 — R-07 PostgreSQL Backup and Restore Tooling Assessment

**Status:** ASSESSMENT ONLY — NO IMPLEMENTATION
**Task:** P8.6 Task 04 — R-07 PostgreSQL Backup and Restore Tooling Assessment
**Finding under assessment:** R-07 (Medium) — No PostgreSQL dump/restore tooling
**Date of assessment:** 2026-12-08
**Report path:** `docs/P8_6_TASK_04_POSTGRESQL_BACKUP_RESTORE_ASSESSMENT_REPORT.md`

This is a read-only assessment and remediation-planning document. No source code, test,
migration, configuration, documentation, database, process or Git state was changed by this
task.

---

## 1. Executive summary

R-07 is a confirmed, open, Medium-severity operational risk: the repository contains **no
PostgreSQL dump or restore tooling**. The only backup and recovery capability that exists is a
file-level, byte-for-byte copy of durable artifacts (attendance journal, audit installation,
biometric material) validated in P8.3 with 16/16 checks on synthetic data. The metadata
database (users, sessions, employees) is explicitly marked **NOT VERIFIED** for dump/restore
in both the operations runbook and the P8.3 report.

This task confirms the gap from repository evidence, documents the exact scope of what is and
is not missing, and proposes a minimal remediation design. It does **not** implement anything,
close R-07, or start Task 05.

**Recommendation: NEEDS CLARIFICATION** before implementation. The core gap (a missing
dump/restore tool) is unambiguous and a minimal tool is straightforward to design, but the
repository does not define the operational requirements that a backup tool would have to
satisfy (retention, encryption, scheduling, offsite handling, scope of included objects).
Those must be settled by the owner before implementation.

---

## 2. R-07 source and origin

| Attribute | Value |
|---|---|
| ID | R-07 |
| Severity | Medium |
| Description | No PostgreSQL dump/restore tooling |
| Impact | Database loss requires manual reconstruction; media loss is not covered by a database backup |
| Originating evidence | P8.3 §10–§12 (file-level backup and recovery only); operations runbook states absence and marks a PostgreSQL dump `NOT VERIFIED` |
| Related documentation finding | DOC-10 (Medium) — "No backup and restore runbook", corrected in documentation by P8.4.4; P8.5 §9.1 records that the missing PostgreSQL dump/restore tooling is a **separate** operational limitation and is **not** part of F-P83-02 |
| Risk register entry | `docs/P8_5_FINAL_PROJECT_ACCEPTANCE_REPORT.md` §12, row R-07 |
| Status | OPEN (not closed by this task) |

R-07 is distinct from F-P83-02 (PostgreSQL-backed serving startup validation, now CLOSED).
Task 03 did not resolve R-07 and does not claim to.

---

## 3. Repository baseline and Git status

| Item | Value |
|---|---|
| Branch | `main` |
| HEAD | `aa000b2794aa7ed1ce798610c6bf1c33871c9d0f` |
| Staged changes | none |
| Uncommitted Task 02 work | modified `src/audit_rotation.py`, `src/audit_writer.py`, `docs/AUDIT_JOURNAL_DESIGN.md`, `docs/OPERATIONS_RUNBOOK.md`, `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md`, `docs/CONFIGURATION_AND_LIMITATIONS.md`, `CHANGELOG.md`; untracked `docs/P8_6_TASK_02_AUDIT_ARCHIVE_REMEDIATION_REPORT.md`, `tests/test_audit_archive_initialization.py` |
| Uncommitted Task 03 work | untracked `docs/P8_6_TASK_03_POSTGRESQL_SERVING_VALIDATION_REPORT.md` (and the Task 03 edit to `docs/CONFIGURATION_AND_LIMITATIONS.md`) |
| Owner acceptance ledger | Task 01 ACCEPTED; Task 02 ACCEPTED; Task 03 ACCEPTED WITH FINDINGS; F-P83-01 CLOSED; F-P83-02 CLOSED |

Exact `git status --short` at assessment start:

```
 M CHANGELOG.md
 M docs/AUDIT_JOURNAL_DESIGN.md
 M docs/CONFIGURATION_AND_LIMITATIONS.md
 M docs/OPERATIONS_RUNBOOK.md
 M docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md
 M src/audit_rotation.py
 M src/audit_writer.py
?? docs/P8_6_TASK_02_AUDIT_ARCHIVE_REMEDIATION_REPORT.md
?? docs/P8_6_TASK_03_POSTGRESQL_SERVING_VALIDATION_REPORT.md
?? tests/test_audit_archive_initialization.py
```

All of the above pre-existing modifications were preserved; none was altered by this task.

---

## 4. Existing backup/restore implementation inventory

### 4.1 Tools directory (`tools/`)

No file in `tools/` performs a PostgreSQL dump or restore. The relevant tools are:

| Tool | Purpose | PostgreSQL access | Backup/restore? |
|---|---|---|---|
| `tools/run_migrations.py` | Inspect/apply schema migrations (status/apply) | Yes, via `ATTENDANCE_DATABASE_URL` | No — forward-only migrations; epilog states operational rollback is restore from a verified backup and that the tool never backs up |
| `tools/audit_rotate.py` | Seal audit segments | No | No — audit-only |
| `tools/audit_verify.py` | Verify audit chain | No | No — verification only |
| `tools/attendance_report.py` | Read-only attendance journal report | No | No — read-only inspection |
| `tools/export_employee_metadata.py` | Export employee manifests from `employees/` (JSONL) | No (explicitly never connects) | Partial — file-level export of employee manifests, not a database dump |
| `tools/import_employee_metadata.py` | Reconcile employee metadata into PostgreSQL | Yes (read-only dry run; writes only on `--apply`) | No — import/reconciliation, not restore of a full dump |
| `tools/run_api.py` | Serving entry point | Indirect (startup schema gate) | No |
| `tools/delete_enrollment.py`, `enroll_employee.py`, `download_yunet_model.py`, `benchmark_cv_pipeline.py`, `negative_schema_scenarios.py`, `provision_negative_schema_cases.py`, `run_integration_demo.py`, `setup_tier2_test_database.sql`, `apply_v002_tier2_test_database.sql`, `verify_schema_s8.py` | Various operator/test helpers | Some | No backup/restore |

A search of `src/` and `tools/` for `pg_dump`, `pg_restore`, `dump`, `backup` (excluding audit-journal and model/import contexts) returned **no PostgreSQL backup or restore implementation**.

### 4.2 Source modules

| Module | Relevance | Backup/restore? |
|---|---|---|
| `src/db.py` (`parse_dsn`) | DSN parsing, credential masking | No |
| `src/db_target.py` (`normalized_target_identity`) | Target identity comparison | No |
| `src/db_employee_repository.py` | Employee metadata repository | No |
| `src/db_migrate.py` / `src/db_migrate_executor.py` | Migration orchestration | No (forward-only) |
| `src/config.py` | Settings, DSN resolution (`ATTENDANCE_DATABASE_URL`, `ATTENDANCE_TEST_DATABASE_URL`, `ATTENDANCE_TIER2_CLEANUP_DATABASE_URL`) | Exposes DSNs only |
| `src/attendance_recovery.py` | Attendance journal recovery (in-memory anchors) | No database scope |

### 4.3 Configuration surface

The existing configuration exposes exactly three database-related variables (`.env.example`, `src/config.py`):

- `ATTENDANCE_DATABASE_URL` — application metadata DSN (users, sessions, employees). No default; required.
- `ATTENDANCE_TEST_DATABASE_URL` — dedicated test DSN; must differ from the application DSN.
- `ATTENDANCE_TIER2_CLEANUP_DATABASE_URL` — test-only teardown target; not read by application code.

There is **no** variable for a backup destination, retention, encryption key, dump format, or restore target. There is no `pg_dump`/`pg_restore` binary path setting.

### 4.4 Docker / deployment

`docker-compose.yml` (referenced by docs) defines a PostgreSQL service with `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` and no host port. There is no backup volume, sidecar, or scheduled dump job. No CI workflow was found in this review.

---

## 5. Documentation inventory

| Document | Relevant content | Status |
|---|---|---|
| `docs/OPERATIONS_RUNBOOK.md` §8 "Backup procedures" | States explicitly: "The repository **ships no backup command**." Verified procedure is a byte-for-byte copy of durable artifacts while the application is stopped (5 files). PostgreSQL dump row marked `NOT VERIFIED`. | Documentation gap recorded; no tool claimed |
| `docs/OPERATIONS_RUNBOOK.md` §9 "Recovery and restore procedures" | Recovery by copy into an empty destination; database dump restore marked `NOT VERIFIED` in prerequisites. | Documentation gap recorded |
| `docs/OPERATIONS_RUNBOOK.md` §13.5 "Backup verification" checklist | Includes `[ ] Database dump included (NOT VERIFIED tooling)`. | Documentation gap recorded |
| `docs/OPERATIONS_RUNBOOK.md` §10 | Troubleshooting table row: "Backup restore does not verify → restore again from the original backup". | File-level only |
| `docs/CONFIGURATION_AND_LIMITATIONS.md` §11.6 | Lists "production backup/restore" among unverified capabilities. | Gap recorded |
| `docs/CONFIGURATION_AND_LIMITATIONS.md` §4 | DSN consumer table; no backup/restore consumer exists. | Accurate |
| `docs/P8_3_CLEAN_DEPLOYMENT_AND_RECOVERY_REPORT.md` §10–§12 | File-level backup (5 files) and recovery (16/16 checks) on synthetic data; explicitly states "no claim about backup consistency under live writes, atomic snapshots, or production storage". | Evidence recorded |
| `docs/P8_5_FINAL_PROJECT_ACCEPTANCE_REPORT.md` §11 / §12 | Backup and recovery dimension rated **PARTIAL**; R-07 registered as Medium. | Risk registered |
| `docs/API_REFERENCE.md` / `docs/README.md` / `docs/TROUBLESHOOTING.md` | No PostgreSQL backup/restore procedure documented. | Gap recorded |

Conclusion: the documentation is **accurate and consistent** about the absence of tooling. There is no documentation claiming a capability that does not exist. The gap is therefore primarily an **implementation gap**, with a **documentation gap** for any future procedure and a **testing gap** for execution evidence.

---

## 6. Exact gaps and their evidence

| # | Gap | Type | Evidence | Current behaviour | Expected behaviour (supported by project evidence) | Risk |
|---|---|---|---|---|---|---|
| G1 | No PostgreSQL dump tool | Implementation | `tools/` has no dump tool; `run_migrations.py` epilog says it does not back up; runbook §8 states "ships no backup command" | Operator must manually reconstruct a dump (e.g. ad-hoc `pg_dump`) with no repository guidance or validation | A documented, repository-provided dump command with sanitized output and an explicit destination | Unrecoverable or inconsistent metadata database after loss |
| G2 | No PostgreSQL restore tool | Implementation | No restore tool in `tools/` or `src/`; runbook §9 marks DB restore `NOT VERIFIED` | Restore is unverified and undocumented beyond "plan for the database" | A restore command that targets an explicitly chosen, distinct database and verifies the result | Unrecoverable database state; risk of restoring into the wrong target |
| G3 | No dump artifact validation | Testing/implementation | No tool validates a dump (format, integrity, version) | Unknown whether a dump is usable | Validation step (e.g. `pg_restore --list` or equivalent) before declaring a backup verified | False confidence in a corrupt backup |
| G4 | No isolated restore verification | Testing | P8.3 verified file-level restore only (16/16); no DB restore executed | DB restore never exercised | Restore into a disposable database and run schema/row checks | First real restore fails in production |
| G5 | No failure handling or exit codes for DB backup/restore | Implementation | No such tool exists; `run_migrations.py` defines a disciplined exit-code contract (0–6) that a new tool could mirror | No defined failure semantics | Typed, sanitized failures with stable exit codes (configuration, contention, unavailable, failure, unconfirmed) | Operator cannot diagnose or automate safely |
| G6 | No credential-safe invocation pattern for `pg_dump`/`pg_restore` | Implementation/security | DSN handling in `src/db.py` masks passwords; `run_migrations.py` never prints credentials | Ad-hoc `pg_dump` risks leaking DSNs/passwords in shell history or logs | DSN-derived connection via environment (`PGPASSWORD`/`PGOPTIONS`) or a connection file, with sanitized console output consistent with the migration runner | Credential exposure |
| G7 | No scope definition (what the DB backup covers) | Requirements/clarification | Runbook §8.1 lists the DB dump alongside file artifacts but marks it `NOT VERIFIED`; `.env.example` describes the DB as "identity/session/employee metadata only — never attendance journals or embeddings" | Ambiguity about whether a DB backup is sufficient for recovery | Explicit statement: the DB backup covers users/sessions/employees only; attendance/audit remain file-based and must be backed up separately | Incomplete recovery if an operator assumes the DB dump is sufficient |
| G8 | No retention, scheduling or offsite guidance | Documentation/requirements | Runbook and P8.5 do not define retention, encryption-at-rest, offsite, or scheduling | Operator has no policy to follow | Documented retention/encryption/offsite policy, or an explicit statement that these are out of scope | Data loss beyond the backup window; compliance exposure |
| G9 | No post-restore verification procedure for the database | Documentation/testing | Runbook §9 verifies file-level artifacts only; no DB checks listed | Unknown whether a restored DB is usable | Post-restore checks: schema version, table counts, a read-only query, application startup against the restored DB | Silent corruption accepted as good |
| G10 | Database backup not integrated into the existing backup checklist | Documentation | Runbook §13.5 checklist row marked "NOT VERIFIED tooling" | Checklist implies the gap but offers no path | Either implement and check the row, or reword it to state the limitation | Inconsistent operational expectations |

No gap duplicates an existing finding beyond R-07 itself. F-P83-01 (audit archive directory) and F-P83-02 (serving startup) are separate and now CLOSED; neither covers R-07.

---

## 7. Security and operational risk analysis

- **Confidentiality:** a database dump contains user identities, session metadata and employee records. It must be treated as sensitive and encrypted at rest, consistent with runbook §8.2's handling rule for the file-level backup.
- **Integrity:** without a validation step, a corrupt or partial dump could be mistaken for a good backup (G3). The file-level procedure already requires restore-and-verify; the same discipline must apply to the database.
- **Target safety:** the repository already has a strong target-discipline pattern (`run_migrations.py` refuses the test DSN and fails closed on ambiguous identity). A restore tool must reuse this to avoid restoring into the test or production database by mistake.
- **Credential safety:** DSNs must never appear in console output, logs, or reports. The migration runner already enforces this; a backup tool must follow the same contract.
- **Scope clarity:** because attendance and audit data are file-based, a database dump alone is **not** a complete recovery. Operators must be told explicitly that both backup streams are required (G7).
- **No live-write consistency:** P8.3 made no claim about backup consistency under live writes. A database dump taken while the application is running has the same limitation unless a transactional snapshot or quiescence is guaranteed.

---

## 8. Proposed minimal remediation architecture

This is a **proposal only**. Nothing here is implemented by Task 04.

### 8.1 Tooling

Add two operator CLIs following the existing patterns in `tools/`:

- `tools/db_backup.py` — produce a PostgreSQL dump into an explicit destination directory.
- `tools/db_restore.py` — restore a dump into an explicitly named, distinct target database.

Both should follow the established conventions:

- Lazy imports so that importing the module touches no database code (as in `import_employee_metadata.py`).
- DSN from `ATTENDANCE_DATABASE_URL` only; test DSN from `ATTENDANCE_TEST_DATABASE_URL` for identity comparison.
- Sanitized console output (dbname/host/port only; never credentials or driver text).
- Stable exit codes mirroring `run_migrations.py` (0 success, 1 internal, 2 configuration/refusal, 3 contention, 4 unavailable, 5 operation failure, 6 unconfirmed).

### 8.2 Backup command

- Invoke `pg_dump` (custom or directory format preferred for large databases and parallel restore) via `subprocess`, with connection parameters derived from the DSN.
- Credentials supplied through the environment (`PGPASSWORD`) or a temporary connection file, never on the command line.
- Write to an explicit, operator-provided destination directory; refuse to overwrite an existing non-empty destination unless `--overwrite` is given.
- Record a manifest (file names, sizes, SHA-256) alongside the dump, analogous to the P8.3 backup inventory.
- Verify the dump (e.g. `pg_restore --list` or `pg_dump`'s own completion) and record the result; exit non-zero if verification fails.
- Application should be stopped (or quiescence guaranteed) before dumping, matching runbook §8.2.

### 8.3 Restore command

- Require an explicit target DSN that is **not** the configured application DSN and **not** the test DSN (reuse `normalized_target_identity` from `src/db_target.py`), failing closed on ambiguity.
- Require the destination to be empty (or an explicit `--allow-non-empty` override that is documented as dangerous).
- Invoke `pg_restore` via `subprocess`, with the same credential handling.
- Run post-restore verification: schema version equals the migration ledger's expected version, required tables present, a read-only query succeeds.
- Do not apply migrations automatically; the operator runs `tools/run_migrations.py status` afterwards.

### 8.4 Documentation

- Update runbook §8/§9/§13.5 to replace "NOT VERIFIED tooling" with the actual procedure once implemented and validated.
- Add the database dump/restore steps to the backup checklist.
- State explicitly that the database backup covers metadata only (users, sessions, employees) and that attendance/audit remain file-based.

### 8.5 Testing

- Unit tests for argument parsing, target refusal, and sanitized output (no database).
- Integration tests (opt-in, skipped by default, like Tier-2) against a disposable PostgreSQL, verifying dump → restore → schema version → row counts → application startup.
- Failure-injection tests: missing binary, bad DSN, non-empty destination, corrupt dump.
- No test may provision or delete a database during an ordinary run.

---

## 9. Proposed implementation steps (for a future, separately authorized task)

1. Confirm `pg_dump`/`pg_restore` availability and version policy on the target platforms.
2. Implement `tools/db_backup.py` with the contract above.
3. Implement `tools/db_restore.py` with the contract above.
4. Add unit tests (offline) and opt-in integration tests (disposable database).
5. Update `docs/OPERATIONS_RUNBOOK.md`, `docs/CONFIGURATION_AND_LIMITATIONS.md` and the backup checklist.
6. Execute validation against a disposable PostgreSQL (following the Task 03 isolation discipline: loopback only, synthetic data, mandatory cleanup).
7. Record evidence and seek owner acceptance before any claim of remediation.

No step in this list is executed by Task 04.

---

## 10. Proposed test and acceptance criteria

A future implementation should be accepted only when all of the following hold:

- Dump tool exits 0 on success and non-zero on every failure class, with sanitized messages.
- Restore tool refuses the application and test DSNs and any ambiguous target.
- Restore into an empty disposable database succeeds; schema version matches.
- A restored database passes `tools/run_migrations.py status` (up-to-date).
- Application starts against the restored database and `/api/v1/health` returns 200.
- A corrupt or truncated dump is detected and refused (non-zero exit).
- Credentials never appear in console output, logs, or artifacts.
- No database, process, listener or temporary resource remains after the test run.
- Documentation accurately describes the new capability and its limits.

---

## 11. Explicit limitations and unresolved questions

- **Retention policy** is not defined anywhere in the repository (no schedule, no count, no age).
- **Encryption at rest** for dumps is not specified (runbook requires encryption for the file-level backup, but no mechanism is named).
- **Offsite/remote storage** is not specified.
- **Scheduling/automation** (cron, systemd, Compose sidecar) is not specified.
- **Scope** of the dump (schema-only vs. data, large objects, roles/ownership) is not specified; `pg_dump` defaults may or may not match the deployment's needs.
- **Version compatibility** between `pg_dump` and the server is not addressed.
- **Whether the dump should include roles/grants** (needed for a true restore) is not specified.
- **Whether a separate backup DSN with read-only privileges** should be used is not specified.
- **Windows availability** of `pg_dump`/`pg_restore` on operator hosts is not verified (Task 03 used installed PostgreSQL 18 binaries, but that is a developer host, not a documented prerequisite).

These questions must be answered by the owner before implementation. They are not invented requirements; they are gaps in the repository's stated recovery requirements.

---

## 12. Recommendation

**NEEDS CLARIFICATION.**

The gap is confirmed and the remediation design is straightforward, but the repository does not
provide enough evidence to establish the intended recovery requirements (retention, encryption,
scheduling, offsite handling, dump scope, version policy). Implementation should not proceed
until the owner settles those questions. Once settled, the design in §8 and the steps in §9
provide a ready starting point, and the criteria in §10 define acceptance.

This task does not implement anything, does not close R-07, and does not start Task 05.

---

## Final verification

- Report re-read: yes.
- No source, test, configuration, migration, or existing documentation file changed by this task.
- Owner acceptance ledger untouched.
- No database, process, listener, or temporary resource created.
- No Git index or history operation performed.

Report metadata is recorded in the task handoff message (self-referential values are not
embedded in this file).
