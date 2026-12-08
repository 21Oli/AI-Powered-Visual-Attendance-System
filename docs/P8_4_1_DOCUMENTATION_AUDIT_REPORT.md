# P8.4.1 — Documentation Inventory and Audit Report

**Checkpoint:** P8.4 — Documentation and Release Preparation
**Sub-checkpoint:** P8.4.1 — Documentation Inventory and Audit
**Report status:** AUDIT COMPLETE — awaiting owner review
**Audit date:** 2026-12-07
**Work executed:** read-only static inspection; no file was created or modified during the audit itself
**Disposition:** PASS WITH FINDINGS — 18 documentation findings (1 Critical, 3 High, 9 Medium, 4 Low, 1 Informational), 0 repaired, 0 closed

---

## 1. Purpose, scope and authorization

### 1.1 Purpose

This report records what documentation exists in the repository, whether it describes the
implementation accurately, what is missing, what is outdated, and what must be produced to
hand the project over operationally during P8.4.

It exists because the project's own rules require documentation to follow implementation and
never to claim unimplemented work (`PROJECT_PLAN.md` rules 7 and 5). Earlier phases produced
extensive documentation, but no checkpoint has ever compared the documentation corpus as a
whole against the code that now exists after Phases 5–8.

### 1.2 Authorization

- The project owner authorized P8.4 to begin and authorized P8.4.1 as a **read-only**
  documentation audit.
- The audit itself created, modified, moved and deleted nothing.
- Creation of this single report file, `docs/P8_4_1_DOCUMENTATION_AUDIT_REPORT.md`, was
  separately and explicitly authorized by the project owner after the audit findings were
  presented.
- No other file was authorized for creation or modification at this checkpoint.

### 1.3 Scope

In scope:

- Every tracked Markdown document in the repository (62 files).
- `requirements.txt`, `.env.example`, `.gitignore`, `docker-compose.yml`, `backend/Dockerfile`,
  `backend/docker-entrypoint.sh`, `frontend/Dockerfile`, `pytest.ini`.
- Application source, migrations, tests and tooling **only as evidence** used to test
  documentation claims.

Out of scope and explicitly not performed:

- No documentation was edited.
- No application source or configuration was modified.
- No database migration was run and no database was connected to.
- No biometric data was accessed and no camera was opened.
- No test suite, server, container or deployment was started.
- P8.5 was not started.

### 1.4 Severity classification

| Severity | Meaning in this report |
|---|---|
| **Critical** | A false statement in a primary document that is security-relevant or that would cause materially wrong operator/reviewer action. |
| **High** | A primary document materially misdescribes the implemented system (surface, capability or status), or a whole class of documentation is absent for a delivered subsystem. |
| **Medium** | Documentation is incomplete, split across documents with no authoritative source, stale in a way that misleads setup or operation, or missing for a required deployment step. |
| **Low** | Local inaccuracy, internal contradiction, discoverability problem or release-hygiene issue with limited operational consequence. |
| **Informational** | Recorded for completeness; no correctness or operational impact claimed. |

---

## 2. Repository baseline and integrity

### 2.1 Git baseline

| Item | Observed |
|---|---|
| Branch | `main` |
| HEAD | `4af1b01475018777fd9448f74bbfdddf59cbeaa6` |
| HEAD subject | "Add Phase 8 acceptance records for P8.3 with findings and validation details" |
| HEAD date | 2026-12-02 |
| Working tree at audit start | Clean (`git status --porcelain` produced no output) |
| Working tree at audit end | Clean |
| P8.3 acceptance commit present | **Yes** — `git cat-file -t` reports `commit`; it is HEAD itself |

### 2.2 Evidence chain around the baseline

Recent history confirms the intended sequence of P8.3 evidence and acceptance commits:

```text
4af1b01  2026-12-02  Add Phase 8 acceptance records for P8.3 with findings and validation details
557fea0  2026-12-02  Add P8.3 local-only artifacts to .gitignore for clean deployment and recovery
92edb1f  2026-12-02  Add Phase 8 acceptance records with findings for P8.1 and P8.2
759f6cf  2026-12-02  Add synthetic and audit data files for recovery and tampered chain scenarios
14859d5  2026-12-02  Add P8.3 validation scripts for configuration, dotenv, DSN scanning, and synthetic persistence
52c0794  2026-12-02  Add CORS response-header probe and test suite for API audit
470db1a  2026-12-02  docs(p8.3): add clean deployment and recovery validation evidence
```

### 2.3 Acceptance-ledger state

`docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` records:

- Phase 5 — accepted by the owner on 2026-11-20 with disclosed limitations (Tier-2 concurrency
  BLOCKED).
- Phase 6 — accepted WITH FINDINGS on 2026-11-27 (findings F1–F7 preserved).
- P8.1, P8.2, P8.3 — each **ACCEPTED — PASS WITH FINDINGS** on 2026-12-02.
- **F-P83-01 (Medium): OPEN.**
- **F-P83-02 (Low): OPEN.**
- **P8.4–P8.5: NOT STARTED** at the time of the audit.

No acceptance has been pre-filled for P8.4. This report is audit evidence, not an acceptance
record, and it does not change the ledger.

### 2.4 Integrity observations

- No `.git/index.lock` and no concurrent Git process were observed.
- The seven `p6_*.log` files at the repository root are **untracked** and correctly covered by
  the `*.log` rule at `.gitignore:46`; they do not affect Git state.
- The working tree remained clean before and after the audit; the only change in this
  sub-checkpoint is the creation of this report, which is deliberate and authorized.

---

## 3. Audit methodology

### 3.1 Principle

**A documented feature was not assumed to be implemented, and an implemented feature was not
assumed to be documented.** Every claim in this report is traceable either to a
documentation line and a corresponding source path, or to a previously accepted phase
evidence document.

### 3.2 Evidence tiers used

| Tier | Source | Use |
|---|---|---|
| A | Application source under `src/`, `tools/`, `frontend/src/`, `migrations/` | Primary evidence of implemented behaviour. |
| B | Configuration files (`requirements.txt`, `.env.example`, `package.json`, `docker-compose.yml`, Dockerfiles, `pytest.ini`, `.gitignore`) | Evidence of declared requirements and actual configuration surface. |
| C | Accepted phase evidence (`docs/P8_1…`, `docs/P8_2…`, `docs/P8_3…`, `docs/P6…`, P5/P7 reports) and the owner acceptance ledger | Evidence of what was actually validated, and of which limitations remain open. |
| D | Tests present in `tests/` and `frontend/tests/` | Evidence of asserted behaviour **only**; the presence of a test file is not treated as proof that a capability runs in production. |
| E | Documentation under audit (root Markdown, `docs/`, `frontend/README.md`) | The claims being tested. |

### 3.3 Techniques

- **Structural enumeration:** full path inventory of tracked Markdown (`git ls-files '*.md'` →
  62 files), the `docs/` corpus, `tools/` and `migrations/`.
- **Heading-level mapping:** `grep` of Markdown heading levels to establish each document's
  actual coverage without dumping file bodies.
- **Claim-to-code cross-checks:** for each material claim, a `grep` of the cited implementation
  path. Examples: route registration in `src/api.py`; middleware registration; permission
  guards; proxy allowlist entries; environment-variable reads in `src/config.py` and
  `src/logging_setup.py`.
- **Numeric reconciliation:** documentation test counts compared with the accepted P8.2
  measurement and with the count of test files on disk.
- **Reference-graph analysis:** `git grep` over `*.md` to determine which documents are
  referenced by other documents and which are orphaned.
- **Ignore-state checks:** `git ls-files` and `git check-ignore -v` to distinguish tracked,
  untracked and ignored artifacts.

### 3.4 Deliberate limits

- No test suite was executed; no test result in this report is a new measurement. Every count
  attributed to execution comes from an accepted evidence document and is cited as such.
- No database, server, container, camera or biometric path was exercised.
- Claims that could not be resolved from Tier A–E evidence are marked **UNVERIFIED** rather
  than inferred (see §13).
- No documentation was repaired. Every finding is recorded, none is closed.

---

## 4. Documentation inventory

Four tiers, ordered by the reader's likely path through the repository.

### 4.1 Tier 1 — root reference documents

| File | Lines | Role | Condition found |
|---|---|---|---|
| `README.md` | 596 | Entry point: status, setup, API, storage, container deployment | **Stale and contradicted in places** |
| `ARCHITECTURE.md` | 1,566 | Decision log D1–D34 with rationale per step | Accurate through Phase 5; **stops there** |
| `DB_DESIGN.md` | 1,307 | Phase 3 employee-metadata schema, plus §12 Phase 5 identity schema | Accurate; scope title misleading |
| `DEVELOPMENT_STATUS.md` | 5,848 | Step-by-step record, Steps 01–74 | Accurate but **frozen at 2026-11-27** |
| `CHANGELOG.md` | 2,077 | Keep-a-Changelog entries | Accurate through P5.6; **no Phase 6/7/8** |
| `PROJECT_PLAN.md` | 239 | Roadmap and intended architecture | Phase 1 effectively only |
| `frontend/README.md` | 480 | Dashboard reference | **Substantially outdated** |
| `requirements.txt` | 33 | Python dependency pins | Pins correct; **header obsolete** |
| `.env.example` | 158 | Environment template with per-key guidance | Good, but **incomplete** |

