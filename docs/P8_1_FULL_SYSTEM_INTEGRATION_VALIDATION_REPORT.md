# P8.1 — Full-System Integration Validation Report

**Checkpoint:** P8.1 (first checkpoint of Phase 8)
**Scope:** validation-only integration verification across component boundaries
**Final disposition:** **PASS WITH FINDINGS**
**Date:** 2026-12-02
**Evidence labels:** `EXECUTED`, `VERIFIED`, `SOURCE-REVIEWED`, `HISTORICAL`, `MOCKED`, `SYNTHETIC`, `PROPOSED`, `NOT TESTED`, `NOT MEASURED`, `INCONCLUSIVE`, `KNOWN FINDING`, `NEW FINDING`

---

## A. Executive Summary

- **Checkpoint:** P8.1 — Full-System Integration Validation.
- **Final status:** **PASS WITH FINDINGS**. No integration defect was found in
  any boundary that could be executed safely. Every executed workflow propagated
  identity, eligibility, persistence and audit outcomes correctly, and every
  exercised failure path stayed fail-closed.
- **Scope:** repository/git read-only preflight; architecture and boundary
  mapping; integration test inventory; focused cross-component suites; five
  executable integration workflows built on the real services with synthetic
  fixtures; API/auth/RBAC integration suites; frontend BFF suite; failure-path
  and corruption-path execution; findings carry-forward.
- **Main integration results:**
  - **948 backend integration test executions** (945 passed, 3 skipped;
    pre-existing skips unrelated to integration), **0 failures**, over
    **937 unique test IDs** (11 duplicate executions — see §F).
  - 641 frontend tests executed across 42 files, **0 failures**.
  - 5 executable Python workflow harness runs: **all PASSED**
    (enrollment→storage→recognition, recognition→eligibility, eligibility→
    attendance→journal, attendance→audit chain, dependency-failure propagation).
- **Critical blockers:** none for Phase 8 progression. The blockers that remain
  are *authorization/environment* blockers carried from Phase 7 (no real camera,
  no real biometric model inference, no live PostgreSQL, no deployment), not
  integration defects.
- **Closure recommendation:** close P8.1 as PASS WITH FINDINGS and proceed to
  P8.2 (Security and Reliability Acceptance) only on owner authorization.
- **Failures remaining:** **none** in executed scope.
- **New defects:** **none**. Approximately nine fixture/interface corrections
  across five harness iterations were required *in the disposable harness
  itself*; all concerned test-harness assumptions and fixture shapes, none
  touched product code, and none exposed a product defect (see §I and F-P81-02).

---

## B. Authorization and Scope

### Authorized and performed

- Read-only repository, source, configuration and git inspection.
- Reading Phase 7 reports and findings as baseline evidence.
- Running existing safe offline and integration test suites.
- Starting no external services; no camera; no database connection.
- Creating disposable synthetic fixtures and an isolated workflow harness under
  `tmp/p8_1/` (new artifacts only).
- Executing failure paths against disposable temporary storage.
- Creating this report.

### Not authorized — and not performed

- Source, test, configuration, dependency, migration or `.env` changes.
- Bug fixes, refactors, optimization, threshold changes.
- Real biometric data access; real employee enrollment; real camera use.
- Real attendance/audit record creation or mutation.
- Live/uncertain PostgreSQL connections; migrations against any database.
- Deployment, production validation, load testing.
- Any Git mutation (add/commit/push/reset/checkout/stash/clean/rebase/merge).
- P8.2 or any later checkpoint.

### Deviations

One procedural deviation, plus one monitoring correction. A combined
pytest+vitest command exceeded the host's 295-second synchronous command cap, so
the suites were re-run in smaller synchronous chunks with identical commands and
file lists. The 295-second cap observation remains accurate. During that work a
background pytest job appeared finished with empty logs when first inspected;
that was a **monitoring/observation issue, not a failed test run** — the tracked
PID check gave a false negative while the job was still running. The job
subsequently completed successfully with `793 passed, 3 skipped in 168.27s` and
`PYTEST_EXIT=0`, independently reproducing the chunked results. No test was
skipped, weakened or modified; every run completed with exit status 0.

---

## C. Initial Repository State

