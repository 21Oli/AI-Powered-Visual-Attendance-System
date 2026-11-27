# CP6-Final — Phase 6 Completion, Final Verification & Formal Evidence

**Project:** AI-Powered Visual Attendance System
**Checkpoint:** CP6-Final (final Phase 6 checkpoint)
**Repository:** `C:\Users\olibe\Desktop\AI-Powered-Visual-Attendance-System`
**Branch / HEAD:** `main` / `d88658baa01e72207a9b0ea22b5a662cba62290d`
**Database clock at final read:** `2026-11-27 15:16:59Z` (audit terminal record)
**Phase 6 formal decision:** **BLOCKED — PHASE 6 INCOMPLETE** (see §20)

---

## 1. Executive summary

This checkpoint re-established the deployed Phase 6 environment from scratch, verified every
boundary that can be exercised without an operator credential, and attempted the CP6b employee
lifecycle resume against the existing synthetic employee.

**What was verified at runtime in this checkpoint**

- Runtime identity is stable and healthy: backend `5e1cd0c7c954` (image `a1f12b8b370d…`), frontend
  `3373b039a865`, database `9e538e13d202`; all `healthy`, all `restarts=0`, start times unchanged
  from the accepted CP6b-Activation-E state.
- Database: PostgreSQL 16.16 reachable; schema ledger versions 1 and 2; exactly 1 employee, 1 user,
  6 sessions (4 revoked, 1 live, 1 expired-unrevoked).
- Audit chain: **PASS** before (`18` records, `1..18`, terminal `04de992a…`) and after
  (`19` records, `1..19`, terminal `a3ddeeb1…`), read-only, full-record-chain coverage.
- Deployment topology: database and backend publish **no host ports**; `database-net` is
  `internal: true`; the frontend is not attached to `database-net`; the backend is the only
  dual-homed container.
- Frontend/BFF: `/` → `307` to `/overview`; `/login` → `200 text/html`; `/api/v1/backend/api/v1/health`
  → `200 {"status":"ok"}` (15 bytes); unlisted and traversal paths → `404 PROXY_ROUTE_NOT_ALLOWED`.
- Authentication boundary: `GET /employees`, `GET /attendance`, `GET /auth/me` without a credential
  → `401 AUTHENTICATION_REQUIRED`; forged-`Origin` `POST /employees` without a credential → `401`
  (denied before the handler; no employee could be created).
- Storage: the attendance, embedding and model volumes are **mounted and empty**; the audit volume
  holds the single active journal segment (`audit.jsonl`, 19 records).

**What could not be verified, and why**

