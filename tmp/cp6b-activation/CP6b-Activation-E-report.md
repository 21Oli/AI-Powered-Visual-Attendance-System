# CP6b-Activation-E Final Report

Backend-only rebuild and runtime repair verification. Date: 2026-11-27.
Scope: rebuild/activate the backend from HEAD, verify the CP6b-R2 Origin guard and the
repaired OpenCV runtime with non-mutating authenticated probes, then re-verify DB, audit
journal and data directories.

## 1. Verdict

**PASS** — both P1 blockers from CP6b-Activation-D are closed in the running system, and
every acceptance criterion was verified by direct observation.

| criterion | result |
|---|---|
| deployed backend source byte-identical to HEAD | verified (sha256) |
| CP6b-R2 Origin guard present on all four mutating routes | verified (grep + runtime) |
| forged Origin rejected at the guard before business validation | verified 12/12 |
| OpenCV runtime importable in the container | verified (`cv2` 5.0.0) |
| business read routes answer 200 | verified (employees, attendance) |
| trusted-Origin invalid input → 422, nonexistent id → 404 | verified (2 + 2) |
| session teardown + replay | verified (204, then 401) |
| employee/user/session data unchanged apart from the probe session | verified |
| audit journal chain intact | `tools.audit_verify` PASS, 15 records |
| attendance / embeddings / models unchanged | verified (empty) |
| frontend and database containers untouched | verified (same IDs/images, 0 restarts) |

One finding is recorded against the journal rather than against a criterion: the two
trusted-Origin nonexistent-id probes are **not journal-silent** — by design they append one
intent record and one final record each (section 9, F-1). The journal is append-only and
remained hash-chain valid; no business row and no attendance event was written.

## 2. Scope and authorization

Authorized: a minimal `backend/Dockerfile` runtime-dependency fix, a backend image rebuild,
`docker compose up -d --no-deps --force-recreate backend`, read-only container/DB/audit
checks, and one authenticated probe pass whose mutating requests carry either an untrusted
Origin or an invalid enumerably-fake input.

Not performed: any employee/user lifecycle mutation, attendance check-in or checkout on a
real employee, audit/attendance journal cleanup, DB/schema/migration/destructive SQL,
volume or image pruning, `docker compose down`, `--remove-orphans`, frontend rebuild, or any
git write. The checkpoint was stopped here; CP6b employee enrollment verification was not
started.

## 3. Preflight and baseline (CP6b-Activation-D handover)

```
git rev-parse --show-toplevel   -> C:/Users/olibe/Desktop/AI-Powered-Visual-Attendance-System
git rev-parse --abbrev-ref HEAD -> main
git rev-parse HEAD              -> 387daf18fc126c90f10815323ef40918382a1beb
git status --porcelain=v1       -> only "?? tmp/cp6b-activation/"
git diff / --cached             -> empty / empty
```

Baseline reproduced from CP6b-Activation-D: employees 0; users 1 (1 active); sessions 4
(3 revoked, 1 expired-unrevoked, 0 live); `schema_version` 1,2; audit 9 records
(seq 1..9, final hash `264ec5b0…fa4e90`); `/app/data/attendance`,
`/app/data/embeddings`, `/app/models` empty.

Defect confirmed at the start of this checkpoint: `ldd cv2*.so` reported unresolved
`libGL.so.1`, `libglib-2.0.so.0`, `libgthread-2.0.so.0`, `libxcb.so.1`; single installed
distribution `opencv-python 5.0.0.93`; base image `Debian GNU/Linux 13 (trixie)`.

## 4. Change made (only project file changed)

`backend/Dockerfile`, uncommitted, +23 lines: a commented `apt-get` layer placed **after**
the `chown -R appuser:appuser /app` line and **before** `USER appuser`.

```dockerfile
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
      libgl1 \
      libglib2.0-0t64 \
      libxcb1 \
    && rm -rf /var/lib/apt/lists/*
```

Rationale, recorded in the comment: `opencv-python` 5.x is the GUI build and links
`libGL`, `libglib-2.0`/`libgthread-2.0` and `libxcb` at import time; the slim base ships
none of them. Switching to `opencv-python-headless` was rejected because
`tools/integration_demo.py` uses `cv2.namedWindow` / `cv2.imshow`. `libglib2.0-0t64`
provides `libgthread-2.0`; Debian trixie package names were verified before use. Placing
the layer above `USER appuser` and below the dependency install keeps the expensive venv
layer cached and adds no Python dependency.

Side effect accepted: `libgl1` pulls `libglx0` → `libglx-mesa0` (39 packages, ~218 MB),
which is why the image is 1.87 GB.

## 5. Build

