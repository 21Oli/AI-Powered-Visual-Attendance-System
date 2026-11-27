# P6 — Deployment acceptance evidence

**Status (2026-11-27): Phase 6 is COMPLETE — ACCEPTED WITH FINDINGS.** Owner
acceptance is recorded in `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md`.

**This document is preserved as written: the offline review record.** It was
produced while Phase 6 awaited owner review and no Docker daemon was available, so
it states — correctly for its own checks — that no image was built and no container
was started. Status at the time: implemented; B1 resolved in source; not accepted;
recommendation **B1 RESOLVED — READY FOR REVIEW**.

**Reconciliation, 2026-11-27.** A later validation in the CP6b activation
checkpoints built, started and exercised the three-container Compose topology on a
host with a Docker daemon (three healthy containers, zero restarts, authenticated
employee lifecycle, audit integrity). That runtime evidence is in
`tmp/cp6b-activation/CP6-Authenticated-Lifecycle-Resume-report.md` (untracked) and
is summarised in `docs/PHASE6_DOCKER_DEPLOYMENT.md` §13.3 and §17; the accepted
findings are F1–F7 there. The statements below are not reworded to imply the
earlier checkpoint ran Docker.

---

## 1. Implementation inventory

### 1.1 New files (Phase 6, committed)

These files were untracked when this evidence was first written. They are now
committed as of `cc5efbaa8ef5112bdafddce64a0c7e246a0ec56f` (the Docker artifacts
and the B1 resolution by its parent `fa4c0b102edae434dc95176f8172f19871242280`,
the two-network isolation by `cc5efba` itself), with a clean working tree at that
commit. Being committed is not Docker runtime verification; see §4 and §6.2.

- `backend/Dockerfile`
- `backend/docker-entrypoint.sh`
- `frontend/Dockerfile`
- `docker-compose.yml`
- `.dockerignore`
- `docs/PHASE6_DOCKER_DEPLOYMENT.md`
- `docs/P6_DEPLOYMENT_ACCEPTANCE_EVIDENCE.md`
- `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md`

### 1.2 Modified files

- `src/config.py` — `ATTENDANCE_ALLOW_NON_LOOPBACK_BIND` opt-in: resolver,
  `AppSettings.allow_non_loopback_bind`, and one new branch in
  `_validate_api_host_value`. Loopback default and all existing messages unchanged.
- `src/api.py` — two docstrings corrected ("single bind-validation source",
  "loopback-only by default"). No behaviour change.
- `tests/test_config.py` — new §10 with the B1 matrix plus an autouse isolation
  fixture.
- `tests/test_api.py` — `_run_cli` forces the opt-in off (env isolation) and one
  new CLI test asserts the opt-in path prints `0.0.0.0`.
- `docker-compose.yml` — backend sets `API_HOST=0.0.0.0` and
  `ATTENDANCE_ALLOW_NON_LOOPBACK_BIND=1`; no host port for backend or db.
- `.env.example` — opt-in documented, disabled by default; `API_HOST` comment
  updated; stray `[TEMPLATE]` marker removed; Phase 6 Compose placeholders added.
- `README.md` — container section pointing at the deployment docs.
- `docs/PHASE5_IMPLEMENTATION_PLAN.md` — Phase 5 acceptance status reconciled, Phase 6
  section §11 added and updated for B1.
- `docs/PHASE6_DOCKER_DEPLOYMENT.md` — status, §2.1, §7, §13, §14, §17 updated.
- `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` — Phase 6 status (B1 resolved in source,
  not accepted).

No schema, migration, route, cookie attribute, permission matrix, audit
vocabulary, proxy allowlist or authentication behaviour was altered.

---

## 2. B1 root cause

`src/config.py::_validate_api_host_value` accepted only `localhost`, a
`127.0.0.0/8` address or `::1`, raising `ConfigError` for everything else; the rule
is an approved Phase 3 invariant ("the API is never network-exposed") and was
pinned by tests.

`src/api.py::build_server_config` passes `settings.api_host` straight to Uvicorn,
so there is no second bind path to adjust. A backend bound to loopback inside its
own container is reachable only from that container's namespace; the frontend
container therefore could not reach `http://backend:8000`. Setting
`API_HOST=0.0.0.0` made the backend fail its own validation and exit, so the
three-container Compose topology could never have carried traffic.

---

## 3. Resolution — `ATTENDANCE_ALLOW_NON_LOOPBACK_BIND`

