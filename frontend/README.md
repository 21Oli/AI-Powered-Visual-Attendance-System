# Frontend — Phase 4 dashboard

Next.js 16 (App Router) + TypeScript + CSS Modules dashboard for the
AI-Powered Visual Attendance System.

**Status: Phase 4 accepted for its documented scope; Phase 5 added authentication
and role-aware UI; Phase 6 added the container path.** The four dashboard screens
(Overview, Employees, Attendance, System Status) are functional, and every
dashboard route now sits behind a sign-in screen with role-aware navigation
(`docs/P5_7_FRONTEND_AUTHENTICATION.md`, `docs/P5_8_ROLE_AWARE_UI_SECURITY.md`).
System Status reports backend API **liveness only**, and the screen says so.
Acceptance status for every phase is recorded in
`docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md`; this document does not restate it.

**No authenticated end-to-end dashboard flow has been validated.** The backend's
startup gate requires PostgreSQL, and P8.3 could not complete PostgreSQL-backed
serving validation, so every proxy, authentication, session and Overview check
described below was exercised with mocked responses, development fixtures or a
backend that was not serving. No browser was driven and no deployment was
performed or validated. Nothing here is a production-readiness claim.

---

## Requirements

| Tool | Version used |
|---|---|
| Node.js | v24.21.0 (minimum declared: `>=20.9.0`) |
| npm | 11.19.0 |

## Install and run

```bash
cd frontend
npm ci            # reproducible install from package-lock.json
npm run dev       # http://localhost:3000 → /overview, or /login when signed out
```

### Backend configuration (server-only)

The Overview reads through the same-origin proxy, which needs one **server-side**
variable:

```bash
# frontend/.env.local  (git-ignored — never commit it)
BACKEND_BASE_URL=http://127.0.0.1:8000
```

Rules the code enforces:

* `BACKEND_BASE_URL` is read only by the Route Handler. There is no
  `NEXT_PUBLIC_BACKEND_BASE_URL` anywhere, and the browser never receives the
  value.
* It must be an absolute `http(s)` **origin**: credentials, query, fragment and
  path are refused, and an invalid or missing value produces a sanitized
  `503 BACKEND_NOT_CONFIGURED` / `BACKEND_CONFIGURATION_INVALID` instead of a
  guessed destination.
* Without it, the Overview shows a real unavailable state — never fixture data.

**Backend-side configuration (not a frontend variable).** The FastAPI backend must
list this dashboard's origin in `ATTENDANCE_TRUSTED_ORIGINS`. The same-origin BFF
forwards the browser's `Origin` unchanged, and the backend refuses login, logout
and the cookie-authenticated mutations from an origin it does not trust with
`403 ORIGIN_NOT_ALLOWED`. A dashboard served from an origin missing from that list
can therefore load but cannot sign in. The list is backend configuration — never
a `NEXT_PUBLIC_*` value, and it is never exposed to the browser.

### Development fixtures (optional)

Offline UI work uses synthetic data that can only be enabled on the server in a
development build:

```bash
# frontend/.env.local
DASHBOARD_DATA_MODE=fixtures
```

* Requires **both** `NODE_ENV === "development"` and the exact
  `DASHBOARD_DATA_MODE=fixtures` value; in a production build fixture mode is
  impossible whatever the variable says.
* The Overview shows a persistent `FIXTURE DATA — DEVELOPMENT ONLY` banner, and
  the data source kind is passed from the server so the UI can label it.
* There is **no** fallback path from a failed live request to fixtures: a failing
  backend yields an error state.
* Remove the variable (or set it to anything else) to return to the live proxy.

## Scripts

| Script | Command | Purpose |
|---|---|---|
| `dev` | `next dev` | development server |
| `build` | `next build` | production build |
| `start` | `next start` | serve the production build |
| `lint` | `eslint .` | ESLint flat config |
| `typecheck` | `tsc --noEmit` | strict TypeScript |
| `test` | `vitest run` | unit, proxy and component tests |
| `test:watch` | `vitest` | watch mode |

## Routes

| Route | Area | State |
|---|---|---|
| `/` | — | redirects to `/overview` |
| `/login` | Sign in | **functional** — username/password form; the only route outside the authenticated shell |
| `/overview` | Overview | **functional** (dynamic) |
| `/employees` | Employees | **functional** (client component) |
| `/attendance` | Attendance | **functional** — read-only journal + operator check-out (dynamic) |
| `/system-status` | System Status | **functional** — backend API health (dynamic) |
| `/api/v1/backend/[...path]` | — | **BFF proxy** (dynamic, server-only) |
| `/api/v1/auth/[action]` | — | **BFF auth boundary** (dynamic, server-only) — `login`, `me`, `logout` |
| any other path | — | `not-found` |

Every dashboard route is wrapped by `RequireAuth` (a client-side guard; see
"Authentication and authorization"), and pages whose data needs a permission are
additionally wrapped by `RequirePermission`.

