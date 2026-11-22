# Repository owner-acceptance ledger

Purpose: one place for **owner-decided** acceptance records, captured only after the owner has explicitly accepted something in conversation.

Do not pre-fill acceptance here. “Implemented,” “reviewed,” “evidence ready,” and “tests passed” are not acceptance. This ledger records only what the owner has explicitly accepted and told this agent to record.

> Status: established as the acceptance ledger for this repository.
> First entry: Phase 5 owner acceptance (see below).
> Next: record Phase 6 owner acceptance here when the owner explicitly accepts Phase 6.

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

## Rules for this ledger

1. New entries are added, never reconciled away. If a later entry supersedes wording,
   add a new entry and preserve the earlier record.
2. An acceptance record must reference the source evidence it records a decision about.
3. BLOCKED items remain BLOCKED until the owner says otherwise.
4. This file is not an implementation plan and not a substitute for the per-phase
   acceptance-evidence documents.
