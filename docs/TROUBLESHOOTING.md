# Troubleshooting Guide

Diagnosing the AI-Powered Visual Attendance System safely: common symptoms, their
supported causes, read-only diagnostic steps, and — only where the implementation or an
accepted procedure supports it — a safe remediation.

**This document does not create capabilities.** It records what the source code, the test
suite and the accepted operational documents already establish. Where a behaviour has
never been exercised, the entry says so instead of inventing a recovery path.

---

## 1. Purpose and safety boundaries

### 1.1 Who this is for

Developers and operators of a single-host, single-process installation: one FastAPI
backend (`/api/v1`), one Next.js dashboard acting as a same-origin BFF, one PostgreSQL
database, and two append-only local journals (attendance and audit). The authoritative
operational procedures live in [`OPERATIONS_RUNBOOK.md`](OPERATIONS_RUNBOOK.md); this
guide helps you identify *which* procedure applies before you run it.

### 1.2 Safety rules that hold for every entry below

- **Never edit an append-only journal.** `data/attendance/` and the audit installation
  (`audit.jsonl`, `manifest.jsonl`, `archive/`) are evidence. There is no repair mode;
  hand-editing breaks the hash chain and turns a recoverable state into an unverifiable
  one. `SOURCE-VERIFIED`
- **Never delete, truncate or re-create a manifest** to get past an integrity error.
  `SOURCE-VERIFIED` (no such command exists)
- **Never retry a mutation blindly after an uncertain outcome.** Inspect the business
  state first — see §11.3 and §11.4. `SOURCE-VERIFIED` (`src/api.py`,
  `src/audit_service.py`)
- **Never disable a security control to unblock yourself.** There is no switch to
  disable authentication, authorization, the trusted-`Origin` guard, the audit writer or
  audit verification; do not add one as a "temporary" workaround. `SOURCE-VERIFIED`
- **Preserve evidence before intervening.** Stop the application, copy nothing to a
  public location, and record what you observed before changing state.
- **Never paste secrets.** DSNs, passwords, session cookies, `ATTENDANCE_*` values and
  real employee/biometric data must not appear in an issue, report, log excerpt or chat.
  The repository's tools print `dbname`/`host`/`port` only. `SOURCE-VERIFIED`
- **Do not treat this guide as production acceptance.** Deployment-level CORS, TLS and
  reverse-proxy behaviour are `NOT VERIFIED`, and full database-backed serving startup
  was never validated (F-P83-02, Low, **OPEN**).

### 1.3 Evidence labels

| Label | Meaning |
|---|---|
| `SOURCE-VERIFIED` | Established by reading the implementation in this repository. |
| `TEST-VERIFIED` | Covered by an automated test recorded in this repository. |
| `P8.3 EXECUTED` | Observed in the P8.3 clean-deployment and recovery checkpoint. |
| `PHASE 6 EXECUTED` | Observed in the Phase 6 container activation checkpoints. |
| `NOT VERIFIED` | Never exercised; do not assume it works. |

Findings keep the identifiers, severities and dispositions recorded in
[`CONFIGURATION_AND_LIMITATIONS.md`](CONFIGURATION_AND_LIMITATIONS.md) §9 and
[`PHASE_OWNER_ACCEPTANCE_LEDGER.md`](PHASE_OWNER_ACCEPTANCE_LEDGER.md). Nothing in this
guide closes, downgrades or reinterprets one.

### 1.4 Command conventions

- Run backend commands **from the repository root**, with the project virtual
  environment's interpreter (for example `.venv/Scripts/python.exe` on Windows,
  `.venv/bin/python` on Linux/macOS). `.env` discovery depends on the working directory
  (§3.4). `SOURCE-VERIFIED`
- Run frontend commands from `frontend/` with `npm`.
- Prefer read-only commands first: `--print-bind`, `run_migrations.py status`,
  `tools.audit_rotate.py --status`, `tools.audit_verify.py`,
  `tools.attendance_report.py`, `npm run typecheck`.

### 1.5 When to stop and escalate

Stop and escalate when you cannot reconcile a refusal message with the configuration,
when an audit or attendance integrity check fails, when an outcome is uncertain, or when
the only "fix" you can think of is editing evidence or weakening a guard. §14 lists the
criteria.

---

## 2. Quick diagnostic workflow

Work outward from the component that failed; each step is read-only.

1. **Did the process even start?** If the backend exited, its exit code identifies the
   class of refusal (§5.1). If the dashboard is up but shows an error state, go to §9.
2. **Is configuration the problem?** A `ConfigError` raised at import means a value was
   rejected before any connection was attempted (§5.2). `run_api.py --print-bind`
   validates bind configuration without serving. `SOURCE-VERIFIED`
3. **Is the database the problem?** `python tools/run_migrations.py status` reports the
   migration state read-only (§6.4). A `503 DATABASE_UNAVAILABLE` from an endpoint means
   the database could not be reached at request time (§6.3).
4. **Is it authentication or authorization?** `401` means no usable session; `403
   PERMISSION_DENIED` means a usable session without the permission; `403
   ORIGIN_NOT_ALLOWED` means the `Origin` was not trusted (§7, §8, §9.4).
5. **Is it the audit substrate?** `503 AUDIT_UNAVAILABLE` = not attempted; `503
   AUDIT_RESULT_UNCERTAIN` = possibly applied (§11).
6. **Is it the dashboard's BFF?** A `PROXY_*` or `BACKEND_*` code comes from the Next.js
   Route Handler, not the backend (§9).
7. **Have you changed a path or a DSN?** Tools default to `data/audit/` and to
   `ATTENDANCE_DATABASE_URL`; a moved installation needs explicit arguments (§11.7,
   §12.3).

| First symptom | Go to |
|---|---|
| Backend exits on start | §5 |
| `ConfigError` / import failure | §5.2 |
| `503 DATABASE_UNAVAILABLE` | §6.3 |
| Migration tool refusal | §6.4 – §6.6 |
| `401` on every request | §7 |
| `403 PERMISSION_DENIED` | §8 |
| `403 ORIGIN_NOT_ALLOWED` | §9.4 |
| `429 LOGIN_RATE_LIMITED` | §7.5 |
| Dashboard "unavailable" state | §9 |
| `503 AUDIT_*` | §11 |
| `audit_verify` FAIL | §11.6 |
| Tests skipped / not collected | §13 |

---

## 3. Installation and environment problems

### 3.1 Python is missing or the wrong version

- **Symptom:** `python`/`python3` is a Microsoft Store placeholder, or the interpreter
  reports a version other than 3.14.
- **Cause:** The project pins Python **3.14** (`requirements.txt` header; verified on
  Windows x64). Comments in the dependency pins are written against 3.14.
- **Diagnose:** `.venv/Scripts/python.exe --version` (Windows) or
  `.venv/bin/python --version`. On Windows, `py -3 --version` finds a real interpreter
  when `python` is the placeholder.
- **Safe remediation:** Create the virtual environment with a 3.14 interpreter:
  `python -m venv .venv`, then install pinned dependencies.
- **Do not:** install `requirements.txt` into a system interpreter, or "upgrade" pins to
  make an old interpreter accept them.
- **Evidence:** `SOURCE-VERIFIED` (`requirements.txt`, `README.md` §Setup).

### 3.2 `pip install -r requirements.txt` fails

- **Symptom:** a build error or an unsatisfiable pin.
- **Cause (supported):** the pins are exact (`numpy==2.5.3`, `opencv-python==5.0.0.93`,
  `fastapi==0.162.0`, `uvicorn==0.54.0`, `psycopg[binary]==3.3.6`, `argon2-cffi==25.1.0`,
  `pytest==9.1.1`, `python-dotenv==1.2.3`). A mismatched interpreter or platform is the
  usual reason an exact pin cannot be resolved.
