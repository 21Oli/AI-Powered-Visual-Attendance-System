# CP6b-Activation-D Final Report

Diagnostic checkout, read-only. Date: 2026-11-27. No remediation performed.

## 1. Verdict

**BLOCKED** — the diagnosis is complete, but the runtime is **not** safe to continue
CP6b employee verification on. Two independent deployment defects must be fixed first:
the running backend cannot execute any business route, and the CP6b-R2 Origin guard is
not present in the running backend at all.

## 2. Preflight

### Git (read-only)

```
git rev-parse --show-toplevel   -> C:/Users/olibe/Desktop/AI-Powered-Visual-Attendance-System
git rev-parse --abbrev-ref HEAD -> main
git rev-parse HEAD              -> 387daf18fc126c90f10815323ef40918382a1beb
git status --porcelain=v1       -> ?? tmp/cp6b-activation/
git diff --stat / --cached      -> empty / empty
```

HEAD is the CP6b-R2 commit (`2026-11-26T21:27:10+03:00`). No tracked change since
CP6b-Activation; the only untracked path is this checkpoint's artifact directory.

### Docker

```
docker version            -> server/client 29.8.1, context desktop-linux
docker compose version    -> v5.5.1
```

| container | id | image | image created | started | restarts | health |
|---|---|---|---|---|---|---|
| attendance-frontend | 3373b039a865 | e7404eaaaf43 | 2026-11-26T19:44:28Z | 2026-11-27T13:17:21Z | 0 | healthy |
| attendance-backend | 8943f482c809 | 663bd7a66e0b | 2026-11-26T15:00:00Z | 2026-11-27T13:10:26Z | 1 | healthy |
| attendance-db | 9e538e13d202 | cd0e9518bda5 | 2026-11-24T04:31:04Z | 2026-11-27T13:02:42Z | 0 | healthy |

Backend `FinishedAt=13:10:02Z`, `ExitCode=0`. Ports: frontend `0.0.0.0:3000->3000`;
backend `8000/tcp` (expose only); db `5432/tcp` (expose only).

Networks: frontend → `frontend-net` only; backend → `frontend-net` + `database-net`;
db → `database-net` only. Matches `docker-compose.yml`.

Volumes (five) and mounts:
`attendance-data -> /app/data/attendance`, `audit-data -> /app/data/audit`,
`embedding-data -> /app/data/embeddings`, `models-data -> /app/models` (ro),
`db-data -> /var/lib/postgresql/data`.

## 3. Probe script review

`tmp/cp6b-activation/runtime_verify.py` (19 authenticated requests, fixed order):

1. `POST /api/v1/auth/login` (trusted Origin), stores `va_session` from `Set-Cookie`
2. `GET /api/v1/auth/me`
3. `GET /api/v1/backend/api/v1/employees`
4. `GET /api/v1/backend/api/v1/attendance`
5. `GET .../employees` + untrusted Origin (read)
6. `GET /api/v1/auth/me` + untrusted Origin (read)
7–18. four guarded mutations × {untrusted, missing, malformed}:
   `POST /employees` body `{}`, `PATCH /employees/{id}` body `{}`,
   `POST /employees/{id}/deactivate`, `POST /attendance/{id}/checkout`
19. `POST /employees/{id}/deactivate` + trusted Origin, nonexistent id
20. `POST /attendance/{id}/checkout` + trusted Origin, nonexistent id
21. `POST /api/v1/auth/logout`, then `GET /api/v1/auth/me` (replay)

Origin construction: `UNTRUSTED="http://evil.example"`, `MALFORMED="null"`, "missing" is
an **empty** Origin header (`raw_origin=True` → `origin: ""`), so it is an
absent-value header rather than a header-less request.

Transport: one fresh `http.client.HTTPConnection` per request (no client-side keep-alive),
60 s client timeout, cookies in a module dict, only `va_session` sent, one attempt
(`retries=0`).

Mutation risk: none. Create/update bodies `{}` are schema-invalid; deactivate/checkout
carry no body and use `CP6b-NONEXISTENT-0000`; no real employee id appears anywhere.
Confirmed afterwards by data (section 7).

Expectation correctness: the expected `403 ORIGIN_NOT_ALLOWED` is correct **for the
intended build**. In FastAPI 0.162.0 `solve_dependencies` resolves `Depends`
sub-dependencies (utils.py:676) before body fields (utils.py:758), so with the guard
deployed a forged mutation answers 403 before the body 422. The 404 expectations for
trusted-Origin nonexistent ids are the documented contract, but they presuppose that the
handler can import its own dependencies — which the running image cannot.