- Default: **disabled**. Absent or false values keep loopback-only behaviour.
- Parsed by the project's existing `_strict_bool` (`1`/`true`/`yes`/`on`;
  `0`/`false`/`no`/`off`); any other value raises `ConfigError`. No permissive
  parser was introduced.
- Scope: the flag is consulted **only** in the `is_loopback` rejection branch.
  Hostnames, blank values, malformed addresses, port ranges, `DEBUG` parsing and
  trusted-origin validation are untouched.
- Direct construction requires it explicitly:
  `AppSettings(api_host="0.0.0.0")` still raises; `allow_non_loopback_bind=True`
  is required. The field itself must be a real `bool`.
- Compose sets `API_HOST=0.0.0.0` **and** `ATTENDANCE_ALLOW_NON_LOOPBACK_BIND=1`
  for the backend service only. The backend publishes no host port.

### 3.1 Required behaviour, as implemented

| Opt-in | `API_HOST` | Implemented behaviour |
|---|---|---|
| Missing | Loopback | Allowed |
| Disabled (`0`/`false`/`no`/`off`) | Loopback | Allowed |
| Enabled | Loopback | Allowed |
| Missing | Non-loopback | `ConfigError` (message unchanged) |
| Disabled | Non-loopback | `ConfigError` (message unchanged) |
| Enabled | Non-loopback IP | Allowed |
| Invalid value (`""`, `2`, `tru`, `enable`, …) | Any | `ConfigError` (`Invalid boolean value …`) |

---

## 4. Verification actually run

| # | Command | Result |
|---|---|---|
| 1 | `.venv/Scripts/python.exe -m pytest -q tests/test_config.py tests/test_api.py` | **216 passed**, exit 0 (31.4 s) — 32 new B1 cases, no existing test modified or removed |
| 2 | `.venv/Scripts/python.exe -m compileall -q src tools tests` | exit 0 |
| 3 | `docker compose -f docker-compose.yml --env-file .env.example config` | **exit 0, no warnings**; resolves `API_HOST=0.0.0.0`, `ATTENDANCE_ALLOW_NON_LOOPBACK_BIND=1`, `expose: 8000`, only `frontend` publishing 3000, no backend/db host ports |
| 3b | `docker compose ... config --format json` (network attachment) | `frontend` → `frontend-net` only; `backend` → `frontend-net` + `database-net`; `db` → `database-net` only; `database-net` has `internal: true` |
| 4 | `cd frontend && npm run build` | exit 0; routes unchanged |
| 5 | Runtime-stage simulation (scratch: `package.json`, lockfile, `next.config.ts`, built `.next`, `public`; `npm ci --omit=dev`; `npm run start -- -p 3123`) | exit 0; Next.js 16.4.6 ready, `next.config.ts` loaded, `GET /` → 307 |
| 6 | `git diff --check` | exit 0 |
| 7 | `docker version` | **failed** — no reachable Docker daemon |

**Not run:** Docker image builds (`docker build`), `docker compose up`, container
health transitions, the full backend suite, the frontend test suite, `npm run
lint`, `npm run typecheck`, and any database, migration, browser or deployment
check. Row 5 reproduces the frontend runtime stage on host Node; it is not a
container run.

---

## 5. Defects found and fixed in this pass (previous audit)

| # | Defect | Fix |
|---|---|---|
| F1 | Frontend runtime stage never installed `node_modules`; `next.config.ts` missing | `npm ci --omit=dev`, config copied, `/app` chowned, healthcheck added |
| F2 | `backend/docker-entrypoint.sh` never copied into the image or used | copied, `chmod 0755`, used as `ENTRYPOINT`, `CMD` removed |
| F3 | Backend port published to the host while docs claimed internal-only | `expose: 8000`; host access only via an explicit override |
| F4 | Compose passed `TRUSTED_ORIGINS`, but config reads `ATTENDANCE_TRUSTED_ORIGINS` | correct name wired |
| F5 | `.env.example` began with a stray `[TEMPLATE]` line and defined no Compose variables | marker removed; `CHANGE_ME` placeholders added |
| F6 | `## 9.6` acceptance section wedged between `9.1` and `9.2` | moved to `## 17` |
| F7 | `docs/PHASE5_IMPLEMENTATION_PLAN.md` truncated from 1,042 to 43 lines by an earlier edit | restored from `HEAD`, re-edited surgically (1,118 lines) |

---

## 6. Security review

### 6.1 Preserved

- Loopback-only remains the standalone default; the opt-in is the only relaxation
  and it is explicit, default-off and strictly parsed.