- **Diagnose:** confirm the interpreter is the virtual environment's
  (`python -c "import sys; print(sys.executable)"`) and its version.
- **Safe remediation:** recreate the virtual environment with the pinned interpreter and
  reinstall; keep `.venv` git-ignored.
- **Do not:** edit pins to loosen them, or vendor wheels into the repository.
- **Evidence:** `SOURCE-VERIFIED` (`requirements.txt`).

### 3.3 Frontend toolchain is missing or too old

- **Symptom:** `npm ci` fails the engine check.
- **Cause:** `frontend/package.json` declares `"node": ">=20.9.0"`; development used
  Node v24.21.0 with npm 11.19.0.
- **Diagnose:** `node --version`, `npm --version`.
- **Safe remediation:** install a supported Node.js, then `npm ci` in `frontend/`
  (reproducible install from `package-lock.json`).
- **Do not:** replace `npm ci` with an unpinned install that rewrites the lockfile, or
  commit `node_modules/`.
- **Evidence:** `SOURCE-VERIFIED` (`frontend/package.json`, `frontend/README.md`
  §Requirements).

### 3.4 `.env` is ignored or values appear not to apply

- **Symptom:** a changed value in `.env` has no effect, or a variable exported in the
  shell behaves unexpectedly.
- **Cause:** `load_settings()` calls `load_dotenv(override=False)`, so **real environment
  variables win over `.env`**; `python-dotenv` locates `.env` by walking up from the
  **current working directory**; `SETTINGS` is constructed **at import time**, so a
  change requires a restart. `SOURCE-VERIFIED`
- **Diagnose:** run from the repository root; check whether the variable is also exported
  in the shell (`echo "$ATTENDANCE_TRUSTED_ORIGINS"` with care — do not print secrets);
  restart the process after editing `.env`.
- **Safe remediation:** run from the repository root and restart the backend.
- **Do not:** add a second `.env` in a subdirectory, or force `override=True` as a fix.
- **Evidence:** `SOURCE-VERIFIED` (`src/config.py`, `src/logging_setup.py`);
  `CONFIGURATION_AND_LIMITATIONS.md` §1.3.

### 3.5 Placeholder values were never replaced

- **Symptom:** the database refuses to start, or a connection fails with credentials that
  look like placeholders.
- **Cause:** `.env.example` uses `CHANGE_ME` throughout by design; Compose's
  `POSTGRES_PASSWORD` has no `:-` fallback, so an unset value becomes an empty string and
  the official PostgreSQL image refuses to initialise.
- **Diagnose:** check that every `CHANGE_ME` in your local `.env` was replaced, **without
  printing values**.
- **Safe remediation:** replace the placeholders locally in the git-ignored `.env`.
- **Do not:** commit a real `.env`, or set a default password in `docker-compose.yml`.
- **Evidence:** `SOURCE-VERIFIED` (`.env.example`, `docker-compose.yml`);
  `CONFIGURATION_AND_LIMITATIONS.md` §2.3.

---

## 4. Python environment and dependency problems

### 4.1 `ModuleNotFoundError: src...` when running pytest

- **Symptom:** collected tests fail to import `src.*`.
- **Cause:** the project root is not on `sys.path`.
- **Diagnose:** `pytest.ini` sets `testpaths = tests` and `pythonpath = .`.
- **Safe remediation:** run pytest from the repository root with the project's
  interpreter: `.venv/Scripts/python.exe -m pytest tests/ -v`.
- **Do not:** add `conftest.py` path hacks or install the project as a package to work
  around it.
- **Evidence:** `SOURCE-VERIFIED` (`pytest.ini`).

### 4.2 Importing the API pulls in OpenCV

- **Symptom:** importing `src.api` loads `cv2`, slowing startup or failing on a machine
  without the GUI/CPU libraries OpenCV expects.
- **Cause:** a transitive import; recorded as **F-P82-03**, Informational, **OPEN**.
- **Diagnose:** confirm the failure is at import of `cv2`, not of the API module itself.
- **Safe remediation:** install the pinned `opencv-python==5.0.0.93` in the project
  environment, as `requirements.txt` already requires.
- **Do not:** stub or monkeypatch `cv2` to make an import succeed.
- **Evidence:** `SOURCE-VERIFIED`; **F-P82-03** remains **OPEN**.

### 4.3 Wrong interpreter for backend commands

- **Symptom:** dependencies "missing" although they were installed.
- **Cause:** a global interpreter is being used instead of `.venv`.
- **Diagnose:** `python -c "import sys; print(sys.executable)"` versus the `.venv` path.
- **Safe remediation:** invoke the `.venv` interpreter explicitly (Windows
  `.venv/Scripts/python.exe`, Linux/macOS `.venv/bin/python`).
- **Do not:** `pip install` into the global interpreter to "fix" it.
- **Evidence:** `SOURCE-VERIFIED` (`README.md` §Setup).

---

## 5. Backend startup and configuration errors

### 5.1 Reading `run_api.py` exit codes

| Exit | Meaning | First diagnostic |
|---|---|---|
| 2 | configuration rejected at load | the message names a setting, never its value |
| 3 | another backend process holds `DATA_DIR/api_guard.lock`, or the OS lock is unsupported | check for a running backend |
| 4 | startup schema gate refusal | `python tools/run_migrations.py status` |

`SOURCE-VERIFIED` (`tools/run_api.py`, `docs/OPERATIONS_RUNBOOK.md` §10). Use
`run_api.py --print-bind` to validate the bind configuration and exit **without
serving**. `SOURCE-VERIFIED`

- **Do not:** delete `api_guard.lock` while a process may still hold it — the OS releases
  the lock when the process ends, and the file is not the lock. `SOURCE-VERIFIED`
- **Do not:** bypass the schema gate by starting uvicorn directly.
- **See also:** §6.4 for the gate's own refusal, §5.7 for the lock.

### 5.2 `ConfigError` while importing `src.config`

- **Symptom:** the process fails before serving; a `ConfigError` (a `ValueError`) is
  raised during import.
- **Cause:** configuration fails closed and loudly. Invalid `APP_ENV`, `DEBUG`,
  `API_HOST`, `API_PORT`, `ATTENDANCE_ALLOW_NON_LOOPBACK_BIND`, `DATA_DIR`/`LOG_DIR`
  shape or a malformed trusted-origin entry raises at construction. `SOURCE-VERIFIED`
- **Diagnose:** read the message; it names the field, not the secret value.
- **Safe remediation:** correct the named setting in `.env` and restart.
- **Do not:** catch or downgrade `ConfigError`, or fall back to a default "just to start".
- **Evidence:** `SOURCE-VERIFIED` (`src/config.py`);
  `CONFIGURATION_AND_LIMITATIONS.md` §1.5; `P8.3 EXECUTED` for the refusal cases.

### 5.3 `API_HOST` refused (loopback rule)

- **Symptom:** `ConfigError` naming `API_HOST`.
- **Cause:** the API is loopback-only by default. `localhost`, any `127.0.0.0/8` address
  and `::1` are accepted; a bare hostname is always refused; a non-loopback IP is refused
  unless `ATTENDANCE_ALLOW_NON_LOOPBACK_BIND` is a strict `true` value.
  `SOURCE-VERIFIED`
- **Diagnose:** check `API_HOST` and the opt-in flag.
- **Safe remediation:** keep loopback for a bare-metal run. Inside the Compose network the
  `backend` service sets the opt-in to `1` for itself and publishes no host port;
  enabling it outside a reviewed reverse-proxy/TLS deployment is **not** supported.
- **Do not:** enable the opt-in merely to reach the API from another machine.
- **Evidence:** `SOURCE-VERIFIED`; `CONFIGURATION_AND_LIMITATIONS.md` §2.1, §6;
  deployment exposure `NOT VERIFIED`.

