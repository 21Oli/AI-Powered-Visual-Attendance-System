# P8.5 — Final Project Acceptance Report

**Checkpoint:** P8.5 — Final Project Acceptance (final planned project checkpoint)
**Type:** audit and acceptance preparation — not an implementation phase
**Date of execution:** 2026-12-08
**Audit baseline:** branch `main`, HEAD `b3dd2cb7d33de61b2631a33f1c80a0d947a58d97`
**Previous accepted baseline:** `4af1b01475018777fd9448f74bbfdddf59cbeaa6`
**Recommended overall disposition:** **ACCEPTED WITH FINDINGS** (project scope). This is a
recommendation only. It is **not** a production-readiness statement and **not** a
release-packaging statement.
**Owner decision:** **PENDING** (see §15)

**Evidence labels used in this report.** `SOURCE-VERIFIED` — read directly from the current
source or configuration at the audit baseline. `TEST-EXECUTED` — a test run whose result is
recorded in an accepted checkpoint report. `CHECKPOINT-EVIDENCE` — an accepted checkpoint
report's recorded execution result, not re-executed for this review. `DOCUMENTED-ONLY` — a
statement in documentation with no supporting execution evidence located. `NOT VERIFIED` —
no evidence located either way. `INCONCLUSIVE` — evidence exists but does not settle the
question.

---

## 1. Executive summary

- The repository at `b3dd2cb` contains a coherent, substantially implemented attendance
  system: a computer-vision pipeline, an append-only attendance and audit journal, a
  PostgreSQL metadata layer, a FastAPI backend with **15 HTTP routes**, Argon2id password
  authentication with server-side sessions and four-role authorization, a Next.js dashboard
  with a same-origin backend-for-frontend, and operational tooling. All of these are
  **SOURCE-VERIFIED** at the audit baseline, and most are **TEST-EXECUTED** at some
  checkpoint.
- Accepted validation evidence exists for integration (P8.1), security and reliability
  (P8.2), and clean deployment and recovery (P8.3), plus a Phase 7 final regression. The
  largest single execution record is P8.2's **2,574 backend executions — 2,569 passed,
  5 skipped, 0 failed, 0 errors** and **111 frontend BFF tests passed**; P8.1 records **948
  backend integration executions (945 passed, 3 skipped)** and **641 frontend tests across
  42 files**; P8.3 records **70 assertions, 0 failures**.
- Those runs are checkpoint-scoped and were executed on synthetic or offline fixtures. They
  do **not** establish live-camera behaviour, biometric recognition accuracy, liveness
  accuracy, full serving startup against PostgreSQL, deployment-level CORS/TLS behaviour,
  POSIX locking behaviour, or end-to-end latency. Those remain **NOT VERIFIED** or
  **INCONCLUSIVE**.
- **34 numbered findings** are tracked across the accepted records: **2 closed**, **32 open**.
  By severity: 1 Critical, 3 High, 12 Medium, 11 Low, 7 Informational. Two open Medium
  deployment findings (F-P83-01, F-P83-02) and one open Critical documentation finding
  (DOC-01, whose text has been corrected but which remains OPEN) are the most consequential.
- Documentation has been substantially rebuilt in Phase 8 (index, API reference,
  configuration reference, runbook, troubleshooting guide, contributor guidance) and is
  internally consistent, but **release packaging is not ready**: there is no `LICENSE`, no
  `SECURITY.md`, and root build logs (`p6_pytest*.log`, `p6_vitest.log`) remain in the
  working tree.
- **Recommendation:** accept the project with findings. The delivered software matches the
  documented scope for everything that could be validated offline, with the attendance
  check-in path, real biometrics and production hardening explicitly outstanding. Do **not**
  treat acceptance as production readiness or as release clearance.

---

## 2. Checkpoint scope and boundaries

**Performed:** preflight verification; requirements review against the implementation;
architecture and boundary review; reconciliation of accepted test and validation evidence;
security, privacy and reliability review; deployment and operational readiness review;
complete findings reconciliation; documentation and release-package review; an acceptance
matrix; a risk register; this report.

**Not performed, by authorization:** no source, test, configuration, migration or
documentation edit (this report is the only file created); no ledger edit; no service start
or stop; no database connection; no migration; no test-suite execution; no Docker use; no
camera or biometric use; no dependency installation; no external network access; no Git
staging, commit, push or history mutation; no file deletion, rename or relocation.

**Baseline amendment recorded.** The checkpoint's original preflight required HEAD
`4af1b01…` and a dirty working tree. At execution start the branch had advanced to
`b3dd2cb7d33de61b2631a33f1c80a0d947a58d97` with a clean tree; the owner confirmed that
commit as intentional and authoritative for this audit and amended the preservation
condition accordingly (a clean tree is acceptable). See §3.

---

## 3. Preflight evidence

| Check | Required | Observed | Result |
|---|---|---|---|
| Branch | `main` | `main` | PASS |
| HEAD | `b3dd2cb7d33de61b2631a33f1c80a0d947a58d97` (amended) | `b3dd2cb7d33de61b2631a33f1c80a0d947a58d97` | PASS |
| Working tree | clean (amended) | `git status --short` empty | PASS |
| Ledger SHA-256 | `2777502bf68d357a3010c08f1c2b96fd6f94433da7d179445dd2122b6529f1d2` | same | PASS |
| Ledger size | — | 711 lines, 45,386 bytes | recorded |
| P8.4.1–P8.4.8 | all ACCEPTED — PASS WITH FINDINGS | all eight entries carry that disposition (lines 193, 208, 256, 321, 365, 424, 475, 560) | PASS |
| P8.5 recorded? | not started/completed/accepted | no P8.5 acceptance entry; newest status block reads `P8.5 — NOT STARTED` | PASS |

**The `b3dd2cb` commit.** It contains the documentation changes the owner had already
accepted through P8.4.8: 13 files, 6,926 insertions and 88 deletions, comprising
`CHANGELOG.md`, `CONTRIBUTING.md`, `DEVELOPMENT_STATUS.md`, `README.md`,
`docs/API_REFERENCE.md`, `docs/CONFIGURATION_AND_LIMITATIONS.md`,
`docs/OPERATIONS_RUNBOOK.md`, `docs/P8_4_1_DOCUMENTATION_AUDIT_REPORT.md`,
`docs/P8_4_8_FINAL_DOCUMENTATION_CONSISTENCY_AUDIT_REPORT.md`,
`docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md`, `docs/README.md`, `docs/TROUBLESHOOTING.md` and
`frontend/README.md`. Content was verified unchanged against the P8.4.8 acceptance record:
`README.md` hashes to `a42aaaef…074b01`, the P8.4.8 report to `c6f2be0d…2f94f`, and the
ledger to `2777502b…f1d2`. **It is not a new checkpoint acceptance** and it is not recorded
in the ledger.

Other repository state: 107 Python test files under `tests/`, 42 frontend test files under
`frontend/tests/`, migrations `V001__employee.sql` and `V002__security.sql`, and no
`LICENSE*`, `SECURITY*` or `CODE_OF_CONDUCT*` file anywhere at the repository root.

---

## 4. Project requirements review

The classification below is against the current implementation at `b3dd2cb`, not against
the original plan's wording.

