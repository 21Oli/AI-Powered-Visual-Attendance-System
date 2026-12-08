# AI-Powered Visual Attendance System

An AI-powered, computer-vision-based attendance system: employees are
enrolled with multiple face samples, and a live camera pipeline detects
faces, assesses their quality, recognizes enrolled people against stored
embeddings, and turns temporally verified recognitions into structured
attendance events.

**Status:** **Phase 6 (Docker / deployment) — COMPLETE, ACCEPTED WITH FINDINGS
(2026-11-27).** Phase 7 (Advanced Liveness + Optimization) is **IN PROGRESS**:
P7.1 baseline measurement and P7.2 architecture are **accepted with findings**;
P7.3 implemented the basic-liveness stage and P7.3-R1 remediated its source
audit; P7.2a threshold-calibration design, P7.4.1 validation plan, P7.4.2
synthetic contract validation, P7.4.3 in-loop performance/failure-path evidence,
P7.4.4 findings disposition & readiness gate and P7.4.5 bounded findings
remediation are **complete**. The liveness stage remains **uncalibrated,
disabled by default, and unverified on real faces**: calibration readiness,
controlled real-world validation and production readiness are **NOT MET**, and
**no optimization exists**.

**Phase 8 (validation and release preparation) is IN PROGRESS.** P8.1
(full-system integration validation), P8.2 (security and reliability acceptance)
and P8.3 (clean deployment and recovery validation) are **ACCEPTED — PASS WITH
FINDINGS (2026-12-02)**. P8.4 (documentation and release preparation):
P8.4.1 (documentation inventory and audit), P8.4.2 (security-critical
documentation corrections), P8.4.3 (project status documentation re-baseline),
P8.4.4 (operations runbook), P8.4.5 (configuration reference and known
limitations), P8.4.6 (API reference and documentation index) and P8.4.7
(troubleshooting guide and contributor guidance) are **ACCEPTED — PASS WITH
FINDINGS (2026-12-07)**. P8.4.8 (final documentation consistency and release
readiness audit) is **EXECUTION COMPLETE — PENDING OWNER ACCEPTANCE**, and
**P8.5 final close-out is NOT STARTED**. The newest status block in
[docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md](docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md)
remains the authoritative record of which checkpoints are accepted; this
paragraph is checkpoint-dated and does not override it.

Phase 6 acceptance covers deployment scope only, and Phase 8 validation is
checkpoint-scoped: the application is **not fully complete or production-ready**.
Still outstanding: attendance check-in/checkout lifecycle **untested** (no
check-in route), biometric recognition **unverified** (embedding and model
storage empty), non-Admin runtime RBAC **untested**, two residual sessions from
earlier checkpoints, logout replay not verified, liveness calibration
**INCONCLUSIVE** (stage disabled by default), end-to-end latency and p99
**INCONCLUSIVE**, and deployment-level CORS/TLS/reverse-proxy behaviour
**untested**. Test evidence is checkpoint-scoped, not a current suite total: the
P8.2 run (2026-12-02) executed **2,574 backend tests — 2,569 passed, 5 skipped,
0 failed, 0 errors** — plus **111 frontend BFF tests, all passing**, across four
files. See [DEVELOPMENT_STATUS.md](DEVELOPMENT_STATUS.md),
[docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md](docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md)
and [docs/PHASE6_DOCKER_DEPLOYMENT.md](docs/PHASE6_DOCKER_DEPLOYMENT.md) §17.

**Phase 1 record.** Phase 1 (Computer Vision Core) — Steps 10 (face
recognition), 11 (temporal / multi-frame verification), 12
(unknown-face handling), and 13 (attendance event engine) complete.
Step 14 (testing & evaluation): software regression green (654
tests); empirical CV evaluation BLOCKED on missing model artifacts /
consented labeled data — see
[DEVELOPMENT_STATUS.md](DEVELOPMENT_STATUS.md) and
[reports/phase1_evaluation.md](reports/phase1_evaluation.md). Step 15
(integration demo): integration & automated smoke tests green — run it
with `python tools/run_integration_demo.py --smoke` (deterministic,
hardware-free; `--live` is an explicit opt-in real-camera run). The
operator-supplied `models/yunet.onnx` and `models/sface.onnx` enable
`--live`'s full pipeline path; real-camera recognition results have
not yet been recorded, and empirical CV accuracy evaluation remains
BLOCKED on consented labeled data (see
[reports/phase1_evaluation.md](reports/phase1_evaluation.md)).

## Core architectural principle

Identity, Recognition, and Attendance are deliberately separate concerns:

```text
Camera → Face Detection → Face Quality → Recognition → Confidence
       → Temporal Verification → Attendance Decision → Attendance Event
```

A face being recognized does **not** automatically mean attendance should
be recorded. See [ARCHITECTURE.md](ARCHITECTURE.md).

## Repository layout

```text
src/          Production code (reusable modules)
notebooks/    Experimentation and demonstration only
data/         Employees, face samples, embeddings, attendance journal,
              logs (all git-ignored)
models/       Model weights (git-ignored; downloaded at runtime)
tests/        Test suite
reports/      Evaluation reports
docs/         Supplementary documentation
```

> **Notebook = experimentation and demonstration.**
> **`src/` = reusable production code.** Stable logic graduates from
> notebooks into `src/`.

## Setup