### 4.2 Tier 2 — operational and design documents

| File | Lines | Content | Condition |
|---|---|---|---|
| `docs/PHASE6_DOCKER_DEPLOYMENT.md` | 858 | Topology, container structure, build/run, environment reference (§7), volumes, migration procedure, backup considerations, health/logging, security, verification, limitations, rollback, acceptance status | Strongest operational document in the repository |
| `docs/AUDIT_JOURNAL_DESIGN.md` | 1,631 | Audit record schema, canonical serialization, chain/genesis, writer trust, crash behaviour, retention/rotation/manifest, verify CLI, test matrix, implementation notes | Accurate design record; not operator-facing |
| `docs/YUNET_MODEL.md` | — | Model provenance, verification, replacement, troubleshooting | Adequate for its scope |
| `docs/S8_CONTRACT_V1_2.md` | — | Schema contract for physical-schema verification | Internal contract record |
| `docs/S7_MILESTONE_E_READINESS.md` | — | Readiness notes | Internal planning record |
| `docs/PHASE5_IMPLEMENTATION_PLAN.md` | — | Phase 5 plan; §10.1 contains the only V002 application runbook | Plan document doubling as a runbook |

### 4.3 Tier 3 — phase evidence and acceptance records

Accepted evidence (owner-accepted, referenced by the ledger):

```text
docs/P5_5_AUDIT_ACCEPTANCE_EVIDENCE.md
docs/P5_6_ACCEPTANCE_EVIDENCE.md
docs/P5_7_FRONTEND_AUTHENTICATION.md
docs/P5_8_ROLE_AWARE_UI_SECURITY.md
docs/P5_9_PHASE5_FINAL_ACCEPTANCE.md
docs/P6_DEPLOYMENT_ACCEPTANCE_EVIDENCE.md
docs/P7_1 … docs/P7_7            (baseline, liveness, performance, final regression)
docs/P8_1_FULL_SYSTEM_INTEGRATION_VALIDATION_REPORT.md
docs/P8_2_SECURITY_AND_RELIABILITY_ACCEPTANCE_REPORT.md
docs/P8_3_CLEAN_DEPLOYMENT_AND_RECOVERY_REPORT.md
```

Decision and design records (not acceptance):

```text
docs/PHASE7_2_LIVENESS_ARCHITECTURE.md
docs/PHASE7_2A_THRESHOLD_CALIBRATION_DESIGN.md
docs/PHASE7_3_LIVENESS_IMPLEMENTATION_REPORT.md
docs/PHASE7_3_R1_AUDIT_REMEDIATION_REPORT.md
docs/PHASE7_3_SOURCE_AUDIT_REPORT.md
docs/PHASE7_4_1 … docs/PHASE7_4_15        (validation plan through disposition)
docs/PHASE7_4_10*                          (eligibility authority decisions)
docs/PHASE7_ADVANCED_LIVENESS_OPTIMIZATION_PLAN.md
docs/PHASE4_DASHBOARD_PROPOSAL.md
docs/PHASE4_IMPLEMENTATION_PLAN.md
docs/PHASE5_IMPLEMENTATION_PLAN.md
```

Acceptance authority:

```text
docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md    (191 lines) — single source of accepted status
```

### 4.4 Tier 4 — untracked, disposable and non-Markdown artifacts

| Artifact | Status |
|---|---|
| `tmp/cp6b-activation/*.md` (6 checkpoint reports) | **Untracked**; the ledger says so explicitly |
| `tmp/p8_3/**` (evidence, manifests, scripts, fixtures) | Committed selectively in `470db1a`/`14859d5`/`759f6cf`; the rest is ignored per `.gitignore` lines 63–67 |
| `reports/phase1_evaluation.md` | Evaluation report (Phase 1) |
| `p6_pytest*.log`, `p6_vitest.log` (7 files) | Untracked and ignored (`*.log`, `.gitignore:46`) |
| `.env` | Present locally, git-ignored; **not read** during the audit |

### 4.5 Documents absent from the repository

Confirmed absent (no file of that name exists anywhere in the tree):

```text
LICENSE
CONTRIBUTING.md
SECURITY.md
CODE_OF_CONDUCT.md
docs/README.md            (no index for the 52-file docs corpus)
docs/OPERATIONS_RUNBOOK.md (no single operational runbook)
docs/TROUBLESHOOTING.md
docs/API.md               (no API reference document)
```

### 4.6 Inventory summary

| Category | Count |
|---|---|
| Tracked Markdown files | 62 |
| — root reference documents | 7 |
| — dashboard reference | 1 |
| — operational/design documents in `docs/` | 6 |
| — phase evidence and decision records in `docs/` | 52 |
| — Phase 1 evaluation report | 1 |
| Tracked non-Markdown documentation/config artifacts | 9 |
| Untracked Markdown checkpoint reports | 6 |
| Python tools on disk | 15 + 2 SQL scripts |
| Python tools documented in `README.md` | 9 |

---

## 5. Documentation coverage matrix

Legend — **Documented:** Is the area described anywhere a reader would find it?
**Accurate:** Does the description match the implementation (Tier A evidence)?

| # | Area | Documented? | Accurate? | Evidence / gap |
|---|---|---|---|---|
| 1 | System architecture and component responsibilities | Partial | Yes for the `src/` CV pipeline; **no** decision entry for auth, audit, deployment or liveness | `ARCHITECTURE.md` D1–D34 ends at Phase 5 P5.6 |
| 2 | Backend startup procedure | Yes | Yes — `run_api.py`, exit codes, single-process guard, G2 gate | `README.md` §"Phase 3 development API (loopback-only)" |
| 3 | Frontend startup procedure | **No** in root README | Frontend README only, and itself stale | `README.md` mentions `frontend/` only at lines 562 and 568, both in the Docker section |
| 4 | Python and Node.js requirements | Partial | Python yes (3.14); Node declared only in `frontend/package.json` and `frontend/README.md` | `engines.node >=20.9.0`; root README has no Node prerequisite |
| 5 | Dependency installation | Partial | `pip install -r requirements.txt` yes; **`npm ci` absent from root README** | `requirements.txt`; `frontend/README.md` |
| 6 | Environment variables and defaults | Split across four documents | Mostly accurate; one variable documented in only one place and absent from the template | `.env.example`, `docs/PHASE6…` §7.1, `src/config.py`, `src/logging_setup.py` |
| 7 | Authentication | **No** in root README; stated as absent | **Actively contradicted by the implementation** | `README.md:179-184` vs `src/api_login.py:490`, `src/api_logout.py:145`, `src/api_me.py:105` |
| 8 | Admin, HR Manager, Operator, Auditor permissions | Only in phase evidence | Not in any user-facing document | `src/authz.py`, `guard(Permission.EMPLOYEES_READ)` at `src/api.py:1109`, `ATTENDANCE_READ` at `:1258` |
| 9 | Database configuration and migrations | Yes | Yes; V002 application exists only inside a plan document | `DB_DESIGN.md` §3, §12; `docs/PHASE5_IMPLEMENTATION_PLAN.md` §10.1 |
| 10 | Attendance event persistence | Yes | Yes — detailed and consistent with `src/attendance_store.py` | `README.md` §"Attendance event storage" |
| 11 | Append-only audit records and integrity verification | Design-level only | Accurate as design; not presented as an operator procedure | `docs/AUDIT_JOURNAL_DESIGN.md` §1–§19 |
| 12 | Audit rotation and archive requirements | Design prose + a P8.3 finding | The procedure has never been written as a runbook, and its undocumented prerequisite is the defect F-P83-01 | `AUDIT_JOURNAL_DESIGN.md` §9; `docs/P8_3…` §13 |
| 13 | Backup and recovery procedures | Scattered across phase reports | No single runbook; scope is explicitly synthetic and non-live | `docs/PHASE6…` §10; `docs/P8_3…` §10–§11 |
| 14 | API behaviour and error responses | Partial | 8 of 15 routes documented; error-code list omits auth/audit codes | `README.md:104-112`, `:168-180` vs route registrations in `src/api_*.py` |
| 15 | Frontend/backend communication | Partial and stale | Documented as 8 allowlist pairs; the code defines 11 | `frontend/src/lib/server/proxy.ts:81`, rule table `:98-163` |
| 16 | Logging and sensitive-data protections | Partial | Accurate where stated; never consolidated into one statement | `ARCHITECTURE.md` D2, D3, D10, D11, D12; scattered |
| 17 | Testing and validation procedures | Partial | Commands correct; **counts contradictory across documents** | `README.md` §Setup vs `frontend/README.md` vs ledger P8.2 record |
| 18 | Known limitations and untested capabilities | Yes, dispersed | Individually accurate; no consolidated list | every phase report; no single register |

**Coverage conclusion:** of 18 areas, 3 are fully documented and accurate (2, 10, and
partially 9), 11 are partial, and 4 are effectively undocumented in any user-facing document
(3, 7, 8, and 12 from an operational standpoint).

---

## 6. Accuracy and completeness findings DOC-01 through DOC-18