```
docker compose build backend      -> EXIT=0   (log: tmp/cp6b-activation/build-backend-e.log)
new image                         -> a1f12b8b370d
image created                     -> 2026-11-27T17:12:08+03:00 (14:12:08Z)
image size                        -> 1,866,873,164 bytes (1.87 GB)
```

Pre-activation smoke test of the built image, isolated:
`docker run --rm --network none` → `cv2 5.0.0`, `numpy 2.5.3`,
`namedWindow present True`. The library layer alone fixed the import; no application source
was touched.

## 6. Activation

First activation attempt was lost to an agent-runner restart (no log file was produced and
the container was still the old one). State was verified before retrying, so no duplicate
recreate was issued.

```
docker compose up -d --no-deps --force-recreate backend
  -> COMPOSE_EXIT=0   (log: tmp/cp6b-activation/recreate-backend-e.log)
```

| container | id | image | created | started | restarts | health |
|---|---|---|---|---|---|---|
| attendance-backend (new) | 5e1cd0c7c954 | a1f12b8b370d | 14:22:08Z | 14:23:21Z | 0 | healthy |
| attendance-frontend (untouched) | 3373b039a865 | e7404eaaaf43 | 2026-11-26T19:44:28Z | 13:17:21Z | 0 | healthy |
| attendance-db (untouched) | 9e538e13d202 | cd0e9518bda5 | 2026-11-25T10:59:09Z | 13:02:42Z | 0 | healthy |

Frontend and database IDs, images, creation times and start times are identical to the
CP6b-Activation-D record: neither was recreated or restarted by this checkpoint. Startup
log for the new backend was clean (audit lock acquired, `Application startup complete`,
uvicorn on `0.0.0.0:8000`) with no startup-gate retries.

## 7. Deployed identity

```
/app/src/api.py       sha256 daa3964d716f1e9e4aecffe0f2c68e112d7b59dfe871c0ca2e8ba1e6e0a9e96b
/app/src/api_login.py sha256 7d35be3624e938f3623fd5269dbc1be957b9533617c19a99e7d161d8300ce67a
```

Both are byte-identical to the worktree at HEAD `387daf18`, and differ from the D-record
values (`da9d3e18…` / `769e11f1…`) — the stale-image defect is closed.

Guard presence in the running container:

```
src/api.py:1039, 1155, 1203, 1276   ->  _origin: None = mutation_origin_guard
src/api_login.py                    ->  require_trusted_origin_for_mutations_dependency  (x3)
```

## 8. Runtime and unauthenticated checks

```
docker exec attendance-backend python -c "import cv2; ..."  -> cv2 5.0.0
from src.api_service import employee_payload; from src.attendance_store import AttendanceEventStore
                                                           -> business import chain OK
in-container health                                        -> 200
anonymous GET /api/v1/backend/api/v1/employees             -> 401 AUTHENTICATION_REQUIRED
anonymous GET /api/v1/backend/api/v1/attendance            -> 401 AUTHENTICATION_REQUIRED
```

The import chain that previously raised `ImportError: libxcb.so.1` through
`api_service → attendance → temporal_verification → face_recognition → enrollment → cv2`
now imports cleanly.

## 9. Authenticated probe results

`tmp/cp6b-activation/runtime_verify_e.py`, 22 requests, single attempt each
(`retries=0`), one fresh connection per request, trusted origin `http://localhost:3000`.
Forged origins: `http://evil.example` (untrusted), header omitted (absent), `null`
(malformed). Mutating bodies are `{}`; target id `CP6b-E-NONEXISTENT-0001`.
Final line: **`ALL_CHECKS_PASSED`**.

| # | request | expected | observed | ms |
|---|---|---|---|---|
| 1 | POST auth/login (trusted) | 200 | 200, `va_session` HttpOnly+Secure+SameSite | 2399.5 |
| 2 | GET auth/me | 200 | 200 | 514.9 |
| 3 | GET employees | 200 | 200, 0 employees returned | 766.7 |
| 4 | GET attendance | 200 | 200, 0 events | 488.6 |
| 5–7 | POST employees `{}` × untrusted/absent/malformed | 403 | 403 `ORIGIN_NOT_ALLOWED` | 315.7 / 195.5 / 376.5 |
| 8–10 | PATCH employees/{id} `{}` × 3 | 403 | 403 `ORIGIN_NOT_ALLOWED` | 362.7 / 385.4 / 264.1 |
| 11–13 | POST employees/{id}/deactivate × 3 | 403 | 403 `ORIGIN_NOT_ALLOWED` | 340.9 / 198.4 / 269.1 |
| 14–16 | POST attendance/{id}/checkout × 3 | 403 | 403 `ORIGIN_NOT_ALLOWED` | 334.5 / 142.6 / 174.6 |
| 17 | POST employees `{}` (trusted) | 422 | 422 `REQUEST_INVALID` | 174.7 |
| 18 | PATCH employees/{id} `{}` (trusted) | 422 | 422 `REQUEST_INVALID` | 180.1 |
| 19 | deactivate nonexistent (trusted) | 404 | 404 `EMPLOYEE_NOT_FOUND` | 440.6 |
| 20 | checkout nonexistent (trusted) | 404 | 404 `EMPLOYEE_NOT_FOUND` | 468.2 |
| 21 | POST auth/logout | 204 | 204 | 290.4 |
| 22 | GET auth/me with revoked cookie | 401 | 401 `AUTHENTICATION_REQUIRED` | 50.9 |