| # | Objective | Evidence | Classification |
|---|---|---|---|
| 1 | Live-camera-oriented visual attendance architecture | `src/camera.py`, `src/integration_demo.py` (`--live` opt-in); real-camera runs not recorded | **Partially implemented** — architecture `SOURCE-VERIFIED`, live operation `NOT VERIFIED` |
| 2 | Face detection and recognition pipeline | `src/face_detection.py` (YuNet via `cv2`), `src/face_embedding.py` (SFace), `src/face_recognition.py`, `src/quality.py` | **Implemented, source-verified**; real-model inference `NOT VERIFIED` (no model artifacts in the audited tree state) |
| 3 | Face enrollment and embedding storage | `src/enrollment.py`, `src/embedding_storage.py`, `tools/enroll_employee.py`, `tools/delete_enrollment.py` | **Implemented, test-verified** (enrollment and storage suites execute offline) |
| 4 | Employee identity management | `src/employee.py`, `db_employee_repository.py`, 5 `/employees` routes | **Implemented, test-verified** |
| 5 | Attendance event processing | `src/attendance.py`, `src/attendance_store.py`, `src/attendance_persistence.py`, `src/eligibility.py` | **Implemented, test-verified** at component level |
| 6 | Temporal verification and unknown-face handling | `src/temporal_verification.py`, `src/unknown_face_handler.py` | **Implemented, test-verified** |
| 7 | Attendance persistence | Append-only journal plus PostgreSQL metadata; `tests/test_attendance_persistence.py` | **Implemented, test-verified** (synthetic and offline paths) |
| 8 | Append-only attendance and audit journals | `src/audit_writer.py` (genesis record, `previous_hash` chain, fsync), `src/audit_manifest*.py` | **Implemented, test-verified**; hash-chain integrity verified read-only in Phase 6 CP6b and P8.3 |
| 9 | PostgreSQL-backed metadata | `src/db.py` (lazy psycopg), `migrations/V00*.sql`, `db_schema_catalog.py`, `physical_schema.py` | **Implemented, source-verified**; live serving against PostgreSQL `NOT VERIFIED` (F-P83-02) |
| 10 | FastAPI backend | `src/api.py` plus `api_login/api_logout/api_me/api_user/api_audit/api_guard`, 15 routes | **Implemented, test-verified** |
| 11 | Authentication and session management | `src/password.py` (Argon2id), `session_service.py`, `session_token.py`, `session_repository.py`, `api_cookies.py` | **Implemented, test-verified** |
| 12 | Role-based access control | `src/authz.py` — four roles, permission matrix, `403 PERMISSION_DENIED` | **Implemented, test-verified** for the Admin path; non-Admin **runtime** RBAC at deployment level unverified (F6) |
| 13 | Next.js dashboard and BFF | `frontend/src/app`, `frontend/src/lib/server/proxy.ts`, 42 test files | **Implemented, test-verified**; production build not re-executed in Phase 8 |
| 14 | Operational tooling | `tools/run_api.py`, `run_migrations.py`, `audit_rotate.py`, `audit_verify.py`, `attendance_report.py`, import/export | **Implemented, test-verified** |
| 15 | Backup and recovery procedures | `docs/OPERATIONS_RUNBOOK.md` §7–§8; P8.3 §10–§12 file-level backup and 16/16 recovery checks | **Implemented and checkpoint-verified** at file level; **no PostgreSQL dump/restore tooling** |
| 16 | Security and reliability controls | Trusted-origin guards on 6 routes, session cookies, sanitized errors, loopback-only bind, audit chain | **Implemented, test-verified**; documented CSRF gap (§7) |
| 17 | Documentation and contributor guidance | 55 pre-existing `docs/` documents (56 with this report), plus the 7 root `*.md` files including `CONTRIBUTING.md` | **Implemented, checklist-verified**; DOC findings mostly open; packaging gaps |

**Changed, deferred or excluded during the project (recorded, not inferred):**
the attendance **check-in** route is absent — only `POST /attendance/{employee_id}/checkout`
exists (Phase 6 finding F4); real biometric validation was excluded (F5); non-Admin runtime
roles were excluded (F6); liveness enablement, calibration and optimization were deferred
(Phase 7 — the stage ships **disabled**); real-PostgreSQL Tier-2 concurrency remained
**BLOCKED** from Phase 5.

---

## 5. Architecture and implementation review

### 5.1 Computer vision

- **Boundaries are clean:** detection (`face_detection.py`), quality assessment
  (`quality.py`), enrollment (`enrollment.py` / `enrollment_bridge.py`), embeddings
  (`face_embedding.py`, `embedding_storage.py`), recognition (`face_recognition.py`),
  temporal verification (`temporal_verification.py`) and unknown-face handling
  (`unknown_face_handler.py`) are separate modules. `SOURCE-VERIFIED`.
- **Model and dependency claims:** recognition uses OpenCV's `FaceRecognizerSF` (SFace) via
  the pinned `opencv-python` wheel, and detection uses YuNet; `ARCHITECTURE.md` D8 and D11
  record that no `onnxruntime` or `insightface` dependency was introduced. `requirements.txt`
  contains no such pins — consistent with the code, but its **header comment still names
  `mediapipe`, `insightface` and `onnxruntime`** (open finding **DOC-06**, re-confirmed
  present at this baseline).
- **Camera lifecycle:** `camera.py` implements open/close with explicit error surfaces;
  `ARCHITECTURE.md`'s log ends at D34 (Phase 5 P5.6), so Phase 6–8 camera decisions are not
  recorded there (**DOC-12**, open).
- **Liveness:** implemented in `src/liveness.py`, but `src/config.py:505–513` states the
  pipeline runs with the liveness stage **disabled** until a calibrated threshold exists.
  Calibration is `INCONCLUSIVE` (P7.5). Not operationally wired — Phase 7 limitation,
  retained.
- **Biometric privacy:** embeddings are stored under a data directory, not in PostgreSQL;
  no biometric value is logged (secret/sensitive scan clean across Phase 8 records). The
  privacy boundary is `SOURCE-VERIFIED` as storage behaviour only; there is no retention
  policy automation verified.

### 5.2 Persistence

- **Attendance journal** (`attendance_store.py`, `attendance_persistence.py`): append-only
  writes with recovery support (`attendance_recovery.py`); exercised by
  `tests/test_attendance_persistence.py` and `test_attendance_recovery.py`. `TEST-EXECUTED`
  at P8.1/P8.2.
- **Audit journal** (`audit_writer.py`): genesis record at sequence 1 with an all-zero
  `previous_hash`, hash chaining, `fsync` on append, and a separate manifest chain
  (`audit_manifest.py`). Verified read-only in Phase 6 CP6b (19 → 25 records, chain PASS) and
  re-executed in P8.3 synthetic persistence (25/25 checks). `CHECKPOINT-EVIDENCE`.
- **Rotation and archive:** `audit_rotation.py` + `tools/audit_rotate.py`. A fresh
  installation has **no `<audit>/archive/` directory and nothing creates it**, so the first
  seal fails closed with exit 2 — **F-P83-01, Medium, OPEN**. The code fails safe; the
  operator prerequisite is documented in the runbook and troubleshooting guide.
- **Ambiguous writes:** `DATABASE_OUTCOME_UNKNOWN` and `not_applied` are distinct outcomes
  surfaced as a 503-family response; retry guidance distinguishes read-only from mutating
  paths (P8.4.7 correction). No exactly-once guarantee exists or is claimed.
- **Rotation concurrency:** one process-local lock (`audit_locking.py`); POSIX/network
  filesystem behaviour across hosts is **NOT VERIFIED**.

### 5.3 Backend and security

**Route inventory — 15 routes, `SOURCE-VERIFIED` at this baseline:**

