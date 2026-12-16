# API Reference — Visual Attendance System

Reference for the FastAPI backend as **implemented** at HEAD
`4af1b01475018777fd9448f74bbfdddf59cbeaa6` (branch `main`).

This document describes behaviour that exists in source. It is not a specification of
intended or planned behaviour, and it does not claim that any behaviour was validated at
runtime. Where a statement is backed by an executed checkpoint, the checkpoint is named.

**Evidence labels used in this document**

| Label | Meaning |
|---|---|
| `SOURCE-VERIFIED` | Read directly from the implementation in this repository. |
| `TEST-VERIFIED` | Covered by an existing automated test file (the test was not re-run for this document). |
| `PHASE 6 EXECUTED` | Exercised live during the accepted Phase 6 activation checkpoints. |
| `P8.2 EXECUTED` / `P8.3 EXECUTED` | Executed during those accepted Phase 8 checkpoints. |
| `NOT VERIFIED` | Not executed, or executed only in part. |
| `OPEN FINDING` | A recorded, unresolved finding; not repaired by documentation. |

Nothing in this document was validated by rendering it. No server was started, no
database was contacted, and no test suite was executed for this checkpoint.

---

## 1. Purpose and scope

- **In scope.** The HTTP contract of the backend service in `src/api.py` and its route
  modules: paths, methods, authentication, authorization, validation, success payloads,
  the error envelope, Origin requirements, and the audit/persistence behaviour that is
  observable from an API operation.
- **Out of scope.** The frontend dashboard, the BFF proxy policy (documented in
  [`CONFIGURATION_AND_LIMITATIONS.md`](CONFIGURATION_AND_LIMITATIONS.md) §5 and
  `frontend/README.md`), the computer-vision pipeline, the assistant tooling under
  `tools/`, and deployment topology (see
  [`PHASE6_DOCKER_DEPLOYMENT.md`](PHASE6_DOCKER_DEPLOYMENT.md)).
- **Authority.** Source code is the authority for every statement here. Where an older
  README sentence disagrees with this document, this document follows source.
- **No invented surface.** Endpoint names, field names, permission names, status codes
  and error codes below appear in source. Nothing is extrapolated.
- **Safe examples only.** Every example uses synthetic identifiers (`EMP-1001`,
  `user-0001`, `<configured-origin>`). No DSN, credential, token, employee record or
  biometric datum is included.

---

## 2. Base path and local development assumptions

- **Prefix.** Every route is registered under `API_PREFIX = "/api/v1"`
  (`src/api.py`). There is no unversioned surface.
- **Route inventory constant.** `APPROVED_ROUTES` in `src/api.py` lists **16
  (path, method) pairs**: 1 health, 3 authentication, 5 employee, 3 attendance and 4
  user-administration. The list is the served inventory; a route outside it does not
  exist.
- **Grouping.** `src/api.py` describes the inventory as the approved business routes
  plus login, logout and me; this document uses the explicit grouping: health,
  authentication, employee, attendance, user administration. There are five
  state-changing business routes: employee create/update/deactivate and attendance
  check-in/check-out.
- **Interactive documentation is disabled.** `docs_url=None`, `redoc_url=None`,
  `openapi_url=None` (`src/api.py`, `create_app`). There is no `/docs`, `/redoc` or
  `/openapi.json` endpoint, and no machine-readable schema is served. The models in
  source are the schema.
- **Bind address.** `AppSettings.api_host` / `api_port` from `src/config.py` are passed
  to uvicorn unchanged by `tools/run_api.py` and `build_server_config`. The default is
  loopback-only; a non-loopback bind additionally requires the explicit, default-off
  `ATTENDANCE_ALLOW_NON_LOOPBACK_BIND=1` opt-in (`SOURCE-VERIFIED`; see
  [`CONFIGURATION_AND_LIMITATIONS.md`](CONFIGURATION_AND_LIMITATIONS.md) §2.1).
  Loopback binding is a development safety measure, not a production security boundary.
- **Startup gates.** `run_server` acquires a single-process startup guard, then runs the
  G2+G8 schema verification (migration history and physical schema) before importing
  uvicorn; a refusal raises `StartupSchemaError` and serves nothing. A temporary
  database unavailability is retried within a bounded budget; every other refusal is
  final on the first attempt (`src/api.py`, `src/startup_schema.py`,
  `src/startup_retry.py`). `SOURCE-VERIFIED`.
- **No CORS.** No CORS middleware is installed and no `Access-Control-*` header is
  produced. Cross-origin browser access is therefore not granted by the service.
  Deployment-level CORS behaviour behind a reverse proxy is **`NOT VERIFIED`**.
- **Middleware.** Exactly two middlewares: `RequestIDMiddleware` (server-generated
  request ID echoed as `X-Request-ID`) and `AuthRequestTimingMiddleware` (one sanitized,
  duration-only log line per authentication request; it changes no request or
  response). No authentication, authorization, CORS or body-parsing middleware exists;
  authentication and authorization are per-route dependencies. `SOURCE-VERIFIED`.
- **No automatic retries.** A failed persisted append is reported, never retried by the
  API (`src/api.py`).

---

## 3. Authentication model

### 3.1 The only credential

- The session credential is the cookie named by `SESSION_COOKIE.name` = **`va_session`**,
  with `Path=/api/v1`, `HttpOnly`, `SameSite=Lax`, `Max-Age=43,200` (equal to the
  absolute session cap), and no `Domain`. `Secure` is on in `staging`/`production` and
  off in `development`/`testing`. `SOURCE-VERIFIED` (`src/config.py`
  `SESSION_COOKIE`, `SECURE_COOKIE_ENVIRONMENTS`); attribute rendering is
  `TEST-VERIFIED` by `tests/test_api_cookies.py`.
- The token is an opaque 256-bit random value; only its digest is stored
  (`user_session`), so a database read cannot replay it. Lifetime is an **8-hour idle**
  window bounded by a **12-hour absolute** cap, non-extendable. There is no cookie-signing
  secret and no `SESSION_SECRET`. `SOURCE-VERIFIED`.
- **No other credential source.** A session token is never read from the query string,
  the request body, an arbitrary header or a client-supplied field, and no user ID, role
  or activity flag is accepted from the client (`src/api_auth.py`). `SOURCE-VERIFIED`.
