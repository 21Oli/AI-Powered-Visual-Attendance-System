# Configuration Reference and Known Limitations

**Checkpoint:** P8.4.5 — Configuration Reference and Known Limitations
**Status:** EXECUTION COMPLETE — PENDING OWNER ACCEPTANCE
**Register date:** 2026-12-07
**Scope:** documentation only. No application code, test, configuration file, dependency,
database, camera or biometric data was created or modified while writing this document.

Evidence labels:

| Label | Meaning |
|---|---|
| `SOURCE-VERIFIED` | Read from the implementation in this repository (`src/`, `frontend/src/`, `tools/`, `migrations/`). |
| `TEST-VERIFIED` | Established by an existing automated test. |
| `P8.3 EXECUTED` | Executed during P8.3 against synthetic fixtures ([docs/P8_3_CLEAN_DEPLOYMENT_AND_RECOVERY_REPORT.md](P8_3_CLEAN_DEPLOYMENT_AND_RECOVERY_REPORT.md)). |
| `PHASE 6 EXECUTED` | Executed against the live Compose topology during the Phase 6 checkpoints. |
| `NOT VERIFIED` | No execution evidence exists. |
| `INCONCLUSIVE` | Evidence exists but does not support a conclusion. |
| `OPEN FINDING` | A recorded, unresolved finding. |

The system is **not production-ready**. Nothing in this document is a production
acceptance.

---

## 1. Purpose and configuration principles

### 1.1 Purpose

This is the authoritative reference for configuring the application and for
understanding which behaviours are validated, which are not, and which findings remain
open. It complements, and does not replace, the procedures in
[docs/OPERATIONS_RUNBOOK.md](OPERATIONS_RUNBOOK.md).

### 1.2 Components that consume configuration

| Component | Reads configuration from | Evidence |
|---|---|---|
| Backend API (`src/api.py`, `tools/run_api.py`) | process environment, plus `.env` through `load_settings()` | `SOURCE-VERIFIED` |
| Vision/attendance pipeline (`src/*`) | the same `AppSettings` object | `SOURCE-VERIFIED` |
| Frontend (Next.js) | its own server-side environment (`frontend/.env.local`) | `SOURCE-VERIFIED` |
| Migration tool (`tools/run_migrations.py`) | `ATTENDANCE_DATABASE_URL`, `ATTENDANCE_TEST_DATABASE_URL` | `SOURCE-VERIFIED` |
| Audit tools (`tools/audit_rotate.py`, `tools/audit_verify.py`) | `--audit-dir` / `--journal`, else `<PROJECT_ROOT>/data/audit` | `SOURCE-VERIFIED` |
| Docker Compose | `.env` variables referenced by `docker-compose.yml` | `SOURCE-VERIFIED` |

### 1.3 How environment variables and `.env` are loaded

- The backend calls `load_settings()` (`src/config.py`), which first calls
  `load_dotenv(override=False)`: **real environment variables always win over `.env`**.
  `SOURCE-VERIFIED`
- `python-dotenv` locates `.env` by walking up from the **current working directory**,
  so a backend command must be run from the repository root (or with the values exported
  directly). `SOURCE-VERIFIED` (`load_dotenv(override=False)` with no path argument)
- `src/config.py` builds `SETTINGS = load_settings()` **at import time**. An invalid
  configuration therefore raises while the module imports, before any request or
  connection. `SOURCE-VERIFIED`
- `DATA_DIR` and `LOG_DIR` and the DSNs are read once, at that moment; changing `.env`
  requires a restart. `SOURCE-VERIFIED`

### 1.4 Backend-only vs. frontend-only configuration