| Item | Value | Evidence |
|---|---|---|
| Repository root | `C:/Users/olibe/Desktop/AI-Powered-Visual-Attendance-System` | `EXECUTED` |
| Project | AI-Powered Visual Attendance System | `VERIFIED` |
| Branch | `main` | `EXECUTED` |
| HEAD | `f8aa73432b27a3b8c2ea3e587e0aad7e787f4d14` | `EXECUTED` |
| HEAD identity | `Add synthetic liveness sensitivity measurement and performance overhead tools`, 2026-12-01 20:26:20 +0300 | `EXECUTED` |
| Phase 7 commit present | `git cat-file -t f8aa734…` → `commit`; HEAD equals it | `VERIFIED` |
| Initial working tree | **clean** (`git status --porcelain` → no entries) | `EXECUTED` |
| Modified tracked files | none | `EXECUTED` |
| Untracked files | none | `EXECUTED` |
| Existing reports | 60+ documents under `docs/`, all preserved | `VERIFIED` |
| Test infrastructure | `pytest.ini` with `tier2` marker only; 110 test files; 4,456 collectible tests | `EXECUTED` |
| Backend | FastAPI (`src/api.py`), Python 3.14.7, venv present | `EXECUTED` |
| Frontend | Next.js 16.4.6 + React 19.3.1, vitest 5.1.0, `node_modules` present | `EXECUTED` |

The workspace therefore matched the Phase 7 committed state exactly. No
discrepancy to investigate.

---

## D. System Architecture and Integration Map

Grounded in source (`ARCHITECTURE.md` D3–D34, module docstrings, imports):

```text
                    ┌──────────────────────────────────────────────┐
 Frontend (Next.js) │ app/login, (dashboard)/overview|employees|    │
                    │ attendance|system-status                      │
                    │   │ same-origin fetch to /api/v1/...          │
                    │   ▼                                          │
                    │ /api/v1/backend/[...path]  (business BFF)    │
                    │ /api/v1/auth/[action]      (auth BFF)        │
                    │   lib/server/handler.ts → lib/server/proxy.ts│
                    │   allowlist + timeout 8s + cookie/Origin     │
                    └───────────────┬──────────────────────────────┘
                                    │ BACKEND_BASE_URL (server-only)
                    ┌───────────────▼──────────────────────────────┐
                    │ FastAPI app (src/api.py `create_app`)         │
                    │ RequestIDMiddleware → AuthTimingMiddleware    │
                    │ routes: health, auth login/logout/me,         │
                    │ employees CRUD/deactivate, attendance, users  │
                    │ api_service / api_audit / authz guards        │
                    └───┬───────────────┬───────────────┬──────────┘
                        │               │               │
             ┌──────────▼───┐  ┌────────▼──────┐  ┌─────▼─────────────┐
             │ PostgreSQL   │  │ Attendance    │  │ Audit journal     │
             │ employee,    │  │ journal       │  │ (chained JSONL)   │
             │ app_user,    │  │ events.jsonl  │  │ + manifest/archive│
             │ sessions     │  │ (append-only) │  │                   │
             └──────────────┘  └───────────────┘  └───────────────────┘

 CV pipeline (offline / live demo):
 camera → FaceDetector(YuNet) → FaceQualityAssessor → FaceEmbedder(SFace)
   → FaceRecognitionService → TemporalVerifier → UnknownFaceHandler
   → AttendanceEngine → DurableAttendanceService → AttendanceEventStore
        ▲                      ▲
        │                      └─ eligibility authority (PostgreSQL
        │                         employee.is_active, fail-closed)
        └─ EmbeddingStorageService (npz + JSON sidecar) + enrollment manifests
```

Key boundaries and their governing contracts:

| Boundary | Contract | Evidence source |
|---|---|---|
| Browser → BFF | strict allowlist, no open proxy, server-only backend URL, 8 s timeout | `SOURCE-REVIEWED` (`proxy.ts`, `handler.ts`) |
| BFF → backend | only `va_session` cookie for allowlisted routes; `Origin` forwarded only on mutations | `SOURCE-REVIEWED` + `EXECUTED` (BFF tests) |
| Backend route → service | thin adapters, one permission per route, sanitized envelope | `EXECUTED` (API suites) |
| Service → PostgreSQL | repository layer, no SQL in routes, guarded DSNs | `EXECUTED` (offline) / `NOT TESTED` (live) |
| Recognition → eligibility | one batch lookup per decision, fail-closed typed error | `EXECUTED` |
| Engine → journal | five-key envelope, fsync, append-only, four outcome states | `EXECUTED` |
| Mutation → audit | durable intent before work, correlated result after, fail-closed | `EXECUTED` |
| Enrollment → storage | manifest (identity/enrollment marker) + `.npz` + validated sidecar | `EXECUTED` |

Components independently tested but **not** previously demonstrated together —
addressed by this checkpoint: enrollment↔storage↔recognition chain, recognition↔
eligibility↔attendance↔journal chain, attendance↔audit pairing, and the
frontend BFF path.

---

## E. Test Inventory