- The identity is projected onto a frozen, credential-free
  `AuthenticatedPrincipal` (`user_id`, `username`, `role`, `is_active`); the `User` and
  `UserSession` rows (which hold `password_hash` and `session_token_hash`) do not leave
  the validation call. `SOURCE-VERIFIED`.

### 3.2 Authentication dependency

`make_session_dependency(sessions)` (`src/api_auth.py`):

1. reads `va_session` from the request cookies;
2. with no cookie → `AuthenticationRequired`;
3. otherwise calls `SessionService.validate_session(token)`, the existing P5.3
   implementation, which enforces the structural check, digest lookup, revocation, the
   absolute lifetime, the idle deadline and account activity;
4. any `AuthenticationError` → the same `AuthenticationRequired`.

Every unusable session (absent, empty, malformed, unknown, revoked, expired, inactive
account) produces the **identical** response: `401` with
`{"error": {"code": "AUTHENTICATION_REQUIRED", "message": "Authentication is required."}}`
plus `X-Request-ID`. The reason is never disclosed. Storage failures are **not** caught
here: `DatabaseUnavailableError` stays `503 DATABASE_UNAVAILABLE`, and unexpected faults
stay `500`. `SOURCE-VERIFIED`; `401` behaviour was also observed live in
`PHASE 6 EXECUTED`.

### 3.3 Which routes require a session

| Route | Session required |
|---|---|
| `GET /api/v1/health` | No (anonymous) |
| `POST /api/v1/auth/login` | No (it issues one) |
| `POST /api/v1/auth/logout` | No — it is idempotent for an already-signed-out client |
| `GET /api/v1/auth/me` | Yes |
| All 5 employee routes | Yes |
| Both attendance routes | Yes |
| All 4 user-administration routes | Yes, plus `users:manage` |

`SOURCE-VERIFIED`.

### 3.4 Login, logout and current-user contracts

- **`POST /auth/login`** verifies the password with Argon2id. Unknown usernames are
  verified against a module-constant dummy hash so timing does not disclose account
  existence; unknown username, wrong password and an inactive account all raise the same
  `AuthenticationRequired`. A successful login persists a new session (token digest
  only), returns identity only, and sets the cookie via `Set-Cookie`. The raw token
  appears nowhere else. `SOURCE-VERIFIED`.
- **`POST /auth/logout`** revokes **only the session the request presents**
  (`revoke_session`; `revoke_all_for_user` is never called) and returns `204` with a
  clearing cookie. Absent, empty, malformed, unknown, already-revoked and expired
  sessions all produce the same `204`. If revocation cannot be confirmed
  (`DatabaseUnavailableError` or an unexpected fault) the deletion cookie is **not**
  sent and the sanitized `503`/`500` propagates, so the caller keeps its cookie and may
  retry. Logout replay after revocation is **`NOT VERIFIED`** (Phase 6 F2).
  `SOURCE-VERIFIED`.
- **`GET /auth/me`** returns exactly the four identity fields with
  `Cache-Control: no-store`; it never sets or clears a cookie. It is `GET` only, and
  carries no Origin requirement because it changes nothing. `SOURCE-VERIFIED`.

---

## 4. Authorization and roles

### 4.1 Decision point

`src/authz.py` is the only place that decides what a role may do. It holds an explicit
`Permission` enum, one read-only role→permission table (`ROLE_PERMISSIONS`), one pure
decision function and one FastAPI dependency factory. There is no policy language, no
inheritance, no wildcard and no default grant. `SOURCE-VERIFIED`.

Identity always comes from the validated session. A body, query parameter or header
claiming a role, user ID or permission is ignored: no code path reads one.
`SOURCE-VERIFIED`.

### 4.2 Permission names

`employees:read`, `employees:create`, `employees:update`, `employees:deactivate`,
`attendance:read`, `attendance:check_in`, `attendance:checkout`, `audit:read`, `users:manage`.
`SOURCE-VERIFIED` (`src/authz.py`).

`audit:read` is granted to the Auditor role but **no route in the served inventory
requires it**; no audit-reading endpoint exists.

### 4.3 Role matrix (as implemented)

| Role | Granted permissions |
|---|---|
| `Admin` | Every permission (`employees:read/create/update/deactivate`, `attendance:read/check_in/checkout`, `audit:read`, `users:manage`) |
| `HR Manager` | `employees:read`, `employees:create`, `employees:update`, `attendance:read`, `attendance:check_in`, `attendance:checkout` |
| `Operator` | `employees:read`, `attendance:read`, `attendance:check_in`, `attendance:checkout` |
| `Auditor` | `employees:read`, `attendance:read`, `audit:read` |

`SOURCE-VERIFIED`; the matrix is also `TEST-VERIFIED` by `tests/test_authz.py` and
  `tests/test_api_rbac.py`. Only the `Admin` role was exercised at runtime
(`PHASE 6 EXECUTED`); **non-Admin runtime RBAC is `NOT VERIFIED`** (Phase 6 F6).

### 4.4 Fail-closed rules

- An unknown, non-`Role` or missing role grants nothing; a raw string such as `"Admin"`
  is not a `Role` and is denied.
- A non-`Permission` value is denied and refuses route construction, so a typo cannot
  silently leave an endpoint unprotected.
- `is_active=False` is denied even when the role would otherwise allow the operation.
- A role absent from the table grants nothing — there is no fallback branch.

`SOURCE-VERIFIED`.

### 4.5 Failure responses

- Unauthenticated → `401 AUTHENTICATION_REQUIRED` (authentication runs first).
- Authenticated but lacking the permission → `403` with
  `{"error": {"code": "PERMISSION_DENIED", "message": "You do not have permission to perform this action."}}`,
  which never names the role, permission, username or account. One best-effort
  `authz.denied` audit event is attempted using the matched route template, the uppercase
  method and the resolved principal; it never changes the response. `SOURCE-VERIFIED`.

### 4.6 Authorization is not CSRF protection

The permission check is authentication and authorization. It is **not** CSRF
protection, and no CSRF token, double-submit cookie or equivalent control exists
anywhere in the API. See §8.3 for the retained limitation on the three state-changing
user-administration routes.

---

## 5. Endpoint reference

Conventions used below: "Permission" is the `authz.Permission` the route requires;
"Origin" is the trusted-Origin requirement described in §8; all bodies are JSON; all
error bodies use the envelope in §7.