### 5.4 `API_PORT` refused

- **Symptom:** `ConfigError` naming `API_PORT`.
- **Cause:** the value must be ASCII digits in `[1, 65535]`; signs, decimals and
  non-ASCII digit runs are rejected. `SOURCE-VERIFIED`
- **Safe remediation:** use a plain integer port.
- **Do not:** add a fallback port.
- **Evidence:** `SOURCE-VERIFIED` (`src/config.py`).

### 5.5 Trusted-origin list refused

- **Symptom:** `ConfigError` at load for a wildcard, a URL with a path, a duplicate or a
  malformed entry.
- **Cause:** `ATTENDANCE_TRUSTED_ORIGINS` is an exact allowlist; entries are canonicalised
  and duplicates/invalid entries are configuration errors. An explicitly empty value
  means "no trusted origin" and fails closed. `SOURCE-VERIFIED`
- **Safe remediation:** supply exact canonical origins, comma-separated, then restart.
- **Do not:** use `*`, add a path, or rely on `Referer`/`Host` inference — none exists.
- **Evidence:** `SOURCE-VERIFIED`; `CONFIGURATION_AND_LIMITATIONS.md` §6.1.

### 5.6 `LOG_LEVEL` appears to be ignored

- **Symptom:** an unrecognised level such as `VERBOSE` behaves like `INFO`.
- **Cause:** `LOG_LEVEL` resolves through `logging.getLevelName`; an unrecognised value
  silently falls back to `INFO`. This is a deliberate exception to fail-closed
  configuration. `SOURCE-VERIFIED`
- **Safe remediation:** use a standard level name (`DEBUG`, `INFO`, `WARNING`, `ERROR`,
  `CRITICAL`).
- **Do not:** assume a typo was applied — it was not.
- **Evidence:** `SOURCE-VERIFIED` (`src/logging_setup.py`);
  `CONFIGURATION_AND_LIMITATIONS.md` §1.5.

### 5.7 Log files appear in an unexpected directory (relative `LOG_DIR`)

- **Symptom:** with a relative `LOG_DIR`, the rotating log file is not where you expect.
- **Cause:** the two consumers resolve a relative `LOG_DIR` differently.
  `src/config.py::_resolve_env_path` anchors relative values to `PROJECT_ROOT`;
  `src/logging_setup.py::_resolve_log_dir` returns `Path(os.getenv("LOG_DIR", ...))`
  unchanged, so it is resolved against the **current working directory** at first logger
  use. `SOURCE-VERIFIED`
- **Consequence:** a relative `LOG_DIR` means the configured path and the created
  directory can differ when the process is not started from the repository root. The
  directory is created on first logger use.
- **Safe remediation:** use an **absolute** `LOG_DIR` (as P8.3 did), or always start from
  the repository root.
- **Do not:** assume the log file is missing because logging failed — check both
  candidate directories before drawing a conclusion.
- **Evidence:** `SOURCE-VERIFIED` (`src/config.py`, `src/logging_setup.py`);
  `P8.3 EXECUTED` with absolute `DATA_DIR`/`LOG_DIR`.

### 5.8 The startup schema gate refuses (exit 4)

- **Symptom:** `run_api.py` exits 4 with one sanitized line naming a stable diagnostic
  code.
- **Cause:** the application database's migration ledger must exactly match the shipped
  `migrations/*.sql` files (non-empty, ledger present, beginning at V001, nothing pending,
  consistent versions and checksums). Migrations are never applied at startup.
  `SOURCE-VERIFIED`
- **Diagnose:** `python tools/run_migrations.py status` (read-only: one
  `REPEATABLE READ READ ONLY` snapshot, no advisory lock, no ledger creation, no writes).
  This is the only step that establishes what the gate is objecting to.
- **Before applying anything:** `apply` **changes the database**. It is not a diagnostic
  command and it is not reversible. It requires a backup you have verified, following
  [`OPERATIONS_RUNBOOK.md`](OPERATIONS_RUNBOOK.md) §8 — a byte-for-byte copy of the
  durable artifacts taken with the application stopped, restored into an empty
  destination and re-verified. Be explicit about what that backup covers: there is no
  dump/restore tool in this repository and no database dump was taken in P8.3, so a
  verified **database** backup is `NOT VERIFIED` in this project's history.
- **Safe remediation:** only after that verified backup, apply pending migrations with
  `python tools/run_migrations.py apply`, then restart and confirm `status` reports
  `up-to-date`. Migrations are forward-only, and there is **no supported rollback
  command** — operational rollback means restoring the verified backup (§6.6, §12.2).
- **Do not:** run `apply` to find out what is wrong, hand-edit the ledger, or run ad-hoc
  SQL to satisfy the gate.
- **Evidence:** `SOURCE-VERIFIED`; `P8.3 EXECUTED`;
  `CONFIGURATION_AND_LIMITATIONS.md` §8.

### 5.9 Full serving startup was never validated on this project's host

- **Symptom:** you are looking for a recorded "started and served" evidence trail.
- **Status:** full backend serving startup with a real database (health endpoint,
  protected `401`, controlled shutdown) is **NOT VERIFIED** — F-P83-02, Low, **OPEN**.
- **Safe remediation:** follow the runbook's startup procedure; treat a successful local
  start as your own observation, not as accepted evidence.
- **Do not:** describe the service as validated for deployment on the strength of a local
  start.
- **Evidence:** `NOT VERIFIED`; F-P83-02 **OPEN**.

---

## 6. PostgreSQL connection and migration problems

### 6.1 No DSN configured

- **Symptom:** the migration tool exits 2 with a target refusal; `run_api.py` exits 4 at
  the schema gate.
- **Cause:** `ATTENDANCE_DATABASE_URL` has **no default and no fallback**. Serving also
  requires `ATTENDANCE_TEST_DATABASE_URL` to be present and distinct. `SOURCE-VERIFIED`
- **Safe remediation:** set both DSNs in the git-ignored `.env`.
- **Do not:** point the test DSN at the application database to "make it start".
- **Evidence:** `SOURCE-VERIFIED` (`src/config.py`, `.env.example`);
  `CONFIGURATION_AND_LIMITATIONS.md` §8.

### 6.2 Malformed DSN

- **Symptom:** configuration loads, then the first database use fails
  (`503 DATABASE_UNAVAILABLE`, or tool exit 4).
- **Cause:** DSN **syntax** is not validated at configuration time; it is passed to
  psycopg and parsed at first use. `SOURCE-VERIFIED`
- **Diagnose:** re-check the connection string; the tool prints `dbname`/`host`/`port`
  only, never the DSN.
- **Safe remediation:** correct the connection string and restart.
- **Do not:** add syntax validation to `src/config.py` as a troubleshooting change — that
  is a design change with tests, covered by the configuration change-control rules.
- **Evidence:** `SOURCE-VERIFIED`; `CONFIGURATION_AND_LIMITATIONS.md` §1.5, §8.

### 6.3 `503 DATABASE_UNAVAILABLE` at request time

- **Symptom:** every protected request answers `503 DATABASE_UNAVAILABLE`.
- **Cause (supported):** the database is unreachable, or the driver fails.
- **Diagnose:** confirm the server is running, reachable on the configured host/port, and
  that the credentials are correct; check the backend log line (sanitized).
