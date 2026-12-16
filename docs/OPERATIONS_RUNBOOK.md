# Operations Runbook

**Checkpoint:** P8.4.4 — Operations Runbook (Phase 8, documentation and release preparation)
**Status:** EXECUTION COMPLETE — PENDING OWNER ACCEPTANCE
**Date:** 2026-12-07
**Scope:** documentation only. No application code, test, configuration, migration, database, camera or
biometric data was created, executed or accessed while writing this runbook.

Evidence labels used throughout:

| Label | Meaning |
|---|---|
| **[SOURCE-VERIFIED]** | The command, path, exit code or error name was read from the implementation in this repository. |
| **[P8.3 EXECUTED]** | The procedure was actually executed during P8.3 against synthetic fixtures in a disposable snapshot ([docs/P8_3_CLEAN_DEPLOYMENT_AND_RECOVERY_REPORT.md](P8_3_CLEAN_DEPLOYMENT_AND_RECOVERY_REPORT.md)). |
| **[PHASE 6 EXECUTED]** | Executed against a live three-container Compose topology during the Phase 6 activation checkpoints. |
| **[NOT VERIFIED]** | No execution evidence exists in the repository. The procedure is described from source only, or is explicitly unavailable. |

This document does not claim production readiness. The application is **not
production-ready**; see §4.12.

---

## 1. Purpose and operational boundaries

### 1.1 What the system does

The AI-Powered Visual Attendance System is a computer-vision attendance system:
employees are enrolled with multiple face samples, a live camera pipeline detects
faces, assesses quality, recognises enrolled people against stored embeddings and
turns temporally verified recognitions into structured attendance events. The
dashboard is a Next.js application that reads employee and attendance data from a
FastAPI backend through a same-origin proxy (the "BFF").

### 1.2 Components an operator manages

| Component | What the operator runs | Evidence |
|---|---|---|
| Backend API (FastAPI) | `tools/run_api.py` — single process, loopback by default, schema-gated | [SOURCE-VERIFIED] |
| Frontend dashboard (Next.js) | `npm run dev` / `npm run build` + `npm run start` in `frontend/` | [SOURCE-VERIFIED] |
| PostgreSQL metadata database | External; reached only through `ATTENDANCE_DATABASE_URL` | [SOURCE-VERIFIED] |
| Attendance journal (JSONL) | Written by the application; read by `tools/attendance_report.py` | [SOURCE-VERIFIED] |
| Audit journal + manifest + archive | Written by the application; rotated and verified only by `tools.audit_rotate` / `tools.audit_verify` | [SOURCE-VERIFIED] |
| Biometric storage (`data/embeddings/`, `data/employees/`, `data/face_samples/`) | Written by enrollment tooling | [SOURCE-VERIFIED] |
| Configuration | `.env` (backend), `frontend/.env.local` (frontend) | [SOURCE-VERIFIED] |

### 1.3 What this runbook covers

Local preparation, start/stop, migration handling, audit-journal operations,
backup, restore and failure response for a **single-host, single-process**
deployment, using the repository's own tooling.

### 1.4 Boundaries: verified vs. requiring further validation

| Capability | Status |
|---|---|
| Local startup of the frontend on loopback (`npm run dev`, HTTP 200 on `/` and `/login`) | [P8.3 EXECUTED] |
| Configuration validation and sanitized refusals | [P8.3 EXECUTED] |
| Synthetic attendance + audit persistence, rotation, backup, restore, verification | [P8.3 EXECUTED] |
| Inventory and verification of the audit chain | [P8.3 EXECUTED] |
| Docker Compose build/start of the three-container topology | [PHASE 6 EXECUTED] |
| **Full backend serving startup** (uvicorn + health + protected 401 + shutdown) against a real database | **NOT VERIFIED** — no disposable PostgreSQL environment (F-P83-02) |
| **Authenticated end-to-end dashboard flow** against a running backend | **NOT VERIFIED** |
| Migration application to a real application database (`apply`) | **NOT VERIFIED** in this project's history |
| Deployment CORS, TLS, reverse proxy | **NOT VERIFIED** |
| Real camera, biometric recognition accuracy, liveness | **NOT VERIFIED** (liveness disabled by default, uncalibrated) |

Anywhere the runbook says "expect", it states what the implementation is written to
produce. Where that expectation has not been exercised end-to-end, the cell or
paragraph is marked **NOT VERIFIED**.

---

## 2. System architecture and operational components

```text
browser ──▶ Next.js (frontend, :3000) ──▶ FastAPI (backend, :8000) ──▶ PostgreSQL
                    │                            │
                    │                            ├── data/audit/       (audit JSONL + manifest + archive)
                    │                            ├── data/attendance/  (attendance JSONL)
                    │                            └── data/embeddings|employees|face_samples (biometric)
                    └── same-origin BFF allowlist (no CORS, cookie forwarded)
```

- **Backend API** — serves 16 routes under `/api/v1` (nine health, employee and
  attendance endpoints, three authentication endpoints, four Admin-only
  user-administration routes). It performs a read-only startup schema gate before
  serving and refuses to start when the database migration ledger does not match
  `migrations/*.sql`. [SOURCE-VERIFIED]
- **Frontend** — Next.js App Router application. It never stores a token; the session
  lives only in the backend's `HttpOnly` cookie (`va_session`, `Path=/api/v1`,
  `SameSite=Lax`). All backend traffic goes through its own Route Handlers, which
  enforce a fixed method/path allowlist and forward the browser's `Origin` unchanged on
  exactly seven routes. [SOURCE-VERIFIED]
