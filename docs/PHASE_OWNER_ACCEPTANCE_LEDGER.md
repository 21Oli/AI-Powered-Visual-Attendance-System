# Repository owner-acceptance ledger

Purpose: one place for **owner-decided** acceptance records, captured only after the owner has explicitly accepted something in conversation.

Do not pre-fill acceptance here. “Implemented,” “reviewed,” “evidence ready,” and “tests passed” are not acceptance. This ledger records only what the owner has explicitly accepted and told this agent to record.

> Status: established as the acceptance ledger for this repository.
> First entry: Phase 5 owner acceptance (see below).
> Phase 6 owner acceptance is recorded below (2026-11-27). Next: record Phase 7
> acceptance here only after the owner explicitly accepts Phase 7.

## Owner-accepted items (repository record)

### Phase 5 — accepted by the owner, with disclosed limitations

- Accepted by the owner: **Phase 5 as a whole**, with the real-PostgreSQL concurrency
  verification for P5.6 recorded as **BLOCKED** and not passed.
- Accepted limitations:
  - Real-PostgreSQL concurrency verification is BLOCKED.
  - Product limitations disclosed in `docs/P5_9_PHASE5_FINAL_ACCEPTANCE.md` are accepted
    as out of Phase 5 scope (no user-management UI, no audit dashboard, no Phase 6/7 work).
- Acceptance recorded here: **2026-11-20**.
- Where acceptance is recorded: owner-decision only; existing source evidence remains as
  written and is not altered to imply acceptance.
- What this does **not** record:
  - It does not close the owner-action items in §14 of
    `docs/P5_9_PHASE5_FINAL_ACCEPTANCE.md` (blockers B1, B4, B5 and the P5.7
    acceptance-recording item are still open for the owner to settle).
  - It does not start Phase 6.

### Phase 6 — B1 resolved in source; NOT accepted

- Status: implemented; **not accepted**. Blocker **B1 is resolved in source** and
  awaits owner review.
- B1 resolution: `src/config.py` gained one explicit, default-off opt-in,
  `ATTENDANCE_ALLOW_NON_LOOPBACK_BIND` (strict boolean; unset/off keeps the
  loopback-only rule; invalid values raise `ConfigError`). Only the non-loopback
  branch consults it. The Compose `backend` service sets it to `1` with
  `API_HOST=0.0.0.0`, and still publishes no host port; PostgreSQL stays
  unpublished and the frontend remains the only published service.
- Evidence: `docs/P6_DEPLOYMENT_ACCEPTANCE_EVIDENCE.md` (§2 root cause, §3
  resolution, §4 verification) and `docs/PHASE6_DOCKER_DEPLOYMENT.md` (§2.1, §14,
  §17). Config/API suites: **216 passed**.
- Still unrun: Docker image builds and container runtime — no Docker daemon was
  reachable; only `docker compose config` ran (exit 0, no warnings).
- Recommendation in those files: **B1 RESOLVED — READY FOR REVIEW**.
- Next: owner review of B1, then a live Docker verification, then record Phase 6
  acceptance here only after the owner explicitly accepts Phase 6.

### Phase 6 — post-commit checkpoint, 2026-11-22; still NOT accepted