All 18 findings are recorded below with their original severity, evidence and affected paths.
None was repaired, closed, downgraded or reinterpreted during this audit.

**Severity counts:** Critical 1 · High 3 · Medium 9 · Low 4 · Informational 1 (total 18).

| Severity | Findings |
|---|---|
| Critical | DOC-01 |
| High | DOC-02, DOC-03, DOC-04 |
| Medium | DOC-05, DOC-06, DOC-07, DOC-08, DOC-09, DOC-10, DOC-11, DOC-12, DOC-13 |
| Low | DOC-14, DOC-15, DOC-16, DOC-17 |
| Informational | DOC-18 |

---

### DOC-01 — **Critical** — README states the API has no authentication

**Affected file:** `README.md` (lines 179–184)

**Quoted claim:**

> **Security limitations (by design, in this step):** loopback-only binding is a development
> safety measure, **not** a production boundary; there is no authentication, no CORS
> middleware, and no documentation UI (`/docs`, `/redoc`, `/openapi.json` are disabled). Any
> network exposure would require an approved auth/RBAC design in a later phase.

**Evidence that contradicts it (Tier A):**

| Path | Evidence |
|---|---|
| `src/api_login.py:490` | `@app.post(path, dependencies=[origin_guard])` — login route under `/api/v1/auth` |
| `src/api_logout.py:145` | `@app.post(path, status_code=204, dependencies=[origin_guard])` — logout route |
| `src/api_me.py:105` | `@app.get(path, response_model=MeResponse)` — current-user route |
| `src/api_user.py:261,312,354,392` | Four Admin-guarded user-administration routes (`GET/POST /users`, `PATCH /users/{id}/role`, `POST /users/{id}/deactivate`) |
| `src/api.py:1109` | `dependencies=[guard(Permission.EMPLOYEES_READ)]` on the employee collection |
| `src/api.py:1258` | `dependencies=[guard(Permission.ATTENDANCE_READ)]` on the attendance read |
| `migrations/V002__security.sql` | `app_user` and `user_session` tables |
| `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` | Phase 5 accepted 2026-11-20; Phase 6 runtime validation exercised login, `/auth/me`, logout |

**Why Critical:** the statement is in the repository's entry-point document, it is
security-relevant in direction (it tells a reader the API needs no protection and that
auth/RBAC is future work), and it is not merely stale phrasing — the sentence remains
partially true (no CORS middleware exists: `src/api.py` registers only
`RequestIDMiddleware` at `:994`, and a `grep` for `CORSMiddleware` finds nothing), which
makes the whole paragraph look maintained and trustworthy.

**Recommended fix:** rewrite the section as an accurate API reference (see §12, P8.4.2).

---

### DOC-02 — **High** — Project status documents stop before Phase 8

**Affected files:** `README.md` (lines 12–46), `DEVELOPMENT_STATUS.md` (line 6 and the
milestone table), `CHANGELOG.md`, `PROJECT_PLAN.md`

**Evidence:**

- `README.md:12-46` — status paragraph describes "Phase 6 … COMPLETE, ACCEPTED WITH FINDINGS
  (2026-11-27)" and "Phase 7 … IN PROGRESS", ending at "P7.4.5 bounded findings remediation
  [is] complete". There is no mention of Phase 8 or of P8.1/P8.2/P8.3.
- `DEVELOPMENT_STATUS.md:6` — heading reads "Current project milestone status (reconciled
  **2026-11-27**)" and the position line reads "**CURRENT POSITION: POST-PHASE-6 —
  PRE-PHASE-7**".
- `git grep -n 'P8\.1\|P8\.2\|P8\.3\|Phase 8' -- DEVELOPMENT_STATUS.md CHANGELOG.md
  PROJECT_PLAN.md` returns **zero matches**.

**Consequence:** three of the four documents listed in README's own "Project memory" table
(`README.md:584-591`) fail to mention that three Phase 8 checkpoints were executed and
owner-accepted on 2026-12-02. Only `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` carries that fact.

---

### DOC-03 — **High** — The documented API surface is 8 routes; the implementation is 15

**Affected file:** `README.md` (lines 104–112, 168–180)

**Documented inventory:** `GET /health`, `POST/GET /employees`, `GET/PATCH
/employees/{employee_id}`, `POST /employees/{employee_id}/deactivate`, `GET /attendance`,
`POST /attendance/{employee_id}/checkout` — eight endpoints, described as "all eight approved
endpoints".

**Implemented inventory (Tier A):**

| Group | Routes | Source |
|---|---|---|
| Health | `GET /api/v1/health` | `src/api.py:1001` |
| Employees | `POST`, `GET /employees`; `GET`, `PATCH /employees/{id}`; `POST /employees/{id}/deactivate` | `src/api.py:1048,1107,1145,1164,1213` |
| Attendance | `GET /attendance`; `POST /attendance/{id}/checkout` | `src/api.py:1256,1284` |
| Authentication | `POST /auth/login`, `POST /auth/logout`, `GET /auth/me` | `src/api_login.py:490`, `src/api_logout.py:145`, `src/api_me.py:105` |
| User administration | `GET`, `POST /users`; `PATCH /users/{id}/role`; `POST /users/{id}/deactivate` | `src/api_user.py:261,312,354,392` |

`CHANGELOG.md` itself records the growth ("route inventory 11 → 15"), so the repository holds
both numbers.

**Consequence:** a reader has no documented contract for session-cookie authentication
(`va_session`, `Path=/api/v1`), for `401`/`403` behaviour, or for user administration. The
error-envelope code list at `README.md:168-180` likewise omits the authentication, RBAC, audit
and session codes that `src/api_*.py` emits.

---

### DOC-04 — **High** — `frontend/README.md` documents a pre-Phase-5 dashboard

**Affected file:** `frontend/README.md`

**Contradictions (Tier A evidence in brackets):**

| Documented | Implemented |
|---|---|
| "**No authentication or RBAC (Phase 5); the backend stays loopback-only.**" | `frontend/src/app/login/page.tsx`; `frontend/src/app/api/v1/auth/[action]/route.ts`; `frontend/src/lib/auth/{AuthProvider.tsx,useAuthorization.ts,paths.ts,messages.ts,session-events.ts}`; `frontend/src/lib/authz/permissions.ts` |
| Proxy allowlist "exactly the eight published method/path pairs" | `frontend/src/lib/server/proxy.ts:81` — "the eight backend business routes **plus the three**"; the rule table at `:98-163` contains 11 entries including `/api/v1/auth/me` and `/api/v1/auth/logout` |
| Routes table lists `/overview`, `/employees`, `/attendance`, `/system-status`, the proxy, and `not-found` | Also `/login` and `/api/v1/auth/[action]` |
| No role model described | Role-aware navigation and action gating, per `docs/P5_8_ROLE_AWARE_UI_SECURITY.md` |

**Consequence:** the only document that explains how to run and understand the dashboard
describes a system three phases old. A reader following it would not know a login exists, would
not know the cookie must be forwarded, and would not know that the BFF lives at
`/api/v1/backend/...` specifically because the cookie path is `/api/v1`.

---

### DOC-05 — **Medium** — `frontend/README.md` contradicts itself on test counts

**Affected file:** `frontend/README.md`

**Three mutually inconsistent statements in one document:**

1. Header: "every automated frontend check passes (**457 tests**, lint, typecheck, build …)".
2. Tests section: "**439 tests in 29 suites** (P4.4: 184; P4.5: 249; P4.6.4: 398)."
3. Verification table: "`npm run test` | exit 0 — **457 passed / 457**, 31 suites, ~71 s".

**Independent counts (Tier A/D):** 42 frontend test files exist under `frontend/tests/`. The
accepted P8.2 record measures **111 passed tests in 4 files**.

**Consequence:** no reader can determine the current frontend test count. Four different
numbers appear across three documents, none carries a date that resolves the conflict, and the
document's headline claim ("457 tests") is unsupported by any accepted evidence.

---

### DOC-06 — **Medium** — `requirements.txt` describes dependencies it does not contain

**Affected file:** `requirements.txt` (header, lines 1–18)

**Quoted claim:**

> Step 01 (Phase 1): foundation packages only.
> Heavy CV packages are added by the steps that use them:
>   - Step 05 (Face detection):        mediapipe
>   - Step 08 (Face embeddings):       insightface + onnxruntime

**Actual content:** `numpy`, `opencv-python`, `python-dotenv`, `pytest`, `fastapi`, `uvicorn`,
`psycopg[binary]`, `argon2-cffi`. Neither `mediapipe`, `insightface` nor `onnxruntime` is
present.

**Evidence for why they are absent (Tier A/C):** `ARCHITECTURE.md` D11 records the deliberate
decision to use SFace via `cv2.FaceRecognizerSF` — "**no new dependency, no `onnxruntime`**" —
and D8 records that YuNet arrives through the pinned `opencv-python` wheel. `src/
face_embedding.py` and `src/face_detection.py` implement those decisions.

**Consequence:** the dependency file's explanatory text is two architecture decisions out of
date and would mislead anyone reproducing the environment or auditing the supply chain. The
**pins themselves are correct**; only the header is wrong.

---