- **PostgreSQL** — stores employee metadata, users and sessions only
  (`migrations/V001__employee.sql`, `V002__security.sql`). It never stores attendance
  events, embeddings or images. [SOURCE-VERIFIED]
- **Attendance persistence** — append-only JSON Lines at
  `<DATA_DIR>/attendance/events.jsonl`. [SOURCE-VERIFIED]
- **Audit persistence** — `<audit dir>/audit.jsonl` (active), `manifest.jsonl`
  (segment index), `archive/audit-<first>-<last>.jsonl` (sealed, immutable),
  `.rotation.lock`. [SOURCE-VERIFIED]
- **Biometric storage** — `data/employees/`, `data/face_samples/`,
  `data/embeddings/`; all git-ignored and sensitive. [SOURCE-VERIFIED]
- **Configuration** — environment variables read by `src/config.py` (backend) and by
  the frontend's server-side code. See §4.4.

Interaction summary: the browser never talks to the backend directly; authentication
is cookie-based; every mutating business request is authenticated, permission-checked,
and (for the mutations reachable from a browser) Origin-checked; attendance decisions
are made by the vision pipeline and persisted to the attendance journal; audited
operations write intent/result records to the audit journal.

---

## 3. Prerequisites and installation

### 3.1 Toolchain

| Requirement | Value | Evidence |
|---|---|---|
| Python | 3.14 (Windows x64 used during development) | [SOURCE-VERIFIED] in [README.md](../README.md) |
| Node.js | `>=20.9.0`; v24.21.0 used | [SOURCE-VERIFIED] `frontend/package.json` `engines` |
| npm | 11.19.0 used | [SOURCE-VERIFIED] `frontend/README.md` |
| PostgreSQL | 16 image in Compose; any reachable server for local use | [SOURCE-VERIFIED] `docker-compose.yml` |

### 3.2 Backend install (repository root)

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows (cmd/PowerShell)
source .venv/bin/activate       # Linux/macOS
python -m pip install -r requirements.txt
cp .env.example .env            # then edit values
```

[SOURCE-VERIFIED] These are the commands in [README.md](../README.md) §Setup.
Working directory: the **repository root** for every backend and audit command —
the tools insert the project root on `sys.path`, and the default audit path is
anchored to the project root, not the current directory. [SOURCE-VERIFIED]

### 3.3 Frontend install

```bash
cd frontend
npm ci
```

[P8.3 EXECUTED] (`npm ci`, 401 packages, exit 0, lockfile unchanged). Node's `engines`
field declares `>=20.9.0`; npm will warn rather than hard-fail on an older Node, so
verify the version yourself: [SOURCE-VERIFIED].

### 3.4 Prerequisites the runbook cannot create for you

- A PostgreSQL database and a least-privilege role for the application DSN. The
  repository ships no database; `tools/setup_tier2_test_database.sql` and
  `tools/apply_v002_tier2_test_database.sql` are **owner-run provisioning scripts for
  a dedicated test database**, not an application installer. [SOURCE-VERIFIED]
- An initial Admin account: `python -m src.user_provision` (operator-only CLI, prompts
  for username/user ID and password, no default credentials, never exposed over HTTP).
  [SOURCE-VERIFIED]
- The YuNet model file if you intend to run the live pipeline:
  `python tools/download_yunet_model.py`. [SOURCE-VERIFIED]

---

## 4. Environment configuration

Only what an operator needs to follow this runbook. The authoritative reference for every
variable, its default, its validation and its failure behaviour is
[docs/CONFIGURATION_AND_LIMITATIONS.md](CONFIGURATION_AND_LIMITATIONS.md); this section is
the operator-facing subset. For a symptom-first view of the same behaviour see
[docs/TROUBLESHOOTING.md](TROUBLESHOOTING.md) §3–§5. [SOURCE-VERIFIED]

### 4.1 Backend (`<repo>/.env`)

| Variable | Purpose | Default / notes |
|---|---|---|
| `APP_ENV` | `development` \| `testing` \| `staging` \| `production` | Default `development`; unknown values are rejected at load |
| `DEBUG` | Strict boolean | Default `false` |
| `DATA_DIR` | Root for attendance, audit, employees, embeddings, logs | Default `data`; relative values anchor to the project root |
| `LOG_DIR` | Rotating log directory | Default `data/logs` |
| `LOG_LEVEL` | Log verbosity | Default `INFO` |
| `API_HOST` | Bind address | Default `127.0.0.1`; non-loopback is refused unless the opt-in below is set |
| `API_PORT` | Bind port | Default `8000`; must be 1–65535 |
| `ATTENDANCE_DATABASE_URL` | Application PostgreSQL DSN | Required for serving and for migrations; no default |
| `ATTENDANCE_TEST_DATABASE_URL` | Dedicated disposable test DSN | Required to be present and **different** from the application DSN, including for a plain serving start |
| `ATTENDANCE_TRUSTED_ORIGINS` | Comma-separated exact origins allowed by the Origin guard | `development` defaults to `http://localhost:3000`; staging/production default to **empty**, which fails closed |
| `ATTENDANCE_ALLOW_NON_LOOPBACK_BIND` | Explicit non-loopback bind opt-in | Default off; only `1/true/yes/on` enables it. Compose sets it to `1` for the container only |
| `ATTENDANCE_TIER2_OPT_IN` | Enables Tier-2 PostgreSQL test harnesses | Only the exact value `1` enables it; test-only |