- **Safe remediation:** restore database availability first. What you may then do depends
  on the request you sent:
  - **Read-only requests** — a `GET` route that failed this way has changed nothing; retry
    it once availability is restored.
  - **Mutating requests** — employee create/update/deactivate, check-out, and the three
    state-changing user-administration routes: do **not** retry on the assumption that the
    first attempt failed. The same `503 DATABASE_UNAVAILABLE` code covers two different
    outcomes (`src/api.py` `_record_unexpected_failure`):
    - the connection could not be opened, so **nothing was applied** — recorded as
      `not_applied` with reason `DATABASE_UNAVAILABLE`;
    - a database-shaped failure occurred after a statement may have run — recorded as
      `DATABASE_OUTCOME_UNKNOWN`, and answered with the same 503 status, the same stable
      code and the sanitized uncertainty message.

    Determine whether the operation was applied **before** retrying, using read-only
    routes, and continue from the state you establish. No idempotency guarantee exists:
    the routes are not documented as idempotent, carry no idempotency key, and nothing in
    the accepted evidence provides one, so a blind retry of an applied mutation duplicates
    it.
- **Do not:** retry a mutation merely because the answer was 503; assume either "applied"
  or "not applied"; repoint the application at `ATTENDANCE_TEST_DATABASE_URL` as a
  workaround; or introduce a retry loop around a mutation.
- **Related:** `AUDIT_RESULT_UNCERTAIN` (§11.2), `PERSISTENCE_UNCONFIRMED` (§10.5) and
  `DATABASE_OUTCOME_UNKNOWN` (§11.3) are the same class of problem — the mutation may have
  applied and the result could not be confirmed. The audit semantics are in
  `API_REFERENCE.md` §9.1 and `OPERATIONS_RUNBOOK.md` §7.7. `SOURCE-VERIFIED`
- **Evidence:** `SOURCE-VERIFIED` (`src/api.py`, `src/audit_schema.py`);
  `OPERATIONS_RUNBOOK.md` §10.

### 6.4 Test-DSN collision protection

- **Symptom:** the migration tool refuses a target, or a Tier-2 suite refuses to start,
  with a distinctness/collision message.
- **Cause:** the application DSN and the test DSN must describe **different** databases.
  Comparison uses normalized identity (`dbname`, `host`, `port`; local host aliases
  collapsed, libpq's default port 5432 applied, rerouting keys `hostaddr`/`service`
  refused as ambiguous). An unparseable configured test DSN is treated as a possible
  collision and refused (fail closed). `SOURCE-VERIFIED`
- **Diagnose:** run the migration tool's `status`; it prints the target as
  `dbname=… host=… port=…`.
- **Safe remediation:** use two genuinely distinct databases.
- **Do not:** exploit an alias spelling to make two identical targets compare unequal, or
  remove the test DSN from configuration while it is still in use by tests.
- **Evidence:** `SOURCE-VERIFIED` (`src/db_target.py`, `src/test_database_guard.py`,
  `tools/run_migrations.py`); `TEST-VERIFIED` (`tests/test_test_database_guard.py`,
  `tests/test_db_target.py`).

### 6.5 Tier-2 tests refuse or skip despite a configured DSN

- **Symptom:** PostgreSQL suites skip with a stated reason, or refuse to start.
- **Cause:** they require `ATTENDANCE_TIER2_OPT_IN` to be exactly `1`, both DSNs, and
  positive server-side verification of the guard marker table
  (`_phase3_test_guard` with the fixed marker literal) plus ledger agreement and DSN
  distinctness. Only the owner provisions the marker row and the migration ledger.
  `SOURCE-VERIFIED`
- **Safe remediation:** leave them skipped in ordinary offline runs; when Tier-2 work is
  authorized, follow the owner-provisioned setup and opt in per shell.
- **Do not:** create the marker row yourself, or point the guard at a shared database.
- **Evidence:** `SOURCE-VERIFIED`; `TEST-VERIFIED` (`tests/test_tier2_*.py`,
  `tests/test_test_database_guard.py`).

### 6.6 Migration tool exit codes and failure handling

| Exit | Meaning | Safe next step |
|---|---|---|
| 0 | success (status read, or apply completed) | — |
| 1 | unexpected internal error | capture the message, escalate |
| 2 | configuration/target refusal | fix configuration or target |
| 3 | another run holds the advisory lock; nothing changed | wait, then retry |
| 4 | database unavailable / driver failure | restore database availability |
| 5 | migration refused or failed | read the version/category, stop |
| 6 | run completed but lock cleanup failed — **outcome unconfirmed** | re-run `status` before anything else |

`SOURCE-VERIFIED`. There is **no supported rollback command**: operational rollback means
restoring a verified backup. `SOURCE-VERIFIED`

- **Do not:** hand-edit the ledger table or a migration file; treat exit 6 as success; or
  retry `apply` after exit 6 without establishing state via `status`.
- **Evidence:** `SOURCE-VERIFIED` (`tools/run_migrations.py`);
  `OPERATIONS_RUNBOOK.md` §6.4–§6.5. Real application of migrations against a real
  database is **NOT VERIFIED** in this project's history.

---

## 7. Authentication and session-cookie problems

### 7.1 Every request answers `401 AUTHENTICATION_REQUIRED`

- **Symptom:** protected routes answer `401` even though you signed in.
- **Cause (supported):** no usable session — the cookie is absent, malformed, expired,
  revoked, or the account is inactive. Login failures are deliberately uniform, so the
  response does not distinguish the cases. `SOURCE-VERIFIED`
- **Diagnose:** confirm the browser sends `va_session` for path `/api/v1`; confirm the
  session age; check the backend log.
- **Safe remediation:** sign in again.
- **Do not:** bypass authentication, widen the cookie's path/`Domain`, or add a debug
  header that identifies the user.
- **Evidence:** `SOURCE-VERIFIED`; `API_REFERENCE.md` §3.

### 7.2 Sessions expire sooner than expected

- **Symptom:** a working session stops working.
- **Cause:** the policy is 8 h sliding idle and 12 h absolute from issuance, and the
  absolute cap is not extendable by activity; the cookie's `Max-Age` is 43,200 s, equal to
  the absolute cap. `SOURCE-VERIFIED`
- **Safe remediation:** sign in again.
- **Do not:** raise the lifetimes as a troubleshooting step — the policy is an
  owner-approved constant change with tests.
- **Evidence:** `SOURCE-VERIFIED` (`SESSION_POLICY`, `SESSION_COOKIE`);
  `TEST-VERIFIED` (`tests/test_api_cookies.py`, `tests/test_session_service.py`).

### 7.3 The cookie is not stored or not sent

- **Symptom:** login succeeds (`200` with `Set-Cookie`) but subsequent requests are
  unauthenticated.
- **Cause (supported):** the cookie is `HttpOnly`, `SameSite=Lax`, path `/api/v1`, no
  `Domain`, and `Secure` in `staging`/`production` only. A dashboard served over plain
  HTTP while the backend runs with `APP_ENV=production` will not receive a `Secure`
  cookie. A cookie set for a different path is not sent. `SOURCE-VERIFIED`
- **Diagnose:** inspect the `Set-Cookie` attributes and the request the browser issues;
  confirm `APP_ENV` and the scheme actually in use.
- **Safe remediation:** match `APP_ENV` to the scheme you are really serving (development
  over loopback HTTP), or serve the production-shaped deployment over HTTPS.
- **Do not:** remove `HttpOnly`/`Secure`/`SameSite`, or set a `Domain` to share the cookie
  more widely.
- **Evidence:** `SOURCE-VERIFIED`; `TEST-VERIFIED` (`tests/test_api_cookies.py`);
  `CONFIGURATION_AND_LIMITATIONS.md` §6.3.

### 7.4 Origin rejection during sign-in

- **Symptom:** login/logout answer `403 ORIGIN_NOT_ALLOWED`.
- **Cause:** the request's `Origin` was missing, duplicated, `null`, malformed or not in
  `ATTENDANCE_TRUSTED_ORIGINS`. There is no `Referer` fallback, no `Host`/`X-Forwarded-*`
  inference and no disable switch. `SOURCE-VERIFIED`
