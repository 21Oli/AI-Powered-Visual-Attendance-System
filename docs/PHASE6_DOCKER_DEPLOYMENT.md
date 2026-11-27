# Phase 6 — Docker, Containerization & Deployment Readiness

**Status:** **Phase 6 — COMPLETE, ACCEPTED WITH FINDINGS (2026-11-27).** The container artifacts are implemented, B1 is resolved in source by an explicit, default-off non-loopback bind opt-in (§2.1), and the Compose topology was built, started and validated live in the CP6b activation checkpoints (§13.3). The acceptance decision and its findings are recorded in `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` and §17.

**Scope boundary:** acceptance covers Phase 6 deployment scope only. It does not mean the application is complete or production-ready: the attendance check-in/checkout lifecycle is **UNTESTED**, biometric recognition is **UNVERIFIED**, and non-Admin runtime RBAC is **UNTESTED** (§14, §17).

**Document history:** this document was originally written while Phase 6 awaited owner review and no Docker daemon was available. §13.1, §13.2 and the earlier acceptance text are preserved as written; §13.3 and §17 record the later runtime validation and the acceptance decision. Acceptance is the owner's decision, not this document's.

**Source of truth:** the repository files this document describes. Every command, path, port and variable below was inspected from actual source, not assumed. Where a value is not determinable from the source, it is stated as “to be set by the operator” and never invented.

## 1. Phase 6 overview

Phase 6 makes the existing application runnable as containers and describable as a service topology, without changing application behavior, auth, RBAC, cookies, audit behavior, schema, journal semantics, or biometric handling.

In scope for this phase:

- A production-oriented backend image for the FastAPI service (`tools/run_api.py` → `src.api.run_server` over Uvicorn).
- A production-oriented frontend image for the Next.js dashboard (`frontend/`).
- A Docker Compose topology that wires frontend, backend, and PostgreSQL.
- Persistent-volume design for attendance journal, audit journal/archive, embeddings, and models.
- An offline-safe database/migration procedure that does not auto-run migrations on container start.
- Health, logging, shutdown, and security review tied to the existing implementation.
- A documented recommendation and acceptance evidence.

**Explicitly out of scope / not changed:**

- No `NEXT_PUBLIC_` secrets; no new auth mechanism; no second proxy.
- No attendance/embedding tables in PostgreSQL; no biometric data in PostgreSQL.
- No automatic audit rotation/truncation; no immutable-audit claim.
- No Redis, Nginx, Kubernetes, or other infrastructure: none of those is justified by the existing single-process API + same-origin BFF.
- No database connection, migration execution, role creation, or credential handling by this phase.
- Real-PostgreSQL Tier-2 concurrency verification remains BLOCKED and is not reclassified.

## 2. Deployment architecture

```
Internet / LAN
  │
  ▼
[ Reverse proxy / TLS terminator ]   ◄─ not implemented by this phase; documented as a prerequisite (§15)
  │  binds public-facing HTTPS, terminates TLS, forwards to frontend
  │
  ▼
frontend container        (Next.js production server, port 3000 internal)
  │  serves / , /login, /overview, /employees, /attendance, /system-status
  │  same-origin BFF at /api/v1/backend/* and /api/v1/auth/*
  │  server-only BACKEND_BASE_URL → backend container
  │
  ▼  (frontend-net only)
backend container         (FastAPI / Uvicorn, port 8000 internal)
  │  /api/v1/health, /auth/login, /auth/logout, /auth/me,
  │  /employees/*, /attendance/*, /users/*
  │  lazy psycopg to PostgreSQL (ATTENDANCE_DATABASE_URL)
  │  writes JSONL attendance journal, audit journal, logs
  │
  ▼  (database-net only — `internal: true`, no route off the host)
postgres container        (PostgreSQL, port 5432 internal)
  │  app_user / user_session (V002), employee metadata
  │  NOT exposed to host unless operator explicitly publishes it
```

Key points from the existing implementation:

- Network isolation: `frontend-net` (frontend + backend) and `database-net` (backend + db, `internal: true`). PostgreSQL has no interface on `frontend-net`; the frontend has none on `database-net`; the backend is the only container on both.
- The frontend is the only public entry point **in this topology**. The backend listens only on the private networks and publishes no host port.
- Backend-to-frontend communication is same-origin from the browser’s view; the frontend proxy is the only browser-visible API surface.
- Backend-to-database communication uses `psycopg` over `ATTENDANCE_DATABASE_URL`; the test DSN is never used for application connections.
- Startup for the backend is `tools/run_api.py`, which runs the Windows single-process startup guard and G2/G8 schema gate before importing Uvicorn. In a container, the platform-related guard is bypassed (documented, not removed), but the G2/G8 gate stays.

### 2.1 B1 — loopback-only bind vs. the container topology (resolved by opt-in)

`src/config.py` (`_validate_api_host_value`) accepts only `localhost`, a
`127.0.0.0/8` address or `::1`, and raises `ConfigError` for anything else;
`tests/test_config.py` and `tests/test_api.py` pin that behaviour (184 tests, exit
0 on this pass). The guard is an approved Phase 3 invariant — the API is never
network-exposed — not an oversight.

A process bound to the loopback address inside its own container is reachable
only from that container's network namespace. The frontend container therefore
cannot open `http://backend:8000`, and setting `API_HOST=0.0.0.0` does not fix
it: the backend fails its own startup validation and exits instead of serving.

