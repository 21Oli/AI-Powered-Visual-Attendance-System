# P8.6 Task 03 — PostgreSQL-Backed Backend Serving Startup Validation Report

**Status:** PASS WITH FINDINGS
**Task:** P8.6 Task 03 — PostgreSQL-Backed Backend Serving Startup Validation
**Finding under validation:** F-P83-02 (Low, **OPEN**, pending owner acceptance)
**Date of execution:** 2026-12-08
**Report path:** `docs/P8_6_TASK_03_POSTGRESQL_SERVING_VALIDATION_REPORT.md`

This is an execution-and-evidence report. No application source behaviour, schema,
migration, authentication design, audit-chain behaviour or API contract was changed.
No Git history or index operation was performed.

---

## 1. Objective and authorized scope

Validate the previously unverified PostgreSQL-backed backend serving lifecycle
associated with finding F-P83-02:

1. Validate PostgreSQL configuration and schema.
2. Start the backend serving process successfully.
3. Serve the health endpoint over loopback HTTP.
4. Reject unauthenticated access to a protected endpoint (401).
5. Prevent a second serving process from using the same data directory.
6. Shut down cleanly and release the serving-process lock.
7. Restart successfully after controlled shutdown.
8. Preserve existing audit journal and serving invariants.

Authorization covered one disposable, loopback-only PostgreSQL instance, temporary
databases/roles, existing migrations, backend startup, loopback HTTP probes, a
temporary synthetic `DATA_DIR`, focused and full test suites, documentation and
this report. Cleanup was mandatory and is recorded in §11.

---

## 2. Baseline (Stage 0 preflight)

| Item | Value |
|---|---|
| Branch | `main` |
| HEAD (verified) | `aa000b2794aa7ed1ce798610c6bf1c33871c9d0f` |
| Working tree (pre-task) | 7 modified tracked files + 2 untracked (Task 02 state), 0 staged |
| Python | 3.14.7 (`.venv/Scripts/python.exe`) |
| psycopg | 3.3.6 |
| uvicorn | 0.54.0 |
| FastAPI | 0.162.0 |
| PostgreSQL server binaries | `C:\Program Files\PostgreSQL\18\bin` (version 18.6) |
| Docker | CLI present; daemon **not running** (not used) |

No repository `data/` directory or real application data was used at any point.

### 2.1 Exact Git status at report-correction time

Captured with `git status --short` (no staging or index mutation performed):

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

Classification:
- Pre-existing modified tracked files (Task 02 state, untouched by Task 03): `CHANGELOG.md`,
  `docs/AUDIT_JOURNAL_DESIGN.md`, `docs/OPERATIONS_RUNBOOK.md`,
  `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md`, `src/audit_rotation.py`, `src/audit_writer.py`.
- Pre-existing untracked Task 02 files: `docs/P8_6_TASK_02_AUDIT_ARCHIVE_REMEDIATION_REPORT.md`,
  `tests/test_audit_archive_initialization.py`.
- Task 03 modification: `docs/CONFIGURATION_AND_LIMITATIONS.md` (4 factual status edits).
- Task 03 report itself: `docs/P8_6_TASK_03_POSTGRESQL_SERVING_VALIDATION_REPORT.md` (new).

The final working tree is **not** identical to the pre-task status: the Task 03 modification and
the Task 03 report were added on top of the pre-existing Task 02 state. No other files changed.

---

## 3. Disposable PostgreSQL isolation

The user's existing PostgreSQL on `0.0.0.0:5432` (PID 5504) was **not** touched.
A separate, disposable cluster was created with the installed PostgreSQL 18 binaries:

| Resource | Value |
|---|---|
| Cluster data dir | `%TEMP%\p86t03\pgdata` (deleted during cleanup) |
| Host bind | `127.0.0.1` only (verified in `postgresql.conf` / postmaster log) |
| Port | `55432` (verified free before start; distinct from user's `5432`) |
| Superuser role | `p86t03_owner` (created by `initdb`; password in a temp file, never printed) |
| Application DB | `p86t03_app` (owner `p86t03_owner`) |
| Test DB | `p86t03_test` (owner `p86t03_owner`) |
| Application role | `p86t03_app` — `LOGIN`, `NOSUPERUSER`, `NOCREATEDB`, `NOCREATEROLE`, `INHERIT` |
| Authentication | `scram-sha-256` for host connections |
| Credentials | Temporary, unique, stored only in temp files (deleted); never printed |

Isolation verification: cluster bound to `127.0.0.1:55432`; user's instance remained on
`0.0.0.0:5432` (PID 5504) throughout and is still running after cleanup.

---

## 4. Migration procedure and result (existing repository procedure only)

Command used (sanitized): `python tools/run_migrations.py status` then `apply`, with
`ATTENDANCE_DATABASE_URL` pointing at database `p86t03_app` (connection role `p86t03_owner`)
and `ATTENDANCE_TEST_DATABASE_URL` pointing at database `p86t03_test` (distinct identities;
migration target database != test target database). Database names and connection roles are
listed separately in §4.1.

| Step | Result |
|---|---|
| `status` (before) | ledger missing, current version 0, pending 1, 2 |
| `apply` | applied 1, 2; current version 2; exit code 0 |
| `status` (after) | ledger present, current version 2, pending none, `up-to-date` |
| Grants | `USAGE` on schema + `SELECT/INSERT/UPDATE/DELETE` on all tables granted to `p86t03_app` |
| App-role verification | `p86t03_app` reads `schema_version` (max version 2) and lists `employee`, `app_user`, `schema_version`, `user_session` |

Migration checksums and physical schema were not altered; only existing migrations
`V001__employee.sql` and `V002__security.sql` were applied.

### 4.1 Role identity used during Task 03

| Item | Value |
|---|---|
| Migration target database | `p86t03_app` |
| Migration connection role (username) | `p86t03_owner` (retained task evidence; see below) |
| Backend serving database | `p86t03_app` |
| Backend serving connection role (username) | `p86t03_app` |
| Test database | `p86t03_test` |
| Test database opened at runtime | No |

1. **Migration execution role (V001, V002):** `p86t03_owner` — the superuser role created by
   `initdb` and used as the migration owner. Retained task evidence identifies this role as
   the migration owner (cluster provisioned with `p86t03_owner` as superuser/migration owner;
   the migration runner was invoked with the owner DSN, `apply` reported `applied 1, 2`,
   `current version 2`, exit 0, and post-apply status showed `ledger present`). The sanitized
   command record does not print the DSN username, so the role is identified from provisioning
   evidence rather than from a captured DSN string. Retained evidence supports `p86t03_owner`;
   it is not inferred from the database name.
2. **Backend serving role:** `p86t03_app` — a least-privilege `LOGIN` role
   (`NOSUPERUSER`, `NOCREATEDB`, `NOCREATEROLE`, `INHERIT`) connecting to database
   `p86t03_app`. The serving process used the `p86t03_app` DSN, passed the startup schema
   gate, and served health/401.
3. **Test database access:** no runtime test role opened `p86t03_test`. The application
   never opens the test DSN; `ATTENDANCE_TEST_DATABASE_URL` was configured and verified to
   resolve to a distinct identity (app DB vs. test DB) by the startup gate and by
   `run_migrations.py`'s identity comparison. No test-suite connection to the disposable
   instance was made.
4. **Runtime role permissions:** `USAGE` on schema `public` plus `SELECT/INSERT/UPDATE/DELETE`
   on all tables; role attributes confirmed via `pg_roles` (`rolsuper=f`, `rolcreatedb=f`,
   `rolcreaterole=f`, `rolcanlogin=t`). The runtime role could read `schema_version` and
   the application tables but could not create/drop objects.

---

## 5. Startup refusal matrix (Stage 2)

All runs used `tools/run_api.py` on `127.0.0.1:58080` with a temporary `DATA_DIR`.
No API listener remained after any refusal.

| Case | Configuration | Observed result | Exit code |
|---|---|---|---|
| Missing DSNs | `ATTENDANCE_DATABASE_URL` and `ATTENDANCE_TEST_DATABASE_URL` unset | Entered the bounded startup retry loop (transient `DATABASE_UNAVAILABLE`); exhausted 20 attempts in 286.4 s, then refused | 4 (`DATABASE_UNAVAILABLE`) |
| App DSN == test DSN | both DSNs identical | `TEST_DATABASE_TARGET_REJECTED`: application and test database targets resolve to the same database | 4 |
| Empty / un-migrated schema | app DSN → `p86t03_test` (no ledger) | `MIGRATION_LEDGER_MISSING`: the application database has no migration ledger | 4 |
| Unreachable endpoint | app DSN → port 59999 | Entered the bounded startup retry loop (transient `DATABASE_UNAVAILABLE`); exhausted 20 attempts, then refused | 4 |

Exit codes 2 (invalid configuration) and 3 (single-instance guard) were not exercised by
a refusal in this matrix but are covered by the offline suites (§9). The single-instance
guard refusal itself is recorded in §7.

Credential hygiene: no DSN, password, or driver text appeared in any refusal message.

---

## 6. Successful backend serving (Stage 3)

Environment: app DSN `p86t03_app`, test DSN `p86t03_test`, `DATA_DIR` = temporary dir,
`API_HOST=127.0.0.1`, `API_PORT=58080`.

| Check | Result |
|---|---|
| Process | `uvicorn` started; log `Application startup complete.` / `Uvicorn running on http://127.0.0.1:58080` |
| Listener | `127.0.0.1:58080` (loopback only) |
| Health `GET /api/v1/health` | `HTTP/1.1 200 OK`, body `{"status":"ok"}` |
| Health headers | `content-type: application/json`, `x-request-id` present |
| Protected `GET /api/v1/employees` (no auth) | `HTTP/1.1 401 Unauthorized`, body `{"error":{"code":"AUTHENTICATION_REQUIRED",...}}` |
| Protected `GET /api/v1/users` (no auth) | `HTTP/1.1 401 Unauthorized`, same shape |
| Session cookie | None set on either response |
| Audit/attendance state | `DATA_DIR` contained only `api_guard.lock`; no attendance, audit or manifest files were created by startup or the health/401 probes |

`SOURCE-VERIFIED` → `TASK03-EXECUTED`.

---

## 7. Single-instance guard (Stage 4)

With the first serving process healthy on `127.0.0.1:58080`, a second process was started
with the same `DATA_DIR`:

| Check | Result |
|---|---|
| Second process exit code | 3 |
| Second process message | `the single-instance startup guard is already held by another process; refusing to start the API` |
| First process | Remained healthy (`GET /api/v1/health` → 200) |
| Listener | Only one listener on `58080` |

Restart after abnormal termination was also verified: after killing the first process, a new
process acquired the guard and served health `200` (the stale guard file did not block
startup).

---

## 8. Graceful shutdown and restart (Stage 4 continued)

Graceful shutdown was driven through uvicorn's Windows interrupt path (`CTRL_BREAK_EVENT`,
the automated equivalent of Ctrl+C; uvicorn logged the normal shutdown sequence):

