# Contributing

How to work in this repository without weakening its security properties or its evidence
trail. This is a small, owner-controlled project: the conventions below describe what the
repository actually does today, not an idealized process.

---

## 1. Welcome and project scope

The AI-Powered Visual Attendance System is a face-recognition attendance pipeline with a
FastAPI backend (`/api/v1`), a PostgreSQL database for identity and employee metadata, an
append-only attendance journal, an append-only hash-chained audit journal, and a Next.js
dashboard that reaches the backend through a same-origin BFF.

**Scope of a typical contribution:** one narrow, verifiable change — a defect fix, a
bounded feature, a documentation correction or an evidence record — with the tests that
cover it and the documentation that describes it updated in the same change.

**Not in scope without explicit owner authorization:** deployment or production
readiness claims, changes to authentication/authorization/session/Origin/audit
invariants, new dependencies, schema changes, and anything that touches real biometric or
personal data.

The authoritative statement of what is open, unverified or limited is
[`docs/CONFIGURATION_AND_LIMITATIONS.md`](docs/CONFIGURATION_AND_LIMITATIONS.md) §9–§10
and [`docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md`](docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md).
Read them before proposing a change to a sensitive area.

---

## 2. Project architecture overview

| Layer | Location | Responsibility |
|---|---|---|
| Configuration and constants | `src/config.py` | Frozen dataclasses for application constants; validated environment settings; fails closed at import. |
| Database access | `src/db.py`, `src/db_*.py`, `src/*_repository.py` | psycopg-based repositories and the migration executor; SQL stays behind repositories. |
| Domain services | `src/employee.py`, `src/user.py`, `src/session_service.py`, `src/attendance.py`, `src/eligibility.py`, `src/authz.py` | Business rules, permission matrix and lifecycle rules. |
| Audit substrate | `src/audit_*.py` | Append-only hash-chained journal, manifest, rotation and verification. |
| HTTP layer | `src/api*.py` | Route table, authentication, authorization, Origin guard, error envelopes. |
| Tools | `tools/` | Operator CLIs: serving, migrations, audit rotation/verification, enrollment, metadata import/export, reports. |
| Frontend | `frontend/src/` | Next.js dashboard and the server-only BFF Route Handlers. |
| Tests | `tests/`, `frontend/tests/` | pytest suites (backend) and Vitest suites (frontend). |
| Documentation | `docs/` | Current guidance, checkpoint evidence and historical records. |

Design rules that contributors must not break:

- **No side effects on import.** `src/config.py` opens no devices, loads no models and
  creates no directories; `ensure_directories()` is explicit. Importing a module must not
  start work. `SOURCE-VERIFIED`
- **Constants live in code, not `.env`.** Camera, threshold, pagination, session and
  throttle constants are frozen dataclasses; environment variables carry
  environment-specific values only. `SOURCE-VERIFIED` (`ARCHITECTURE.md` D5)
- **The database is reached only through repositories.** No route writes SQL.
  `SOURCE-VERIFIED`
- **Nothing bypasses the audit writer for a mutation.** `SOURCE-VERIFIED`

---

## 3. Repository layout

```text
src/            Production Python code
tests/          pytest suite (API, security, audit, migration, schema, CV)
tools/          Operator and developer CLIs
migrations/     Forward-only SQL migrations (V001 …)
frontend/       Next.js dashboard (src/, tests/, Dockerfile)
docs/           Documentation: current guidance, evidence, history
data/           Runtime data — git-ignored (journals, biometrics, logs)
models/         Model weights — git-ignored, downloaded at runtime
reports/        Evaluation artifacts
notebooks/      Experimentation only; stable logic graduates into src/
```

`data/employees/**`, `data/face_samples/**`, `data/embeddings/**`, `data/exports/**`,
`data/attendance/**`, `data/audit/**`, `data/logs/**`, `models/**` and `.env` are
git-ignored by design. `SOURCE-VERIFIED` (`.gitignore`)

---

## 4. Development prerequisites