Consequence (as found): the three-container topology could not carry traffic from
`frontend` to `backend`, because the backend refused to start with
`API_HOST=0.0.0.0`.

**Resolution (B1).** `src/config.py` now exposes exactly one explicit, default-off
opt-in: `ATTENDANCE_ALLOW_NON_LOOPBACK_BIND`. It is parsed with the project's
existing strict boolean vocabulary (`1`/`true`/`yes`/`on` versus
`0`/`false`/`no`/`off`), and an unrecognized value raises `ConfigError` — the
opt-in is never inferred. Unset means off. The loopback rule, its error messages
and every other validation rule are unchanged; only the single `is_loopback`
rejection branch consults the flag. Hostnames and malformed addresses are still
rejected with the opt-in enabled.

`docker-compose.yml` therefore sets, **for the backend service only**:

```yaml
API_HOST: "0.0.0.0"
ATTENDANCE_ALLOW_NON_LOOPBACK_BIND: "1"
```

The backend still publishes no host port (`expose: 8000` inside the private
network), so `0.0.0.0` means "all interfaces inside the container network", not
public exposure. Nothing else in the security model changes: the frontend stays
the only published service, PostgreSQL stays unpublished, and the BFF allowlist,
cookies, sessions, origin checks and authentication are untouched.

The standalone application default is unchanged: with the variable unset,
`API_HOST` must be loopback or startup fails, exactly as in Phase 3. Security
implications and how to disable the opt-in are in §14.

## 3. Container structure

### 3.1 Backend image

File: `backend/Dockerfile`

Design goals:

- Python base image is pinned/modal enough for repeatable builds, but not over-pinned to a moving micro-tag.
- Production dependencies come from `requirements.txt` only.
- No virtual env from the host is copied in.
- No `.env`, no credentials, no `data/`, no `models/`, no `.pytest_cache`, no `__pycache__` shipping from the build context.
- Non-root runtime user.
- Deterministic `pip install` with a pinned `requirements.txt` and a wheels/proxy-friendly default.
- Entrypoint runs the existing startup script, not an ad-hoc `uvicorn` invocation that would bypass the guard/schema gate.

Notes:

- The backend does **not** auto-apply migrations. It runs the existing `run_server` path, which refuses to serve unless the schema gate passes.
- Debug mode is not enabled; the app already has `docs_url=None, redoc_url=None, openapi_url=None`.
- The startup script is Windows-oriented in its local guard (`msvcrt`). The backend image documents the expected production command and the platform differences; it does not silently claim the Windows guard is portable.
- The image copies `backend/docker-entrypoint.sh`, marks it executable and uses it
  as `ENTRYPOINT`. No `CMD` is declared, so arguments passed to the image (for
  example `--print-bind`) reach `tools/run_api.py` unchanged.
- `HEALTHCHECK` probes `http://localhost:8000/api/v1/health` (liveness only; it is
  not a readiness or schema check).

### 3.2 Frontend image

File: `frontend/Dockerfile`

Design goals:

- Multi-stage: build with Node, ship a minimal runtime image running the Next.js production server.
- Use `npm` and `package-lock.json` (or the project’s lockfile) for deterministic build.
- Build with `npm run build`, run with `npm run start`.
- Non-root runtime user where supported.
- `BACKEND_BASE_URL` stays server-side; no `NEXT_PUBLIC_BACKEND_BASE_URL`.
- No CORS introduced by the container image; CORS behavior is the app’s existing same-origin BFF design.

Notes:

- Next.js production server still needs the backend reachable via `BACKEND_BASE_URL` at runtime. That is a deployment config, not an image secret.
- The frontend image does not expose the backend. The proxy is the frontend’s route handlers; the backend remains internal.
- The runtime stage installs **production** dependencies (`npm ci --omit=dev`),
  because `next start` needs the Next.js binary; it previously shipped without
  `node_modules`, which would have failed at startup.
- `next.config.ts` is copied into the runtime stage: the production server reads
  it at startup.
- `HEALTHCHECK` probes `http://localhost:3000/`.

### 3.3 Docker Compose

File: `docker-compose.yml`

Services:

- `frontend`
- `backend`
- `db`

Networking (two networks, least privilege):

- `frontend-net` (`driver: bridge`): `frontend` and `backend`. PostgreSQL is
  **not** attached. This carries the frontend's server-side BFF calls to
  `http://backend:8000`.
- `database-net` (`driver: bridge`, `internal: true`): `backend` and `db`. The
  frontend is **not** attached. `internal: true` removes any route off the host,
  so database traffic cannot leave this network. The backend keeps external
  egress through `frontend-net`.
- `backend` is the only container on both networks, so it is the only path between
  the dashboard and PostgreSQL.
- Only `frontend` is published to the host, and only its port 3000.
- `backend` (`expose: 8000`) and `db` publish no host port. Direct host access
  requires an explicit override file.
- `db` has a `pg_isready` healthcheck; `backend` waits on `condition:
  service_healthy`. That is TCP readiness only — the backend's G2/G8 gate is
  still the authoritative schema check.
- Limits: network separation reduces connectivity, but it is not a security
  boundary against a compromised container, and it does not replace application
  security, host hardening or firewall rules.

Volumes:

- `attendance-data`
- `audit-data`
- `embedding-data`
- `models-data` (read-only at runtime if models are preloaded; operator supplies them)
- `db-data`

Environment:

- Each service gets only the variables it needs.
- No `.env` committed. A `.env.example` with placeholders only is provided.