| Cycle | Start health | Shutdown log | Exit code | Listener after shutdown | Restart health |
|---|---|---|---|---|---|
| 1 | 200 | `Shutting down` / `Waiting for application shutdown.` / `Application shutdown complete.` / `Finished server process` | 3 | closed | 200 |
| 2 | 200 | same | 3 | closed | 200 |

The observed exit code `3` is the Windows control-event termination code; uvicorn's own
shutdown sequence completed in both cycles and the guard lock was released (listener
closed), so the process was not left in a broken state. **Limitation (kept visible):** an
application exit code of `0` was **not** demonstrated by those two executions — only the
Windows control-event code `3` was observed. The application's documented clean-exit path
returns `0` (see `tools/run_api.py` `main`, which returns 0 after `run_server` returns
without an exception), but that `0` was not observed at runtime in this task.

---

## 9. Testing

### Focused suites

| Command | Result |
|---|---|
| `pytest -q tests/test_api_startup_gate.py tests/test_api_physical_gate.py tests/test_api_guard.py tests/test_startup_schema.py tests/test_startup_retry.py` | 142 passed, 3 skipped, exit 0, 77.98 s |
| `pytest -q tests/test_api.py` | 32 passed, exit 0, 12.48 s |

### Full backend suite

| Command | Result |
|---|---|
| `pytest -q` (full suite) | 4463 passed, 43 skipped, exit 0, 462.14 s |