- Backend-only: `APP_ENV`, `DEBUG`, `DATA_DIR`, `LOG_DIR`, `LOG_LEVEL`, `API_HOST`,
  `API_PORT`, `ATTENDANCE_*` (except the frontend's own variables), session/cookie
  policy, trusted origins. `SOURCE-VERIFIED`
- Frontend-only: `BACKEND_BASE_URL`, `DASHBOARD_DATA_MODE`, `NODE_ENV`. There is **no**
  `NEXT_PUBLIC_` variant of any of them, and the browser never receives
  `BACKEND_BASE_URL`. `SOURCE-VERIFIED`
- Compose-only: `FRONTEND_PORT`, `BACKEND_PORT`, `BACKEND_HOST`, `POSTGRES_USER`,
  `POSTGRES_PASSWORD`, `POSTGRES_DB` are read by `docker-compose.yml`, not by
  application code. `SOURCE-VERIFIED`

### 1.5 How invalid values are handled

Configuration fails **closed and loudly**: invalid values raise `ConfigError`
(a `ValueError`) when settings are constructed, so the process does not start. There is
no "ignore the bad value and use a default" path for `APP_ENV`, `DEBUG`, `API_HOST`,
`API_PORT`, `ATTENDANCE_ALLOW_NON_LOOPBACK_BIND`, `DATA_DIR`/`LOG_DIR` shape, DSN
argument types, or the trusted-origin list. `SOURCE-VERIFIED`

Two deliberate exceptions, both outside `src/config.py`:

- `LOG_LEVEL` resolves through `logging.getLevelName`; an unrecognized level silently
  falls back to `INFO` (`src/logging_setup.py`). `SOURCE-VERIFIED`
- `ATTENDANCE_DATABASE_URL` / `ATTENDANCE_TEST_DATABASE_URL` syntax is **not** validated
  at configuration time; the value is passed through and parsed by psycopg at first use
  (`src/db.py`). A malformed DSN therefore surfaces as a database error, not a
  configuration error. `SOURCE-VERIFIED`

### 1.6 Development vs. testing vs. deployment

`APP_ENV` selects environment-specific defaults; it does not disable any check:

| Setting | development | testing | staging | production |
|---|---|---|---|---|
| Trusted origins default | `http://localhost:3000` | empty (tests inject one) | empty (fail closed) | empty (fail closed) |
| `Secure` session cookie | off | off | on | on |
| `ATTENDANCE_ALLOW_NON_LOOPBACK_BIND` | off | off | off | off (Compose sets it per-container only) |

`SOURCE-VERIFIED` `TRUSTED_ORIGINS`, `SECURE_COOKIE_ENVIRONMENTS`.

---

## 2. Complete environment-variable reference

### 2.1 Backend runtime variables

| Variable | Component | Purpose | Required? | Default | Accepted values | Validation | Failure behaviour | Security notes |
|---|---|---|---|---|---|---|---|---|
| `APP_ENV` | Backend | Selects environment defaults | Optional | `development` | `development`, `testing`, `staging`, `production` (case-insensitive, trimmed) | Must be one of the four | `ConfigError` at load → import fails | Drives cookie `Secure` and trusted-origin defaults |
| `DEBUG` | Backend | Debug flag | Optional | `false` | Strict booleans: `1/true/yes/on`, `0/false/no/off` | `_strict_bool` | `ConfigError` | Must not be enabled in a shared deployment |
| `DATA_DIR` | Backend | Root for attendance, audit, employees, embeddings, exports, logs default | Optional | `data` | Any path | Relative paths are anchored to `PROJECT_ROOT` | Filesystem error at first use, not at load | Contains attendance and biometric data — restrict access |
| `LOG_DIR` | Backend | Rotating log directory | Optional | `data/logs` | Any path | `src/config.py` anchors relative paths; `src/logging_setup.py` does **not** (see §7.1) | Directory is created on first logger use | Logs must not contain credentials; the tools are sanitized |
| `LOG_LEVEL` | Backend | Log verbosity | Optional | `INFO` | Any `logging` level name (upper-cased) | Unrecognized values fall back to `INFO` silently | Never fails | Lower levels may log more request context |
| `API_HOST` | Backend | API bind address | Optional | `127.0.0.1` | `localhost`, any `127.0.0.0/8`, `::1`; other IPs only with the opt-in | `ipaddress` parse + loopback rule | `ConfigError` (bare hostnames always refused) | Non-loopback binds are a deliberate, reviewed decision |
| `API_PORT` | Backend | API bind port | Optional | `8000` | ASCII digits, `1`–`65535` | `isascii() and isdigit()` + range | `ConfigError` | — |
| `ATTENDANCE_ALLOW_NON_LOOPBACK_BIND` | Backend | Opt-in allowing a non-loopback `API_HOST` | Optional | `false` | Strict booleans | `_strict_bool`; any other value raises | `ConfigError` | Intended for container networking only; not a public-exposure switch |
| `ATTENDANCE_TRUSTED_ORIGINS` | Backend | Exact `Origin` allowlist | Optional | Per environment (§1.6) | Comma-separated exact origins, e.g. `https://dash.example.com` | Each entry canonicalised; wildcards, paths, malformed or duplicate entries raise | `ConfigError` at load | Never a wildcard; an empty list fails closed |
| `ATTENDANCE_DATABASE_URL` | Backend / migration tool | Application PostgreSQL DSN | Conditionally (serving + `apply`) | `NOT ESTABLISHED` (unset) | libpq/psycopg connection string | Trimmed; blank means unset; syntax checked at first use | `503`/tool exit 2 or 4 depending on command | Secret: contains credentials; never commit or log |
| `ATTENDANCE_TEST_DATABASE_URL` | Backend / tools | Dedicated disposable test DSN | Conditionally (serving requires both DSNs) | `NOT ESTABLISHED` (unset) | Same | Same; also compared for identity with the application DSN | Startup refused if missing, malformed, ambiguous or identical | Secret; must never point at a shared database |

`SOURCE-VERIFIED` `src/config.py`, `src/db.py`, `src/startup_schema.py`,
`tools/run_migrations.py`.

### 2.2 Test-only and developer-tool variables

| Variable | Component | Purpose | Required? | Default | Accepted values | Validation | Failure behaviour |
|---|---|---|---|---|---|---|---|
| `ATTENDANCE_TIER2_OPT_IN` | Tests only | Enables the Tier-2 PostgreSQL harnesses | Optional | unset (skipped) | Only the exact string `1` | Exact comparison; additionally the guard verifies the marker row and DSN distinctness | Suites skip with a stated reason |
| `ATTENDANCE_TIER2_CLEANUP_DATABASE_URL` | Tests only (`tests/test_tier2_user_concurrency.py`) | Separate DSN used by that suite's synthetic teardown | Optional | `NOT ESTABLISHED` | Connection string | Guarded by the same test-database safeguards | Suite skips/refuses; never a runtime variable |
| `ATTENDANCE_NEGATIVE_SCHEMA_DSN` | Developer tool (`tools/provision_negative_schema_cases.py`) | Target for intentional negative-schema scenarios | Optional | `NOT ESTABLISHED` | Connection string | Tool additionally requires its explicit `--allow-live` opt-in | Tool refuses; not read by the application |

`SOURCE-VERIFIED` `.env.example`, `tests/test_tier2_user_concurrency.py`,
`tools/provision_negative_schema_cases.py`.

### 2.3 Docker Compose variables (read by Compose, not by app code)

| Variable | Purpose | Default in `docker-compose.yml` |
|---|---|---|
| `FRONTEND_PORT` | Published host port for the frontend | `3000` |
| `BACKEND_PORT` | Backend's internal port; also composed into `BACKEND_BASE_URL` | `8000` |
| `BACKEND_HOST` | Host component of `BACKEND_BASE_URL` inside the network | `backend` |
| `POSTGRES_USER` | Official image bootstrap superuser | `attendance_admin` |
| `POSTGRES_PASSWORD` | Password for that bootstrap superuser | **none** — the file writes `${POSTGRES_PASSWORD}` with no `:-` fallback, so Compose substitutes an empty string (with a warning) when the variable is unset; the official image then refuses to initialise. A value is effectively mandatory, but it is not enforced by Compose interpolation. |
| `POSTGRES_DB` | Database created on first initialisation | `attendance` |

Compose also injects `APP_ENV`, `DEBUG`, `DATA_DIR`, `LOG_DIR`, `LOG_LEVEL`, `API_HOST`
(`0.0.0.0`), `ATTENDANCE_ALLOW_NON_LOOPBACK_BIND` (`1`), `API_PORT`,
`ATTENDANCE_DATABASE_URL`, `ATTENDANCE_TEST_DATABASE_URL`,
`ATTENDANCE_TRUSTED_ORIGINS`, and `NODE_ENV` (`production`) into the containers.
`SOURCE-VERIFIED` `docker-compose.yml`.

### 2.4 Frontend variables

| Variable | Component | Purpose | Required? | Default | Accepted values | Validation | Failure behaviour | Security notes |
|---|---|---|---|---|---|---|---|---|
| `BACKEND_BASE_URL` | Frontend server only | Absolute origin of the backend used by the Route Handlers | Required for data | `NOT ESTABLISHED` | Absolute `http(s)` **origin** only; credentials, query, fragment and path are refused | Validated in `frontend/src/lib/server/proxy.ts` | Sanitized `503 BACKEND_NOT_CONFIGURED` / `BACKEND_CONFIGURATION_INVALID` | Server-only; never exposed with `NEXT_PUBLIC_` |
| `DASHBOARD_DATA_MODE` | Frontend server only | `fixtures` enables synthetic dashboard data | Optional | unset (real data) | `fixtures` (case/whitespace tolerant) | Ignored unless `NODE_ENV === "development"` | Real data path; no failure | Never a production toggle; production builds ignore it |
| `NODE_ENV` | Frontend | Framework environment | Set by Next.js | `development` (dev) / `production` (build/start) | Framework-defined | — | — | Fixture mode requires `development` |

`SOURCE-VERIFIED` `frontend/src/lib/server/handler.ts`,
`frontend/src/lib/api/data-source.ts`, `frontend/src/lib/fixtures/overview-fixtures.ts`.

### 2.5 Constants that look like configuration but are not

These are fixed in source and cannot be overridden by environment:
`SESSION_COOKIE` (name `va_session`, path `/api/v1`, `HttpOnly`, `SameSite=Lax`,
`Max-Age` 43,200 s, no `Domain`), `SESSION_POLICY` (8 h idle, 12 h absolute, 256-bit
token), `SECURE_COOKIE_ENVIRONMENTS` (`staging`, `production`), `TRUSTED_ORIGINS`
defaults, `LoginThrottleConfig` (5 failed attempts / 15-minute window),
`PASSWORD_HASHING` (minimum password length 8), the attendance journal schema version
(`1`) and the audit layout names (`audit.jsonl`, `manifest.jsonl`, `archive/`,
`.rotation.lock`). `SOURCE-VERIFIED`

---

## 3. Backend configuration

- **Host and port.** `API_HOST`/`API_PORT` are validated and then used verbatim by
  `tools/run_api.py`. `--print-bind` prints `bind: <host>:<port>` without connecting to
  anything. `SOURCE-VERIFIED`
- **Loopback default.** The standalone API is loopback-only. `localhost`, `127.0.0.0/8`
  and `::1` are accepted; any other IP requires
  `ATTENDANCE_ALLOW_NON_LOOPBACK_BIND=true`. Bare hostnames (e.g. `myhost`) are always
  refused because the API binds to an address, never a name. `SOURCE-VERIFIED`
- **Non-loopback restrictions.** The opt-in exists so a container can listen on its
  interface. It does not authorize public exposure; the Compose backend publishes no
  host port. `SOURCE-VERIFIED`
- **Data directory resolution.** `DATA_DIR` is resolved once; a relative value is
  anchored to `PROJECT_ROOT`, never to the current directory. Derived paths are
  `<DATA_DIR>/employees`, `/face_samples`, `/embeddings`, `/attendance`, `/exports`;
  `models/` and `reports/` are always under `PROJECT_ROOT`. `SOURCE-VERIFIED`
- **Attendance storage.** `<DATA_DIR>/attendance/events.jsonl`, append-only JSON Lines,
  schema version 1, five fixed keys. `SOURCE-VERIFIED`
- **Audit storage.** `<DATA_DIR>/audit/` with `audit.jsonl`, `manifest.jsonl`,
  `archive/audit-<first>-<last>.jsonl` and `.rotation.lock`. The CLI defaults to
  `<PROJECT_ROOT>/data/audit`; if `DATA_DIR` differs, pass `--audit-dir`/`--journal`.
  `SOURCE-VERIFIED`
- **Startup validation.** `run_api.py` loads settings, then performs a read-only schema
  gate (both DSNs, ledger match, physical schema) before binding. Exit `2` configuration,
  `3` single-instance guard, `4` schema refusal. `SOURCE-VERIFIED`; the full serving path
  beyond the gate is `TASK03-EXECUTED` on a disposable, loopback-only PostgreSQL instance
  (health `200`, protected `401`, single-instance guard, graceful shutdown, restart); the
  finding **F-P83-02 remains OPEN** pending owner acceptance (P8.6 Task 03).
- **Single-instance behaviour.** A Windows byte-range lock at
  `<DATA_DIR>/api_guard.lock` refuses a second API process. POSIX behaviour is
  `NOT VERIFIED` (typed failure, no fallback). `SOURCE-VERIFIED`
- **Fail-closed errors.** Invalid configuration raises before serving; the diagnostics
  name the offending fields, never their values. `SOURCE-VERIFIED`

---

## 4. Database configuration

| DSN | Consumers | Notes |
|---|---|---|
| `ATTENDANCE_DATABASE_URL` | `tools/run_migrations.py` (`status`, `apply`), `tools/run_api.py` startup gate, API repositories at request time | The only connection target; no default and no fallback `SOURCE-VERIFIED` |
| `ATTENDANCE_TEST_DATABASE_URL` | `tools/run_migrations.py` (identity comparison only), startup gate (comparison only), Tier-2 test harnesses | Required to be present and **different** for serving; never opened by the application `SOURCE-VERIFIED` |
| `ATTENDANCE_TIER2_CLEANUP_DATABASE_URL` | `tests/test_tier2_user_concurrency.py` only | Test-only teardown target; not read by application code `SOURCE-VERIFIED` |

- **Collision safeguards.** `run_migrations.py` refuses a target whose normalized
  identity equals the test DSN, and refuses when a configured test DSN cannot be parsed
  or its identity cannot be established. There is no override flag. The startup gate
  refuses missing, blank, malformed, ambiguous or identical DSNs. `SOURCE-VERIFIED`
- **Startup and migration requirement.** The API never applies migrations; it refuses to
  serve when the ledger does not exactly match `migrations/*.sql` or the physical schema
  is incompatible. Apply with `python tools/run_migrations.py apply`. `SOURCE-VERIFIED`
- **Failure handling.** Migration failures are classified by exit code `2`–`6`
  (configuration, contention, unavailable, migration failure, unconfirmed outcome).
  Database errors at request time surface as sanitized `503` responses. `SOURCE-VERIFIED`
- **What has been tested.** Migration *execution* against a real application database is
  `NOT VERIFIED` in this project's history; the Tier-2 suites are `BLOCKED`/skipped
  without an owner-provisioned database. Config and DSN-refusal behaviour is
  `P8.3 EXECUTED` (17/17 cases). `NOT VERIFIED` for connectivity claims.
  P8.6 Task 03 additionally executed both shipped migrations (V001, V002) against a
  disposable PostgreSQL instance and validated serving startup, health, protected `401`,
  single-instance guard, graceful shutdown and restart (`TASK03-EXECUTED`).
- **No DSN is included here.** Any example uses `<...>` placeholders only.

A configured DSN does **not** mean a connection, a migration or a schema has been
validated.

---

## 5. Frontend configuration

- **`BACKEND_BASE_URL`** is read only by the server-side Route Handlers. It must be an
  absolute `http(s)` origin; credentials, query, fragment and path are refused. An
  invalid or missing value yields a sanitized `503` rather than a guessed destination.
  `SOURCE-VERIFIED`
- **`DASHBOARD_DATA_MODE=fixtures`** selects synthetic data, but only when
  `NODE_ENV === "development"`; a production build ignores the variable entirely.
  `SOURCE-VERIFIED`
- **Server-side vs client-side.** `frontend/src` contains no `NEXT_PUBLIC_*` reference;
  the backend origin and the session token never reach the browser.
  `SOURCE-VERIFIED`
- **BFF allowlist.** Exactly twelve method/path rules are proxied (`ROUTE_RULES` in
  `frontend/src/lib/server/proxy.ts`): `GET /api/v1/health`; the three authentication
  routes `POST /api/v1/auth/login`, `GET /api/v1/auth/me` and `POST /api/v1/auth/logout`;
  the five employee routes `POST /api/v1/employees`, `GET /api/v1/employees`,
  `GET /api/v1/employees/{id}`, `PATCH /api/v1/employees/{id}` and
  `POST /api/v1/employees/{id}/deactivate`; and the three attendance routes
  `GET /api/v1/attendance`, `POST /api/v1/attendance/{id}/check-in` and
  `POST /api/v1/attendance/{id}/checkout`. That is **eight business endpoints plus the
  one health route and the three authentication routes**.
  Seven of them forward the browser's `Origin` unchanged (login, logout,
  `POST /employees`, `PATCH /employees/{id}`,
  `POST /employees/{id}/deactivate`, `POST /attendance/{id}/check-in` and
  `POST /attendance/{id}/checkout`).
  `SOURCE-VERIFIED` `frontend/tests/proxy.test.ts`