### 5.1 Health

**`GET /api/v1/health`**

- Purpose: liveness of this process only.
- Authentication: none. Permission: none. Origin: none.
- Request: no body, no accepted query parameters, no path parameters.
- Success: `200` — `{"status": "ok"}` (`HealthResponse`, a single `Literal["ok"]`
  field).
- Failures: `500 INTERNAL_ERROR` on an unexpected fault.
- Writes: nothing. No audit record, no attendance record, no database access.
- Notes: `ok` is **not** a database or schema readiness claim; `GET /employees` is the
  honest database probe. `SOURCE-VERIFIED`.

### 5.2 Authentication routes

**`POST /api/v1/auth/login`**

- Purpose: authenticate a username/password pair and issue a session.
- Authentication: none. Permission: none.
- Origin: **required, always** — exactly one trusted `Origin`.
- Request body: `{"username": <string, 1..64>, "password": <string, 1..1024>}`;
  `extra="forbid"` (any additional field is a validation failure). The password is
  passed through untouched: never trimmed, normalised, logged or echoed.
- Success: `200` with
  `{"user": {"user_id": "...", "username": "...", "role": "Admin", "is_active": true}}`
  and a `Set-Cookie: va_session=...` header. Identity only; the token exists only in the
  cookie.
- Failures: `401 AUTHENTICATION_REQUIRED` (unknown user, wrong password, inactive
  account — all identical), `403 ORIGIN_NOT_ALLOWED`, `429 LOGIN_RATE_LIMITED` with a
  whole-second `Retry-After` header, `422 REQUEST_INVALID`, `503 DATABASE_UNAVAILABLE` /
  `DATABASE_CONFIG_INVALID` / `CONFIG_INVALID`.
- Throttling: process-local fixed window, **5 failed attempts per username in a
  15-minute window**; only genuine credential failures are counted, and a database or
  internal failure aborts the reservation instead of consuming an attempt. The
  limiter is per process and does not coordinate across processes.
  `SOURCE-VERIFIED` (`src/login_throttle.py`, `src/config.py`
  `LoginThrottleConfig`); `TEST-VERIFIED`.
- Audit: one best-effort `auth.login` event per attempt (success or error).
- `SOURCE-VERIFIED`; live login was also exercised in `PHASE 6 EXECUTED`.

**`POST /api/v1/auth/logout`**

- Purpose: end the session the request presents and clear the cookie.
- Authentication: none required; idempotent for already-signed-out clients.
- Origin: **required, always** (logout is state-changing).
- Request: body never read; no query parameter is consulted; no path parameters.
- Success: `204` with no body and a clearing `Set-Cookie`.
- Failures: `403 ORIGIN_NOT_ALLOWED`, `503 DATABASE_UNAVAILABLE`,
  `500 INTERNAL_ERROR`. In those cases no deletion cookie is sent.
- Audit: best-effort `auth.logout` (`success`, or `error` with
  `SESSION_INVALID`/`DATABASE_UNAVAILABLE`/`INTERNAL_ERROR`); a request with no cookie
  records no event.
- `SOURCE-VERIFIED`; `204` and revocation were observed in `PHASE 6 EXECUTED`.

**`GET /api/v1/auth/me`**

- Purpose: return the authenticated principal's public profile.
- Authentication: `va_session` required. Permission: none. Origin: none.
- Request: no body, no query, no path parameters.
- Success: `200` — `{"user_id": "...", "username": "...", "role": "Admin", "is_active": true}`
  with `Cache-Control: no-store`.
- Failures: `401 AUTHENTICATION_REQUIRED`, `503 DATABASE_UNAVAILABLE`,
  `500 INTERNAL_ERROR`.
- Writes: none. No audit record (the route performs no audited operation).
- `SOURCE-VERIFIED`; `TEST-VERIFIED` (`tests/test_api_me.py`-class tests).

### 5.3 Employee routes

Every employee response body is the explicit four-field payload
`{"employee_id", "full_name", "is_active", "created_at"}` (`api_service.employee_payload`),
with `created_at` as an ISO 8601 string. No extra keys are emitted.
`SOURCE-VERIFIED`.

**`POST /api/v1/employees`**

- Purpose: create one employee.
- Authentication: session. Permission: `employees:create`. Origin: required **when the
  request carries the session cookie** (§8.2).
- Request body: `{"employee_id": <string>, "full_name": <string>, "is_active": <bool, default true>}`;
  `extra="forbid"`. `created_at` is application-authoritative and is **not** an accepted
  field — supplying it is a validation failure, not a silently ignored value.
- Validation: `employee_id` must be non-empty after trimming surrounding whitespace;
  `full_name` must be non-empty after collapsing internal whitespace runs and trimming;
  `is_active` must be a boolean.
- Success: `201` with the employee payload.
- Failures: `422 EMPLOYEE_INVALID` (business validation), `422 REQUEST_INVALID` (Pydantic
  shape/type failure), `409 EMPLOYEE_EXISTS`, `401 AUTHENTICATION_REQUIRED`,
  `403 PERMISSION_DENIED`, `403 ORIGIN_NOT_ALLOWED`, `503 AUDIT_UNAVAILABLE`, `503
  DATABASE_UNAVAILABLE`, `503 DATABASE_UNAVAILABLE` with the outcome-unknown message.
- Writes: PostgreSQL employee row; audit intent before validation/business work and a
  correlated result (`employee.create`) afterwards. Mandatory audit: a restricted
  subsystem answers `503 AUDIT_UNAVAILABLE` without touching the repository.
- `SOURCE-VERIFIED`; `TEST-VERIFIED`; live creation was exercised in
  `PHASE 6 EXECUTED`.

**`GET /api/v1/employees`**

- Purpose: one keyset page in repository order.
- Authentication: session. Permission: `employees:read`. Origin: none.
- Query parameters: `after` (opaque keyset cursor — the last `employee_id` of a previous
  full page) and `limit` (positive integer).
- Paging: default page size **20**, maximum **100** (larger values are clamped down;
  `limit < 1` is a caller error, never a silent empty page).
- Success: `200` —
  `{"employees": [<employee payload>, ...], "count": <int>, "limit": <int>, "next_after": <string|null>}`.
  `next_after` is the last `employee_id` when the page is full, otherwise `null`.