### DOC-07 — **Medium** — Root setup never covers the dashboard, and the repository layout is incomplete

**Affected file:** `README.md` (lines 60–75 "Repository layout"; lines 77–96 "Setup")

**Evidence:**

- The layout block lists `src/`, `notebooks/`, `data/`, `models/`, `tests/`, `reports/`,
  `docs/` and omits `backend/`, `frontend/`, `migrations/`, `tools/` — four directories that
  hold the API, the dashboard, the schema and every operator CLI.
- `grep -n 'npm\|frontend' README.md` returns only lines 562 and 568, both inside the Docker
  section. There is no `npm ci`, no `npm run dev`, no `BACKEND_BASE_URL`, no
  `DASHBOARD_DATA_MODE` anywhere in the root README.
- Setup prescribes `python -m venv .venv`, `pip install -r requirements.txt`, `cp .env.example
  .env`, `pytest tests/ -v` — and nothing about the Node runtime or a two-process local
  development layout.

**Additional observation:** `backend/` contains only `Dockerfile` and
`docker-entrypoint.sh`; there is no Python source under it. That is correct by design (the
build context is the repository root) but is stated nowhere, so the directory name implies
backend source that does not exist.

---

### DOC-08 — **Medium** — No single authoritative environment-variable reference

**Affected files:** `.env.example`, `README.md` (§"Environment variables", line 579),
`docs/PHASE6_DOCKER_DEPLOYMENT.md` §7.1, `src/config.py`, `src/logging_setup.py`

**Variables actually read by the implementation (Tier A):**

```text
src/config.py:           APP_ENV, DEBUG, DATA_DIR, LOG_DIR, API_HOST, API_PORT,
                         ATTENDANCE_ALLOW_NON_LOOPBACK_BIND, ATTENDANCE_TRUSTED_ORIGINS,
                         ATTENDANCE_DATABASE_URL, ATTENDANCE_TEST_DATABASE_URL
src/logging_setup.py:    LOG_LEVEL, LOG_DIR
```

**Divergences:**

| Variable | In `.env.example`? | Documented elsewhere |
|---|---|---|
| `ATTENDANCE_TRUSTED_ORIGINS` | Commented out only | PHASE6 §7.1 (recommended) |
| `ATTENDANCE_ALLOW_NON_LOOPBACK_BIND` | Commented out only | PHASE6 §7.1 and §2.1 |
| `ATTENDANCE_TIER2_OPT_IN` | Comment block, not a set key | PHASE6 §7.1 |
| `ATTENDANCE_TIER2_CLEANUP_DATABASE_URL` | **Absent** (`grep -c` = 0) | PHASE6 §7.1 only |

`README.md:579-582` itself defers entirely: "Copy `.env.example` to `.env` and adjust as
needed … only keys actually consumed by the implemented code are listed there." That promise is
broken for `ATTENDANCE_TIER2_CLEANUP_DATABASE_URL`.

**Consequence:** configuring an instance requires cross-reading three documents, and one
supported variable is discoverable only inside a phase report.

---

### DOC-09 — **Medium** — Audit operation is undocumented from the operator's side

**Affected files:** `README.md`, `tools/audit_rotate.py`, `tools/audit_verify.py`,
`docs/AUDIT_JOURNAL_DESIGN.md` §9 and §11

**Evidence:**

- `tools/audit_rotate.py` exposes seven `add_argument` calls (seal/verify/history-style
  actions); `tools/audit_verify.py` exposes one. Neither tool appears in `README.md`.
- The root README documents 9 of the 15 Python tools on disk: it covers
  `attendance_report.py`, `delete_enrollment.py`, `download_yunet_model.py`,
  `enroll_employee.py`, `export_employee_metadata.py`, `import_employee_metadata.py`,
  `run_api.py`, `run_integration_demo.py`, `run_migrations.py`. It omits `audit_rotate.py`,
  `audit_verify.py`, `benchmark_cv_pipeline.py`, `negative_schema_scenarios.py`,
  `provision_negative_schema_cases.py`, `verify_schema_s8.py`.
- Rotation exists only as design prose in `docs/AUDIT_JOURNAL_DESIGN.md` §9, written for a
  designer, not as a procedure an operator can follow on a host.

**Why this matters specifically:** this is exactly the surface where **F-P83-01** manifests. The
documented procedure silently requires `<audit>/archive/` to pre-exist; no runbook states that
prerequisite, and the tool's failure is a sanitized generic `UNAVAILABLE`.

---

### DOC-10 — **Medium** — No backup and restore runbook

**Affected files:** `docs/PHASE6_DOCKER_DEPLOYMENT.md` §10, `docs/P8_3…` §10–§11
(and the absence of any `docs/OPERATIONS_RUNBOOK.md`)

**Evidence:**

- PHASE6 §10 is titled "Attendance and audit data backup **considerations**" and enumerates
  what to back up per data tree; it is not a procedure.
- P8.3 §10–§11 record what was done in a synthetic installation and state explicitly: "No claim
  is made about backup consistency under live writes, about atomic snapshots, or about
  production or distributed storage."
- The closest thing to operational guidance is `README.md` §"Journal compatibility and
  upgrade/rollback practice", which covers only the attendance journal, and which says of
  itself "not automated; nothing here is executed by the project".

**Missing entirely:** a documented sequence covering application stop, the five persistent data
locations (`data/attendance/`, `data/audit/` including `archive/`, `data/embeddings/`,
`models/`, the PostgreSQL database), a database dump command, verification of a backup against
the audit manifest chain and journal integrity, restore ordering, and post-restore validation.

---

### DOC-11 — **Medium** — V002 application is documented only inside a plan document

**Affected files:** `docs/PHASE5_IMPLEMENTATION_PLAN.md` §10.1, `docs/PHASE6_DOCKER_DEPLOYMENT.md`
§9.3 and §9.5, `DB_DESIGN.md` §12, `README.md`

**Evidence:** `PHASE6` §9.3 and §9.5 defer to `PHASE5_IMPLEMENTATION_PLAN.md` §10.1 for the
"runbook" covering privileged application of `migrations/V002__security.sql` and the subsequent
grants to the runtime role. Nothing in `README.md` or `DB_DESIGN.md` links a reader to it.

**Why this is material:** this step is mandatory for a working deployment. The ledger records
that the runtime role `attendance_tier2_runtime` currently lacks `CREATE`, which is precisely
what left the P5.6 real-PostgreSQL concurrency suite **BLOCKED**. An operator following the
README would apply V001, start the API, and encounter a schema failure with no documented
remedy path.

---

### DOC-12 — **Medium** — The architecture decision log lags three phases

**Affected file:** `ARCHITECTURE.md`

**Evidence:** the decision sequence ends at **D34 — "User administration and first-Admin
provisioning (Phase 5 — P5.6 implemented, awaiting review)"**. The file's own preamble states it
"records decisions as they are made".

Decisions present in code and other documents but absent from the log:

| Decision | Implemented at | Documented only in |
|---|---|---|
| Container topology, network isolation, non-loopback opt-in | `docker-compose.yml`, `src/config.py:1074` | `docs/PHASE6…` §2.1, §14 |
| Startup retry and backoff contract | `src/startup_retry.py` | `docs/PHASE6…` §4.4 |
| Physical schema compatibility verification (G8) | `src/physical_schema.py`, `src/schema_contract.py` | `DB_DESIGN.md` §3.9 |
| Liveness stage architecture and calibration policy | `src/liveness.py`, `src/eligibility.py` | `docs/PHASE7_2_…`, `docs/PHASE7_4_…` |
| All Phase 8 validation decisions | — | P8.1–P8.3 reports (none is a decision record) |

---

### DOC-13 — **Medium** — No licence, contribution guidance or security policy

**Affected files:** absent — `LICENSE`, `CONTRIBUTING.md`, `SECURITY.md`

**Evidence:** directory listing at the repository root contains `.dockerignore`, `.env.example`,
`.gitignore`, seven Markdown files, `docker-compose.yml`, `pytest.ini`, `requirements.txt` and
the source directories. No licence, contribution or security-policy file exists at any level.

**Consequence for this checkpoint:** P8.4 is "Documentation and Release Preparation". A project
cannot be released, distributed or contributed to without a licence, and a system processing
biometric data should publish a route for reporting vulnerabilities. The absence of a licence
is a release blocker rather than a documentation nicety.

---

### DOC-14 — **Low** — README's test-status statement contradicts the accepted ledger

**Affected file:** `README.md` (lines 28–31)

**Quoted claim:** "… and one known environment-coupled test failure (see
[DEVELOPMENT_STATUS.md](../DEVELOPMENT_STATUS.md) for the current full-suite count and
the failure's disposition)."

**Evidence:** this reproduces Phase 6 finding **F3** (one failing test at HEAD `d88658b`, 4,141
passed / 1 failed / 43 skipped). The accepted P8.2 record supersedes it with **2,574 tests —
2,569 passed, 5 skipped, 0 failures, 0 errors**, plus **111** frontend tests passing. The root
README therefore points a reader at the most pessimistic superseded measurement.

The distinction matters: the sentence is not false about a past run, but it is presented as
current status and its link target (`DEVELOPMENT_STATUS.md`) is itself frozen at 2026-11-27.