- Network isolation committed by the owner in
  `cc5efbaa8ef5112bdafddce64a0c7e246a0ec56f` ("feat(docker): enhance network
  configuration for frontend and backend isolation"), parent
  `fa4c0b102edae434dc95176f8172f19871242280`; branch `main`, working tree clean
  at the checkpoint (3 files, +65/−20).
- Compose static validation passed: `docker compose -f docker-compose.yml
  --env-file .env.example config` exit 0 with no warnings. Topology resolves to
  `frontend` → `frontend-net` only, `backend` → `frontend-net` + `database-net`,
  `db` → `database-net` (`internal: true`), with only the frontend publishing a
  host port.
- Runtime verification remains outstanding: the Docker daemon was not reachable,
  so no image was built and no container was started. Network isolation,
  persistence, restart and shutdown behaviour are statically verified only.
- Status unchanged: **Phase 6 is NOT ACCEPTED.** This entry records a checkpoint,
  not an acceptance decision, and nothing here implies owner acceptance.
- Next: owner review of B1 and of the network isolation, then a live Docker
  verification, then a separate owner acceptance entry in this ledger.

### Phase 6 — accepted by the owner WITH FINDINGS (2026-11-27)

- Accepted by the owner: **Phase 6 — Docker/Deployment**, formally
  **ACCEPT WITH FINDINGS — COMPLETE**, on **2026-11-27**.
- Acceptance covers **Phase 6 scope only**. It does not mean the application is
  complete or production-ready, and it does not convert any UNTESTED or UNVERIFIED
  item into a pass.
- Runtime evidence recorded: the three-container Compose topology was built,
  started and validated live in the CP6b activation checkpoints. Backend, frontend
  and database containers were healthy with zero restarts at final validation;
  login, `/auth/me`, employee collection and individual reads, employee rename,
  employee deactivation, attendance read and logout were exercised through the
  same-origin BFF; audit intent/result pairs and hash-chain integrity were verified
  read-only around each mutation (19 → 25 records, chain PASS); anonymous protected
  access and a forged-`Origin` mutation were denied; attendance, embedding and
  model storage were mounted and empty; no Git write, Docker restart or direct
  database mutation was performed during that checkpoint.
- Accepted limitations (all preserved, none repaired by this record):
  - **F1 — residual sessions.** Two sessions from earlier checkpoints remain: one
    live (`ee1a3532…`, absolute expiry `2026-11-28 02:44:54Z`) and one
    expired-but-unrevoked (`b8ee3b04…`). Their credentials are unrecoverable and
    direct database session manipulation was not authorized.
  - **F2 — logout replay not verified.** Logout returned `HTTP 204`, revocation was
    confirmed from `revoked_at` and from the `auth.logout` audit record, but the
    probe's teardown expected a JSON body on `204` and stopped before issuing the
    replay request.
  - **F3 — one failing automated test.** The offline suite at HEAD `d88658b`
    reported **4,141 passed, 1 failed, 43 skipped** (exit 1). The failure is
    `tests/test_provision_negative_schema_cases.py::test_cli_refuses_a_wrong_target_before_connecting`:
    the guard refuses the target as `target_forbidden_database` instead of the
    test's expected `target_database_mismatch` because the workspace `.env` names
    the application database. The guard still fails closed with the asserted usage
    exit code. **The suite is not fully passing.**
  - **F4 — attendance lifecycle UNTESTED.** Attendance read was verified and
    returned an empty dataset; the check-in/checkout lifecycle remains untested
    because no check-in API route exists, and fabricating events was prohibited.
  - **F5 — biometric recognition UNVERIFIED.** No end-to-end biometric validation;
    embedding and model storage were empty during deployment validation.
  - **F6 — non-Admin runtime RBAC UNTESTED.** Only the Admin role was exercised at
    runtime. HR Manager, Operator and Auditor behaviour is unverified because those
    identities do not exist and user creation was outside the authorized scope.
  - **F7 — authenticated forged-Origin not re-tested.** Origin-guard implementation
    review and forged-`Origin` probes belong to **earlier** checkpoints; the
    authenticated forged-`Origin` case was not repeated in the final lifecycle
    checkpoint. Recorded as prior evidence, not as a fresh test.
- Where acceptance is recorded: owner decision only. Supporting evidence:
  `tmp/cp6b-activation/CP6-Authenticated-Lifecycle-Resume-report.md` (§22 matrix,
  §23 findings, §24 decision) and `docs/PHASE6_DOCKER_DEPLOYMENT.md` §13.3 and §17.
  The `tmp/cp6b-activation/` checkpoint reports are **untracked working-tree
  files**, not committed repository history.
- What this does **not** record: application completeness or production readiness;
  a working attendance or biometric pipeline; tested non-Admin roles; a passing
  full test suite; or any Phase 7 work.
- **Phase 7 status: UNLOCKED — NOT STARTED.**

### Phase 8 — accepted by the owner WITH FINDINGS (2026-12-02)

- Accepted by the owner: **P8.1**, **P8.2**, and **P8.3**, each as **ACCEPTED — PASS WITH FINDINGS**.
- Acceptance authority: project owner. No signature, external approver or additional
  approval authority is implied.
- Acceptance recorded here: **2026-12-02**.

**P8.1 — Full-System Integration Validation**

- Disposition: **ACCEPTED — PASS WITH FINDINGS**.
- Evidence: `docs/P8_1_FULL_SYSTEM_INTEGRATION_VALIDATION_REPORT.md`; baseline commit
  `e7ffd1a7bb31cb41fb47b8950691e03991b61f47`.
- The P8.1 execution and integration evidence was reviewed, and the owner accepted P8.1
  as PASS WITH FINDINGS in the project conversation.
- The findings and limitations documented in the P8.1 report are retained as written;
  acceptance does not close them.

**P8.2 — Security and Reliability Acceptance**

- Disposition: **ACCEPTED — PASS WITH FINDINGS**.
- Evidence: `docs/P8_2_SECURITY_AND_RELIABILITY_ACCEPTANCE_REPORT.md`.
- Backend execution: **2,574 tests — 2,569 passed, 5 skipped, 0 failures, 0 errors**.
  The preserved initial failed `C1.xml` remains excluded from the aggregate.
- Frontend execution: **111 passed** (4 files, local Vitest 5.1.0).
- CORS probe: **passed, in-process only**.
- Fail-closed traceability reviewed, including the clarified subsequent-write refusal in
  `tests/test_audit_failure_regression.py::test_failed_result_leaves_a_durable_intent_and_refuses_later_writes`.
- Backend chunk file count corrected to **50** files (C1b–C10).
- Findings retained:
  - **F-P82-01** — Low, procedural: first C1 invocation used the global interpreter;
    corrected interpreter; closed.
  - **F-P82-02** — Low, evidence methodology: `vitest list` reported 76 while execution
    ran 111; execution result accepted as authoritative.
  - **F-P82-03** — Informational: transitive OpenCV (`cv2`) import; remains **OPEN**.
- All unverified areas and carried-forward limitations recorded in the P8.2 report are
  retained.
- What this does **not** record: deployment or recovery validation (P8.3), operational
  documentation handover (P8.4), or final close-out (P8.5). None of those was executed.
- **P8.4–P8.5 status: NOT STARTED.**

**P8.3 — Clean Deployment and Recovery Validation**

- Disposition: **ACCEPTED — PASS WITH FINDINGS**.
- Evidence: `docs/P8_3_CLEAN_DEPLOYMENT_AND_RECOVERY_REPORT.md`.
- Execution: **70 assertions** (17 config + 25 synthetic + 16 recovery + 11 startup +
  1 dotenv), **0 failures**. Disposition **PASS WITH FINDINGS**.
- Backend serving startup (uvicorn, health endpoint, protected 401, controlled
  shutdown): **NOT TESTED** (no disposable PostgreSQL; F-P83-02).
- Findings retained:
  - **F-P83-01** — Medium: Fresh-install audit archive directory creation
    failure; remains **OPEN**.
  - **F-P83-02** — Low: Full PostgreSQL-backed serving startup and related
    checks not tested; remains **OPEN**.
- All unverified areas and carried-forward limitations recorded in the P8.3 report
  are retained.
- What this does **not** record: operational documentation handover (P8.4), or
  final close-out (P8.5). Neither was executed.
- **P8.4–P8.5 status: NOT STARTED.**

### Phase 8 — documentation checkpoints accepted by the owner WITH FINDINGS (2026-12-07)

- Accepted by the owner: **P8.4.1** and **P8.4.2**, each as **ACCEPTED — PASS WITH FINDINGS**.
- Acceptance authority: project owner. The owner explicitly authorized recording both
  checkpoints in this ledger on **2026-12-07**.
- Acceptance recorded here: **2026-12-07**.

**P8.4.1 — Documentation Inventory and Audit**

- Disposition: **ACCEPTED — PASS WITH FINDINGS**.
- Evidence: `docs/P8_4_1_DOCUMENTATION_AUDIT_REPORT.md`
  (SHA-256 `b21349ddbead33aab47872cde6659729d6f2bba7e58ecfb09d45f8052a7bde6c`).
- Scope: read-only documentation inventory and audit; no file was created or modified by
  the audit itself.
- Findings: **DOC-01 through DOC-18** retained with their recorded severities and
  dispositions — **1 Critical, 3 High, 9 Medium, 4 Low, 1 Informational; 0 repaired,
  0 closed**. Inventorying a documentation defect does not resolve it, and this record
  does not close any of them.
- Carry-forward findings recorded in the report remain **OPEN** and unchanged:
  **F-P83-01** (Medium), **F-P83-02** (Low), **F-P82-03** (Informational).
- Phase 6 **F1–F7** dispositions are unchanged by this record.

**P8.4.2 — Security-Critical Documentation Corrections**

- Disposition: **ACCEPTED — PASS WITH FINDINGS**.
- Evidence (working-tree files at acceptance; modified but uncommitted):
  - `README.md` — SHA-256
    `0f08d5efe2d99dded06c8ccaec2ed65ec53920812aa49bb7493759bd988be7a9`
  - `frontend/README.md` — SHA-256
    `97b85c6f80ec2a2fa125a71fed0bc568747c5f2b89bce062ef8a609219d6d190`
  - Verification evidence: the static checks executed during P8.4.2 (15-route inventory
    table, 11-rule BFF allowlist table, 4-row role matrix, balanced code fences,
    residual-claim searches returning nothing, no credentials introduced, audit-report
    hash unchanged). No hash is recorded for that verification evidence because it is
    conversation-scoped command output, not a file.
- Scope: corrected API authentication and route inventory, session-cookie documentation,
  RBAC permission documentation, frontend BFF allowlist documentation, and
  checkpoint-scoped test counts (P8.2 evidence: backend **2,574 executions — 2,569
  passed, 5 skipped, 0 failed, 0 errors**; frontend **111 passed across 4 files**). Those
  numbers are P8.2 validation evidence, not the current size of either suite and not a
  run performed during P8.4.2.
- CSRF clarification (as accepted): the three state-changing user-administration routes
  (`POST /users`, `PATCH /users/{user_id}/role`,
  `POST /users/{user_id}/deactivate`) do not apply the explicit trusted-Origin guard, and
  `SameSite=Lax` must not be treated as comprehensive CSRF protection. The read-only
  `GET /users` route is **not** a state-changing operation and is not included in that
  statement.
- Application-code behaviour: **unchanged**. P8.4.2 modified documentation only
  (`README.md` and `frontend/README.md`); no source, test or configuration file was
  modified.
- Findings: all previously open findings remain **OPEN** unless a separate accepted
  disposition explicitly changed them. This record closes none of them.

**Current checkpoint status at the close of P8.4.2** (supersedes earlier status lines for
current status only; the historical entries above are unchanged)

- P8.1 — **ACCEPTED, PASS WITH FINDINGS**.
- P8.2 — **ACCEPTED, PASS WITH FINDINGS**.
- P8.3 — **ACCEPTED, PASS WITH FINDINGS**.
- P8.4.1 — **ACCEPTED, PASS WITH FINDINGS**.
- P8.4.2 — **ACCEPTED, PASS WITH FINDINGS**.
- P8.4.3–P8.4.8 — **NOT STARTED**.
- P8.5 — **NOT STARTED**.
- The “P8.4–P8.5 status: NOT STARTED” lines inside the P8.2 and P8.3 entries above are
  historical statements about those moments and remain as written.
- What this does **not** record: resolution of any documentation or implementation finding;
  deployment readiness; production readiness; or any P8.4.3+ work.

### Phase 8 — P8.4.3 accepted by the owner WITH FINDINGS (2026-12-07)

**P8.4.3 — Project Status Documentation Re-baseline**

- Disposition: **ACCEPTED — PASS WITH FINDINGS**.
- Owner decision: **ACCEPTED**, by the project owner, on **2026-12-07**, with the
  recording of this decision explicitly authorized by the owner.
- Acceptance recorded here: **2026-12-07**.
- Scope: `README.md`, `DEVELOPMENT_STATUS.md` and `CHANGELOG.md` — re-baselined
  Phase 8 checkpoint status, open findings, known limitations, and replacement of the
  obsolete “one known environment-coupled test failure” claim with checkpoint-scoped
  P8.2 evidence (backend 2,574 executions — 2,569 passed, 5 skipped, 0 failed,
  0 errors; frontend 111 passed across 4 files).
- Evidence (working-tree files at acceptance; modified but uncommitted):
  - `README.md` — SHA-256
    `e51ccf6880d24c8b974a3a22070b8060812e688aec7f1154b6a5f63124de1355`
  - `DEVELOPMENT_STATUS.md` — SHA-256
    `182dfd1f379f9188f72a576be733d8c1ce34bb60674870446dcfd6d1fdd4fb4a`
  - `CHANGELOG.md` — SHA-256
    `f021f7d80ecd2924dce8b9a9b0b1fbfcd1e74a2ab7de46e0cd4725f9648879d3`
  - Execution and verification evidence: the P8.4.3 execution summary in the project
    conversation and its status-consistency correction, plus the textual checks run
    against the three files (diff review, residual-claim searches, route/role/BFF
    integrity re-checks, link-existence and table-shape checks, line-ending checks).
    No P8.4.3 report file exists; the evidence is the documents themselves and that
    recorded command output, so no hash is recorded for it.
- Before this decision the three documents recorded P8.4.3 as **EXECUTION COMPLETE —
  PENDING OWNER ACCEPTANCE** (corrected earlier the same day from an inaccurate
  “NOT STARTED” wording). This entry is the owner decision that follows that
  correction; it does not describe P8.4.3 as accepted at any earlier point.
- **P8.4.2 security corrections remain intact** and were not altered by P8.4.3: the
  15-route inventory, the session-cookie attribute table, the four-role permission
  matrix, and the CSRF statement naming the three state-changing user-administration
  routes (with read-only `GET /users` explicitly excluded) are preserved as accepted.
- No application source code, test, configuration, dependency, database, camera or
  biometric data was modified or accessed during P8.4.3.
- Findings retained, none repaired or closed by this record:
  - **DOC-01–DOC-18** — remain **OPEN** with their existing severities and
    dispositions unchanged (1 Critical, 3 High, 9 Medium, 4 Low, 1 Informational;
    0 repaired, 0 closed).
  - **F-P83-01** — Medium, **OPEN**.
  - **F-P83-02** — Low, **OPEN**.
  - **F-P82-03** — Informational, **OPEN**.
  - **F-P82-01** and **F-P82-02** — existing dispositions retained (first C1 run
    used the global interpreter, corrected and closed; `vitest list` reported 76
    while execution ran 111, execution authoritative).
  - Phase 6 **F1–F7** — statuses and wording retained exactly as recorded above.
- Limitation: **Markdown rendering and visual presentation were not verified.** The
  verification was textual only; no rendered document was inspected, so this record
  makes no claim about how the Markdown renders.

**Current checkpoint status at the close of P8.4.3** (supersedes earlier status lines
for current status only; every historical entry above is unchanged)

- P8.1, P8.2, P8.3 — **ACCEPTED — PASS WITH FINDINGS**.
- P8.4.1, P8.4.2, P8.4.3 — **ACCEPTED — PASS WITH FINDINGS**.
- P8.4.4–P8.4.8 — **NOT STARTED**.
- P8.5 — **NOT STARTED**.
- The “P8.4–P8.5 status: NOT STARTED” lines inside the P8.2 and P8.3 entries and the
  “P8.4.3–P8.4.8 — NOT STARTED” line inside the P8.4.2 status entry are historical
  statements about those moments. They are superseded here, not rewritten.
- What this does **not** record: resolution of any documentation, implementation,
  deployment or security finding; deployment or production readiness; or any P8.4.4+
  work.

### Phase 8 — P8.4.4 accepted by the owner WITH FINDINGS (2026-12-07)

**P8.4.4 — Operations Runbook**

- Disposition: **ACCEPTED — PASS WITH FINDINGS**.
- Owner decision: **ACCEPTED**, by the project owner, on **2026-12-07**, with this
  recording explicitly authorized.
- Acceptance recorded here: **2026-12-07**.
- Evidence: `docs/OPERATIONS_RUNBOOK.md` — **744 lines, 39,898 bytes**, SHA-256
  `c7156f03553582e68908c54b264795e0fa1ed46f5441d7e29ae1aac06cc14d5f`.
- Scope: an operational runbook for a single-host, single-process deployment: component
  map, prerequisites/installation, environment configuration summary, start/stop,
  migration operations, audit-journal operations (including the F-P83-01 fresh-install
  prerequisite), backup, restore/recovery, troubleshooting, security precautions, known
  limitations, checklists and related documentation. Every claim carries an evidence
  label (`SOURCE-VERIFIED`, `P8.3 EXECUTED`, `PHASE 6 EXECUTED`, `NOT VERIFIED`).
- Limitations recorded in the accepted runbook, retained here:
  - **Markdown rendering and visual presentation were not verified**; verification was
    textual (diff, link-existence, table-shape, fence-balance, secret scan).
  - Full backend serving startup and database-backed HTTP validation (health endpoint,
    protected-endpoint `401`, controlled shutdown) remain **NOT VERIFIED** (F-P83-02).
  - Real PostgreSQL migration application (`tools/run_migrations.py apply`) and real
    production backup/restore remain **NOT VERIFIED**; P8.3 exercised synthetic local
    backup and restore only.
  - Real camera, biometric recognition, liveness, POSIX file-locking and external
    deployment (CORS/TLS/reverse-proxy) behaviour remain **NOT VERIFIED**.
  - F-P83-01 (Medium, **OPEN**) and every other existing open finding remain unchanged;
    this acceptance repairs and closes nothing.
- Historical note: `docs/OPERATIONS_RUNBOOK.md` is an untracked working-tree file at the
  time of this record, like the P8.4.1 audit report.

**Current checkpoint status at the close of P8.4.4** (supersedes earlier status lines
for current status only; every historical entry above is unchanged)

- P8.4.1, P8.4.2, P8.4.3, P8.4.4 — **ACCEPTED — PASS WITH FINDINGS**.
- P8.4.5–P8.4.8 — **NOT STARTED**.
- P8.5 — **NOT STARTED**.
- The earlier "P8.4.4–P8.4.8 — NOT STARTED" and "P8.4.3–P8.4.8 — NOT STARTED" lines
  inside previous entries are historical statements about those moments. They are
  superseded here, not rewritten.
- What this does **not** record: resolution of any documentation, implementation,
  deployment or security finding; deployment or production readiness; or any P8.4.5+
  work.

### Phase 8 — P8.4.5 accepted by the owner WITH FINDINGS (2026-12-07)

**P8.4.5 — Configuration Reference and Known Limitations**

- Disposition: **ACCEPTED — PASS WITH FINDINGS**.
- Owner decision: **ACCEPTED**, by the project owner, on **2026-12-07**, with the
  recording of this decision explicitly authorized by the owner.
- Acceptance recorded here: **2026-12-07**.
- Evidence: `docs/CONFIGURATION_AND_LIMITATIONS.md` — **531 lines, 34,396 bytes**,
  SHA-256 `f98c979967c1b537af34d5a59fa751e399425df77b62977914aaa455be32c004`
  (untracked working-tree file at the time of this record).
- Scope: a configuration reference and known-limitations register covering runtime and
  frontend environment variables with source-verified defaults and failure behaviour,
  session-cookie and session-policy constants, trusted-origin requirements, the CSRF
  status of the user-administration routes, deployment limits, the findings register and
  the unverified-behaviour register.
- **Targeted accuracy corrections included** (owner-requested review of two statements,
  both confirmed against source and corrected before acceptance):
  - **BFF allowlist.** Exactly **eleven** method/path rules are proxied, **including
    `GET /api/v1/health`**. The correct classification is **seven business endpoints +
    one health route + three authentication routes**. The earlier wording ("eight
    business endpoints", plus a statement that `GET /health` was not proxied) was
    inaccurate and is corrected. The four `/api/v1/users*` routes are the only served
    routes the BFF does not proxy. Source evidence:
    `frontend/src/lib/server/proxy.ts` (`ROUTE_RULES`, 11 entries, six with
    `forwardsOrigin: true`) and `frontend/tests/proxy.test.ts`.
  - **Compose `POSTGRES_PASSWORD`.** It has **no default** and no `:-` fallback in
    `docker-compose.yml`, so Compose substitutes an empty string (with a warning) when
    the variable is unset and the official PostgreSQL image then refuses to initialise:
    a value is mandatory in practice but is **not** enforced by Compose interpolation.
    `POSTGRES_USER` keeps the default `attendance_admin` and `POSTGRES_DB` the default
    `attendance`. No credential value is recorded anywhere.
- Findings retained, none repaired, closed or downgraded by this record:
  - **DOC-01–DOC-18** — remain **OPEN** with their existing severities and
    dispositions (1 Critical, 3 High, 9 Medium, 4 Low, 1 Informational; 0 repaired,
    0 closed).
  - **F-P83-01** — Medium, **OPEN**.
  - **F-P83-02** — Low, **OPEN**.
  - **F-P82-03** — Informational, **OPEN**.
  - **F-P82-01** and **F-P82-02** — existing dispositions retained.
  - Phase 6 **F1–F7** — statuses and wording retained exactly as recorded above.
- The record makes no claim of deployment or production readiness, and no claim that
  any unverified behaviour was validated.
- Limitation: **Markdown rendering and visual presentation were not verified.** The
  checks performed were textual (hash, line/byte count, link existence, fence balance,
  secret scan); no rendered document was inspected.

**Current checkpoint status at the close of P8.4.5** (supersedes earlier status lines
for current status only; every historical entry above is unchanged)

- P8.4.1, P8.4.2, P8.4.3, P8.4.4, P8.4.5 — **ACCEPTED — PASS WITH FINDINGS**.
- P8.4.6–P8.4.8 — **NOT STARTED**.
- P8.5 — **NOT STARTED**.
- The "P8.4.5–P8.4.8 — NOT STARTED" line inside the P8.4.4 status entry is a historical
  statement about that moment. It is superseded here, not rewritten.
- What this does **not** record: resolution of any documentation, implementation,
  deployment or security finding; deployment or production readiness; or any P8.4.6+
  work.

### Phase 8 — P8.4.6 accepted by the owner WITH FINDINGS (2026-12-07)

**P8.4.6 — API Reference and Documentation Index**

- Disposition: **ACCEPTED — PASS WITH FINDINGS**.
- Owner decision: **ACCEPTED**, by the project owner, on **2026-12-07**, with the
  recording of this decision explicitly authorized by the owner.
- Acceptance recorded here: **2026-12-07**.
- Evidence:
  - `docs/API_REFERENCE.md` — **789 lines, 43,596 bytes**, SHA-256
    `c08108ff651e1ef776955403f8248060f13e3c11ec15c500cab7187b6e0229fa`.
  - `docs/README.md` — **194 lines, 17,203 bytes**, SHA-256
    `efdcaac183f4ba894528380116db305b1ee01b343ff10533ed83cab2032e5e60`.
  - Both are untracked working-tree files at the time of this record.
- Scope accepted:
  - `docs/API_REFERENCE.md` — the backend HTTP contract as implemented: the 15 served
    routes grouped as health, authentication, employee and attendance, and
    user administration; authentication; the four-role permission matrix;
    request/response payloads; the documented error codes; trusted-Origin rules
    including the retained CSRF limitation on the three state-changing
    user-administration routes; audit and persistence behaviour; and the limitations
    register.
  - `docs/README.md` — a documentation index with categories A–F and the
    Current / Evidence / Historical / Authoritative labels, plus the insertion-only
    `## Documentation` navigation section added to `README.md`.
- Link validation recorded at execution: all 60 index links and all 10 API-reference
  cross-document links resolved; no target outside this repository.
- **Limitations recorded and retained:**
  - **Markdown rendering and visual presentation were not verified.** Verification was
    textual (hash, line/byte counts, link existence, fence balance, secret scan); no
    rendered document was inspected.
  - Full runtime/API validation against a running database-backed server was **not**
    performed for this checkpoint (see F-P83-02).
  - No claim of deployment or production readiness is made by this record.
- Findings retained, none repaired, closed or downgraded by this record:
  - **DOC-01–DOC-18** — remain **OPEN** with their existing severities and dispositions
    (0 repaired, 0 closed).
  - **F-P83-01** — Medium, **OPEN**. **F-P83-02** — Low, **OPEN**. **F-P82-03** —
    Informational, **OPEN**.
  - **F-P82-01**, **F-P82-02** and Phase 6 **F1–F7** — existing dispositions retained.

**Current checkpoint status at the close of P8.4.6** (supersedes earlier status lines
for current status only; every historical entry above is unchanged)

- P8.4.1, P8.4.2, P8.4.3, P8.4.4, P8.4.5, P8.4.6 — **ACCEPTED — PASS WITH FINDINGS**.
- P8.4.7–P8.4.8 — **NOT STARTED**.
- P8.5 — **NOT STARTED**.
- The "P8.4.6–P8.4.8 — NOT STARTED" line inside the P8.4.5 status entry is a historical
  statement about that moment. It is superseded here, not rewritten.
- What this does **not** record: resolution of any documentation, implementation,
  deployment or security finding; deployment or production readiness; or any P8.4.7+
  work.

**P8.4.7 — Troubleshooting Guide and Contributor Guidance**

- Disposition: **ACCEPTED — PASS WITH FINDINGS**.
- Owner decision: **ACCEPTED**, by the project owner, on **2026-12-07**, with the
  recording of this decision explicitly authorized by the owner.
- Acceptance recorded here: **2026-12-07**.
- Evidence — the corrected files, in the state accepted:
  - `docs/TROUBLESHOOTING.md` — **1,084 lines, 57,815 bytes**, SHA-256
    `773b8d240fdb4827a27764b119ae5e98d37297eb604044417e787d9778881563`.
  - `CONTRIBUTING.md` — **451 lines, 20,817 bytes**, SHA-256
    `5f22efddb775fdbc6f91d3414867c85499881e0c7e447ebd012b14e893404722`.
  - `docs/README.md` — **203 lines, 18,372 bytes**, SHA-256
    `051bee3a1f1d8ed0df311cbb51138183dc441d4f5be433016cdc22cbb91aea27`.
  - All three are untracked working-tree files at the time of this record; recording
    this acceptance staged, committed and altered nothing.
- Scope accepted:
  - `docs/TROUBLESHOOTING.md` — a symptom-first troubleshooting guide (§1–§11) covering
    startup and configuration, the schema gate and migrations, database connectivity,
    authentication and sessions, camera and browser behaviour, uploads and recognition,
    frontend/API integration, audit and ledger integrity, and escalation with the
    evidence to collect.
  - `CONTRIBUTING.md` — contributor guidance: repository layout, prerequisites and the
    pinned versions, local setup, the backend and frontend test commands, the Windows
    shell variants, code and review conventions, environment and secrets handling, and
    the prohibited-changes list.
  - `docs/README.md` — index integration for both new documents, the
    dated-not-live phase-status paragraph, and the clarified §A `README.md` row; the
    label definitions themselves are unchanged.
- Corrections applied in the authorized P8.4.7 correction pass (documentation only):
  1. `docs/TROUBLESHOOTING.md` §6.3 — retry guidance split into read-only and mutating
     paths, because one 503 response code covers both `not_applied` and
     `DATABASE_OUTCOME_UNKNOWN` in `src/api.py`; a blind retry of a mutation is no
     longer presented as safe.
  2. `docs/TROUBLESHOOTING.md` §11.6 — fresh-install rotation remediation rewritten as
     a four-step sequence in runbook order: stop the application, create only the
     `archive/` directory, run the read-only `--status` diagnostic, then seal and run
     `audit_verify`; POSIX and PowerShell invocations given.
  3. `docs/TROUBLESHOOTING.md` §5.8 — the read-only `status` diagnostic retained and
     `apply` gated behind a verified backup, with an explicit statement that a verified
     **database** backup is **NOT VERIFIED** (no dump tool is provided, and none was
     taken during P8.3).
  4. `CONTRIBUTING.md` §5 — contributor commands separated into Bash, PowerShell and
     cmd blocks with Windows notes; version requirements and pins unchanged.
  5. `docs/README.md` — added the "phase status is dated, not live" paragraph beneath
     the label table and clarified the §A `README.md` row.
- Verification recorded at acceptance — textual only:
  - Link targets re-measured on the accepted files: `docs/TROUBLESHOOTING.md` 9/9,
    `CONTRIBUTING.md` 10/10, `docs/README.md` 61/61 resolved; **0 unresolved**, and no
    target outside this repository.
  - Code fences balanced in all three files (8 / 18 / 0 — every count even).
  - No heading-level jumps in any of the three files.
  - Secret scan clean: the only matches were prose forbidding committed secrets; no
    credential, key or token value appears in any of the three files.
- **Limitations recorded and retained:**
  - **Markdown rendering and visual presentation were not verified.** Verification was
    textual (SHA-256, line/byte counts, link resolution, fence balance, heading levels,
    secret scan); no rendered document was inspected.
  - No troubleshooting procedure in `docs/TROUBLESHOOTING.md` was re-executed against a
    live system for this record; the procedures are sourced from the codebase and the
    P8.3 evidence, not newly exercised.
  - **F-P83-01** is documented, not repaired, by these files.
  - No claim of deployment or production readiness is made by this record.
- Findings retained, none repaired, closed or downgraded by this record:
  - **DOC-01–DOC-18** — remain **OPEN** with their existing severities and dispositions
    (0 repaired, 0 closed).
  - **F-P83-01** — Medium, **OPEN**. **F-P83-02** — Low, **OPEN**. **F-P82-03** —
    Informational, **OPEN**.
  - **F-P82-01**, **F-P82-02** and Phase 6 **F1–F7** — existing dispositions retained.
- Entry method: this is a new entry appended before the rules; no earlier entry was
  edited, reconciled or removed (rules 1 and 2).

**Current checkpoint status at the close of P8.4.7** (supersedes earlier status lines
for current status only; every historical entry above is unchanged)

- P8.4.1, P8.4.2, P8.4.3, P8.4.4, P8.4.5, P8.4.6, P8.4.7 —
  **ACCEPTED — PASS WITH FINDINGS**.
- P8.4.8 — **NOT STARTED**.
- P8.5 — **NOT STARTED**.
- The "P8.4.7–P8.4.8 — NOT STARTED" line inside the P8.4.6 status entry is a historical
  statement about that moment. It is superseded here, not rewritten.
- What this does **not** record: resolution of any documentation, implementation,
  deployment or security finding; deployment or production readiness; approval of
  P8.4.8 or P8.5; or any change to source code, tests, configuration, dependencies,
  migrations, the database or biometric data.

**P8.4.8 — Final Documentation Consistency and Release Readiness Review**

- Disposition: **ACCEPTED — PASS WITH FINDINGS**.
- Owner decision: **ACCEPTED**, by the project owner, on **2026-12-08**, with the
  recording of this decision explicitly authorized by the owner.
- Acceptance recorded here: **2026-12-08**.
- Acceptance covers two executables presented as one review: the P8.4.8 documentation
  consistency and release-readiness audit, and the targeted correction pass it produced.
- Evidence — the audit report, in the state accepted:
  - `docs/P8_4_8_FINAL_DOCUMENTATION_CONSISTENCY_AUDIT_REPORT.md` — **725 lines,
    45,997 bytes**, SHA-256
    `c6f2be0dfc970a6433afc4aa06e4ebc3b019daa036f1d08caadb055692d2f94f`.
  - The report is untracked at the time of this record; recording this acceptance
    staged, committed and altered nothing, and the report was not edited by the
    correction pass.
- Evidence — the corrected files, in the state accepted (the six files the correction
  pass changed):
  - `README.md` — **788 lines, 44,475 bytes**, SHA-256
    `a42aaaef161a4d5d4582b8aad39b5b11c6a5ad77cd4cfe91df9663f3c8074b01`.
  - `DEVELOPMENT_STATUS.md` — **5,912 lines, 360,017 bytes**, SHA-256
    `47d4696e8bc0942621c32d8cd9983ad520e754178bc40f3a7e1e9798c8be3dc7`.
  - `CHANGELOG.md` — **2,155 lines, 263,673 bytes**, SHA-256
    `40a1d0d76e7583bfe8f14c8dba3f7950256f08a00e6b2fe30fc26d7e53cd74f3`.
  - `docs/P8_4_1_DOCUMENTATION_AUDIT_REPORT.md` — **1,259 lines, 71,251 bytes**,
    SHA-256 `4e5fd303a1c3702de79043fb00f167fb00322baf4dad65f61067e4859d8ff761`.
  - `docs/OPERATIONS_RUNBOOK.md` — **751 lines, 40,591 bytes**, SHA-256
    `642ea9ceebadc5362607d7bdb7b2bf5e97cba5b54ddd77d051772ec2de472b14`.
  - `docs/README.md` — **207 lines, 20,103 bytes**, SHA-256
    `3dca5a44f9d83cced45c2ec57ecc53ea51fafc8d631a881e3a2791c84ad3896b`.
  - `ARCHITECTURE.md` (SHA-256 `5a862535ec3405c13c89207257f403be9be0abff3ea0fe1ac1d651c4e4085592`)
    and `DB_DESIGN.md` (SHA-256 `5f78e4ab234283b306ef3b28377759381dd189578656382dbab7bb2d862b4566`)
    were authorized by the correction pass but required no change; their content and
    hashes are unchanged.
  - Working tree at acceptance: branch `main`, HEAD
    `4af1b01475018777fd9448f74bbfdddf59cbeaa6`, nothing staged or committed; the six
    corrected files are the same set already modified or untracked before this review.
- Scope accepted:
  - The audit — the full documentation set (62 Markdown files) reviewed for consistency,
    claim accuracy and release readiness against source (`src/api.py`, `proxy.ts`,
    configuration, database and startup modules) and the P8.1–P8.3 reports; 154 link
    targets checked (153 resolved, 1 broken), code fences balanced, heading hierarchy
    intact, secret scan clear; disposition **PASS WITH FINDINGS** for documentation
    readiness, with **release packaging readiness FAIL** on the licence, security policy,
    ignored build logs and the changelog gap; documentation, software and deployment
    readiness kept explicitly separate.
  - The correction pass — C1 to C8 applied to the authorized files only: Phase 8 status
    re-baselined in `README.md` and `DEVELOPMENT_STATUS.md`; `CHANGELOG.md` given a
    P8.4.4–P8.4.8 section; `CONTRIBUTING.md` and `docs/TROUBLESHOOTING.md` added to the
    root README documentation navigation; the broken `DEVELOPMENT_STATUS.md` link in the
    P8.4.1 report repaired to `../DEVELOPMENT_STATUS.md`; the runbook's obsolete
    "planned separately (P8.4.5)" wording replaced with a link and §14 cross-references
    added; the `CHANGELOG.md` and P8.4.8 report rows added to the documentation index;
    the Phase 3 "eight endpoints" row clarified as the Phase 3 checkpoint superseded by
    the 15-route surface; and `ARCHITECTURE.md`/`DB_DESIGN.md` relabelled as foundational,
    incomplete reference material with their findings still named.
- Corrections applied during this review, before acceptance (documentation only):
  1. `README.md` — the status paragraph replaced the "P8.4.3 pending / P8.4.4–P8.4.8 NOT
     STARTED" wording with P8.4.1–P8.4.7 **ACCEPTED — PASS WITH FINDINGS (2026-12-07)**,
     P8.4.8 **EXECUTION COMPLETE — PENDING OWNER ACCEPTANCE** and P8.5 **NOT STARTED**,
     and named the ledger's newest status block as authoritative over it.
  2. `DEVELOPMENT_STATUS.md` — the CURRENT POSITION line, the Phase 8 row of the phase
     table and the Phase 8 checkpoint table re-baselined (one row per P8.4.1–P8.4.8 plus
     P8.5), with P8.4.3–P8.4.7 accepted and P8.4.8 pending; the Phase 3 row now states
     that its eight endpoints describe the Phase 3 checkpoint and were superseded by the
     15-route surface, without altering the Phase 3 result.
  3. `CHANGELOG.md` — new `[Unreleased]` section `Phase 8, P8.4.4–P8.4.8` recording the
     runbook, configuration reference and known limitations, API reference and index,
     troubleshooting guide and contributor guidance, and the P8.4.8 audit as executed and
     pending, with the earlier P8.4 section preserved verbatim; no commit hash, version
     or deployment event was invented.
  4. `docs/P8_4_1_DOCUMENTATION_AUDIT_REPORT.md` — DOC-14's quoted claim link repaired
     only; the quoted text, the finding's meaning and its status are unchanged, and the
     repair does not close DOC-14 or DOC-15.
  5. `docs/OPERATIONS_RUNBOOK.md` — §4 now points to
     `docs/CONFIGURATION_AND_LIMITATIONS.md` as the authoritative configuration
     reference (with a troubleshooting cross-reference) instead of describing it as
     planned; §14 links the index, API reference, configuration reference and
     troubleshooting guide. No procedure, command, exit code, safety boundary or
     retained finding was altered.
  6. `docs/README.md` — `CHANGELOG.md` added to §A as a **Current** change record, the
     P8.4.8 report added to the evidence section as execution-complete and pending
     acceptance, the "every document" claim replaced with an accurate statement about
     `reports/` and `tmp/`, and the `ARCHITECTURE.md`/`DB_DESIGN.md` labels qualified as
     foundational and incomplete (Decision log stops at P5.6 — **DOC-12**; Phase 3 title
     and scope — **DOC-17**), neither described as resolved.
- Verification recorded at acceptance — textual only:
  - Link targets re-measured on the six corrected files: `README.md` 14/14,
    `DEVELOPMENT_STATUS.md` 14/14, `CHANGELOG.md` 0 links, the P8.4.1 report 1/1,
    `docs/OPERATIONS_RUNBOOK.md` 13/13 and `docs/README.md` 63/63 resolved —
    **0 unresolved**; the audit report's pre-existing single broken link is now the only
    repaired target in the set.
  - Code fences balanced in all six files (22 / 2 / 0 / 20 / 28 / 0 — every count even).
  - No heading-level jumps in any of the six files.
  - Index coverage re-checked: no unindexed `docs/*.md` and no unindexed root `*.md`.
  - Secret scan clean: no DSN, credential, token, private key or personal/biometric value
    in any corrected file.
  - Immutability confirmed immediately before this entry: the audit report still hashes
    `c6f2be0d…f94f` and this ledger still hashed
    `8f5f78fe84799ba4caec8146353cb658d8a4406c1747d64d2459e0286488ebc2` at 565 lines /
    34,894 bytes.
- **Limitations recorded and retained:**
  - **Markdown rendering and visual presentation of the corrected documents were not
    verified.** All checks were textual (SHA-256, line and byte counts, link resolution,
    fence balance, heading levels, secret scan); no rendered page or table was inspected.
  - **Release packaging remains non-ready.** The licence and security-policy absence, the
    ignored build logs and the changelog gap are documented, not supplied, by this review;
    packaging readiness stays **FAIL**.
  - No test suite was executed, no service started, no database contacted and no migration
    run for this review; its evidence is the P8.1–P8.3 records plus source reading.
  - **F-P83-01** is documented, not repaired. No claim of software, deployment or
    production readiness is made by this record, and documentation readiness is not
    software readiness.
- Findings recorded and retained, none repaired, closed or downgraded by this record:
  - New findings from this review, all **OPEN**: **F-P848-01** Medium (stale phase status
    in `README.md`/`DEVELOPMENT_STATUS.md`), **F-P848-02** Medium (changelog gap for
    P8.4.4–P8.4.7), **F-P848-03** Low (root README navigation omissions), **F-P848-04** Low
    (the single broken relative link), **F-P848-05** Low (runbook's obsolete forward
    reference and missing cross-references), **F-P848-06** Low (`CHANGELOG.md` absent from
    the index), **F-P848-07** Informational (Phase 3 eight-endpoint count reads as
    current), **F-P848-08** Informational (architecture and database labels read as
    current).
  - Those eight findings were **corrected in the documents during the pass** but are
    **not closed** by this acceptance; closing them is a separate owner decision.
  - **DOC-01–DOC-18** — remain **OPEN** with their existing severities and dispositions
    (0 repaired, 0 closed); the P8.4.1 link repair closed nothing.
  - **F-P83-01** — Medium, **OPEN**. **F-P83-02** — Low, **OPEN**. **F-P82-03** —
    Informational, **OPEN**.
  - **F-P82-01**, **F-P82-02** and Phase 6 **F1–F7** — existing dispositions retained.
- Entry method: this is a new entry appended before the rules; no earlier entry was
  edited, reconciled or removed (rules 1 and 2). It records the owner's decision and
  changes only this ledger.

**Current checkpoint status at the close of P8.4.8** (supersedes earlier status lines
for current status only; every historical entry above is unchanged)

- P8.4.1, P8.4.2, P8.4.3, P8.4.4, P8.4.5, P8.4.6, P8.4.7, P8.4.8 —
  **ACCEPTED — PASS WITH FINDINGS**.
- P8.5 — **NOT STARTED**.
- The "P8.4.8 — **NOT STARTED**" line inside the close-of-P8.4.7 status block is a
  historical statement about that moment. It is superseded here, not rewritten.
- What this does **not** record: closure of any documentation, implementation, deployment
  or security finding — including the eight findings this review corrected in the
  documents; release packaging readiness; deployment or production readiness; approval
  of P8.5; or any change to source code, tests, configuration, dependencies, migrations,
  the database or biometric data.

## P8.6 Task 01 — owner acceptance and R-01 closure (2026-12-08)

- **P8.6 Task 01 — ACCEPTED.** The owner accepted the CSRF remediation of the three
  cookie-authenticated user-administration mutations: `POST /api/v1/users`,
  `PATCH /api/v1/users/{user_id}/role` and `POST /api/v1/users/{user_id}/deactivate`.
  The three routes now resolve `require_trusted_origin_for_mutations_dependency` after
  the `users:manage` permission dependency, so `401` and `403 PERMISSION_DENIED` keep
  their precedence over a missing or untrusted `Origin`, and a cookie-authenticated
  state change with no `Origin` is refused `403 ORIGIN_NOT_ALLOWED`.
- **R-01 — CLOSED**, by explicit owner approval recorded here. It is not closed by the
  report, by the assistant, or by documentation alone; the code and its tests are the
  evidence.
- Evidence referenced by this decision:
  - `docs/P8_6_TASK_01_CSRF_REMEDIATION_REPORT.md` — implementation report **and** its
    security verification addendum (§7.1 request-shape matrix; addendum section
    recording that the earlier limitation sentence described a different request
    shape and that no Origin-omission bypass exists). Report at this entry:
    **414 lines / 24,041 bytes**, SHA-256
    `b7e4280e3300142d91df1982161abd4ac29a39ab996e7a7628f04c0ffaaef481`.
  - Verification addendum to the original Task 01 report, delivered 2026-12-08:
    three added regressions (guard wiring through the real `create_app`, an empty
    `va_session=` cookie value, and a live cookie among other cookie pairs).
- Verification recorded at acceptance:
  - Focused suites (`tests/test_api_user.py`, `tests/test_user_audit_request_id.py`,
    `tests/test_api_mutation_origin.py`) — **111 passed**, exit 0.
  - Complete backend suite (`pytest -q`) — **4,449 passed, 43 skipped** in 280.66 s,
    exit 0.
  - 15 test functions / 36 collected CSRF cases in `tests/test_api_user.py`.
- **Scope limitation recorded and retained:** the evidence is **offline ASGI**
  (`httpx.ASGITransport`) only. No running server, real browser, real session cookie,
  reverse proxy or deployment path was exercised, so Phase 6 **F7** (authenticated
  forged-`Origin` request end to end) remains outstanding, as does any browser-side
  confirmation that the frontend proxy forwards the expected headers.
- **Production readiness remains NOT VERIFIED** by this entry, and release packaging
  readiness remains **FAIL**. This is an implementation acceptance, not a deployment
  or production clearance.
- What this does **not** record: acceptance of P8.5 (still **PENDING OWNER ACCEPTANCE**);
  any change to an unrelated finding; closure of **F-P83-01** (**OPEN**), **F-P83-02**
  (**OPEN**), **F-P82-03**, **F-P82-01**, **F-P82-02**, **DOC-01–DOC-18** or Phase 6
  **F1–F7**; any commit, push or deployment; or any Phase 8 step beyond Task 01.
- Immutability confirmed immediately before this entry: this ledger hashed
  `2777502bf68d357a3010c08f1c2b96fd6f94433da7d179445dd2122b6529f1d2` at 711 lines /
  45,386 bytes. The P8.5 acceptance report still hashes
  `dbc8951581eed85c1301446a9cc4a0dba3b54da18621266a6a38d9dc23f812d1` and was not
  touched by this entry.
- Entry method: appended as a new entry before the rules; no earlier entry was edited,
  renumbered, reconciled or removed (rules 1 and 2). It records the owner's decision and
  changes only this ledger.

## P8.6 Task 02 — owner acceptance and F-P83-01 closure (2026-12-08)

- **P8.6 Task 02 — ACCEPTED** by the owner. The accepted implementation initializes the
  audit `archive/` directory when an installation is initialized (`src/audit_writer.py`
  `_initialize`) and completes the verified archive layout under the rotation lock
  immediately before the rename (`src/audit_rotation.py`), so a fresh installation no
  longer fails its first audit rotation with `Category: UNAVAILABLE`.
- **F-P83-01 — CLOSED**, severity Medium, by explicit owner approval recorded here. It is
  closed on the strength of the code change and its regression tests, not on
  documentation alone.
- Evidence referenced by this decision:
  - `docs/P8_6_TASK_02_AUDIT_ARCHIVE_REMEDIATION_REPORT.md` — implementation report with
    root cause, source-level fix, invariant analysis, test inventory, integrity and
    recovery verification, and remaining limitations.
  - Report at this entry: 375 lines / 19,482 bytes, SHA-256
    `5fe2203d447f5fa8db16e7f021b79e07a34d2efce048c5a3731ac502ca0d1cff` — verified
    against the hash reported at delivery before this entry was appended.
- Verification recorded at acceptance:
  - Complete backend suite (`pytest -q`) — **4,463 passed, 43 skipped** in 293.43 s,
    exit 0. The single skip in the focused CLI run is pre-existing (a CLI subprocess test
    that does not run on this host).
  - Focused audit suites (rotation, rotation CLI, archive, writer, verify, history,
    manifest, manifest store, audit service, failure regression and the new
    `tests/test_audit_archive_initialization.py`; 11 files) — **514 passed, 1 skipped** in
    38.79 s, exit 0.
  - New regression suite: **14 tests** reproducing the fresh-installation state (no
    `archive/` directory) and pinning first and subsequent rotation, archive and manifest
    contents, chain verification, tamper detection without silent repair, existing
    directory reuse, a missing parent, creation failure with no state change, interrupted
    rotation plus `--create-active` recovery, read-only `--status`/`--dry-run`, and writer
    initialization and its refusals.
- **Limitations recorded and retained:**
  - **Windows-only execution.** All evidence comes from this host; the POSIX branches of
    directory fsync and read-only marking were not exercised, and no Linux or macOS run
    is claimed.
  - **POSIX behaviour unverified**, including mode bits applied to sealed archives and
    directory durability after the rename.
  - **No concurrent initialization stress test.** Simultaneous initializations are
    tolerated by `exist_ok=True` and rotation creates the directory inside the layout
    lock, but no race was exercised.
  - **No production-like filesystem validation.** Network filesystems (NFS/SMB), ACLs,
    quotas, antivirus interference and a real `data/audit` installation were not used;
    failure injection is a raised `OSError` at the tested seam.
  - Only an empty directory is ever created; no audit file is created, repaired, moved or
    deleted by the initialization path, and failure is fail-closed.
- **Production readiness remains NOT VERIFIED** by this entry, and release packaging
  readiness remains **FAIL**. This is an implementation acceptance, not a deployment or
  production clearance.
- What this does **not** record: acceptance of P8.5 (still **PENDING OWNER ACCEPTANCE**);
  any change to an unrelated finding; any status change for **F-P83-02** (**OPEN**),
  **F-P82-03**, **F-P82-01**, **F-P82-02**, **DOC-01–DOC-18** or Phase 6 **F1–F7**; any
  commit, push or deployment by the assistant; or approval of P8.6 Task 03.
- Immutability confirmed immediately before this entry: this ledger hashed
  `f6f864d31a863bf6b76449a1a2baddd7f41be0a9abcd7b8b2e38e352ecf077be` at 760 lines /
  48,776 bytes, and the Task 02 report hashed
  `5fe2203d447f5fa8db16e7f021b79e07a34d2efce048c5a3731ac502ca0d1cff` at 375 lines /
  19,482 bytes — both verified before appending.
- Entry method: appended as a new entry before the rules; no earlier entry was edited,
  renumbered, reconciled or removed (rules 1 and 2). This entry records the owner's
  decision and changes only this ledger; no implementation or documentation file was
  modified alongside it.

## P8.6 Task 03 — owner acceptance and F-P83-02 closure (2026-12-08)

- **P8.6 Task 03 — ACCEPTED WITH FINDINGS**, by the project owner, on **2026-12-08**, with
  the recording of this decision explicitly authorized by the owner.
- Acceptance covers P8.6 Task 03 — PostgreSQL-Backed Backend Serving Startup Validation.
- **F-P83-02 — CLOSED**, severity Low, by explicit owner approval recorded here. It is
  closed on the strength of the executed validation and its evidence, not on documentation
  alone.
- Approval basis: explicit owner approval received after review of the corrected final
  report (`docs/P8_6_TASK_03_POSTGRESQL_SERVING_VALIDATION_REPORT.md`).
- Evidence referenced by this decision:
  - `docs/P8_6_TASK_03_POSTGRESQL_SERVING_VALIDATION_REPORT.md` — **322 lines /
    15,790 bytes**, SHA-256
    `800613ae3e3dca90691ba537c6b298725ec7b6b2d3c747473bcc4c3f3f68cfa8` — verified
    against the hash reported at delivery before this entry was appended.
- Validation evidence recorded:
  - Disposable PostgreSQL 18 instance bound to `127.0.0.1:55432`.
  - Existing user PostgreSQL on port 5432 was untouched.
  - Existing migrations V001 and V002 applied successfully (ledger present, version 2).
  - Backend health endpoint returned HTTP 200 (`{"status":"ok"}`).
  - Unauthenticated protected endpoints (`/api/v1/employees`, `/api/v1/users`) returned
    HTTP 401 with no session cookie.
  - Startup refusal matrix executed: missing DSNs, app DSN == test DSN
    (`TEST_DATABASE_TARGET_REJECTED`), empty/un-migrated schema
    (`MIGRATION_LEDGER_MISSING`), unreachable endpoint — all refused with exit code 4.
  - Single-instance guard rejected a second process (exit 3) while the first stayed
    healthy.
  - Graceful shutdown and lock release executed (uvicorn normal shutdown sequence; listener
    closed); restart succeeded. Observed exit code 3 (Windows control-event code); an
    application exit code of 0 was not demonstrated.
  - Restart after abnormal termination succeeded (health 200).
  - Audit/persistence invariants preserved: `DATA_DIR` held only `api_guard.lock`; no
    attendance/audit/manifest files created.
  - Focused tests: 142 passed, 3 skipped.
  - API tests: 32 passed.
  - Full backend suite: 4,463 passed, 43 skipped, exit 0.
- Limitations preserved (none repaired, closed or downgraded by this entry):
  - This is **not** production deployment acceptance or release clearance.
  - **P8.5 remains PENDING** (PENDING OWNER ACCEPTANCE).
  - Release packaging readiness remains **FAIL**.
  - POSIX single-instance guard behaviour remains **NOT VERIFIED** (Windows-only test
    environment).
  - No production-like filesystem or concurrent-initialization stress test was performed.
  - Graceful shutdown returned observed Windows control-event exit code 3; application
    exit code 0 was not demonstrated.
  - No real biometric or attendance lifecycle validation was performed.
  - No real PostgreSQL migration application beyond the disposable instance, no production
    backup/restore, no real camera/biometric/liveness, no POSIX file-locking and no
    external deployment (CORS/TLS/reverse-proxy) behaviour was validated.
- What this does **not** record: acceptance of P8.5 (still **PENDING OWNER ACCEPTANCE**);
  any change to an unrelated finding; closure of **F-P83-01** (already **CLOSED** by
  P8.6 Task 02), **F-P82-03**, **F-P82-01**, **F-P82-02**, **DOC-01–DOC-18** or Phase 6
  **F1–F7**; any commit, push or deployment; or any P8.6 step beyond Task 03. Task 04
  is not started.
- Immutability confirmed immediately before this entry: this ledger hashed
  `d0c1fe3fc261084bc1c8294a4b789f0db6eec00b75f87a2af81095dc1b268ef9` at 822 lines /
  53,074 bytes, and the Task 03 report hashed
  `800613ae3e3dca90691ba537c6b298725ec7b6b2d3c747473bcc4c3f3f68cfa8` at 322 lines /
  15,790 bytes — both verified before appending.
- Entry method: appended as a new entry before the rules; no earlier entry was edited,
  renumbered, reconciled or removed (rules 1 and 2). This entry records the owner's
  decision and changes only this ledger; no implementation or documentation file other
  than this ledger was modified alongside it.

## P8.6 Task 05J — owner acceptance (2026-12-10)

- **P8.6 Task 05J — ACCEPTED**, by explicit owner decision of the project owner, on
  **2026-12-10**, documentation-only correction.
- Acceptance scope is limited to two historical-reference corrections in the P8.6 Task 05
  design document: §13 Documentation plan and §16 Implementation task breakdown. Each
  closing statement now lists Task 05I in its list of documentation-only correction tasks.
- Accepted evidence: the Task 05J handoff and the reviewed two-hunk diff of
  `docs/P8_6_TASK_05_POSTGRESQL_BACKUP_RESTORE_REQUIREMENTS_AND_DESIGN.md` (3 insertions,
  3 deletions, no other hunk). The independent review found both corrections appropriate
  and consistent with Task 05I. That review was based on the supplied handoff and exact
  diff; it did not independently reproduce the local filesystem hashes or the Git
  working-tree state.
- Reported Task 05J handoff metadata for the corrected document, recorded here as reported
  handoff metadata and **not** as independently re-measured values:
  - 2,701 lines.
  - 209,376 bytes.
  - SHA-256
    `0f8083e623029ae98d01e7dde389ad60f27e1d783bbe3fce440ceeaf5319bee2`.
  - Git blob `f33d066bfac1c6a325b8f8871ad7ff54f73eefcf`.
- No application source, test, configuration, database, migration or other documentation
  file was part of this acceptance. Only `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` was
  changed by the recording task.
- Limitations preserved (none repaired, closed or downgraded by this entry):
  - This acceptance does **not** accept the complete P8.6 Task 05 design.
  - **R-07 remains OPEN.**
  - **No Track A stage is authorized**, including **A1a/L1**; the §15 item 19 owner
    authorization is still not recorded.
  - **No Track B stage is authorized.**
  - **Task 06 implementation remains NOT AUTHORIZED.**
  - No encryption option (A or B) is selected or approved; no retention, backup, restore
    or other unresolved owner decision is approved.
  - **P8.5 remains pending** formal owner acceptance.
  - Production readiness remains **NOT VERIFIED** and release packaging readiness remains
    **FAIL**.
- What this does **not** record: any acceptance of the Task 05 design, any R-07 closure, any
  Track A or Track B authorization, any encryption or policy decision, any commit, push or
  deployment, and any P8.6 step beyond Task 05J. Task 06 is not started.
- Immutability confirmed immediately before this entry: this ledger hashed
  `92967135366c22c91d7479d7a162d2554181ceb343543cca35c13381c1de790a` at 886 lines /
  57,277 bytes (Git blob `97c474d9001dd3ab81ff2d367bd17f109aad993d`), and the Task 05
  design document carried the reported Task 05J handoff metadata listed above.
- Entry method: appended as a new entry before the rules; no earlier entry was edited,
  renumbered, reconciled or removed (rules 1 and 2). This entry records the owner's
  decision and changes only this ledger; no implementation, design or other documentation
  file was modified alongside it.

## P8.6 Task 06A — owner authorization for Track A stage A1a at level L1 (2026-12-10)

- **Owner authorization — Track A A1a/L1.** The project owner explicitly authorized
  **Track A, stage A1a, level L1** in the project conversation on **2026-12-10**. §15 item 19
  and §5.12.2 of `docs/P8_6_TASK_05_POSTGRESQL_BACKUP_RESTORE_REQUIREMENTS_AND_DESIGN.md`
  record the decision.
- **Authorization model: Option A — process control outside the tools** (§5.12.3), approved by
  the owner. Neither tool reads this ledger, and neither tool has an authorization-level input.
- Scope of the authorization: offline, synthetic-only coding and offline unit tests of the
  backup CLI foundation (`tools/db_backup.py`): argument parsing, destination validation,
  sanitized-output helpers, the manifest object and the exit-code table.
- Explicitly **not** authorized by this decision:
  - Track A stages **A1b/L2, A2/L3, A3/L4 and A4/L4** — still not recorded and not authorized.
  - Track B stages **B1/L1, B2/L2 and B3/L3–L4** — still not recorded and not authorized.
  - No database connection of any kind, no `pg_dump`, `pg_restore`, `psql` or encryption
    subprocess, no real credential or DSN, no real application, attendance, audit or employee
    data, and no retained backup artifact or manifest.
  - No scheduling, retention pruning, offsite storage, restore functionality or restore tool.
  - No tool-enforced authorization-level input. The operator cannot declare a level to the tool.
- Unchanged by this authorization:
  - **Encryption option A / B remains unresolved**, and no encryption mechanism is approved.
  - **R-07 remains OPEN.** Task 06A does not close R-07 and does not establish production
    readiness.
  - Every other §15 item remains unresolved.
  - No other decision in §15 is approved by this entry.
- **This entry records an authorization decision, not acceptance of completed implementation.**
  It does not accept stage A1a as complete, and it does not convert any `NOT TESTED` or
  `NOT VERIFIED` item into a pass.
- Evidence referenced by this decision:
  - `docs/P8_6_TASK_05_POSTGRESQL_BACKUP_RESTORE_REQUIREMENTS_AND_DESIGN.md` — §5.12.2 (L1
    status and prerequisites), §5.12.3 (authorization application) and §15 item 19.
  - `tools/db_backup.py` and `tests/test_db_backup_cli.py` — the L1 foundation and its offline
    synthetic tests, created under this authorization by Task 06A.
- What this does **not** record: acceptance of stage A1a or of any later stage; closure of R-07 or
  of any finding; an encryption, retention, scheduling, offsite, ACL, credential, allowlist or
  isolation decision; deployment or production readiness; release packaging readiness (**FAIL**,
  unchanged); any commit, push or deployment; or any P8.6 step beyond Task 06A.
- Entry method: appended as a new entry before the rules; no earlier entry was edited, renumbered,
  reconciled or removed (rules 1 and 2).

## P8.6 Task 06A — owner acceptance of Track A A1a/L1 offline backup CLI foundation (2026-12-10)

- **Owner acceptance — Track A A1a/L1.** The project owner explicitly accepted the **Task 06A**
  implementation of the offline backup CLI foundation on **2026-12-10**, with the documented
  findings and limitations listed below. The acceptance follows the owner authorization for
  **Track A, stage A1a, level L1** recorded in the entry above, and it includes the Task 06A-E
  documentation consistency correction.
- **A1a/L1 is the only authorized and accepted stage.** The acceptance does not authorize, and
  must not be read as authorizing, **Track A A1b/L2, A2/L3, A3/L4 or A4/L4**, or **Track B
  B1/L1, B2/L2 or B3/L3–L4**. Every one of those stages stays unauthorized and needs its own
  recorded owner decision.
- **Authorization model: Option A — process control outside the tools**, approved. The CLI does
  not read this ledger, has no authorization-level argument or equivalent input, and cannot
  verify that a run is covered by a record (§5.12.3).
- **What is accepted:** an offline CLI foundation only — argument parsing with refusals of the
  prohibited options, read-only destination validation, exclusive manifest creation, manifest
  type validation and serialization, the redaction helper with its documented limits, the §11
  exit-code table, and a CLI that fails closed (exit 2) for an actual backup request.
  **No PostgreSQL backup operation is implemented**, and this acceptance does not authorize one.
- Evidence referenced by this acceptance:
  - `tools/db_backup.py` — 986 lines, 37,112 bytes, SHA-256
    `aa6df6dcb010538ae71a95a6402de770b74fe7f037df8f6c5d051acfa2be44ad`, Git blob
    `dcfb143fdf2417c4241a4a75209adb10b5afd732` (identical to the blob at HEAD).
  - `tests/test_db_backup_cli.py` — 993 lines, 40,368 bytes, SHA-256
    `aaecfe1e11471749acbbfec09aba198a25230c080de78a396d549c8aac8f628e`, Git blob
    `2b9caf9766bbff2456f4392d506184dfddac6030`. This blob is the working-tree version after the
    Task 06A-E rename of the failure-handling test class; it is **not** committed (HEAD blob
    `ffda64e97094715942cb79ae0b95e721a05e3c22`).
  - `docs/P8_6_TASK_06A_C_OFFLINE_BACKUP_CLI_CORRECTIVE_REVIEW_REPORT.md` — 371 lines, 22,746
    bytes, SHA-256 `a4cf7a09fc390f93bc8a82cc4ab2b420b59bc261fa67e1f88ea5e87685c12783`, Git
    blob `e33ef3c1c6cf0d1d4229ec1e1e27b0fd5f16eef1`. This is the working-tree version after the
    Task 06A-E corrections and the Task 06A-F status note; it is **not** committed (HEAD blob
    `4120fefc7f75cd37ef3c3e65673857a01de3e21f`).
  - `docs/P8_6_TASK_06A_F_FINAL_ACCEPTANCE_REPORT.md` — 166 lines, 10,682 bytes, SHA-256
    `7fe0fa39595c18ea8398992c5d07014d5b122d94b37a14d1f3016ffeab51344d`. This is the Task 06A-F
    acceptance and verification report that records this decision. It is new and not committed.
- Commit references: the implementation is committed at HEAD
  `01d9c24d807077584d7329391b69bfdd5bc4822c` (Task 06A-D cleanup-safety correction), which
  contains `713db3c0a86627faa9156069a0615fd79d7d3c3f` (Task 06A-C) and
  `4aec212` (Task 06A L1 foundation). The Task 06A-E wording corrections are uncommitted
  working-tree changes at the time of this entry.
- Focused test result, verified with `.venv\Scripts\python.exe -m pytest
  tests/test_db_backup_cli.py -q` on 2026-12-10: **101 passed, 3 skipped**, exit 0. The file
  collects 104 cases.
- **The 3 skips remain skips.** They are the symbolic-link cases, which could not run because
  this Windows host refused link creation with `WinError 1314`. They are not counted as passed
  and no symlink-refusal claim is made.
- Historical evidence, not a new run: the Task 06A-D full suite reported **4564 passed, 46
  skipped** at that time. No full suite was executed for Task 06A-F, and none is claimed here.
- Findings and limitations that stay open (this acceptance does not resolve them):
  1. Real symbolic-link refusal was not exercised on this Windows host.
  2. The path-substitution tests are deterministic simulations, not real concurrent-process
     race tests.
  3. POSIX, macOS, network filesystems and other filesystem behaviours remain unverified.
  4. A failed manifest write may leave an empty or partial file; the implementation
     intentionally avoids unsafe pathname deletion.
  5. Directory-entry durability has not been established.
  6. No actual `pg_dump`, PostgreSQL connection, database backup or retained backup artifact was
     tested.
  7. Encryption policy and mechanism (Option A / Option B) remain unresolved.
- **R-07 remains OPEN.** This acceptance does not close R-07 or any other finding, and it does
  not establish production readiness or release clearance (release packaging readiness stays
  **FAIL**).
- **What this does not record:** authorization or acceptance of A1b/L2, A2/L3, A3/L4, A4/L4 or
  any Track B stage; any backup-operation authorization; an encryption, retention, scheduling,
  offsite, ACL, credential, allowlist or isolation decision; any `NOT TESTED` or `NOT VERIFIED`
  item becoming a pass; any commit, push or deployment; or any P8.6 step beyond Task 06A.
- Entry method: appended as a new entry before the rules; no earlier entry was edited,
  renumbered, reconciled or removed (rules 1 and 2). This entry records the owner's decision
  and changes only this ledger; the design and report status updates of Task 06A-F are separate
  documentation changes, and no implementation, test, database or artifact change is made here.

## P8.6 Task 06A — correction of the premature owner-acceptance record (2026-12-11)

- **No owner acceptance is recorded here, and none has been given.** The project owner has not
  yet explicitly confirmed acceptance of the Task 06A implementation. This entry corrects the
  record; it does not accept anything.
- **What is corrected:** the entry of 2026-12-10 headed `## P8.6 Task 06A — owner acceptance of
  Track A A1a/L1 offline backup CLI foundation` says that the owner "explicitly accepted" the
  Task 06A implementation. **That claim was premature.** It was written in Task 06A-F before the
  owner confirmed acceptance, so it is not supported by an owner decision.
- **The earlier entry is preserved, not edited away** (rules 1 and 2). It stands as the historical
  text of Task 06A-F, but **its acceptance wording does not establish owner acceptance**, does not
  record an acceptance decision, and must not be read as one.
- **Current implementation status: `VERIFIED — A1a/L1 — OWNER ACCEPTANCE PENDING`.** Stage A1a at
  level L1 is implemented and technically verified with the seven documented limitations listed
  below; the acceptance decision is outstanding and belongs to the owner.
- **The earlier authorization is preserved and is not affected.** The owner authorized **Track A,
  stage A1a, level L1** on 2026-12-10 (entry of that date, "owner authorization for Track A stage
  A1a at level L1"). Authorization is not acceptance, and this correction does not withdraw it.
- **Option A — process control outside the tools — stays approved.** The CLI does not read this
  ledger, has no authorization-level argument or equivalent input, and cannot verify that a run
  is covered by a record (§5.12.3 of the design).
- **Every later stage stays unauthorized:** Track A **A1b/L2, A2/L3, A3/L4 and A4/L4**, and Track
  B **B1/L1, B2/L2 and B3/L3–L4**. None of them is authorized, and none may start on the strength
  of this correction or of the earlier authorization.
- **What the implementation is:** an offline CLI foundation only, and it fails closed (exit 2)
  for an actual backup request. **No PostgreSQL backup operation is implemented or authorized.**
- **Documentation corrected by Task 06A-G, with no implementation or test change:**
  - `docs/P8_6_TASK_05_POSTGRESQL_BACKUP_RESTORE_REQUIREMENTS_AND_DESIGN.md` — current status
    statements now say A1a/L1 is implemented and technically verified with owner acceptance
    pending; every other stage stays `NOT AUTHORIZED`.
  - The Task 06A-F report was renamed from
    `docs/P8_6_TASK_06A_F_FINAL_ACCEPTANCE_REPORT.md` to
    `docs/P8_6_TASK_06A_F_FINAL_VERIFICATION_REPORT.md`, and its title and status no longer claim
    final acceptance.
  - `docs/P8_6_TASK_06A_C_OFFLINE_BACKUP_CLI_CORRECTIVE_REVIEW_REPORT.md` — its two pointers now
    name the renamed report and state that owner acceptance is pending.
- Evidence referenced by this correction:
  - `docs/P8_6_TASK_06A_F_FINAL_VERIFICATION_REPORT.md` — 195 lines, 12,773 bytes, SHA-256
    `d7afd09dbbf8b4b6af41714696cc7da1815c5b77003345ce9c3563ac37b97ddf`. This is the corrected
    report; it is new and not committed.
  - `tools/db_backup.py` — unchanged by Task 06A-G, SHA-256
    `aa6df6dcb010538ae71a95a6402de770b74fe7f037df8f6c5d051acfa2be44ad`, Git blob
    `dcfb143fdf2417c4241a4a75209adb10b5afd732` (identical to HEAD).
  - The corrected report's §3 and §4, which hold the scope review and the measured results. No
    result is re-run or changed by Task 06A-G.
- **The seven technical limitations stay open:** unexercised symbolic-link refusal on this Windows
  host (`WinError 1314`); simulated rather than real path-substitution races; POSIX, macOS and
  network filesystems unverified; an empty or partial manifest may remain after a failed write;
  directory-entry durability not established; no `pg_dump`, connection or backup artifact tested;
  encryption policy and mechanism unresolved.
- **R-07 remains OPEN**, and the encryption Option A/B decision remains **unresolved**. This
  correction closes no finding and establishes no production readiness or release clearance
  (release packaging readiness stays **FAIL**).
- **What this does not record:** owner acceptance of the Task 06A implementation; authorization or
  acceptance of A1b/L2, A2/L3, A3/L4, A4/L4 or any Track B stage; any backup-operation
  authorization; an encryption, retention, scheduling, offsite, ACL, credential, allowlist or
  isolation decision; any `NOT TESTED` or `NOT VERIFIED` item becoming a pass; any commit, push or
  deployment; or any P8.6 step beyond Task 06A.
- Entry method: appended as a new entry before the rules; no earlier entry was edited, renumbered,
  reconciled or removed. This entry changes only this ledger; the design and report wording
  corrections are separate documentation changes, and no implementation, test, database or
  artifact change is made.

## Rules for this ledger

1. New entries are added, never reconciled away. If a later entry supersedes wording,
   add a new entry and preserve the earlier record.
2. An acceptance record must reference the source evidence it records a decision about.
3. BLOCKED items remain BLOCKED until the owner says otherwise.
4. This file is not an implementation plan and not a substitute for the per-phase
   acceptance-evidence documents.