[SOURCE-VERIFIED] `.env.example` and `src/config.py`. `.env` is git-ignored; never
commit real values.

### 4.2 Frontend (`frontend/.env.local`)

| Variable | Purpose |
|---|---|
| `BACKEND_BASE_URL` | Server-side absolute `http(s)` origin of the backend, e.g. `http://127.0.0.1:8000`. Read only by the server; there is no `NEXT_PUBLIC_` variant. Missing/invalid values produce a sanitized `503 BACKEND_NOT_CONFIGURED` / `BACKEND_CONFIGURATION_INVALID`. |
| `DASHBOARD_DATA_MODE` | `fixtures` enables synthetic dashboard data, but only when `NODE_ENV === "development"`; production builds ignore it entirely. |

[SOURCE-VERIFIED] `frontend/README.md`, `frontend/src/lib/api/data-source.ts`,
`frontend/src/lib/fixtures/overview-fixtures.ts`.

### 4.3 Configuration relationships that break silently

- The dashboard origin must appear in `ATTENDANCE_TRUSTED_ORIGINS`, otherwise the
  dashboard loads but **cannot sign in** (`403 ORIGIN_NOT_ALLOWED`). [SOURCE-VERIFIED]
- `ATTENDANCE_TEST_DATABASE_URL` is not a testing-only nicety: the startup schema gate
  requires **both** DSNs and refuses to start if either is missing, malformed,
  ambiguous, or identical to the other. [SOURCE-VERIFIED] `src/startup_schema.py`
- A staged/production instance with an empty trusted-origin list fails closed: login is
  refused until the real origin is configured. [SOURCE-VERIFIED]

### 4.4 Test-only configuration

`ATTENDANCE_TEST_DATABASE_URL` and `ATTENDANCE_TIER2_OPT_IN` exist for the dedicated
disposable test database. Never point them at the application database; the migration
tool refuses a target identical to the test DSN, and the test guard requires a positive
marker. [SOURCE-VERIFIED]

---

## 5. Initial startup and shutdown

### 5.1 Prepare

1. Repository-root `.env` created from `.env.example` with real values (§4.1).
2. The application database migrated (§6) — the API refuses to serve an unmigrated or
   partially migrated database.
3. At least one active Admin provisioned: `python -m src.user_provision`.
4. `frontend/.env.local` containing `BACKEND_BASE_URL`.

### 5.2 Backend

```bash
python tools/run_api.py --print-bind   # prints: bind: 127.0.0.1:8000 (validates config, connects to nothing)
python tools/run_api.py                # starts the API on the validated address
```

- `--print-bind` performs **no** database connection. [SOURCE-VERIFIED]
- A plain start performs the read-only schema gate first, then binds and serves.
  **NOT VERIFIED end-to-end**: P8.3 could not run this without a disposable PostgreSQL
  environment (F-P83-02). What is source-verified is the ordering and the refusals.

| Exit | Meaning |
|---|---|
| 0 | server ran and exited normally |
| 2 | configuration rejected (`API_HOST`/`API_PORT` and other settings validated at load) |
| 3 | another API process holds the startup guard, or the guard is unsupported on this platform |
| 4 | startup schema refusal (stable diagnostic code printed; findings listed, bounded to 8) |

[SOURCE-VERIFIED] `tools/run_api.py`.

The startup guard is Windows-only (`DATA_DIR/api_guard.lock`). On POSIX platforms it
fails with a typed error instead of silently degrading; POSIX lock behaviour remains
**NOT VERIFIED**. [SOURCE-VERIFIED]

### 5.3 Frontend

```bash
cd frontend
npm run dev                 # http://localhost:3000
# production-style:
npm run build && npm run start
```

[P8.3 EXECUTED] dev-mode start and shutdown on loopback: HTTP 200 on `/` and `/login`,
listener bound to loopback only, clean shutdown. `npm run build` and `npm run start`
were exercised in earlier checkpoints, not in P8.3.

### 5.4 Availability check

- Backend: `GET /api/v1/health` returns `{"status": "ok"}`-shaped liveness with no
  database readiness claim. [SOURCE-VERIFIED] `src/api.py`
  **NOT VERIFIED** as a running-server check in this project (F-P83-02).
- Frontend: opening `http://localhost:3000/` returns 200 and redirects to `/login`
  when signed out. [P8.3 EXECUTED]

### 5.5 Shutdown

Stop the frontend with `Ctrl+C` in its terminal, and stop the backend the same way.
Both run in the foreground; there is no service manager wrapper in the repository.
[SOURCE-VERIFIED]

### 5.6 Avoid touching real resources during local validation

- Point `DATA_DIR` at a temporary directory for any experiment.
- Use a disposable database for `ATTENDANCE_DATABASE_URL`; never a shared one.
- Do not set `DASHBOARD_DATA_MODE=fixtures` and then report its numbers as real data.
- Never enable `ATTENDANCE_ALLOW_NON_LOOPBACK_BIND` for a bare-metal run without a
  reverse proxy, TLS and deliberate review.

---

## 6. Database and migration operations

### 6.1 Prerequisites

A reachable PostgreSQL server, a database for the application, a role with rights to
create/modify the schema in it, and `ATTENDANCE_DATABASE_URL` set to that DSN
(`ATTENDANCE_TEST_DATABASE_URL` may be unset for the migration tool, but a serving
start requires it).