| # | Method and path | Origin guard | Module |
|---|---|---|---|
| 1 | `GET /api/v1/health` | not applicable | `api.py:1001` |
| 2 | `POST /api/v1/employees` | yes | `api.py:1048` |
| 3 | `GET /api/v1/employees` | not applicable | `api.py:1107` |
| 4 | `GET /api/v1/employees/{employee_id}` | not applicable | `api.py:1145` |
| 5 | `PATCH /api/v1/employees/{employee_id}` | yes | `api.py:1164` |
| 6 | `POST /api/v1/employees/{employee_id}/deactivate` | yes | `api.py:1213` |
| 7 | `GET /api/v1/attendance` | not applicable | `api.py:1256` |
| 8 | `POST /api/v1/attendance/{employee_id}/checkout` | yes | `api.py:1284` |
| 9 | `POST /api/v1/auth/login` | yes | `api_login.py:490` |
| 10 | `POST /api/v1/auth/logout` | yes | `api_logout.py:145` |
| 11 | `GET /api/v1/auth/me` | not applicable | `api_me.py:105` |
| 12 | `GET /api/v1/users` | not applicable | `api_user.py:261` |
| 13 | `POST /api/v1/users` | **no** | `api_user.py:312` |
| 14 | `PATCH /api/v1/users/{user_id}/role` | **no** | `api_user.py:354` |
| 15 | `POST /api/v1/users/{user_id}/deactivate` | **no** | `api_user.py:392` |

- **Authentication:** Argon2id via `argon2-cffi` with per-hash CSPRNG salt, 32-byte output,
  parameter bounds enforced on verification (`src/password.py`). Sessions are server-side
  with hashed tokens (`session_token.py`, `session_repository.py`), absolute and idle
  lifetimes in `SESSION_POLICY`, and revocation recorded with `revoked_at` plus an
  `auth.logout` audit record. Login throttling exists (`src/login_throttle.py`) but is
  **process-local** — a recorded limitation.
- **Cookies:** `HttpOnly` enforced, `SameSite=Lax` only (the module refuses other policies),
  `Secure` environment-derived (`src/api_cookies.py:73–96`, `config.py:1509`).
- **Authorization:** four roles (Admin, HR Manager, Operator, Auditor) mapped to a frozen
  permission matrix (`src/authz.py:118–145`) with a sanitized `403 PERMISSION_DENIED`
  envelope. `SOURCE-VERIFIED`, `TEST-EXECUTED`.
- **Trusted origin:** `src/origin.py` implements canonical origin comparison; guards are
  applied to login, logout and the four employee mutations — **not** to the three
  state-changing user-administration routes (§7).
- **Error hygiene and bind:** sanitized error envelopes with request IDs; `API_HOST` defaults
  to `127.0.0.1` and non-loopback binds are refused unless
  `ATTENDANCE_ALLOW_NON_LOOPBACK_BIND` is explicitly enabled (`config.py:1062–1104`).
- **Missing capability:** there is **no check-in route**; the attendance lifecycle is
  therefore only half-exposed (Phase 6 F4, unchanged).

### 5.4 Frontend

- Next.js application (`frontend/src/app`, components, hooks, lib) with a server-only BFF
  (`frontend/src/lib/server/`). The `ROUTE_RULES` table (`frontend/src/lib/server/proxy.ts:96–169`)
  holds **11 rules**: health, login, `/me`, logout, five employee routes and two attendance
  routes. Counting the flags directly in source gives **6** entries with
  `forwardsOrigin: true` (rules 2, 4, 5, 8, 9, 11) and **9** with `forwardsSessionCookie: true`
  (rules 3–11: `/me`, logout, five employee routes, two attendance routes). Login forwards
  `Set-Cookie` but never a session cookie, and health carries neither, which accounts for the
  gap from 11. Backend base URLs are read server-side only. `SOURCE-VERIFIED` at this baseline.
- **Recorded count discrepancy — noted, not reconciled.** `frontend/README.md:228` states the
  session cookie is forwarded "only on the **ten** rules that can carry an ambient
  credential", while the source count is **9**. The source is authoritative for this report,
  so the count above is **not** changed by the documentation, and the accepted
  `frontend/README.md` was neither edited nor claimed to have been re-executed. This is a
  documentation discrepancy of the kind DOC-05 recorded; it is **not** a new numbered finding
  here and closes nothing. `docs/API_REFERENCE.md` and
  `docs/CONFIGURATION_AND_LIMITATIONS.md` state no session-cookie forwarding count, so no
  conflict exists there.
- `frontend/package.json` defines `dev`, `build`, `start`, `lint`, `typecheck`, `test`
  (Vitest). **42 test files**; 641 tests executed in P8.1 and 111 BFF tests in P8.2, all
  passing.
- **Production build evidence is historical.** No `next build` execution appears in the
  P8.1–P8.3 reports; the recorded successful builds are from Phase 5 checkpoints. Build
  status at `b3dd2cb` is **NOT VERIFIED** — it was not re-run for this review, by
  authorization.

### 5.5 Operational tooling

`tools/` provides `run_api.py` (documented exit codes 2/3/4), `run_migrations.py` (0–6),
`audit_rotate.py` and `audit_verify.py` (0–5), `attendance_report.py`, enrollment and
metadata import/export utilities, a CV benchmark harness and `download_yunet_model.py`.
Migration execution is guarded by target validation (`db_target.py`,
`test_database_guard.py`) and a schema gate (`startup_schema.py`). `SOURCE-VERIFIED`;
CLI behaviour `TEST-EXECUTED` at earlier checkpoints and in P8.3 area E.

---

## 6. Test and validation evidence

Counts below are **per checkpoint**, never summed into a "current suite total". Executions
and unique test IDs differ, and later checkpoints re-run earlier suites.

| Checkpoint | Execution | Result | Environment | Level | Proves | Does not prove |
|---|---|---|---|---|---|---|
| P7.7 final regression | `pytest -q -m "not tier2"` | **4,413 passed, 8 skipped, 35 deselected**, 0 failed | local, offline, synthetic fixtures | unit + integration (offline) | offline regression health at that baseline | live services, PostgreSQL serving path, camera |
| P8.1 integration | 948 backend executions | **945 passed, 3 skipped, 0 failed**; 641 frontend tests across 42 files, 0 failures; 5 workflow harness runs passed | local, offline | integration / cross-component | identity, eligibility, persistence and audit propagation across boundaries; fail-closed failure paths | real PostgreSQL, real camera, deployment |
| P8.2 security and reliability | 2,574 executions in 10 chunks | **2,569 passed, 5 skipped, 0 failed, 0 errors**; 111 frontend BFF tests passed; in-process CORS probe passed | local, offline | unit + integration | authorization, session, origin, audit and persistence behaviour under the tested fixtures | deployment-level CORS/TLS/proxy, OS lock behaviour |
| P8.3 clean deployment and recovery | 70 assertions (17 config + 25 synthetic + 16 recovery + 11 startup + 1 dotenv) | **0 failures**; one material finding F-P83-01; full serving startup **NOT TESTED** | disposable `git archive` snapshot (472 files), isolated venv and `npm ci` | install-, config- and recovery-level | clean install, fail-closed configuration, file-level backup/restore, CLI startup and shutdown | uvicorn serving with PostgreSQL, HTTP behaviour on a running server |

**Skips and exclusions, recorded exactly:** P8.1 observes **3 skipped** and P8.2 **5 skipped**
platform-conditional backend tests; P7.7 deselected **35 tier-2** tests. P8.3 excluded full
serving startup for lack of a disposable PostgreSQL (F-P83-02). No real camera, biometric
data, network deployment, TLS terminator, reverse proxy or Docker run occurred in Phase 8
validation.