### 3.4 `.dockerignore`

File: `.dockerignore`

Excludes:

- `.git`, `.venv`, `node_modules`, `.next`, `.freebuff`, build artifacts from other stages, local `data/` trees, `models/` (unless an explicit model-copy stage is used), caches, IDE files, env files.

## 4. Backend build and run instructions

### 4.1 Build

From repository root:

```bash
docker build -t attendance-backend:latest -f backend/Dockerfile .
```

### 4.2 Run (standalone)

Standalone run is mainly useful for local validation. The backend still needs PostgreSQL and the environment it expects.

```bash
docker run --rm \
  -e APP_ENV=production \
  -e ATTENDANCE_DATABASE_URL=postgresql://... \
  -e ATTENDANCE_TEST_DATABASE_URL=postgresql://... \
  -e BACKEND_BASE_URL=http://host.docker.internal:8000 \
  -v attendance-data:/app/data/attendance \
  -v audit-data:/app/data/audit \
  -v embedding-data:/app/data/embeddings \
  -v models-data:/app/models:ro \
  -p 8000:8000 \
  attendance-backend:latest
```

Notes:

- Standalone runs are for validation only. Compose is the intended topology.
- `BACKEND_BASE_URL` is used by the frontend proxy, not by the backend itself. If you run the backend standalone, set it only if something else in your topology needs it.
- The backend does not write to `data/employees`, `data/face_samples`, or `data/exports` during normal API operation. Those paths exist in the app’s filesystem layout but are not part of the standard API runtime writes.

### 4.3 Startup contract

The container entry point invokes the same startup path as `tools/run_api.py`:

1. Load settings from environment.
2. Acquire the appropriate single-process guard. In a Linux container the Windows `msvcrt` guard is unavailable by design; the documented production command therefore relies on the rest of the startup gate and on the deployment ensuring one backend process per dataset.
3. Run the G2/G8 startup schema gate. A *temporary* database unavailability is retried within a bounded budget (section 4.4). Every other refusal, and an exhausted budget, exits with the same kind of refusal as the local runner (do not start serving).
4. Start Uvicorn with the validated loopback binding.

This means the container can refuse to start if configuration or schema is wrong; it does not mean it auto-migrates.

### 4.4 Startup retry and backoff (CP6a-H)