- Failures: `422 EMPLOYEE_INVALID` (non-positive `limit`, or an invalid cursor),
  `422 REQUEST_INVALID` (non-integer `limit`), `401`, `403 PERMISSION_DENIED`,
  `503 DATABASE_UNAVAILABLE`.
- Writes: none. No audit record.
- `SOURCE-VERIFIED` (`src/api.py`, `src/api_service.py`, `src/config.py`
  `PAGINATION.default_page_size` / `max_page_size`); `TEST-VERIFIED`.

**`GET /api/v1/employees/{employee_id}`**

- Purpose: retrieve one employee.
- Authentication: session. Permission: `employees:read`. Origin: none.
- Path parameter: `employee_id` (the stored identifier; the repository looks it up
  as given).
- Success: `200` with the employee payload.
- Failures: `404 EMPLOYEE_NOT_FOUND`, `401`, `403 PERMISSION_DENIED`,
  `503 DATABASE_UNAVAILABLE`.
- Writes: none. No audit record.
- `SOURCE-VERIFIED`; live read was exercised in `PHASE 6 EXECUTED`.

**`PATCH /api/v1/employees/{employee_id}`**

- Purpose: rename one employee.
- Authentication: session. Permission: `employees:update`. Origin: required when the
  session cookie is present.
- Path parameter: `employee_id`.
- Request body: `{"full_name": <string>}` only; `extra="forbid"`.
  `employee_id`, `is_active` and `created_at` are **not** patchable in v1 and are
  refused if supplied.
- Success: `200` with the updated employee payload.
- Failures: `404 EMPLOYEE_NOT_FOUND`, `422 EMPLOYEE_INVALID` (invalid `full_name`),
  `422 REQUEST_INVALID`, `401`, `403 PERMISSION_DENIED`, `403 ORIGIN_NOT_ALLOWED`,
  `503 AUDIT_UNAVAILABLE`, `503 DATABASE_UNAVAILABLE`.
- Writes: PostgreSQL update; audit intent/result (`employee.update`).
- `SOURCE-VERIFIED`; live rename was exercised in `PHASE 6 EXECUTED`.

**`POST /api/v1/employees/{employee_id}/deactivate`**

- Purpose: set `is_active = false`.
- Authentication: session. Permission: `employees:deactivate`. Origin: required when
  the session cookie is present.
- Path parameter: `employee_id`. Request body: none required.
- Success: `200` with the employee payload (`is_active: false`).
- Idempotency: deactivating an already-inactive employee returns the same row with
  `200`.
- Failures: `404 EMPLOYEE_NOT_FOUND`, `401`, `403 PERMISSION_DENIED`,
  `403 ORIGIN_NOT_ALLOWED`, `503 AUDIT_UNAVAILABLE`, `503 DATABASE_UNAVAILABLE`.
- Writes: PostgreSQL update; audit intent/result (`employee.deactivate`).
- `SOURCE-VERIFIED`; live deactivation was exercised in `PHASE 6 EXECUTED`.

### 5.4 Attendance routes

**`GET /api/v1/attendance`**

- Purpose: the validated attendance journal in append order.
- Authentication: session. Permission: `attendance:read`. Origin: none.
- Query parameters: **none accepted** by the handler (the route takes no arguments and
  applies no pagination).
- Success: `200` —
  `{"events": [<event payload>, ...], "count": <int>, "incomplete_trailing_record": <bool>}`.
- Event payload keys (`api_service.event_payload`): `event_id`, `employee_id`,
  `event_type`, `occurred_at` (**four** keys).
  *Source note:* the `event_payload` docstring says "explicit five-field JSON shape" while
  the implementation returns four fields. The four keys above are verified; the docstring
  count is inaccurate. No fifth field exists in the returned mapping.
- Failure: `503 ATTENDANCE_UNAVAILABLE` when the journal cannot be read. A corrupt
  journal never yields an empty list.
- Writes: none. No audit record.
- `SOURCE-VERIFIED`; `TEST-VERIFIED`. Live read returned an empty dataset in
  `PHASE 6 EXECUTED`.

**`POST /api/v1/attendance/{employee_id}/check-in`**

- Purpose: record an operator check-in for one employee.
- Authentication: session. Permission: `attendance:check_in`. Origin: required when
  the session cookie is present.
- Path parameter: `employee_id`.
- Request body: **empty by contract** (`CheckinRequest` accepts an explicit `{}` and
  forbids unknown fields, so a client cannot smuggle a fabricated timestamp or event
  ID). The body is optional.
- Success: `201` with the event payload — issued only **after** the durable journal
  append.
- Business refusals (`409` unless stated, code `CHECKIN_REJECTED`, with a nested
  `reason` field carrying the machine code):
  - `404 EMPLOYEE_NOT_FOUND` when the employee does not exist;
  - `reason: "EMPLOYEE_INACTIVE"` — the employee is inactive;
  - `reason: "OPEN_SESSION_EXISTS"` — an open attendance session already exists;
  - `reason: "CHECKIN_COOLDOWN"` — a check-in was recorded inside the cooldown window.
- Infrastructure failures: `422 PERSISTENCE_REJECTED` (rejected before any write, journal
  unchanged), `503 PERSISTENCE_UNCONFIRMED` (the append may have reached disk; not
  retried), `503 ATTENDANCE_UNAVAILABLE` (journal unreadable), `503 AUDIT_UNAVAILABLE`,
  `503 DATABASE_UNAVAILABLE`.
- Writes: audit intent (`attendance.checkin`) is recorded before the business
  mutation; the check-in event is appended to the attendance journal during the
  mutation; the audit result follows the append (with `journal_event_id` in the
  result metadata).
- `SOURCE-VERIFIED`; `TEST-VERIFIED` (`tests/test_operator_checkin.py`,
  `tests/test_api_endpoints.py`, `tests/test_api_audit.py`).

**`POST /api/v1/attendance/{employee_id}/checkout`**

- Purpose: record an operator check-out for one employee.
- Authentication: session. Permission: `attendance:checkout`. Origin: required when
  the session cookie is present.
- Path parameter: `employee_id`.
- Request body: **empty by contract** (`CheckoutRequest` accepts an explicit `{}` and
  forbids unknown fields, so a client cannot smuggle a fabricated timestamp or event
  ID). The body is optional.
- Success: `201` with the event payload — issued only **after** the durable journal
  append.