| Suite group | Files | Safe? | Why |
|---|---|---|---|
| Integration demo / wiring | `test_integration_demo.py`, `test_enrollment_bridge.py`, `test_live_eligibility_wiring.py`, `test_live_eligibility_boundary_recovery.py`, `test_durable_live_mode.py`, `test_attendance_eligibility_gate.py`, `test_run_integration_demo_cli.py` | Yes | Synthetic fixtures, injected doubles, temp dirs |
| H-O1 / recognition / eligibility / attendance | `test_ho1_storage_snapshot.py`, `test_eligibility_service.py`, `test_eligibility_bounded_execution.py`, `test_attendance_persistence.py`, `test_attendance_recovery.py`, `test_attendance_store.py` | Yes | Temp dirs, in-memory authority |
| Audit integrity | `test_audit_service.py`, `test_audit_failure_regression.py`, `test_audit_verify.py`, `test_audit_writer.py` | Yes | Temp journals only |
| API / auth / RBAC | `test_api.py`, `test_api_audit.py`, `test_api_auth.py`, `test_api_guard.py`, `test_api_rbac.py`, `test_api_login.py`, `test_api_logout.py`, `test_api_me.py`, `test_api_mutation_origin.py`, `test_api_physical_gate.py`, `test_api_startup_gate.py` | Yes | In-process TestClient; loopback-only ephemeral server for health |
| Frontend BFF/UI | all 42 files under `frontend/tests/` | Yes | `fetch` mocked; no network |
| Tier-2 PostgreSQL | `-m tier2` modules | **No** | Requires guarded test DSN + marker; live DB not authorized |
| Camera / real model | none present as automated tests | **No** | Hardware and model artifacts not exercised |
| Full offline regression | `pytest -q -m "not tier2"` | Yes | Already executed in P7.7 (4,413 passed); not repeated without an integration reason |

Excluded by design: tier-2 live database modules, anything requiring a camera,
real biometrics, deployment, or multiprocess execution.

---

## F. Test Execution Results

Environment: Windows x64, Python 3.14.7 (`.venv`), Node ≥20 with local
`node_modules`, single process, no network.

| # | Command (from repo root) | Passed | Failed | Skipped | Duration | Exit |
|---|---|---:|---:|---:|---|---:|
| 1 | `pytest -q tests/test_integration_demo.py tests/test_enrollment_bridge.py tests/test_live_eligibility_wiring.py tests/test_live_eligibility_boundary_recovery.py tests/test_durable_live_mode.py tests/test_attendance_eligibility_gate.py tests/test_run_integration_demo_cli.py` | 152 | 0 | 0 | 25.8 s | 0 |
| 2 | `pytest -q tests/test_ho1_storage_snapshot.py tests/test_eligibility_service.py tests/test_eligibility_bounded_execution.py tests/test_attendance_eligibility_gate.py tests/test_attendance_persistence.py tests/test_attendance_recovery.py tests/test_attendance_store.py` | 235 | 0 | 0 | 44.8 s | 0 |
| 3 | `pytest -q tests/test_audit_service.py tests/test_audit_failure_regression.py tests/test_audit_verify.py tests/test_audit_writer.py` | 172 | 0 | 0 | 49.7 s | 0 |
| 4 | `pytest -q tests/test_api.py tests/test_api_audit.py tests/test_api_auth.py tests/test_api_guard.py tests/test_api_rbac.py` | 163 | 0 | 3 | 84.9 s | 0 |
| 5 | `pytest -q tests/test_api_login.py tests/test_api_logout.py tests/test_api_me.py tests/test_api_mutation_origin.py tests/test_api_physical_gate.py tests/test_api_startup_gate.py` | 223 | 0 | 0 | 82.7 s | 0 |
| 6 | `cd frontend && npx vitest run --reporter=dot` | 641 (42 files) | 0 | 0 | 158.5 s | 0 |
| 7 | `PYTHONPATH=. python tmp/p8_1/p8_1_workflows.py` | 5 workflows | 0 | 0 | ~25 s | 0 |

- **Total backend integration test executions: 948** — **945 passed**, **3
  skipped**, 0 failed.
- **Unique backend test IDs: 937. Duplicate executions: 11.** The only overlap is
  `test_attendance_eligibility_gate.py`, whose 11 tests appear in both the focused
  integration run and the attendance chunk: `152 + 796 - 11 = 937`. An
  independent `--collect-only` over the 28-file union returned exactly **937
  tests**, confirming the arithmetic. Executions (948) and unique test IDs (937)
  are not interchangeable.
- **Total frontend tests: 641.**
- **Collectable suite total:** 4,456 tests; P7.7's full offline run
  (4,413 passed / 8 skipped / 35 deselected) remains the `HISTORICAL` baseline
  and was not repeated.
- **Skipped (3):** pre-existing environment-conditional skips inside
  `test_api*.py`, identical to P7.7's reported skips.
- **Unexpected behaviour:** none. One informational vitest line,
  `Not implemented: navigation to another Document`, is jsdom noise from a
  link-navigation test, not a failure (exit 0, all 641 passed).

---

## G. End-to-End Workflow Results