- **Diagnose:** compare the exact dashboard origin (scheme, host and port) with the
  allowlist.
- **Safe remediation:** add the exact origin and restart the backend.
- **Do not:** disable the guard, add a wildcard, or strip the `Origin` header from the
  proxy.
- **Evidence:** `SOURCE-VERIFIED`; `API_REFERENCE.md` §8; §9.4 below.

### 7.5 `429 LOGIN_RATE_LIMITED` persists

- **Symptom:** a user cannot sign in for a while.
- **Cause:** 5 failed attempts for one normalized username within a 15-minute window.
  The limiter is **process-local** and does not coordinate across processes; `Retry-After`
  is returned. `SOURCE-VERIFIED`
- **Safe remediation:** wait for the window to expire, or restart the process (which
  clears in-memory counters).
- **Do not:** add an unlock/bypass endpoint, or raise the bounds to unblock one user.
- **Evidence:** `SOURCE-VERIFIED` (`src/login_throttle.py`);
  `TEST-VERIFIED` (`tests/test_login_throttle.py`).

### 7.6 Authentication is configured but you expect an anonymous mode

- **Symptom:** you are looking for a way to disable sign-in.
- **Status:** no such switch exists; there is no configuration flag to disable
  authentication, authorization, the Origin guard or audit verification.
  `SOURCE-VERIFIED`
- **Safe remediation:** for offline UI work use `DASHBOARD_DATA_MODE=fixtures` in a
  development build, which serves synthetic data without reaching the backend.
- **Do not:** add an authentication bypass to make local work easier.
- **Evidence:** `SOURCE-VERIFIED`; `frontend/README.md` §Development fixtures.

---

## 8. Authorization and role-permission problems

### 8.1 `403 PERMISSION_DENIED` for a signed-in user

- **Symptom:** a valid session is refused on a route.
- **Cause:** the role lacks the required permission. Permissions are fixed per role in
  `src/authz.py` and are never read from the client; unknown roles and inactive users
  grant nothing. `SOURCE-VERIFIED`
- **Diagnose:** compare the account's role with the route's required permission in
  [`API_REFERENCE.md`](API_REFERENCE.md) §4.
- **Safe remediation:** use an account whose role holds the permission.
- **Do not:** change the role matrix in code to "test" a feature, or accept a role or
  permission from the client.
- **Evidence:** `SOURCE-VERIFIED` (`src/authz.py`); `TEST-VERIFIED`
  (`tests/test_authz.py`, `tests/test_api_rbac.py`).

### 8.2 A permission exists but no route uses it

- **Symptom:** `audit:read` is granted to `Auditor` but no endpoint requires it.
- **Status:** expected. `audit:read` is unused by any route. `SOURCE-VERIFIED`
- **Safe remediation:** none needed; treat it as current behaviour, not a bug to patch
  during troubleshooting.
- **Evidence:** `SOURCE-VERIFIED`; `API_REFERENCE.md` §10.

### 8.3 Only the Admin role was exercised at runtime

- **Symptom:** non-Admin roles behave unexpectedly end to end.
- **Status:** non-Admin runtime RBAC is **NOT VERIFIED** (Phase 6 F6). The matrix and the
  unit-level authorization tests exist, but full runtime behaviour for `HR Manager`,
  `Operator` and `Auditor` was not exercised.
- **Safe remediation:** verify the specific role yourself against a local installation and
  record what you observed; do not generalize from Admin.
- **Evidence:** `NOT VERIFIED`; Phase 6 **F6** retained.

### 8.4 User-administration routes lack CSRF protection

- **Symptom:** you are asked whether `POST /users`, `PATCH /users/{user_id}/role` and
  `POST /users/{user_id}/deactivate` are CSRF-protected.
- **Status:** **`OPEN FINDING`** (retained). These three state-changing routes do **not**
  apply the explicit trusted-`Origin` guard. `GET /users` is read-only and is not part of
  that statement. `SameSite=Lax` is **not** comprehensive CSRF protection: `SameSite` is
  evaluated per site (scheme plus registrable domain), not per origin or port. The
  `users:manage` check is authentication/authorization, not CSRF protection. The BFF does
  not proxy these routes, which does not prevent a direct call to the backend origin.
  `SOURCE-VERIFIED`
- **Safe remediation:** none is documented. Treat this as a security-review item; do not
  claim the routes are protected.
- **Do not:** describe `SameSite=Lax`, the BFF allowlist or the permission check as
  sufficient CSRF controls.
- **Evidence:** `SOURCE-VERIFIED`; preserved from the accepted P8.4.2 correction;
  `API_REFERENCE.md` §8.3; `CONFIGURATION_AND_LIMITATIONS.md` §6.2.

---

## 9. Frontend and BFF proxy problems

### 9.1 `503 BACKEND_NOT_CONFIGURED` / `BACKEND_CONFIGURATION_INVALID`

- **Symptom:** the dashboard shows a real unavailable state and the proxy answers `503`
  with one of these codes.
- **Cause:** `BACKEND_BASE_URL` is missing, or is not an absolute `http(s)` **origin**
  (credentials, query, fragment and path are refused). It is server-only: there is no
  `NEXT_PUBLIC_` variant and the browser never receives it. `SOURCE-VERIFIED`
- **Diagnose:** check `frontend/.env.local` and restart the frontend.
- **Safe remediation:** set the exact origin, for example `http://127.0.0.1:8000`, and
  restart.
- **Do not:** expose it as `NEXT_PUBLIC_*`, or expect fixtures to appear as a fallback —
  there is no fallback from a failed live request to fixture data.
- **Evidence:** `SOURCE-VERIFIED` (`frontend/src/lib/server/handler.ts`, `proxy.ts`);
  `TEST-VERIFIED` (`frontend/tests/proxy.test.ts`).

### 9.2 `404 PROXY_ROUTE_NOT_ALLOWED`

- **Symptom:** a proxy call answers `404` with `PROXY_ROUTE_NOT_ALLOWED`.
- **Cause:** the path is outside the 12-rule allowlist. The allowlist covers health, the
  three authentication routes and the eight business endpoints; the four `/api/v1/users*`
  routes are **not** proxied. `SOURCE-VERIFIED`
- **Diagnose:** compare the requested method/path with the allowlist table in
  [`../frontend/README.md`](../frontend/README.md) §BFF allowlist.
- **Safe remediation:** call a proxied route. There is no documented way to add a rule
  without a reviewed frontend change and tests.
- **Do not:** widen the allowlist locally to reach an unproxied route, and do not treat
  the `404` as a backend outage.
- **Evidence:** `SOURCE-VERIFIED` (`frontend/src/lib/server/proxy.ts`, `handler.ts`);
  `TEST-VERIFIED` (`frontend/tests/proxy.test.ts`).

### 9.3 `405 PROXY_METHOD_NOT_ALLOWED` or `400` from the proxy

- **Symptom:** the proxy answers `405` with an `Allow` header, or `400` for a query.
- **Cause:** the path exists in the allowlist but not for that method; or the query
  parameters are not accepted for that route. `SOURCE-VERIFIED`
- **Safe remediation:** use a supported method/query shape.
- **Do not:** bypass the proxy to reach the backend from the browser for a test.
- **Evidence:** `SOURCE-VERIFIED`; `TEST-VERIFIED` (`frontend/tests/proxy.test.ts`).

### 9.4 Dashboard loads but sign-in fails

- **Symptom:** the UI renders, then login is refused with `403 ORIGIN_NOT_ALLOWED`.
- **Cause:** the dashboard's origin is not in the backend's
  `ATTENDANCE_TRUSTED_ORIGINS`; the BFF forwards the browser's `Origin` unchanged.
  `SOURCE-VERIFIED`