**Ordering requirement satisfied.** Forged-Origin create/update carry an invalid body, yet
answer `403 ORIGIN_NOT_ALLOWED` rather than `422 REQUEST_INVALID`: the dependency runs
before body validation (FastAPI 0.162.0 `solve_dependencies` resolves sub-dependencies at
`utils.py:676`, body fields at `:758`). Body validation is only reachable once the origin is
trusted (rows 17–18).

**Independent cross-check.** Backend access log for the probe window:
`403=12`, `422=2`, `404=2`, `204=1`, `401=3` (two anonymous checks + the replay),
`200=27` (login, me, two reads, health probes), `500=502=503=504=0`, unhandled errors `0`,
tracebacks `0`. The 12 forged requests each produced exactly one 403 and no handler error,
so rejection happened at the dependency layer, not inside the route body.

## 10. Database noninterference

```
                        baseline (start of E)        after E
employee                 0                            0
app_user                 1, active 1                  1, active 1
user_session             4 (3 revoked, 0 live)        5 (4 revoked, 0 live, 1 expired-unrevoked)
schema_version           1, 2                         1, 2
```

The single delta is the probe's own session: issued `2026-11-27T14:27:43.603616Z`, revoked
`2026-11-27T14:27:51.166133Z` — 7.6 s later, exactly at the logout in row 21. No other
session was created, revoked or modified; `max(revoked_at)` equals that logout. The
remaining expired-but-unrevoked row is the pre-existing 2026-11-26 session from the baseline
and is not a product of this checkpoint. No employee row was created, renamed or
deactivated. No SQL statement of this checkpoint was anything other than `SELECT`.

## 11. Audit journal

```
docker exec -w /app attendance-backend python -m tools.audit_verify    -> PASS (exit 0)
Records verified     15        (baseline after D: 9)
Global sequence      1..15     (previously 1..9)
Journal size         9530 B    (previously 5383 B)
Segments             1 (2026-11-001), no manifest, no archives
Coverage             full-record-chain
Final record hash    a0c882b7ece1c77b384b8d8369325e5908d0f17da45b17faf6e321e871fbabb5
                     (previously 264ec5b0…fa4e90)
Read-only: no journal, manifest or archive was modified or repaired.
```

Delta of exactly six records, fully attributed:

| seq | timestamp (Z) | action | outcome |
|---|---|---|---|
| 10 | 14:27:44.034779 | auth.login | success |
| 11 | 14:27:50.258257 | employee.deactivate | uncertain |
| 12 | 14:27:50.405085 | employee.deactivate | error |
| 13 | 14:27:50.782445 | attendance.checkout | uncertain |
| 14 | 14:27:50.917252 | attendance.checkout | error |
| 15 | 14:27:51.214236 | auth.logout | success |

Cumulative census: `auth.login success 5`, `auth.login denied 1`, `auth.logout success 3`,
`first_admin.provision success 1`, `first_admin.provision uncertain 1`,
`employee.deactivate {uncertain 1, error 1}`, `attendance.checkout {uncertain 1, error 1}`.
**Zero** `employee.create`, `employee.update`, `attendance.*` success, `user.*` or
`authz.denied` records.

**F-1 (finding, by design, not a defect).** Probes 19 and 20 are trusted-Origin,
nonexistent-id requests, so they legitimately pass the guard and enter the handlers.
`_begin_mutation` durably records the intent before any business work (fail-closed), and
the not-found path records the outcome via `record.not_applied(AuditReasonCode.EMPLOYEE_NOT_FOUND, status=404)`
(`src/api.py:1222-1228` and `:1305-1313`). Hence two records per probe: intent
(`AWAITING_RESULT`, rendered `uncertain`) then `error/EMPLOYEE_NOT_FOUND`. The journal is
append-only and remains hash-chain valid; nothing was cleaned, and no business write
followed (section 10 and 12). The practical note for later checkpoints: an authenticated
caller with a trusted Origin can append two audit records per nonexistent-id deactivate or
checkout call, so journal growth is reachable without any data change.