- Backend and PostgreSQL publish no host ports; only the frontend publishes 3000.
- Network separation: `frontend-net` carries dashboard↔API only (no database
  attached); `database-net` carries API↔PostgreSQL only, is `internal: true` (no
  route off the host) and has no frontend attachment. The backend is the sole
  container on both networks. This reduces connectivity; it is not absolute
  isolation and does not replace application or host security.
- Backend communication stays on the private Compose network.
- No CORS, no open proxy, no proxy-allowlist change, no `NEXT_PUBLIC_` backend URL.
- No authentication, authorization, cookie, session or origin-check change.
- No secrets or credentials added; `.env.example` holds `CHANGE_ME` placeholders.
- `src/config.py` still validates ports, `APP_ENV`, `DEBUG`, trusted origins and
  host syntax on every path, including when the opt-in is enabled.
- Tests cannot inherit a host-level opt-in: `tests/test_config.py` deletes it in an
  autouse fixture and `tests/test_api.py` forces it to `0` in every CLI subprocess.

### 6.2 Not verified

- Docker image builds, container startup and image health transitions.
- TLS, reverse proxy, firewall and secret management (prerequisites, not implemented).
- Live database, migration, camera, biometric, browser or production deployment.

---

## 7. Items requiring owner action

1. Review the B1 implementation and its tests; accept or reject.
2. Re-verify with a live Docker build/`compose up` in an environment with a daemon.
3. Provide real deployment values outside source control: application DSN with a
   least-privilege role, dedicated test DSN, `POSTGRES_PASSWORD`, and
   `ATTENDANCE_TRUSTED_ORIGINS` for the real dashboard origin.
4. Real-PostgreSQL Tier-2 concurrency verification remains BLOCKED and untouched.
5. Do not start Phase 7 until Phase 6 is accepted.

---

## 8. Git state and restrictions compliance

**Checkpoint at the time of the original evidence** (preserved as written):

- Branch `main`, HEAD `32068f3d2868118ce07bd8c4ddc273c023730be1`.
- No Git write operation: no add, commit, push, pull, branch switch, reset, stash,
  clean, rebase, amend or config change. Nothing staged.
- No database connection, migration, SQL execution, role creation or grant.
- No `.env`, credential, DSN value or biometric/attendance record was read.
- No public deployment, no production access, no Phase 7 work.

**Reconciliation — 2026-11-22, post-commit checkpoint.** The bullets above record
the original checkpoint and are kept rather than rewritten.

- Current HEAD: `cc5efbaa8ef5112bdafddce64a0c7e246a0ec56f` — "feat(docker): enhance
  network configuration for frontend and backend isolation", parent
  `fa4c0b102edae434dc95176f8172f19871242280`.
- Branch `main`; working tree clean at that checkpoint (0 staged, 0 unstaged,
  0 untracked). The earlier "nothing staged" statement no longer describes the
  repository; the work it referred to is committed.
- `fa4c0b1` committed the Phase 6 Docker artifacts, `.env.example` placeholders
  and the B1 opt-in; `cc5efba` committed the two-network isolation — 3 files,
  +65/−20 (`docker-compose.yml`, this document,
  `docs/PHASE6_DOCKER_DEPLOYMENT.md`).
- This reconciliation performed no Git write operation (no add, commit, push,
  pull, fetch, branch switch, reset, restore, stash, clean, rebase or amend), no
  database connection, migration, SQL, role or grant, no `.env`, credential, DSN
  value or biometric/attendance record read, no Docker build or container start,
  no public deployment and no Phase 7 work.

---

## 9. Recommendation

**B1 RESOLVED — READY FOR REVIEW.**

B1 is resolved in source with a narrowly scoped, default-off opt-in, and every
check that can run without Docker passed. B1 remains **pending owner review**, and
the container path itself remains unexecuted until a live Docker run is authorized.

Do not treat this document as acceptance. Phase 6 acceptance must be recorded in
`docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md`, and Phase 7 must not start until then.

---

**Reconciliation, 2026-11-27 — recommendation superseded.** The live validation and
the owner acceptance described in the header have since happened. Phase 6 is
**COMPLETE — ACCEPTED WITH FINDINGS**; Phase 7 is **UNLOCKED — NOT STARTED**. The
append-only decision record is `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md`; the runtime
checks and the accepted findings (F1–F7) are in
`docs/PHASE6_DOCKER_DEPLOYMENT.md` §17. Item 5 of §7 ("Do not start Phase 7 until
Phase 6 is accepted") is satisfied by that acceptance record.