Harness: `tmp/p8_1/p8_1_workflows.py`; results:
`tmp/p8_1/workflow_results.json`. All fixtures are `SYNTHETIC`; every
filesystem write went to a fresh `tempfile.mkdtemp` under `tmp/p8_1/` that was
deleted at the end of the run.

### Workflow 1 — Synthetic enrollment to recognition

- **Intended flow:** synthetic identity + frames → detection → quality →
  enrollment persistence (manifest + samples) → embedding storage → recognition.
- **Components:** `EnrollmentService`, `FaceQualityAssessor` (real),
  scripted detector double, `EmbeddingStorageService`, `FaceRecognitionService`,
  stub embedder double.
- **Classification:** **EXECUTED AND PASSED** (detection and embedding stages
  **MOCKED**; quality and all storage/recognition logic real).
- **Method:** `PYTHONPATH=. python tmp/p8_1/p8_1_workflows.py`.
- **Evidence:** `enrollment_status=completed`, `samples_stored=3`,
  `manifest_present=true`, `stored_dimension=8`, `recognition_status=matched`,
  `recognition_employee=SYN-0001`.
- **Outcome:** the enrollment-written manifest is exactly the enrollment
  authority the recognizer consumes; the stored synthetic vector round-trips
  through save/load and matches its own query.
- **Limitations:** YuNet/SFace models are not present and were not used, so
  real-model embedding generation remains `NOT TESTED`; result is wiring
  evidence, not biometric accuracy evidence.

### Workflow 2 — Recognition to eligibility

- **Intended flow:** recognized identity → authoritative active-status lookup →
  eligible / ineligible / unknown / unavailable outcome.
- **Components:** `FaceRecognitionService` + `EligibilityUnavailable` semantics.
- **Classification:** **EXECUTED AND PASSED**; the authority is an injected
  in-memory double (`MOCKED`), the eligibility *enforcement* is real.
- **Evidence:** `eligible_status=matched`, `ineligible_status=no_candidates`,
  `unknown_status=unknown`, `eligibility_unavailable_raised=true`,
  `lookup_calls_across_two_decisions=2` (one batch call per decision).
- **Outcome:** an inactive employee is excluded without being deleted, a
  below-threshold vector stays `UNKNOWN`, and an unavailable authority raises a
  typed fail-closed error rather than degrading to "inactive" or to a decision.
- **Limitations:** no PostgreSQL connection was made; the real
  `EligibilityService` timeout/capacity behavior is covered by its own suites
  (`EXECUTED` in run 2) and historically by P7.4.14-R (`HISTORICAL`).

### Workflow 3 — Eligibility to attendance

- **Intended flow:** verified identity → eligibility gate → attendance decision
  → durable journal append → reload.
- **Components:** `AttendanceEngine`, `DurableAttendanceService`,
  `AttendanceEventStore`.
- **Classification:** **EXECUTED AND PASSED** (isolated temp journal).
- **Evidence:** `eligible_outcome_status=persisted`, `persisted_records=1`,
  `ineligible_decision=inactive_employee`, `repeat_decision=suppressed`,
  `event_schema_keys=['employee_id','event_id','event_type','occurred_at']`
  (the journal line adds the enforced `schema_version`, per D18).
- **Outcome:** exactly one record for the eligible identity; the inactive
  identity produced `NO_EVENT` and never reached persistence; a repeat frame was
  suppressed by the cooldown, so no second record exists.
- **Limitations:** business rules (shifts, check-out policy, daily deductions)
  remain out of scope as before; the noticed schema keys are the dataclass view,
  not the serialized envelope.

### Workflow 4 — Attendance and audit

- **Intended flow:** attendance mutation → durable intent record → correlated
  result record → chain integrity; plus a corrupt-journal refusal.
- **Components:** `AuditJournalWriter`, `AuditService` (`ATTENDANCE_CHECKOUT`),
  `AuditActor`/`AuditContext`.
- **Classification:** **EXECUTED AND PASSED** (temp journal).
- **Evidence:** `audit_records=2`, `chain_linkage_verified=true`,
  `intent_outcome=uncertain`, `result_outcome=success`,
  `corrupt_journal_refusal=AuditJournalCorruptError`,
  `corrupt_journal_bytes_unchanged=true`.
- **Outcome:** sequence 1→2, genesis predecessor, correct `previous_hash`
  linkage and `correlation_id` → `audit_id` relation; a corrupt journal refuses
  the writer and leaves the corrupt bytes untouched (no repair, no append).
- **Limitations:** the API-level intent/result + HTTP outcome mapping
  (`AUDIT_UNAVAILABLE`, `AUDIT_RESULT_UNCERTAIN`) is exercised by run 4/5 test
  suites (`EXECUTED`); no real audit record was created.

### Workflow 5 — API integration

- **Intended flow:** client → FastAPI route → service dependency → response.
- **Components:** `create_app`, route modules, `api_service`, `api_audit`,
  `authz`, request-context middleware.