### 6.2 Discover what is shipped

`migrations/V001__employee.sql` and `migrations/V002__security.sql`. `V002` creates
`app_user` and `user_session`. The ledger and checksums are managed by the tool; never
edit a migration file after it has been applied anywhere. [SOURCE-VERIFIED]

### 6.3 Inspect

```bash
python tools/run_migrations.py status
python tools/run_migrations.py status --json
```

Read-only: one `REPEATABLE READ READ ONLY` snapshot, no advisory lock, no ledger
creation, no writes. Prints `target` (dbname/host/port only), ledger presence, current
version, applied versions, pending versions and `status: up-to-date|pending`.
[SOURCE-VERIFIED]

### 6.4 Apply

```bash
python tools/run_migrations.py apply
```

Forward-only. Takes the advisory lock, ensures the ledger, reconciles history, then
applies one transaction per pending migration. This is the **only** supported way to
apply `V002`. [SOURCE-VERIFIED] **NOT VERIFIED** against a real application database in
this project's history.

| Exit | Meaning |
|---|---|
| 0 | success (status read, or apply completed) |
| 1 | unexpected internal error |
| 2 | configuration/target refusal (missing, malformed, ambiguous, or identical to the test DSN) |
| 3 | another migration run holds the advisory lock; nothing changed |
| 4 | database unavailable / driver failure |
| 5 | migration refused or failed (file, checksum, integrity, gap, missing script, application) |
| 6 | run completed but lock cleanup failed — **outcome unconfirmed** |

[SOURCE-VERIFIED] `tools/run_migrations.py` docstring and error map.

### 6.5 Handling failure

- Exit 3: wait for the other run to finish; retry is safe because nothing changed.
- Exit 5: read the printed message (it names a version or a stable category, never SQL
  or a DSN) and stop. Do not hand-edit the ledger table or a migration file.
- Exit 6: treat the outcome as **unknown**. Re-run `status` to establish what is applied
  before doing anything else.
- There is **no supported rollback command**. The tool's own epilog states that
  operational rollback means restoring from a verified backup. [SOURCE-VERIFIED]

### 6.6 Before any schema change

Take a database backup (§8) and confirm it restores. The migration tool does not back up
for you.

---

## 7. Audit journal operations

The audit installation is a directory:

```text
<audit dir>/
    audit.jsonl                        active segment, append-only
    manifest.jsonl                     append-only segment index (hash chain from the 64-zero genesis)
    archive/audit-<first>-<last>.jsonl sealed segments, immutable
    .rotation.lock                     operator rotation lock
```

Default: `<repo>/data/audit/` for the CLI tools; the API derives
`<DATA_DIR>/audit/audit.jsonl`. **If `DATA_DIR` is customised, pass `--audit-dir` or
`--journal` explicitly, or the tools will operate on the default installation.**
[SOURCE-VERIFIED] `tools/audit_rotate.py`, `src/audit_layout.py`, `src/api_audit.py`.

### 7.1 Attributes

- **Append-only.** Segments are `YYYY-MM-NNN` (`001`–`999`, globally unique); every
  record links to its predecessor's hash; the manifest links each seal. Nothing is ever
  rewritten in place by the application. [SOURCE-VERIFIED]
- **Manifest authority.** The manifest declares each sealed segment's archive path,
  record count, sequence bounds and hash anchors; verification compares each archive
  against its declaration. [SOURCE-VERIFIED]
- **Segment naming.** First segment opens in the current UTC month as `001`; each later
  segment is the successor (same month, next ordinal) of the last sealed segment.
  Ordering never comes from the label. [SOURCE-VERIFIED]
- **Anchor-only segments.** After an owner-approved `archived_offsite` retention
  decision, a segment whose archive is gone is verified through its anchors only; the
  tool says so explicitly and this is **not** full historical verification.
  [SOURCE-VERIFIED]
- **Corruption.** Any malformed line, broken link, bad digest, duplicate id, sequence
  gap or timestamp regression fails the read **closed** with a category and, where
  applicable, a line number. There is no repair mode. [SOURCE-VERIFIED]

### 7.2 Status and verification

```bash
python -m tools.audit_rotate --status
python -m tools.audit_verify
python -m tools.audit_verify --journal <DATA_DIR>/audit/audit.jsonl
```

`--status` verifies the installation read-only and prints the directory, manifest
entries, archived segments, sealed records, active segment/records, next global
sequence and anchor-only segments. [SOURCE-VERIFIED] [P8.3 EXECUTED]

`tools.audit_verify` prints `Audit journal verification: PASS` plus record count,
sequence range, segments, final record hash, final manifest hash and coverage modes, or
`FAIL` with a category, optional segment/line, a fixed explanation and a next step.
It never creates, repairs or locks anything. [SOURCE-VERIFIED] [P8.3 EXECUTED]

| Exit (`audit_verify`) | Meaning |
|---|---|
| 0 | PASS |
| 1 | FAIL — integrity/corruption/schema |
| 2 | FAIL — file missing/unreadable/changed, no reliable verification possible |
| 3 | usage error |
| 4 | unexpected internal error |
| 5 | FAIL — RECOVERY REQUIRED (documented crash state) |

| Exit (`audit_rotate`) | Meaning |
|---|---|
| 0 | success (rotate, dry run, status, register, create-active, retention) |
| 1 | integrity failure; no file changed |
| 2 | unavailable or contended (writer running, I/O failure) |
| 3 | usage error |
| 4 | unexpected internal error |
| 5 | recovery required (documented crash state) |