- **Safe remediation:** add the exact dashboard origin to the backend configuration and
  restart the backend.
- **Do not:** drop or rewrite the `Origin` header in the proxy.
- **Evidence:** `SOURCE-VERIFIED`; `frontend/README.md` §Backend configuration.

### 9.5 Fixtures do not appear

- **Symptom:** `DASHBOARD_DATA_MODE=fixtures` seems ignored.
- **Cause:** fixture mode requires `NODE_ENV === "development"` **and** the exact value
  `fixtures`; production builds ignore it entirely. `SOURCE-VERIFIED`
- **Safe remediation:** use `npm run dev` with the variable set in
  `frontend/.env.local`.
- **Do not:** enable fixtures in a production build or with real attendance data.
- **Evidence:** `SOURCE-VERIFIED`; `TEST-VERIFIED` (`frontend/tests/fixtures.test.ts`).

### 9.6 Frontend cannot be reached at all

- **Symptom:** nothing is listening on the dashboard port.
- **Cause (supported):** the dev server is not running, or dependencies were never
  installed from the lockfile.
- **Diagnose:** confirm the process is running and the port matches; check the terminal
  output.
- **Safe remediation:** `cd frontend && npm ci && npm run dev`.
- **Do not:** change `next.config.ts` or the port scheme to work around a failed install.
- **Evidence:** `SOURCE-VERIFIED` (`frontend/package.json`, `frontend/README.md`).
  Deployment-level proxy/TLS behaviour remains `NOT VERIFIED`.

---

## 10. Attendance and employee API errors

### 10.1 `404 EMPLOYEE_NOT_FOUND`

- **Cause:** no employee exists for that identifier in the database. `SOURCE-VERIFIED`
- **Safe remediation:** confirm the identifier; the API does not create employees
  implicitly.
- **Do not:** insert rows by hand to make a request pass; employee data is repository
  owned.
- **Evidence:** `SOURCE-VERIFIED`; `API_REFERENCE.md` §5.

### 10.2 `409 EMPLOYEE_EXISTS`

- **Cause:** the employee identifier already exists. `SOURCE-VERIFIED`
- **Safe remediation:** use a new identifier, or update the existing record through the
  supported route.
- **Do not:** delete the existing employee to reuse the ID; deactivation is the supported
  lifecycle action and is audited.
- **Evidence:** `SOURCE-VERIFIED`; `API_REFERENCE.md` §5.

### 10.3 `400 REQUEST_INVALID` / `EMPLOYEE_INVALID`

- **Cause:** the request body or path failed validation. These codes never include the
  offending value in the response. `SOURCE-VERIFIED`
- **Safe remediation:** re-read the schema in [`API_REFERENCE.md`](API_REFERENCE.md) §5
  and correct the payload.
- **Evidence:** `SOURCE-VERIFIED`.

### 10.4 `409 CHECKOUT_REJECTED` with a `reason`

- **Cause:** the rejection reason is one of `EMPLOYEE_INACTIVE`, `NO_OPEN_SESSION` or
  `CHECKOUT_COOLDOWN`. `SOURCE-VERIFIED`
- **Safe remediation:** inspect the reason: reactivate through the supported route, check
  in first, or wait out the cooldown. Cooldowns are engine-lifetime state
  (300 s initial engineering values, not calibrated policy).
- **Do not:** retry in a loop to defeat the cooldown; the boundary is exact and
  non-refreshing.
- **Evidence:** `SOURCE-VERIFIED` (`src/attendance.py`);
  `TEST-VERIFIED` (`tests/test_attendance_engine.py`).

### 10.5 `503 PERSISTENCE_REJECTED` / `PERSISTENCE_UNCONFIRMED`

- **Cause (supported):** the durable write was rejected, or its outcome could not be
  confirmed. `SOURCE-VERIFIED`
- **Safe remediation:** for an unconfirmed outcome, inspect state before retrying.
- **Do not:** assume the write failed (or succeeded).
- **Evidence:** `SOURCE-VERIFIED`; `API_REFERENCE.md` §9.

### 10.6 Attendance journal read fails

- **Symptom:** `tools/attendance_report.py` exits `2` with no rows printed.
- **Cause:** corrupt or unsupported journal data; reads fail closed rather than skipping
  records. Exit `3` means invalid arguments or dates. `SOURCE-VERIFIED`
- **Safe remediation:** stop, preserve the journal, and inspect the reported category.
- **Do not:** edit or truncate the journal to make the report run; it is append-only
  evidence.
- **Evidence:** `SOURCE-VERIFIED` (`tools/attendance_report.py`);
  `P8.3 EXECUTED` for corrupt-journal refusal.

### 10.7 Attendance pagination or filtering behaves unexpectedly

- **Status:** the attendance endpoints take no query parameters; employee listing is
  keyset-paginated with default 20 / maximum 100, and each request has its own
  consistency boundary (records inserted between requests can change later results).
  `SOURCE-VERIFIED`
- **Safe remediation:** page with the returned cursor semantics; do not infer an
  OFFSET-style stable snapshot.
- **Evidence:** `SOURCE-VERIFIED`; `API_REFERENCE.md` §5; `PAGINATION` in
  `src/config.py`.

### 10.8 The live camera/attendance demo produces nothing

- **Status:** the live demo is not wired to persistence, and the biometric path is
  **NOT VERIFIED** (Phase 6 F4, F5). Real camera, recognition, liveness and POSIX
  file-locking behaviour remain unvalidated.
- **Safe remediation:** treat this as an unvalidated capability; do not debug it against
  real employee biometric data.
- **Do not:** use real biometric data for ordinary contributor validation.
- **Evidence:** `NOT VERIFIED`; Phase 6 **F4**, **F5**.

---

## 11. Audit journal and archive problems

### 11.1 `503 AUDIT_UNAVAILABLE`

- **Meaning:** the audit substrate is restricted, unwritable or otherwise unavailable, and
  **the business operation was not attempted**. `SOURCE-VERIFIED`
- **Diagnose:** check that the audit directory exists and is writable by the process;
  check disk space and permissions. The response is sanitized — no path or OS text.
- **Safe remediation:** restore audit storage, then retry the business operation.
- **Do not:** retry blindly, bypass auditing, or redirect the audit directory to a
  temporary path to make a request pass.
- **Evidence:** `SOURCE-VERIFIED` (`src/api.py`, `src/audit_service.py`);
  `OPERATIONS_RUNBOOK.md` §7.7.

### 11.2 `503 AUDIT_RESULT_UNCERTAIN`

- **Meaning:** the business mutation **may have applied**, and its result could not be
  recorded. `SOURCE-VERIFIED`
- **Diagnose:** inspect the business state through read-only routes **before** any retry.
- **Safe remediation:** if you can establish the state, continue from it; otherwise
  escalate with the observation.
- **Do not:** retry automatically, or assume failure.
- **Evidence:** `SOURCE-VERIFIED`; `API_REFERENCE.md` §9.

### 11.3 `DATABASE_OUTCOME_UNKNOWN`

- **Meaning:** the database outcome cannot be confirmed; it is recorded as an uncertain
  audit outcome (reason code `DATABASE_OUTCOME_UNKNOWN`). `SOURCE-VERIFIED`
- **Diagnose:** stop and investigate; inspect state read-only.
- **Do not:** retry assuming either outcome, or record a conclusion the system did not
  establish.
- **Evidence:** `SOURCE-VERIFIED` (`src/api.py`, `src/audit_service.py`,
  `src/audit_schema.py`).

### 11.4 `audit_verify` FAILS (`HASH_MISMATCH`, `SEQUENCE_INVALID`, …)