## 4. Frontend/BFF diagnosis

`frontend/src/lib/server/proxy.ts` — timeout `PROXY_REQUEST_TIMEOUT_MS = 8000`; the four
mutations and login/logout set `forwardsOrigin`; `forwardsOrigin` forwards the browser
value verbatim and never synthesizes one; only `va_session` is forwarded, and only on
table-approved routes; error envelopes are `PROXY_*` codes.
`handler.ts` — a single `fetch` with `AbortSignal.timeout`, `redirect:"manual"`,
`cache:"no-store"`, **no retry**; timeout → 504 `BACKEND_TIMEOUT`, any other fetch
failure → 502 `BACKEND_UNAVAILABLE`, unexpected throw → 500 `PROXY_INTERNAL_ERROR`.

Observed codes are **not** frontend codes: `INTERNAL_ERROR`, `REQUEST_INVALID`,
`AUTHENTICATION_REQUIRED` are backend envelopes passed through unchanged. Frontend logs
contain only the Next.js start banner (the BFF logs nothing).

Classification:

| response | origin |
|---|---|
| 504 `BACKEND_TIMEOUT` | frontend timeout (8 s), caused by a >8 s cold import in the handler |
| 500 `INTERNAL_ERROR` | backend handler exception, passed through |
| 422 `REQUEST_INVALID` | backend FastAPI body validation (`src/api.py:331`) |
| 502 `BACKEND_UNAVAILABLE` | frontend transport failure; **no** backend access-log line |
| 403 expected | never produced — guard absent in the deployed backend |

## 5. Backend diagnosis

### RC-1 — OpenCV cannot be imported in the container (500 / 504)

```
/app/src/enrollment.py:122: import cv2
ImportError: libxcb.so.1: cannot open shared object file: No such file or directory
```

Reached from `src/api.py` handler-level `from src.api_service import employee_payload`
→ `api_service` → `attendance` → `temporal_verification` → `face_recognition` →
`enrollment` → `cv2`. `backend/Dockerfile` installs only
`build-essential pkg-config libpq-dev curl`; `requirements.txt` pins
`opencv-python==5.0.0.93` (non-headless); `ldconfig -p` inside the container reports
**0** `libxcb.so` and **0** `libGL.so`.

Consequence: `GET /employees`, `GET /attendance`, deactivate, checkout and update all
die in the handler. The first business request after the process restart pays the cold
import (~8.4 s, measured: `me` completed 13:24:33, first unhandled error 13:24:42) and is
cut off by the 8 s proxy timeout → 504; the following attempts fail fast → 500.

Log evidence: 8 `unhandled error while handling a request` lines in the probe window —
list 1, attendance 1, deactivate 4, checkout 2 — exactly matching the 500/504 set; the
two 502s have no backend line at all.

### RC-2 — the running backend predates CP6b-R2 (422 instead of 403)

```
docker exec attendance-backend grep -nE 'mutation_origin_guard|require_trusted_origin' /app/src/api.py   -> no match (rc=1)
docker exec attendance-backend sha256sum /app/src/api.py /app/src/api_login.py
  -> da9d3e18… / 769e11f1…     (working tree: daa3964d… / 7d35be36…)
```

Deployed signatures:

```
def create_employee(payload, request, principal=guard(...))            # no _origin param
def deactivate_employee(employee_id, request, principal=guard(...))    # no _origin param
```

The backend image was built `2026-11-26T15:00:00Z`; HEAD landed
`2026-11-26T18:27:10Z`. CP6b-Activation rebuilt **only** the frontend, so the guard
never reached the runtime. Therefore:

* untrusted/missing/malformed-Origin create and update with `{}` fail at body validation
  → 422 `REQUEST_INVALID` (the guard cannot run because it does not exist);
* deactivate/checkout have no body, so they enter the handler, pass auth+RBAC, and crash
  at the cv2 import → 500;
* trusted-Origin nonexistent-id deactivate/checkout → 500 instead of 404 for the same
  reason.

No request reached repository or business logic: the failing import is the first
statement in each handler body, before `_begin_mutation` and before any repository call.

### Validation ordering (answer)

Deployed: guard absent → nothing precedes body validation, so 422 wins.
Intended (HEAD): `Depends` sub-dependencies run before body fields, so the Origin/RBAC
dependencies answer 403 before a 422 is possible. The ordering requirement is satisfiable
as written; it simply is not deployed.

### Startup

`13:06:01–13:10:02` the G2/G8 startup gate deferred 20 times and then refused to serve
(`startup database gate exhausted its 20 attempt(s) in 268.2s`); the container exited 0
and the restart policy started it again at `13:10:26`; the second gate passed. Health
checks have been green since.