Prerequisites: Python 3.14 (Windows x64 was used during development).

```bash
# 1. Create and activate the virtual environment
python -m venv .venv
.venv\Scripts\activate          # Windows (cmd/PowerShell)
source .venv/bin/activate       # Linux/macOS

# 2. Install pinned dependencies
python -m pip install -r requirements.txt

# 3. Create your local environment file
cp .env.example .env

# 4. Run the verification suite
.venv/Scripts/python.exe -m pytest tests/ -v    # Windows
python -m pytest tests/ -v                      # Linux/macOS
```

## HTTP API (`/api/v1`, loopback by default)

The FastAPI backend serves **15 routes** under `/api/v1`: the eight Phase 3
business endpoints, the three Phase 5 authentication endpoints and the four
Admin-only user-administration endpoints. Authentication, sessions, the role
matrix and the complete route inventory are documented in the subsections
"Route inventory", "Authentication and sessions" and "Roles and permissions"
below.

- `src/api.py` serves the eight business endpoints under `/api/v1`, and
  every route has behaviour:
  `GET /health` (liveness), `POST/GET /employees`,
  `GET/PATCH /employees/{employee_id}`,
  `POST /employees/{employee_id}/deactivate`, `GET /attendance` and
  `POST /attendance/{employee_id}/checkout`.
- **The routes contain no business logic.** They translate HTTP into one
  call on `src/api_service.py`, which delegates to the existing
  `EmployeeRepository`, `AttendanceEngine`/`AttendanceEventStore` and
  `AttendanceQueryService`. PostgreSQL stores employee metadata only; the
  JSONL journal stays the sole authoritative attendance record. The journal is
  read through the store's validation on every request (never repaired or
  rewritten on read), so a corrupt journal answers
  `503 ATTENDANCE_UNAVAILABLE` and is left byte-identical.
- **Employee metadata** — create/list/get, `PATCH` limited to `full_name`,
  deactivate. Keyset pagination on `employee_id` (`after`, `limit`, default
  20, clamped at 100). Duplicate id → `409 EMPLOYEE_EXISTS`; missing →
  `404 EMPLOYEE_NOT_FOUND`; invalid input → `422 EMPLOYEE_INVALID`.
- **Attendance reads** load and validate the current journal through the
  store. A torn tail is reported (`incomplete_trailing_record`), never
  repaired on read; a corrupt or unreadable journal answers
  `503 ATTENDANCE_UNAVAILABLE` and leaves the file untouched.
- **Checkout is an operator-authorized engine call**, not a camera decision:
  `POST /attendance/{id}/checkout` supplies an explicit
  `OperatorAuthorization` to `AttendanceEngine.operator_checkout`, which applies
  the same policy code as the camera path — active employee, open session, and
  the 300 s `check_out_cooldown_seconds` window (an owner-approved decision: an
  operator check-out inside that window is refused, not exempted). `201` only
  after the durable JSONL append; `404` for an unknown employee;
  `409 CHECKOUT_REJECTED` with `EMPLOYEE_INACTIVE`, `NO_OPEN_SESSION` or
  `CHECKOUT_COOLDOWN`; `503` with `PERSISTENCE_UNCONFIRMED` when the append
  cannot be confirmed. No `TemporalVerificationResult` is ever constructed and
  an authorization cannot be built with the biometric source, so the endpoint
  never claims biometric verification. Check-out requests are serialized inside
  the API process, so two overlapping requests cannot both append. No check-in
  endpoint exists: check-in stays camera-authorized.
- Nothing in these routes reconciles a residual open session, and no
  database schema was changed for this step (`employee` only).
- Run it locally (binds to the validated loopback address only):

```bash
python tools/run_api.py              # API_HOST=127.0.0.1, API_PORT=8000
python tools/run_api.py --print-bind # print the validated bind, then exit
```

- Settings come from the environment through `src.config`
  (`API_HOST`, `API_PORT`; see `.env.example`). Non-loopback or invalid
  values are rejected by configuration validation itself — the runner
  fails fast (exit code 2, sanitized message) and never starts a
  server.
- **Single-process startup guard (Step 1.4, Windows):** before serving,
  `run_server` acquires an OS-enforced exclusive lock (`msvcrt.locking`,
  one byte at offset 0 of `data/api_guard.lock`, path derived from
  `DATA_DIR`) and holds it for the server's entire lifetime. A second
  API process is refused: the runner exits **3** with a sanitized
  one-line diagnostic and Uvicorn never starts. Orderly shutdown
  releases the lock; abrupt process termination also does (the OS
  releases it with the process), and a stale guard file never blocks a
  later startup. The lock file is idempotent — the initial byte is
  written only when empty, so repeated starts never grow it. Non-Windows
  platforms fail deterministically (no POSIX fallback); this is a
  **local single-process development safeguard, not a security
  boundary**.
- Runner exit codes: `0` success, `2` invalid/non-loopback
  configuration, `3` startup-guard failure (contention or unsupported
  platform), `4` G2 schema-compatibility refusal (below), `1` for other
  unexpected runtime failures. `run_migrations.py` uses its own map.
