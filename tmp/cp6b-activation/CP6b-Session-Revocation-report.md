# CP6b-Session-Revocation — Controlled Cleanup Checkpoint Report

**Checkpoint:** CP6b-Session-Revocation
**Environment:** local workstations deployment (`attendance-backend`, `attendance-frontend`, `attendance-db`)
**Repository:** `C:\Users\olibe\Desktop\AI-Powered-Visual-Attendance-System`, branch `main`
**Clock reference:** database `now()` = `2026-11-27 15:06:06.570227+00` at the final read
**Outcome:** **BLOCKED** — target uniquely identified, but the sole authorized revocation instrument (the probe's own `va_session` credential) no longer exists, so **no logout request was issued**
**Mutations performed by this checkpoint:** **none** (no HTTP state-changing request, no SQL write, no container action, no Git write)

---

## 1. Checkpoint name and scope

CP6b-Session-Revocation is a cleanup-only checkpoint with a single intended action: revoke the one
live authenticated session left behind by the previously accepted CP6b Employee Lifecycle probe,
using the application's normal logout endpoint exactly once, then verify read-only.

In scope:

- read-only preflight of Git, containers, database session state and data baseline;
- re-identification of the residual session from existing evidence and safe metadata;
- at most one authenticated logout call presenting **only** the probe's own session;
- read-only post-action verification (session state, replay, audit chain, data, runtime);
- this report.

Explicitly out of scope and not performed: employee create/update/deactivate/delete, attendance
check-in/check-out, user or role changes, embeddings/models/biometrics, container
restart/rebuild/recreate/stop/start, source/config/env/test edits, any Git write, any direct
database mutation, revocation of any session other than the identified target, and any resume of
CP6b Employee Lifecycle testing (including CP6b-Lifecycle-Resume). Phase 6/Phase 7 was not advanced.

## 2. Authorization boundaries

Boundaries applied to every step below:

| Boundary | Status |
|---|---|
| Git read-only (no stage/commit/push/pull/fetch/reset/checkout/stash/clean/rebase) | Honored — read commands only |
| No container mutation | Honored — `docker ps`, `docker inspect`, `docker logs`, `docker exec` read-only commands |
| No database mutation | Honored — `SELECT` only |
| No source/config/env/test modification | Honored — no file writes outside this report |
| No second session creation (no re-login) | Honored — no authentication request was sent |
| At most one logout request, no retries at any layer | Honored trivially — zero logout requests sent (see §7) |
| No alternative revocation mechanism | Honored — no DB update, no admin tool, no session-table write |
| No credential/cookie/token/password printed or stored | Honored — see §6 and §7 |
| No repair of any issue found | Honored — findings reported, nothing fixed |

Sanitization: no `va_session` value, cookie header, password, `Authorization` header or
`session_token_hash` value appears in this report or in any captured output. Session rows are
described by `issued_at` / `expires_at` / `revoked_at` and an ordinal only.

## 3. Preflight Git state

| Item | Value |
|---|---|
| Repository path | `C:\Users\olibe\Desktop\AI-Powered-Visual-Attendance-System` |
| Branch | `main` |
| HEAD | `d88658baa01e72207a9b0ea22b5a662cba62290d` |
| HEAD subject | `Add employee lifecycle and runtime verification scripts` (committed `2026-11-27 18:02:07 +0300`) |
| `git status --porcelain` | empty (clean working tree) |
| `git rev-parse HEAD` after the checkpoint | `d88658ba…` (unchanged) |

**Baseline discrepancy (reported, not modified).** The CP6b lifecycle preflight recorded HEAD
`387daf18…` with two expected working-tree entries: `M backend/Dockerfile` and `?? tmp/cp6b-activation/`.
At this checkpoint's preflight both are gone because HEAD advanced by one commit, `d88658b`, which
committed exactly those artifacts:

```
 backend/Dockerfile                               |  23 ++
 tmp/cp6b-activation/CP6b-Activation-D-report.md  | 323 +++++
 tmp/cp6b-activation/CP6b-Activation-E-report.md  | 320 +++++
 tmp/cp6b-activation/CP6b-B2-Diagnostic-report.md | 316 +++++
 tmp/cp6b-activation/anon_probe.txt               |  14 +
 tmp/cp6b-activation/backend-log-e.txt            |  72 +
 tmp/cp6b-activation/baseline.txt                 |  21 +
 tmp/cp6b-activation/lifecycle_verify.py          | 271 +++++
 tmp/cp6b-activation/list-body-runtime.txt         |   1 +
 tmp/cp6b-activation/post-activation-state.txt    |  73 +
 tmp/cp6b-activation/preflight-lifecycle.txt      |  94 +
 tmp/cp6b-activation/runtime_verify.py            | 257 +++++
 tmp/cp6b-activation/runtime_verify_e.py          | 221 +++++
 13 files changed, 2006 insertions(+)
```

No unexpected third-party edits are present: the diff contains only the previously known Dockerfile
apt layer (OpenCV runtime libraries) and the previously known checkpoint evidence directory. This
commit was made outside this checkpoint (its timestamp precedes the checkpoint); it was neither
created nor altered here and is reported per the "report unexpected changes without modifying them"
rule. `tmp/cp6b-activation/` is not git-ignored, so its evidence is now tracked rather than untracked.

## 4. Preflight container state

| Container | Container ID | Image ID | Health | Running | Restarts | Started |
|---|---|---|---|---|---|---|
| `attendance-backend` | `5e1cd0c7c954…` | `sha256:a1f12b8b370d…` | healthy | true | 0 | `2026-11-27T14:23:21Z` |
| `attendance-frontend` | `3373b039a865…` | `sha256:e7404eaaaf43…` | healthy | true | 0 | `2026-11-27T13:17:21Z` |
| `attendance-db` | `9e538e13d202…` | `sha256:cd0e9518bda5…` | healthy | true | 0 | `2026-11-27T13:02:42Z` |

All three are in the expected running/healthy state, with the backend on the CP6b-Activation-E image
and zero restarts — i.e. the same activation state accepted at CP6b-Activation-E. Unrelated
containers (`academic-assignment-helper-backend`, `academic-assignment-helper-db`, `n8n`, and two
exited welcome-image containers) were left untouched and are outside this system's scope.

## 5. Session baseline

Read from `user_session` (columns: `session_token_hash` PK, `user_id`, `issued_at`, `expires_at`,
`absolute_expires_at`, `revoked_at`, `last_seen_at`). Six rows, one user (`admin-001`):

| # | issued_at | expires_at (idle) | absolute_expires_at | revoked_at | live |
|---|---|---|---|---|---|
| 1 | `2026-11-25 18:04:18.900439+00` | `2026-11-26 02:04:18+00` | `2026-11-26 06:04:18+00` | `2026-11-26 13:25:16+00` | f |
| 2 | `2026-11-26 15:22:53.009883+00` | `2026-11-26 23:22:55+00` | `2026-11-27 03:22:53+00` | `2026-11-26 15:22:55+00` | f |
| 3 | `2026-11-26 15:59:02.832690+00` | `2026-11-26 23:59:03+00` | `2026-11-27 03:59:02+00` | — (none) | f (expired) |
| 4 | `2026-11-27 13:24:31.190122+00` | `2026-11-27 21:24:47+00` | `2026-11-28 01:24:31+00` | `2026-11-27 13:24:47+00` | f |
| 5 | `2026-11-27 14:27:43.603616+00` | `2026-11-27 22:27:51+00` | `2026-11-28 02:27:43+00` | `2026-11-27 14:27:51+00` | f |
| **6** | **`2026-11-27 14:44:54.566956+00`** | **`2026-11-27 22:44:55+00`** | **`2026-11-28 02:44:54+00`** | **— (none)** | **t** |

Aggregates: total 6, revoked 4, **live 1**, expired-but-unrevoked 1.

Row 3 is a pre-existing expired-but-unrevoked session from `2026-11-26` (a prior checkpoint's
teardown gap). It is **not** the target and was deliberately left alone: revoking sessions other than
the identified target is prohibited. No additional live session was discovered.

## 6. Target identification method (sanitized)

The residual session was identified by correlating the accepted lifecycle-probe record with the only
live row, using non-secret metadata only:

1. The lifecycle probe's login step, as recorded in the accepted CP6b evidence, succeeded at
   `2026-11-27 14:44:54.566956+00` (idle expiry set at `14:44:55.565179`, matching `last_seen_at`).
2. Exactly one row in `user_session` carries that `issued_at`: row 6
   (`2026-11-27 14:44:54.566956+00`, `user_id = admin-001`, `revoked_at IS NULL`).
3. That row is also the **only** live session in the table (live = 1), so the identification is
   unique both by timestamp and by cardinality.
4. Lifecycle corroboration: the probe ran unauthenticated-safe steps only up to B2 and aborted with
   `STOP` before its teardown block, which is why this row — unlike rows 4 and 5 from earlier
   checkpoints — has no `revoked_at`.
5. The probe's own source confirms the credential was held only in a process-local dict
   (`_jar: dict[str, str]`), written to no file; the process exited at the `STOP`.

**Confidence: high (unique).** Identification therefore succeeded. What failed is actability, i.e.
possession of the credential that the endpoint requires — see §7.

No session token, cookie value, or `session_token_hash` value was read into this report; the hash
column was never selected.

## 7. Logout request evidence

**No logout request was issued.** The endpoint cannot revoke a nominated session, and the only
session this checkpoint is authorized to present is no longer in anyone's possession.

Implementation fact (verified in source, not inferred):

- `POST /api/v1/auth/logout` (`src/api_logout.py`) revokes **the session the request presents**:
  `token = request.cookies.get(SESSION_COOKIE.name)` → `sessions.revoke_session(token)`. The route
  explicitly "never reads the body and no query parameter is consulted, so a client cannot nominate
  a different session to revoke."
- Therefore revoking row 6 requires the raw `va_session` value minted at `14:44:54`.

Credential availability (each check read-only; results are counts, no values):

| Possible location | Result |
|---|---|
| Probe process memory (`_jar`) | Process exited after `STOP`; memory is gone |
| Cookie jar / credential file in `tmp/cp6b-activation/` | None exists (no file matching cookie/jar/token/cred names) |
| Probe source itself | Stores the cookie in memory only; prints `cookie_present=True`/`False` only |
| Backend container logs | 0 occurrences of `va_session`, 0 of `cookie:`, 0 of `authorization` |
| Frontend container logs | 0 occurrences of `va_session`, 0 of `cookie` |
| `user_session` table | Stores `session_token_hash` (a 64-char digest) only — non-invertible by design |

Because the raw token is irrecoverable, the authorized action could not be attempted. The two
remaining mechanical options are both prohibited by this checkpoint: re-authenticating would create a
**new** session (a second session, explicitly forbidden, and it would not revoke row 6 anyway since
logout only revokes the presented session), and setting `revoked_at` in the database is an explicit
prohibition ("Do not use direct database mutation to revoke the session", "Do not attempt an
alternative revocation mechanism").

Request evidence table (as required):

| Field | Value |
|---|---|
| Method / endpoint | `POST /api/v1/auth/logout` — **not sent** |
| HTTP status | n/a (no request) |
| Response content type | n/a |
| Response byte length | n/a |
| Sanitized response outcome | n/a |
| Request timestamp | n/a |
| Duration | n/a |
| Retries | 0 (none possible, none attempted) |

## 8. Revocation outcome

**BLOCKED.**

- Target identification: **PASS (unique)**.
- Exactly one logout request issued: **not applicable — zero requests, because the credential is gone**.
- Session confirmed revoked: **NO — row 6 remains `revoked_at IS NULL`**.
- Replay authentication rejected: **not performable** (no credential to replay).
- Audit integrity: **PASS, unchanged (18 records)**.
- Employee/attendance data unchanged: **PASS**.
- Runtime/container state unchanged: **PASS**.
- Prohibited actions: **none performed**.

Per the checkpoint's own vocabulary, an `UNCERTAIN` verdict would require that a logout was attempted
once with an unconfirmable result. No request was sent, so `UNCERTAIN` would misdescribe the state.
`FAIL` would imply an attempted action that did not take effect. The accurate classification is
`BLOCKED`: the authorized mechanism's precondition (possession of the probe's session credential)
cannot be met, and every fallback is prohibited.

## 9. Post-action session state

Read after the (empty) action:

| Metric | Preflight | Post-action |
|---|---|---|
| Total sessions | 6 | 6 |
| Revoked sessions | 4 | 4 |
| Live sessions | 1 | 1 |
| Expired-but-unrevoked | 1 | 1 |
| Target (row 6) `revoked_at` | NULL | **NULL (still unrevoked)** |
| Target still live | true | **true** |

Target row re-read directly by its `issued_at`: `unrevoked = t`, `live = t`.

Residual exposure window (from the DB clock, `now() = 2026-11-27 15:06:06Z`): the session remains
valid until idle expiry `2026-11-27 22:44:55Z` (≈ 7 h 39 m later) and cannot outlive its absolute
expiry `2026-11-28 02:44:54Z` (≈ 11 h 39 m later) regardless of activity. It will therefore lapse on
its own if nothing renews it; no background process is holding it.

## 10. Replay verification

**Not performed — not performable.** A replay check requires the same session credential the
revocation requires, and that credential no longer exists (§7). No substitute request was made: the
checkpoint forbids mutation endpoints for verification, and no authentication attempt of any kind was
sent (zero HTTP requests in this checkpoint overall).

Consequently the "revoked credential is rejected" property is **unverified for this session**. It is
not evidence of a defect in the logout path: that behavior was already verified at
CP6b-Activation-D/E with a live cookie (`logout → 204`, replay `GET /me → 401 AUTHENTICATION_REQUIRED`),
and `src/api_logout.py` revokes by token digest on the presented cookie only.

## 11. Audit-chain verification and audit delta

`python -m tools.audit_verify` (read-only; explicitly reports "no journal, manifest or archive was
modified or repaired"):

| Field | Preflight | Post-action |
|---|---|---|
| Verification | **PASS** | **PASS** |
| Journal | `/app/data/audit/audit.jsonl` | unchanged |
| Records verified | 18 | **18** |
| Global sequence | `1..18` | `1..18` |
| Segments | 1 (`2026-11-001`), no archived segments, 0 manifest entries | unchanged |
| First timestamp | `2026-11-25T16:05:23.417222Z` | unchanged |
| Last timestamp | `2026-11-27T14:44:55.117315Z` | unchanged |
| Final record hash (first 8) | `04de992a…` | **`04de992a…` (identical)** |
| Coverage | full-record-chain, no anchor-only segments, none unverified | unchanged |

**Expected delta: none, and none observed.** The implementation would emit one best-effort
`auth.logout` record (`AuditAction.AUTH_LOGOUT`) on a successful logout, taking the chain to 19; since
no logout request was sent, the chain correctly stayed at 18 with the same terminal hash. So the
audit delta is consistent with "nothing happened", not with a silently swallowed event. Note the
implementation's own design: a logout carrying **no** cookie records nothing at all, so a
cookie-less "logout" would not have been auditable evidence of revocation anyway.

## 12. Employee/data integrity

| Item | Value |
|---|---|
| `employee` rows | 1 |
| Synthetic employee | `CP6B-SYN-20261127-01` present, **intact** |
| `full_name` | `CP6b Synthetic Test Employee` (unchanged) |
| `is_active` | `t` (unchanged; not deactivated by this checkpoint) |
| `created_at` | `2026-11-27 14:44:55.019914+00` (unchanged) |
| `app_user` rows | 1 — `admin-001` / `admin`, role `Admin`, active |
| Roles/permissions | unchanged (no role or grant touched) |
| `schema_version` | max version 2 (unchanged) |

Schema note (finding, not a defect of this checkpoint): the deployed `attendance` database contains
only `app_user`, `employee`, `schema_version`, `user_session`. There are **no** `attendance_record`,
embedding or model tables in this deployment, so "attendance/embeddings/models unchanged" is
vacuously true here — those objects do not exist to be altered. Earlier checkpoint reports that
described those tables as "empty" should be read as "absent in this deployment".

No biometric or personal data was read or disclosed.

## 13. Runtime stability

| Container | ID pre | ID post | Image pre/post | Health pre/post | Restarts pre/post |
|---|---|---|---|---|---|
| `attendance-backend` | `5e1cd0c7c954…` | `5e1cd0c7c954…` | `a1f12b8b370d…` | healthy / healthy | 0 / 0 |
| `attendance-frontend` | `3373b039a865…` | `3373b039a865…` | `e7404eaaaf43…` | healthy / healthy | 0 / 0 |
| `attendance-db` | `9e538e13d202…` | `9e538e13d202…` | `cd0e9518bda5…` | healthy / healthy | 0 / 0 |

No restart, rebuild, recreation, stop or start occurred; container IDs, image IDs, health and restart
counts are identical, and start timestamps are unchanged. Git HEAD and working-tree cleanliness are
also unchanged by the checkpoint (`d88658b…`, clean).

## 14. Findings and limitations

**F-1 (blocking) — the authorization model and the evidence trail are incompatible.** The logout
endpoint revokes only the presented session, and the lifecycle probe's own design (correctly) never
persisted its credential — the report deliverables and the sanitization rules forbid storing it. The
consequence is structural, not incidental: **any** process that inherits a probe's residual session
cannot revoke it through the authorized endpoint afterwards. Cleanup therefore has to be part of the
probe's teardown, or the probe must be run with a teardown-guaranteeing wrapper (e.g. logout in a
`finally` block for every exit path including `Stop`).

**F-2 (limitation) — revocation is unverified for this session.** No replay test was possible, so the
post-revocation state of row 6 is unknown rather than verified. Only its current unrevoked/live state
is established.

**F-3 (limitation) — natural expiry, not revocation.** Row 6 lapses at idle expiry
`2026-11-27 22:44:55Z` / absolute `2026-11-28 02:44:54Z`. Expiry is not equivalent to revocation:
`revoked_at` stays NULL and the row will look identical to the pre-existing expired-unrevoked row 3.
If the audit and session hygiene require an actual `auth.logout` event, expiry does not produce one.

**F-4 (non-blocking) — Git baseline moved.** HEAD advanced `387daf18…` → `d88658b…`, committing
`backend/Dockerfile` and the whole `tmp/cp6b-activation/` evidence tree, leaving a clean working tree.
This was outside the checkpoint. Side effect worth noting: checkpoint evidence, including probe
sources, is now version-controlled rather than local-only.

**F-5 (non-blocking) — second residual session.** Row 3 (`2026-11-26 15:59:02`) is expired but never
revoked, from an earlier checkpoint's teardown gap. Out of scope here and left untouched; it confers
no access (expired) but is the same hygiene class as F-1.

**F-6 (observation) — tests exist for the intended behavior.** `tests/test_api_logout.py` covers
successful logout, cookie deletion, idempotency for absent/malformed/unknown/already-revoked tokens,
and Origin enforcement; `tests/test_api_audit.py` covers `auth.logout` audit emission (actor vs null
actor vs no-cookie). These were not run in this checkpoint (no test execution was authorized) and are
cited only as the contract the observed behavior matches.

**F-7 (scope note) — no attendance tables exist** in this deployment (§12), so several "unchanged"
assertions are vacuous rather than verified-against-data.

## 15. Final checkpoint decision

**BLOCKED — cleanup not performed; no mutation of any kind occurred.**

What passed: preflight state establishment (Git, containers, session table, data baseline), unique
target identification (single live session, `issued_at 2026-11-27 14:44:54.566956+00`), audit-chain
verification (PASS, 18 records, `1..18`, terminal hash `04de992a…` before and after), employee/user
data integrity (synthetic employee `CP6B-SYN-20261127-01` intact and active, one Admin user, schema
version 2), and runtime stability (identical container IDs/images/health/restarts).

What blocked it: the authorized revocation instrument — the probe's raw `va_session` credential — is
irrecoverable (memory-only in a finished process, absent from disk and from both containers' logs, and
stored server-side only as a non-invertible digest). Logout cannot target a nominated session, and
both fallbacks (creating a new session, or writing `revoked_at` in the database) are explicitly
prohibited. Reporting `BLOCKED` with zero requests sent is the only outcome consistent with the
checkpoint's evidence-preservation rules.

State left behind: one live session (row 6) with ~7 h 39 m of idle validity remaining at the final
read, and one pre-existing expired-unrevoked session (row 3). Nothing was repaired, retried, or
compensated for.

**Awaiting explicit authorization before any further action.** Options that would each require a new,
separately authorized checkpoint: (a) accept natural expiry and record the hygiene gap in the owner
ledger; (b) authorize a session-administration path for cleanup (e.g. an audited admin revocation
tool) and apply it to rows 6 and 3; (c) authorize a fresh login + logout in a controlled sequence that
also proves revocation, while accepting that it creates an additional session. This checkpoint does
not begin CP6b-Lifecycle-Resume, does not touch employee lifecycle, and does not advance Phase 6/7.