## 6. Origin / CSRF assessment

| claim | status |
|---|---|
| guard present in deployed backend source | **CONFIRMED absent** (grep + sha256) |
| frontend forwards Origin unchanged | **CONFIRMED** (source; login 200 against a backend whose login guard requires an exact trusted origin) |
| backend trusts only configured origins (login/logout path) | **CONFIRMED** for the login path |
| cookie forwarded only on approved routes | **CONFIRMED by source**; not separately probed at runtime |
| session revoked after logout | **CONFIRMED** (`revoked_at=13:24:47Z`, replay 401) |
| failed mutations changed data | **CONFIRMED none** (DB, audit, journal) |
| deployed frontend/backend pair coherent | **NO** — transport is coherent (login/me/logout end-to-end), the CP6b-R2 boundary is not |

CSRF runtime protection for the four business mutations is **not in effect**. It is not
"unverified" — it is absent, because the code is not in the running image. The only
reason the forged-Origin probes wrote nothing is the unrelated OpenCV crash.

## 7. Database noninterference

```
before (baseline.txt 2026-11-26T18:34Z)   after (2026-11-27)
employees 0                               employees 0           (min/max: none)
users 1, active 1                         users 1, active 1
sessions 3, live 1                        sessions 4, revoked 3, expired-unrevoked 1, live 0
ledger 1,2                                ledger 1,2 (2 rows)
```

DB identity: database `attendance`, role `attendance_admin`, PostgreSQL 16.16.
`max(revoked_at) = 2026-11-27 13:24:47Z` = the probe's logout. The delta is exactly one
session: the probe login, subsequently revoked by logout; the baseline's live session is
now expired and **not** revoked. No unexplained revocation, no employee rows.

## 8. Audit journal

`docker exec -w /app attendance-backend python -m tools.audit_verify` → **PASS**, exit 0.
9 records (baseline 6), sequence 1..9, 5383 bytes (baseline 3586), one segment
`2026-11-001`, no manifest/archives, coverage `full-record-chain`.
Final hash now `264ec5b0899110708921017cda8447386317b2cb43d45284aab78c2e17fa4e90`
(baseline identifier `4a77bd0d…`).

Action/outcome census (sanitized): `auth.login success 4`, `auth.login denied 1`,
`auth.logout success 2`, `first_admin.provision success 1`,
`first_admin.provision uncertain 1`. Delta since baseline = exactly three records:
the failed login (13:21:35), the successful login (13:24:33), the logout (13:24:48).
**Zero** `employee.*` or `attendance.*` events: no mutation intent or result was ever
written, consistent with the crash occurring before `_begin_mutation`.

## 9. Attendance journal, embeddings, models

`/app/data/attendance` empty, `/app/data/embeddings` empty, `/app/models` empty — identical
to baseline; no new files, no biometric reads.

## 10. Container lifecycle

```
/academic-assignment-helper-backend  started 13:02:44.65  finished 13:02:04.94
/academic-assignment-helper-db       started 13:02:44.96  finished 13:02:03.54
/n8n                                 started 13:02:43.76  finished 13:02:04.94
/attendance-db                       started 13:02:42.71  finished 13:02:04.94
/attendance-backend                  started 13:10:26.47  finished 13:10:02.83  restarts=1
```

Host `LastBootUpTime = 2026-11-25T13:39:26+03:00` — **no host reboot**.
Docker Desktop processes started 15:57–16:04 local (12:57–13:04Z).
`docker events --since 12:55 --until 13:30` returned **no** events (daemon history does
not survive a restart).

**Confirmed by direct evidence:** all containers of three unrelated projects restarted
within ~2 s of each other at 13:02:42–44, i.e. the Docker engine / WSL2 VM restarted;
this was not a Compose action (a compose action cannot restart n8n or the assignment
helper), and the frontend recreate happened at 13:17:09, afterwards.
**Confirmed:** backend `RestartCount=1` is explained by its own startup DB gate: it
started with the engine, failed the gate 20 times, exited 0 at 13:10:02, and the
`unless-stopped` policy restarted it at 13:10:26.
**Not determinable:** why the engine restarted (Docker Desktop logs are outside this
workspace and were not read; no event history retained). A plausible trigger is the
43-minute frontend image build that was running at the time, but that is unverified.

## 11. Security findings