- **`GET /api/v1/health` is proxied.** It is the only rule that is neither business nor
  authentication, is reachable without a session, and forwards neither the `va_session`
  cookie nor `Origin`. The dashboard's system-status screen depends on this rule: the
  browser cannot learn the backend origin, so `fetchHealth` reaches the probe through
  `/api/v1/backend/api/v1/health`. `SOURCE-VERIFIED`
- **Not proxied.** The four user-administration routes — `GET /api/v1/users`,
  `POST /api/v1/users`, `PATCH /api/v1/users/{id}/role`,
  `POST /api/v1/users/{id}/deactivate`. **The allowlist restricts the dashboard's own
  server; it does not prevent a browser or any other client from calling the backend
  origin directly.** `SOURCE-VERIFIED`
- **Why no `NEXT_PUBLIC_` backend URL.** Anything prefixed `NEXT_PUBLIC_` is embedded in
  the browser bundle, which would disclose the internal backend address and invite
  direct cross-origin calls. `SOURCE-VERIFIED`
- **Missing/invalid configuration.** The dashboard shows a real unavailable state (never
  fixture data) with the sanitized `503` code; it does not fall back to a default origin.
  `SOURCE-VERIFIED`

---

## 6. Security-sensitive configuration

### 6.1 Trusted origins