---

### DOC-15 — **Low** — Accepted Phase 8 evidence is not linked from any status document

**Affected files:** `README.md`, `DEVELOPMENT_STATUS.md`, `docs/P8_1…`, `docs/P8_2…`,
`docs/P8_3…`

**Evidence:** `README.md` links exactly four documents: `P6_DEPLOYMENT_ACCEPTANCE_EVIDENCE.md`,
`PHASE6_DOCKER_DEPLOYMENT.md`, `PHASE_OWNER_ACCEPTANCE_LEDGER.md`, `YUNET_MODEL.md`. A
reference-graph check shows `docs/P8_3_CLEAN_DEPLOYMENT_AND_RECOVERY_REPORT.md` is referenced
by exactly one other document — the ledger.

**Consequence:** the three most recent accepted evidence packs are undiscoverable from the
repository entry point.

---

### DOC-16 — **Low** — `docs/` has no index and mixes four document classes

**Affected files:** `docs/` (52 files), absent `docs/README.md`

**Evidence:** the directory contains design records, accepted evidence, superseded plans and
decision records in one flat namespace, with no index. Six documents are referenced by **no**
other document in the repository (reference-graph count 0):

```text
docs/P7_6_HO1_TARGETED_OPTIMIZATION_VERIFICATION_REPORT.md
docs/PHASE7_4_12_ELIGIBILITY_SOURCE_AUDIT_TIMEOUT_SAFETY_REPORT.md
docs/PHASE7_4_13_ELIGIBILITY_FAILURE_RECOVERY_BOUNDED_EXECUTION_REMEDIATION_REPORT.md
docs/PHASE7_4_14R_POSTGRES_LIFECYCLE_REVALIDATION_REPORT.md
docs/PHASE7_7_FINAL_REGRESSION_REPORT.md
docs/S7_MILESTONE_E_READINESS.md
```

**Consequence:** a reader cannot distinguish current evidence from superseded planning, which is
a direct problem for the P8.4 handover objective.

---

### DOC-17 — **Low** — `DB_DESIGN.md` title no longer matches its content

**Affected file:** `DB_DESIGN.md` (line 1)

**Evidence:** the title is "Phase 3 employee-metadata database design (Step 1.5a)", while the
file now also carries §12 "Phase 5 P5.2 — identity schema (V002, implemented offline)" with the
`app_user` (§12.1) and `user_session` (§12.2) contracts. Its contents are consistent and
accurate; only the scope label is stale, which matters for a reader deciding whether the
document covers the authentication schema.

---

### DOC-18 — **Informational** — Release-surface hygiene

**Affected files:** `p6_pytest.log`, `p6_pytest_dots_final.log`, `p6_pytest_final.log`,
`p6_pytest_full.log`, `p6_pytest_full_final.log`, `p6_pytest_nodot_final.log`,
`p6_vitest.log`

**Evidence:** all seven files are **untracked** (`git ls-files 'p6_*.log'` count 0) and
correctly ignored by the `*.log` rule at `.gitignore:46` (`git check-ignore -v` confirms
`.gitignore:46:*.log`). They are harmless to Git state but sit in the working tree that a
`git archive`-style release or a folder-level packaging step would include.

**Note:** this is a packaging observation, not a Git-hygiene defect. No deletion is recommended
by this report and none was performed.

---

## 7. Missing and outdated documentation

### 7.1 Missing entirely

| Missing artifact | Needed for | Related finding |
|---|---|---|
| `docs/OPERATIONS_RUNBOOK.md` | First install, rotation, backup, restore, upgrade/rollback in one place | DOC-09, DOC-10, DOC-11 |
| `docs/README.md` (docs index) | Classifying 52 files as evidence / design / superseded / operational | DOC-16 |
| `docs/API.md` or an accurate API section | 15 routes, auth model, permission matrix, error codes | DOC-01, DOC-03 |
| `LICENSE` | Any distribution or external contribution | DOC-13 |
| `CONTRIBUTING.md` | Contribution workflow; the repo's own "Git policy" exists only as a README paragraph | DOC-13 |
| `SECURITY.md` | Vulnerability disclosure for a biometric system | DOC-13 |
| `docs/TROUBLESHOOTING.md` | Startup refusals, exit codes, restricted audit mode, journal corruption | DOC-09, DOC-10 |
| Root-level frontend setup instructions | Local two-process development | DOC-07 |
| Consolidated environment-variable reference | Configuration | DOC-08 |
| Consolidated known-limitations register | Release disclosure | §11 of this report |
| Node runtime prerequisite in root README | Setup | DOC-07 |

### 7.2 Present but outdated

| Document | Outdated element | Finding |
|---|---|---|
| `README.md` | Status paragraph (Phase 6/7 only); "no authentication"; 8-route API inventory; error-code list; test-status sentence; repository layout; setup coverage | DOC-01, DOC-02, DOC-03, DOC-07, DOC-14 |
| `frontend/README.md` | Status header (P4.7); "No authentication or RBAC"; 8-pair allowlist; routes table; three conflicting test counts; module table without `lib/auth`/`lib/authz` | DOC-04, DOC-05 |
| `requirements.txt` | Explanatory header naming mediapipe/insightface/onnxruntime | DOC-06 |
| `DEVELOPMENT_STATUS.md` | Milestone table frozen at 2026-11-27; "POST-PHASE-6 — PRE-PHASE-7" | DOC-02 |
| `CHANGELOG.md` | Terminates at Phase 5 P5.6; no Phase 6, 7 or 8 entry | DOC-02 |
| `PROJECT_PLAN.md` | Effectively Phase 1 scope; no representation of Phases 2–8 outcomes | DOC-02 |
| `ARCHITECTURE.md` | Decision log ends at D34 (Phase 5 P5.6) | DOC-12 |
| `DB_DESIGN.md` | Title scoped to Phase 3 only | DOC-17 |
| `.env.example` | Missing `ATTENDANCE_TIER2_CLEANUP_DATABASE_URL`; supported variables present only as comments | DOC-08 |

### 7.3 Documentation that is accurate and should be preserved as-is

Recorded so that P8.4.2–P8.4.7 do not rewrite what already works:

- `README.md` §"Attendance event storage", §"Inspecting the journal", §"Durable live/smoke
  runs", §"Journal compatibility and upgrade/rollback practice" — detailed and consistent with
  `src/attendance_store.py` / `src/attendance_persistence.py`.
- `README.md` §"Applying schema migrations (Phase 3)" including the exit-code table.
- `README.md` §"Face-detection model", §"Operator enrollment", §"Deleting an enrollment" —
  accurate operator guidance with consent and irreversibility stated.
- `docs/PHASE6_DOCKER_DEPLOYMENT.md` §2.1, §7, §8, §9, §10, §11, §17 — the strongest
  operational content in the repository.
- `docs/AUDIT_JOURNAL_DESIGN.md` §1–§19 — accurate design record.
- `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` — accurate, complete, correctly reflects that P8.4
  and P8.5 are NOT STARTED.

---

## 8. Conflicting and duplicated instructions

### 8.1 Direct contradictions

| # | Conflict | Party A | Party B |
|---|---|---|---|
| C1 | Is the API authenticated? | `README.md:181` — "there is no authentication" | `src/api_login.py`, `src/api_logout.py`, `src/api_me.py`, `src/api_user.py`, `src/api.py:1109,1258`, `migrations/V002__security.sql` |
| C2 | Does the dashboard have auth/RBAC? | `frontend/README.md` "Known limitations" — "No authentication or RBAC (Phase 5)" | `frontend/src/app/login/page.tsx`, `frontend/src/lib/auth/**`, `frontend/src/lib/authz/permissions.ts` |
| C3 | How many proxy routes exist? | `frontend/README.md` — "exactly the eight published method/path pairs" | `frontend/src/lib/server/proxy.ts:81` — "the eight backend business routes plus the three" with 11 rules at `:98-163` |
| C4 | Is the test suite green? | `README.md:28-31` — "one known environment-coupled test failure" | Ledger P8.2 — 2,574 tests, **0 failures** |
| C5 | How many frontend tests? | `frontend/README.md` — 457 / 439 / 457 in one file; ledger — 111 | On-disk test files — 42 |
| C6 | Which CV dependencies are required? | `requirements.txt` header — mediapipe, insightface, onnxruntime | `requirements.txt` content and `ARCHITECTURE.md` D11 — none of them; SFace via opencv |

### 8.2 Duplicated content with drift risk

| Topic | Appears in | Risk |
|---|---|---|
| API route inventory | `README.md:104-112`; `frontend/README.md` proxy table; `src/api_*.py` | Three copies, two stale |
| Environment variables | `.env.example`; `README.md:579`; `PHASE6` §7.1; `DB_DESIGN.md` §5.2 | Four copies, one variable missing from the template |
| Attendance journal semantics | `README.md`; `ARCHITECTURE.md` D18/D20/D22/D23; `DEVELOPMENT_STATUS.md` Steps 21–26 | Consistent today; high drift risk because the README is authoritative-looking and the D-entries are not linked from it |
| Audit design | `docs/AUDIT_JOURNAL_DESIGN.md`; `ARCHITECTURE.md` D27–D33; `DEVELOPMENT_STATUS.md` Steps 63–73 | Three copies of the same contracts |
| Backup guidance | `PHASE6` §10; `P8_3` §10–§11; `README.md` rollback practice | Three partial treatments, no authoritative version |
| Phase status | `README.md` header; `DEVELOPMENT_STATUS.md`; `CHANGELOG.md`; ledger | Four sources; three stale, one current |