**Source-level inventory (this review):** 107 Python test modules containing 3,325
`def test_` functions, and 42 frontend test files. This is a definition count, **not** an
execution count, and must not be compared with the execution figures above.

**What the accepted evidence establishes:** the offline behaviour of every implemented
subsystem is consistent, fail-closed on the tested failure paths, and free of the
cross-component defects that P8.1 was designed to find. **What it does not establish:**
runtime behaviour against a live PostgreSQL instance, real inference, calibration, or any
production deployment property.

---

## 7. Security and privacy assessment

- **Authentication and sessions — `PASS WITH FINDINGS`.** Argon2id with bounded verification
  parameters; hashed session tokens; revocation recorded; `HttpOnly` cookies; idle and
  absolute lifetimes enforced. Residual exposure: two residual sessions from earlier
  checkpoints (F1 — one live, one expired-but-unrevoked), and logout **replay** never
  verified (F2).
- **Authorization — `PASS WITH FINDINGS`.** Four-role permission matrix, sanitized denial,
  tested at unit and integration level. Non-Admin **runtime** roles have never been exercised
  against a deployment (F6).
- **CSRF — limited, and must be stated exactly as follows.** Three state-changing
  user-administration routes — `POST /users`, `PATCH /users/{user_id}/role`,
  `POST /users/{user_id}/deactivate` — **do not have an established trusted-Origin guard**.
  `SameSite=Lax` is **not** comprehensive CSRF protection. The BFF allowlist **does not**
  prevent direct browser access to backend routes. This is a real, open exposure and no
  comprehensive CSRF protection is claimed anywhere in this report.
- **Trusted origin — `PASS WITH FINDINGS`.** `src/origin.py` plus guards on login, logout and
  four employee mutations; forged-`Origin` mutations were denied in Phase 6 CP6b. The
  authenticated forged-`Origin` case was not re-tested at that checkpoint (F7).
- **Binding and exposure — `PASS` at source level.** Loopback default with an explicit,
  default-off opt-in for non-loopback. Container deployment binds `0.0.0.0` inside the
  Compose network only, as documented in Phase 6.
- **Secrets and configuration — `PASS WITH FINDINGS`.** `.env` is ignored; `.env.example`
  carries `CHANGE_ME` placeholders. F-P83-05 (Informational, OPEN): `python-dotenv` searches
  upward from the module location, so an unrelated parent `.env` could supply configuration
  unless `PYTHON_DOTENV_DISABLED=1` is set. Configuration errors fail closed with sanitized
  messages (P8.3 area C, 17/17).
- **Sensitive logging — `PASS WITH FINDINGS`.** No password, token, hash or biometric value
  is logged; the Phase 8 secret scans were clean. Log content is not itself access-controlled
  beyond filesystem permissions.
- **Biometric handling — partially verified.** Embeddings live outside the database; no
  plaintext biometric export exists. Retention/deletion policy is manual
  (`tools/delete_enrollment.py`); no automated retention was verified.
- **Attendance and audit integrity — `PASS WITH FINDINGS`.** Append-only journals, hash
  chaining, manifest chain and read-only verification tooling, verified across checkpoints.
  A corrupt record degrades availability rather than silently repairing data (documented
  limitation).
- **Crash and ambiguous-write handling — `PASS WITH FINDINGS`.** Distinguishable
  `not_applied` and `DATABASE_OUTCOME_UNKNOWN` outcomes; fail-closed behaviour on the tested
  paths. No exactly-once processing or automatic deduplication is claimed — no implementation
  or test establishes it.
- **Locking and concurrency — `NOT VERIFIED` for POSIX and network filesystems.** One
  process-local lock is implemented; cross-process and cross-host behaviour has no accepted
  evidence.
- **Backup and recovery — `PARTIAL`.** File-level backup and restore verified (16/16 recovery
  assertions); **no PostgreSQL dump/restore tooling was established by P8.3**.
- **Deployment security — `NOT VERIFIED`.** No CORS, TLS, reverse-proxy or forwarded-header
  validation exists at deployment level. Absence of `CORSMiddleware` in source is an
  implementation fact, not a deployment conclusion.
- **No security certification of any kind is claimed.**

---

## 8. Deployment and operational assessment

**What the accepted evidence demonstrates (P8.3, `CHECKPOINT-EVIDENCE`):** a disposable
`git archive` snapshot of 472 files installs cleanly; Python and frontend dependencies
install in isolation; 17/17 configuration cases behave fail-closed; 11/11 local
startup/shutdown checks pass for the shipped CLIs; 25/25 synthetic persistence checks pass;
16/16 recovery checks pass including invalid-recovery refusals; 1/1 dotenv-isolation probe
passes. Phase 6 CP6b separately demonstrated three healthy containers with zero restarts and
a complete authenticated lifecycle through the same-origin BFF.

**What it does not demonstrate:**

- **F-P83-01 (Medium, OPEN)** — a fresh installation has no audit `archive/` directory and
  nothing creates it, so the first `audit_rotate` seal fails closed (exit 2). Documentation
  states the prerequisite; the implementation is **not repaired**.
- **F-P83-02 (Low, OPEN)** — full backend serving startup under uvicorn and PostgreSQL-backed
  HTTP validation were **not completed**; the health endpoint, a protected `401` and a
  controlled shutdown are unproven on a running server.
- **No PostgreSQL dump/restore tooling** exists; the runbook states this plainly.
- **Deployment CORS, TLS and reverse-proxy behaviour remain unverified.**
- **POSIX locking behaviour remains unverified** — no accepted evidence exists.
- **Real camera and biometric runtime validation remain excluded.**

**The four evidence classes are distinct and are not equated here:** clean-install evidence
(P8.3 snapshot), local development evidence (P7/P8 offline runs), integration evidence
(P8.1/P8.2), and production deployment evidence (**none exists**).

Operationally, the accepted documentation set is strong: `docs/OPERATIONS_RUNBOOK.md`
(prerequisites, start/stop, migrations, audit operations, backup/restore, checklists),
`docs/TROUBLESHOOTING.md` (symptom-first diagnosis with escalation criteria),
`docs/CONFIGURATION_AND_LIMITATIONS.md` (every variable with its failure behaviour) and
`docs/API_REFERENCE.md` (the 15-route contract). Their procedures are sourced from the code
and the P8.3 evidence; they were not re-executed against a live system for this review.

---

## 9. Findings reconciliation

**Counts, derived from the authoritative records only.** Numbered findings: **34** —
**2 closed**, **32 open** — comprising DOC-01…DOC-18 (18), F-P83-01…05 (5), F-P82-01…03 (3)
and F-P848-01…08 (8). By severity: **Critical 1, High 3, Medium 12, Low 11,
Informational 7**. Separately, **seven Phase 6 limitations** (F1–F7) are retained without
severity labels. Phase 7 finding families are retained as recorded in the Phase 7 disposition
reports; their individual current statuses were **not** re-derived in this review and are
reported as such.

### 9.1 DOC-01 — DOC-18 (documentation audit, P8.4.1; accepted with findings)