- Business refusals (`409` unless stated, code `CHECKOUT_REJECTED`, with a nested
  `reason` field carrying the machine code):
  - `404 EMPLOYEE_NOT_FOUND` when the employee does not exist;
  - `reason: "EMPLOYEE_INACTIVE"` — the employee is inactive;
  - `reason: "NO_OPEN_SESSION"` — no open check-in session exists;
  - `reason: "CHECKOUT_COOLDOWN"` — a check-out was recorded inside the cooldown window.
- Infrastructure failures: `422 PERSISTENCE_REJECTED` (rejected before any write, journal
  unchanged), `503 PERSISTENCE_UNCONFIRMED` (the append may have reached disk; not
  retried), `503 ATTENDANCE_UNAVAILABLE` (journal unreadable), `503 AUDIT_UNAVAILABLE`,
  `503 DATABASE_UNAVAILABLE`.
- Writes: attendance journal append, then audit intent/result
  (`attendance.checkout`, with `journal_event_id` in the result metadata).
- `SOURCE-VERIFIED`; `TEST-VERIFIED` (`tests/test_api_endpoints.py`,
  `tests/test_api_audit.py`, `tests/test_api_rbac.py`,
  `tests/test_audit_failure_regression.py`).
  The operator check-in/check-out **lifecycle is covered offline** by
  `tests/test_operator_checkin.py` and `tests/test_api_endpoints.py`; live runtime
  verification remains separate (Phase 6 F4).
- Note: the check-out mutation boundary consults the authoritative eligibility source
  immediately before the append; an eligibility outage is reported as `503
  DATABASE_UNAVAILABLE` with the "outcome could not be confirmed" message and is not
  recorded as an applied change. `SOURCE-VERIFIED` (`src/api.py`,
  `_record_unexpected_failure`).

### 5.5 User-administration routes

All four require a session plus `users:manage` (**Admin only**). All four are registered
by `register_user_routes` (`src/api_user.py`). The three state-changing routes apply the
explicit trusted-Origin guard whenever the request carries the session cookie (P8.6 Task
01) — see §8.2 and §8.3; the read-only listing does not. Successful operations are
written to the audit journal (`user.create`, `user.role_change`, `user.deactivate`).
Error bodies from this module are the same `{"error": {"code", "message"}}` envelope
with fixed, sanitized messages.

**`GET /api/v1/users`**

- Purpose: list users (paginated, safe metadata only).
- Permission: `users:manage`. Origin: none applied.
- Query parameters: `after`, `limit` (positive integer). An invalid or non-positive
  `limit` answers `400 INVALID_LIMIT`; a service-level validation failure answers
  `400 VALIDATION_FAILED`.
- Success: `200` —
  `{"users": [{"user_id", "username", "role", "is_active", "created_at", "updated_at"}], "limit": <int>, "next_after": <string|null>}`.
  Never a hash or credential.
- Failures: `401`, `403 PERMISSION_DENIED`, `403 FORBIDDEN` (actor not an
  administrator), `400 INVALID_LIMIT`, `400 VALIDATION_FAILED`, `503 DATABASE_UNAVAILABLE`.
- Writes: none (read-only). No audit record.
- `SOURCE-VERIFIED`; `TEST-VERIFIED`.

**`POST /api/v1/users`**

- Purpose: create a user.
- Permission: `users:manage`. Origin: **required when the session cookie is present**
  (§8.2).
- Request body: `{"user_id": <string, 1..256 matching ^[A-Za-z0-9_-]+$>, "username": <string, 3..64>, "password": <string, 8..1024>, "role": "Admin"|"HR Manager"|"Operator"|"Auditor"}`;
  `extra="forbid"`.
- Success: `201` —
  `{"user_id", "username", "role", "is_active", "created_at"}`.
- Failures: `400 USER_ALREADY_EXISTS`, `400 INVALID_ROLE`, `400 PASSWORD_TOO_SHORT`
  ("The password must be at least 8 characters."), `400 ADMIN_ALREADY_EXISTS`
  (provisioning refused when an active administrator already exists), `400
  VALIDATION_FAILED`, `400 USER_ADMIN_ERROR` (unmapped service error), `403 FORBIDDEN`,
  `401`, `403 PERMISSION_DENIED`, `422 REQUEST_INVALID`, `503 AUDIT_UNAVAILABLE`,
  `503 DATABASE_UNAVAILABLE`.
- Writes: PostgreSQL user row (Argon2id hash; the password is never stored or returned);
  audit `user.create`.
- `SOURCE-VERIFIED`; `TEST-VERIFIED` (`tests/test_api_user.py`,
  `tests/test_user_service.py`).

**`PATCH /api/v1/users/{user_id}/role`**

- Purpose: change another user's role.
- Permission: `users:manage`. Origin: **required when the session cookie is present**
  (§8.2).
- Path parameter: `user_id`.
- Request body: `{"new_role": "Admin"|"HR Manager"|"Operator"|"Auditor"}`;
  `extra="forbid"`.
- Success: `200` — `{"user_id", "username", "new_role", "updated_at"}`.
- Failures: `400 INVALID_ROLE`, `400 USER_NOT_FOUND`, `400 SELF_ROLE_CHANGE`
  ("An administrator cannot change their own role."), `400 LAST_ADMIN_PROTECTED`,
  `400 VALIDATION_FAILED`, `403 FORBIDDEN`, `401`, `403 PERMISSION_DENIED`,
  `422 REQUEST_INVALID`, `503 AUDIT_UNAVAILABLE`, `503 DATABASE_UNAVAILABLE`.
- Writes: PostgreSQL update; audit `user.role_change`.
- `SOURCE-VERIFIED`; `TEST-VERIFIED`.

**`POST /api/v1/users/{user_id}/deactivate`**

- Purpose: deactivate another user and revoke their sessions.
- Permission: `users:manage`. Origin: **required when the session cookie is present**
  (§8.2).