- Error responses use one stable envelope:
  `{"error": {"code": <machine_code>, "message": <sanitized>}}`, with
  machine codes (`HTTP_ERROR`, `REQUEST_INVALID`, `INTERNAL_ERROR`,
  `EMPLOYEE_EXISTS`, `EMPLOYEE_NOT_FOUND`, `EMPLOYEE_INVALID`,
  `CHECKOUT_REJECTED`, `ATTENDANCE_UNAVAILABLE`,
  `PERSISTENCE_UNCONFIRMED`, `PERSISTENCE_REJECTED`, plus the distinct
  `CONFIG_INVALID` / `DATABASE_UNAVAILABLE` / `DATABASE_CONFIG_INVALID`
  handlers) deliberately separate from human messages. The authentication,
  authorization and user-administration surfaces add their own codes to the
  same envelope: `AUTHENTICATION_REQUIRED` (401), `PERMISSION_DENIED` (403),
  `ORIGIN_NOT_ALLOWED` (403), `LOGIN_RATE_LIMITED` (429),
  `AUDIT_UNAVAILABLE` / `AUDIT_RESULT_UNCERTAIN` (503),
  `VALIDATION_FAILED` / `INVALID_LIMIT` (400), `INVALID_ROLE`,
  `USER_ALREADY_EXISTS`, `USER_NOT_FOUND`, `LAST_ADMIN_PROTECTED`,
  `SELF_ROLE_CHANGE`, `SELF_DEACTIVATION`, `ADMIN_ALREADY_EXISTS`,
  `PASSWORD_TOO_SHORT`, `FORBIDDEN` (403) and `SESSION_REVOCATION_FAILED`
  (503). Raw exceptions, tracebacks, DSNs/credentials, and internal
  filesystem paths never appear in responses.
- **Security posture.** The API **is authenticated** (Phase 5). Every
  route except `GET /health`, `POST /auth/login` and `POST /auth/logout`
  requires the `va_session` session cookie, and every business route
  additionally requires a permission (see "Roles and permissions").
  Loopback-only binding remains a development safety measure and **not**
  a production boundary. There is still **no CORS middleware** — no
  `Access-Control-*` response header is emitted and only same-origin
  browser clients (the dashboard BFF) can use the API — and there is no
  documentation UI (`/docs`, `/redoc`, `/openapi.json` are disabled).
  Deployment CORS, TLS and reverse-proxy behaviour have **not** been
  validated, and no production deployment of this API has been performed
  or verified.
- **Read-only startup verification (G2, Step 38):** after the process
  guard is acquired and before Uvicorn is imported, `run_server()` opens
  **one** connection to `ATTENDANCE_DATABASE_URL`, takes the migration
  advisory lock, reads one `REPEATABLE READ READ ONLY` snapshot, checks the
  ledger against the shipped `migrations/` files, confirms the unlock, and
  closes. Both `ATTENDANCE_DATABASE_URL` and `ATTENDANCE_TEST_DATABASE_URL`
  are required; the test DSN is used only for a normalized distinctness
  check and is never connected to. Nothing is written, no migration is
  applied, and a missing ledger is refused rather than created. A mismatch
  refuses startup with a stable diagnostic code and exit `4`.
- Importing the API and `create_app()` remain database-side-effect-free
  (test-enforced): startup changes no schema, runs no migration, writes
  no attendance event, opens no camera and stores no biometric data. The
  only attendance-journal write the API can perform is the explicit,
  audited operator check-out described above.

### Route inventory

All paths are relative to `/api/v1`. "Session" means the `va_session`
cookie; "Origin" means the request must also carry exactly one trusted
`Origin` header (see below).

| Method | Path | Credential | Required permission | Notes |
|---|---|---|---|---|
| `GET` | `/health` | none | — | Liveness of the API process only; no database check |
| `POST` | `/auth/login` | none | — | Origin required; `200` + `Set-Cookie` on success |
| `POST` | `/auth/logout` | optional | — | Origin required; always `204`, clears the cookie |
| `GET` | `/auth/me` | session | any role | Identity only (`user_id`, `username`, `role`, `is_active`), `cache-control: no-store` |
| `POST` | `/employees` | session | `employees:create` | Origin required; `201` |
| `GET` | `/employees` | session | `employees:read` | Keyset page (`after`, `limit`) |
| `GET` | `/employees/{employee_id}` | session | `employees:read` | `404 EMPLOYEE_NOT_FOUND` when absent |
| `PATCH` | `/employees/{employee_id}` | session | `employees:update` | Origin required; `full_name` only |
| `POST` | `/employees/{employee_id}/deactivate` | session | `employees:deactivate` | Origin required; idempotent |
| `GET` | `/attendance` | session | `attendance:read` | Whole validated journal, append order |
| `POST` | `/attendance/{employee_id}/checkout` | session | `attendance:checkout` | Origin required; `201` only after the durable append |
| `GET` | `/users` | session | `users:manage` | Admin only; paginated |
| `POST` | `/users` | session | `users:manage` | Admin only; `201` |
| `PATCH` | `/users/{user_id}/role` | session | `users:manage` | Admin only |
| `POST` | `/users/{user_id}/deactivate` | session | `users:manage` | Admin only; revokes the target's sessions |

There is no check-in route and no audit-read route: check-in remains
camera-authorized, and `audit:read` exists in the policy matrix but no HTTP
route consumes it today.

### Authentication and sessions