| Tool | Requirement | Source |
|---|---|---|
| Python | **3.14** (Windows x64 used during development) | `requirements.txt`, `README.md` §Setup |
| Node.js | **>= 20.9.0** (v24.21.0 used during development) | `frontend/package.json` |
| npm | lockfile-based installs (`npm ci`) | `frontend/package-lock.json` |
| PostgreSQL | only for database-backed work; the offline suite needs none | `pytest.ini`, `src/test_database_guard.py` |

The offline test suite does not require a camera, a database, model weights or biometric
data.

---

## 5. Backend setup

From the repository root:

Bash (Linux/macOS):

```bash
# 1. Virtual environment with a Python 3.14 interpreter
python3 -m venv .venv
source .venv/bin/activate

# 2. Pinned dependencies
python -m pip install -r requirements.txt

# 3. Local environment file (git-ignored; replace every CHANGE_ME)
cp .env.example .env

# 4. Offline verification suite
python -m pytest tests/ -v
```

Windows PowerShell:

```powershell
# 1. Virtual environment with a Python 3.14 interpreter
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Pinned dependencies
python -m pip install -r requirements.txt

# 3. Local environment file (git-ignored; replace every CHANGE_ME)
Copy-Item .env.example .env

# 4. Offline verification suite
python -m pytest tests/ -v
```

Windows cmd:

```bat
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
copy .env.example .env
python -m pytest tests/ -v
```

Windows notes:

- If activation is blocked by the execution policy, allow it for the current shell only:
  `Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned`.
- If `python` opens the Microsoft Store instead of running an interpreter, use the
  launcher form (`py -3 -m venv .venv`, `py -3 -m pip install -r requirements.txt`,
  `py -3 -m pytest tests/ -v`) or the environment's own
  `.venv\Scripts\python.exe -m pytest tests/ -v` without activating.

`SOURCE-VERIFIED` (`README.md` §Setup, `pytest.ini`).

Notes:

- Run backend commands **from the repository root**, in whichever shell you used above:
  `.env` discovery walks upward from the current working directory, and `SETTINGS` is
  built at import time. `SOURCE-VERIFIED`
- `pytest.ini` sets `testpaths = tests` and `pythonpath = .`, so `src.*` imports resolve
  without installing the project. `SOURCE-VERIFIED`
- Serving the API requires both `ATTENDANCE_DATABASE_URL` and a **distinct**
  `ATTENDANCE_TEST_DATABASE_URL`; the startup gate also requires the application
  database's migration ledger to match `migrations/*.sql`. `SOURCE-VERIFIED`

---

## 6. Frontend setup

```bash
cd frontend
npm ci            # reproducible install from package-lock.json
npm run dev       # http://localhost:3000
```

Server-only configuration in `frontend/.env.local` (git-ignored):

```dotenv
BACKEND_BASE_URL=http://127.0.0.1:8000
# DASHBOARD_DATA_MODE=fixtures   # development only; synthetic data
```

`SOURCE-VERIFIED` (`frontend/README.md` §Install and run).

- `BACKEND_BASE_URL` must be an absolute `http(s)` **origin** — no credentials, query,
  fragment or path. It is read only by the Route Handler; there is no `NEXT_PUBLIC_`
  variant, and the browser never receives it. `SOURCE-VERIFIED`
- Fixture mode requires `NODE_ENV === "development"` **and** the exact value `fixtures`;
  production builds ignore it. `SOURCE-VERIFIED`
- The dashboard may load from an origin the backend does not trust, but sign-in will be
  refused with `403 ORIGIN_NOT_ALLOWED`. The fix is backend configuration
  (`ATTENDANCE_TRUSTED_ORIGINS`), never a frontend workaround. `SOURCE-VERIFIED`

---

## 7. Environment and secrets handling

- `.env` and `frontend/.env.local` are git-ignored. Never commit, paste, screenshot or log
  their values. `SOURCE-VERIFIED`
- Real environment variables win over `.env` (`load_dotenv(override=False)`).
  `SOURCE-VERIFIED`