The lifecycle resume requires one authenticated session. The checkpoint's only permitted credential
source (the probe's own session) no longer exists — that was already accepted as BLOCKED at
CP6b-Session-Revocation. A new login is required, and the only non-interactive credential available in
the project, `ATTENDANCE_APP_PASSWORD` in `.env`, was **rejected once** with
`401 INVALID_CREDENTIALS` (correctly audited as sequence 19). Per the no-retry rule the authenticated
run stopped there: **no employee mutation of any kind was executed in this checkpoint**.

Consequences for acceptance: B1 (individual read) and the collection contract are backed by the
14:44 accepted evidence, but **B3 (rename) and B4 (deactivation) remain UNTESTED at runtime**, and the
collection list was never captured through the BFF with a valid session in this checkpoint. Because
employee update/deactivation are core Phase 6 lifecycle requirements, the formal decision cannot be
`ACCEPT` or `ACCEPT WITH FINDINGS`; it is `BLOCKED — PHASE 6 INCOMPLETE` with a single, precise
unblock (§20, §21).

Nothing was repaired, restarted, rebuilt, committed, or cleaned up. The two residual sessions,
including the live one, were left exactly as found, as required.

## 2. Checkpoint scope and authorization

Authorized: read-only preflight; repair **only** the probe's observation layer; resume the lifecycle
against the *existing* synthetic employee; boundary/auth/authorization/attendance verification with
existing identities only; audit and data verification after each mutation; final report. Git strictly
read-only; no source/config/Dockerfile/dependency/migration changes; no audit repair; no journal
cleanup; no container lifecycle operations.

Performed exactly that, with one consequential detail stated plainly: the checkpoint issued **one**
authentication request (login), it failed on the credential, and that failure is the only state
change this checkpoint left behind (audit record 19). It was not retried, and no substitution
credential was invented.

Not performed (and why):

| Not performed | Reason |
|---|---|
| B3 employee rename | No authenticated session could be obtained (credential source rejected once, no retry) |
| B4 employee deactivation | Same; also gated behind B3 by the checkpoint's own ordering rules |
| Employee collection capture with a session | Same |
| Attendance read with a session | Same |
| `POST /attendance/{id}/checkout` | No check-in route exists, so no legitimate open attendance event can exist (prohibited to fabricate) |
| Role-specific RBAC live tests | Only one active account exists (Admin); creating role fixtures is prohibited |
| Revocation of the residual live session | Its raw credential is unrecoverable; DB mutation prohibited (accepted BLOCKED at CP6b-Session-Revocation) |
| Running the automated test suite | Not authorized as a mutation-bearing run against the disposable test database; prior logs used instead (§15) |

Data protection and sanitization: no password, cookie, session token, digest, API key, biometric
sample or embedding value appears in this report or in any captured output. The probe's credential was
read from `.env` inside the process, used once, deleted, and asserted never to appear in captured
evidence (`credential_leaked_into_evidence=False`).

## 3. Preflight state

Discovered (not assumed) immediately before any request:

| Item | Value |
|---|---|
| Repository path | `C:\Users\olibe\Desktop\AI-Powered-Visual-Attendance-System` |
| Branch | `main` |
| HEAD | `d88658baa01e72207a9b0ea22b5a662cba62290d` — `Add employee lifecycle and runtime verification scripts` (2026-11-27 18:02:07 +0300) |
| `git status --porcelain` | `?? tmp/cp6b-activation/CP6b-Session-Revocation-report.md` (one untracked file) |
| Tracked modifications / staged | none / none |
| Working tree | clean except that single untracked report |
| Backend | `5e1cd0c7c954fba3…`, image `sha256:a1f12b8b370d32f…`, healthy, restarts 0, started `2026-11-27T14:23:21Z` |
| Frontend | `3373b039a8659fde…`, image `sha256:e7404eaaaf430b…`, healthy, restarts 0, started `2026-11-27T13:17:21Z` |
| Database | `9e538e13d2023abb…`, image `sha256:cd0e9518bda5f2…`, healthy, restarts 0, started `2026-11-27T13:02:42Z` |
| DB | PostgreSQL 16.16; tables `app_user`, `employee`, `schema_version`, `user_session` |
| Schema ledger | version 1 (`9e6ac6b5…`) and version 2 (`35bc00cd…`), both applied 2026-11-25 |
| Employees / users / sessions | 1 / 1 / 6 (4 revoked, 1 live, 1 expired-unrevoked) |
| Synthetic employee | `CP6B-SYN-20261127-01`, `CP6b Synthetic Test Employee`, `is_active = t`, `created_at 2026-11-27 14:44:55.019914+00` |
| Audit | **PASS**, 18 records, `1..18`, terminal `04de992aa4b5be7a…` |

Preflight conclusions: identity matched the accepted CP6b activation state (same container and image
IDs, same zero restarts, same data baseline), the audit chain was intact, and no stop condition from
§2 applied — so authorized testing could begin. The Git baseline was discovered as `d88658b`, not the
older `387daf18` noted in earlier checkpoints.

## 4. Git baseline and final Git state

**Baseline:** HEAD `d88658b…`, branch `main`, one untracked file
(`CP6b-Session-Revocation-report.md`), no tracked or staged modifications.

**Final:**

```
HEAD  d88658baa01e72207a9b0ea22b5a662cba62290d
branch main
?? tmp/cp6b-activation/CP6-Final-Report.md
?? tmp/cp6b-activation/CP6b-Session-Revocation-report.md
?? tmp/cp6b-activation/final_lifecycle_probe.py
```

The probe's run log (`final-lifecycle-probe.log`, 652 bytes) exists on disk but is matched by the
repository's existing `.gitignore` rule `*.log` (`.gitignore:46`), so it does not appear in
`git status`. HEAD, branch and the tracked tree are **unchanged**. No stage/commit/push/pull/fetch/reset/checkout/
switch/stash/clean/rebase occurred; the only new entries are this checkpoint's own evidence files.
Note for the reviewer: `tmp/cp6b-activation/` is **not** git-ignored, so these files are untracked but
visible to `git status` and would be committed by a later `git add -A`.

## 5. Runtime/container identity

| Container | Container ID | Image ID | Health | Restarts | Started |
|---|---|---|---|---|---|
| `attendance-backend` | `5e1cd0c7c954…` | `sha256:a1f12b8b370d…` | healthy | 0 | `2026-11-27T14:23:21.965Z` |
| `attendance-frontend` | `3373b039a865…` | `sha256:e7404eaaaf430b…` | healthy | 0 | `2026-11-27T13:17:21.667Z` |
| `attendance-db` | `9e538e13d202…` | `sha256:cd0e9518bda5f2…` | healthy | 0 | `2026-11-27T13:02:42.714Z` |

Preflight and final readings are identical field-for-field. The backend runs the image accepted at
CP6b-Activation-E (`a1f12b8b370d`), i.e. the image built with the committed `backend/Dockerfile` apt
layer for the OpenCV runtime libraries. Unrelated containers (`academic-assignment-helper-backend`,
`academic-assignment-helper-db`, `n8n`, two exited welcome images) were not touched.

## 6. Database baseline and final state

| Metric | Baseline (15:12Z) | Final (15:17Z) | Change |
|---|---|---|---|
| Connectivity | OK (PostgreSQL 16.16) | OK | none |
| Schema ledger | versions 1, 2 | versions 1, 2 | none |
| Employees | 1 | 1 | none |
| Users | 1 (`admin-001` / `admin` / `Admin` / active) | 1 (identical) | none |
| Sessions total | 6 | 6 | none |
| Revoked | 4 | 4 | none |
| Live | 1 | 1 | none |
| Expired-but-unrevoked | 1 | 1 | none |

The synthetic employee is byte-identical before and after:

```
CP6B-SYN-20261127-01 | CP6b Synthetic Test Employee | is_active=t | 2026-11-27 14:44:55.019914+00
```

The only row counts that changed anywhere in the system are in the audit journal (§7). No employee
was created, renamed, deactivated or deleted; no user, role or permission was touched.

## 7. Audit baseline and final verification

| Field | Baseline | Final |
|---|---|---|
| Verification | **PASS** | **PASS** |
| Journal | `/app/data/audit/audit.jsonl` (single active segment `2026-11-001`) | same file, same segment |
| Records | 18 | **19** |
| Global sequence | `1..18` | `1..19` |
| Terminal hash | `04de992aa4b5be7a…` | `a3ddeeb1f67d938d…` |
| Manifest entries / archived segments | 0 / 0 | 0 / 0 |
| Coverage | full-record-chain, no anchor-only, none unverified | same |
| Verifier side effects | "no journal, manifest or archive was modified or repaired" | same |

**Expected delta for this checkpoint: exactly one record — the denied login.**

Executed operations: one `POST /api/v1/auth/login` (denied) and nothing else. Observed delta: exactly
one record (`19 auth.login denied INVALID_CREDENTIALS 2026-11-27T15:16:59.132734Z`). No intent/result
pair, no employee event, no logout event. The delta therefore matches the executed operations
precisely, with **no unexplained events**.

Full sequence as it now stands (all 19, action/outcome only):

```
 1 first_admin.provision uncertain AWAITING_RESULT        11 employee.deactivate uncertain AWAITING_RESULT
 2 first_admin.provision success   OK                     12 employee.deactivate error     EMPLOYEE_NOT_FOUND
 3 auth.login            success   OK                     13 attendance.checkout uncertain AWAITING_RESULT
 4 auth.login            success   OK                     14 attendance.checkout error     EMPLOYEE_NOT_FOUND
 5 auth.logout           success   OK                     15 auth.logout          success   OK
 6 auth.login            success   OK                     16 auth.login            success   OK
 7 auth.login            denied    INVALID_CREDENTIALS    17 employee.create      uncertain AWAITING_RESULT
 8 auth.login            success   OK                     18 employee.create      success   OK
 9 auth.logout           success   OK                     19 auth.login            denied    INVALID_CREDENTIALS
10 auth.login            success   OK
```

Records 1–18 pre-date this checkpoint (provisioning, earlier checkpoints' logins/logouts, and the
CP6b lifecycle probe's `employee.create` intent/success at 14:44:54–55). Record 7 is an earlier
checkpoint's denied login. Record 19 is this checkpoint's single denied login.

## 8. Employee lifecycle results

**Status: BLOCKED at the authentication gate. No lifecycle mutation was executed.**

Evidence chain of what happened:

1. The new probe (`tmp/cp6b-activation/final_lifecycle_probe.py`) was written to repair the
   observation-layer defect that produced the CP6b `list_count=None ids=[]` false negative. It captures
   per request: status, content type, byte length, parsed JSON, top-level type, top-level keys,
   pagination fields (`count`, `limit`, `next_after`), a sanitized view and duration — and it raises
   `Stop` on any non-JSON or contract deviation instead of coercing to `{}`.
2. Its teardown is guaranteed by a `finally` block that logs out exactly once if (and only if) a
   session was created, including on `Stop` and on transport failure.
3. It read its only credential from `.env` (`ATTENDANCE_APP_PASSWORD`) without printing it, and sent a
   single `POST /api/v1/auth/login` through the BFF with the trusted `Origin`.
4. Result: `401`, body `{"error":{"code":"AUTHENTICATION_REQUIRED"}}` (84 bytes, JSON, object with key
   `error`), `set_cookie_attributes=[]`, no cookie issued. Audit recorded `auth.login denied
   INVALID_CREDENTIALS`.
5. The probe stopped, performed no teardown logout (no session existed), and reported
   `credential_leaked_into_evidence=False`.

Per-step status:

| Step | Requirement | Status | Evidence |
|---|---|---|---|
| B1 individual read | 200, 4 fields, correct ID/name/active | **UNTESTED this checkpoint** | Runtime-verified at 14:44:55 (`GET /employees/CP6B-SYN-…` → 200, four fields) per accepted CP6b evidence |
| B2 collection | 200, `{employees,count,limit,next_after}`, one row matching B1 | **UNVERIFIED at runtime via BFF** | Contract source-verified (`src/api.py` list route) and captured live payload from 17:54 (`{"employees":[…],"count":1,"limit":100,"next_after":null}`) fed through the probe's parser; no authenticated capture in this checkpoint |
| B3 rename | 200, name persisted, `employee_id`/`created_at`/`is_active` unchanged | **UNTESTED** | Contract source-verified (`PATCH` → `rename(full_name)`); unit coverage in `tests/test_api_endpoints.py` |
| B4 deactivate | 200, `is_active=false`, ID/name preserved, no duplicate | **UNTESTED** | Contract source-verified (`POST …/deactivate` → `deactivate(id)`, idempotent); unit coverage in tests |
| B3/B4 cross-reads | individual + collection agreement | **UNTESTED** | Gated behind B3/B4 |
| No-duplicate invariant | exactly one employee row after all steps | **PASS (unchanged)** | `count(*) OVER () = 1`, same row, before and after |

Honest reading: the employee *create* and *individual read* paths have real runtime evidence from the
accepted CP6b probe (201 create at 14:44:55.0, 200 read at 14:44:55.1, correct four-field body). The
*update* and *deactivation* paths have source and unit-test evidence only. That is not sufficient for
a Phase 6 completion claim (§14 forbids treating untested as passing).

## 9. Authentication results

| Check | Result | Evidence |
|---|---|---|
| Login with correct credential | **PASS (prior runtime evidence)** | `auth.login success OK` record 16 at 14:44:54; cookie issued through the BFF |
| Login with wrong credential | **PASS (this checkpoint)** | `401 AUTHENTICATION_REQUIRED`, one attempt, audited `denied INVALID_CREDENTIALS` (record 19); no cookie, no session row created |
| Login invalid-JSON/`{}` body handling | not sent | Not needed; a wrong credential already proved the failure path |
| `/auth/me` without credential | **PASS** | `401 AUTHENTICATION_REQUIRED`, 84 bytes, JSON envelope |
| `/auth/me` with credential | **UNTESTED this checkpoint** | Prior evidence: `200` with exactly `user_id`, `username`, `role` (`Admin`), `is_active` (CP6b-Activation-D/E) |
| Login rate limiting | **NOT TRIGGERED** | Source: fixed window, five failures per window, no permanent lockout; one failure used, no `429` observed |
| Credential handling by probe | **PASS** | Read from `.env` in-process, used once, deleted; `credential_leaked_into_evidence=False` |

Side effect to declare: the failed attempt consumed one of five throttle reservations for that key in
the current window. Those windows expire and are forgiven; nothing was reset or retried.

## 10. Authorization results

Source-reviewed (the authoritative policy):

- `src/authz.py` is the single policy module: an explicit `Permission` enum
  (`employees:read/create/update/deactivate`, `attendance:read/checkout`, `audit:read`, `users:manage`),
  one immutable role→permission table, one pure decision function, no wildcard, no inheritance, no
  default grant, fail-closed on unknown role, non-`Role` value, unknown permission or `is_active=False`.
- Identity comes only from the validated `va_session` session; no body, query or header can claim a
  role. Denial maps to sanitized `403 PERMISSION_DENIED`; unauthenticated requests fail earlier with
  `401 AUTHENTICATION_REQUIRED`.
- Route guards: `employees:read` on both employee reads, `employees:update` on PATCH,
  `employees:deactivate` on deactivate, `attendance:read` on attendance reads,
  `attendance:checkout` on checkout.
- Admin holds the full permission set (owner matrix), which is why a single Admin account can exercise
  every business route — and why no other role exists to test against.

Runtime (this checkpoint):

| Check | Result |
|---|---|
| Unauthenticated `GET /employees` | `401 AUTHENTICATION_REQUIRED` (PASS) |
| Unauthenticated `GET /attendance` | `401 AUTHENTICATION_REQUIRED` (PASS) |
| Unauthenticated `GET /auth/me` | `401 AUTHENTICATION_REQUIRED` (PASS) |
| Unauthenticated forged-`Origin` `POST /employees` | `401` — denied before the handler (PASS for denial; origin guard not reached, see §13) |
| Role-specific denial (e.g. non-Admin → `403`) | **UNTESTED** — no non-Admin identity exists; creating one is prohibited |
| Permission table completeness | source + `tests/test_authz.py`, `tests/test_api_rbac.py` (supporting evidence, not runtime) |

## 11. Session cleanup results

- Sessions created by this checkpoint: **none** (login was denied, no cookie issued, no row added).
  Total stayed 6 throughout.
- Therefore no logout was needed; the probe's `finally` teardown correctly reported "no session
  created in this process; nothing to revoke" and sent no request.
- Session state is unchanged: 6 total, 4 revoked, **1 live**, 1 expired-but-unrevoked.

Residual sessions (both left untouched, as explicitly required):

| # | issued_at | idle expiry | absolute expiry | revoked_at | Note |
|---|---|---|---|---|---|
| 6 | `2026-11-27 14:44:54.566956+00` | `2026-11-27 22:44:55Z` | `2026-11-28 02:44:54Z` | none | CP6b probe session; raw credential unrecoverable; still live |
| 3 | `2026-11-26 15:59:02.832690+00` | `2026-11-26 23:59:03Z` (past) | `2026-11-27 03:59:02Z` (past) | none | expired-but-unrevoked from an earlier gap; confers no access |

At the final read the live session had roughly 7 h 28 m of idle validity remaining. It was not probed,
not guessed at, and not revoked by database manipulation. If it lapses naturally, `revoked_at` will
still be NULL — expiry is not revocation and produces no `auth.logout` event.

## 12. Attendance verification and limitations

Storage mechanism (verified, not assumed): the attendance ledger is an **append-only journal file** in
the named volume `ai-powered-visual-attendance-system_attendance-data` mounted at
`/app/data/attendance`; the API reads it via `AttendanceQueryService` and returns
`{events, count, incomplete_trailing_record}` with no pagination by contract.

| Check | Status | Evidence |
|---|---|---|
| Ledger location exists and is mounted rw | PASS | volume mount + `ls -la /app/data/attendance` → empty directory |
| Ledger empty (no events) | PASS | directory contains no files; API "empty journal" contract |
| Unauthenticated attendance read denied | PASS | `401 AUTHENTICATION_REQUIRED` |
| Authenticated attendance read structure | **UNTESTED this checkpoint** | Prior evidence: `200` with `count=0`, `events=[]`, `incomplete_trailing_record=false` (CP6b probe B5 attempt) |
| Check-in lifecycle | **UNTESTED — not implementable** | No check-in route exists in the deployed API (only `GET /attendance` and `POST /attendance/{id}/checkout`) |
| Check-out lifecycle | **NOT PERFORMED (correctly)** | With no check-in route there can be no legitimate open session; synthesizing one would require DB insertion or internal bypass, both prohibited |
| Corrupt-journal handling | source-verified only | `503 ATTENDANCE_UNAVAILABLE`, never a silent empty list |

Limitation (must be carried into any acceptance statement): **attendance lifecycle testing is
impossible against the current API surface.** Empty-ledger reading is not attendance lifecycle
verification, and this report does not represent it as such.

## 13. Biometric/embedding/model integrity

| Storage | Mount | Contents | Verdict |
|---|---|---|---|
| Embeddings | `…_embedding-data` → `/app/data/embeddings` (rw) | empty | **UNVERIFIED** — directory exists, no data; no enrollment/embedding API exercised |
| Models | `…_models-data` → `/app/models` (**ro**) | empty | **UNVERIFIED** — the mounted model directory contains no model files, so no inference path could be exercised even if authorized |
| Face samples / biometric files | not mounted into the backend | host `data/face_samples/REH-001` and `data/employees/REH-001` exist outside the containers (pre-existing, commented-out mounts in compose) | **UNVERIFIED / out of scope** — not reachable by the deployed backend |

No biometric sample, template, embedding value or model artifact was read, generated, modified or
disclosed. Phase 6 does not include an enrollment or inference surface, so these are integrity
observations rather than failures; they are recorded as `UNVERIFIED`, not `PASS`, because there is no
data to compare and no runtime path to exercise.

## 14. Deployment/runtime verification

Configuration review (`docker-compose.yml`, read-only):

- `frontend`: builds `frontend/Dockerfile`, publishes `${FRONTEND_PORT:-3000}:3000`, `NODE_ENV=production`,
  `restart: unless-stopped`, attached to `frontend-net` **only**.
- `backend`: builds `backend/Dockerfile`, `expose: 8000` with **no host port published**, `DATA_DIR=/app/data`,
  `LOG_DIR=/app/data/logs`, `API_HOST=0.0.0.0` plus the explicit `ATTENDANCE_ALLOW_NON_LOOPBACK_BIND=1`
  opt-in (required so the frontend container can reach it; the port is not published, so this is
  intra-network only), `ATTENDANCE_TRUSTED_ORIGINS` from env (fails closed when empty),
  `restart: unless-stopped`, `depends_on: db: condition: service_healthy`, attached to both networks.
- `db`: `postgres:16-bookworm`, **no host port**, `pg_isready` healthcheck (10s/5s/5 retries),
  `restart: unless-stopped`, attached to `database-net` only.
- Networks: `frontend-net` (bridge) and `database-net` (bridge, **`internal: true`**) — database traffic
  cannot leave the host network; PostgreSQL has no interface the frontend can reach; the backend is
  the only dual-homed container.
- Volumes: five named volumes (`attendance-data`, `audit-data`, `embedding-data`, `models-data`,
  `db-data`); no bind mounts of the host `data/` tree into the containers (those lines are commented
  out).

Runtime verification (no restart/rebuild/recreate):

| Check | Result |
|---|---|
| Backend health via BFF `/api/v1/backend/api/v1/health` | `200 {"status":"ok"}` (15 bytes) |
| Backend reachable directly on host :8000 | connection refused — **as designed** (not published) |
| Frontend root | `307` → `/overview` (HTML) |
| Frontend `/login` | `200 text/html`, 9027 bytes |
| BFF allowlist | unlisted path and `../users` traversal → `404 PROXY_ROUTE_NOT_ALLOWED` |
| Unauthenticated business reads through BFF | `401 AUTHENTICATION_REQUIRED` (employees, attendance, me) |
| Container health / restart counts | healthy / 0 for all three |
| Container identity | unchanged from preflight |
| Unexpected runtime changes | none |

Note: the frontend publishes port 3000 on `0.0.0.0` (all host interfaces). For a local development
deployment this is intentional (the dashboard is the only public surface and the backend/database are
unpublished), but it is recorded as a deployment limitation rather than a security pass.

## 15. Automated test evidence

**Previously available (not produced by this checkpoint):** `p6_pytest_final.log` and
`p6_pytest_dots_final.log` (2026-11-20) contain only pytest progress lines — **4006 passing markers,
40 skips, zero `F`, zero `E`** across a suite of 99 test files. The logs do **not** contain the final
summary line, so exact counts are inferred from progress characters, and the run **predates HEAD**
(`d88658b`, 2026-11-27 by four commits). Treat as supporting evidence for behaviour at the time, not as
a statement about HEAD.

**Newly run in this checkpoint:** none. Running the suite would exercise the disposable test database
(`ATTENDANCE_TEST_DATABASE_URL`) and was not authorized as part of a read-mostly final checkpoint; it
is listed as a recommended next step (§21) rather than silently performed.

**Relevant existing coverage for the unverified lifecycle steps** (source-reviewed only, not executed):
`tests/test_api_endpoints.py` (employee create/read/list/update/deactivate, 404/409/422 paths),
`tests/test_api_rbac.py` (per-route permission matrix, including that logout needs no business
permission), `tests/test_api_mutation_origin.py` (Origin enforcement on all four cookie-authenticated
mutations), `tests/test_api_logout.py` (204 + deletion cookie + idempotency matrix), `tests/test_api_me.py`.

## 16. Full Phase 6 acceptance matrix

| Requirement | Evidence source | Status | Findings/limitations |
|---|---|---|---|
| Deployment configuration review | `docker-compose.yml` (read), `backend/Dockerfile`, `frontend/Dockerfile` | PASS | Networks/ports/volumes as designed; frontend publishes :3000 on 0.0.0.0 (dev deployment) |
| Docker images and runtime | `docker inspect` ×3 | PASS | IDs/images match accepted activation; 0 restarts |
| Backend startup and dependency health | healthcheck + `/api/v1/health` 200 + `depends_on: service_healthy` | PASS | G2/G8 startup gate verified at Activation-E; no restart since |
| Frontend deployment and BFF | `/`→307, `/login` 200, health proxy 200, allowlist 404s | PASS | Transparent proxy confirmed; no client-side reshaping |
| Backend/frontend integration | BFF create 201 (14:44), health passthrough, 401 passthrough | PASS | Live session-based capture not repeated this checkpoint |
| Authentication | records 16/19, 401s | PASS WITH FINDINGS | Success verified at 14:44; this checkpoint only exercised the denial path (credential unavailable) |
| Session lifecycle | records 5/9/15 + session table | PASS WITH FINDINGS | login→me→logout→replay verified at Activation-D/E; 1 live + 1 expired-unrevoked residual |
| Origin/CSRF protections | `tests/test_api_mutation_origin.py`, `proxy.ts` `forwardsOrigin`, prior 403 `ORIGIN_NOT_ALLOWED` | PASS WITH FINDINGS | Unauthenticated forged-Origin is rejected at 401 before the origin guard; the guard itself was not re-exercised with a valid session this checkpoint |
| Employee CRUD lifecycle | 201 create + 200 read (14:44); source for list/patch | BLOCKED | Rename and list capture could not be executed without a session |
| Employee deactivation | source (`POST …/deactivate`) + unit tests | BLOCKED | Never executed at runtime |
| Authorization/RBAC | `src/authz.py`, 401 probes, `tests/test_api_rbac.py` | PASS WITH FINDINGS | Runtime denial verified; role-specific live verification impossible (single Admin) |
| RBAC role-specific live denial | none | UNTESTED | Only one active identity exists; creating role fixtures prohibited |
| Audit integrity | `tools.audit_verify` before/after | PASS | 18→19, `1..19`, chain and terminal hash verified, read-only |
| Audit mutation coverage | audit sequence 1–19 | PASS WITH FINDINGS | Intent→result pairs observed for create/deactivate/checkout/login/logout; update/deactivate *success* pairs never produced at runtime |
| Attendance API boundary | 401 unauth; route source; empty volume | PASS WITH FINDINGS | Read authorization verified; authenticated response shape not re-captured |
| Attendance lifecycle | none | UNTESTED | No check-in endpoint exists; ledger empty; checkout not performed |
| Database integrity | psql counts/rows before/after | PASS | 1 employee (unchanged), 1 user, 6 sessions, schema 1–2 |
| Biometric/embedding/model storage integrity | volume `ls`, compose mounts | UNVERIFIED | Volumes exist but are empty; no enrollment/inference path to exercise |
| Data persistence | pre-existing rows across 2026-11-27 backend recreation | PASS | Sessions from 2026-11-25 and audit from 2026-11-25 survive in named volumes |
| Health checks | healthcheck config + live 200 | PASS | Backend health via BFF; DB `pg_isready`; frontend healthy |
| Error handling | 401/404 envelopes, `INVALID_CREDENTIALS` audit, no stack traces | PASS WITH FINDINGS | Sanitized envelopes observed; 5xx paths only covered by tests |
| Runtime stability | preflight vs final `inspect` | PASS | Zero restarts, identical IDs/images/start times |
| Security limitations | §19 | PASS WITH FINDINGS | Residual live session; expired-unrevoked session; :3000 on all interfaces; empty model volume |
| Operational limitations | §18 | PASS WITH FINDINGS | No check-in surface; no non-Admin identity; credential handling is operator-only |
| Automated test evidence previously available | `p6_pytest_final.log` (4006 pass / 40 skip / 0 fail markers) | PASS WITH FINDINGS | No summary line captured; run is stale relative to HEAD |
| Tests newly run | none | UNTESTED | Not authorized/not run in this checkpoint |

## 17. Findings with severity and impact

**F-1 — HIGH — Employee update/deactivation unverified at runtime.** B3 and B4 never executed. Impact:
Phase 6 cannot claim a verified employee lifecycle; the matrix rows are `BLOCKED`. Cause: no credential.

**F-2 — HIGH — No non-interactive credential exists for the deployed Admin account.** `.env` carries
`ATTENDANCE_APP_PASSWORD`, which the application never reads (zero references in tracked source) and
which the API rejects; `src/user_provision.py` deliberately has no default credentials and requires an
interactive `getpass` prompt. Impact: any future automated authenticated verification needs an explicit
operator credential handoff. Evidence: `401 INVALID_CREDENTIALS`, audit record 19, zero `APP_PASSWORD`
references in source, no bootstrap secrets in either container's environment.

**F-3 — MEDIUM — Residual live session cannot be revoked through the API.** The 14:44 session stays
live until idle expiry `2026-11-27 22:44:55Z` / absolute `2026-11-28 02:44:54Z`; logout revokes only
the *presented* session, and its credential is unrecoverable. Impact: an unattended live session exists
with no in-scope revocation path (previously accepted as BLOCKED).

**F-4 — MEDIUM — Expired-but-unrevoked session (row 3) persists** from a 2026-11-26 teardown gap. It
confers no access, but `revoked_at` remains NULL, so session hygiene cannot be attested from the table
alone.

**F-5 — MEDIUM — No check-in endpoint, so attendance lifecycle is untestable.** Only
`GET /attendance` and `POST /attendance/{id}/checkout` exist. Impact: attendance lifecycle and
check-out behaviour cannot be part of a Phase 6 pass; the empty ledger is not lifecycle evidence.

**F-6 — LOW — Model volume is empty and mounted read-only.** `/app/models` contains no artifacts, so
model-loading and inference cannot be exercised in this deployment (no Phase 6 surface depends on it
yet, but Phase 7 will).

**F-7 — LOW — Frontend binds `0.0.0.0:3000`.** Backend and database are unpublished and
`database-net` is `internal: true`, so the blast radius is the dashboard itself; unsuitable for an
untrusted network without a reverse proxy.

**F-8 — LOW — Checkpoint evidence is only partly git-ignored.** The repository ignores `*.log`
(`.gitignore:46`), which covers run logs, but the probe sources (`.py`) and reports (`.md`) under
`tmp/cp6b-activation/` are not ignored, so they accumulate as untracked files and would be committed
by a broad `git add`.

**F-9 — INFORMATIONAL — A wrong-credential attempt was made and correctly audited.** One attempt, no
retry, no lockout risk (five-per-window throttle, windows expire). It is the only state change this
checkpoint produced.

**F-10 — INFORMATIONAL — Prior pytest logs lack a summary line**, so their counts are inferred from
progress characters and the run predates HEAD by four commits.

## 18. Unverified/untested items

Explicitly **not** established by evidence (must not be read as passing):

1. Employee rename (B3) — request, persistence and both cross-reads.
2. Employee deactivation (B4) — request, `is_active=false` persistence, both cross-reads, no-duplicate
   invariant under mutation.
3. Employee collection captured through the BFF with a valid session.
4. Authenticated attendance read response shape.
5. Authenticated `/auth/me` and logout/replay in this checkpoint.
6. Origin/CSRF rejection (`403 ORIGIN_NOT_ALLOWED`) with a valid session.
7. Role-specific authorization denial (`403`) for any non-Admin role.
8. Attendance check-in/check-out lifecycle (no check-in API; ledger empty).
9. Biometric enrollment, embedding generation, model loading (no data, no API, no model artifacts).
10. Automated tests at HEAD (none run; prior logs are stale and summary-less).

## 19. Residual security issues

1. **One live session persists without an in-scope revocation path** (row 6). Suggested handling is a
   separately authorized session-administration capability, or accepting natural expiry and recording
   it in the owner ledger.
2. **One expired-but-unrevoked session** (row 3) — same hygiene class, no access.
3. **Frontend reachable on all host interfaces** (`0.0.0.0:3000`) — acceptable for local development,
   not for untrusted networks without a proxy.
4. **Operator credential single-point dependency** — there is no non-interactive credential, so
   automated verification of authenticated behaviour cannot be repeated without an explicit handoff;
   this is a process risk, not an application defect (the app deliberately has no default credentials).
5. No credential was exposed at any point; the probe asserted non-leakage and the audit/journal contain
   no tokens, cookies or digests.

## 20. Phase 6 formal decision

### BLOCKED — PHASE 6 INCOMPLETE

Reasoning, strictly evidence-based:

- The deployment, runtime, database, audit chain, BFF integration, authentication *denial* boundary,
  attendance read *authorization* and error-envelope behaviour are all verified and healthy.
- However, **two core Phase 6 lifecycle requirements — employee rename and employee deactivation —
  were never executed at runtime**, and the employee collection was not captured through the BFF with a
  valid session in this checkpoint. Their status is `BLOCKED`/`UNTESTED`, not `PASS`.
- §14 of this checkpoint forbids declaring completion "merely because the application is healthy or
  employees can be read", and the acceptance rules forbid promoting `BLOCKED`/`UNTESTED`/`UNVERIFIED`
  to `PASS`. `ACCEPT WITH FINDINGS` requires *all critical requirements verified*, which is not the
  case.
- No material defect, integrity failure, unauthorized mutation or audit break was found, so `REJECT`
  is not warranted either: the chain is intact and no data changed outside the single audited denied
  login.

**Single unblock (one action, then one re-run):** provide the deployed Admin credential to the existing
single-shot probe without disclosing it in chat — e.g. set it in the git-ignored `.env` under the key
the probe already reads (`ATTENDANCE_APP_PASSWORD`; the current value is rejected and the app itself
never reads this key) — then re-run
`python tmp/cp6b-activation/final_lifecycle_probe.py` **once**. The probe already implements B1 read →
B2 collection (full `{employees,count,limit,next_after}` contract with structural capture) → B3 rename →
B4 deactivate → authenticated attendance read → guaranteed single logout → replay `401`, with
`Stop`-on-mismatch and no retries. That single run would close matrix rows for B1–B4, the collection
capture, the authenticated attendance read and the session lifecycle, and would add exactly six audit
records (login, update intent+result, deactivate intent+result, logout).

## 21. Recommended next phase (recommendations only — nothing executed)

1. **Close the credential gap** (blocking everything else): authorize a one-time credential handoff as
   described in §20, then re-run the existing probe once and re-verify audit (`19 → 25`) and data
   (`is_active=false`, renamed, one row).
2. **Re-run the automated suite against HEAD** and capture the summary line, so test evidence matches
   the deployed commit rather than a four-commit-old log.
3. **Add an audited session-administration path** (or an operator-run revocation CLI mirroring
   `user_provision.py`) so residual sessions can be closed without database manipulation; then clear
   rows 6 and 3 under a separate checkpoint.
4. **Make probe teardown structural**: every future probe should run logout in `finally` for all exit
   paths (the CP6-Final probe already does), so no session can be orphaned by a mid-run stop.
5. **Phase 7 prerequisites (not started, not authorized here):** define the attendance ingestion /
   check-in surface (today only checkout exists), populate and verify the read-only model volume before
   any inference work, and decide how biometric enrollment storage is mounted (the host `data/`
   sample tree is deliberately not mounted).
6. **Hygiene:** add `tmp/` (or `tmp/cp6b-activation/`) to `.gitignore` — today only `*.log` is ignored
   there — or commit the evidence deliberately, so checkpoint artifacts are never staged by accident.

---

## Appendix A — Reproducibility (commands used, all read-only except the single login)

```bash
# Git
git rev-parse --abbrev-ref HEAD; git rev-parse HEAD; git status --porcelain
git log -1 --format='%h %ad %s' --date=iso

# Runtime
docker ps -a --format '{{.ID}} {{.Image}} {{.Status}} {{.Names}}'
docker inspect -f '{{.Name}} id={{.Id}} img={{.Image}} health={{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}} running={{.State.Running}} restarts={{.RestartCount}} started={{.State.StartedAt}}' \
  attendance-backend attendance-frontend attendance-db
docker inspect -f '{{json .NetworkSettings.Ports}}' attendance-backend attendance-frontend attendance-db

# Database
docker exec -i attendance-db psql -U attendance_admin -d attendance -c "SELECT * FROM schema_version ORDER BY 1;"
docker exec -i attendance-db psql -U attendance_admin -d attendance -c \
  "SELECT (SELECT count(*) FROM employee) employees,(SELECT count(*) FROM app_user) users,(SELECT count(*) FROM user_session) sessions,
          (SELECT count(*) FROM user_session WHERE revoked_at IS NOT NULL) revoked,
          (SELECT count(*) FROM user_session WHERE revoked_at IS NULL AND expires_at > now()) live,
          (SELECT count(*) FROM user_session WHERE revoked_at IS NULL AND expires_at <= now()) expired_unrevoked;"
docker exec -i attendance-db psql -U attendance_admin -d attendance -c "SELECT employee_id, full_name, is_active, created_at FROM employee;"

# Audit (read-only; MSYS2_ARG_CONV_EXCL keeps the container path literal in Git Bash)
MSYS2_ARG_CONV_EXCL='*' docker exec -w /app attendance-backend python -m tools.audit_verify

# Storage
docker exec attendance-backend sh -c 'ls -la /app/data/attendance /app/data/embeddings /app/models /app/data/audit'

# Boundaries (no credential)
curl -s -w '%{http_code} %{size_download}\n' http://localhost:3000/api/v1/backend/api/v1/health
curl -s -w '%{http_code}\n' "http://localhost:3000/api/v1/backend/api/v1/employees?limit=100"
curl -s -w '%{http_code}\n' http://localhost:3000/api/v1/backend/api/v1/attendance
curl -s -w '%{http_code}\n' http://localhost:3000/api/v1/auth/me
curl -s -w '%{http_code}\n' -X POST -H 'Origin: http://evil.example' -H 'Content-Type: application/json' -d '{}' \
  http://localhost:3000/api/v1/backend/api/v1/employees
curl -s -w '%{http_code}\n' http://localhost:3000/api/v1/backend/api/v1/nope

# The single authorized authenticated attempt (one shot, no retries, credential from .env, never printed)
python tmp/cp6b-activation/final_lifecycle_probe.py | tee tmp/cp6b-activation/final-lifecycle-probe.log
```

## Appendix B — Evidence artifacts created by this checkpoint

| File | Content |
|---|---|
| `tmp/cp6b-activation/final_lifecycle_probe.py` | The repaired probe: strict observation layer, structural capture, guaranteed teardown, `.env` credential source, no retries |
| `tmp/cp6b-activation/final-lifecycle-probe.log` | Sanitized run output: `OBS` lines for every request, the `401` login result, teardown decision, `credential_leaked_into_evidence=False` |
| `tmp/cp6b-activation/CP6-Final-Report.md` | This report |

No credentials, cookies, tokens, digests, biometric data or personal data are present in any of them.