- **Meaning:** an integrity failure — malformed line, broken hash link, bad digest,
  duplicate id, sequence gap, timestamp regression or a manifest mismatch. Reads fail
  closed; there is no repair mode. `SOURCE-VERIFIED`
- **Diagnose:** record the reported category and segment/line; run
  `python -m tools.audit_verify` for the full report.
- **Safe remediation:** stop writes, preserve the installation, escalate. Follow
  [`OPERATIONS_RUNBOOK.md`](OPERATIONS_RUNBOOK.md) §9 for restore-from-backup as the
  supported recovery direction.
- **Do not:** repair, truncate, re-create, re-seal or delete any journal or manifest file,
  and do not attempt to recompute hashes.
- **Evidence:** `SOURCE-VERIFIED`; `P8.3 EXECUTED`.

### 11.5 `audit_verify` exit 2 (unreadable/changed) and exit 5 (recovery required)

- **Exit 2:** a file is missing, unreadable or changed, so no reliable verification is
  possible. **Exit 5:** a documented crash state. `SOURCE-VERIFIED`
- **Safe remediation:** for exit 5, use only the exact command in
  [`OPERATIONS_RUNBOOK.md`](OPERATIONS_RUNBOOK.md) §7.5: `--register-existing` for
  `ARCHIVE_UNREGISTERED`, `--create-active` for `ACTIVE_SEGMENT_MISSING`. For
  `MANIFEST_TORN_TAIL`, stop and escalate.
- **Do not:** improvise a recovery, truncate the manifest tail, or seal twice.
- **Evidence:** `SOURCE-VERIFIED` (`tools/audit_rotate.py`, `tools/audit_verify.py`).

### 11.6 The first rotation fails on a fresh installation — F-P83-01

- **Symptom:** the first rotation attempt prints `Audit operation: FAIL`,
  `Category: UNAVAILABLE`, exit 2; nothing is renamed or sealed.
- **Cause:** on a fresh installation `<audit dir>/archive/` does not exist. The audit
  writer creates only the journal's parent directory; rotation moves the active journal
  into `archive/`, which neither the manifest store nor the CLI creates.
  `SOURCE-VERIFIED`, `P8.3 EXECUTED`
- **Safe remediation:**
  1. **Stop the application first.** Rotation is supported only with no writer running
     ([`OPERATIONS_RUNBOOK.md`](OPERATIONS_RUNBOOK.md) §7.3); rotating while it serves
     produces `CONTENDED` (§11.7), not a seal.
  2. Create **only** the missing directory, `<audit dir>/archive/` — no journal, manifest
     or lock file is created or touched.

     POSIX shell:

     ```bash
     mkdir -p <audit dir>/archive
     ```

     Windows PowerShell:

     ```powershell
     New-Item -ItemType Directory -Force -Path "<audit dir>\archive" | Out-Null
     ```

  3. **Check the installation's status before retrying**, and read it rather than assuming
     the earlier failure changed nothing:

     ```bash
     python -m tools.audit_rotate --status
     ```

  4. Retry the seal, then verify the sealed result:

     ```bash
     python -m tools.audit_rotate
     python -m tools.audit_verify
     ```

     Confirm `Audit rotation: SEALED` with the segment id, record count and archive path,
     then a passing `tools.audit_verify` (PASS, exit 0, one more manifest entry).
- **Do not:** report the failed attempt as a successful rotation, edit any journal or
  manifest file, seal twice, or delete `.rotation.lock` while a writer may be running.
- **Status:** **F-P83-01**, Medium, **OPEN** — an operational prerequisite, not a repaired
  defect.
- **Evidence:** `P8.3 EXECUTED`; `OPERATIONS_RUNBOOK.md` §7.4.

### 11.7 Rotation reports `CONTENDED`

- **Symptom:** `audit_rotate` exit 2 with `Category: CONTENDED`.
- **Cause:** the application is writing, or another rotation holds `.rotation.lock`.
  Rotation is supported only with the application stopped. `SOURCE-VERIFIED`
- **Safe remediation:** stop the application, then retry.
- **Do not:** delete the lock file while a writer may run, or rotate while serving.
- **Evidence:** `SOURCE-VERIFIED`; `OPERATIONS_RUNBOOK.md` §7.3.

### 11.8 Tools operate on the wrong audit installation

- **Symptom:** `--status` reports unexpected segments, or verification covers a different
  installation than you expected.
- **Cause:** the CLI defaults to `<repo>/data/audit/`, while the API derives
  `<DATA_DIR>/audit/audit.jsonl`. With a customised `DATA_DIR`, the tools need an explicit
  `--audit-dir` or `--journal`. `SOURCE-VERIFIED`
- **Safe remediation:** pass the path explicitly and re-check with `--status`.
- **Do not:** move or copy audit files between installations to "align" them; manifest
  archive references are relative to the audit directory.
- **Evidence:** `SOURCE-VERIFIED` (`tools/audit_rotate.py`, `src/audit_layout.py`,
  `src/api_audit.py`).

### 11.9 Retention and offsite copies

- **Status:** `--retention <SEGMENT_ID>` records an owner-approved `archived_offsite`
  decision; nothing is moved or deleted, and offsite copying is an operator
  responsibility outside this repository. A segment whose archive is gone is verified
  through anchors only, which the tool reports explicitly and is **not** full historical
  verification. `SOURCE-VERIFIED`, `P8.3 EXECUTED`
- **Do not:** describe anchor-only verification as a full integrity check, or delete
  archives to save space.

---

## 12. Backup and recovery problems

### 12.1 A restore does not verify

- **Cause (supported):** the copy was incomplete or inconsistent.
- **Safe remediation:** restore again from the **original** backup, following
  [`OPERATIONS_RUNBOOK.md`](OPERATIONS_RUNBOOK.md) §9.
- **Do not:** edit restored files to make verification pass; if the original backup also
  fails, escalate.
- **Evidence:** `SOURCE-VERIFIED`; `P8.3 EXECUTED` for synthetic local backup/restore.
  Real production backup/restore is `NOT VERIFIED`.

### 12.2 There is no rollback command

- **Status:** migrations are forward-only; the tool's own epilog states that operational
  rollback means restoring from a verified backup. `SOURCE-VERIFIED`
- **Safe remediation:** take a backup and confirm it restores **before** any schema
  change. The migration tool does not back up for you.
- **Do not:** hand-write a down-migration during an incident.
- **Evidence:** `SOURCE-VERIFIED`; `OPERATIONS_RUNBOOK.md` §6.5–§6.6.

### 12.3 A moved `DATA_DIR` or DSN changes what you are operating on

- **Cause:** moving `DATA_DIR`, passing a different `--audit-dir`, or switching DSNs makes
  the tools operate on a different installation; the migration ledger and physical schema
  can also disagree. `SOURCE-VERIFIED`
- **Safe remediation:** change these with the application stopped and a verified backup in
  hand; re-check with `--status` and `run_migrations.py status`.
- **Do not:** switch settings mid-incident to "see what happens".
- **Evidence:** `SOURCE-VERIFIED`; `CONFIGURATION_AND_LIMITATIONS.md` §10.

---

## 13. Test and development workflow problems

### 13.1 Backend tests are not collected or fail to import

- **Symptom:** `pytest` collects nothing, or import errors appear.
- **Cause:** wrong working directory, or a non-project interpreter.
- **Safe remediation:** from the repository root run
  `.venv/Scripts/python.exe -m pytest tests/ -v` (Windows) or
  `python -m pytest tests/ -v`.
- **Do not:** point `testpaths` elsewhere or add path shims.
- **Evidence:** `SOURCE-VERIFIED` (`pytest.ini`, `README.md` §Setup).

### 13.2 Tier-2 tests are skipped