| ID | Sev | Description | Latest status | Underlying issue |
|---|---|---|---|---|
| DOC-01 | Critical | README stated the API has no authentication | OPEN | **Corrected in documentation** (P8.4.2) — text no longer says this |
| DOC-02 | High | Status documents stopped before Phase 8 | OPEN | **Corrected in documentation** (P8.4.3, P8.4.8) |
| DOC-03 | High | API surface documented as 8 routes; implementation is 15 | OPEN | **Corrected in documentation** (P8.4.2, P8.4.6) |
| DOC-04 | High | `frontend/README.md` described a pre-Phase-5 dashboard | OPEN | **Corrected in documentation** (P8.4.2) |
| DOC-05 | Medium | `frontend/README.md` contradicted itself on test counts | OPEN | **Corrected in documentation** (P8.4.2) |
| DOC-06 | Medium | `requirements.txt` header names `mediapipe`/`insightface`/`onnxruntime`, none pinned | OPEN | **Open and uncorrected** — re-confirmed present at this baseline |
| DOC-07 | Medium | Root setup never covered the dashboard; layout incomplete | OPEN | **Corrected in documentation** (P8.4.2/8.4.3) |
| DOC-08 | Medium | No single authoritative environment-variable reference | OPEN | **Corrected in documentation** (P8.4.5) |
| DOC-09 | Medium | Audit operation undocumented for operators | OPEN | **Corrected in documentation** (P8.4.4) |
| DOC-10 | Medium | No backup and restore runbook | OPEN | **Corrected in documentation** (P8.4.4). The missing PostgreSQL dump/restore tooling is a **separate operational limitation** (see §8 and R-07); it is **not** part of F-P83-02, which concerns incomplete full backend serving startup and PostgreSQL-backed HTTP validation |
| DOC-11 | Medium | V002 application documented only inside a plan document | OPEN | **Corrected in documentation** (P8.4.4/8.4.5) |
| DOC-12 | Medium | Architecture decision log lags three phases | OPEN | **Partly corrected** — labelled foundational in the index (P8.4.8); the log still ends at D34 (P5.6) |
| DOC-13 | Medium | No licence, contribution guidance or security policy | OPEN | **Partly corrected** — `CONTRIBUTING.md` now exists; **`LICENSE` and `SECURITY.md` still absent** |
| DOC-14 | Low | README test-status statement contradicted the ledger | OPEN | **Corrected in documentation** (P8.4.3) |
| DOC-15 | Low | Accepted Phase 8 evidence not linked from status documents | OPEN | **Corrected in documentation** (P8.4.3/8.4.4/8.4.6); the P8.4.1 link repair closed nothing |
| DOC-16 | Low | `docs/` had no index and mixed four document classes | OPEN | **Corrected in documentation** (P8.4.6/8.4.7) |
| DOC-17 | Low | `DB_DESIGN.md` title no longer matches its content | OPEN | **Partly corrected** — labelled foundational in the index; the title itself is unchanged |
| DOC-18 | Informational | Release-surface hygiene (build logs etc.) | OPEN | **Open** — `p6_pytest*.log` and `p6_vitest.log` are still present at the root |

### 9.2 F-P83-01 — F-P83-05 (clean deployment and recovery, P8.3)

| ID | Sev | Description | Latest status | Underlying issue |
|---|---|---|---|---|
| F-P83-01 | Medium | Fresh-install audit rotation fails unless `<audit>/archive/` exists | **OPEN** | **Open** — mitigated by documented prerequisite only |
| F-P83-02 | Low | Full backend serving startup and PostgreSQL-backed HTTP validation not completed | **OPEN** | **Open** — no disposable PostgreSQL was used |
| F-P83-03 | Informational | Slow dependency installation on this host (`npm ci` ≈ 21 min) | **OPEN** | **Open** — environment only |
| F-P83-04 | Informational | CRLF materialisation of `package-lock.json` in the snapshot | **CLOSED** | **Resolved and verified** (normalized blob hash equals `HEAD`) |
| F-P83-05 | Informational | `.env` discovery walks up from the module location | **OPEN** | **Open** — guidance; `PYTHON_DOTENV_DISABLED=1` required |

### 9.3 F-P82-01 — F-P82-03 (security and reliability acceptance, P8.2)

| ID | Sev | Description | Latest status | Underlying issue |
|---|---|---|---|---|
| F-P82-01 | Low | First C1 run used the global interpreter | **Closed** (corrected) | **Resolved** — re-run in the isolated environment |
| F-P82-02 | Low | `vitest list` reported 76 while execution ran 111 | **Retained** | **Evidence-methodology note** — execution authoritative |
| F-P82-03 | Informational | Importing the API transitively imports OpenCV (`cv2`) | **OPEN** | **Open** — import cost and coupling only |

### 9.4 Phase 6 limitations F1 — F7

| ID | Description | Latest status | Underlying issue |
|---|---|---|---|
| F1 | Two residual sessions (one live, one expired-but-unrevoked) | Retained | **Open** — credentials unrecoverable; no DB manipulation authorized |
| F2 | Logout replay not verified | Retained | **Open** — unverified behaviour |
| F3 | One failing test at HEAD `d88658b` (4,141 passed / 1 failed / 43 skipped) | Retained | **Superseded in evidence** by P8.2 (0 failures) but **not formally closed** |
| F4 | Attendance check-in/checkout lifecycle untested | Retained | **Partly changed** — a checkout route now exists (`api.py:1284`); the full lifecycle remains untested at runtime |
| F5 | Biometric recognition unverified | Retained | **Open** — no end-to-end biometric validation |
| F6 | Non-Admin runtime RBAC untested | Retained | **Open** — HR Manager, Operator, Auditor unexercised at runtime |
| F7 | Authenticated forged-`Origin` not re-tested | Retained | **Open** — prior evidence only |

### 9.5 F-P848-01 — F-P848-08 (P8.4.8 consistency audit)

| ID | Sev | Description | Latest status | Underlying issue |
|---|---|---|---|---|
| F-P848-01 | Medium | Stale phase status in `README.md` / `DEVELOPMENT_STATUS.md` | **OPEN** | **Corrected in documentation** (C1) |
| F-P848-02 | Medium | Changelog gap for P8.4.4–P8.4.7 | **OPEN** | **Corrected in documentation** (C2) |
| F-P848-03 | Low | Root README navigation omissions | **OPEN** | **Corrected in documentation** (C3) |
| F-P848-04 | Low | One broken relative link | **OPEN** | **Corrected in documentation** (C4) |
| F-P848-05 | Low | Runbook obsolete forward reference; missing cross-references | **OPEN** | **Corrected in documentation** (C5) |
| F-P848-06 | Low | `CHANGELOG.md` absent from the index | **OPEN** | **Corrected in documentation** (C6) |
| F-P848-07 | Informational | Phase 3 eight-endpoint count read as current | **OPEN** | **Corrected in documentation** (C7) |
| F-P848-08 | Informational | Architecture and database labels read as current | **OPEN** | **Corrected in documentation** (C8) |

### 9.6 Phase 7 findings (families, retained as recorded)

`F-P746-01…08` (3 Medium, 2 Low, 3 Informational, timing-policy calibration),
`F-P747-01…05` (including F-P747-01 Medium — shipped `CameraConfig` default 1280×720 cannot
open the available camera — and F-P747-05 `NOT REPRODUCED`), `F-P748-01…05`,
`F-P749-01`, and `F-P7414R-01/02/03` (open, carried forward in P8.2). The
recognition-at-scale storage-I/O finding family (F-P747-04 / F-P748-03 / F-P748-05) survives
re-measurement. Their authoritative current states live in
`docs/PHASE7_4_15_OPEN_FINDINGS_DISPOSITION_REPORT.md` and
`docs/PHASE7_6_PERFORMANCE_FINDINGS_DISPOSITION_REPORT.md`; **individual statuses were not
re-derived for this report** and are preserved as last recorded.