- Path parameter: `user_id`. Request body: none.
- Success: `200` — `{"user_id", "username", "is_active", "updated_at"}`.
- Failures: `400 USER_NOT_FOUND`, `400 SELF_DEACTIVATION`
  ("An administrator cannot deactivate their own account."), `400 LAST_ADMIN_PROTECTED`,
  `400 VALIDATION_FAILED`, `403 FORBIDDEN`, `401`, `403 PERMISSION_DENIED`,
  `503 SESSION_REVOCATION_FAILED` ("The account was deactivated, but its sessions could
  not be revoked. Do not retry blindly."), `503 AUDIT_UNAVAILABLE`,
  `503 DATABASE_UNAVAILABLE`.
- Writes: PostgreSQL update, session revocation, audit `user.deactivate`.
- `SOURCE-VERIFIED`; `TEST-VERIFIED`.

---

## 6. Request and response formats

- **Content type.** Request bodies are JSON; responses are JSON (`application/json;
  charset=utf-8` on the error envelope; `JSONResponse` default elsewhere). `204`
  responses have no body.
- **Correlation header.** Every response produced through the request-ID middleware
  carries `X-Request-ID`, a server-generated UUID. The client cannot choose it. The
  last-resort `500` handler also attaches it when the middleware state is available.
  `SOURCE-VERIFIED`.
- **Caching.** `GET /auth/me` sends `Cache-Control: no-store`. Other endpoints do not set
  a cache directive explicitly; the BFF in front of the API sends `no-store` on
  responses it re-serves (frontend concern, see `frontend/README.md`).
- **Role serialization.** Roles are serialized by their existing project value:
  `"Admin"`, `"HR Manager"`, `"Operator"`, `"Auditor"`. Timestamps are ISO 8601 UTC
  strings.
- **Employee payload.** Exactly four keys:
  `employee_id`, `full_name`, `is_active`, `created_at`.
- **Attendance event payload.** Exactly four keys:
  `event_id`, `employee_id`, `event_type`, `occurred_at`.
- **Unknown fields.** Every request model declares `extra="forbid"`, so an unexpected
  field is a `422 REQUEST_INVALID`, not a silently ignored value.
- **Validation errors.** `422 REQUEST_INVALID` additionally carries a `fields` array of
  `{"field": "<location path>", "message": "<validation reason>"}`. Raw input values are
  dropped (Pydantic error objects can echo them). `SOURCE-VERIFIED`.

### 6.1 Synthetic examples

Create an employee (`POST /api/v1/employees`):

```text
{"employee_id": "EMP-1001", "full_name": "Sample Employee", "is_active": true}
```

Successful `201` body:

```text
{"employee_id": "EMP-1001", "full_name": "Sample Employee", "is_active": true, "created_at": "2026-01-01T09:00:00+00:00"}
```

Login (`POST /api/v1/auth/login`, with `Origin: <configured-origin>`):

```text
{"username": "sample.admin", "password": "<synthetic-password>"}
```

Successful `200` body (the token is only in `Set-Cookie`):

```text
{"user": {"user_id": "user-0001", "username": "sample.admin", "role": "Admin", "is_active": true}}
```

Check-out (`POST /api/v1/attendance/EMP-1001/checkout`), empty body by contract:

```text
{}
```

Successful `201` body:

```text
{"event_id": "<server-generated>", "employee_id": "EMP-1001", "event_type": "check_out", "occurred_at": "2026-01-01T17:00:00+00:00"}
```

`event_type` is the serialized enum value from `src/attendance.py`; the check-out
operation writes the check-out member. The exact string is defined there, not in this
document (`SOURCE-VERIFIED` for the field; see that module for the enum literal).

---

## 7. Error response reference

Every client-facing error is the stable envelope:

```text
{"error": {"code": "<MACHINE_CODE>", "message": "<sanitized sentence>"}}
```

`422 REQUEST_INVALID` adds a top-level `fields` array (§6). The check-out business
refusal adds `reason` inside `error`. Raw exception text, tracebacks, DSNs, internal
paths and employee/biometric data never appear; diagnostics stay in server logs.

| Status | Code | Where it comes from |
|---|---|---|
| `400` | `INVALID_LIMIT`, `VALIDATION_FAILED`, `USER_ADMIN_ERROR`, `USER_ALREADY_EXISTS`, `USER_NOT_FOUND`, `INVALID_ROLE`, `PASSWORD_TOO_SHORT`, `LAST_ADMIN_PROTECTED`, `SELF_ROLE_CHANGE`, `SELF_DEACTIVATION`, `ADMIN_ALREADY_EXISTS` | User-administration routes |
| `401` | `AUTHENTICATION_REQUIRED` | Any session-authenticated route; failed login |
| `403` | `PERMISSION_DENIED` | RBAC guard (authenticated, insufficient role) |
| `403` | `ORIGIN_NOT_ALLOWED` | Trusted-Origin guard (login, logout, the eight cookie-authenticated business mutations, including the three user-administration routes) |
| `403` | `FORBIDDEN` | User administration, non-administrator actor |
| `404` | `EMPLOYEE_NOT_FOUND` | Employee read/rename/deactivate; check-in/check-out for an unknown employee |
| `404` / `405` | `HTTP_ERROR` | Framework routing refusal, rendered through the same envelope with a sanitized detail-derived message |
| `409` | `EMPLOYEE_EXISTS` | Employee create |
| `409` | `CHECKIN_REJECTED` (with `reason`) | Check-in business refusal (inactive employee, open session exists, cooldown) |
| `409` | `CHECKOUT_REJECTED` (with `reason`) | Check-out business refusal (inactive employee, no open session, cooldown) |
| `422` | `REQUEST_INVALID` | Pydantic shape/type/extra-field failure, any route with a body |
| `422` | `EMPLOYEE_INVALID` | Employee business validation; non-positive `limit`; invalid cursor |
| `422` | `PERSISTENCE_REJECTED` | Attendance check-in/check-out rejected before any write |
| `429` | `LOGIN_RATE_LIMITED` | Login throttle, with `Retry-After` |
| `500` | `INTERNAL_ERROR` | Last-resort handler |
| `503` | `AUDIT_UNAVAILABLE` | Mandatory audit could not record an intent; the mutation was not attempted |
| `503` | `AUDIT_RESULT_UNCERTAIN` | The mutation may have applied but its audit result could not be recorded |
| `503` | `DATABASE_UNAVAILABLE` | PostgreSQL unreachable, or an unconfirmed database outcome |
| `503` | `DATABASE_CONFIG_INVALID` | Malformed DSN (deliberately not folded into `DATABASE_UNAVAILABLE`) |
| `503` | `CONFIG_INVALID` | Invalid service configuration |
| `503` | `ATTENDANCE_UNAVAILABLE` | Attendance journal unreadable |
| `503` | `PERSISTENCE_UNCONFIRMED` | Attendance append could not be confirmed |
| `503` | `SESSION_REVOCATION_FAILED` | User deactivated but session revocation failed |

`SOURCE-VERIFIED` (`src/api.py`, `src/api_auth.py`, `src/api_login.py`,
`src/api_logout.py`, `src/api_user.py`, `src/authz.py`, `src/api_service.py`).

No retry is attempted automatically by the API. `AUDIT_RESULT_UNCERTAIN` and
`PERSISTENCE_UNCONFIRMED` deliberately do not imply that the operation failed.

---

## 8. Origin and trusted-origin requirements

### 8.1 Configuration

`ATTENDANCE_TRUSTED_ORIGINS` is a comma-separated exact-origin allowlist, canonicalised
entry by entry. Wildcards, paths, malformed or duplicate entries raise `ConfigError` at
load. Defaults are empty in `staging`/`production` (fail closed) and a single
development origin elsewhere; tests inject their own list.
`SOURCE-VERIFIED` (`src/config.py`, `TRUSTED_ORIGINS`).

### 8.2 Enforcement

- `POST /auth/login` and `POST /auth/logout` **always** require exactly one `Origin`
  header that canonicalises to an allowlist member.
- The eight cookie-authenticated business mutations — `POST /employees`,
  `PATCH /employees/{employee_id}`, `POST /employees/{employee_id}/deactivate`,
  `POST /attendance/{employee_id}/check-in`, `POST /attendance/{employee_id}/checkout`,
  `POST /users`,
  `PATCH /users/{user_id}/role`, `POST /users/{user_id}/deactivate` — require it
  **whenever the request presents the session cookie**. The guard runs after authentication, so an expired session still
  answers `401` while a forged cross-site mutation answers the sanitized
  `403 ORIGIN_NOT_ALLOWED` before any business work.
- Safe `GET` routes carry no Origin guard.
- Missing, empty, `null`, malformed, duplicated or untrusted origins are refused. There
  is **no** `Referer` fallback, **no** `Host`/`X-Forwarded-*` inference, no wildcard and
  no disable switch; an empty list rejects everything.

`SOURCE-VERIFIED`; the forged-`Origin` mutation refusal was observed live in
`PHASE 6 EXECUTED`; the authenticated forged-`Origin` case was **not** re-tested in the
final lifecycle checkpoint (Phase 6 F7).

### 8.3 Trusted-Origin guard on user administration (P8.6 Task 01)

The three state-changing user-administration routes — `POST /users`,
`PATCH /users/{user_id}/role`, `POST /users/{user_id}/deactivate` — now apply the **same**
trusted-Origin guard as the other cookie-authenticated mutations
(`require_trusted_origin_for_mutations_dependency`, `src/api_login.py`): when the request
presents the session cookie, exactly one `Origin` header must canonicalise to an exact
member of `ATTENDANCE_TRUSTED_ORIGINS`, otherwise the request is refused with the
sanitized `403 ORIGIN_NOT_ALLOWED` before any service work. The guard is listed after the
`users:manage` dependency, so a missing or unusable session still answers `401` and a
non-Admin still answers `403 PERMISSION_DENIED`. `GET /users` is read-only and carries no
guard. `SOURCE-VERIFIED`; `TEST-VERIFIED` (`tests/test_api_user.py`, CSRF section).

Remaining limitations of this defence — stated, not repaired:

- `SameSite=Lax` on the session cookie is still evaluated per **site** (scheme plus
  registrable domain), not per origin or port, so it never separates two origins of the
  same site. The Origin guard compares the actual origin and is the control that does.
- There is still **no CSRF token**, double-submit cookie or equivalent anywhere in the
  API. The defence is Origin-based: a request that presents no `Origin` at all is
  decided by authentication alone. That is not a CSRF vector for a cookie-less client
  (there is no ambient credential to abuse), and a cookie-carrying browser request
  includes `Origin`; it is still why the guard is not a general-purpose CSRF token.
- The dashboard BFF does not proxy these routes (§8.4), so no current browser flow
  depends on the guard. It protects any client that calls the API origin directly; the
  BFF allowlist constrains the dashboard, not the backend.

---

## 9. Audit and persistence behaviour relevant to API operations

### 9.1 Mandatory audit for mutations

Audited mutations (`POST /employees`, `PATCH /employees/{id}`,
`POST /employees/{id}/deactivate`, `POST /attendance/{id}/checkout`, and the three
state-changing user-administration routes) write a **durable intent before any business
work** and a **correlated result afterwards**:

- intent cannot be written (restricted subsystem, uninitializable, or an unrepresentable
  target) → `503 AUDIT_UNAVAILABLE`, and the mutation is **not attempted**;
- an applied result records status and, for check-out, the `journal_event_id`;
- a refused business operation records the mapped reason
  (`EMPLOYEE_INVALID`, `EMPLOYEE_EXISTS`, `EMPLOYEE_NOT_FOUND`, `EMPLOYEE_INACTIVE`,
  `NO_OPEN_SESSION`, `CHECKOUT_COOLDOWN`, `VALIDATION_FAILED`, …);
- an unexpected database-shaped failure is recorded as unknown and answered with the
  sanitized uncertainty message, never with a success;
- a failed result write after a possible mutation raises `AUDIT_RESULT_UNCERTAIN`
  (`503`) and is never retried automatically.

`SOURCE-VERIFIED`; `TEST-VERIFIED`
(`tests/test_audit_failure_regression.py` covers the durable-intent/later-write refusal).

### 9.2 Best-effort audit

`auth.login`, `auth.logout` and `authz.denied` are written **best-effort**: a restricted
or failing audit subsystem never changes the HTTP outcome of those requests.
`SOURCE-VERIFIED`.

### 9.3 What is persisted where

- **Employees and users** live in PostgreSQL, accessed through repositories that open a
  connection per operation. `src/api.py` imports no driver at import time; production
  services are constructed on the first request. `SOURCE-VERIFIED`.
- **Attendance** is an append-only JSONL journal (schema-versioned), read for
  `GET /attendance` and appended for check-out; a corrupt journal is reported as `503`,
  never as an empty list. The journal's location comes from `settings`/`DATA_DIR`; see
  [`CONFIGURATION_AND_LIMITATIONS.md`](CONFIGURATION_AND_LIMITATIONS.md) §3 and
  [`OPERATIONS_RUNBOOK.md`](OPERATIONS_RUNBOOK.md) §7. `SOURCE-VERIFIED`.
- **Audit** is a separate hash-chained JSONL journal. Fresh-install rotation requires an
  existing `<audit>/archive/` directory — **F-P83-01, Medium, `OPEN FINDING`**; the
  reproduction and the manual prerequisite are in
  [`OPERATIONS_RUNBOOK.md`](OPERATIONS_RUNBOOK.md) §7.4.
- The API never logs a body, cookie, token or payload; logging is request-ID and
  sanitized-stage based. `SOURCE-VERIFIED`.

---

## 10. Known API limitations and unverified behaviour

Every item below is retained as recorded. Nothing here is closed, downgraded or
reinterpreted by this document.

| Item | Severity / state | API relevance |
|---|---|---|
| **F-P83-01** — fresh-install audit rotation fails (`Category: UNAVAILABLE`, exit 2) unless `<audit>/archive/` exists | Medium, **`OPEN FINDING`** | Any audited mutation depends on the audit journal being writable; the first seal cannot succeed until the operator creates the directory |
| **F-P83-02** — full PostgreSQL-backed serving startup and database-backed HTTP validation not completed | Low, **`OPEN FINDING`** | The health endpoint, a protected `401` and controlled shutdown on a real server are unproven |
| **F-P82-03** — transitive OpenCV (`cv2`) import | Informational, **`OPEN FINDING`** | Does not change the HTTP contract; recorded for dependency visibility |
| **Phase 6 F1** — two residual sessions from earlier checkpoints | retained | Session hygiene, not endpoint behaviour |
| **Phase 6 F2** — logout replay not verified | retained | `204` and revocation were confirmed; the replay request was never issued |
| **Phase 6 F3** — one failing automated test (`test_cli_refuses_a_wrong_target_before_connecting`, guard reports `target_forbidden_database` instead of `target_database_mismatch`) | retained | Tooling guard, not an API endpoint; the guard still fails closed |
| **Phase 6 F4** — attendance lifecycle untested | retained | Operator check-in and check-out routes exist and have offline tests; live end-to-end lifecycle verification remains separate |
| **Phase 6 F5** — biometric recognition unverified | retained | Recognition feeds attendance, not an endpoint contract |
| **Phase 6 F6** — non-Admin runtime RBAC untested | retained | Only `Admin` was exercised at runtime; `HR Manager`, `Operator` and `Auditor` behaviour is unverified |
| **Phase 6 F7** — authenticated forged-`Origin` not re-tested | retained | The guard is source-verified; the authenticated case was not repeated |
| CSRF on the three user-administration mutations | **`OPEN FINDING`** (retained) | §8.3 |
| Liveness calibration | `INCONCLUSIVE`, stage disabled by default | No API surface exposes liveness results |
| End-to-end latency / p99 | `INCONCLUSIVE` | No latency guarantee is stated or measured for any endpoint |
| Deployment CORS / TLS / reverse proxy | `NOT VERIFIED` | The service sends no CORS headers; behaviour behind a proxy was never validated |
| Live attendance lifecycle and biometric recognition | `NOT VERIFIED` | Operator check-in/check-out route tests are offline; live end-to-end lifecycle and biometric validation remain unverified |
| Interactive documentation | absent by design | `docs_url`/`redoc_url`/`openapi_url` are `None`; no schema endpoint exists |
| `event_payload` docstring | source/documentation mismatch | Docstring says five fields; the implementation returns four (§5.4) |
| Login throttle | process-local | 5 attempts / 15 minutes per username, not coordinated across processes |
| `audit:read` permission | unused by any route | Granted to `Auditor`, no endpoint requires it |
| Database-backed serving | `NOT VERIFIED` | See F-P83-02; `P8.3 EXECUTED` covered config and synthetic recovery only |

---

## 11. Related documentation and evidence

- [`CONFIGURATION_AND_LIMITATIONS.md`](CONFIGURATION_AND_LIMITATIONS.md) — environment
  variables, session constants, trusted origins, findings register.
- [`OPERATIONS_RUNBOOK.md`](OPERATIONS_RUNBOOK.md) — start/stop, migrations, audit
  operations, backup/restore, troubleshooting.
- [`../ARCHITECTURE.md`](../ARCHITECTURE.md) — system architecture and decisions.
- [`../DB_DESIGN.md`](../DB_DESIGN.md) — schema design.
- [`AUDIT_JOURNAL_DESIGN.md`](AUDIT_JOURNAL_DESIGN.md) — audit record design.
- [`PHASE6_DOCKER_DEPLOYMENT.md`](PHASE6_DOCKER_DEPLOYMENT.md) — deployment topology and
  the runtime validation record.
- [`P8_2_SECURITY_AND_RELIABILITY_ACCEPTANCE_REPORT.md`](P8_2_SECURITY_AND_RELIABILITY_ACCEPTANCE_REPORT.md)
  — security/reliability evidence, including the audit fail-closed traceability review.
- [`P8_3_CLEAN_DEPLOYMENT_AND_RECOVERY_REPORT.md`](P8_3_CLEAN_DEPLOYMENT_AND_RECOVERY_REPORT.md)
  — config/DSN refusal and recovery evidence.
- [`PHASE_OWNER_ACCEPTANCE_LEDGER.md`](PHASE_OWNER_ACCEPTANCE_LEDGER.md) — owner
  acceptance records and retained limitations.
- [`README.md`](README.md) — documentation index.
- Implementation: `src/api.py`, `src/api_auth.py`, `src/api_login.py`,
  `src/api_logout.py`, `src/api_me.py`, `src/api_user.py`, `src/authz.py`,
  `src/api_service.py`, `src/api_cookies.py`, `src/api_request_context.py`,
  `src/config.py`.
- Tests: `tests/test_api.py`, `tests/test_api_endpoints.py`, `tests/test_api_login.py`,
  `tests/test_api_logout.py`, `tests/test_api_me.py`, `tests/test_api_user.py`,
  `tests/test_api_rbac.py`, `tests/test_api_mutation_origin.py`,
  `tests/test_api_cookies.py`, `tests/test_api_audit.py`, `tests/test_authz.py`,
  `tests/test_user_service.py`, `tests/test_audit_failure_regression.py`.