**Negative control.** The 12 forged-Origin requests produced **no** journal record at all —
the journal is silent between `14:27:44` (login) and `14:27:50` (first trusted mutation
probe). That is direct evidence the Origin guard rejects before the handler and before
intent journaling, and it is the specific CP6b-R2 property this checkpoint had to prove.

## 12. Attendance, embeddings, models

```
/app/data/attendance  -> empty (only . and ..)
/app/data/embeddings  -> empty
/app/models           -> empty
```

Unchanged from baseline: no attendance event, no biometric template, no model file. Only
the directory mtimes moved to the container recreate time (14:23–14:24Z) because the
volumes were remounted — that is mount metadata, not content.

## 13. Findings, residual risk and next checkpoint

| # | severity | finding | status |
|---|---|---|---|
| F-1 | Low | Trusted-Origin nonexistent-id deactivate/checkout append two audit records each (intent + not-applied) | by design, chain valid, documented in §11 |
| F-2 | Low | CP6b-Activation-D's intermittent `502 BACKEND_UNAVAILABLE` (2 occurrences, no backend log line) | **not reproduced**: 22 requests, `502=0`, `504=0`. Mechanism still unexplained; hypothesis (undici keep-alive vs uvicorn `timeout_keep_alive`) untested |
| F-3 | Low | GUI OpenCV build plus Mesa chain inflates the backend image to 1.87 GB and ~218 MB of GPU-less GL libraries | accepted for `tools/integration_demo.py`; a future split (headless for the API, GUI only for the demo) would remove it |
| F-4 | Low | The API still imports the camera/face chain transitively on read routes | unchanged; import cost is now only startup latency, no longer a failure |
| F-5 | Informational | One `user_session` row is expired but never revoked | pre-existing, harmless; a retention pass would be a separate change |

Security posture: the CSRF boundary for the four business mutations is now actually in
force (12/12 forged requests rejected with `403 ORIGIN_NOT_ALLOWED`, zero handler
invocations, zero journal records), and the read path no longer depends on an unimportable
native module. The cookie remains `HttpOnly`, `Secure`, `SameSite`, path-scoped; logout
revokes server-side and the revoked cookie replays to `401`.

Scope compliance: no git write; the only modified tracked file is `backend/Dockerfile`
(uncommitted, +23 lines) and the only untracked path is `tmp/cp6b-activation/`. No frontend
or database container action, no `compose down`, no prune, no volume/image cleanup, no
schema or data change, no journal repair. Credentials: the admin password was entered
interactively into the terminal and is not present in any file, log or command line; a scan
of the evidence logs for `cookie|authorization|password|token` returns only timing-stage
labels (`username_lookup`, `password_verify`, `session_issue`) and no values; no session
token, cookie value, hash-of-secret or raw sensitive header is recorded anywhere.

**Stop point.** This checkpoint ends here. The next step — CP6b employee enrollment /
lifecycle verification against the now-working backend — requires explicit authorization
and was not started.

## Appendix — commands used

```
git rev-parse --abbrev-ref HEAD ; git rev-parse HEAD ; git status --porcelain=v1
git diff --stat ; git diff --cached --stat ; git diff -- backend/Dockerfile
docker compose build backend
docker run --rm --network none <image> python -c "import cv2, numpy; ..."
docker compose up -d --no-deps --force-recreate backend
docker ps --format ... ; docker inspect <id> --format '{{.Id}} {{.Image}} {{.Created}} {{.State.StartedAt}} {{.RestartCount}} {{.State.Health.Status}}'
docker images --format ... ; docker logs --since 2026-11-27T14:22:00 <backend>
MSYS2_ARG_CONV_EXCL='*' docker exec attendance-backend sha256sum /app/src/api.py /app/src/api_login.py
MSYS2_ARG_CONV_EXCL='*' docker exec attendance-backend grep -n 'mutation_origin_guard' /app/src/api.py
MSYS2_ARG_CONV_EXCL='*' docker exec attendance-backend python -c "import cv2; ..."
MSYS2_ARG_CONV_EXCL='*' docker exec -w /app attendance-backend python -m tools.audit_verify
MSYS2_ARG_CONV_EXCL='*' docker exec -i attendance-db psql -U attendance_admin -d attendance -At -c "SELECT ..."
MSYS2_ARG_CONV_EXCL='*' docker exec attendance-backend sh -c 'ls -la /app/data/attendance /app/data/embeddings /app/models; wc -c /app/data/audit/audit.jsonl'
python tmp/cp6b-activation/runtime_verify_e.py
```

Evidence files in this directory: `build-backend-e.log`, `recreate-backend-e.log`,
`backend-log-e.txt`, `post-activation-state.txt`, `anon_probe.txt`, `baseline.txt`,
`runtime_verify_e.py`, `CP6b-Activation-D-report.md`.