`ATTENDANCE_TRUSTED_ORIGINS` is an exact allowlist. Login and logout require exactly one
`Origin` header that canonicalises to a member; the eight cookie-authenticated business
mutations (employee mutations, attendance check-in/check-out and the three
user-administration mutations)
require it whenever the request carries the session cookie. Missing,
duplicated, `null`, malformed or untrusted origins answer `403 ORIGIN_NOT_ALLOWED`.
There is no `Referer` fallback, no `Host`/`X-Forwarded-*` inference, no wildcard and no
disable switch. An empty list rejects everything (fail closed). `SOURCE-VERIFIED`

### 6.2 CSRF status of the user-administration routes (preserved from P8.4.2)

The three state-changing user-administration routes (`POST /users`,
`PATCH /users/{user_id}/role`, `POST /users/{user_id}/deactivate`) apply the same
trusted-Origin guard as the other cookie-authenticated mutations: with the session cookie
present, exactly one `Origin` header must canonicalise to an exact member of
`ATTENDANCE_TRUSTED_ORIGINS` or the request is refused `403 ORIGIN_NOT_ALLOWED` before any
service work (P8.6 Task 01). `GET /users` is read-only and carries no guard.
`SOURCE-VERIFIED`; `TEST-VERIFIED` (`tests/test_api_user.py`).