### 8.3 Numbering and naming inconsistencies

- `ARCHITECTURE.md` decision order is not sequential: D4 appears after D19, and D18 after D4
  (`ARCHITECTURE.md:580` and `:589`). Cosmetic, but it undermines the claim that the log is a
  chronological record.
- `DB_DESIGN.md` title scopes the file to Phase 3 while it carries Phase 5 content (DOC-17).
- `backend/` implies backend source; it holds only container files (DOC-07).

---

## 9. Security-sensitive documentation risks

### 9.1 Risks found

| # | Risk | Severity | Evidence |
|---|---|---|---|
| S1 | The entry-point document states the API has no authentication, potentially causing a reviewer or operator to treat the API as unauthenticated | **Critical** | DOC-01 |
| S2 | The permission matrix (Admin / HR Manager / Operator / Auditor) is nowhere in user-facing documentation, so an operator cannot know which role is required for which action | **High** | DOC-03, DOC-08; `src/authz.py` |
| S3 | The trusted-origin (CSRF) requirement is documented only as a commented-out template line and a PHASE6 §7.1 row; an operator who omits `ATTENDANCE_TRUSTED_ORIGINS` gets a fail-closed instance whose *cause* is documented only in a phase report | **Medium** | DOC-08; `.env.example` (commented `ATTENDANCE_TRUSTED_ORIGINS`); `src/config.py:1174` |
| S4 | The audit-rotation prerequisite (archive directory) is undocumented, and F-P83-01's failure mode is a sanitized generic `UNAVAILABLE` that gives the operator no actionable signal | **Medium** | DOC-09; F-P83-01 |
| S5 | `.env` discovery walks up from the module directory unless `PYTHON_DOTENV_DISABLED=1`; an unrelated parent `.env` could supply configuration. Recorded only inside the P8.3 report | **Low** | F-P83-05 (P8.3 §13) |
| S6 | The process-local nature of login rate limiting is disclosed only inside the P8.3 inherited-limitations list; a reader of the README would not learn that the throttle does not scale across processes | **Low** | F-P82 / P8.3 §14 |
| S7 | Release hygiene: seven ignored `p6_*.log` files sit in the working tree that a packaging step would include | **Informational** | DOC-18 |

### 9.2 Security documentation verified as accurate (no action required)

These were checked specifically because a documentation defect here would be dangerous:

- `.env.example` contains **placeholders only** (`CHANGE_ME`) and states repeatedly that real
  credentials must never be committed. No real credential, DSN, password or token was observed.
- `README.md`'s sanitization claims (no raw exceptions, tracebacks, DSNs, credentials or
  internal filesystem paths in responses) are consistent with the error-envelope description and
  with `docs/PHASE6…` §7.1's statement that there is **no cookie-signing secret** ("Do not
  invent `SESSION_SECRET`; nothing reads it").
- `frontend/README.md`'s "Safety" section — no credential, DSN, token or secret in the app, and
  no secret sent to the browser — remains accurate for secret handling even though the
  document's auth and RBAC claims are stale (C2).
- Biometric-data statements (biometric data never enters Git; nothing biometric is logged,
  echoed or uploaded) are consistent across `ARCHITECTURE.md` D3/D10/D11/D12 and
  `.gitignore:31-42`.

### 9.3 Note on this report

This report contains no secret, credential, DSN value, password, token, personal datum or
biometric information. Placeholder strings quoted from `.env.example` (`CHANGE_ME`) are
non-secret template literals. No `.env` file was read.

---

## 10. P8.3 carry-forward findings

Both findings remain **OPEN**, exactly as recorded. This audit does not close, downgrade,
reinterpret or re-test either of them.

### F-P83-01 — Audit rotation needs an `archive/` directory that nothing creates

- **Severity:** Medium
- **Category:** Product / Deployment
- **Status:** **OPEN**
- **Recorded in:** `docs/P8_3_CLEAN_DEPLOYMENT_AND_RECOVERY_REPORT.md` §13 (and §9, §18);
  `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` (P8.3 entry)
- **Description:** on a fresh audit installation the first `tools.audit_rotate` run fails with
  `Category: UNAVAILABLE` because the archive destination directory does not exist. The writer
  creates only the journal's parent directory; rotation performs `os.replace` into
  `<audit>/archive/` without creating it; the manifest store and CLI do not create it either.
- **Reproduction as recorded:** create an installation with `AuditJournalWriter`, append
  records, run `python -m tools.audit_rotate --journal <audit>/audit.jsonl` → exit 2,
  `UNAVAILABLE`; then `mkdir <audit>/archive` and rerun → `SEALED`.
- **Impact as recorded:** audit segments cannot be sealed on a fresh deployment by the
  documented procedure; an operator may leave the journal unrotated. No data was lost or
  corrupted in the observed failure (journal unchanged, no manifest written).
- **Documentation consequence for P8.4:** until the defect is fixed, any P8.4 document that
  describes rotation **must** state the archive-directory prerequisite explicitly and must not
  present rotation as working on a fresh install.

### F-P83-02 — No disposable PostgreSQL, so backend serving is untested

- **Severity:** Low
- **Category:** Environment / Evidence
- **Status:** **OPEN**
- **Recorded in:** `docs/P8_3_CLEAN_DEPLOYMENT_AND_RECOVERY_REPORT.md` §13, §15, §18;
  `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` (P8.3 entry)
- **Description:** the G2/G8 startup gate requires a PostgreSQL database with a matching
  migration ledger. The Docker daemon was not running and the local 5432 instance is
  owner-owned and not disposable, so full serving startup, the health endpoint, protected `401`
  behaviour and serving-process shutdown were not executed.
- **Impact as recorded:** no evidence in P8.3 for the positive startup path or live HTTP
  behaviour; refusal paths are fully evidenced.
- **Documentation consequence for P8.4:** no P8.4 document may present the PostgreSQL-backed
  serving startup path, the health endpoint over HTTP, or the end-to-end authenticated dashboard
  flow as verified.

### F-P82-03 — transitive `cv2` import

- **Severity:** Informational
- **Status:** **OPEN**
- **Recorded in:** `docs/P8_2_SECURITY_AND_RELIABILITY_ACCEPTANCE_REPORT.md`; carried forward in
  P8.3 §14
- **Note:** retained unchanged; not re-examined by this documentation audit.

### P8.3 findings not carried as open

- **F-P83-03** (slow dependency installation) — Informational, OPEN.
- **F-P83-04** (CRLF materialisation of `package-lock.json`) — **CLOSED** (verified benign).
- **F-P83-05** (`.env` discovery walks up from the module directory) — Informational, OPEN.

No finding was closed by this audit, and F-P83-04's existing CLOSED status is preserved as
recorded in P8.3 — it is not a closure made here.

---

## 11. Inherited limitations and unverified capabilities

These must be disclosed in the P8.4 documentation set and must not be described as verified,
resolved or production-ready. Statuses are as recorded in the accepted reports; nothing here
was re-tested.

### 11.1 Phase 6 accepted findings (F1–F7)

Recorded in `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` (Phase 6 entry, 2026-11-27) and preserved
verbatim in status:

| ID | Finding | Recorded status |
|---|---|---|
| **F1** | Residual sessions: one live (`ee1a3532…`, absolute expiry `2026-11-28 02:44:54Z`) and one expired-but-unrevoked (`b8ee3b04…`); credentials unrecoverable, direct session manipulation not authorized | **OPEN / unresolved** |
| **F2** | Logout replay not verified: logout returned `HTTP 204` and revocation was confirmed from `revoked_at` and the `auth.logout` audit record, but the probe's teardown expected a JSON body on `204` and stopped before issuing the replay request | **UNVERIFIED** |
| **F3** | One failing automated test at HEAD `d88658b`: 4,141 passed / 1 failed / 43 skipped. `tests/test_provision_negative_schema_cases.py::test_cli_refuses_a_wrong_target_before_connecting` refused the target as `target_forbidden_database` instead of the expected `target_database_mismatch`; the guard still failed closed with the asserted exit code | **SUPERSEDED BY P8.2 RESULT, retained as recorded** — later P8.2 execution reported 0 failures |
| **F4** | Attendance lifecycle **UNTESTED**: attendance read verified but returned an empty dataset; check-in/checkout lifecycle untested because no check-in API route exists; fabricating events was prohibited | **UNTESTED** |
| **F5** | Biometric recognition **UNVERIFIED**: no end-to-end biometric validation; embedding and model storage were empty during deployment validation | **UNVERIFIED** |
| **F6** | Non-Admin runtime RBAC **UNTESTED**: only the Admin role exercised at runtime; HR Manager, Operator and Auditor behaviour unverified because those identities do not exist | **UNTESTED** |
| **F7** | Authenticated forged-`Origin` not re-tested in the final lifecycle checkpoint; prior evidence recorded, not a fresh test | **PRIOR EVIDENCE ONLY** |