[SOURCE-VERIFIED] both tool docstrings.

### 7.3 Rotation

Run with the application **stopped**. This is the only way to rotate; nothing rotates
from startup, a route or a background task. [SOURCE-VERIFIED]

```bash
python -m tools.audit_rotate --dry-run                       # verify preconditions, change nothing
python -m tools.audit_rotate                                 # seal the active segment
python -m tools.audit_rotate --audit-dir <DATA_DIR>/audit --dry-run
```

A successful seal prints `Audit rotation: SEALED`, the segment id, record count, global
sequence range, final record hash, archive path, whether the archive was marked
read-only (may be unsupported), whether the directory fsync completed, and the next
segment id. It renames the active journal to `archive/audit-<first>-<last>.jsonl`,
appends the `segment_sealed` manifest entry, marks the archive read-only where
supported and creates a new empty active journal. [SOURCE-VERIFIED] [P8.3 EXECUTED]

### 7.4 Archive directory initialization — F-P83-01 (remediated, pending owner review)

`<audit dir>/archive/` is now initialized **automatically**. Before P8.6 Task 02 a
fresh installation failed its first rotation with:

```text
Audit operation: FAIL
Category: UNAVAILABLE
Detail: the audit installation is unavailable
```

Exit code **2**, nothing renamed, because the writer created only the journal's parent
directory and rotation renamed into a non-existent `archive/`. That failure is
reproduced and pinned by `tests/test_audit_archive_initialization.py`.

**Which component creates it, and when:**

| Component | When | Behaviour |
|---|---|---|
| Audit writer (`src/audit_writer.py`, `_initialize`) | First application start, or any start where `archive/` is absent | Creates the empty directory next to `audit.jsonl`; an existing archive is verified, never repaired, cleared or recreated |
| Rotation (`src/audit_rotation.py`, `_ensure_archive_directory`) | Immediately before the rename, under the rotation lock and **after** the manifest and journal verified | Creates only the missing, empty directory. Covers a legacy installation or a rotation run before the application's first start with this code |

Only an **empty** directory is ever created. No command creates, repairs or deletes an
audit file, and an archive path that exists as a file or symlink is still refused as an
integrity problem.

**`--status` and `--dry-run` never create it.** Both remain strictly read-only; on a
fresh installation `--dry-run` reports the planned `archive/audit-<first>-<last>.jsonl`
target and leaves the directory absent.

**Required permissions.** The account that runs the application or the CLI needs:

- traverse, read and write permission on `<audit dir>` (it already contains
  `audit.jsonl`);
- permission to create a directory there and to write inside `archive/` once created;
- on POSIX, no elevated privileges — the directory is created with the account's normal
  umask. The tool never changes ownership or mode of the directory, and only marks a
  newly sealed archive file read-only.

**When creation fails** (read-only filesystem, missing parent, permission denied):

```text
Audit operation: FAIL
Category: ARCHIVE_DIRECTORY_NOT_CREATED
Detail: the audit installation is unavailable
```

Exit code **2**. The active journal is left exactly as it was, no manifest entry is
appended, nothing is renamed and no archive is created. The tool never recreates the
audit directory itself (the parent must already exist), never falls back to another
location and never creates the directory outside the lock.

**Operator verification after a rotation:**

```bash
python -m tools.audit_rotate --status      # Audit installation: OK, archived segments N
python -m tools.audit_verify               # PASS, exit 0
```

A successful seal prints `Audit rotation: SEALED`, the archive path, `Archive read-only:
yes` (or `not supported or refused` on filesystems that refuse it) and the next segment
id. The manual `mkdir <audit>/archive` from earlier runbook
versions is no longer required; it is harmless but unnecessary.

**Status:** F-P83-01 is **remediated in code and covered by tests** (P8.6 Task 02). It
remains **OPEN** in `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` until the owner reviews and
approves its closure.

### 7.5 Documented crash states and their only supported recovery

| State | Detected as | Supported action |
|---|---|---|
| Archive present, seal missing (crash after rename) | `ARCHIVE_UNREGISTERED`, exit 5 | `python -m tools.audit_rotate --register-existing [PATH]` — re-verifies the archive then appends exactly one seal; refuses ambiguity and never seals twice |
| Segment sealed, active journal missing | `ACTIVE_SEGMENT_MISSING`, exit 5 | `python -m tools.audit_rotate --create-active` — creates an empty active journal after verifying history; never overwrites |
| Torn manifest tail | `MANIFEST_TORN_TAIL`, exit 5 | Stop; do **not** truncate. Follow [docs/AUDIT_JOURNAL_DESIGN.md](AUDIT_JOURNAL_DESIGN.md) §9.4 and escalate |

[SOURCE-VERIFIED] `tools/audit_rotate.py`, `tools/audit_verify.py` explanations.

### 7.6 Retention

```bash
python -m tools.audit_rotate --retention <SEGMENT_ID>
```

Records an owner-approved `archived_offsite` decision for an already sealed, still
present and content-verified segment. **Nothing is moved or deleted.** Offsite copying
itself is an operator responsibility outside this repository. [SOURCE-VERIFIED]
[P8.3 EXECUTED] for a valid decision; invalid decisions were refused.

### 7.7 When the application reports an audit failure

- `AUDIT_UNAVAILABLE` (HTTP 503): the mutation was **not attempted**. Fix the audit
  substrate (permissions, disk space, a restricted installation), then retry the
  business operation.
