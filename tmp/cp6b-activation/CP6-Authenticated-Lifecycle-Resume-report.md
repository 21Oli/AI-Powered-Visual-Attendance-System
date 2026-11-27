# CP6-Authenticated-Lifecycle-Resume — Final Report

Checkpoint: **CP6-Authenticated-Lifecycle-Resume**
Project: AI-Powered Visual Attendance System
Repository: `C:\Users\olibe\Desktop\AI-Powered-Visual-Attendance-System`
Executed: 2026-11-27 (UTC times below; local wall clock on the host ran ~3 h ahead)
Status vocabulary: PASS / PASS WITH FINDINGS / FAIL / BLOCKED / UNTESTED / UNVERIFIED

---

## 1. Executive summary

The single primary blocker carried forward from CP6-Final — no usable Admin credential for
authenticated lifecycle testing — was cleared legitimately, with an interactive hidden prompt.
The credential was typed by the operator into a local terminal, never left that process's memory,
and appears nowhere in this report, the evidence log, the shell history or any file.

With that credential the previously UNTESTED lifecycle steps executed end to end, each exactly
once, against the real deployed stack through the real BFF:

| Step | Result | Independent cross-read |
|---|---|---|
| Interactive login (single attempt) | `200`, `va_session` issued | audit record 20 `auth.login success` |
| Authenticated identity | `200`, exactly four fields | audit unchanged |
| B1 individual read | `200`, four fields, active, name `CP6b Synthetic Test Employee` | — |
| B2 collection read | `200`, `{employees,count,limit,next_after}`, one row, agrees with B1 | — |
| B3 update (`full_name` only) | `200`, renamed, `employee_id`/`created_at` preserved, still active | read-back + collection + audit pair 21/22 |
| B4 deactivate | `200`, `is_active=false`, renamed value preserved, row still retrievable | read-back + collection + audit pair 23/24 |
| Logout (single request) | `204`, empty body | session row `29d01b152722…` `revoked_at=15:47:29.108344Z`; audit 25 `auth.logout success` |

The audit journal was verified read-only four times during the run (baseline, after the anonymous
probes, after the update, after the deactivation) and once at the end: **PASS, 25 records,
sequence 1..25**, exactly the expected six-record delta over the 19-record baseline and nothing
else. No employee was created or deleted, no attendance event exists, no container was touched,
and Git is byte-identical to the preflight (same HEAD, same branch, no tracked modifications).

Two honest limitations remain, neither caused by this checkpoint: the one residual live session
and one expired-but-unrevoked session inherited from earlier checkpoints are still present
(out of scope to revoke), and one pre-existing unit test fails only because this workspace has a
configured `.env` (its failure is a refusal-reason string, not a behavioural regression).

**Decision: ACCEPT WITH FINDINGS** (§24).

---

## 2. Scope and authorization

Authorized: read-only preflight; one interactive authentication; reads of the existing synthetic
employee and its collection; one rename; one deactivation; authenticated read-only checks; one
logout; read-only audit verification; this report.

Prohibited and **not done**: creating a second employee, repeating creation, deleting any employee,
reactivating the synthetic employee, creating/changing users or roles, unauthorized-role mutation
tests, attendance check-ins or fabricated events, direct database or audit mutations, audit repair/
truncation/rotation, embedding or biometric changes, source/frontend/config/`.env`/Dockerfile/
dependency/migration changes, Docker rebuild/restart/recreate/stop/prune, any Git write, Phase 7 work.

Boundaries honoured in practice:

- Git was used read-only only (`rev-parse`, `status`, `diff`). Nothing was staged, committed,
  pushed, pulled, fetched, reset, checked out, stashed, cleaned or rebased.
- No file in `src/`, `frontend/`, `tests/`, `tools/`, migrations, `docker-compose.yml` or `.env`
  was modified. The only new files are the checkpoint's own probe and its git-ignored log, plus
  this report.
- No container command other than `docker ps`, `docker inspect` and `docker exec` (read-only
  queries, the read-only audit verifier, journal reads and storage listings).
- The Admin password was never read from `.env`, the environment, source, logs or history, and
  the stale `ATTENDANCE_APP_PASSWORD` value rejected in CP6-Final was **not** reused.

---

## 3. Git preflight and final state