| # | severity | finding | evidence class |
|---|---|---|---|
| 1 | High | CP6b-R2 Origin guard absent from the running backend; forged-Origin mutations reach auth/RBAC and handler code | confirmed (sha256 + grep + signatures) |
| 2 | High | No business route can run in the container (`cv2`/`libxcb`) — availability defect, also the reason no write occurred | confirmed (traceback + ldconfig + requirements) |
| 3 | Medium | Proxy timeout 8 s is below worst-case cold import; no retry on transport failure | confirmed (constant + measured 8.4 s) |
| 4 | Medium | Intermittent 502 on identical request shapes with no backend log line | confirmed (log census); mechanism not determinable |
| 5 | Low | Backend needs one restart after engine restart to pass the startup gate | confirmed (gate log) |

## 12. Scope compliance

Read-only throughout: `git rev-parse/status/diff/log`; `docker version/info/ps/inspect/logs/
events/volume ls`; `docker exec` `grep`, `sha256sum`, `ldconfig -p`, `ls`, `wc`,
`python -m tools.audit_verify` (self-declared read-only), `psql` `SELECT` only.
No probe rerun, no login retry, no container/image/volume mutation, no compose action, no
DB or journal write, no `.env` or source edit, no git write. The only file created is this
report. No credential, cookie, token, hash-of-secret or raw sensitive header is recorded.

## 13. Recommended remediation (not implemented)

1. **P1** Rebuild and restart the backend only, from HEAD, so the CP6b-R2 guard exists:
   `docker compose build backend` then `docker compose up -d --no-deps backend`.
2. **P1** Repair the container's OpenCV runtime — install `libxcb1 libGL1 libglib2.0-0`
   in `backend/Dockerfile`, **or** switch to `opencv-python-headless` — and/or stop the
   API package from importing the camera/face chain (`api_service` → `attendance` →
   … → `enrollment` → `cv2`) so read/API paths import no OpenCV at all.
3. **P1** Do not treat the 403 behaviour as verified until the rebuild is live and a
   single authenticated pass reproduces 403 before 422.
4. **P2** Align `PROXY_REQUEST_TIMEOUT_MS` with worst-case cold-start, and if transport
   resilience is wanted, retry only connection-level failures on idempotent GETs — never
   on mutations.
5. **P2** Root-cause the intermittent 502 (undici keep-alive vs. uvicorn
   `timeout_keep_alive`) by inspecting both sides' connection behaviour, not by adding
   blind retries.
6. **P3** Capture the engine-restart trigger (Docker Desktop / WSL logs) during the next
   long build so finding 5 is not left unexplained.

## 14. Recommended next checkpoint

**CP6b-Activation-E — Backend image rebuild and container runtime repair verification**

Scope: rebuild/restart backend only from HEAD; confirm the deployed source matches HEAD
(sha256 of `api.py`/`api_login.py`); confirm business routes answer 200 with the runtime
dependency present; then one authenticated pass of the existing probe expecting
403/404/200/204; re-verify DB/audit/journal against this report's numbers. No employee
lifecycle mutation, no frontend change, no re-baseline beyond the comparison.

## 15. Commands used

```
git rev-parse --show-toplevel | --abbrev-ref HEAD | HEAD
git status --porcelain=v1 ; git diff --stat ; git diff --cached --stat ; git log --oneline -5
docker version --format ... ; docker context show ; docker compose version ; docker compose ps -a
docker ps -a --format ...
docker inspect <id> --format '{{json .State}}' / '{{.Created}} {{.State.StartedAt}} ...'
docker inspect <id> --format '{{json .NetworkSettings.Networks}}' / '{{json .NetworkSettings.Ports}}'
docker inspect <id> --format '{{range .Mounts}}...{{end}}' ; docker volume ls --filter name=...
docker logs --tail 400 8943f482c809 ; docker logs --since 2026-11-27T13:20:00 8943f482c809
docker logs --tail 240 3373b039a865
timeout 25 docker events --since ... --until ... --filter type=container --format ...
MSYS2_ARG_CONV_EXCL='*' docker exec attendance-backend grep -n ... /app/src/api.py
MSYS2_ARG_CONV_EXCL='*' docker exec attendance-backend sha256sum /app/src/api.py /app/src/api_login.py
MSYS2_ARG_CONV_EXCL='*' docker exec attendance-backend sh -c 'ldconfig -p | grep -c libxcb.so'
MSYS2_ARG_CONV_EXCL='*' docker exec -w /app attendance-backend python -m tools.audit_verify
MSYS2_ARG_CONV_EXCL='*' docker exec attendance-db psql -U attendance_admin -d attendance -t -A -F'|' -c "SELECT ..."
powershell.exe -NoProfile -Command '(Get-CimInstance Win32_OperatingSystem).LastBootUpTime'
```