CP6a-IR2 observed PostgreSQL crash recovery taking about 440 seconds while the
backend restarted nine times (Docker's `restart: unless-stopped` bypasses
Compose's `depends_on: service_healthy` once the container has exited). The
startup gate is now retried, bounded, for transient database unavailability
only.

Retryable:

- `DATABASE_UNAVAILABLE` when the driver failure carries no definitely
  permanent SQLSTATE. This covers PostgreSQL answering `57P03` ("the database
  system is starting up") during crash recovery, and a socket-level refusal with
  no SQLSTATE at all.

Final on the first attempt:

- every other refusal code — `DATABASE_CONFIGURATION_INVALID`,
  `DATABASE_TARGET_INVALID`, `TEST_DATABASE_TARGET_REJECTED`,
  `MIGRATION_LEDGER_MISSING`, `MIGRATIONS_PENDING`, `MIGRATION_CHECKSUM_MISMATCH`,
  `UNKNOWN_MIGRATION`, `MIGRATION_HISTORY_INVALID`, `SCHEMA_INCOMPATIBLE`,
  `SCHEMA_INDETERMINATE`, `SCHEMA_CATALOG_UNREADABLE`,
  `SCHEMA_VERIFICATION_FAILED`, `MIGRATION_LOCK_UNAVAILABLE`,
  `MIGRATION_LOCK_RELEASE_FAILED`;
- `DATABASE_UNAVAILABLE` whose cause carries a permanent SQLSTATE (`28000`,
  `28P01`, `3D000`, `3F000`, `42501`);
- any exception that is not a startup-schema refusal (a programming or import
  error is never retried).

Budget (`src.startup_retry.STARTUP_RETRY_POLICY`):

- 20 attempts or 300 seconds, whichever comes first;
- exponential backoff of 1 s, 2 s, 4 s, 8 s, then 15 s per attempt;
- an attempt is never started when its preceding delay would cross the time
  budget, so the process exits promptly instead of sleeping past it.

Behavior:

- Each attempt is a complete, unmodified G2/G8 verification. The retry decides
  only *when* to call the gate again; it never bypasses, relaxes or shortens it,
  and it never applies a migration.
- Uvicorn is imported and started only after a fully successful verification, so
  no request is served while the database is still recovering.
- On exhaustion the original refusal is re-raised unchanged: one sanitized
  `<CODE>: <fixed message>` line to stderr and exit code `4`.
- Retry progress is logged as `startup database gate deferred: ... (code=...);
  attempt n of N, retrying in Xs`. No DSN, host, user, SQL text or driver message
  is logged.
- The budget is deliberately shorter than a long recovery. It does not try to
  outwait an outage forever; it replaces a tight restart loop with a paced one
  (a restart happens after the budget is spent, not seconds after each failure).

Limitations: the retry cannot help when the failure is a configuration or schema
problem, and it does not detect a host suspend/resume. It also makes a
misconfigured credential take up to one budget to surface — the refusal is still
accurate, only later.

## 5. Frontend build and run instructions

### 5.1 Build

From repository root:

```bash
docker build -t attendance-frontend:latest -f frontend/Dockerfile .
```

### 5.2 Run (standalone)

```bash
docker run --rm \
  -e BACKEND_BASE_URL=http://backend:8000 \
  -e NODE_ENV=production \
  -p 3000:3000 \
  attendance-frontend:latest
```

Notes:

- `BACKEND_BASE_URL` is the **internal** backend address when used with Compose.
- The frontend image does not need database credentials, session secrets, or trusted-origin details at the image level. Those live with the backend/deployment.
- Development server is not used in the image. The image runs the production server.

## 6. Docker Compose instructions

### 6.1 Start

```bash
docker compose up --build
```

or detached:

```bash
docker compose up --build -d
```

### 6.2 Stop

```bash
docker compose down
```

To also remove volumes (destructive — do not do this on a real data set):

```bash
docker compose down -v
```

### 6.3 Topology notes

- `frontend` depends on `backend`.
- `backend` waits for `db` to report healthy (`pg_isready`), which is TCP
  readiness only.
- `depends_on` is an ordering aid, never a readiness proof. The backend’s own
  startup gate is what actually confirms PostgreSQL schema compatibility before
  serving.
- The frontend becomes usable once its production server is listening; it does not gate on database availability because it has no direct database role.

## 7. Environment variable reference

### 7.1 Backend

| Variable | Purpose | Required at runtime? | Notes |
|---|---|---|---|
| `APP_ENV` | Environment name used by cookie security and trusted-origin resolution | Recommended | `development`, `testing`, `staging`, `production` |
| `DEBUG` | Debug flag | Optional | Keep off in production |
| `DATA_DIR` | Base data directory | Optional | Default `data` relative to project root; in the container the app runs with a fixed layout, so this is usually left at default or overridden explicitly for mounts |
| `LOG_DIR` | Log directory | Optional | Default `data/logs` |
| `LOG_LEVEL` | Logging level | Optional | Default `INFO` |
| `ATTENDANCE_DATABASE_URL` | Application PostgreSQL DSN | Yes (for serving) | Used by G2 gate and by identity/employee repositories |
| `ATTENDANCE_TEST_DATABASE_URL` | Dedicated test PostgreSQL DSN | Yes (for serving) | Used only for the distinctness check; never for application connections |
| `ATTENDANCE_TIER2_OPT_IN` | Opt-in flag for Tier-2 verification harnesses | No | Not used by the serving path |
| `ATTENDANCE_TIER2_CLEANUP_DATABASE_URL` | Cleanup DSN for Tier-2 verification | No | Not used by the serving path |
| `API_HOST` | Bind address | Optional | Loopback (`localhost`, `127.0.0.0/8`, `::1`) unless the opt-in below is enabled; a non-loopback address otherwise fails startup (see §2.1) |
| `ATTENDANCE_ALLOW_NON_LOOPBACK_BIND` | Explicit opt-in permitting a non-loopback `API_HOST` | No | Off when unset. Strict boolean: `1`/`true`/`yes`/`on` enable it, `0`/`false`/`no`/`off` keep loopback-only, anything else is a `ConfigError`. The Compose backend sets `1` because a container must listen on its interface; it publishes no host port |
| `API_PORT` | Bind port | Optional in container | Default 8000; the Compose backend exposes 8000 internally only |
| `ATTENDANCE_TRUSTED_ORIGINS` | Exact `Origin` allowlist (comma-separated) for login/logout **and** the cookie-authenticated business mutations (CP6b-R2) | Recommended | Note the `ATTENDANCE_` prefix — a bare `TRUSTED_ORIGINS` is not read. staging/production default to empty, which fails closed; with no configured origin the login, logout and employee/attendance mutations are unavailable (an empty allowlist rejects every Origin) |
| — (no session secret) | The implementation uses opaque session tokens stored in `user_session`; there is no signed-cookie secret | — | Do not invent `SESSION_SECRET`; nothing reads it |

### 7.2 Frontend

| Variable | Purpose | Required at runtime? | Notes |
|---|---|---|---|
| `BACKEND_BASE_URL` | Internal URL of the backend service | Yes | Server-side only; no `NEXT_PUBLIC_` variant |
| `NODE_ENV` | Node environment | Recommended | `production` for the production image |

### 7.3 PostgreSQL (Compose)

| Variable | Purpose | Required? | Notes |
|---|---|---|---|
| `POSTGRES_USER` | PostgreSQL superuser name for the official image | Yes (for the image) | This is the image’s bootstrap user, not the application role |
| `POSTGRES_PASSWORD` | PostgreSQL superuser password for the official image | Yes (for the image) | Placeholder in `.env.example`; operator sets the real value |
| `POSTGRES_DB` | Database created by the official image | Optional | Helpful for initial bootstrap |
| Application-role credentials | Used by `ATTENDANCE_DATABASE_URL` | Yes (for the app) | Supplied via environment; not committed |

Important:

- The PostgreSQL superuser used by the official image is an orchestration/bootstrap concern. The application DSN should use a least-privilege role where possible.
- V002 role/script setup is documented in §9 and is operator-controlled.

## 8. Persistent volume design

The application has several distinct persistent concerns. They are kept separate on purpose.

### 8.1 Attendance journal

- Path in app: `data/attendance/events.jsonl` (and the `data/attendance/` directory).
- Compose volume: `attendance-data`.
- Mount: backend container writes here.
- Properties: append-only journal in normal operation; torn-tail is reported, not rewritten; corruption is fail-closed.
- Do **not** mount the whole source tree into this location. Mount only the data volume.

### 8.2 Audit journal and archive

- Active journal: `data/audit/audit.jsonl`.
- Manifest, archive, rotation state: under `data/audit/` as implemented by the audit subsystem.
- Compose volume: `audit-data`.
- Properties: append-only active journal, with operator-controlled rotation/archives. The container must not truncate or delete audit records; it only writes what the application writes.
- Backup: volume-level or file-level copies of the audit tree; see §10.

### 8.3 Face embeddings

- Path in app: `data/embeddings/`.
- Compose volume: `embedding-data`.
- Properties: per-employee `.npz` + JSON sidecar records; validated reads/writes; no silent overwrites.
- This is biometric data. Treat the volume as sensitive.

### 8.4 Models

- Path in app: `models/`.
- Compose volume: `models-data`, typically read-only at runtime.
- The application does not auto-download models. The operator supplies `yunet.onnx` and `sface.onnx` if the live/camera path is used.
- If not present, the container still starts; the live recognition path is the part that needs them.

### 8.5 Employee data, face samples, exports

- `data/employees/`, `data/face_samples/`, `data/exports/` exist in the app layout.
- If the deployment uses enrollment/import tooling, those paths must also be mounted.
- For the API-only production topology, the primary runtime writes are attendance and audit. Employee metadata itself lives in PostgreSQL after import.

### 8.6 Database

- Compose volume: `db-data`.
- PostgreSQL data directory is persistent.
- Do not rely on the container’s volume permissions as a substitute for backup strategy.

### 8.7 Permissions and mount discipline

- The backend container writes only to the data volumes it needs.
- The frontend container is read-only in its application behavior (it serves built assets and proxies).
- Volumes are not arbitrary host paths in the documented Compose file; they are named volumes for predictability.
- Do not mount the repository source tree as a production data volume.

## 9. PostgreSQL configuration and migration procedure

### 9.1 No automatic migrations

Containers do **not** run `tools/run_migrations.py apply` on startup.

The backend startup path (`run_server`) already includes the G2/G8 schema gate. If the schema is not compatible, the backend refuses to serve rather than migrating. This behavior is preserved in the container.

### 9.2 Operator-controlled migration procedure

1. Start the `db` service with a fresh or existing PostgreSQL volume.
2. Obtain the application DSN and test DSN for that database.
3. Run migrations from outside the serving container, using the existing tooling:
   - `tools/run_migrations.py status`
   - `tools/run_migrations.py apply`
4. Verify the migration ledger matches the shipped `migrations/*.sql` files.
5. Start the backend container.

This keeps migration and serving concerns separate.

### 9.3 V002 and identity schema

V002 creates:

- `app_user`
- `user_session`
- supporting indexes

It does **not** create attendance or embedding tables.

The application uses `app_user` and `user_session` only for identity, sessions, and RBAC.

### 9.4 Dedicated test database protections

The application already requires both:

- `ATTENDANCE_DATABASE_URL`
- `ATTENDANCE_TEST_DATABASE_URL`

and refuses to start if they are missing, malformed, or resolve to the same database.

The existing Tier-2 test database protections remain in place. The container does not weaken them.

### 9.5 Tier-2 concurrency verification

**BLOCKED.** The Tier-2 PostgreSQL concurrency verification requires owner-side setup and explicit opt-in:

- apply V002 to the dedicated test database,
- create `attendance_tier2_cleanup` and the required grants,
- supply `ATTENDANCE_TIER2_CLEANUP_DATABASE_URL`,
- run with `ATTENDANCE_TIER2_OPT_IN=1`.

This phase does not perform any of those steps and does not claim they have been performed.

## 10. Attendance and audit data backup considerations

### 10.1 Attendance journal

- Back up `data/attendance/` as a unit.
- Journal integrity: torn tail is reported on load; corruption elsewhere is a typed error.
- Recommended practice: copy the volume/file before any upgrade or migration that might touch the dataset, and before any operational restore attempt.

### 10.2 Audit journal and archive

- Back up `data/audit/` as a unit, including active journal, manifest, and any archived segments.
- Audit records are append-only in normal operation. Do not script automatic deletion or rotation as part of container lifecycle.
- The application does not claim cryptographic immutability or snapshot consistency; backup strategy must account for that.

### 10.3 Embeddings

- Back up `data/embeddings/`.
- This volume contains biometric-derived records. Restrict access accordingly.
- Re-enrollment is the documented recovery path for lost biometric records; deletion is irreversible.

### 10.4 Database

- Back up PostgreSQL according to your PostgreSQL backup practice.
- The application does not provide a database backup tool as part of this phase.

### 10.5 Restore considerations

- Restore attendance/audit/embedding volumes before starting the backend if you are recovering a previous state.
- Do not restore by overwriting running containers with arbitrary host directories.
- Restore a database from a known-good backup rather than replaying or editing journal files.

## 11. Health checks and logging

### 11.1 Health endpoint

- Backend: `GET /api/v1/health` returns `{ "status": "ok" }`.
- This endpoint is a liveness claim about the process, not a database readiness claim.
- Do not use it as the sole proof that PostgreSQL is available or that the journal is writable.
- Honest database reachability checks use an actual backend data route, not the health endpoint.

### 11.2 Liveness vs readiness

- Liveness: process is running.
- Readiness: process can serve requests, including database-dependent ones.
- The health endpoint covers liveness. Readiness for data paths requires the schema gate and a reachable database.

### 11.3 Logging

- Backend logs go to `data/logs/app.log` (rotating) and stderr.
- In the container, logs should be captured by the platform or forwarded.
- Log messages are sanitized by the application; credentials, DSNs, tokens, hashes, and biometric data are not written to logs by design.
- Do not configure logging in a way that re-introduces secrets into logs.
- CP6a-H adds two sanitized timing records for the authentication surface:
  - `auth request completed method=... route=<matched template> status=...
    outcome=<success|denied|throttled|error> duration_ms=...` — emitted only for
    `POST /api/v1/auth/login`, `POST /api/v1/auth/logout` and
    `GET /api/v1/auth/me`. The value is the matched route template, never the raw
    path, query string or headers.
  - `login stages outcome=... status=... total_ms=... stages=username_lookup=...
    password_verify=... [password_rehash=...] session_issue=... audit_append=...`
    — one line per login attempt, including attempts that fail before a session
    exists.
- Neither record contains a username, user ID, role, password, token, cookie,
  digest, DSN or request body. They exist so a future login test can attribute
  latency instead of guessing at it.
- The instrumentation has limitations: it measures backend-process request time
  only (not browser, proxy or PostgreSQL-internal time), it does not log SQL or
  SQL parameters, and it does not yet attribute the unexplained ~22 s login stall
  observed in CP6a-IR2 — that investigation is still open, and a live login test
  is still pending.
- Elapsed times use a monotonic clock. The wall-clock prefix on each log line can
  jump when the host suspends, so compare `duration_ms`/`total_ms` values rather
  than timestamps when analysing an incident across a suspend.

### 11.4 Shutdown

- The backend startup path is designed to release its guard on orderly shutdown.
- In a container, send the appropriate stop signal and allow graceful shutdown.
- The attendance journal uses per-record flush/fsync; the application does not claim full crash-proof journal semantics beyond what the code implements.
- Audit writer integrity and failure behavior are preserved as implemented.

## 12. Security considerations

### 12.1 Verified / preserved

- Non-root runtime where supported.
- No `.env`, secrets, or credentials in images.
- No `NEXT_PUBLIC_` exposure of `BACKEND_BASE_URL`.
- Same-origin BFF remains the only browser-visible API path.
- Backend is not published to the host in Compose (`expose` only).
- PostgreSQL publishes no host port and is attached only to `database-net`
  (`internal: true`); the frontend container has no interface on that network.
- The frontend container is attached only to `frontend-net`; the backend is the
  single container on both networks, and host port publishing is limited to the
  frontend's 3000.
- No CORS added by the containers; the app already avoids CORS in its design.
- Startup gates and cookie policy are unchanged.

### 12.2 Not verified by this phase

- TLS termination, reverse proxy hardening, firewall rules, cloud IAM, and production infrastructure security are not implemented or verified by this phase.
- If TLS is required, terminate it at a reverse proxy or load balancer in front of the frontend, and document the trusted-origin configuration accordingly.
- Public network exposure must be assessed against the current lack of authentication/audit UI and the documented limitations.

### 12.3 Review findings

- The Compose file should not publish PostgreSQL to the host unless explicitly needed.
- The backend command should not enable debug mode.
- The frontend image should not contain development artifacts or local caches.
- Secrets must be supplied at runtime and never baked into images or `.env.example` as real values.
- Volume mounts should be limited to the data paths each service needs.

## 13. Local deployment verification

### 13.1 What was run and passed

| Check | Command | Result |
|---|---|---|
| Compose static validation | `docker compose -f docker-compose.yml --env-file .env.example config` | exit 0, no warnings; resolves `API_HOST=0.0.0.0`, `ATTENDANCE_ALLOW_NON_LOOPBACK_BIND=1`, `expose: 8000`, only `frontend` publishing 3000, no backend/db host ports, `ATTENDANCE_TRUSTED_ORIGINS` wired |
| Network attachment | `docker compose ... config --format json` | `frontend` → `frontend-net` only; `backend` → `frontend-net` + `database-net`; `db` → `database-net` only; `database-net.internal=true` |
| Config/API bind suites | `.venv/Scripts/python.exe -m pytest -q tests/test_config.py tests/test_api.py` | **216 passed**, exit 0 (includes the 32 new B1 opt-in cases) |
| Python compile | `.venv/Scripts/python.exe -m compileall -q src tools tests` | exit 0 |
| Frontend production build | `cd frontend && npm run build` | exit 0; routes unchanged (`/`, `/login`, `/overview`, `/employees`, `/attendance`, `/system-status`, `/api/v1/backend/[...path]`, `/api/v1/auth/[action]`) |
| Frontend runtime-stage simulation | scratch dir (`package.json`, lockfile, `next.config.ts`, built `.next`, `public`) → `npm ci --omit=dev` → `npm run start -- -p 3123` | exit 0; Next.js 16.4.6 ready in 871 ms, `next.config.ts` loaded, `GET /` → 307 redirect. Host Node simulation, **not** a container run |
| Whitespace | `git diff --check` | exit 0 |

### 13.2 What was not verified

- **Docker image builds and container runtime.** The Docker daemon was not
  reachable here (`docker version` failed to connect), so
  `docker build -f backend/Dockerfile .`, `docker build -f frontend/Dockerfile .`
  and `docker compose up` were **not run**. Only the Compose CLI was available.
- Live database connectivity, migration execution, role creation or grants.
- Live browser login/dashboard flow against containers.
- Camera, attendance and biometric paths.
- Any public deployment.

### 13.3 Live deployment validation (after the offline review)

The environment was later brought up with a reachable Docker daemon in the CP6b
activation checkpoints, and the topology was exercised end to end. Evidence lives
in the untracked checkpoint reports under `tmp/cp6b-activation/` (principally
`CP6-Authenticated-Lifecycle-Resume-report.md` §22–§24).

| Check | Evidence | Result |
|---|---|---|
| Container runtime | `docker ps` / `docker inspect`: three containers, same image IDs, all `healthy`, `restarts=0`, start times unchanged | PASS |
| Deployment topology | database and backend publish no host ports; `database-net` is `internal: true`; backend is the only dual-homed container; frontend not attached to `database-net` | PASS |
| Database readiness | PostgreSQL 16.16, schema ledger versions 1–2, reads and writes served | PASS |
| Frontend / BFF | `/` → `307` to `/overview`; `/login` → `200 text/html`; `/api/v1/backend/api/v1/health` → `200 {"status":"ok"}`; unlisted and traversal paths → `404 PROXY_ROUTE_NOT_ALLOWED` | PASS |
| Anonymous denial | `GET /employees`, `GET /attendance`, `GET /auth/me` → `401 AUTHENTICATION_REQUIRED`; forged-`Origin` mutation without a credential → `401` | PASS |
| Authentication | interactive Admin login `200`, four-field identity payload, `HttpOnly`/`Secure`/`SameSite` cookie | PASS |
| Employee lifecycle | individual read `200`; collection `200` `{employees, count, limit, next_after}`; rename `200` (ID and timestamp preserved); deactivate `200` `is_active=false` with the row retained; cross-reads agree | PASS |
| Employee persistence | individual and collection re-reads after both mutations agree; audit pairs durable | PASS |
| Attendance read | `200` `{count:0, events:[], incomplete_trailing_record:false}` | PASS for the read; lifecycle **UNTESTED** (no check-in route) |
| Logout | `204`; session `revoked_at` recorded; `auth.logout` audited | PASS; replay not verified (F2) |
| Audit integrity | five read-only verifications, 19 → 25 records, sequence `1..25`, hash chain PASS, exactly one intent+result pair per mutation | PASS |
| Storage | attendance, embedding and model volumes mounted and **empty**; audit volume holds one active journal segment | PASS (emptiness only) |
| Runtime stability | container IDs, image IDs and start times unchanged; zero restarts throughout | PASS |
| Offline suite at HEAD `d88658b` | `.venv` pytest: **4,141 passed, 1 failed, 43 skipped**, exit 1 | **FAIL** — one environment-coupled test, F3 |

## 14. Known limitations

### B1 — resolved by explicit opt-in (accepted 2026-11-27)

The loopback-only rule is unchanged by default. Containerized deployment uses
`ATTENDANCE_ALLOW_NON_LOOPBACK_BIND=1`, set explicitly in the Compose `backend`
service together with `API_HOST=0.0.0.0`.

Security implications, stated plainly:

- With the opt-in enabled, `API_HOST=0.0.0.0` binds every interface inside the
  container's network namespace. If a deployment also published port 8000 to the
  host, the API would become reachable from the host network. The Compose file
  does not publish it; keep it that way.
- The opt-in authorizes a bind address, **not** public exposure. It adds no TLS,
  authentication, CORS or reverse proxy and changes no existing security control.
- Enabling it for a bare-metal run binds the API to a real interface. Do that only
  behind a reverse proxy with TLS and deliberate review; the standalone default
  stays loopback-only.
- To disable it: unset the variable (or set `0`/`false`/`no`/`off`) **and** return
  `API_HOST` to a loopback value; otherwise the backend refuses to start. That
  fail-closed behaviour is intentional.

Residual risk (original review): no Docker build or container start had been
executed at review time, so the container path was reviewed but unrun (§13.2). That
gap was closed by the live validation in §13.3, and the owner accepted Phase 6 with
findings on 2026-11-27.

### Other limitations

- Real-PostgreSQL Tier-2 concurrency verification remains **BLOCKED**, unchanged
  by this phase.
- No user-management UI and no audit dashboard; the proxy allowlist stays frozen.
- Docker image builds and container runtime were not available: only the Compose
  CLI was present, so `docker compose config` ran (exit 0) while `docker build`,
  `docker compose up` and the image health checks did not.
- No live database connectivity, migration execution, camera, biometric, browser
  or public deployment verification was performed.
- The Windows single-process guard is platform-specific; the Linux container
  relies on the rest of the startup gate plus deployment discipline.
- Audit immutability is filesystem/permission-based, not cryptographic.
- Backup and restore procedures are described, not exercised.
- TLS and reverse-proxy hardening remain prerequisites, not deliverables here.

## 15. Production deployment prerequisites

Before exposing this application publicly:

1. Terminate TLS at a reverse proxy or load balancer in front of the frontend.
2. Configure `ATTENDANCE_TRUSTED_ORIGINS` to the exact production dashboard origin(s).
3. Set `APP_ENV` appropriately and ensure `SESSION_COOKIE` secure behavior matches the environment.
4. Use a least-privilege PostgreSQL role for the application DSN.
5. Supply database credentials only through the deployment secret mechanism, never in source control or images.
6. Mount only the necessary persistent volumes.
7. Plan backup/restore for attendance, audit, embeddings, and database.
8. Decide on the public entry point: frontend only in this topology; backend stays internal.
9. Complete the Tier-2 verification setup if the team wants database concurrency evidence, with explicit owner authorization.

## 16. Rollback and recovery considerations

- Roll back the frontend or backend by redeploying the previous image and the previous Compose configuration.
- For data, restore from backup rather than editing volumes in place.
- Keep audit data under backup/retention discipline; do not rely on container recreation as a backup strategy.
- If a deployment starts serving with the wrong schema or dataset, stop it and restore the known-good volume/database state before restarting.
- Journal compatibility warnings from earlier phases still apply: an older release may not read a newer journal format.

## 17. Phase 6 acceptance status

**Phase 6 — Docker/Deployment: COMPLETE — ACCEPTED WITH FINDINGS (2026-11-27).**
The decision is recorded in `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md`.

**Phase 7 — Advanced Liveness + Optimization: UNLOCKED — NOT STARTED.**
Current position: post-Phase-6 / pre-Phase-7. The application is **not** complete
and **not** production-ready.

### 17.1 Acceptance summary

| Area | Status |
|---|---|
| Docker deployment architecture | PASS |
| Docker container runtime | PASS |
| Backend/frontend/database integration | PASS |
| Backend OpenCV runtime dependency repair | PASS |
| Frontend BFF integration | PASS |
| Authentication | PASS |
| Session lifecycle | PASS WITH FINDINGS |
| Employee lifecycle | PASS |
| Employee persistence | PASS |
| Audit integrity | PASS |
| Origin protection | PASS WITH RUNTIME LIMITATIONS |
| Database integrity | PASS |
| Attendance API integration (read-only endpoint) | PASS |
| Attendance check-in/checkout lifecycle | UNTESTED |
| Biometric recognition | UNVERIFIED |
| Role-specific RBAC runtime | UNTESTED |
| Automated tests | PASS WITH FINDINGS |
| Data integrity | PASS |
| Runtime stability | PASS |

### 17.2 Accepted findings (preserved, not resolved by acceptance)

- **F1 — residual sessions.** One live session (`ee1a3532…`, absolute expiry
  `2026-11-28 02:44:54Z`) and one expired-but-unrevoked session (`b8ee3b04…`)
  remain from earlier checkpoints. Their credentials are unrecoverable and direct
  database session manipulation was not authorized.
- **F2 — logout replay not verified.** Logout returned `204` and revocation was
  confirmed from `revoked_at` plus the audit record, but the probe's teardown
  expected a JSON body on `204` and stopped before the replay request. The probe
  was not re-run, because that would repeat the employee mutations.
- **F3 — one failing automated test.** At HEAD `d88658b`: **4,141 passed, 1 failed,
  43 skipped**, exit 1. The failure is
  `tests/test_provision_negative_schema_cases.py::test_cli_refuses_a_wrong_target_before_connecting`,
  which expects `target_database_mismatch` and receives `target_forbidden_database`
  because the workspace `.env` names the application database. The guard still
  fails closed with the expected usage exit code. **The suite is not fully
  passing** and is not described as such anywhere in this repository.
- **F4 — attendance lifecycle UNTESTED.** No check-in route exists, so no
  legitimate open attendance event can exist and the checkout path was not
  attempted; fabricating events was prohibited.
- **F5 — biometric recognition UNVERIFIED.** Attendance, embedding and model
  storage were all empty during validation, so the recognition pipeline cannot be
  validated in this deployment.
- **F6 — non-Admin runtime RBAC UNTESTED.** Only an Admin identity exists. HR
  Manager, Operator and Auditor runtime behaviour is unverified; source review and
  the offline suite are the only evidence for them.
- **F7 — authenticated forged-Origin not re-tested.** The origin guard and
  forged-`Origin` probes were verified in **earlier** checkpoints; the
  authenticated forged-`Origin` case was not repeated in the final lifecycle
  checkpoint. Recorded as prior evidence, not as a fresh test.

### 17.3 Out of Phase 6 scope

Production readiness, TLS/reverse-proxy hardening, secret management, backup
restore drills, attendance lifecycle verification, biometric accuracy evaluation,
non-Admin role verification, load/performance measurement, and real-PostgreSQL
Tier-2 concurrency verification (still **BLOCKED** from Phase 5).

### 17.4 Phase 7 starting position

Phase 7 is the next planned phase and is unlocked. No Phase 7 scope, architecture,
acceptance criteria or implementation plan is defined by this document; those will
be established in a separate Phase 7 preflight and planning checkpoint:

```text
Phase 7 Preflight → Architecture/Scope Review → Implementation Plan
→ Explicit Authorization → Implementation
```

Do not begin Phase 7 without that authorization. This section records acceptance
status only.

---

**Implementation files created in this phase:**

- `backend/Dockerfile`
- `backend/docker-entrypoint.sh`
- `frontend/Dockerfile`
- `docker-compose.yml`
- `.dockerignore`
- `.env.example` (placeholder-only refresh)
- `docs/PHASE6_DOCKER_DEPLOYMENT.md`
- `docs/P6_DEPLOYMENT_ACCEPTANCE_EVIDENCE.md`
- `docs/PHASE5_IMPLEMENTATION_PLAN.md` (Phase 6 status line added)

**Do not treat any of the above as owner acceptance.** Owner acceptance is a
separate decision and is recorded in `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md`:
Phase 6 was **accepted with findings on 2026-11-27**, and Phase 7 is
**unlocked but not started**.