- Security-sensitive names that require deliberate review before change:
  `ATTENDANCE_TRUSTED_ORIGINS`, `ATTENDANCE_ALLOW_NON_LOOPBACK_BIND`, the two DSNs and
  `APP_ENV`. Never widen them "temporarily" to unblock a test.
  `SOURCE-VERIFIED`
- The API stays loopback-only by default. `ATTENDANCE_ALLOW_NON_LOOPBACK_BIND` exists for
  controlled container networking; Compose sets it for its own backend service, which
  publishes no host port. Do not enable it to expose a bare-metal API.
  `SOURCE-VERIFIED`
- A DSN contains credentials: tools print `dbname`/`host`/`port` only, and error payloads
  are sanitized. Keep it that way in anything you add. `SOURCE-VERIFIED`
- No real employee identifiers, attendance records, biometric samples, embeddings,
  session tokens, model weights or production values may be committed or attached to a
  report. Generate synthetic data instead.

---

## 8. Backend test workflow

```bash
# Whole offline suite
.venv/Scripts/python.exe -m pytest tests/ -v

# A focused file or test
.venv/Scripts/python.exe -m pytest tests/test_api_guard.py -v
.venv/Scripts/python.exe -m pytest tests/test_api_guard.py::test_name -v
```

- **Tier-2 (`tier2` marker)** suites connect to PostgreSQL and are **skipped** unless
  `ATTENDANCE_TIER2_OPT_IN=1` **and** both DSNs are configured **and** the guard
  positively verifies its marker row, ledger agreement and DSN distinctness. Only the
  owner provisions that database. `SOURCE-VERIFIED`
- Skipping Tier-2 in an ordinary offline run is the intended behaviour, not a failure.
- Use synthetic data. Real camera feeds, biometric samples and production databases are
  prohibited for ordinary contributor validation.
- Test counts quoted in accepted reports are **checkpoint evidence** for the files that
  checkpoint ran — never a current suite total.

---

## 9. Frontend test workflow

```bash
cd frontend
npm run test          # vitest run
npm run test:watch    # watch mode
```

Test files live in `frontend/tests/` (unit, proxy, component and security suites) with
`setup.ts` and `helpers/`. `SOURCE-VERIFIED` (directory inventory, `vitest.config.mts`).

Fixtures are synthetic by construction; do not replace them with captured production
payloads.

---

## 10. Lint, typecheck, and build commands

| Command | Location | Purpose |
|---|---|---|
| `npm run lint` | `frontend/` | ESLint flat config |
| `npm run typecheck` | `frontend/` | `tsc --noEmit` (strict) |
| `npm run build` | `frontend/` | Next.js production build |
| `python tools/run_api.py --print-bind` | repository root | Validate bind configuration without serving |

`SOURCE-VERIFIED` (`frontend/package.json`, `tools/run_api.py`).

- Do not loosen TypeScript strictness, disable lint rules, or add suppressions to make a
  check pass. Fix the cause.
- `npm run build` is a local build check; it is not evidence that a deployment works.
  Deployment CORS/TLS/reverse-proxy behaviour is `NOT VERIFIED`.

---

## 11. Code quality and design principles

- **Narrow and scoped.** Change the fewest files that fully address the request. No
  opportunistic refactors, restyling or new abstractions in the same change.
- **Fail closed.** Invalid configuration raises (`ConfigError`) instead of falling back;
  ambiguous database identity is refused; corrupt journals fail the read instead of
  skipping records. New code must preserve that direction. `SOURCE-VERIFIED`
- **Explicit over implicit.** No wildcard origins, no inferred hosts or `Referer`
  fallbacks, no `NEXT_PUBLIC_` secrets, no client-supplied permissions, no client-supplied
  request IDs. `SOURCE-VERIFIED`
- **Bounded state.** Cooldowns, throttles, session state and CV windows are bounded by
  constants in `src/config.py`; never add unbounded history.
- **Constants in code, environment for environment.** If a value is policy, it belongs in
  a frozen dataclass with tests, not in `.env`.