**Reconciliation rule applied throughout:** a documentation correction is recorded as
"corrected in documentation" and **never** as resolved. No finding was closed, downgraded or
reclassified by this review. Recommended dispositions below are **recommendations**, not
approvals.

### 9.7 Recommended final dispositions (owner decision required)

| Group | Recommendation | Rationale | Owner decision required |
|---|---|---|---|
| DOC-01…DOC-05, DOC-07…DOC-11, DOC-14…DOC-16 | **Close as documentary** (text verified corrected) | The defect was the text; the text is verified corrected at `b3dd2cb` | Yes — closure is the owner's |
| DOC-06 | **Remediate `requirements.txt` header**, then close | Still present; pins are correct, header is stale | Yes |
| DOC-12, DOC-17 | **Remediate the source documents** (extend or retitle), then close | Labelling is a mitigation, not a fix | Yes |
| DOC-13 | **Retain OPEN** — supply `LICENSE` and `SECURITY.md` | Files still absent; a release blocker | Yes |
| DOC-18 | **Retain OPEN** — remove or ignore build logs at packaging | Logs still at the root | Yes |
| F-P83-01 | **Retain OPEN** — fix directory creation or keep the documented prerequisite | Implementation unrepaired | Yes |
| F-P83-02, F-P83-05 | **Retain OPEN** | Unverified / guidance | Yes |
| F-P83-03 | **Retain OPEN** (informational, environment) | Not a product defect | Yes |
| F-P83-04, F-P82-01 | **Already closed** — no action | Verified benign / corrected | No |
| F-P82-02, F-P82-03 | **Retain as recorded** | Methodology / import cost | Yes |
| Phase 6 F1, F2, F5, F6, F7 | **Retain OPEN** — each needs a validation checkpoint | No evidence exists | Yes |
| Phase 6 F3 | **Superseded by P8.2 evidence** — recommend recorded closure | Later accepted run has 0 failures; the underlying test is unchanged | Yes |
| Phase 6 F4 | **Retain OPEN** — no check-in route; lifecycle untested | Partial change only | Yes |
| F-P848-01…08 | **Recommend closure as documentary**, except none is a code defect | All eight were text defects, verified corrected | Yes |
| Phase 7 families | **Retain as last recorded**; optimization is a separate decision | No new evidence in P8.x | Yes |

---

## 10. Documentation and release-package assessment

**Status consistency — `PASS WITH FINDINGS`.** `README.md`, `DEVELOPMENT_STATUS.md` and
`CHANGELOG.md` agree with the ledger (P8.4.1–P8.4.8 accepted, P8.5 not started) and each names
the ledger's newest status block as authoritative. The `frontend/README.md` "ten rules that can carry an ambient credential" wording does not match the **9** session-cookie rules counted in source (§5.4); recorded, not a numbered finding, and no accepted document was edited.

**Navigation and links — `PASS`.** The documentation index covers every `docs/*.md` and every
root `*.md`; the root README reaches all current guidance; the previously broken link in the
P8.4.1 report resolves.

**Accuracy of routes, roles and configuration — `PASS WITH FINDINGS`.** The 15-route
inventory matches source exactly; the four-role matrix matches `src/authz.py`; the
configuration reference states `ATTENDANCE_TIER2_CLEANUP_DATABASE_URL` although it is absent
from `.env.example` (noted in P8.4.1, still true). Documentation never presents an unverified
behaviour as verified.

**Known limitations — `PASS`.** Liveness calibration, latency, CORS/TLS, POSIX locking,
biometric accuracy, the CSRF gap and the missing PostgreSQL backup tooling are all stated
explicitly.

**Historical labelling — `PASS WITH FINDINGS`.** `PROJECT_PLAN.md`, the Phase 4/5/6/7 plans
and the earlier evidence documents are labelled historical or evidence in the index;
`ARCHITECTURE.md` and `DB_DESIGN.md` are now labelled foundational/incomplete (DOC-12,
DOC-17 still open).

**Release packaging — `FAIL`.** Verified at this baseline:

- no `LICENSE` file (DOC-13, open);
- no `SECURITY.md` disclosure policy (DOC-13, open);
- build logs `p6_pytest.log`, `p6_pytest_dots_final.log`, `p6_pytest_final.log`,
  `p6_pytest_full.log`, `p6_pytest_full_final.log`, `p6_pytest_nodot_final.log` and
  `p6_vitest.log` present at the repository root (DOC-18, open);
- no packaging manifest, version tag or distribution artifact;
- no CI configuration verified in this review.

No packaging files were created by P8.5, and **release packaging must not be described as
complete**.

---

## 11. Final acceptance matrix

| Dimension | Evaluation | Evidence-based explanation |
|---|---|---|
| Core computer vision functionality | **PARTIAL** | Pipeline modules exist and are unit/integration tested (`src/face_*.py`, `quality.py`, `temporal_verification.py`); real model inference and real-camera runs are `NOT VERIFIED`; Phase 1 empirical CV evaluation remains BLOCKED on consented labelled data |
| Attendance processing | **PARTIAL** | Engine, eligibility gate, persistence and recovery are tested (P8.1/P8.2); no check-in route exists and the live lifecycle is untested (F4) |
| Persistence and audit integrity | **PASS WITH FINDINGS** | Append-only journals, hash chain verified read-only in CP6b and re-exercised in P8.3 (25/25); corrupt-record availability limitation retained |
| Database integration | **PARTIAL** | PostgreSQL access layer, migrations and schema gate are `SOURCE-VERIFIED` and unit-tested; live serving against PostgreSQL is `NOT VERIFIED` (F-P83-02); Tier-2 real-database concurrency BLOCKED since Phase 5 |
| Backend functionality | **PASS WITH FINDINGS** | 15 routes match source; 948 P8.1 executions and 2,574 P8.2 executions with 0 failures; no check-in route |
| Authentication and authorization | **PASS WITH FINDINGS** | Argon2id, hashed session tokens, revocation, four-role matrix, 403 envelope all tested; non-Admin runtime roles untested (F6); residual sessions (F1); logout replay unverified (F2) |
| Frontend functionality | **PASS WITH FINDINGS** | 641 tests across 42 files and 111 BFF tests pass; 11-rule allowlist verified in source; production build not re-executed in Phase 8 (`NOT VERIFIED`) |
| Security posture | **PASS WITH FINDINGS** | Guards on 6 mutating routes, loopback-only bind, sanitized errors, clean secret scans; **three user-admin mutations lack a trusted-Origin guard and `SameSite=Lax` is not comprehensive CSRF protection**; no certification claimed |
| Reliability | **PASS WITH FINDINGS** | Fail-closed refusal paths and ambiguous-write distinctions tested; process-local locking and rate limiting retained as limitations |
| Performance | **INCONCLUSIVE** | H-O1 end-to-end latency `INCONCLUSIVE` (P7.6); p99 unmeasured; cross-session variance unresolved; recognition cost dominated by per-candidate storage I/O |
| Liveness | **INCONCLUSIVE** | Stage implemented but `disabled` by default (`config.py:505–513`); calibration `INCONCLUSIVE` (P7.5); not operationally wired |
| Deployment | **PARTIAL** | Phase 6 container lifecycle accepted with findings; P8.3 clean snapshot and 11/11 startup checks; full serving startup untested; CORS/TLS/proxy `NOT VERIFIED` |
| Backup and recovery | **PARTIAL** | File-level backup/restore 16/16 checks; audit archive prerequisite open (F-P83-01); **no PostgreSQL dump/restore tooling** |
| Operational readiness | **PASS WITH FINDINGS** | Runbook, troubleshooting and configuration reference are complete and consistent; procedures not re-executed live; F-P83-01 prerequisite documented only |
| Documentation | **PASS WITH FINDINGS** | Index, API, configuration, operations and troubleshooting sets consistent; 18 DOC findings open, most corrected in text; DOC-06/12/13/17/18 unresolved |
| Release packaging | **FAIL** | No `LICENSE`, no `SECURITY.md`, root build logs present, no packaging manifest or version artifact |
| Testing evidence | **PASS WITH FINDINGS** | Large, repeatable, checkpoint-scoped suites with 0 failures; no live-service, camera, liveness or deployment-level coverage |
| Production readiness | **NOT VERIFIED** | No production deployment evidence exists; hardening, TLS, CORS at the edge, PostgreSQL restart/recovery and operational burn-in are all absent |