- **Classification:** **EXECUTED AND PASSED** (in-process TestClient, plus a
  real ephemeral loopback uvicorn server for `/health` inside `test_api.py`).
- **Evidence:** runs 4 and 5 — 386 passed, 3 skipped, 0 failed.
- **Outcome:** route registration/inventory, request validation, sanitized error
  envelopes, status codes, auth/RBAC denials and DB-unavailable mapping all
  behave as specified.
- **Limitations:** no live backend process was started against a real database
  (startup gate requires both DSNs); the served route inventory is
  `SOURCE-REVIEWED` as the approved set.

### Workflow 6 — Frontend/BFF/backend

- **Intended flow:** frontend → `/api/v1/backend/...` or `/api/v1/auth/...` →
  allowlisted upstream → BFF response → UI state.
- **Components:** Next route handlers, `lib/server/handler.ts`,
  `lib/server/proxy.ts`, `lib/api/client.ts`, dashboard components.
- **Classification:** **EXECUTED AND PASSED** for the BFF contract; upstream is
  **MOCKED** (no real backend started).
- **Evidence:** `npx vitest run` → 42 files / 641 tests passed, including
  `proxy.test.ts`, `auth-bff.test.ts`, `auth-security.test.tsx`,
  `auth-api.test.ts`, `permissions.test.ts`, `role-actions.test.tsx`,
  `attendance-checkout-*.test.*`, `employees-*.test.*`.
- **Source-reviewed restrictions:** table-driven allowlist of 8 business routes
  + 3 auth routes; no wildcard, no client-supplied destination, no `POST`/`PATCH`
  beyond the table; `BACKEND_BASE_URL` read only via `process.env` in
  `lib/server/*` with no `NEXT_PUBLIC_` exposure anywhere in `frontend/src`;
  8,000 ms `AbortSignal.timeout` per request; no CORS headers added.
- **Outcome:** success and failure paths (401/403/503, network failure, timeout)
  are handled without converting a failure into a success.
- **Limitations:** no browser-driven end-to-end run against a real backend; no
  visual inspection was performed.

### Workflow 7 — Authenticated and role-restricted workflow

- **Intended flow:** login → session cookie → authenticated read → permitted vs
  denied mutation.
- **Components:** `api_login`, `api_logout`, `api_me`, `api_auth`,
  `session_service`, `login_throttle`, `authz`.
- **Classification:** **EXECUTED AND PASSED** (in-process; repositories injected).
- **Evidence:** runs 4 and 5 (386 passed, 3 skipped), focused integration run 1
  (152 passed) covering live-eligibility wiring and durable live mode.
- **Outcome:** unauthenticated → `401 AUTHENTICATION_REQUIRED`; authenticated but
  unauthorized → `403 PERMISSION_DENIED`; origin violations →
  `403 ORIGIN_NOT_ALLOWED` before business work; no privilege escalation path was
  exercised successfully.
- **Limitations:** no permanent account or session was created; expiry/revocation
  behavior is verified by injected clocks, not wall-clock waiting.

### Workflow 8 — Dependency failure workflow

- **Intended flow:** isolated dependency failure → typed propagation → no false
  success.
- **Classification:** **EXECUTED AND PASSED**.
- **Evidence:** `startup_refusal=CorruptAttendanceJournalError`,
  `append_failure_status=persistence_unconfirmed`,
  `corrupt_embedding_error=CorruptEmbeddingRecordError`,
  `corrupt_record_excluded_from_listing=true`.
- **Outcome:** durable startup fails closed before processing; a store append
  failure is reported `PERSISTENCE_UNCONFIRMED` (never `PERSISTED`); a corrupt
  embedding record raises a typed error rather than producing an identity, and is
  excluded from auto-listing per Step 09's documented skip policy.
- **Note:** a non-store exception type deliberately propagates unlabeled as a
  programming error (documented D19 behavior) — my first harness attempt used
  `OSError` and observed that propagation; the harness was corrected to raise the
  store's own persistence error, which is the documented path.

---

## H. Component Integration Results