- **Sanitized diagnostics.** Errors name a stable code and, at most, a field — never a DSN,
  credential, record body, employee identifier, stack trace or raw OS text.
  `SOURCE-VERIFIED`
- **Match the surrounding style.** The codebase uses typed, documented modules; keep
  docstrings and evidence comments accurate rather than aspirational.

---

## 12. Security and privacy requirements

Treat these as invariants, not preferences:

- **Authentication and authorization are never optional.** There is no disable switch.
  Permissions come from `src/authz.py`, never from a request. `SOURCE-VERIFIED`
- **The trusted-`Origin` guard stays mandatory** for login, logout and the
  cookie-authenticated business mutations; it has no wildcard and no fallback.
  `SOURCE-VERIFIED`
- **CSRF for the three state-changing user-administration routes is an OPEN FINDING.**
  `POST /users`, `PATCH /users/{user_id}/role` and `POST /users/{user_id}/deactivate` do
  not apply the trusted-`Origin` guard; `SameSite=Lax` is not comprehensive CSRF
  protection; the BFF allowlist does not prevent a direct backend call. Do not describe
  these routes as CSRF-protected, and raise the issue rather than silently changing
  security behaviour. `SOURCE-VERIFIED`
- **Audit and attendance journals are append-only evidence.** No manual edits, no
  truncation, no re-creation, no re-sealing, no hash recomputation. `SOURCE-VERIFIED`
- **Never disable audit verification, the audit writer or integrity checks** to make an
  operation succeed.
- **Biometric and personal data stay local.** `data/face_samples/`, `data/embeddings/`,
  `data/employees/`, `data/exports/`, journals and logs are git-ignored and must not be
  copied to a public location or attached to a report.
- **Security-sensitive changes require explicit review** before implementation:
  authentication, authorization, session/cookie policy, Origin handling, audit layout,
  DSN/path handling, and anything that changes an error envelope or its status code.

---

## 13. Documentation change requirements

- **Behaviour change → documentation change in the same contribution.** The affected
  current-guidance document must be updated: [`docs/API_REFERENCE.md`](docs/API_REFERENCE.md)
  for the HTTP contract, [`docs/CONFIGURATION_AND_LIMITATIONS.md`](docs/CONFIGURATION_AND_LIMITATIONS.md)
  for configuration and limitations, [`docs/OPERATIONS_RUNBOOK.md`](docs/OPERATIONS_RUNBOOK.md)
  for operational procedure, [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md) for
  diagnosis, and [`frontend/README.md`](frontend/README.md) for dashboard behaviour.
- **Add new documents to the index.** [`docs/README.md`](docs/README.md) lists every
  document with a Current / Evidence / Historical / Authoritative label. Place a new
  document in the matching category; do not relabel historical material as current
  guidance.
- **Label claims.** Use `SOURCE-VERIFIED`, `TEST-VERIFIED`, `P8.3 EXECUTED`,
  `PHASE 6 EXECUTED`, `NOT VERIFIED`, `INCONCLUSIVE` or `OPEN FINDING` where the claim's
  basis matters. An unlabelled assertion of validated behaviour is a documentation defect.
- **Preserve findings.** Never close, downgrade or reword a finding (`DOC-01–DOC-18`,
  `F-P83-01`, `F-P83-02`, `F-P82-03`, Phase 6 `F1–F7`) without an owner decision recorded
  in the ledger.
- **Never claim rendering validation** unless a renderer was executed; say that
  verification was textual.
- **Never claim deployment or production readiness.** No checkpoint in this repository's
  history establishes it.

---

## 14. Test evidence and verification expectations

The project's workflow is:

```text
implement → run → verify → fix → document → commit
```

A contribution should be able to state:

1. **What changed** — files and the exact behaviour affected.
2. **What was run** — the exact commands, the interpreter/environment used, and the exit
   status.
3. **What the result was** — counts and names of the failing or skipped tests, not a
   summary that hides them.
4. **What was not run** — the checks you could not execute and why.
5. **What remains unverified** — behaviour that was only compiled, only read, or never
   exercised.