- **Login** — `POST /api/v1/auth/login` with `{"username", "password"}`
  (the only accepted fields; `user_id`, `role` and `is_active` are refused).
  Success is `200` with the four identity fields in the body and the session
  token **only** in `Set-Cookie`. Unknown user, wrong password and inactive
  account all answer the same sanitized `401 AUTHENTICATION_REQUIRED`, so the
  response cannot be used to enumerate accounts. A throttled attempt answers
  `429 LOGIN_RATE_LIMITED`; a missing database answers `503`.
- **Logout** — `POST /api/v1/auth/logout` requires no session and always
  answers `204`, clearing the cookie even when the session was already expired
  or revoked. It never reads a body or a query parameter, so a client cannot
  nominate a different session to revoke.
- **Current user** — `GET /api/v1/auth/me` returns the authenticated
  principal's identity and never a credential, with `cache-control: no-store`.
- **Session cookie** (the only credential the browser holds):

  | Attribute | Value |
  |---|---|
  | Name | `va_session` |
  | `Path` | `/api/v1` (the API namespace only) |
  | `HttpOnly` | yes — script cannot read it |
  | `SameSite` | `Lax` |
  | `Secure` | `false` in development/testing, `true` in staging/production |
  | `Domain` | unset — host-only, with no override |
  | `Max-Age` | `43,200` seconds (12 h, the absolute session cap) |

- **Server-side session** — the token is an opaque 256-bit value; only its
  digest is stored (`user_session`), so a database read cannot replay it.
  Lifetime is a sliding **8-hour** idle timeout bounded by a **12-hour**
  absolute cap; the cookie's `Max-Age` equals the absolute cap and is never
  renewed by activity. There is **no cookie-signing secret** — the cookie is
  an opaque random token, not a signed assertion, so nothing reads a
  `SESSION_SECRET`.
- **`401` vs `403`** — `401 AUTHENTICATION_REQUIRED` means no usable session
  was presented (absent, malformed, unknown, expired, revoked or inactive),
  and the message never says which. `403 PERMISSION_DENIED` means the session
  is valid but the role lacks the permission, and the fixed message names
  neither the role nor the account.
- **Trusted origin (CSRF)** — `POST /auth/login` and `POST /auth/logout`
  always require exactly one `Origin` header equal to a configured trust
  entry; the four cookie-authenticated business mutations require it whenever
  the request carries the session cookie. Missing, duplicated, `null`,
  malformed or untrusted origins answer `403 ORIGIN_NOT_ALLOWED`; there is no
  `Referer` fallback and no `Host`/`X-Forwarded-*` inference. Because the
  cookie is `SameSite=Lax`, a cross-site `POST` does not carry it; the explicit
  guard is the additional half of the same policy for the mutations that are
  reachable from a browser. Origins are configured with
  `ATTENDANCE_TRUSTED_ORIGINS` (see `.env.example` and
  [docs/PHASE6_DOCKER_DEPLOYMENT.md](docs/PHASE6_DOCKER_DEPLOYMENT.md) §7.1).
  The four user-administration routes do not currently apply the explicit
  trusted-Origin guard. Although the session cookie uses `SameSite=Lax`, this
  attribute alone should not be treated as comprehensive CSRF protection.
  CSRF protection for the three state-changing user-administration routes has
  not been established and requires separate security review. `SameSite` is
  evaluated per **site** (scheme and registrable domain), not per origin or
  port, so it does not separate two origins of the same site; only the Origin
  guard compares the actual origin.
  Their `users:manage` check is authentication and authorization, not CSRF
  protection, and no CSRF token, double-submit cookie or equivalent control
  exists anywhere in the API. The dashboard BFF does not proxy these routes at
  all, which does not prevent a browser (or any other client) from calling the
  API origin directly: the BFF allowlist constrains the dashboard, not the
  backend.
- **Login throttling** — after 5 failed attempts for the same normalized
  username inside a 15-minute window, further attempts answer
  `429 LOGIN_RATE_LIMITED`; the counter expires with the window (no permanent
  lockout, no unlock path). The limiter is **process-local**: it does not
  coordinate across multiple API processes.
- **Audit** — `auth.login`, `auth.logout` and `authz.denied` events are
  written best-effort; a restricted audit subsystem never changes the HTTP
  outcome of a request.

### Roles and permissions

Exactly four roles exist, each with a fixed permission set — no inheritance,
no hierarchy and no implicit administrative power. The policy lives in
`src/authz.py`; a permission is never accepted from the client, an unknown or
non-`Role` value grants nothing, and `is_active = false` grants nothing.

| Role | Permissions |
|---|---|
| **Admin** | all eight: `employees:read`, `employees:create`, `employees:update`, `employees:deactivate`, `attendance:read`, `attendance:checkout`, `audit:read`, `users:manage` |
| **HR Manager** | `employees:read`, `employees:create`, `employees:update`, `attendance:read`, `attendance:checkout` |
| **Operator** | `employees:read`, `attendance:read`, `attendance:checkout` |
| **Auditor** | `employees:read`, `attendance:read`, `audit:read` |

Consequences worth knowing before exposing the API: only Admin may change a
role, deactivate a user or deactivate an employee; only Admin and HR Manager
may create or rename an employee; Operator cannot create, modify or
deactivate employee records; Auditor can read employees and attendance but
cannot check out and has no HTTP route for `audit:read`.