Retained limitations: `SameSite=Lax` is still evaluated per site (scheme plus registrable
domain), not per origin or port, so it is not comprehensive CSRF protection on its own;
there is still no CSRF token, double-submit cookie or equivalent control anywhere in the
API, and a request that presents no `Origin` at all is decided by authentication alone;
and the dashboard BFF does not proxy these routes, so the guard protects direct callers
of the backend origin rather than a current dashboard flow.

### 6.3 Session cookie and session policy

| Property | Value | Source |
|---|---|---|
| Name / path | `va_session` / `/api/v1` | `SESSION_COOKIE` |
| `HttpOnly` | always on (a `False` value is refused) | `SESSION_COOKIE` |
| `SameSite` | exactly `Lax` (`Strict`/`None` refused) | `SESSION_COOKIE` |
| `Max-Age` | 43,200 s, equal to the absolute session cap | `SESSION_COOKIE` |
| `Domain` | unset (host-only); any value refused | `SESSION_COOKIE` |
| `Secure` | on in `staging`/`production`, off in `development`/`testing` | `SECURE_COOKIE_ENVIRONMENTS` |
| Server-side lifetime | 8 h idle, 12 h absolute, non-extendable | `SESSION_POLICY` |

`SOURCE-VERIFIED`; cookie attributes are `TEST-VERIFIED` by `tests/test_api_cookies.py`.