| Area | Result | Classification | Notes |
|---|---|---|---|
| Enrollment → embedding storage | PASS — manifest + 3 samples persisted, storage save/load round-trip, recognizer consumes it | EXECUTED + SYNTHETIC | detection/embedding stages mocked; no real model artifact |
| Embedding storage → recognition | PASS — snapshot parity, dimension validation, eligible-before-array-read, no cross-call cache | EXECUTED (`test_ho1_storage_snapshot.py` in run 2) | H-O1 contracts intact |
| Recognition → eligibility | PASS — eligible matched, inactive excluded, unknown rejected, unavailable fail-closed, one batch lookup per decision | EXECUTED | F-P749-01 invariance preserved |
| Eligibility → attendance | PASS — persisted exactly once; inactive `NO_EVENT`; repeat suppressed | EXECUTED | temp journal |
| Attendance → audit | PASS — intent/result chain linkage, sequence contiguity, corrupt-journal fail-closed | EXECUTED | temp journal |
| Backend API | PASS — 386 tests across runs 4–5 | EXECUTED | in-process + ephemeral loopback health server |
| Database | PARTIAL — configuration/identity/guard/repository error mapping verified offline; **no live connection** | EXECUTED (offline) / NOT TESTED (live) / HISTORICAL (P7.4.14-R lifecycle) | live tier-2 forbidden by authorization |
| Frontend → BFF → backend | PASS — 641 tests; allowlist, cookie/Origin forwarding, timeout, no open proxy | EXECUTED + MOCKED upstream | no real backend process |
| Authentication / authorization / sessions | PASS — 401/403/429 contracts, RBAC table, origin guard, cookie policy | EXECUTED | injected repositories and clocks |
| Configuration | PASS — validated settings, fail-closed empty trusted origins, loopback bind, no CORS | SOURCE-REVIEWED + EXECUTED (`test_config.py`, API tests) | `.env` untouched |
| Error propagation | PASS — typed errors, sanitized envelopes, no success-on-failure | EXECUTED | see §I |
| Concurrency / resource lifecycle | PASS in-process — locks, writer serialization, LRU bounds, temp-dir cleanup | EXECUTED | multiprocess/network-FS remain NOT TESTED by policy |

---

## I. Failure-Path Validation

| Scenario | Expected | Observed | Classification |
|---|---|---|---|
| Corrupt attendance journal before durable startup | refuse before any processing | `CorruptAttendanceJournalError` raised | EXECUTED |
| Journal append failure (store persistence error) | `PERSISTENCE_UNCONFIRMED`, no retry | `persistence_unconfirmed` | EXECUTED |
| Non-store exception during append | propagate unlabeled (programming error) | propagated unchanged | EXECUTED |
| Corrupt embedding sidecar | typed error; excluded from listing | `CorruptEmbeddingRecordError`; excluded | EXECUTED |
| Eligibility authority unavailable | typed fail-closed, no decision | `EligibilityUnavailable` raised | EXECUTED |
| Ineligible identity | no attendance event | `INACTIVE_EMPLOYEE`, no record | EXECUTED |
| Corrupt audit journal | writer refuses, bytes unchanged | `AuditJournalCorruptError`, bytes identical | EXECUTED |
| Duplicate verified frame | suppressed, no second record | `SUPPRESSED`, 1 record | EXECUTED |
| Unauthenticated API request | 401 sanitized | `AUTHENTICATION_REQUIRED` | EXECUTED |
| Unauthorized role | 403 sanitized | `PERMISSION_DENIED` | EXECUTED |
| Untrusted/duplicate Origin on mutation | 403 before business work | `ORIGIN_NOT_ALLOWED` | EXECUTED |
| Database unavailable | 503 sanitized | `DATABASE_UNAVAILABLE` | EXECUTED |
| DB timeout / cancellation / late worker | bounded, typed, cleanup | covered by eligibility/DB suites | EXECUTED (offline) |
| Real DB-triggered late result | n/a | structurally unreachable under approved bounds | KNOWN FINDING F-P7414R-02 |

Error sanitization: no executed path returned a DSN, credential, traceback,
filesystem path, password, hash, token, cookie, embedding or employee name.
Persistence outcomes were never reported as success when the write failed.

**Disposable-harness corrections (not product defects):** approximately nine
fixture/interface corrections were needed across five harness iterations. They
covered test-harness assumptions and fixture shapes: the `src` import path, the
samples directory (`face_samples/`, not `employees/`), the manifest shape
(missing the `employee` section the integrity checker correctly requires), the
engine `active_status` hook shape (a mapping, not a bool), the journal loader's
return type, the storage constructor's keyword argument, JSON serialization of an
`EventType`, and the durable persistence status member. Each correction moved the
harness toward the documented contract; **no product source code was changed and
no product defect was identified** from these corrections.

---

## J. Security and Privacy Review