**Unverified at runtime (carried forward, not resolved here):** the Phase 6
acceptance recorded that only the Admin role was exercised against a running
deployment — HR Manager, Operator and Auditor behaviour is **UNTESTED** at
runtime (Phase 6 finding F6). The matrix itself is enforced by unit tests
(`tests/test_authz.py`, `tests/test_api_rbac.py`), not by a live multi-role
deployment.

## Face-detection model (manual download)

Step 05's face detector needs the official YuNet ONNX model, which is not
bundled with opencv-python and is intentionally kept out of Git:

```bash
python tools/download_yunet_model.py          # download, verify, install
python tools/download_yunet_model.py --validate-only   # check an existing file
python tools/download_yunet_model.py --help   # all options incl. --replace
```

The application never downloads the model automatically; see
[docs/YUNET_MODEL.md](docs/YUNET_MODEL.md) for provenance, verification,
replacement, and troubleshooting.

## Operator enrollment (consent required)

Make one employee a recognition candidate by capturing face samples and
embedding them into the single stored embedding the recognizer discovers:

```bash
python tools/enroll_employee.py \
    --employee-id "EMP-0042" --full-name "Ada Lovelace" --confirm-consent
```

* **Prerequisites:** `models/yunet.onnx` and `models/sface.onnx` must be
  present (see above / the live demo's notes); the tool aborts with a
  clear message before touching the camera if either is missing.
* **Consent is mandatory:** pass `--confirm-consent` only after the
  participant has explicitly agreed to face capture, sample storage, and
  embedding creation. Without the flag the tool does nothing (exit 2).
* **What happens:** the existing enrollment service captures and
  publishes face samples (`data/face_samples/…`, `data/employees/…/employee.json`),
  then the existing bridge embeds the published samples into exactly one
  stored embedding (`data/embeddings/…`). The tool finishes only after it
  can confirm the ID is discoverable through
  `EmbeddingStorageService.list_employee_ids()` — the same candidate list
  the live recognizer uses.
* **Camera frame size:** the tool requests the project's configured
  default camera resolution (`src.config.CAMERA`: 1280×720). If the
  device does not deliver that resolution, pass an explicit
  `--frame-size WIDTHxHEIGHT` override (e.g. `--frame-size 640x480`,
  same parser as the live demo's `--frame-size`). Validation is never
  bypassed: dimensions must be positive and the camera must actually
  apply the requested size, or acquisition fails loudly as before.
* **Duplicates are never overwritten.** An existing enrollment or an
  existing stored embedding aborts the run (exit 1) before anything is
  changed. Re-enrollment for the same ID requires manually deleting that
  employee's data (`data/employees/<encoded-id>`, `data/face_samples/<encoded-id>`,
  `data/embeddings/<encoded>.*`) first — an operator-owned, explicit action.
* **Partial failure & recovery:** if capture fails, nothing is published;
  if embedding fails after a completed capture, the published enrollment
  stays on disk (it is legitimate Step 07 data) and the employee simply
  is not a recognition candidate until embedding succeeds — fix the
  cause and re-run, or delete the enrollment data directories manually
  if you want a clean re-enrollment. Face crops, samples, and embeddings
  are never printed or logged.
* **Verify without any camera run:**
  `python tools/run_integration_demo.py --smoke` (deterministic,
  hardware-free) or, opt-in, `python tools/run_integration_demo.py --live`
  with the participant in view — `recognition: matched` replaces
  `no_candidates` now that a candidate exists.
* **Sharpness diagnostic (opt-in, console-only):** during a `--live`
  run, `--report-quality-metrics` makes frames rejected specifically
  for `blur` also print the measured sharpness value and the
  configured threshold (numbers only; nothing saved to files or
  logs). Disabled by default. Use the measured values to inform the
  Phase-2 threshold-calibration discussion — they never auto-tune
  anything.
* **Unknown-face handling (Step 12, live):** during a `--live` run the
  real `UnknownFaceHandler` now consumes every full-chain temporal
  result and prints report-only console lines — `unknown-face outcome
  observed (…)` for the first unresolved face in an episode,
  `suppressed (…; suppressed_frames=N)` for repeats inside the
  30-second cooldown, and `episode_ended (suppressed_frames=N)` when a
  temporally verified identity resolves the episode. Console lines
  only: never crops, embeddings, or identities, and nothing is saved
  to files or logs by this reporting. A single MATCHED frame is still
  never treated as verified (the Step 11 streak requirement stands).

The `--live` demo itself never enrolls; enrollment is operator-driven and
consent-gated by design.

> **Live status (2026-10-20, log-backed):** two real `--live` sessions
> ran on the development machine — the operator-supplied `yunet.onnx`
> and `sface.onnx` loaded, the real camera acquired (index 0) and
> released cleanly, with zero errors in `data/logs/app.log`. These
> sessions performed **no enrollment**, so no recognition decision was
> possible; real-camera recognition accuracy remains unrecorded. The
> remaining open rehearsal step is a supervised consented
> enroll → recognize (`VERIFIED` event) → delete cycle.

### Deleting an enrollment (receipt-required, irreversible)

Remove one employee's samples, manifest, and stored embedding when they
withdraw consent or the record is wrong:

```bash
# 1. Preview — prints exactly which artifacts exist for the ID; no changes:
python tools/delete_enrollment.py --employee-id "EMP-0042"

# 2. Delete — requires TWO separate flags; neither bypasses validation:
python tools/delete_enrollment.py --employee-id "EMP-0042" --execute --confirm-delete
```

* **What is deleted:** only the selected employee's own artifacts —
  `data/embeddings/<encoded>.npz` + `<encoded>.meta.json`,
  `data/employees/<encoded>/` (the `employee.json` manifest), and
  `data/face_samples/<encoded>/`. Shared model files, configuration,
  logs, and other employees' records are never touched. All paths are
  derived from the validated ID (path traversal and invalid IDs are
  rejected before anything runs).
* **Confirmation:** `--execute` alone is refused (exit 2). Both flags
  together trigger deletion; they never bypass the ID validation or the
  target-existence check (deleting a nonexistent enrollment is refused,
  exit 1).
* **Order & crash behavior:** deletion mirrors enrollment's publish
  order in reverse (embedding record first, manifest before samples),
  so a mid-deletion crash can only leave the publish-safe state
  (orphaned samples without a declared enrollment) — never a declared
  enrollment without its images. A failure prints exactly what was
  removed and what remains; success is printed only after the
  employee's ID is provably absent from
  `EmbeddingStorageService.list_employee_ids()`.
* **Recovery limitation:** deletion is irreversible — deleted
  biometric artifacts are recoverable only by re-enrolling the
  (re-consenting) participant.

### Employee metadata export and import checks (Phase 3)

Phase 3's PostgreSQL importer needs employee metadata from a supported
source. That source is the enrollment manifest's `employee` section
(`data/employees/<encoded>/employee.json`, `format_version: 1`); this
CLI exports it as a versioned JSONL artifact and touches nothing else:

```bash
python tools/export_employee_metadata.py                    # fail-closed export
python tools/export_employee_metadata.py --overwrite        # replace an existing artifact
python tools/export_employee_metadata.py --allow-partial    # valid records only (exit 1)
```

* **Output:** `data/exports/employee_metadata.jsonl` (override with
  `--output`), one record per line with exactly five keys —
  `schema_version` (1), `employee_id`, `full_name`, `is_active`, and the
  original enrollment `created_at` preserved verbatim. The artifact is
  **personal data**: it is git-ignored, permission-restricted to the
  owner where the platform supports it, and should be deleted when no
  longer needed.
* **Never touched:** face samples, embeddings, the attendance journal,
  and PostgreSQL. Only `employee.json` files directly under
  `data/employees/` are read; symlinked paths are refused.
* **Safety:** an existing artifact is never replaced silently (exit 2
  without `--overwrite`); any malformed/inconsistent manifest blocks the
  whole export unless `--allow-partial` is given; every rejection is
  reported by directory name and reason code, never by employee name.
* **Validate an export (no database):**
  ```bash
  python tools/import_employee_metadata.py --validate-only
  python tools/import_employee_metadata.py --validate-only --report reports/import.json
  ```
  Checks every record against the five-key contract, rejects duplicate
  IDs, and optionally writes a JSON report of counts, employee IDs,
  differing field names, and reason codes — never names. Exit codes: `0`
  clean, `1` rejected records, `2` CLI/configuration refusal.
* **Import policy:** the importer creates employees that are absent,
  skips ones that match exactly, reports conflicts **without ever
  updating them**, and never deactivates anyone.
* **Dry run (default):** classifies against PostgreSQL over a
  **server-enforced read-only** connection — every connection is put in
  read-only mode before the first statement, so a write cannot happen
  even by mistake. `--apply` is the only mode that gets a read-write
  connection, and it only inserts missing employees.
* **Configuration:** `ATTENDANCE_DATABASE_URL` (see `.env.example`).
  `--validate-only` needs no configured DSN, no driver, and no
  connectivity; it never builds the repository.
* **Not yet verified against a server:** the repository wiring is
  **offline-tested only**. The real import of real employee metadata
  (Tier-2, Step 1.5c-3) is separately authorized and still requires the
  owner-provisioned dedicated test database and its marker.

## Applying schema migrations (Phase 3)

`tools/run_migrations.py` inspects and applies the SQL migrations in
`migrations/` against the configured application database
(`ATTENDANCE_DATABASE_URL`; there is no default and no fallback).

```bash
./.venv/Scripts/python.exe tools/run_migrations.py status
./.venv/Scripts/python.exe tools/run_migrations.py status --json
./.venv/Scripts/python.exe tools/run_migrations.py apply
```

* `status` is **read-only**: one `REPEATABLE READ READ ONLY` transaction,
  no advisory lock, no ledger creation, no writes.
* Output describes the target as `dbname=… host=… port=…` only — never a
  DSN, a user name, a password, or driver text.
* A target whose normalized identity equals
  `ATTENDANCE_TEST_DATABASE_URL` (the disposable Tier-2 database) is
  refused, and a configured-but-unreadable test DSN also refuses: the
  check fails closed, and there is no override flag.
* `apply` takes the fixed advisory lock, validates (or creates) the
  ledger, and runs each pending migration in its own transaction together
  with its ledger row; a failed script rolls back entirely. Migrations  are forward-only — recovery is a verified backup restore, not a
  down-migration.
* **The API checks this before serving (G2):** `tools/run_api.py` requires
  both DSNs and refuses to start (exit `4`, stable diagnostic code such as
  `MIGRATIONS_PENDING` or `MIGRATION_CHECKSUM_MISMATCH`) unless the ledger
  exactly matches the shipped files: non-empty set, ledger present, set
  beginning at V001, nothing pending, consistent versions and checksums.
  Verification is read-only and never applies anything — run `apply`
  first.

| Exit | Meaning |
|---|---|
| 0 | success |
| 1 | unexpected internal error |
| 2 | configuration/target refusal (missing, malformed, ambiguous, or the test database) |
| 3 | another run holds the advisory lock |
| 4 | database unavailable / driver failure |
| 5 | migration refused or failed (file, checksum, integrity, gap, missing script, application) |
| 6 | run completed but lock cleanup failed (outcome unconfirmed) |

No migration has been executed against an application database in this
project's history. The executor's live verification is read/lock-only
against the dedicated test database (DB_DESIGN.md §3.4, §3.7, §11.7).

## Attendance event storage

Accepted attendance events are durably journalled as JSON Lines at
`data/attendance/events.jsonl` (`AttendanceEventStore`). The journal
carries the two existing event types — `check_in` and `check_out`
(`EventType`, Phase 2 P2-6) — each in the same five-key envelope and
the same journal schema version (1). Ordinary verified attendance
continues to use the existing check-in path; the engine never
auto-triggers a checkout merely because an employee has an open
session — a checkout decision only occurs when an explicit checkout
decision reaches the engine's `CHECK_OUT` path. A composition
service (`DurableAttendanceService`) feeds engine decisions to the
store and reports exactly four outcomes — no event, durably persisted,
persistence rejected before any write (confirmed failure), or
persistence unconfirmed (original error preserved; no automatic
retry). The integration demo wires this composition into **opt-in**
live and smoke paths behind `--durable` (default off — see below);
without that flag no journal is loaded or written anywhere. One record
per event carries exactly `schema_version`, `event_id`, `employee_id`,
`event_type`, and `occurred_at` (UTC) — never images, embeddings,
scores, or unknown-person data. Appends use flush+fsync per record (a failed write
is reported as an unconfirmed record); an interrupted append can leave
an incomplete trailing line, which loading excludes *and reports*
(`incomplete_trailing_record=True`) while corruption anywhere else
raises a typed error with the exact line number. Details:
[DEVELOPMENT_STATUS.md](DEVELOPMENT_STATUS.md) Steps 21–26.

### Inspecting the journal (read-only report CLI)

A on-demand, read-only operator utility inspects the journal:
`python tools/attendance_report.py` lists events (chronological by
default, `--journal-order` for append order), filterable by verbatim
employee ID (`--employee`, repeatable) and by UTC date half-open
intervals (`--since`/`--until`/`--day`), with `--summary` for
per-employee × per-day counts, kept separate per event type: the
`CHECK_INS` table counts `check_in` events only, and an additive
`CHECK_OUTS` table counts `check_out` events only when the filtered
selection contains at least one checkout. Pre-P2-6 (check-in-only)
histories keep the prior summary format exactly; no work duration,
session window, or payroll total is inferred — the report is
count-oriented only. It never appends, repairs, or
rewrites the journal; it is **not wired into the live attendance
workflow** (the live demo remains unconnected to persistence). Exit
codes: `0` success (including an empty journal and a torn trailing
record — the torn tail is reported on stderr while valid rows print),
`2` corrupt/unsupported journal data (typed error, no rows printed),
`3` invalid arguments or dates. Site-local timezone display/filtering
is intentionally not supported yet — the journal stores UTC only.

### Durable live/smoke runs (opt-in, `--durable`)

One opt-in flag wires the journal into the integration demo for both
modes; without it, nothing is loaded or written and behavior is exactly
as before:

```bash
python tools/run_integration_demo.py --smoke --durable   # journal inside the run's temporary directory
python tools/run_integration_demo.py --live --durable    # journals to data/attendance/events.jsonl
```

* **What is persisted:** check-in **and check-out** events the real
  attendance engine authorizes (verified identity + the applicable
  independent check-in/check-out cooldown eligibility; a check-out is
  accepted only against a known open session — in memory or, on an
  in-memory miss, via the journal-backed session lookup) — one record,
  the exact `schema_version`/`event_id`/`employee_id`/
  `event_type`/`occurred_at` (UTC) envelope, appended with per-record
  `fsync`. Repeat check-ins are suppressed by recovering previously
  journaled cooldown anchors *before* any event is processed. P2-6
  durable startup restores check-in cooldown state **and** open-
session/check-out-anchor state from **one validated journal
  snapshot**; the journal-backed session lookup reloads persisted
events on every query (never a stale cache). There is no automatic
checkout trigger: a checkout is only ever an explicit engine decision.
* **Failure behavior (fail closed):** corrupt or unreadable journal
  data stops durable mode before any event is processed (smoke: exit
  `1` with the typed error; live: the run aborts before the camera
  opens). Migration/validation errors in the session lookup propagate
  — an employee is never silently treated as having no open session.
  An uncertain append is reported as
  `persistence unconfirmed` and is **never** automatically retried.
* **What is never persisted or logged:** unknown faces, crops,
  embeddings, similarity scores, or frames of any kind.
* **Real-camera status:** automated verification of the durable live
  path used injected camera/detector doubles; a supervised owner-run
  `--live --durable` session is the remaining evidence for real-camera
  behavior. Empirical CV accuracy evaluation remains blocked pending
  consented labeled data.

### Journal compatibility and upgrade/rollback practice

Verified from source (Phase 2, P2-6):

* The journal schema version is **1** (`ATTENDANCE_JOURNAL_SCHEMA_VERSION`)
  and remains **1** with `CHECK_OUT` events — no schema bump or
  migration was needed because the envelope is unchanged and the
  `event_type` field simply carries the new `check_out` value.
* Unknown event types, malformed records, and unsupported schema
  versions are never skipped by the loader: the journal fails with a
  typed error (exact line number reported), in every consumer — the
  report CLI (exit `2`), durable-mode recovery, and the
  journal-backed session lookup.
* **Rollback compatibility risk (verified, treat as real):** releases
  from before P2-6 know only `check_in`. A release at the P2-5
  checkpoint (`38984f6`) rejects the value `check_out` when mapping
  `event_type` through its event model, so `load_events()` fails for
  the **whole journal**, not just the checkout lines: an older release
  running against a journal that already contains checkout events
  reports corrupt data and cannot read any of it (fail closed — the
  session/anchor state for employees with only check-ins is equally
  unreachable). One checkout event therefore makes the journal
  unreadable by the older release.

Recommended operational practice (not automated; nothing here is
executed by the project):

1. **Back up before upgrading:** copy
   `data/attendance/events.jsonl` (and the whole `attendance/`
   directory) before any version change.
2. **Verify the target release's journal compatibility first** — the
   P2-6-era releases read schema-version-1 journals containing both
   `check_in` and `check_out` events; older releases do not (above).
3. **Test recovery on a synthetic copy** before production rollout:
   point a temporary `DATA_DIR` at a copied journal and run the
   durable smoke path.
4. **If a downgrade is required while checkout events exist**, expect
   fail-closed behavior — do **not** manually delete, re-sort, or edit
   journal lines as a workaround.
5. **Preserve the original journal** during any rollback
   investigation and restore a verified backup, or follow a separately
   reviewed migration/recovery procedure; the repository does not ship
   a conversion or downgrade tool.

## Container deployment (Phase 6)

Production-oriented container definitions live in `backend/Dockerfile`,
`frontend/Dockerfile` and `docker-compose.yml`;
`docs/PHASE6_DOCKER_DEPLOYMENT.md` documents the topology, persistent volumes,
environment variables, migration procedure and backup/rollback practice.

`docker compose config` validates: the Compose backend binds `0.0.0.0` under the
explicit, default-off `ATTENDANCE_ALLOW_NON_LOOPBACK_BIND` opt-in and publishes no
host port, so the frontend container can reach it over the private network.
Outside Compose the API stays loopback-only. The container path was subsequently
built, started and validated live in the CP6b activation checkpoints (three healthy
containers, zero restarts); `docs/P6_DEPLOYMENT_ACCEPTANCE_EVIDENCE.md` records the
offline review and `docs/PHASE6_DOCKER_DEPLOYMENT.md` §13.3 the runtime validation.
Phase 6 is **complete and accepted with findings** (2026-11-27,
[docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md](docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md));
Phase 7 is **in progress** (the liveness stage is uncalibrated and disabled by
default), Phase 8 checkpoints P8.1–P8.3 are **accepted with findings**
(2026-12-02), and P8.4 documentation is in progress.

Copy `.env.example` to `.env` and replace every `CHANGE_ME`; never commit `.env`.

## Environment variables

Copy `.env.example` to `.env` and adjust as needed. `.env` is git-ignored;
only keys actually consumed by the implemented code are listed there.

## Project memory

| File | Contents |
|---|---|
| [PROJECT_PLAN.md](PROJECT_PLAN.md) | Roadmap and intended architecture |
| [DEVELOPMENT_STATUS.md](DEVELOPMENT_STATUS.md) | What is actually done / in progress / blocked |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Technical architecture and decisions |
| [CHANGELOG.md](CHANGELOG.md) | Actual implemented changes |

## Documentation

- [docs/README.md](docs/README.md) — documentation index (current guidance, evidence,
  historical records and limitations).
- [docs/API_REFERENCE.md](docs/API_REFERENCE.md) — the backend HTTP contract as
  implemented: routes, authentication, authorization, payloads and error codes.
- [docs/OPERATIONS_RUNBOOK.md](docs/OPERATIONS_RUNBOOK.md) — install, start/stop,
  migrations, audit operations, backup and restore.
- [docs/CONFIGURATION_AND_LIMITATIONS.md](docs/CONFIGURATION_AND_LIMITATIONS.md) —
  environment variables, security constants and the known limitations register.
- [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) — diagnosing common symptoms
  safely: startup and configuration, database and migrations, authentication and
  authorization, the BFF proxy, attendance and employee errors, audit and archive
  problems, backup and recovery, and the escalation criteria.
- [CONTRIBUTING.md](CONTRIBUTING.md) — contributor guidance: repository layout,
  prerequisites, setup for Bash, PowerShell and cmd, test/lint/typecheck/build
  commands, security and privacy invariants, documentation duties and the
  owner-controlled Git workflow.
- [docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md](docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md) —
  owner acceptance records and the findings retained with each one.

## Git policy

The repository owner is the only person who pushes to GitHub. All agent
work stays local: inspect, implement, verify, and commit locally on request.