### 6.4 Authentication and RBAC

- Four roles with fixed permission sets in `src/authz.py`; unknown roles and inactive
  users grant nothing; permissions are never accepted from the client.
  `SOURCE-VERIFIED`
- Login failures are a uniform `401 AUTHENTICATION_REQUIRED`; throttling answers
  `429 LOGIN_RATE_LIMITED` after 5 failures per normalized username within 15 minutes.
  The limiter is **process-local** (no cross-process coordination). `SOURCE-VERIFIED`
- There is no configuration switch to disable authentication, authorization, the Origin
  guard or audit verification. `SOURCE-VERIFIED`

### 6.5 Logging and secrets

- Backend tools and API errors are sanitized: no DSN, credential, record body, employee
  identifier, raw OS error text or stack trace on the console. `SOURCE-VERIFIED`
- The audit CLI emits categories and line/segment numbers only. `SOURCE-VERIFIED`
- Secrets belong in `.env` / `frontend/.env.local`, which are git-ignored. Nothing in
  this document exposes a value.

---

## 7. Example configuration

All examples use placeholders only. They are **illustrations**, not validated deployment
configuration, and they are not a universal `.env`.

### 7.1 Local development (backend)

```dotenv
APP_ENV=development
DEBUG=false
DATA_DIR=data
LOG_DIR=data/logs
LOG_LEVEL=INFO
API_HOST=127.0.0.1
API_PORT=8000
ATTENDANCE_DATABASE_URL=postgresql://<user>:<password>@127.0.0.1:5432/<database>
ATTENDANCE_TEST_DATABASE_URL=postgresql://<test_user>:<password>@127.0.0.1:5432/<test_database>
ATTENDANCE_TRUSTED_ORIGINS=http://localhost:3000
```

The test DSN must name a **different** database. Prerequisites: a migrated application
database (§4), an Admin account, and the local dashboard at `http://localhost:3000`.

### 7.2 Local development (frontend)

```dotenv
BACKEND_BASE_URL=http://127.0.0.1:8000
# DASHBOARD_DATA_MODE=fixtures   # development only; synthetic data, never real attendance
```

### 7.3 Deployment-shaped example (illustrative only — NOT VERIFIED)

```dotenv
APP_ENV=production
ATTENDANCE_TRUSTED_ORIGINS=https://<dashboard-host>
ATTENDANCE_ALLOW_NON_LOOPBACK_BIND=true   # inside a container network only
```

This does **not** constitute a validated production configuration: TLS, reverse-proxy
behaviour, deployment CORS and full serving startup are `NOT VERIFIED`.

---

## 8. Configuration troubleshooting

| Situation | Observed behaviour | Safe corrective action |
|---|---|---|
| Required DSN missing | `run_migrations.py` exits 2 with a target refusal; `run_api.py` exits 4 at the schema gate | Set `ATTENDANCE_DATABASE_URL` (and a distinct `ATTENDANCE_TEST_DATABASE_URL`) |
| Invalid `API_HOST` | `ConfigError` at import; `run_api.py` exits 2 naming the field, not the value | Use `localhost`, `127.0.0.0/8` or `::1`, or review the opt-in |
| Invalid `API_PORT` | `ConfigError`; exit 2 | Use ASCII digits in 1–65535 |
| Malformed DSN | Configuration accepts it; psycopg fails at first use (`503`, exit 4) | Fix the connection string; it is not validated at load |
| Application DSN equals test DSN | `run_migrations.py` exits 2; startup gate refuses | Use two distinct databases |
| Test DSN unparseable while configured | Refused (treated as a possible collision) | Remove it or make it valid |
| Invalid trusted origin (wildcard, path, duplicate) | `ConfigError` at load | Supply exact canonical origins, comma-separated |
| Non-loopback host without opt-in | `ConfigError` | Keep loopback, or enable the opt-in deliberately |
| Missing storage directories | The API/audit writer creates its own parent directory on first use, and both the writer and `rotate` now create `<audit>/archive/` when it is absent (P8.6 Task 02). The audit directory's own parent is never recreated by rotation | Let the application create `data/`; rotation fails closed with `ARCHIVE_DIRECTORY_NOT_CREATED` (exit 2) if it cannot create the archive directory |
| Invalid `BACKEND_BASE_URL` | Frontend `503 BACKEND_CONFIGURATION_INVALID` | Set an absolute `http(s)` origin with no path |
| Missing `DASHBOARD_DATA_MODE` | Real data path; fixtures only appear when explicitly enabled in development | Expected; set `fixtures` only for synthetic demos |
| `.env` seemingly ignored | Real environment wins over `.env` (`override=False`); dotenv searches upward from the CWD | Run from the repository root, or export the variable |
| Startup configuration refusal | Process exits before serving with a sanitized line | Fix the named setting; do not bypass validation |

`SOURCE-VERIFIED` for the behaviours; `P8.3 EXECUTED` for the configuration-refusal
cases.