- `AUDIT_RESULT_UNCERTAIN` (HTTP 503): the business mutation **may have applied** and the
  result could not be recorded. Do not retry blindly; inspect the business state first.
- `DATABASE_OUTCOME_UNKNOWN`: the database outcome cannot be confirmed. Stop and
  investigate; the error is recorded as an uncertain audit outcome.

[SOURCE-VERIFIED] `src/api.py`, `src/audit_service.py`. Never bypass auditing to make an
operation succeed.

---

## 8. Backup procedures

The repository **ships no backup command**. The verified procedure is a byte-for-byte
copy of the durable artifacts while the application is stopped. [P8.3 EXECUTED]:
five files copied, hashes recorded, restored into an empty destination and re-verified.

### 8.1 What to include

| Item | Notes |
|---|---|
| `<DATA_DIR>/attendance/events.jsonl` | The sole authoritative attendance journal |
| `<DATA_DIR>/audit/audit.jsonl` | Active audit segment |
| `<DATA_DIR>/audit/manifest.jsonl` | Segment index; must travel with the archives |
| `<DATA_DIR>/audit/archive/*.jsonl` | Every sealed segment; omitting one breaks manifest verification |
| `<DATA_DIR>/audit/.rotation.lock` | Present in P8.3's verified set; harmless if omitted, but keep the set identical |
| PostgreSQL dump of the metadata database | Contains users/sessions/employees. **NOT VERIFIED**: no dump/restore tool exists in the repository and no dump was taken during P8.3 |
| `<DATA_DIR>/embeddings/`, `<DATA_DIR>/employees/`, `<DATA_DIR>/face_samples/` | Biometric material. Include if the deployment must survive; handle as sensitive data |

### 8.2 Rules

- Stop the application (or otherwise guarantee quiescence) before copying. Attendance
  and audit writes are append-with-fsync; a copy taken under active writes is not a
  consistent set, and verification genuinely detects some but not all of that.
- Preserve the **relative layout**: the audit directory must keep `audit.jsonl`,
  `manifest.jsonl` and `archive/` together; the manifest's archive references are
  relative to it.
- Never omit the manifest or any archive file: `AUDIT_VERIFY` will report
  `ARCHIVE_UNREGISTERED` / `ARCHIVE_MISSING`.
- Do not edit, truncate, re-sort or re-hash anything in a backup.
- Protect the backup as sensitive: it contains employee identifiers, audit evidence and
  possibly biometric material. Encrypt at rest, restrict access, never upload to a
  public location.
- A backup is only "verified" once you have restored it somewhere else and
  `python -m tools.audit_verify --journal <restored>/audit/audit.jsonl` returns PASS.

---

## 9. Recovery and restore procedures

Verified in P8.3 with **synthetic** artifacts, locally, single-host. It is not a
production disaster-recovery exercise and makes no claim about distributed or
cross-machine consistency.

### 9.1 Prerequisites

Application stopped; an empty destination; the verified backup set from §8; the same
tool version; a plan for the database (a metadata dump restore is **NOT VERIFIED**).

### 9.2 Procedure

1. Confirm the destination is empty (P8.3 verified this check).
2. Copy the backup set into the destination, preserving the directory layout.
3. Compare hashes of every file against the backup manifest.
4. Verify the audit installation:

   ```bash
   python -m tools.audit_verify --journal <restored>/audit/audit.jsonl
   ```

   Expect `PASS`, exit 0, and — per P8.3 — identical record count, last global
   sequence, last record hash, manifest entries, seals and final manifest hash to the
   source.
5. Check the attendance journal is readable:
   `python tools/attendance_report.py --data-dir <restored data dir>` (read-only).
6. Start the application and confirm a subsequent audit write succeeds and continues the
   chain (P8.3: 6 records, sequence +1).

### 9.3 When verification fails

- `ARCHIVE_MISSING` / `ARCHIVE_UNREGISTERED` / `ARCHIVE_*_MISMATCH`: the copy is
  incomplete or inconsistent. Restore again from the original backup. Do not "fix" a
  manifest.
- `HASH_MISMATCH` / `BROKEN_PREDECESSOR` / `ARCHIVE_TORN_TAIL`: the data is not what the
  chain says it is. Do not edit the journal; preserve it for investigation and escalate.
- Exit 5 (`RECOVERY REQUIRED`): follow §7.5 exactly.

Never manually edit audit journals, manifests, hashes or sequence numbers, and never
delete the lock file expecting repair.

---

## 10. Troubleshooting and failure response