- **Symptom:** `tier2`-marked suites skip.
- **Cause:** they require `ATTENDANCE_TIER2_OPT_IN=1` plus a guarded, owner-provisioned
  database. Skipping is the intended default for ordinary offline runs. `SOURCE-VERIFIED`
- **Safe remediation:** accept the skip for offline work; use the owner-provisioned
  database only when Tier-2 verification is authorized.
- **Do not:** create the guard marker row yourself or aim the guard at a shared database.
- **Evidence:** `SOURCE-VERIFIED` (`pytest.ini`, `src/test_database_guard.py`).

### 13.3 A test fails only on some machines

- **Symptom:** a test passes locally and fails elsewhere (or vice versa).
- **Known case:** Phase 6 **F3** records one historically failing test at HEAD `d88658b`
  (`test_cli_refuses_a_wrong_target_before_connecting`), environment-coupled via the
  workspace `.env`. **F2** (logout replay) and **F1** (residual sessions) are also
  retained.
- **Safe remediation:** record the environment, the exact command and the output; do not
  "fix" a test by weakening its assertion.
- **Evidence:** Phase 6 **F1–F3** retained.

### 13.4 Frontend checks

- **Commands:** `npm run test` (Vitest), `npm run lint` (ESLint), `npm run typecheck`
  (`tsc --noEmit`), `npm run build` (Next.js). All are defined in
  `frontend/package.json`. `SOURCE-VERIFIED`
- **Symptom:** a check fails after a dependency change.
- **Safe remediation:** `npm ci` from the lockfile, then re-run the failing check alone.
- **Do not:** loosen TypeScript strictness, disable ESLint rules, or add suppressions to
  make a check pass.
- **Evidence:** `SOURCE-VERIFIED` (`frontend/package.json`, `frontend/README.md`
  §Scripts). The last recorded exit-0 run of lint, typecheck and build together is in
  `P5_9_PHASE5_FINAL_ACCEPTANCE.md` §10 — checkpoint evidence, not a current measurement.

### 13.5 Test counts look inconsistent with an accepted report

- **Cause:** test counts in accepted reports are **checkpoint evidence**, scoped to the
  suite files that checkpoint executed — not the current size of the suite. `vitest list`
  once reported 76 while execution ran 111 (**F-P82-02**, retained); execution is
  authoritative. `SOURCE-VERIFIED`
- **Safe remediation:** measure and record your own run; do not quote a checkpoint total as
  a current total.
- **Evidence:** `P8.2` checkpoint counts; **F-P82-02** retained.

### 13.6 Using real data in development

- **Status:** prohibited. The repository's design and `.gitignore` exclude employee
  biometric data (`data/face_samples/`, `data/embeddings/`, `data/employees/`), exported
  metadata (`data/exports/`), attendance and audit journals, and logs. `SOURCE-VERIFIED`
- **Safe remediation:** use synthetic data and fixtures (`DASHBOARD_DATA_MODE=fixtures` in
  a development build).
- **Do not:** commit, copy to a public location, or attach real biometric or personal data
  to a report.
- **Evidence:** `SOURCE-VERIFIED` (`.gitignore`); `frontend/README.md`.

---

## 14. Known limitations and escalation criteria

### 14.1 Limitations that shape what troubleshooting can conclude

| Limitation | Status | What it means for diagnosis |
|---|---|---|
| Full database-backed serving startup | **NOT VERIFIED** (F-P83-02, Low, **OPEN**) | A local start is your observation, not accepted evidence |
| Deployment CORS / TLS / reverse proxy | `NOT VERIFIED` | Do not assume protections exist; only an in-process probe shows no CORS headers |
| Non-Admin runtime RBAC | `NOT VERIFIED` (Phase 6 F6) | Role behaviour beyond Admin is unproven at runtime |
| Attendance lifecycle | `NOT VERIFIED` (Phase 6 F4) | Operator check-in/check-out routes have offline tests; live lifecycle paths unexercised |
| Biometric recognition / liveness | `NOT VERIFIED`, `INCONCLUSIVE` | Recognition accuracy and spoof resistance are not established |
| End-to-end latency / p99 | `INCONCLUSIVE` / `NOT MEASURED` | No performance guarantee can be quoted |
| Login throttle | process-local | Counters are not shared across processes |
| Locking model | advisory, nonblocking | Only cooperating processes are serialised |
| Exactly-once append / dedup | not claimed | Duplicate `event_id` values are displayed, never de-duplicated |
| Audit-chain repair | none exists | An integrity failure has no in-place repair path |
| Residual sessions / logout replay | Phase 6 F1, F2 retained | Do not conclude logout invalidates every copy |
| CSRF on user administration | **OPEN FINDING** | Three mutating routes are not CSRF-protected |
| Fresh-install audit rotation | **F-P83-01**, Medium, **OPEN** | First rotation needs `<audit>/archive/` |
| Logging path anchoring | `SOURCE-VERIFIED` discrepancy | A relative `LOG_DIR` can resolve differently (§5.7) |
| Documentation defects | **DOC-01–DOC-18**, **OPEN** | Some documentation remains incomplete or uncorrected |

### 14.2 Escalate when

- an audit or attendance integrity check fails (`audit_verify` exit 1, 2 or 5);
- an outcome is uncertain (`AUDIT_RESULT_UNCERTAIN`, `DATABASE_OUTCOME_UNKNOWN`,
  `PERSISTENCE_UNCONFIRMED`, migration exit 6);
- a refusal names a setting you cannot reconcile with the configuration;
- you would need to edit evidence, disable a guard, or widen a security setting to
  proceed;
- a security-sensitive area is involved: authentication, authorization, trusted origins,
  session/cookie policy, audit layout, or the CSRF status of the user-administration
  routes.

### 14.3 What escalation looks like

Record, without secrets or personal data: the exact command, the sanitized message and
code, the exit status, the configuration **names** involved (never values), and what you
observed before and after. Then stop. Do not attempt a speculative repair.

---

## 15. Related documentation

| Document | Use it for |
|---|---|
| [`OPERATIONS_RUNBOOK.md`](OPERATIONS_RUNBOOK.md) | The authoritative start/stop, migration, audit, backup and restore procedures referenced throughout this guide. |
| [`CONFIGURATION_AND_LIMITATIONS.md`](CONFIGURATION_AND_LIMITATIONS.md) | Every environment variable with source-verified defaults and failure behaviour; the findings and limitations register. |
| [`API_REFERENCE.md`](API_REFERENCE.md) | Route inventory, authentication, authorization, payloads, error codes and the retained CSRF limitation. |
| [`../frontend/README.md`](../frontend/README.md) | Dashboard install/run, the 12-rule BFF allowlist, cookie and role-aware UI rules. |
| [`README.md`](README.md) | The documentation index and the meaning of the Current / Evidence / Historical labels. |
| [`PHASE_OWNER_ACCEPTANCE_LEDGER.md`](PHASE_OWNER_ACCEPTANCE_LEDGER.md) | Owner decisions and the limitations retained with each acceptance. |
| [`../CONTRIBUTING.md`](../CONTRIBUTING.md) | Development, testing, documentation and change-control expectations for contributors. |
| [`P8_3_CLEAN_DEPLOYMENT_AND_RECOVERY_REPORT.md`](P8_3_CLEAN_DEPLOYMENT_AND_RECOVERY_REPORT.md) | The clean-deployment and recovery evidence this guide cites for executed behaviour. |
| [`../DEVELOPMENT_STATUS.md`](../DEVELOPMENT_STATUS.md) | What is actually done, in progress or blocked. |

### Status of this document

Written for Phase 8.4 checkpoint **P8.4.7**. It introduces no new capability and resolves
no finding. Every claim carries an evidence label; behaviours never exercised are marked
`NOT VERIFIED`. Markdown rendering was not verified — the checks performed were textual.