---

## 9. Known limitations and open findings

**Register date: 2026-12-07.** Statuses below are quoted from
[docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md](PHASE_OWNER_ACCEPTANCE_LEDGER.md) and the source
reports. Nothing here is closed, downgraded, merged or reinterpreted by this document.
The single exception is **F-P83-01**, which the owner closed on 2026-12-08 (§9.1); the row
below records that decision and does not itself close anything.

### 9.1 Open findings

| ID | Severity | Status | Description | Practical impact | Evidence |
|---|---|---|---|---|---|
| F-P83-01 | Medium | **CLOSED** — closed by the project owner on 2026-12-08 after P8.6 Task 02 (remediated in code and covered by tests) | Fresh-install audit rotation failed (`Category: UNAVAILABLE`, exit 2) unless `<audit>/archive/` existed; the writer and rotation now initialize the directory (`src/audit_writer.py`, `src/audit_rotation.py`) | No manual `mkdir` is needed; a filesystem that refuses creation fails closed with exit 2 and no change. Retained limitations: Windows-only verification, POSIX behaviour unverified, no concurrent-initialization stress test, no production-like filesystem validation. Production readiness remains **NOT VERIFIED** | `P8.3 EXECUTED`; `P8.6 Task 02`; [docs/P8_6_TASK_02_AUDIT_ARCHIVE_REMEDIATION_REPORT.md](P8_6_TASK_02_AUDIT_ARCHIVE_REMEDIATION_REPORT.md); closure recorded in [docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md](PHASE_OWNER_ACCEPTANCE_LEDGER.md) |
| F-P83-02 | Low | **OPEN** | Full backend serving startup and database-backed HTTP validation was executed against a disposable, loopback-only PostgreSQL instance during P8.6 Task 03, but the finding is not closed until owner acceptance | Health endpoint `200`, protected `401`, single-instance guard, graceful shutdown and restart were observed; refusal matrix and audit invariants recorded | `TASK03-EXECUTED` (pending owner acceptance) |
| F-P82-03 | Informational | **OPEN** | Importing the API transitively imports OpenCV (`cv2`) | Heavier import, GPU/CPU library coupling at import time | `SOURCE-VERIFIED` |
| F-P82-01 | Low | Corrected, closed | First C1 run used the global interpreter | None outstanding | Ledger |
| F-P82-02 | Low | Retained | `vitest list` reported 76 while execution ran 111; execution authoritative | Evidence-methodology note only | Ledger |
| DOC-01 … DOC-18 | 1 Critical, 3 High, 9 Medium, 4 Low, 1 Informational | **OPEN** (0 repaired, 0 closed) | Documentation inventory defects | Some operational and API documentation remains incomplete or uncorrected | [docs/P8_4_1_DOCUMENTATION_AUDIT_REPORT.md](P8_4_1_DOCUMENTATION_AUDIT_REPORT.md) |
| Phase 6 F1–F7 | retained | Unchanged | See below | See below | Ledger |

Phase 6 F1–F7, preserved as recorded: **F1** residual sessions (one live, one
expired-but-unrevoked from earlier checkpoints); **F2** logout replay not verified;
**F3** one historically failing test at HEAD `d88658b` (`test_cli_refuses_a_wrong_target_before_connecting`,
environment-coupled via the workspace `.env`); **F4** attendance check-in/checkout
lifecycle untested live (operator routes are covered offline); **F5** biometric
recognition unverified;
**F6** non-Admin runtime RBAC untested; **F7** authenticated forged-`Origin` not
re-tested.

### 9.2 System-wide limitations

| Limitation | Impact | Status |
|---|---|---|
| Liveness calibration | Stage uncalibrated and **disabled by default**; no real-face validation; must not be described as spoof-resistant | `INCONCLUSIVE` |
| End-to-end latency and p99 | No performance claim is possible | `INCONCLUSIVE` / `NOT MEASURED` |
| Login rate limiting | Process-local; multiple API processes do not share counters | `SOURCE-VERIFIED` limitation |
| Deployment CORS/TLS/reverse proxy | Protections must not be assumed; only an in-process CORS probe exists | `NOT VERIFIED` |
| Audit retention | Anchor-only offsite decision; nothing is moved or deleted automatically; no automatic repair | `SOURCE-VERIFIED` / `P8.3 EXECUTED` |
| Distributed / network filesystem | No guarantee; single local process and filesystem assumed | `NOT VERIFIED` |
| Windows single-instance guard | POSIX locking behaviour unverified; typed failure, no fallback | `NOT VERIFIED` |
| Locking model | Advisory, nonblocking locks; only cooperating processes are serialised | `SOURCE-VERIFIED` |
| Exactly-once append | No cross-process exactly-once guarantee | `SOURCE-VERIFIED` limitation |
| Duplicate `event_id` | Not de-duplicated; duplicates are displayed as-is | `SOURCE-VERIFIED` |
| Corrupt journals | Attendance and audit reads fail closed rather than skipping data | `P8.3 EXECUTED` |
| Audit-chain repair | No supported manual repair or reconstruction procedure | `SOURCE-VERIFIED` (no repair mode exists) |
| Attendance lifecycle / biometrics | Check-in/checkout lifecycle and recognition accuracy unverified | `NOT VERIFIED` |
| Non-Admin runtime RBAC | Only Admin was exercised at runtime | `NOT VERIFIED` |
| Residual sessions / logout replay | Two leftover sessions; replay not verified | Open (F1, F2) |
| Production deployment acceptance | None; Phase 6 acceptance covered deployment scope only | `NOT VERIFIED` |