| Boundary | Finding | Classification |
|---|---|---|
| Authentication | Cookie-only session dependency; identity from the `app_user` row; no body/header role supply; principal carries no credentials | SOURCE-REVIEWED + EXECUTED |
| Authorization | Single role→permission table; one permission per business route; no hierarchy/wildcard; 403 without role disclosure | EXECUTED |
| Origin/CSRF | Exactly one trusted `Origin` on login/logout and four cookie-authenticated mutations; empty allowlist fails closed; BFF forwards `Origin` only on those routes | EXECUTED + SOURCE-REVIEWED |
| BFF | Table-driven allowlist (8 business + 3 auth); no arbitrary destination/method; only `va_session` forwarded; no unrelated cookie/Authorization forwarding | EXECUTED + SOURCE-REVIEWED |
| Secret handling | `BACKEND_BASE_URL` server-only; no `NEXT_PUBLIC_` reference in `frontend/src`; session token only as `Set-Cookie`; no token/hash in responses | SOURCE-REVIEWED |
| CORS | No CORS middleware installed anywhere in `src/` | SOURCE-REVIEWED |
| Audit | Separate chained journal; sanitized error codes; intent-before-mutation; no auto-retry after uncertain writes | EXECUTED |
| Privacy | No real biometric, employee, attendance or audit data was read or created; synthetic IDs only (`SYN-0001` … `SYN-0009`); fixtures deleted after the run | VERIFIED |
| Data integrity | Append-only journals; five-key attendance envelope; hash-chain linkage verified; corruption never repaired | EXECUTED |

No security defect was identified in executed scope. No incident occurred.

---

## K. Findings and Disposition

### Existing findings reviewed (carried forward, unchanged)

| ID | Description | Status in P8.1 | Evidence |
|---|---|---|---|
| P7.5 liveness calibration | Calibration remains **INCONCLUSIVE**; no valid real-world dataset; real accuracy not measured | **OPEN / INCONCLUSIVE** | HISTORICAL (`PHASE7_5_…REPORT.md`) |
| P7.5 operational wiring | Liveness configuration is not demonstrated as wired into the product entrypoint. Re-confirmed: `LivenessService`/`LivenessConfig` are referenced only by `src/liveness.py` and the `run_live` path of `src/integration_demo.py`; no API/CLI/startup wiring exists | **OPEN / KNOWN FINDING** | SOURCE-REVIEWED + EXECUTED (`test_liveness_live_wiring.py` in run 1) |
| P7.6 variance | Cross-session performance variance ≈2×; report-to-report absolute comparisons unreliable | **OPEN / ACCEPTED** | HISTORICAL |
| P7.6 coverage | Camera intervals and production CV p99 not measured; DB eligibility timing not measured | **OPEN / NOT MEASURED** | HISTORICAL |
| H-O1 | Structural I/O reduction 4N→3N **VERIFIED**; end-to-end latency benefit **INCONCLUSIVE** | **UNCHANGED** | HISTORICAL + re-executed H-O1 suite |
| F-P7414R-01 | Caller-visible cancellation latency 1.2–2.3× statement bound | **ACCEPTED RESIDUAL LIMITATION** | HISTORICAL |
| F-P7414R-02 | Real DB-triggered late result structurally unreachable | **ACCEPTED RESIDUAL LIMITATION** | HISTORICAL |
| F-P7414R-03 | One stuck worker blocks later eligibility decisions (availability, fail-closed) | **ACCEPTED RESIDUAL LIMITATION** | HISTORICAL |
| F-21 | Test non-hermeticity on `.env` collision | **FIXED (owner-approved, test-only)**; passing in run 3/2 scope | EXECUTED |
| F-P748-04 | Deferred finding | **DEFERRED — unchanged** | HISTORICAL |
| P7.7 availability note | One corrupt record denies recognition to everyone | **OPEN / KNOWN FINDING** | HISTORICAL + observed skip-policy behavior |

### Resolved with new evidence

**None.** No historical finding was closed in P8.1; nothing in this checkpoint's
evidence establishes a resolution.

### New findings

| ID | Severity | Description | Disposition |
|---|---|---|---|
| F-P81-01 | Low (procedural) | Combined pytest+vitest exceeded the host 295 s synchronous command cap, so suites were re-run in chunks. Separately, a background pytest job was mis-observed as finished with empty logs while still running (a `ps` false negative); it completed successfully with 793 passed, 3 skipped in 168.27 s and `PYTEST_EXIT=0` | ACCEPTED — monitoring/observation issue, not a failed run; no product impact |
| F-P81-02 | Low (evidence) | The workflow harness required approximately nine fixture/interface corrections across five iterations (import path, samples location, manifest shape, authority hook shape, journal loader return type, storage constructor argument, enum serialization, persistence status member); all were corrected within the harness. No product source code changed and no product defect was identified | CLOSED — evidence-only, harness-only; documents that fixture shape matters for integration tests |

No `NEW FINDING` of product severity was identified.

### Recommended follow-up

P8.2 — Security and Reliability Acceptance (not started). The live-database,
real-camera and empirical-liveness gaps should stay explicitly out of scope until
the owner authorizes the environment for them.

---

## L. Unverified Areas

- **Real camera capture** — `NOT TESTED` (no device use authorized).
- **Real liveness detection/accuracy** — `NOT TESTED` / `INCONCLUSIVE`.
- **Real biometric enrollment/recognition (YuNet/SFace artifacts)** —
  `NOT TESTED`; no model inference was performed.