**Overall recommended disposition: ACCEPTED WITH FINDINGS.** The project delivered its
documented scope for everything that could be validated offline, with the attendance check-in
path, real biometric validation, liveness calibration, production hardening and release
packaging explicitly outstanding. This recommendation does **not** imply production
readiness, release clearance or the closure of any finding.

---

## 12. Prioritized risk register

| ID | Severity | Risk | Impact | Evidence | Existing mitigation | Remaining exposure | Recommended next action | Blocks |
|---|---|---|---|---|---|---|---|---|
| R-01 | High | Three user-administration mutations lack a trusted-Origin guard, with only `SameSite=Lax` | A same-site but cross-origin or script-driven request could change roles or deactivate accounts under a live session | `api_user.py:312,354,392`; README CSRF statement | Session cookies `HttpOnly` + `Lax`; role checks still apply to the acting user | Real CSRF exposure on privileged operations | Add `require_trusted_origin_dependency` to the three routes | Production use |
| R-02 | High | Audit rotation cannot seal a fresh installation until an operator creates `archive/` | First rotation fails (exit 2); no sealed archive, so audit continuity depends on manual steps | F-P83-01; `audit_rotation.py` | Documented runbook prerequisite; fails closed | Operator error on first install | Create the directory in code (or ship it) | Deployment |
| R-03 | High | No production-deployment evidence for CORS, TLS, reverse proxy or forwarded headers | Origin/cookie behaviour behind a proxy is unproven; misconfiguration could widen exposure | P8.2 §F limit; P8.3 area D | Loopback default; guards in app | Unknown edge behaviour | One staged deployment validation | Production use |
| R-04 | High | Real biometric recognition never validated end-to-end | Recognition accuracy unknown; false accept/reject rates unknown | F5; empty model/embedding storage in Phase 6 | Synthetic/unit tests of pipeline stages | Unknown real-world correctness | Consented-data validation run | Production use |
| R-05 | Medium | Liveness stage uncalibrated and disabled by default | No presentation-attack protection in operation | P7.5 `INCONCLUSIVE`; `config.py:505–513` | Stage off by default (fail-safe for false accepts) | Spoofing exposure if enabled without calibration | Calibration and controlled validation | Production use |
| R-06 | Medium | Backend serving startup never validated against PostgreSQL | Health endpoint, 401 path and shutdown unproven on a real server | F-P83-02 | CLI startup checks; offline integration tests | First-run failures at deployment | Repeat area D with a disposable PostgreSQL | Deployment |
| R-07 | Medium | No PostgreSQL dump/restore tooling | Database loss requires manual reconstruction; media loss not covered by a database backup | P8.3 §10–§12 (file-level only); runbook states absence | File-level backup and 16/16 recovery checks | Unrecoverable database state | Establish a documented dump/restore procedure | Production use |
| R-08 | Medium | Attendance check-in path absent; lifecycle untested | Half the attendance cycle cannot be exercised through the API | F4; only `POST .../checkout` exists | Checkout implemented and tested; read path verified | Functional gap in the core use case | Decide whether check-in is in scope; then implement and validate | Product completeness |
| R-09 | Medium | Non-Admin runtime RBAC unexercised at deployment level | HR Manager, Operator and Auditor behaviour against a live system is unproven | F6 | Unit/integration RBAC tests pass | Privilege errors may surface only at runtime | Create test identities and exercise each role | Production use |
| R-10 | Medium | Two residual sessions, one expired-but-unrevoked | A stale credential with unknown reachability remains in the session store | F1 | Session lifetime enforcement; revocation mechanism exists | Small residual access surface | Owner-authorized revocation through the application | Production use |
| R-11 | Medium | End-to-end latency `INCONCLUSIVE`; p99 unmeasured | Capacity and responsiveness at scale unknown | P7.6; P8.2 carried-forward limitations | Bounded measurements of components | Undefined performance envelope | Bounded measurement on defined hardware | Production use |
| R-12 | Medium | `LICENSE` and `SECURITY.md` absent | No legal terms and no vulnerability disclosure route | DOC-13; root listing | `CONTRIBUTING.md` exists | Cannot distribute or accept reports responsibly | Owner supplies both files | Release packaging |
| R-13 | Medium | `python-dotenv` walks up from the module directory | An unrelated parent `.env` could supply configuration in a development layout | F-P83-05 | `PYTHON_DOTENV_DISABLED=1` documented; P8.3 ran with dotenv disabled | Misconfiguration in nested installs | Isolate the install directory; keep the flag documented | Deployment |
| R-14 | Low | POSIX and network-filesystem locking unverified | Concurrent rotation from two processes could interleave | `audit_locking.py` (single process-local lock) | Fails closed on detectable conflicts | Cross-process corruption risk on shared storage | Validate on the target platform | Production use |
| R-15 | Low | Build logs present at the repository root; `requirements.txt` header stale | Confusing release surface and misleading dependency narrative | DOC-18, DOC-06 (both re-confirmed at this baseline) | Documentation notes the correct dependency set | Packaging hygiene only | Remove/ignore logs; correct the header | Release packaging |
| R-16 | Low | Frontend production build not re-executed in Phase 8 | Build status at `b3dd2cb` unproven | No `next build` execution in P8.1–P8.3 | Phase 5 build evidence; 752 frontend tests across P8.1/P8.2 | Build regression could surface late | Run `next build` once at the release candidate | Release packaging |

No medium-severity risk is recorded as informational; R-05 through R-13 are Medium and are
grouped with High risks in any release decision.

---

## 13. Explicit exclusions and unverified areas

**Not executed for this review (by authorization or for safety):** the test suite; any
service start; any database connection; migrations; Docker; camera or biometric input;
dependency installation; external network calls; `next build`; `git` writes of any kind.

**Not verified, stated plainly:**

1. Live-camera capture and real model inference (`NOT VERIFIED`).
2. Biometric recognition accuracy, false accept/reject rates (`NOT VERIFIED`).
3. Liveness behaviour on real faces (`INCONCLUSIVE`; stage disabled).
4. Backend serving startup under uvicorn with PostgreSQL, including the health endpoint and a
   protected `401` on a live server (F-P83-02).
5. Deployment-level CORS, TLS, reverse-proxy and forwarded-header behaviour.
6. POSIX and network-filesystem locking. `audit_locking.py` implements one process-local
   lock; no accepted record establishes behaviour across processes on POSIX or on a network
   filesystem, and **no finding identifier is attached to this limitation** in the accepted
   records.