## API architecture

```text
Browser
  │  same-origin fetch only: no backend origin, no token, no credential in the bundle
  ▼
AuthProvider (client)  ─┬─► /api/v1/auth/{login,me,logout}   auth BFF
  │                     │
  ▼                     ▼
Overview / Employees / Attendance (client components)
  ▼
src/lib/api/client.ts        typed JSON transport, response validation
  ▼
/api/v1/backend/[...path]    Route Handler: allowlist + policy
  ▼
BACKEND_BASE_URL             server-only env
  ▼
FastAPI (loopback)  →  PostgreSQL / JSONL journal
```

The browser never learns `BACKEND_BASE_URL` and never holds a token: the
credential is the backend's `va_session` cookie, which the browser attaches to
`/api/v1/...` requests on its own and the BFF forwards unchanged.

| Module | Responsibility |
|---|---|
| `src/lib/api/types.ts` | response interfaces + `parse*` runtime validators |
| `src/lib/api/errors.ts` | `ApiError` (`network` / `http` / `malformed` / `unknown`) |
| `src/lib/api/client.ts` | single URL builder, fetch, JSON + envelope parsing |
| `src/lib/api/employees.ts` | keyset paging, full-collection walk |
| `src/lib/api/attendance.ts` | the whole journal (the API has no paging) |
| `src/lib/api/health.ts` | `GET /api/v1/health` with a documented 8-second timeout |
| `src/lib/attendance/journal.ts` | append-ordered fold and the shared session-state derivation |
| `src/lib/attendance/filters.ts` | the four attendance filters as one pure function |
| `src/lib/attendance/pagination.ts` | client-side paging over the filtered events |
| `src/lib/attendance/format.ts` | UTC timestamps, `Unknown` / `Unavailable` labels |
| `src/lib/attendance/summary.ts` | journal counts and the UTC days present |
| `src/lib/attendance/errors.ts` | checkout failure classification (P4.6.3, used by the check-out panel) |
| `src/lib/attendance/checkout.ts` | check-out eligibility matrix and operator-facing failure copy |
| `src/components/attendance/` | journal view, table, filters, pagination, check-out panel |
| `src/components/system-status/` | backend API health screen |
| `src/lib/api/data-source.ts` | live vs fixture source, resolved server-side |
| `src/lib/dashboard/overview.ts` | pure metric calculations |
| `src/lib/server/proxy.ts` | allowlist, id/query validation, upstream URL |
| `src/lib/employees/validation.ts` | employee-ID rule (delegates to the proxy's `isSafeEmployeeId`) and name rule |
| `src/lib/employees/format.ts` | UTC calendar date and status labels |
| `src/lib/employees/errors.ts` | API failure → employee form field mapping |
| `src/components/employees/` | directory, pagination, create form, detail/rename |
| `src/components/ui/` | `TextField`, `ConfirmDialog`, `StatusMessage` |
| `src/app/api/v1/backend/[...path]/route.ts` | thin Route Handler adapter |
| `src/app/api/v1/auth/[action]/route.ts` | the auth BFF boundary — same allowlist and transport |
| `src/app/login/page.tsx` | the sign-in route (outside the dashboard group) |
| `src/lib/api/auth.ts` | `login`, `logout` and `/me` calls; never touches the token |
| `src/lib/auth/AuthProvider.tsx` | session state: `loading`, `authenticated`, `unauthenticated`, `error` |
| `src/lib/auth/useAuthorization.ts` | `ready` / `can(permission)` for the signed-in role |
| `src/lib/auth/paths.ts` | `loginPathFor` / `safeReturnPath` — the only source of redirect targets |
| `src/lib/auth/session-events.ts` | one-way notice that a protected request answered `401` |
| `src/lib/authz/permissions.ts` | presentation-layer mirror of the backend matrix (not enforcement) |
| `src/lib/navigation.ts` | `NAV_ITEMS` with the permission each area requires |
| `src/components/auth/` | `RequireAuth`, `RequirePermission`, `LoginForm`, `UserMenu`, status screens |

### BFF allowlist (12 rules)

Exactly twelve method/path pairs — the health, employee and attendance routes
(nine) plus the three authentication routes — and nothing else is reachable
through either BFF entry point. There is no wildcard, no arbitrary method and no
client-supplied upstream URL anywhere in the table (`src/lib/server/proxy.ts`,
`ROUTE_RULES`).

| Method | Path | `va_session` forwarded | `Origin` forwarded | `Set-Cookie` returned | Body accepted |
|---|---|---|---|---|---|
| `GET` | `/api/v1/health` | no | no | no | no |
| `POST` | `/api/v1/auth/login` | no (none yet) | yes | yes | yes |
| `GET` | `/api/v1/auth/me` | yes | no | no | no |
| `POST` | `/api/v1/auth/logout` | yes | yes | yes | no |
| `POST` | `/api/v1/employees` | yes | yes | no | yes |
| `GET` | `/api/v1/employees` | yes | no | no | no |
| `GET` | `/api/v1/employees/{employee_id}` | yes | no | no | no |
| `PATCH` | `/api/v1/employees/{employee_id}` | yes | yes | no | yes |
| `POST` | `/api/v1/employees/{employee_id}/deactivate` | yes | yes | no | no |
| `GET` | `/api/v1/attendance` | yes | no | no | no |
| `POST` | `/api/v1/attendance/{employee_id}/check-in` | yes | yes | no | no |
| `POST` | `/api/v1/attendance/{employee_id}/checkout` | yes | yes | no | no |

The backend's four user-administration routes (`/api/v1/users...`) are **not** in
this table: the dashboard has no user-management screen and cannot reach them.

Security behaviour:

* **No client-chosen destination.** The upstream URL is rebuilt from the matched
  route plus the validated base origin, so a query or header cannot redirect it.
* **Identifier safety.** A segment must be non-empty, ≤128 chars, trimmed, not
  `.`/`..`, and free of `/`, `\`, `?`, `#`, `%` and control characters; it is
  re-encoded exactly once when forwarded.
* **Query policy.** Only `after` and `limit` are accepted, and only on the
  employee list; `limit` must be a positive integer ≤ 4 digits. Every other
  route rejects any query parameter.
* **Body policy.** A body is forwarded only where the matched rule allows one —
  `POST /auth/login`, `POST /employees` and `PATCH /employees/{id}` — capped at
  4 KiB (`PROXY_MAX_BODY_BYTES`), with a larger body refused as
  `413 PROXY_REQUEST_INVALID`. Check-in, checkout, logout and every other route
  forward no body even if one is supplied.
* **Redirects are never followed** (`redirect: "manual"`); a 3xx becomes
  `502 BACKEND_REDIRECT_REFUSED`, so traffic cannot leave the trusted origin.
* **Failures are sanitized**: `502 BACKEND_UNAVAILABLE`, `504 BACKEND_TIMEOUT`,
  `502 BACKEND_EMPTY_RESPONSE`, `500 PROXY_INTERNAL_ERROR` — no upstream URL,
  stack trace, driver message or payload is returned or logged.
* **Auth-aware prefix (CP6b-R).** The BFF lives at `/api/v1/backend/...` because
  the session cookie is issued with `Path=/api/v1`: the browser only attaches it
  to `/api/v1/...` requests, so a prefix outside it could never be
  authenticated. The cookie path is not widened to make a proxy path work.
* **Session forwarding.** The `va_session` cookie is forwarded — extracted and
  syntax-checked, never logged, never persisted, never put in a query or a
  response body — only on the ten rules that can carry an ambient credential:
  the employee and attendance routes plus `/api/v1/auth/me` and
  `/api/v1/auth/logout`. Login (there is no session yet) and the public health
  route never receive it. The allowlist is matched *before* the header is
  attached, the destination stays the fixed server-only origin, and no client
  header (`Origin` excepted on the seven rules above) is passed through. The
  backend still validates the
  session and decides RBAC: a missing, malformed or stale cookie is forwarded as
  no cookie at all and the backend's own `401`/`403` is preserved.
* **Origin forwarding (CP6b-R2).** The browser's `Origin` is forwarded
  unchanged on exactly seven rules — `POST /api/v1/auth/login`,
  `POST /api/v1/auth/logout`, `POST /api/v1/employees`,
  `PATCH /api/v1/employees/{id}`, `POST /api/v1/employees/{id}/deactivate`,
  `POST /api/v1/attendance/{id}/check-in` and
  `POST /api/v1/attendance/{id}/checkout` — so the backend's trusted-origin
  guard (the CSRF check) can require exactly one trusted origin end-to-end.
  It is never synthesised: an absent `Origin` stays absent and the backend
  fails closed with `403 ORIGIN_NOT_ALLOWED`. Safe reads, `/me`, the public
  health route and arbitrary routes never receive it, and the allowlist match
  happens before any header is attached, so a non-approved path cannot get it.
* **No CORS headers** are added and no data is cached (`cache-control: no-store`).

## Authentication and authorization

### Sign-in flow

```text
1. An unauthenticated visitor opens any dashboard route.
2. RequireAuth asks GET /api/v1/auth/me through the BFF.
3. 401  → redirect once to /login?next=<validated dashboard path>.
   network/5xx → "session could not be verified" screen with a retry (no redirect).
4. The form POSTs {username, password} to /api/v1/auth/login (BFF).
   The backend answers 200 with identity only; the browser applies the
   va_session cookie from Set-Cookie (the app never sees the token).
5. AuthProvider re-reads /me, then renders the requested route.
6. Sign out POSTs /api/v1/auth/logout (204), the cookie is cleared, and the
   provider returns to `unauthenticated`.
```

### Session state (`AuthProvider`)

| State | Meaning | UI |
|---|---|---|
| `loading` | `/me` in flight (or being re-read after sign-in) | status screen, protected content never rendered |
| `authenticated` | `/me` returned the four identity fields | the dashboard shell |
| `unauthenticated` | `/me` answered `401`, or sign-out succeeded | redirect to `/login?next=…` |
| `error` | `/me` could not be verified (network, `503`, malformed body) | retry screen — a network failure is never treated as "signed out" |

Duplicate `/me` requests are suppressed by an in-flight guard (which also covers
React StrictMode's double effect). The expiry notice appears only when this tab
already held a session: a `401` on a cold load cannot distinguish "never signed
in" from "session since expired", and the backend deliberately answers both
identically.

### Response handling

* **`401 AUTHENTICATION_REQUIRED`** — the session was rejected. A protected data
  request publishes a one-way notice (`session-events`), the provider transitions
  to `unauthenticated`, and `RequireAuth` redirects once to
  `/login?next=<current path>`. Login and `/me` are excluded from that wiring
  because their own provider owns the outcome. A `401` is never inferred from a
  network failure.
* **`403 PERMISSION_DENIED`** — the session is valid but the role lacks the
  permission. The UI shows an access-denied state with the sanitized message and
  does not offer a retry (retrying cannot change a role). `403 ORIGIN_NOT_ALLOWED`
  from the backend is reported as a configuration problem, not a credentials
  problem: the dashboard's origin is missing from `ATTENDANCE_TRUSTED_ORIGINS`.
* **Anything else** — sanitized proxy codes (`502 BACKEND_UNAVAILABLE`,
  `504 BACKEND_TIMEOUT`, `413 PROXY_REQUEST_INVALID`, …) surface unchanged, with
  no upstream URL, stack trace or payload.

### Role-aware navigation

`NAV_ITEMS` (`src/lib/navigation.ts`) carries the permission each area's data
requires, and `visibleNavItems(role)` filters it with the presentation mirror in
`src/lib/authz/permissions.ts`:

| Area | Permission required |
|---|---|
| `/overview` | `attendance:read` |
| `/employees` | `employees:read` |
| `/attendance` | `attendance:read` |
| `/system-status` | none — any signed-in role |

`RequirePermission` keeps a restricted page from rendering a shell full of
refused requests. The mirror grants exactly the backend matrix: **Admin** all
nine permissions; **HR Manager** `employees:read`, `employees:create`,
`employees:update`, `attendance:read`, `attendance:check_in`,
`attendance:checkout`; **Operator** `employees:read`, `attendance:read`,
`attendance:check_in`, `attendance:checkout`; **Auditor** `employees:read`,
`attendance:read`, `audit:read`. An unresolved or unknown role
sees only the entries that need no permission.

### Security properties and their limits

* **The token is never in JavaScript.** It exists only in the backend's
  `HttpOnly` cookie (`Path=/api/v1`, `SameSite=Lax`, no `Domain`); nothing is
  written to `localStorage`, `sessionStorage`, IndexedDB or a readable cookie,
  and no token appears in a response body.
* **The BFF is an allowlist, not an open proxy.** See "BFF allowlist" above.
* **Redirects cannot leave the dashboard.** `safeReturnPath` accepts only a
  path rooted at `/` belonging to `NAV_ITEMS`, refuses `//host`, `\\`, `.`/`..`,
  control characters and `/login` itself, and preserves only the query string.
* **The client guard is not the security boundary.** It is client-side because
  the cookie's `Path=/api/v1` means a Next.js middleware or server component
  cannot see the session at all; widening the cookie path to enable a server
  guard was rejected. Every protected request is authorized by the FastAPI
  backend, which remains the single authority; a wrong entry in the permission
  mirror can only change what the UI offers.
* **Not validated end-to-end.** No authenticated dashboard flow has been
  exercised against a serving backend (P8.3 could not complete PostgreSQL-backed
  serving validation), and non-Admin roles have not been exercised at runtime
  (Phase 6 finding F6).

## Overview metric definitions

| Metric | Derivation |
|---|---|
| **Total employees** | Every keyset page is fetched (`limit=100`, following `next_after` until `null`) and the records counted. The response `count` is only the page length, so it is never treated as a total. |
| **Active employees** | The same records, counted where `is_active === true`. Nothing else implies activity. |
| **Events today (UTC)** | Journal events whose `occurred_at` falls on the current **UTC** calendar day. Labelled `(UTC)` because it is not the viewer's local day. |
| **Open sessions** | The journal is folded to one latest event per employee by `(occurred_at, journal position)`; an employee counts when that event is `check_in`. Ties go to the later journal position, matching the backend's own rule. |
| **Journal integrity** | `incomplete_trailing_record` from the attendance response, surfaced as a warning. The journal is never repaired or rewritten. |

Deliberately absent: attendance rate, trends, accuracy, productivity scores,
predictions, rankings, charts. The API exposes journal events and employee
records; nothing else is invented.

Pagination safeguards: a repeated cursor throws `PAGINATION_CURSOR_REPEATED` and
an over-long walk throws `PAGINATION_LIMIT_REACHED`, so a partial collection is
never displayed as a total. An unreadable page fails the whole metric.

## States

* **Loading** — each card shows `Loading…`; a `role="status"` region announces it.
* **Empty** — real zeroes with an explanation ("No employees are registered yet").
* **Error** — a labelled panel with the sanitized message, the API code and a
  keyboard-operable **Retry**; the header also offers **Refresh**.
* **Partial failure** — employees and attendance load independently, so one
  failing section shows `Unavailable` while the other still reports real values.
* **Fixture** — persistent `FIXTURE DATA — DEVELOPMENT ONLY` banner.
* **Torn journal** — `incomplete_trailing_record: true` shows a visible warning
  that the journal may end with an incomplete record; nothing is repaired,
  rewritten or truncated.

## Attendance screen (P4.6.4)

Journal at `/attendance`, read-only except for one confirmed action: the
operator check-out described below. The history table has no mutation control and
nothing edits, inserts or re-sorts an event.

* **Data flow** — `createOverviewSource(dataSourceKind)` loads the journal and
the whole employee directory concurrently via `Promise.allSettled`; the directory
walk follows `next_after` until `null`. An `AbortController` and a request
counter drop stale responses, so a slow refresh cannot overwrite a newer one.
Both resources report independently: one failing never hides the other.
* **Name resolution** — each event shows `full_name` plus the `employee_id`. An id
missing from a complete directory reads `Unknown employee`; when the directory
failed, the cell reads `Employee details unavailable` beside the id. Names are
never inferred.
* **Table** — Employee, Employee ID, Event, Timestamp (UTC), Session, in journal
append order (never sorted by timestamp). Timestamps render as
`YYYY-MM-DD HH:MM:SS UTC`; an unreadable one reads `Unavailable`; an unknown type
stays visible as `Unknown type (…)`. Session is the employee's *current* derived
state from the shared fold (latest valid timestamp, ties to the later journal
position), not a separate session per row.
* **Filters** — UTC day, event type, employee and session status, composed by the
pure `filterAttendanceEvents`; `Reset filters` restores the defaults. Undated
records stay visible under `All dates`, and the employee filter is disabled and
explained when the directory is unavailable instead of looking complete.
* **Pagination** — client-side, 20 rows by default with 10/20/50/100 selectable,
reset to page 1 on a filter or size change and clamped when the result shrinks.
The journal is fetched once; paging issues no further attendance request and
never implies server-side paging.
* **Operator checkout (P4.6.5)** — a panel offers one `Check out` action per
  employee, and only when every rule holds: the journal and the whole register
  loaded, the id resolved and proxy-addressable, the employee active, the shared
  fold giving `open`, live data (never fixtures) and no request already in
  flight. Every other case shows the reason instead of a dead control. The
  confirmation dialog names the employee and id, states that this is an
  operator-authorized check-out that records an event, gives the service's
  configured cooldown (300 seconds by default, authoritative on the backend) and
  says the dashboard cannot undo it. Confirm sends exactly one bodyless POST
  through the existing proxy via `checkoutEmployee`; Cancel, Escape and the
  pending state behave as the shared dialog already does. Success is shown only
  after the service confirms, then the journal and register reload, so the
  session reads Closed only because the refreshed journal says so.
* **Checkout failures** — `classifyCheckoutError` drives distinct copy for
  `EMPLOYEE_NOT_FOUND`, the three `CHECKOUT_REJECTED` reasons,
  `PERSISTENCE_REJECTED`, `PERSISTENCE_UNCONFIRMED`, `ATTENDANCE_UNAVAILABLE`,
  `DATABASE_UNAVAILABLE`, transport/proxy failures and malformed successes. A
  `503 PERSISTENCE_UNCONFIRMED` is reported as **uncertain** — the event may or
  may not be recorded — is never retried, never shown as success or as a
  definite failure, and offers an explicit journal refresh for verification.
  Fixture mode has no action at all and never mutates a fixture record.
* **Fixtures** — `fixtureAttendance` builds 25 synthetic events over three UTC days
for `FIX-001`…`FIX-006`, including an inactive employee with a historical open
session and one undated record. The gate is unchanged
(`NODE_ENV === "development"` **and** `DASHBOARD_DATA_MODE=fixtures`, resolved
server-side). A live failure never falls back to fixtures.

## System Status screen (P4.7)

`/system-status` asks one question: is the backend API process answering? It is
the only health check the dashboard performs.

* **Request** — `fetchHealth` (`src/lib/api/health.ts`) calls
  `GET /api/v1/health` through the same-origin proxy via `requestJson`, accepts
  exactly `{ "status": "ok" }`, and treats any other payload as malformed. It
  aborts after **8 seconds** with `AbortSignal.timeout`, combined with the
  caller's signal through `AbortSignal.any`, so a component unmount is not
  reported as a timeout.
* **States** — checking (announced with `role="status"`, Refresh disabled),
  healthy only after a validated response, unreachable backend, timeout,
  unexpected response (malformed JSON, wrong shape or unexpected HTTP status),
  and server error (5xx / sanitized proxy failures). Each failure shows its
  sanitized code and status, never a stack trace, origin or upstream payload, and
  a previous healthy result is never presented as the outcome of a failed check.
* **Refresh** — one manual action; a request in flight disables it, so duplicate
  checks cannot start. Nothing polls, retries or reconciles automatically.
* **Fixture mode** — disclosed with the usual banner, states that live backend
  health has not been checked, shows no status at all and sends no request.
* **Scope** — the endpoint is a liveness claim about the API process. The screen
  states that PostgreSQL/schema/migrations, cameras, recognition accuracy,
  biometric storage, authentication and deployment readiness are **not**
  verified, and no endpoint for them is called. `GET /api/v1/employees` remains
  the honest database probe.

## Structure

```text
frontend/src/
├── app/
│   ├── (dashboard)/{layout.tsx, overview/, employees/, attendance/, system-status/}
│   ├── login/page.tsx                        # sign-in route (outside the shell)
│   ├── api/v1/backend/[...path]/route.ts     # dashboard BFF proxy
│   ├── api/v1/auth/[action]/route.ts         # auth BFF boundary
│   ├── layout.tsx, page.tsx, loading.tsx, error.tsx, not-found.tsx, globals.css
├── components/
│   ├── auth/{RequireAuth,RequirePermission,LoginForm,UserMenu,AuthScreens} + CSS Modules
│   ├── attendance/{AttendanceView,AttendanceTable,AttendanceFilters,AttendancePagination,AttendanceCheckout} + CSS Modules
│   ├── system-status/SystemStatusView + CSS Module
│   ├── dashboard/{OverviewDashboard,MetricCard} + CSS Modules
│   ├── layout/{AppShell,Sidebar,Header,MobileNavigation,PagePlaceholder}
│   ├── icons/NavIcon.tsx
│   └── ui/{Button,ThemeToggle}
├── hooks/useTheme.ts
├── lib/
│   ├── api/{types,errors,client,auth,employees,attendance,health,data-source}.ts
│   ├── attendance/{journal,filters,pagination,format,summary,errors}.ts
│   ├── auth/{AuthProvider,useAuthorization,paths,messages,session-events}
│   ├── authz/permissions.ts
│   ├── dashboard/overview.ts
│   ├── fixtures/overview-fixtures.ts
│   ├── server/{proxy,handler}.ts
│   └── navigation.ts, theme.ts, themeStore.ts
└── tests/
```

## Employees screen (P4.5)

`/employees` is a client component that talks only to the same-origin proxy.

| Action | Request | Notes |
|---|---|---|
| List | `GET /api/v1/employees?limit=&after=` | keyset only; `limit` 1–100 |
| Create | `POST /api/v1/employees` | `employee_id`, `full_name`, `is_active: true`; never `created_at` |
| Detail | `GET /api/v1/employees/{employee_id}` | |
| Rename | `PATCH /api/v1/employees/{employee_id}` | `full_name` only |
| Deactivate | `POST /api/v1/employees/{employee_id}/deactivate` | no body; no reactivation endpoint exists |

**Employee-ID compatibility (owner-approved Option A).** The create form
validates `employee_id` with the proxy's own `isSafeEmployeeId`, imported rather
than copied, so the dashboard can never create an employee it cannot then
address. The value is submitted exactly as typed — no trimming, case folding or
other normalisation — and valid leading zeros, hyphens and mixed case are kept.
Records that already exist in the backend but violate the proxy policy stay
listed, with detail/rename/deactivate disabled and the reason shown; such an
operation is never attempted and never reported as successful.

**Keyset pagination.** `Next` follows `next_after`; `Previous` replays a
client-side cursor history, so nothing is re-scanned. Page sizes are 10/20/50/100
(the backend maximum is 100) and changing the size returns to the first page. A
full final page can be followed by a legitimate empty page, which is shown as
such with a button back. `count` is the page length and is never presented as a
total; there is no total, no search and no sorting, and no snapshot consistency
is claimed. Requests are abortable and tagged, so a stale response cannot replace
a newer page.

**Deactivation** sits behind a confirmation dialog that names the employee,
states that it cannot be undone through the dashboard (the API has no
reactivation endpoint), moves focus to Cancel, traps Tab, closes on Escape and
restores focus to the invoking button. Success appears only after the API
returns; the directory is then refetched and the row's status updated.

**Fixture limitation.** P4.5 adds no employee fixtures and this screen never
consults the fixture source: the development fixture gate is only used by the
Overview and Attendance screens, so a failing live employee request always
produces a distinguishable error state instead of synthetic records.

## Dependencies (exact pins)

Production: `next 16.4.6`, `react 19.3.1`, `react-dom 19.3.1`.

Development: `typescript 5.9.3`, `@types/node 24.19.2`, `@types/react 19.3.0`,
`@types/react-dom 19.3.0`, `eslint 10.14.0`, `eslint-config-next 16.4.6`,
`vitest 5.1.0`, `vite 8.3.8`, `jsdom 31.0.0`, `@testing-library/react 16.3.3`,
`@testing-library/dom 10.4.2`, `@testing-library/user-event 14.6.9`.

P4.4 added **no** dependency: no data-fetching, validation, charting, icon or
state library.

## Tests

```bash
npm run test
```

### Test evidence (P8.2 checkpoint, 2026-12-02)

| Scope | Result |
|---|---|
| Backend (`tests/`) | 2,574 executions — **2,569 passed, 5 skipped, 0 failures, 0 errors** |
| Frontend Vitest (this app) | **111 passed** — the four files executed by that checkpoint: `tests/proxy.test.ts`, `tests/auth-bff.test.ts`, `tests/auth-security.test.tsx`, `tests/authz-errors.test.tsx` |

These are the accepted **P8.2 Security and Reliability Acceptance** checkpoint
results (`docs/P8_2_SECURITY_AND_RELIABILITY_ACCEPTANCE_REPORT.md` §4/§7). They
are execution counts for that checkpoint's selected scope — **not** the current
complete test-suite size, and not a measurement taken at the time of this
document. The suite files listed below are the inventory; the number of tests
they contain today has not been re-measured in an accepted report.

Lint, typecheck and production build are outside the P8.2 checkpoint; the last
recorded run of all three as exit 0 is in
`docs/P5_9_PHASE5_FINAL_ACCEPTANCE.md` §10.

| Suite | Covers |
|---|---|
| `proxy.test.ts` | the 11 allowlist rules forwarded (including the three auth routes), unknown path/method refused, traversal and padded ids refused, query policy, body policy, session/Origin/Set-Cookie forwarding, status/envelope preservation, no redirect, 502/504 sanitized, config validation, no origin leak |
| `api-client.test.ts` | same-origin URLs, methods, envelope mapping (404/409/422/503), malformed JSON, wrong shape, network vs abort |
| `fixtures.test.ts` | off by default, dev+opt-in only, impossible in production, label, contract-shaped data, determinism, no silent fallback |
| `overview-metrics.test.ts` | multi-page totals, cursor loops, page failure, UTC boundaries, folding, ties, duplicates, undated/unclassified, integrity flag |
| `overview.test.tsx` | loading, live success, empty, fixture banner, integrity warning, independent failures, retry, keyboard refresh, no fabricated metrics, light theme |
| `employee-id.test.ts` | id rule: ordinary ids, leading zeros/hyphens/mixed case, empty, padded, >128 chars, `/ \\ % # ?`, `.`/`..`, control characters; date and status formatting |
| `employees-errors.test.ts` | `EMPLOYEE_EXISTS`, `body.`-prefixed field mapping, unmapped fields preserved, proxy 413, 503, network, rename 404 |
| `employees-api.test.ts` | create/detail/rename/deactivate methods, paths, bodies, parsing, error propagation |
| `employees-directory.test.tsx` | loading, empty, populated, unsupported ids, error/retry, next/previous, page size, empty final page, no total, stale responses |
| `employees-create.test.tsx` | required fields, unsupported id, success body, 409, 422 mapping, unmapped 422, proxy 413, network, cancel |
| `employees-rename.test.tsx` | detail load, whitespace name, rename body, 422/404/503, deactivate hand-off |
| `employees-deactivate.test.tsx` | confirmation required, cancel, Escape with focus restore, single POST, refresh, failure |
| `attendance-journal.test.ts` / `attendance-filters.test.ts` / `attendance-pagination.test.ts` | append-order folding, tie rule, undated/unclassified handling, all four filters, client-side paging |
| `attendance-display.test.ts` | UTC timestamp formatting, unreadable timestamps, unknown types, session labels, summary counts, UTC days |
| `attendance-page.test.tsx` | concurrent load and full directory walk, partial failures, stale responses, refresh, resolution, torn journal, filters, paging, fixture mode |
| `attendance-table.test.tsx` | append order, name/id resolution, unavailable directory, unknown type/timestamp, current session state, tie rule |
| `attendance-checkout-policy.test.ts` | eligibility matrix and failure copy, uncertainty handling, cooldown wording |
| `attendance-checkout-ui.test.tsx` | eligibility in the UI, dialog identity/cancel, single bodyless POST, duplicate prevention, success+refresh, every error classification, no fixture action |
| `health-api.test.ts` | same-origin health path, documented payload only, malformed JSON, HTTP error, network failure, timeout, caller abort not misclassified |
| `system-status.test.tsx` | loading, healthy only after a valid response, unreachable, timeout, unexpected payload/status, server error, refresh, duplicate prevention, unmount abort, fixture disclosure, scope list, landmarks |
| `routes.test.tsx` | root redirect and the functional Overview, Employees, Attendance and System Status routes |
| theme / tokens / navigation / shell suites | unchanged from P4.2–P4.3 |

Recorded on 2026-11-12 (Node v24.21.0, npm 11.19.0) — **before** the Phase 5
authentication routes existed, so it describes that checkpoint only:

| Check | Result |
|---|---|
| `npm ls --depth=0` | exit 0 — 15 packages, unchanged |
| `npm run lint` | exit 0, 0 problems |
| `npm run typecheck` | exit 0 |
| `npm run build` | exit 0 at that checkpoint (route list superseded by later phases) |

No dependency, lint or build measurement from a later checkpoint is restated
here; see `docs/P5_9_PHASE5_FINAL_ACCEPTANCE.md` §10 for the most recent recorded
run of those checks.

## Known limitations

* **No live integration has been verified.** The backend's G2+G8 startup gate
  requires PostgreSQL, so every Proxy and Overview check above uses mocked
  responses or development fixtures.
* No browser was driven; responsive layout and the proxy's real network path are
  covered by tests and static review only.
* The only write the dashboard performs is an operator check-out, and only for
  an active, resolved employee with an open session in live mode; there is no
  check-in, bulk, automatic or retried check-out.
* The System Status screen reports API **liveness** only. The health endpoint
  does not check PostgreSQL, schema or migrations, cameras, recognition,
  enrolment or deployment, and the page states that instead of inventing
  indicators. The browser timeout and the proxy timeout are both 8 seconds, so a
  hung backend may surface as either `HEALTH_TIMEOUT` or the proxy's
  `504 BACKEND_TIMEOUT`; both are reported as failures, neither as healthy.
* Check-out `PERSISTENCE_UNCONFIRMED` cannot be resolved by the dashboard: the
  operator must inspect the refreshed journal before acting again, and nothing
  in the UI reconciles a residual open session.
* No employee fixtures exist, so the Employees screen has no offline mode: with
  no backend it shows its error state.
* The Attendance screen downloads the whole journal on every load and paginates
  it in the browser, because the API has no attendance pagination; filters are
  client-side for the same reason. A large journal will eventually need a
  backend-side limit.
* Employee names come from walking every employee page; a directory too large to
  walk would need a server-side lookup.
* The session filter offers `All statuses`, `Open` and `Closed`. The shared
  filter contract has no `unknown` value, so events without a derivable state
  appear only under `All statuses` while the table still labels them `Unknown`.
* Attendance fixtures exist only in development; with no backend the live page
  shows its error state and never falls back to synthetic data.
* An employee identifier containing `%` cannot pass the proxy (documented
  defence against ambiguous encoding); ids are also limited to 128 characters.
* No production deployment has been performed or validated, and no production
  environment variable (`BACKEND_BASE_URL`) has been exercised outside local
  configuration.
* **No authenticated end-to-end flow has been validated.** Every session,
  permission and sign-out check uses mocked responses; the backend was not
  serving in the P8.3 checkpoint, so a real login → dashboard → check-out →
  logout sequence remains **UNTESTED**.
* **Non-Admin roles are unexercised at runtime.** The permission matrix and the
  navigation filter are unit-tested, but HR Manager, Operator and Auditor have
  never signed in against a running deployment (Phase 6 finding F6, still OPEN).
* **The client guard is UX, not a security boundary.** It exists because the
  session cookie is scoped to `Path=/api/v1` and is therefore invisible to a
  Next.js middleware or server component; authorization remains entirely the
  backend's decision.
* **Deployment CORS, TLS and reverse-proxy behaviour are unvalidated.** The
  backend emits no CORS headers and stays loopback-only outside the container
  path; nothing here has been exercised behind a real proxy or over TLS.
* **Login throttling is process-local** in the backend (after 5 failed attempts
  for one username inside a 15-minute window, further attempts are refused), so
  it does not coordinate across multiple API processes.
* **User administration is not proxied.** There is no dashboard screen for
  `/api/v1/users`, and the BFF allowlist does not reach those routes.
* **The expiry notice needs a prior session.** A first visit to `/login` after a
  cookie expired in another tab reads neutrally, because the backend answers the
  same `401` for "never signed in" and "session ended".

## Safety

No credential, DSN, token or secret is present in this app, and no secret is ever
sent to the browser. The session token is never read, stored or logged by this
app: it lives only in the backend's `HttpOnly` cookie. `BACKEND_BASE_URL` and
`DASHBOARD_DATA_MODE` are the only variables this app reads, and neither is
exposed with a `NEXT_PUBLIC_` prefix. No camera, photograph, embedding or
biometric data is accessed.