### 11.2 Inherited technical limitations (P8.3 §14, carried from P7, P8.1, P8.2)

- PostgreSQL cancellation and worker-availability behaviour; Tier-2 PostgreSQL verification not
  executed (requires opt-in, DSNs and an owner-provisioned marker/ledger).
- Corrupt-record availability limitation: a corrupt journal fails closed and the affected data
  stays unavailable until operator action.
- **Liveness calibration remains INCONCLUSIVE**, and the liveness configuration is **not
  operationally wired**. No camera or live inference was used in P8.x. The liveness stage
  remains uncalibrated, disabled by default, and unverified on real faces.
- Cross-session performance variance; end-to-end latency **INCONCLUSIVE**; camera and p99
  performance were not measured.
- Login rate limiting is **process-local**.
- Deployment-level CORS/TLS/reverse-proxy behaviour was **not tested**; the P8.2 CORS probe was
  **in-process only**.
- Audit verification has anchor-only coverage for offsite retention; there is **no repair mode**
  and no distributed or network-filesystem guarantee.
- The single-instance startup guard is **Windows-specific** for the exercised path; the POSIX
  path exists but was not executed.
- File locking is **advisory and non-blocking**: no cross-process exactly-once append guarantee
  and no duplicate-`event_id` deduplication in the attendance store.
- `tests/test_api_guard.py` real-Uvicorn behaviour was excluded in P8.2 and not re-run in P8.3.
- **F-P82-03** (transitive `cv2` import) remains **OPEN**.

### 11.3 P8.3 explicit NOT TESTED areas (P8.3 §15)

| Area | Status |
|---|---|
| Full backend serving startup (uvicorn), health endpoint, protected 401, controlled server shutdown | **NOT TESTED** — no disposable PostgreSQL (F-P83-02) |
| Positive G2/G8 schema verification and migrations against a real database | **NOT TESTED** |
| BFF proxy and authenticated frontend flows | **NOT TESTED** — backend not serving |
| CORS/TLS/reverse proxy at a real deployment boundary | **NOT TESTED** |
| Camera, face detection/embedding/recognition, liveness/spoofing | **NOT TESTED / EXCLUDED** |
| Real employee, biometric, attendance or `data/` content | **NOT ACCESSED** |
| Tier-2 PostgreSQL suites | **NOT TESTED** |
| Backup under live writes, atomic snapshots, offsite/remote backup | **NOT TESTED** |
| POSIX file-locking and guard path | **NOT TESTED** — Windows host |
| Production readiness / production recovery readiness | **NOT CLAIMED** |

### 11.4 Documentation-relevant reading of §11

The current documentation corpus describes the system accurately in its older layers and
inaccurately in its newest ones, which inverts the usual risk: a reader who reads only the
README learns the least complete, least secure and least current description of the product.
That is the core problem P8.4 exists to fix.

Explicit non-claims, restated for the record: this report does **not** claim the application is
production-ready, does **not** claim liveness calibration is complete, does **not** claim
PostgreSQL-backed serving startup has been validated, and does **not** claim any previously
untested capability now works.

---

## 12. Prioritized P8.4.2–P8.4.8 execution plan

Ordered so that each step unblocks the next. Finding identifiers map back to §6.

### P8.4.2 — Correct the security-critical falsehoods (highest priority)

**Goal:** no primary document states a security posture the code contradicts.

Work:

1. Rewrite `README.md` §"Phase 3 development API (loopback-only)" into an accurate API
   reference: 15 routes grouped by area, session-cookie authentication, `401`/`403` semantics,
   the permission matrix (Admin / HR Manager / Operator / Auditor), and a corrected
   security-limitation list that keeps the true statements (loopback default, explicit
   default-off non-loopback opt-in, no CORS middleware, no docs UI) and removes the false one.
2. Add the missing error codes for auth, RBAC, session and audit to the envelope list.
3. Rewrite `frontend/README.md` for the post-Phase-5 dashboard: `/login`,
   `/api/v1/auth/[action]`, the 11-rule BFF allowlist, cookie forwarding, `Origin` forwarding on
   the four cookie-authenticated mutations, `AuthProvider` / `useAuthorization`, and
   role-aware navigation.
4. Replace every test count in `frontend/README.md` with a single dated measurement and remove
   the conflicting figures.

**Closes:** DOC-01, DOC-03, DOC-04, DOC-05.

### P8.4.3 — Re-baseline the status documents

Work:

1. `README.md` header: record Phase 7 outcome and P8.1–P8.3 acceptance (PASS WITH FINDINGS) with
   the two OPEN P8.3 findings named.
2. `DEVELOPMENT_STATUS.md`: new "Current project milestone status" block reconciled to
   2026-12-02, adding a Phase 7 completion row and a Phase 8 row reflecting P8.1–P8.3 with
   F-P83-01/F-P83-02 OPEN and P8.4–P8.5 NOT STARTED. Preserve the earlier reconciled block as
   history, consistent with the ledger's "new entries are added, never reconciled away" rule.
3. `CHANGELOG.md`: Phase 6, 7 and 8 entries, or an explicit pointer stating that Phases 6–8 are
   recorded in their evidence reports and the ledger.
4. `PROJECT_PLAN.md`: reconcile the roadmap with delivered phases.
5. Remove the stale "one known environment-coupled test failure" sentence and replace it with
   the accepted P8.2 measurement and a pointer to the ledger.

**Closes:** DOC-02, DOC-14.

### P8.4.4 — Write the operator runbook (`docs/OPERATIONS_RUNBOOK.md`)

Single document covering, in execution order:

1. First-install prerequisites, including an explicit **archive-directory** step for the audit
   tree with F-P83-01 called out as an open defect (not a documented feature).
2. V002 application with a privileged role, ledger checksum registration, and runtime-role
   grants — promoting `docs/PHASE5_IMPLEMENTATION_PLAN.md` §10.1 out of the plan document.
3. Configuration: the consolidated environment reference (coordinated with P8.4.5), including
   trusted origins and the non-loopback opt-in.
4. Backup: application stop, the five persistent locations, a PostgreSQL dump, and verification
   against the audit manifest chain and journal integrity.
5. Restore and post-restore validation, stating the P8.3 limitation that live-write backup
   consistency was never established.
6. Audit rotation and verification with the documented arguments of `tools/audit_rotate.py` and
   `tools/audit_verify.py`, including the archive prerequisite.
7. Upgrade and rollback rules, including the pre-P2-6 journal-readability risk already recorded
   in the README.

**Closes:** DOC-09, DOC-10, DOC-11.

### P8.4.5 — Consolidate configuration and known limitations

Work:

1. Make `.env.example` the authoritative environment reference: add
   `ATTENDANCE_TIER2_CLEANUP_DATABASE_URL`; promote the supported-but-commented variables into
   documented entries with defaults and fail-closed behaviour; keep placeholders only.
2. Fix the `requirements.txt` header to describe the actual stack (YuNet and SFace through
   `opencv-python`; no mediapipe, insightface or onnxruntime) and the actual phase history.
3. Expand root Setup to cover both runtimes (`pip install -r requirements.txt`, `npm ci`,
   `npm run dev`, `BACKEND_BASE_URL`, `DASHBOARD_DATA_MODE`), the Node version requirement, and
   the two-process local layout; complete the repository-layout block with `backend/`,
   `frontend/`, `migrations/`, `tools/` and the clarification that `backend/` holds only
   container files.
4. Add one consolidated "Known limitations and unverified capabilities" section carrying §10 and
   §11 of this report, with F-P83-01, F-P83-02 and F-P82-03 marked **OPEN**.

**Closes:** DOC-06, DOC-07, DOC-08.

### P8.4.6 — Completeness: architecture, index, release hygiene

Work:

1. Add `ARCHITECTURE.md` decision entries for the Phase 6 topology and non-loopback opt-in, the
   startup-retry/backoff contract, the G8 physical-schema verification, the Phase 7 liveness
   stage, and Phase 8 validation decisions. Renumber D4/D18 into sequence while preserving the
   existing text verbatim.
2. Add `docs/README.md`: one table classifying every document as accepted evidence, design
   record, superseded, or operational, and marking the six currently unreferenced documents.
3. Add `LICENSE` (owner's choice of licence), `CONTRIBUTING.md` (aligned with the repository's
   existing "Git policy" paragraph) and `SECURITY.md` (disclosure route appropriate to a
   biometric system).
4. Decide the disposition of the six orphaned docs and the seven `p6_*.log` files — decide only;
   no deletion is authorized by this report.

**Closes:** DOC-12, DOC-13, DOC-15, DOC-16, DOC-17, DOC-18.

### P8.4.7 — Verification pass

Work:

1. Re-read every edited document against the source paths cited in this report.
2. Confirm no document claims: a validated PostgreSQL-backed serving startup, a completed
   liveness calibration, working production deployment, or a passing full test suite in the
   absence of a current measurement.
3. Confirm every open finding still appears with its original identifier, severity and status:
   F-P83-01 (Medium, OPEN), F-P83-02 (Low, OPEN), F-P82-03 (Informational, OPEN), F1–F7.