| Symptom | Likely cause (where supported) | Safe operator action | Do not | Escalate when |
|---|---|---|---|---|
| `run-api` exits 2 | configuration rejected at load (`API_HOST`/`API_PORT` or another validated setting) | print the message, fix the named setting in `.env`, retry `--print-bind` | guess values or bypass validation | the message names a setting you cannot reconcile |
| `run-api` exits 3 | another backend process holds `DATA_DIR/api_guard.lock`, or the guard is unsupported (POSIX) | confirm with `tasklist`/`ps`; stop the other process | delete the lock file while a process may run | the guard is unsupported on your platform and you need serving |
| `run-api` exits 4 | startup schema gate refusal (`SCHEMA_*` / ledger mismatch) | run `python tools/run_migrations.py status`; apply pending migrations via the tool | hand-edit the ledger or run ad-hoc SQL | migrations are `up-to-date` but the gate still refuses |
| `503 DATABASE_UNAVAILABLE` | database unreachable or driver failure | check the server, credentials and network | switch to the test DSN as a workaround | the database is healthy but every request fails |
| `401 AUTHENTICATION_REQUIRED` | no usable session (absent, malformed, expired, revoked, inactive) | sign in again | bypass authentication or widen the cookie | a valid, fresh login is still refused |
| `403 PERMISSION_DENIED` | role lacks the permission | use an account whose role has it | change code or permissions to "test" | the role matrix itself looks wrong |
| `403 ORIGIN_NOT_ALLOWED` | request `Origin` missing/duplicated/untrusted, or the dashboard origin is not in `ATTENDANCE_TRUSTED_ORIGINS` | add the exact origin and restart the backend | disable the Origin guard | the origin is correct and still refused |
| `429 LOGIN_RATE_LIMITED` | 5 failed attempts for one normalized username within 15 minutes (process-local) | wait for the window to expire | add an unlock/bypass | lockouts persist beyond the window |
| `503 AUDIT_UNAVAILABLE` | audit substrate restricted/unwritable | fix audit storage (§7), then retry the business operation | retry blindly, or bypass auditing | audit storage is healthy and the refusal repeats |
| `503 AUDIT_RESULT_UNCERTAIN` | mutation may have applied; result could not be recorded | inspect business state **before** any retry | retry automatically | you cannot determine whether the change applied |
| `DATABASE_OUTCOME_UNKNOWN` | database outcome cannot be confirmed | treat as unknown; inspect state; escalate | retry assuming failure | any such event, unless a documented resolution exists |
| `audit_rotate` exit 2 `UNAVAILABLE` on first rotation | `<audit dir>/archive/` does not exist (F-P83-01) | `mkdir -p <audit dir>/archive`, re-check status, retry rotation | report it as a successful rotation | rotation still fails after the directory exists |
| `audit_rotate` exit 2 `CONTENDED` | the application is writing, or another rotation holds `.rotation.lock` | stop the application, retry | delete the lock file while a writer runs | contention persists with the application stopped |
| `audit_verify` exit 1 | integrity failure (`HASH_MISMATCH`, `SEQUENCE_INVALID`, …) | stop writes, preserve the installation, escalate | repair or truncate files | always |
| `audit_verify` exit 5 | documented crash state | use the exact command in §7.5 | delete or re-initialize | the command refuses |
| Frontend shows `503 BACKEND_NOT_CONFIGURED` / `BACKEND_CONFIGURATION_INVALID` | `BACKEND_BASE_URL` missing/invalid | set the exact origin in `frontend/.env.local`, restart the frontend | expose it as `NEXT_PUBLIC_*` | it is set correctly and still refused |
| Dashboard loads but sign-in fails | dashboard origin missing from `ATTENDANCE_TRUSTED_ORIGINS` | add it, restart the backend | disable the guard | the origin matches and sign-in still fails |
| Backup restore does not verify | incomplete/inconsistent copy | restore again from the original backup | edit the restored files | the original backup also fails |

**Error semantics to preserve:** `AUDIT_UNAVAILABLE` = 503, operation **not attempted**;
`AUDIT_RESULT_UNCERTAIN` = 503, operation **may have been applied**;
`DATABASE_OUTCOME_UNKNOWN` = the outcome cannot be confirmed. [SOURCE-VERIFIED]
`src/api.py`, `src/audit_service.py`.

---

## 11. Security and data-handling precautions

- `.env` and `frontend/.env.local` hold credentials/origins; keep them out of Git, logs,
  screenshots and reports. The repository's tools print dbname/host/port only.
- Never paste a DSN, session cookie or password into an issue, report or chat.
- Biometric material (`data/face_samples/`, `data/embeddings/`, `data/employees/`) must
  never be copied to a public location or attached to a report.
- Restrict filesystem access to `<DATA_DIR>` and the archive directory; the audit
  journal is evidence and must be preserved, not rotated away casually.
- Do not disable authentication, authorization, the Origin guard, audit verification or
  integrity checks to get past an operational problem.
- The backend is loopback-only by default. Do not enable
  `ATTENDANCE_ALLOW_NON_LOOPBACK_BIND` outside the Compose network without a reverse
  proxy, TLS and review.
- Deployment-level CORS, TLS and reverse-proxy behaviour are **NOT VERIFIED**; the only
  CORS evidence is an in-process probe showing no `access-control-*` headers.
- The login throttle is **process-local**: it does not coordinate across processes.

---

## 12. Known operational limitations

Carried forward unchanged; nothing here is closed or downgraded by this runbook.

| Item | Status | Operational meaning |
|---|---|---|
| **F-P83-01** | Medium, **OPEN** | Fresh-install rotation fails until `<audit>/archive/` exists (§7.4) |
| **F-P83-02** | Low, **OPEN** | Full backend serving startup and database-backed HTTP checks not validated (no disposable PostgreSQL) |
| **F-P82-03** | Informational, **OPEN** | Importing the API transitively imports OpenCV (`cv2`) |
| Phase 6 **F1–F7** | retained | Residual sessions, logout replay not verified, one historically failing test, attendance lifecycle untested, biometric recognition unverified, non-Admin RBAC untested at runtime, authenticated forged-Origin not re-tested |
| Liveness calibration | **INCONCLUSIVE** | Stage uncalibrated and disabled by default; no real-face validation |
| End-to-end latency / p99 | **INCONCLUSIVE / NOT MEASURED** | No performance claim can be made |
| Deployment CORS / TLS / proxy | **NOT VERIFIED** | Do not assume protections exist |
| Audit retention | anchor-only offsite | Offsite copy is a manual operator action; no automatic repair |
| Distributed / network filesystem | no guarantee | Local process and local filesystem assumed |
| Exactly-once append / dedup | not claimed | No cross-process exactly-once append; duplicate `event_id` values are displayed, never de-duplicated |
| Corrupt journal/audit data | fails closed | Whole read refuses; recovery is controlled operator action |