---

## 10. Configuration change-control rules

- **Source review required** for any change to a validated setting's meaning: the
  loopback rule, the trusted-origin validation, session/cookie policy, session lifetimes,
  throttle bounds, the startup schema gate, and the audit layout. These are constants or
  validated fields by design; changing them is a code change with tests.
- **Security-sensitive variables** (`ATTENDANCE_TRUSTED_ORIGINS`,
  `ATTENDANCE_ALLOW_NON_LOOPBACK_BIND`, the DSNs, `APP_ENV`) require deliberate review:
  each can weaken isolation if misused. Never widen them "temporarily" to unblock a test.
- **Audit paths and DSNs are data-integrity settings.** Moving `DATA_DIR` or pointing
  `--audit-dir` elsewhere makes the tools operate on a different installation; the
  manifest's archive references are relative to the audit directory, and switching DSNs
  can make the ledger and the physical schema disagree. Change them with the application
  stopped and a verified backup in hand.
- **Deployment/network settings** (non-loopback bind, Compose topology, ports) require
  separate validation; none of it has been validated as an external deployment.
- **Document and test every change**: record the environment, the diff, and the checks
  run; configuration defects are invisible until a request or a tool fails.
- **Never edit audit files, manifests, hashes or sequence numbers by hand.** There is no
  repair mode; manual edits break the chain and turn a recoverable state into an
  unverifiable one.

---

## 11. Quick reference

### 11.1 Essential backend variables

`APP_ENV`, `DATA_DIR`, `API_HOST`, `API_PORT`, `ATTENDANCE_DATABASE_URL`,
`ATTENDANCE_TEST_DATABASE_URL`, `ATTENDANCE_TRUSTED_ORIGINS`.

### 11.2 Essential frontend variables

`BACKEND_BASE_URL` (server-only); optionally `DASHBOARD_DATA_MODE=fixtures`
(development only).

### 11.3 DSNs and consumers

| DSN | Consumed by |
|---|---|
| `ATTENDANCE_DATABASE_URL` | migration tool, startup gate, API repositories |
| `ATTENDANCE_TEST_DATABASE_URL` | migration tool (comparison), startup gate (comparison), Tier-2 tests |
| `ATTENDANCE_TIER2_CLEANUP_DATABASE_URL` | Tier-2 user-concurrency test teardown only |

### 11.4 Security-sensitive configuration

| Setting | Effect if wrong |
|---|---|
| `ATTENDANCE_TRUSTED_ORIGINS` | Login/mutations refused (empty/wrong) or over-trusted (too broad); never wildcarded |
| `ATTENDANCE_ALLOW_NON_LOOPBACK_BIND` | API binds beyond loopback |
| `APP_ENV` | Cookie `Secure` and default origins change |
| DSNs | Wrong target = wrong data; test/application collision is refused |

### 11.5 Open findings and operational impact

F-P83-02 (Low, serving runtime-validated in P8.6 Task 03 but still OPEN pending owner acceptance), F-P82-03 (Informational, import cost),
DOC-01–DOC-18 (documentation), Phase 6 F1–F7. **F-P83-01** (Medium, rotation
prerequisite) is no longer open: the owner **CLOSED** it on 2026-12-08 after P8.6 Task 02,
with the limitations listed in §9.1 retained.

### 11.6 Unverified capabilities

Full backend serving startup; authenticated end-to-end dashboard; real migration
application; production backup/restore; deployment CORS/TLS/proxy; POSIX locking; real
camera, biometrics and liveness; non-Admin runtime RBAC.

---

## 12. Related documentation

- [docs/OPERATIONS_RUNBOOK.md](OPERATIONS_RUNBOOK.md) — operational procedures
- [docs/P8_4_1_DOCUMENTATION_AUDIT_REPORT.md](P8_4_1_DOCUMENTATION_AUDIT_REPORT.md) — documentation audit
- [docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md](PHASE_OWNER_ACCEPTANCE_LEDGER.md) — acceptance records
- [ARCHITECTURE.md](../ARCHITECTURE.md) — architecture and decisions
- [DB_DESIGN.md](../DB_DESIGN.md) — database design and migration rules
- [README.md](../README.md) — project overview and API surface
- [DEVELOPMENT_STATUS.md](../DEVELOPMENT_STATUS.md) — current status
- [docs/AUDIT_JOURNAL_DESIGN.md](AUDIT_JOURNAL_DESIGN.md) — audit layout and recovery
- [docs/PHASE6_DOCKER_DEPLOYMENT.md](PHASE6_DOCKER_DEPLOYMENT.md) — container deployment