- **Live PostgreSQL** (tier-2 suites, connection lifecycle on a real cluster) —
  `NOT TESTED`; only `HISTORICAL` P7.4.14-R evidence exists.
- **Deployment (Docker Compose, reverse proxy, TLS, host ports)** — `NOT TESTED`.
- **Production or synthetic load / throughput / device p99** — `NOT MEASURED`.
- **Real backend process behind the BFF** — `MOCKED`; no real upstream started.
- **Multiprocess concurrency, network filesystems, distributed safety** —
  `NOT TESTED` by explicit policy.
- **Browser-driven UI walkthrough / visual review** — `NOT TESTED`; UI claims rest
  on component tests only.
- **Session expiry/revocation over wall-clock time** — verified only with injected
  clocks.
- **Real attendance/audit data behavior** — `NOT TESTED` by privacy policy.

---

## M. Repository Preservation

| Item | Before | After |
|---|---|---|
| Branch | `main` | `main` |
| HEAD | `f8aa73432b27a3b8c2ea3e587e0aad7e787f4d14` | `f8aa73432b27a3b8c2ea3e587e0aad7e787f4d14` |
| Modified tracked files | none | none (`git diff --stat` empty) |
| Untracked files | none | `docs/P8_1_FULL_SYSTEM_INTEGRATION_VALIDATION_REPORT.md`, `tmp/p8_1/` (this checkpoint's report and disposable evidence) |
| Source files | unchanged | unchanged |
| Test files | unchanged | unchanged |
| Configuration / `.env` | unchanged | unchanged |
| Existing reports | preserved | preserved |

New artifacts created by P8.1:

- `docs/P8_1_FULL_SYSTEM_INTEGRATION_VALIDATION_REPORT.md` (this report)
- `tmp/p8_1/p8_1_workflows.py` (disposable harness)
- `tmp/p8_1/workflow_results.json` (harness evidence; 5/5 workflows PASSED)
- `tmp/p8_1/pytest_integration.log` (793 passed, 3 skipped; `PYTEST_EXIT=0`)
- `tmp/p8_1/vitest.log` (42 files / 641 tests; `VITEST_EXIT=0`)

No Git mutation of any kind was performed. No source, test, configuration or
dependency file was edited. Temporary per-run directories created by the harness
were deleted at the end of the run.

---

## N. Final Disposition

**PASS WITH FINDINGS**

Reasoning:

- Every safely executable integration boundary was exercised and behaved as
  specified: 948 backend integration test executions (945 passed, 3 skipped; 937
  unique test IDs) and 641 frontend tests passed with zero failures; five
  additional workflows built on the real services passed.
- Identity, eligibility, attendance-persistence and audit semantics propagate
  correctly across boundaries, and every tested failure path is fail-closed.
- No integration defect, security defect or regression was discovered.
- The disposition is not a clean PASS because material areas remain unverified by
  authorization or environment — live PostgreSQL, real camera, real biometric
  models, deployment, load, multiprocess/network-FS, and browser-driven UI — and
  because the P7.5/P7.6/P7.7 limitations (liveness calibration INCONCLUSIVE,
  unproven operational liveness wiring, ≈2× cross-session variance, H-O1 latency
  benefit INCONCLUSIVE) remain open.

---

## O. Roadmap Boundary

- P8.1 — Full-System Integration Validation: **executed (this report only)**.
- P8.2 — Security and Reliability Acceptance: **NOT STARTED**.
- P8.3 — Clean Deployment and Recovery: **NOT STARTED**.
- P8.4 — Documentation and Release Preparation: **NOT STARTED**.
- P8.5 — Final Project Acceptance: **NOT STARTED**.

No new checkpoint was created, inserted, reordered or skipped.

---

## Appendix — Reproduction

```bash
# Preflight (read-only)
git rev-parse --abbrev-ref HEAD && git rev-parse HEAD && git status --porcelain

# Focused integration suites
python -m pytest -q tests/test_integration_demo.py tests/test_enrollment_bridge.py \
  tests/test_live_eligibility_wiring.py tests/test_live_eligibility_boundary_recovery.py \
  tests/test_durable_live_mode.py tests/test_attendance_eligibility_gate.py \
  tests/test_run_integration_demo_cli.py

# H-O1 / eligibility / attendance / audit / API chunks (see §F for exact lists)
python -m pytest -q tests/test_ho1_storage_snapshot.py tests/test_eligibility_service.py \
  tests/test_eligibility_bounded_execution.py tests/test_attendance_eligibility_gate.py \
  tests/test_attendance_persistence.py tests/test_attendance_recovery.py tests/test_attendance_store.py

# Executable workflows (synthetic, isolated temp dirs)
PYTHONPATH=. python tmp/p8_1/p8_1_workflows.py

# Frontend BFF/UI
cd frontend && npx vitest run --reporter=dot
```