Documentation findings DOC-01–DOC-18 from P8.4.1 also remain open; they are catalogued
in [docs/P8_4_1_DOCUMENTATION_AUDIT_REPORT.md](P8_4_1_DOCUMENTATION_AUDIT_REPORT.md).

---

## 13. Operational checklists

### 13.1 First-time local setup
- [ ] Python 3.14 venv created and `pip install -r requirements.txt` exit 0
- [ ] `.env` created from `.env.example`; `DATA_DIR`, `LOG_DIR`, `API_HOST`, `API_PORT` reviewed
- [ ] `ATTENDANCE_DATABASE_URL` and a **different** `ATTENDANCE_TEST_DATABASE_URL` set
- [ ] `ATTENDANCE_TRUSTED_ORIGINS` contains the dashboard origin
- [ ] `frontend/.env.local` contains `BACKEND_BASE_URL`
- [ ] `npm ci` in `frontend/` exit 0
- [ ] `mkdir -p <DATA_DIR>/audit/archive` (§7.4)
- [ ] `python tools/run_migrations.py status` shows the expected ledger state

### 13.2 Normal startup
- [ ] `python tools/run_migrations.py status` → `up-to-date`
- [ ] `python tools/run_api.py --print-bind` prints the expected loopback bind
- [ ] `python tools/run_api.py` starts without exit 2/3/4
- [ ] `npm run dev` (or `npm run build && npm run start`) in `frontend/`
- [ ] `http://localhost:3000/` loads; `/login` reachable
- [ ] Sign-in succeeds with a provisioned account (NOT VERIFIED in this repository's evidence)

### 13.3 Normal shutdown
- [ ] Stop the frontend (`Ctrl+C`)
- [ ] Stop the backend (`Ctrl+C`)
- [ ] `python -m tools.audit_verify` still returns PASS

### 13.4 Audit rotation
- [ ] Application stopped
- [ ] `<audit dir>/archive/` exists
- [ ] `python -m tools.audit_rotate --status` → `Audit installation: OK`
- [ ] `python -m tools.audit_rotate --dry-run` prints the plan
- [ ] `python -m tools.audit_rotate` → `Audit rotation: SEALED`
- [ ] `python -m tools.audit_verify` → PASS, manifest entries +1

### 13.5 Backup verification
- [ ] Application stopped
- [ ] Attendance journal, audit directory (journal + manifest + archive + lock) collected
- [ ] Database dump included (NOT VERIFIED tooling)
- [ ] Biometric directories included if required, stored encrypted
- [ ] Backup restored into an empty scratch destination and `audit_verify` PASS
- [ ] Hashes compared against the recorded inventory

### 13.6 Recovery verification
- [ ] Destination empty before restore
- [ ] Layout preserved (`audit.jsonl`, `manifest.jsonl`, `archive/`)
- [ ] `audit_verify` PASS with identical record count, sequence and hashes
- [ ] `attendance_report.py` reads the restored journal
- [ ] First post-restore audit write succeeds and continues the chain

### 13.7 Incident escalation
- [ ] Capture the exact tool output (category, exit code, line/segment) — never the data
- [ ] Stop audited writes
- [ ] Preserve the audit installation and any corrupted artifacts as-is
- [ ] Record what was changed and when
- [ ] Escalate to the repository owner; do not attempt an undocumented repair

---

## 14. Related documentation

- [README.md](../README.md) — setup, API surface, roles
- [DEVELOPMENT_STATUS.md](../DEVELOPMENT_STATUS.md) — current status and open findings
- [docs/README.md](README.md) — the documentation index and label meanings
- [docs/API_REFERENCE.md](API_REFERENCE.md) — the backend HTTP contract as implemented
- [docs/CONFIGURATION_AND_LIMITATIONS.md](CONFIGURATION_AND_LIMITATIONS.md) — every variable, its validated default and the findings register
- [docs/TROUBLESHOOTING.md](TROUBLESHOOTING.md) — symptom-first diagnosis; use it when a step here fails
- [docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md](PHASE_OWNER_ACCEPTANCE_LEDGER.md) — accepted checkpoints
- [docs/AUDIT_JOURNAL_DESIGN.md](AUDIT_JOURNAL_DESIGN.md) — audit layout, crash-state recovery (§9.4)
- [docs/PHASE6_DOCKER_DEPLOYMENT.md](PHASE6_DOCKER_DEPLOYMENT.md) — container topology and operations
- [DB_DESIGN.md](../DB_DESIGN.md) — database design and migration rules
- [ARCHITECTURE.md](../ARCHITECTURE.md) — architecture and decisions
- [docs/P8_3_CLEAN_DEPLOYMENT_AND_RECOVERY_REPORT.md](P8_3_CLEAN_DEPLOYMENT_AND_RECOVERY_REPORT.md) — the recovery evidence this runbook cites