No opt-in integration tests were added; no database is provisioned or deleted by the
ordinary test run.

---

## 10. Modified and added files

| File | Change | Lines | Size (bytes) | SHA-256 |
|---|---|---|---|---|
| `docs/CONFIGURATION_AND_LIMITATIONS.md` | Factual status updates for Task 03 (4 edits) | 546 | 36662 | `9f1f218eda468daff12beb1363a044d37da5809b21ef2bcd7c453dfff080db42` |
| `docs/P8_6_TASK_03_POSTGRESQL_SERVING_VALIDATION_REPORT.md` | New report (this file) | (see handoff) | (see handoff) | (see handoff) |

No application source, migration, configuration, Docker Compose or test file was modified.
The pre-existing Task 02 working-tree changes (audit writer/rotation, docs, ledger,
report, tests) were left untouched and are not part of this task's diff.

---

## 11. Cleanup evidence

All task-created resources were removed:

| Resource | Status |
|---|---|
| Backend processes on `58080` | Stopped; `port 58080 closed` verified |
| Disposable PostgreSQL on `55432` | `pg_ctl -m fast stop` succeeded; `port 55432 closed` verified |
| Temporary cluster/data dir (`%TEMP%\p86t03`) | `rm -rf` completed; directory no longer exists |
| Temporary databases `p86t03_app`, `p86t03_test` | Removed with the cluster |
| Temporary roles `p86t03_owner`, `p86t03_app` | Removed with the cluster |
| Temporary passwords, env file, scripts, logs | Removed with the temp dir |
| User's PostgreSQL on `5432` (PID 5504) | **Untouched and still running** after cleanup |

---

## 12. Remaining limitations and unresolved findings

- **F-P83-02 remains OPEN.** Runtime validation was executed, but closure requires
  owner acceptance recorded in `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` (not done here).
- **P8.5 acceptance is still PENDING** and release packaging readiness remains FAIL;
  this task does not change that.
- Validation used a disposable, loopback-only instance on a developer workstation; it
  does not constitute production deployment acceptance, real biometric/attendance
  lifecycle testing, or release clearance.
- The refusal matrix's missing-DSN and unreachable-endpoint cases exercise the bounded
  retry path (20 attempts) rather than an immediate refusal; observed refusal text and
  exit code 4 are recorded.
- POSIX single-instance guard behaviour remains `NOT VERIFIED` (Windows-only test
  environment).
- No concurrent-initialization stress test or production-like filesystem validation was
  performed.
- The guard's exit code on a graceful control-event shutdown was observed as 3; see §8.

---

## 13. Handoff

1. Result: **PASS WITH FINDINGS**.
2. PostgreSQL-backed serving lifecycle: **actually executed** (`TASK03-EXECUTED`).
3. Test results: focused 142 passed / 3 skipped; `test_api` 32 passed; full suite
   4463 passed / 43 skipped; all exit 0.
4. Defects: none discovered in the serving lifecycle under test.
5. Cleanup status: complete; all task-created resources removed; user's PostgreSQL
   untouched.
6. Git status: the final working tree contains the pre-existing Task 02 changes;
   Task 03 additionally modified `docs/CONFIGURATION_AND_LIMITATIONS.md` and added
   `docs/P8_6_TASK_03_POSTGRESQL_SERVING_VALIDATION_REPORT.md`. The exact final
   `git status --short` is recorded in §2.1. No Git index or history operation was
   performed.
7. Report path and final metadata: `docs/P8_6_TASK_03_POSTGRESQL_SERVING_VALIDATION_REPORT.md` — line count, byte size and SHA-256 are reported in the task handoff message (self-referential values are not embedded).

**Stop. Awaiting owner review. Task 04 not started.**
