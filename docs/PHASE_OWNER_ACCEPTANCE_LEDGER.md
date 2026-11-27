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

## Rules for this ledger

1. New entries are added, never reconciled away. If a later entry supersedes wording,
   add a new entry and preserve the earlier record.
2. An acceptance record must reference the source evidence it records a decision about.
3. BLOCKED items remain BLOCKED until the owner says otherwise.
4. This file is not an implementation plan and not a substitute for the per-phase
   acceptance-evidence documents.