4. Confirm the ledger is unmodified except where the owner explicitly authorized an entry.
5. Re-run the reference-graph check to confirm no document is orphaned after the index exists.

### P8.4.8 — Documentation acceptance evidence

Record what was written, what was verified against source, what was deliberately left as a
recorded limitation, and what remains unverifiable — in the same shape as the P8.3 report — for
owner review. No acceptance is claimed by that document; the owner records acceptance in the
ledger.

### 12.1 Finding-to-workstream map

| Workstream | Findings closed | Findings partially addressed |
|---|---|---|
| P8.4.2 | DOC-01, DOC-03, DOC-04, DOC-05 | — |
| P8.4.3 | DOC-02, DOC-14 | DOC-15 |
| P8.4.4 | DOC-09, DOC-10, DOC-11 | DOC-08 |
| P8.4.5 | DOC-06, DOC-07, DOC-08 | — |
| P8.4.6 | DOC-12, DOC-13, DOC-15, DOC-16, DOC-17, DOC-18 | — |
| P8.4.7 | verification only | — |
| P8.4.8 | acceptance evidence only | — |

Total: 18 of 18 findings have an owner workstream. No finding is left unassigned, and none is
closed by this report.

---

## 13. Verification statement and explicit non-claims

### 13.1 What this audit verified

- The documentation inventory in §4 is complete for tracked Markdown: `git ls-files '*.md'`
  returned 62 files, and each appears in the inventory tiers.
- Every contradiction in §8.1 is backed by a quoted documentation line and a cited source path.
- The API route count (15) was established from route registrations in `src/api.py`,
  `src/api_login.py`, `src/api_logout.py`, `src/api_me.py` and `src/api_user.py`.
- The absence of CORS middleware was established by grep across `src/` for `CORSMiddleware` /
  `add_middleware` — only `RequestIDMiddleware` is registered.
- The proxy allowlist size (11) was established by reading the rule table in
  `frontend/src/lib/server/proxy.ts`.
- The frontend test-file count (42) and backend test-file count (110) were established by
  directory listing.
- Presence/absence of `LICENSE`, `CONTRIBUTING.md`, `SECURITY.md` and `docs/README.md` was
  established by root and directory listing.
- Ignore-state claims (`p6_*.log` untracked and ignored) were established with `git ls-files`
  and `git check-ignore -v`.
- The reference-graph claims in DOC-15/DOC-16 were established with `git grep` across `*.md`.
- The Git baseline in §2 was established with `git branch`, `git log`, `git cat-file` and
  `git status`, and was re-confirmed at the end of the audit.

### 13.2 What this audit did not verify — marked UNVERIFIED

| Item | Why | Status |
|---|---|---|
| Current date of the frontend test measurements in `frontend/README.md` | No date accompanies 439 or 457 | **UNVERIFIED** |
| Which of the three `frontend/README.md` counts was ever true | No evidence document records 439 or 457 with a date | **UNVERIFIED** |
| Whether the six unreferenced docs are superseded or still authoritative | Requires owner intent, not code evidence | **UNVERIFIED — owner decision** |
| Whether `PHASE5_IMPLEMENTATION_PLAN.md` §10.1 is still a correct V002 runbook | Not exercised; no database was connected to | **UNVERIFIED** |
| Live behaviour of any documented procedure | No server, container, database or camera was run | **NOT TESTED** |
| Whether the ignored `p6_*.log` files hold unique evidence | Contents not read (logs, out of scope) | **UNVERIFIED** |
| Production readiness of any kind | Out of scope for a documentation audit | **NOT CLAIMED** |

### 13.3 Explicit non-claims

This report does **not** claim:

- that the application is production-ready, deployable, or operational;
- that liveness calibration is complete, adequate, or verified — it remains **INCONCLUSIVE**
  and the stage remains uncalibrated, disabled by default and unverified on real faces;
- that PostgreSQL-backed serving startup has been validated — it is **NOT TESTED**
  (F-P83-02);
- that the attendance check-in/checkout lifecycle has been validated — it is **UNTESTED**
  (F4);
- that biometric recognition has been validated — it is **UNVERIFIED** (F5);
- that non-Admin roles have been exercised at runtime — **UNTESTED** (F6);
- that the full test suite currently passes — no suite was run by this audit;
- that any documentation has been repaired — none was;
- that any finding has been closed — none was;
- that this report constitutes owner acceptance — it does not.

---

## 14. Files inspected

### 14.1 Read in full or substantially

```text
README.md                                          (entry point, all sections)
ARCHITECTURE.md                                    (headings; §1–§3 head; D34 tail)
DB_DESIGN.md                                       (heading map; §0–§3, §12)
DEVELOPMENT_STATUS.md                              (heading map; §"Current project milestone status")
CHANGELOG.md                                       (header; entry index)
PROJECT_PLAN.md                                    (§Development philosophy, Phase 1)
.env.example                                       (full)
requirements.txt                                   (full)
docker-compose.yml                                 (full)
pytest.ini                                         (full)
frontend/README.md                                 (full)
frontend/package.json                              (full)
frontend/next.config.ts                            (full)
docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md              (full)
docs/P8_3_CLEAN_DEPLOYMENT_AND_RECOVERY_REPORT.md  (§12–§16)
```

### 14.2 Inspected structurally or by targeted search

```text
docs/PHASE6_DOCKER_DEPLOYMENT.md        (heading map; §7.1–§7.3 read in full)
docs/AUDIT_JOURNAL_DESIGN.md            (heading map)
All 62 tracked Markdown paths           (path inventory)
src/api.py                              (route decorators, middleware registration, route docstrings)
src/api_login.py / api_logout.py / api_me.py / api_user.py / api_audit.py   (route registration)
src/config.py                           (environment reads, frozen config objects)
src/logging_setup.py                    (environment reads)
src/login_throttle.py                   (config surface)
src/authz.py                            (permission model — referenced)
frontend/src/lib/server/proxy.ts        (allowlist rule table)
frontend/src/app/**                     (page.tsx / route.ts inventory)
frontend/src/lib/auth/**, lib/authz/**  (file inventory)
tools/                                  (file inventory, 15 .py + 2 .sql)
tools/audit_rotate.py, tools/audit_verify.py   (argument surface)
migrations/                             (V001__employee.sql, V002__security.sql)
tests/                                  (file count, 110)
frontend/tests/                         (file count, 42)
.gitignore                              (ignore rules, lines 19–67)
```

### 14.3 Explicitly not read or not accessed

```text
.env                     — not read (would contain secrets)
data/**                  — not accessed (biometric/attendance content)
models/**                — not accessed
tmp/p8_3/**              — inventory only; contents not re-read
p6_*.log                 — contents not read
reports/phase1_evaluation.md — not read in this audit
```

---

## 15. Safety confirmation

| Constraint | Status |
|---|---|
| Create only `docs/P8_4_1_DOCUMENTATION_AUDIT_REPORT.md` | **Satisfied** — this file is the only file created |
| Do not modify `README.md` or any other existing document | **Satisfied** — no existing document was edited |
| Do not modify application source code or configuration | **Satisfied** |
| Do not modify the owner acceptance ledger | **Satisfied** — `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` untouched |
| Do not run database migrations or connect to databases | **Satisfied** — no connection attempted |
| Do not access biometric data or open a camera | **Satisfied** — `data/**` and `models/**` not accessed |
| Do not stage, commit or push | **Satisfied** — no Git mutation of any kind |
| Do not delete, move or rename files | **Satisfied** |
| Do not start P8.4.2 or any later task | **Satisfied** — plan only, in §12 |
| Preserve all 18 findings with original severity | **Satisfied** — §6 |
| Keep F-P83-01 OPEN, F-P83-02 OPEN, F-P82-03 OPEN | **Satisfied** — §10 |
| Preserve Phase 6 findings F1–F7 with recorded statuses | **Satisfied** — §11.1 |
| No production-readiness claim | **Satisfied** — §13.3 |
| No claim that liveness calibration is complete | **Satisfied** — §11.2, §13.3 |
| No claim that PostgreSQL-backed serving startup is validated | **Satisfied** — §10, §11.3, §13.3 |
| No secrets, credentials, personal or biometric data in this report | **Satisfied** — §9.3 |

**Git state at completion:** branch `main`, HEAD
`4af1b01475018777fd9448f74bbfdddf59cbeaa6`, one untracked file added
(`docs/P8_4_1_DOCUMENTATION_AUDIT_REPORT.md`), no staged or modified tracked files, no commit,
no push.

---

## Final status

**P8.4.1 — Documentation Inventory and Audit: COMPLETE — PASS WITH FINDINGS.**

18 documentation findings (1 Critical, 3 High, 9 Medium, 4 Low, 1 Informational) recorded
with evidence and affected paths. None repaired. P8.3 findings F-P83-01 (Medium) and F-P83-02 (Low)
remain **OPEN**; F-P82-03 remains **OPEN**; Phase 6 findings F1–F7 preserved with their recorded
statuses. P8.4.2–P8.4.8 planned but **not started**. P8.5 **not started**.

Awaiting owner review before any documentation is modified.