Requirements:

- Run tests in the intended project virtual environment (or `frontend/` with its
  lockfile-installed `node_modules`).
- Use repository-supported commands (`pytest`, `npm run test`, `npm run lint`,
  `npm run typecheck`, `npm run build`) rather than ad-hoc invocations.
- Provide reproducible results: the same command should produce the same outcome.
- A passing build is **not** evidence that a route works; a green test is not evidence
  that a deployment works.
- Fix the cause of a failing check. Do not skip tests, weaken assertions, swallow errors,
  or add suppressions to make verification pass.
- Do not re-run a passing check on unchanged files to manufacture more evidence.

---

## 15. Git and pull-request workflow

This repository is **owner-controlled**. The owner is the only person who pushes to the
remote; agent and contributor work stays local: inspect, implement, verify, and commit
locally only when asked. `SOURCE-VERIFIED` (`README.md` §Git policy)

- **No staging, committing, pushing or history changes without explicit owner
  authorization.** That includes `git add`, `git commit`, `git push`, `git reset`,
  `git checkout`, `git clean` and `git stash`. Preserve existing modifications and
  untracked files — they may be the owner's work in progress.
- **Commit locally only on request**, with a message describing why the change was made.
  If attribution lines are declined for this repository, omit them.
- **No pull-request template, CI pipeline, branch-protection rule, license file or
  contributor agreement is defined in this repository.** Describe the actual workflow
  rather than assuming one exists.
- The current branch convention observed in this project is a single long-lived `main`
  branch with local, uncommitted work in progress; do not invent feature-branch or
  release-tag processes.
- Before asking for a commit, confirm the working tree contains only the files you
  intended to change.

---

## 16. Contribution boundaries and prohibited actions

Do not, in an ordinary contribution:

- modify, stage or remove files the owner has already modified, or delete untracked
  files that are not yours;
- change source, tests, configuration, schema or migrations outside the scope you were
  asked for;
- add dependencies without justification and owner approval; keep `requirements.txt` and
  `frontend/package-lock.json` authoritative;
- run migrations, imports or data changes against a configured database, start services,
  open cameras, or exercise biometric recognition against real people, unless that
  specific action was authorized;
- edit audit or attendance journals, manifests, hashes or sequence numbers;
- disable or widen authentication, authorization, the Origin guard, session/cookie policy,
  audit verification or loopback restrictions;
- commit secrets, `.env` files, DSNs, tokens, real employee data or biometric data;
- claim that untested deployment or production behaviour has been validated;
- claim a checkpoint is accepted, or self-accept one — acceptance is the owner's decision
  and is recorded in
  [`docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md`](docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md).

If a task appears to require any of these, stop and ask the owner.

---

## Related documentation

| Document | Contents |
|---|---|
| [`README.md`](README.md) | Project overview, setup, API summary, Git policy. |
| [`docs/README.md`](docs/README.md) | Documentation index and label meanings. |
| [`docs/API_REFERENCE.md`](docs/API_REFERENCE.md) | The backend HTTP contract as implemented. |
| [`docs/CONFIGURATION_AND_LIMITATIONS.md`](docs/CONFIGURATION_AND_LIMITATIONS.md) | Environment variables, security constants, findings register. |
| [`docs/OPERATIONS_RUNBOOK.md`](docs/OPERATIONS_RUNBOOK.md) | Operating a deployment: start/stop, migrations, audit, backup, restore. |
| [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md) | Diagnosing common symptoms safely. |
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | Technical architecture and recorded decisions. |
| [`DEVELOPMENT_STATUS.md`](DEVELOPMENT_STATUS.md) | What is done, in progress or blocked. |
| [`frontend/README.md`](frontend/README.md) | Dashboard install, BFF allowlist, cookie and role rules. |

### Status of this document

Written for Phase 8.4 checkpoint **P8.4.7**. It describes the repository's existing
workflow; it introduces no process, template, CI pipeline, license or agreement that the
repository does not already have. Markdown rendering was not verified — the checks
performed were textual.