7. PostgreSQL dump/restore capability — no tooling exists.
8. Non-Admin runtime role behaviour against a deployed system (F6).
9. Logout replay (F2) and the authenticated forged-`Origin` case (F7).
10. End-to-end latency and p99 (H-O1 `INCONCLUSIVE`).
11. Frontend production build at this baseline.
12. Markdown rendering of the documentation set and of this report — all quality checks were
    textual; no renderer was used.
13. Phase 7 individual finding statuses were not re-derived; the Phase 7 disposition reports
    remain authoritative.
14. Attendance check-in: no such route exists in the current API. The accepted records do not
    state whether its absence is a recorded design decision or an omission, so neither is
    asserted here.

---

## 14. Recommended final disposition

**Recommendation: ACCEPTED WITH FINDINGS** for the project as scoped and as evidenced.

**Grounds:** the documented core objectives are implemented and `SOURCE-VERIFIED`; every
executed validation suite reported zero failures at its checkpoint; the security-critical
documentation defects are corrected in text; and the retained limitations are disclosed
rather than hidden.

**Conditions inherent in that recommendation (none of which is a finding closure):**

- Acceptance does **not** mean production readiness, deployment clearance or release
  packaging readiness (packaging is `FAIL`).
- The three unguarded user-administration mutations (R-01) and the audit-archive
  initialization gap (R-02) should be resolved before any production use.
- Real biometrics, liveness, deployment-level CORS/TLS and PostgreSQL recovery remain
  unvalidated and must not be described as validated.

**Rejected alternatives:** `ACCEPTED` (would imply more than the evidence supports, given a
`FAIL` packaging dimension and open Medium findings); `CONDITIONALLY ACCEPTED` (would imply
that acceptance lapses unless conditions are met — the owner has issued no such conditions);
`NOT ACCEPTED` (the delivered software and its evidence do not support rejection of the
project's scoped work).

This is a recommendation only. The project owner decides.

---

## 15. Owner decision

**PENDING.**

- Owner decision: _
- Date: _
- Recorded in: `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` (not modified by P8.5; no P8.5 entry
  exists)
- Scope of the decision: acceptance of P8.5 and of the project as scoped, on the evidence in
  this report. Acceptance does not close any finding and does not establish production,
  deployment or release readiness unless the owner explicitly records otherwise.

---

## 16. Evidence index

**Source (this baseline, `SOURCE-VERIFIED`)**

| Topic | Reference |
|---|---|
| Route definitions | `src/api.py:1001–1310`; `src/api_login.py:490`; `src/api_logout.py:145`; `src/api_me.py:105`; `src/api_user.py:261–392` |
| Origin guard placement | `src/api.py:971,1056,1172,1220,1293`; `src/api_login.py:488–490`; `src/api_logout.py:143–145` |
| Origin canonicalization | `src/origin.py:74–186` |
| Role matrix | `src/authz.py:118–157` |
| Password hashing | `src/password.py:1–60` |
| Session cookie attributes | `src/api_cookies.py:73–114`; `src/config.py:1428,1509` |
| Session policy/lifetimes | `src/config.py:1011,1350–1366` |
| Loopback bind rule | `src/config.py:1062–1109` |
| Liveness disabled by default | `src/config.py:505–513`; `src/liveness.py` |
| Audit chain and fsync | `src/audit_writer.py:72,247–277` |
| Rotation and locking | `src/audit_rotation.py`; `src/audit_locking.py`; `tools/audit_rotate.py` |
| PostgreSQL layer | `src/db.py:1–60`; `migrations/V001__employee.sql`, `migrations/V002__security.sql` |
| BFF allowlist | `frontend/src/lib/server/proxy.ts` (6 `forwardsOrigin: true`, 9 `forwardsSessionCookie: true`) |
| Frontend scripts | `frontend/package.json` (`dev`, `build`, `start`, `lint`, `typecheck`, `test`) |
| Test inventory | 107 files under `tests/`, 3,325 `def test_` functions; 42 files under `frontend/tests/` |

**Accepted checkpoint reports and records**

| Document | Used for |
|---|---|
| `docs/P8_1_FULL_SYSTEM_INTEGRATION_VALIDATION_REPORT.md` | 948 / 945 / 3 skipped; 641 frontend tests across 42 files; 5 harness runs |
| `docs/P8_2_SECURITY_AND_RELIABILITY_ACCEPTANCE_REPORT.md` | 2,574 / 2,569 / 5 skipped / 0 failures; 111 BFF tests; CORS probe; carried-forward limitations |
| `docs/P8_3_CLEAN_DEPLOYMENT_AND_RECOVERY_REPORT.md` | 70 assertions; F-P83-01…05; areas C–G |
| `docs/PHASE7_7_FINAL_REGRESSION_REPORT.md` | 4,413 passed / 8 skipped / 35 deselected; 11 H-O1 tests |
| `docs/PHASE7_6_PERFORMANCE_FINDINGS_DISPOSITION_REPORT.md` | Phase 7 finding families and disposition |
| `docs/PHASE7_5_LIVENESS_CALIBRATION_AND_LIMITATIONS_VALIDATION_REPORT.md` | Calibration `INCONCLUSIVE` |
| `docs/P8_4_1_DOCUMENTATION_AUDIT_REPORT.md` | DOC-01…DOC-18 with severities |
| `docs/P8_4_8_FINAL_DOCUMENTATION_CONSISTENCY_AUDIT_REPORT.md` | F-P848-01…08; packaging `FAIL` |
| `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` | Acceptance records; Phase 6 F1–F7; Phase 8 dispositions |
| `docs/PHASE6_DOCKER_DEPLOYMENT.md` §13.3, §17 | Container lifecycle validation |
| `docs/CONFIGURATION_AND_LIMITATIONS.md` | Findings register; variable defaults |
| `docs/API_REFERENCE.md`, `docs/OPERATIONS_RUNBOOK.md`, `docs/TROUBLESHOOTING.md`, `docs/README.md` | Current guidance and index |

---

## 17. Report generation metadata

| Item | Value |
|---|---|
| Checkpoint | P8.5 — Final Project Acceptance |
| Executed | 2026-12-08 |
| Branch / HEAD | `main` / `b3dd2cb7d33de61b2631a33f1c80a0d947a58d97` |
| Previous accepted baseline | `4af1b01475018777fd9448f74bbfdddf59cbeaa6` |
| Ledger at review | 711 lines, 45,386 bytes, SHA-256 `2777502bf68d357a3010c08f1c2b96fd6f94433da7d179445dd2122b6529f1d2` |
| Files created by P8.5 | exactly one — `docs/P8_5_FINAL_PROJECT_ACCEPTANCE_REPORT.md` |
| Files modified by P8.5 | none |
| Ledger | not modified; no P8.5 entry recorded |
| Git operations | none beyond read-only inspection; nothing staged, committed or pushed |
| Authoritative evidence order | source and configuration; tests; accepted checkpoint reports; owner ledger; current documentation; historical plans |

**SHA-256 of this report.** A document cannot contain its own digest; recording one here
would be self-referential and unstable. The digest is computed after writing and reported in
the checkpoint's execution summary. Verification method:
`sha256sum docs/P8_5_FINAL_PROJECT_ACCEPTANCE_REPORT.md`.

**Self-reference statement.** Section 17 is metadata, not evidence. Every evaluative claim in
§1–§14 cites a source file, an accepted checkpoint report, or the owner ledger in §16.

---

## 18. Checkpoint stop condition

**P8.5 — EXECUTION COMPLETE — PENDING OWNER ACCEPTANCE.**

No owner acceptance has been recorded. The ledger has not been appended to. P8.5 is not
accepted, and no follow-up implementation phase has been started.