| Item | Preflight | Final |
|---|---|---|
| Repository | `C:\Users\olibe\Desktop\AI-Powered-Visual-Attendance-System` | unchanged |
| Branch | `main` | `main` |
| HEAD | `d88658baa01e72207a9b0ea22b5a662cba62290d` | `d88658baa01e72207a9b0ea22b5a662cba62290d` |
| Tracked modifications | none (`git diff`, `git diff --cached` empty) | none |
| Untracked | `tmp/cp6b-activation/CP6-Final-Report.md`, `CP6b-Session-Revocation-report.md`, `final_lifecycle_probe.py` | same three **plus** `authenticated_lifecycle_probe.py` (this checkpoint's probe) and the report |

The probe's evidence log `tmp/cp6b-activation/authenticated-lifecycle-resume.log` and
`tmp/cp6b-activation/pytest-at-head.log` are matched by `.gitignore` (`*.log`) and therefore do not
appear in `git status`. No Git write operation of any kind was performed.

---

## 4. Runtime preflight and final state

| Container | ID | Image | Health | Restarts | Started (UTC) |
|---|---|---|---|---|---|
| `attendance-backend` | `5e1cd0c7c954fba3…` | `sha256:a1f12b8b370d…` | healthy | 0 | 2026-11-27T14:23:21.965Z |
| `attendance-frontend` | `3373b039a8659fde…` | `sha256:e7404eaaaf43…` | healthy | 0 | 2026-11-27T13:17:21.667Z |
| `attendance-db` | `9e538e13d2023abb…` | `sha256:cd0e9518bda5…` | healthy | 0 | 2026-11-27T13:02:42.714Z |

All three IDs, image digests, start times and restart counts are **identical before and after** the
checkpoint. Nothing was restarted, recreated, rebuilt or stopped. Unrelated containers on the host
(`academic-assignment-helper-*`, `n8n`, two exited welcome images) were not touched.

---

## 5. Database baseline and final state

PostgreSQL 16.16; tables `app_user`, `employee`, `schema_version`, `user_session`; schema versions
1 and 2 (checksums `9e6ac6b5…`, `35bc00cd…`) — unchanged throughout.

| Item | Baseline | Final |
|---|---|---|
| Employees | 1 | 1 (no create, no delete) |
| `CP6B-SYN-20261127-01` name | `CP6b Synthetic Test Employee` | `CP6b Lifecycle Verified 2026-11-27` |
| `is_active` | `t` | `f` |
| `created_at` | `2026-11-27 14:44:55.019914+00` | identical (immutable) |
| Users | 1 (`admin-001` / `admin` / `Admin` / active) | identical; `updated_at` still `2026-11-25 16:05:09.404384+00` |
| Sessions | 6 (4 revoked, 2 unrevoked) | 7 (5 revoked, 2 unrevoked) |
| Schema versions | 1, 2 | 1, 2 |

The only employee write was the authorized `full_name` update plus the authorized deactivation, both
performed through the API. No direct database statement was executed except `SELECT`/`\d` reads.

---

## 6. Audit baseline and final verification

Baseline (before any request): `Audit journal verification: PASS`, **19 records**, global sequence
`1..19`, active segment `2026-11-001`, coverage `full-record-chain`, terminal hash
`a3ddeeb1f67d938d3b984e2aee329082fee35f052a1193dfd7f33da6893a7cab`.

Verification points run during the checkpoint, all read-only (`tools.audit_verify` reports
"no journal, manifest or archive was modified or repaired"):

| Point | Verdict | Records | Head (abbrev.) |
|---|---|---|---|
| Baseline | PASS | 19 | `a3ddeeb1f67d938d` |
| After anonymous probes | PASS | 19 | `a3ddeeb1f67d938d` |
| After login | PASS | 20 | `6a852e67eca010a2` |
| After B3 update | PASS | 22 | `0fc3a069e5ea07ba` |
| After B4 deactivation | PASS | 24 | `f85949513229d7eb` |
| Final | PASS | 25 | `7350dde0c9bf8365…a8772` |

Final: 25 records, sequence `1..25`, one segment, last timestamp `2026-11-27T15:47:29.336535Z`,
journal file 16 207 bytes / 25 lines. **Delta from baseline is exactly six records, all expected:**

```
19 auth.login        denied  INVALID_CREDENTIALS  actor=-          account  (previous checkpoint)
20 auth.login        success OK                   actor=admin-001  account  15:47:17.823671Z
21 employee.update   uncertain AWAITING_RESULT    admin-001 employee 15:47:21.861101Z  PATCH  {employee_id}
22 employee.update   success OK                   admin-001 employee 15:47:22.060128Z  http 200, corr 2e4abf4c
23 employee.deactivate uncertain AWAITING_RESULT  admin-001 employee 15:47:24.846375Z  POST   {employee_id}/deactivate
24 employee.deactivate success OK                 admin-001 employee 15:47:25.093334Z  http 200, corr fc6a03b8
25 auth.logout       success OK                   admin-001 account  15:47:29.336535Z
```

Each mutation produced one intent (`uncertain`/`AWAITING_RESULT`) and one correlated result
(`success`/`OK`, `http_status` 200, endpoint template, target `employee/CP6B-SYN-20261127-01`), and
the hash chain links intent → result → journal head. There are no duplicate mutations and no
unexplained records.

---

## 7. Interactive login outcome

Method: the probe calls `python getpass.getpass("Admin password (hidden): ")`. The operator typed
the value into the local terminal panel; input masking was verified beforehand with a throwaway
value that produced no echoed characters. The password was held in one local variable, passed only
in the request body, and deleted immediately after the single attempt (`del` then scope exit).

**Exactly one login attempt was made.**

| Field | Observation |
|---|---|
| Request | `POST /api/v1/auth/login` via BFF, trusted `Origin: http://localhost:3000` |
| Status | `200` |
| Content type | `application/json; charset=utf-8` |
| Bytes | 83 |
| JSON | parsed; top-level object, keys `["user"]` |
| Identity | `{user_id: admin-001, username: admin, role: Admin, is_active: true}` — four fields only, no credential field |
| Session cookie | `va_session` issued; attributes `HttpOnly, Max-Age, Path, SameSite, Secure`; value never printed (`credential_leaked_into_evidence=False`) |
| Duration | 847.4 ms |
| Audit | record 20 `auth.login success`, actor `admin-001` |

No retry, no alternate credential and no fallback path were used or exist in the probe.

---

## 8. Existing employee individual read (B1)

`GET /api/v1/backend/api/v1/employees/CP6B-SYN-20261127-01` → `200`,
`application/json`, 146 bytes, 338.8 ms.

```json
{"employee_id": "CP6B-SYN-20261127-01",
 "full_name": "CP6b Synthetic Test Employee",
 "is_active": true,
 "created_at": "2026-11-27T14:44:55.019914+00:00"}
```

Verified: exactly the four documented fields (`created_at`, `employee_id`, `full_name`, `is_active`)
— no extra or unexpected field; correct identifier; the employee was **discovered, not recreated**.

---

## 9. Employee collection response capture (B2)

`GET /api/v1/backend/api/v1/employees?limit=100` → `200`, `application/json`, 202 bytes, 266.5 ms.

| Check | Result |
|---|---|
| Body | JSON object, keys exactly `{count, employees, limit, next_after}` |
| `employees` | array of 1 row (`["CP6B-SYN-20261127-01"]`) |
| `count` | `1` = array length |
| `limit` | `100` (echoes the requested page size) |
| `next_after` | `null` (single page, not truncated) |
| Membership | synthetic employee appears exactly once; no duplicate |
| Agreement | collection row equals the B1 individual read field-for-field |

No pagination anomaly: `next_after` is `null` with a non-empty page and the `limit` echo matches
the request, so the single page is complete.

---

## 10. Update result and cross-read (B3)

Authorization gate: B1 and B2 passed first.

`PATCH /api/v1/backend/api/v1/employees/CP6B-SYN-20261127-01` with `{"full_name": "CP6b Lifecycle
Verified 2026-11-27"}` — one field, no `employee_id`, no `is_active`, no biometric or mass-assignment
field. → `200`, 152 bytes, 615.0 ms.

```json
{"employee_id": "CP6B-SYN-20261127-01",
 "full_name": "CP6b Lifecycle Verified 2026-11-27",
 "is_active": true,
 "created_at": "2026-11-27T14:44:55.019914+00:00"}
```

Cross-reads: individual re-read identical to the PATCH body; collection re-read shows one row with
the new name and the same four fields. `employee_id` and `created_at` unchanged; `is_active` still
true; no duplicate row. Outcome unambiguous — no retry was needed or sent.

Audit gate before the next mutation: PASS, 22 records, delta exactly `{21, 22}` = one
`employee.update` intent/result pair (see §6).

---

## 11. Deactivation result and cross-read (B4)

Authorization gate: B1, B2, verified B3 and the post-B3 audit integrity all passed.

`POST /api/v1/backend/api/v1/employees/CP6B-SYN-20261127-01/deactivate` (no body) → `200`,
153 bytes, 574.8 ms.

```json
{"employee_id": "CP6B-SYN-20261127-01",
 "full_name": "CP6b Lifecycle Verified 2026-11-27",
 "is_active": false,
 "created_at": "2026-11-27T14:44:55.019914+00:00"}
```

Cross-reads: individual re-read identical; a further individual read confirms the record is **still
retrievable** (deactivated, not deleted, `404` never returned); collection re-read shows exactly one
row, `is_active=false`, the verified name, agreeing with the individual read. No duplicate employee,
no unrelated employee modified (there is only one, and its identifier/timestamp are unchanged).

Audit gate: PASS, 24 records, delta exactly `{23, 24}` = one `employee.deactivate` intent/result pair.

---

## 12. Authenticated identity verification

`GET /api/v1/auth/me` → `200`, `application/json`, 74 bytes, 929.7 ms.

```json
{"user_id": "admin-001", "username": "admin", "role": "Admin", "is_active": true}
```

Exactly the four fields of the `MeResponse` contract (`extra="forbid"` in source); no password,
token, hash or cookie material in the body; source sets `cache-control: no-store`.

---

## 13. Authenticated attendance read

`GET /api/v1/backend/api/v1/attendance` with the session cookie → `200`, `application/json`,
58 bytes, 620.0 ms.

```json
{"events": [], "count": 0, "incomplete_trailing_record": false}
```

Contract keys exactly `{events, count, incomplete_trailing_record}`; the ledger is empty and complete
(`incomplete_trailing_record=false`), matching the independently verified empty
`/app/data/attendance` volume. The authentication requirement was satisfied on this route.

No check-in was created, no event was fabricated and **checkout was not attempted**: the deployment
exposes no check-in route, so no genuine open attendance event can exist and no legitimate checkout
target was available.

---

## 14. Anonymous denial

Executed before authentication, with no cookie present, so no session could be affected:

| Request | Result |
|---|---|
| `GET /employees?limit=100` | `401 AUTHENTICATION_REQUIRED` (84 bytes) |
| `GET /employees/CP6B-SYN-20261127-01` | `401 AUTHENTICATION_REQUIRED` |
| `GET /attendance` | `401 AUTHENTICATION_REQUIRED` |
| `GET /auth/me` | `401 AUTHENTICATION_REQUIRED` |
| `POST /employees/CP6B-SYN-20261127-01/deactivate` with forged `Origin: http://evil.example`, no cookie | `401 AUTHENTICATION_REQUIRED` — refused |

The audit journal was re-verified immediately afterwards and was **still 19 records**, proving the
unauthenticated denials wrote nothing. Post-logout, the revoked cookie was unusable for
`/auth/me` and the employee route by construction (see §15).

---

## 15. Logout and replay verification

**Logout: executed exactly once.** `POST /api/v1/auth/logout` (trusted Origin, session cookie) →
`204`, empty body (0 bytes), 799.2 ms. `204` with no body is the implementation's documented
success response (`register_logout_route` sets `status_code=204` and returns a bare `Response`).

Revocation, verified independently in the database rather than assumed:

| Session | Issued | Revoked at |
|---|---|---|
| `29d01b152722…` (this checkpoint) | 2026-11-27 15:47:17.611787+00 | **2026-11-27 15:47:29.108344+00** |

The revocation timestamp precedes the `auth.logout success` audit record (15:47:29.336535Z), which
matches the implementation order (revoke, then best-effort audit). Session totals moved 6 → 7 rows,
4 → 5 revoked.

**Replay check: UNTESTED (not performed).** The probe's teardown treated the contract's empty `204`
body as "not valid JSON" and raised before the replay request, and the process then exited, discarding
the in-memory token by design. Recovering it from the database or logs is prohibited and impossible
(only a SHA-256 hash is stored), so no replay was attempted. This is a **probe defect in the
observation contract**, not an application defect: every assertion before teardown passed and the
`204` itself is the documented success. Revocation is nevertheless positively proven above by
`revoked_at`, which is the same server-side state the replay would have exercised.

Exit code 7 therefore means "teardown-stage probe assertion failed", not "verification failed". No
request was retried.

---

## 16. Session cleanup

- Sessions created by this checkpoint: **one** (`29d01b152722…`), created at login, revoked by the
  single logout. No orphan session was left behind.
- Credential handling: password in process memory only, never persisted or printed; session cookie
  in memory only, never printed or logged (`credential_leaked_into_evidence=False`); no HTTP/proxy/
  script retries configured; `finally` teardown guaranteed.
- Residual session inherited from earlier checkpoints: `ee1a3532d418…`, issued
  `2026-11-27 14:44:54.566956+00`, idle expiry `22:44:55Z`, absolute expiry `2026-11-28 02:44:54Z`,
  **still unrevoked** — its token is unrecoverable by design and DB revocation is prohibited, so it
  remains documented, not fixed.
- Expired-but-unrevoked session: `b8ee3b04e5ba…`, issued `2026-11-26 15:59:02.83269+00`, expired
  `2026-11-26 23:59:03.810753+00`, `revoked_at` null. It cannot authenticate (expired); it remains a
  housekeeping observation.
- No token value, hash or cookie appears in this report or in any evidence file.

---

## 17. RBAC review

**Source review (static, PASS).** `src/authz.py` remains the single authorization policy: one
`Permission` enum (8 members), one read-only `ROLE_PERMISSIONS` matrix, one pure decision function,
one dependency factory. No inheritance, no wildcard, no default grant.

| Role | Permissions |
|---|---|
| Admin | all 8 (`employees:read/create/update/deactivate`, `attendance:read/checkout`, `audit:read`, `users:manage`) |
| HR Manager | `employees:read`, `employees:create`, `employees:update`, `attendance:read`, `attendance:checkout` |
| Operator | `employees:read`, `attendance:read`, `attendance:checkout` |
| Auditor | `employees:read`, `attendance:read`, `audit:read` |

Fail-closed properties confirmed in source: non-`Role` values (including the string `"Admin"`) get
the empty set; `is_active=False` is denied even if the role would allow it; a role absent from the
table grants nothing; a non-`Permission` argument is denied and refuses route construction. Identity
comes only from the validated `va_session` session, never from a body, query or header.

**Runtime (PASS WITH FINDINGS).** The deployment still contains exactly one active user (`admin-001`,
role `Admin`). Admin access was exercised on every lifecycle route for which Admin holds a permission
(employees read/create-capable/update/deactivate, attendance read, `/auth/me`); authenticated
`403 PERMISSION_DENIED` behaviour could not be produced because no second identity exists. Creating
users or changing roles is prohibited, so HR Manager / Operator / Auditor runtime checks are
**UNTESTED**. Source review plus the existing automated suite are the evidence for those roles.

---

## 18. Attendance limitations

- No check-in route exists in this deployment (routes are the eight business endpoints plus
  login/logout/me; attendance exposes only `GET /attendance` and `POST /attendance/{id}/checkout`).
- Consequently no attendance event could be created, so the attendance **lifecycle** (check-in →
  check-out) is **UNTESTED**, and attendance **persistence** is **UNTESTED** — the ledger was empty
  before and after, and no write was attempted or possible without fabrication.
- What *is* verified: the route's authentication boundary (`401` anonymous, `200` authenticated),
  its exact response contract, and ledger integrity (`count=0`, `events=[]`,
  `incomplete_trailing_record=false`).
- Fabricating a check-in, writing attendance files directly, bypassing the API or checking out an
  invented event was not done.

---

## 19. Embedding/model/biometric storage

Re-inspected inside the backend container after the run:

| Path | Entries after run |
|---|---|
| `/app/data/attendance` | 0 |
| `/app/data/embeddings` | 0 |
| `/app/models` | 0 |

All three volumes are still empty (same as baseline): no face samples, embeddings or model weights
are present. Therefore the biometric pipeline (detection → embedding → recognition) **cannot** be
production-validated in this deployment and is reported **UNVERIFIED**; "storage verified empty" is
not recognition evidence. No embedding, sample or model was added, modified or removed.

---

## 20. Automated test evidence

The suite was run **offline at the current HEAD** with the project virtualenv, with tier-2
(PostgreSQL) explicitly not enabled — `ATTENDANCE_TIER2_OPT_IN` unset and no
`ATTENDANCE_TEST_DATABASE_URL`, so the guarded tier-2 tests skip and nothing can touch the deployed
database or its volumes. No test definition was modified.

Command: `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`
Result: **1 failed, 4141 passed, 43 skipped in 515.75 s**, exit code 1.

```
FAILED tests/test_provision_negative_schema_cases.py::test_cli_refuses_a_wrong_target_before_connecting
E  assert 'target_database_mismatch' in 'provision-negative: target_forbidden_database\n'
```

Cause (inspected, source-level, not a runtime regression): the CLI path calls
`_forbidden_databases()`, which imports `src.config.SETTINGS` and adds the **configured** application
and test database names. This workspace has a configured `.env` whose application database is named
`attendance`; the test's DSN is `postgresql://u:p@localhost:5432/attendance`, so the guard refuses it
one check earlier, as `target_forbidden_database` instead of `target_database_mismatch`. The exit code
the test also asserts (`EXIT_USAGE`) is still correct and the guard still fails closed — only the
refusal-reason string differs, so the test is environment-sensitive to the presence of `.env`.

Environment note: the host interpreter (`Python 3.14.7`, no project dependencies) cannot import the
app (`ModuleNotFoundError: argon2`), which is why the project `.venv` was used. No dependency was
installed, upgraded or removed.

Prior evidence `p6_pytest_final.log` (2026-11-20, 4006 pass markers, 40 skips) predates HEAD by four
commits and is retained as historical only.

---

## 21. Final data integrity

| Area | Expected | Observed | Verdict |
|---|---|---|---|
| Employees | one, same ID, renamed only by B3, inactive only by B4 | 1 row, `CP6B-SYN-20261127-01`, `CP6b Lifecycle Verified 2026-11-27`, `is_active=f`, `created_at` unchanged | PASS |
| Users | unchanged count/roles | 1 row `admin-001`/`Admin`/active, `updated_at` unchanged | PASS |
| Sessions | checkpoint session revoked; residuals documented | 7 rows, 5 revoked; `29d01b15…` revoked 15:47:29.108344Z; `ee1a3532…` live, `b8ee3b04…` expired-unrevoked | PASS (residuals documented) |
| Audit | chain verifies; only expected delta | PASS, 25 records, delta = login + update pair + deactivate pair + logout | PASS |
| Attendance | no events, no checkout | `count=0`, `events=[]`, no checkout sent | PASS |
| Embeddings/models | unchanged, empty | all three paths still empty | PASS |
| Runtime | same IDs/images, no restarts, healthy | identical to preflight, restarts 0, all healthy | PASS |
| Git | unchanged, no tracked edits | same HEAD/branch, no tracked diff | PASS |

---

## 22. Phase 6 acceptance matrix

| Requirement | Evidence | Status | Findings |
|---|---|---|---|
| Docker deployment | `docker ps`/`inspect`: 3 containers, same IDs/images, healthy, 0 restarts | PASS | — |
| Backend runtime | `attendance-backend` healthy, started 14:23:21Z, 0 restarts; every API call served | PASS | — |
| Frontend runtime | `attendance-frontend` healthy, started 13:17:21Z, 0 restarts; all requests traversed the BFF | PASS | — |
| Database readiness | PG 16.16, 4 tables, schema 1–2, reads/writes served | PASS | — |
| Backend/frontend integration | every business/auth call went through `/api/v1/backend/...` and the auth prefix | PASS | — |
| BFF routing allowlist | only allowlisted routes used; anonymous protected routes `401` | PASS | source-reviewed allowlist (8 business + login/me/logout) |
| Authentication | interactive login `200`, four-field identity, `HttpOnly/Secure/SameSite` cookie | PASS | — |
| Login/logout | one login `200`; one logout `204` | PASS | — |
| Session revocation | new session `revoked_at=15:47:29.108344Z`; DB totals 5/7 revoked | PASS | replay probe not executed (probe teardown defect), revocation proven from DB |
| Origin/CSRF protection | forged-Origin mutation refused (`401` anonymous; source requires exactly one trusted Origin) | PASS | authenticated forged-Origin not re-tested (unchanged from CP6-Final) |
| Employee individual read | B1 `200`, four fields, active | PASS | — |
| Employee collection read | B2 `200`, `{employees,count,limit,next_after}`, one row, agrees with B1 | PASS | — |
| Employee update | B3 `200`, rename applied, ID/timestamp preserved, still active | PASS | — |
| Employee deactivation | B4 `200`, `is_active=false`, row retained, name preserved | PASS | — |
| Employee persistence | re-reads and collection after both mutations agree; audit pairs durable | PASS | — |
| RBAC source review | `src/authz.py` single table, fail-closed, 8 permissions | PASS | — |
| RBAC runtime | Admin exercised on all permitted routes | PASS WITH FINDINGS | HR Manager/Operator/Auditor runtime UNTESTED (no such identities; creating them prohibited) |
| Audit integrity | 5 read-only verifications PASS; 19 → 25; hash chain links each pair | PASS | — |
| Audit mutation coverage | exactly one intent+result per mutation; login/logout standalone | PASS | — |
| Attendance API boundary | `401` anonymous, `200` authenticated, exact contract | PASS | — |
| Attendance lifecycle | no check-in route exists; no event could be created | UNTESTED | checkout deliberately not attempted |
| Attendance persistence | ledger empty before/after; no write path available | UNTESTED | emptiness verified, behaviour untested |
| Embedding storage | `/app/data/embeddings` empty after run | PASS | storage verified empty only |
| Model storage | `/app/models` empty after run | PASS | storage verified empty only |
| Biometric pipeline | no samples/embeddings/models present | UNVERIFIED | cannot be validated in this deployment |
| Error handling | sanitized `401` envelopes on every refused route; `204` on logout | PASS | — |
| Automated tests | `.venv` pytest: 4141 passed, 1 failed, 43 skipped, exit 1 | FAIL | `test_cli_refuses_a_wrong_target_before_connecting` fails only because this workspace has a configured `.env`; guard still fails closed, correct exit code |
| Runtime stability | IDs/images/start times/restart counts unchanged; all healthy | PASS | — |
| Security boundaries | no credential in evidence/log/report; `credential_leaked_into_evidence=False`; no direct DB/audit writes | PASS | — |
| Data integrity | one employee, one user, 7 sessions (5 revoked), 25 audit records, empty ledgers | PASS | two residual sessions from earlier checkpoints |

---

## 23. Findings, risks, limitations

**Findings**

1. **F-1 (closed blocker).** The CP6-Final blocker is resolved: interactive Admin authentication
   succeeded and the full lifecycle (read → collection → update → deactivate) is now runtime-verified.
2. **F-2 (probe defect, evidence only).** The probe's teardown expected JSON on `POST /auth/logout`,
   which correctly returns `204` with an empty body, so the replay request did not run and the run
   exited 7. No application behaviour failed; revocation is proven by `revoked_at`. The probe was not
   re-run, because re-running would repeat the update/deactivation mutations, which is prohibited.
3. **F-3 (environment-sensitive test).** One unit test asserts a refusal *reason string* that changes
   when a configured `.env` names the application database `attendance`
   (`target_forbidden_database` vs `target_database_mismatch`). The guard still refuses and returns
   the asserted exit code. Not caused by this checkpoint (no source change) and not a runtime defect;
   it is a test-vs-configuration coupling worth fixing in a later, authorizing checkpoint.
4. **F-4 (capability gap, by design).** Attendance lifecycle and biometric recognition cannot be
   exercised: no check-in route, no samples/embeddings/models. Reported UNTESTED/UNVERIFIED, never PASS.
5. **F-5 (RBAC coverage).** Only an Admin identity exists; three roles remain runtime-UNTESTED. Source
   review and the offline suite are the only evidence for them.

**Risks**

- R-1: The residual live session `ee1a3532…` (idle expiry ~22:44:55Z, absolute
  `2026-11-28 02:44:54Z`) remains usable until expiration if its token were ever recovered. Its token
  is unrecoverable by design; DB revocation was out of scope and prohibited.
- R-2: The expired-but-unrevoked row `b8ee3b04…` is housekeeping debt; it cannot authenticate.
- R-3: Because F-3 shows the negative-provisioning CLI reads `src.config.SETTINGS`, any future
  "live" run of that tool in a workspace with `.env` present takes the forbidden-name refusal path
  first. Behaviour is fail-closed, so the risk is diagnostic ambiguity, not a security hole.

**Limitations of this checkpoint**

- No replay request after logout (§15) and no authenticated forged-Origin request.
- No non-Admin role runtime tests, no user creation, no reactivation.
- Attendance lifecycle, attendance persistence, and the biometric pipeline are untested by design.
- Load, performance and concurrency behaviour under parallel sessions were not measured.

---

## 24. Formal checkpoint decision

**ACCEPT WITH FINDINGS.**

Rationale: the sole blocker from CP6-Final was cleared through legitimate interactive
authentication, and every lifecycle requirement that this deployment can exercise is now verified at
runtime, each mutation independently cross-read through the individual endpoint *and* the collection
endpoint, and each guarded by a read-only audit verification proving exactly one correlated
intent/result pair and nothing else. Deployment, runtime stability, authentication, logout, session
revocation, origin protection, employee CRUD subset, audit integrity, attendance boundary and data
integrity all hold, with the runtime byte-identical to the preflight and Git untouched.

The remaining items are non-blocking and explicitly bounded: attendance lifecycle and biometric
recognition are impossible to exercise in this deployment (no check-in route, empty model/embedding
storage) and are recorded as UNTESTED/UNVERIFIED rather than PASS; three non-Admin roles have no
runtime identity to test against; and one offline unit test fails for an environment-sensitive reason
that is independent of this checkpoint and of the deployed runtime.

It is **not** ACCEPT — PHASE 6 COMPLETE, because those UNTESTED/UNVERIFIED items and the single
failing test would make "complete" an overstatement. It is **not** BLOCKED, because no critical
verification is obstructed by a missing credential, inaccessible system or insufficient evidence —
every gap is either a documented capability limitation of this deployment or an unrelated,
environment-conditioned test expectation.

---

## 25. Recommended next phase (recommendations only — not executed)

1. **Review this checkpoint independently.** Do not start further work from it without that review.
2. **Housekeeping checkpoint for sessions** (separately authorized): retire the expired-but-unrevoked
   row `b8ee3b04…` and let `ee1a3532…` expire naturally; evaluate adding a server-side "revoke all
   sessions for a user" administrative capability so a lost token can be invalidated without DB
   surgery.
3. **Test-hygiene checkpoint:** decouple `tests/test_provision_negative_schema_cases.py` from
   `src.config.SETTINGS` (inject the forbidden-name set, or clear the configuration in the test), so
   the reason-string assertion is deterministic regardless of a developer `.env`. Add a regression
   test that the guard returns a refusal for both orderings.
4. **Attendance checkpoint (Phase 4/5 scope, if still desired):** with an authorized check-in surface
   (camera-driven or an explicit API), verify check-in → checkout, audit pairs, and persistence; then
   re-run the attendance rows of the matrix.
5. **Biometric checkpoint:** provision samples/models in a controlled environment and validate
   detection → embedding → recognition with explicit quality thresholds and false-accept measurement.
6. **RBAC runtime checkpoint:** with authorization to create temporary users (or a seeded test
   deployment), verify `403 PERMISSION_DENIED` for each of the three non-Admin roles on each
   permission boundary.
7. **Probe hardening (optional):** treat `204`/empty bodies as a valid non-JSON observation so the
   teardown can complete the replay check without a false failure.
8. Preserve the current Git state (HEAD `d88658ba…`, branch `main`, no tracked modifications) until
   the review records its own decision; commit nothing from this checkpoint.

---

### Appendix A — Evidence artifacts

| Artifact | Path | Notes |
|---|---|---|
| Interactive lifecycle probe | `tmp/cp6b-activation/authenticated_lifecycle_probe.py` | new, single-shot, getpass, audit gates, `finally` teardown; untracked |
| Probe evidence log | `tmp/cp6b-activation/authenticated-lifecycle-resume.log` | 128 lines, 11 840 bytes, sanitized; matched by `.gitignore` (`*.log`) |
| Offline test log | `tmp/cp6b-activation/pytest-at-head.log` | 4141 passed / 1 failed / 43 skipped, `PYTEST_EXIT=1` |
| This report | `tmp/cp6b-activation/CP6-Authenticated-Lifecycle-Resume-report.md` | 25 sections + appendices |
| Prior checkpoints | `tmp/cp6b-activation/CP6-Final-Report.md`, `CP6b-Session-Revocation-report.md`, `final_lifecycle_probe.py` | unchanged |

### Appendix B — Credential hygiene statement

The Admin password was entered by the operator at a hidden `getpass` prompt in a local terminal,
existed only in the probe process's memory for the duration of one login request, and was deleted
immediately afterwards. It was never read from `.env`, the environment, source, logs, shell history or
the database; never written to disk, passed on a command line, printed, hashed into evidence or
included in this report. The session cookie value was likewise memory-only and never printed; the
probe computed `credential_leaked_into_evidence=False` before clearing its cookie jar. A pattern scan
of the evidence log for `va_session=`, `set-cookie:`, password fields, bearer tokens and `secret=`
returned no matches. This report contains no password, cookie, session token or personal data — only
the synthetic employee's own identifier and the verification name.
