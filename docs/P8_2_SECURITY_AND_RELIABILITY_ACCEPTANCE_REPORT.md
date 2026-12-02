# P8.2 — Security and Reliability Acceptance Report

**Checkpoint:** P8.2 — Security and Reliability Acceptance
**Repository:** `21Oli/AI-Powered-Visual-Attendance-System`
**Branch:** `main`
**Authorized baseline:** `e7ffd1a7bb31cb41fb47b8950691e03991b61f47`
**Date:** 2026-12-02
**Disposition:** **PASS WITH FINDINGS**

Evidence labels used: **VERIFIED FROM SOURCE**, **VERIFIED BY PRIOR TEST EVIDENCE**, **COLLECTION ONLY**, **VERIFIED BY EXECUTED TESTS**, **VERIFIED BY EXECUTED PROBE (IN-PROCESS)**, **NOT VERIFIED**, **NOT TESTED**, **BLOCKED**.

---

## A. Executive summary

P8.2 executed the owner-approved security and reliability validation plan against baseline commit `e7ffd1a7bb31cb41fb47b8950691e03991b61f47` (P8.1, PASS WITH FINDINGS).

- 2,574 authorized backend test executions in ten synchronous chunks: **2,569 passed, 5 skipped, 0 failed, 0 errors**.
- 111 frontend BFF tests executed from the locally installed Vitest 5.1.0: **111 passed**.
- In-process CORS probe: **PASSED** — no `access-control-*` header on health, unauthenticated, permission-denied or OPTIONS responses; no database connection attempted.
- Fail-closed traceability for `AUDIT_UNAVAILABLE`, `AUDIT_RESULT_UNCERTAIN` and `DATABASE_OUTCOME_UNKNOWN`: **all three mapped to executed, passing node IDs**.
- No product security defect was found in executed scope. Two procedural findings (interpreter selection, collection-count semantics) and one informational observation (transitive OpenCV import) are recorded.

Disposition is **PASS WITH FINDINGS** rather than PASS because unverified areas remain by authorization and environment (live PostgreSQL, real camera/model inference, liveness calibration, deployment-level CORS/TLS/proxy, OS lock behaviour), and because five platform-conditional skips were observed.

---

## B. Repository integrity

| Item | Initial | Final |
|---|---|---|
| Branch | `main` | `main` |
| `HEAD` | `e7ffd1a7bb31cb41fb47b8950691e03991b61f47` | unchanged |
| `origin/main` | `e7ffd1a7bb31cb41fb47b8950691e03991b61f47` | unchanged |
| Working tree | clean | clean apart from the untracked P8.2 artifacts below |
| `git diff HEAD` | empty | empty |
| P8.1 report blob | `9b0b4d0c7…` = `HEAD:docs/…` | unchanged |

Remote: `https://github.com/21Oli/AI-Powered-Visual-Attendance-System.git`; directory name has no `-v2` suffix. No Git mutation of any kind was performed.

---

## C. Safety and isolation

| Check | Result |
|---|---|
| Output-directory gate | `tmp/p8_2` absent at start (`FREE`), created with `mkdir tmp/p8_2` after all gates |
| Isolation preflight | `ISOLATION OK` (exit 0): both DSNs absent, tier-2 opt-in absent, `PYTHON_DOTENV_DISABLED=1`, `load_dotenv()` → `False`, child process reported `CHILD OK` |
| DSN handling | only key presence checked; no value read, printed or compared |
| Database | no connection, no PostgreSQL start, no migration, no port probe; Tier-2 opt-in unset for every chunk |
| Real data | `data/` never enumerated, read or written |
| Camera/models | not accessed; no model inference executed |
| Isolation prefix | applied to every backend chunk and the probe |

The database-connection guard in the probe (`src.db.open_connection` and `psycopg.connect` replaced with raising stubs) **did not fire**.

---

## D. Backend results

| Chunk | Files | Collected | Passed | Skipped | Failed | Errors | Exit | Duration |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| C1 (attempt 1) | 7 | 1 | 0 | 0 | 0 | 1 | 2 | 5.10 s |
| C1 (corrected interpreter) | 7 | 190 | 190 | 0 | 0 | 0 | 0 | 2.65 s |
| C2 | 6 | 253 | 253 | 0 | 0 | 0 | 0 | 5.67 s |
| C3 | 7 | 310 | 310 | 0 | 0 | 0 | 0 | 16.89 s |
| C4 | 5 | 285 | 285 | 0 | 0 | 0 | 0 | 4.12 s |
| C5 | 4 | 223 | 223 | 0 | 0 | 0 | 0 | 10.34 s |
| C6 | 5 | 285 | 285 | 0 | 0 | 0 | 0 | 5.72 s |
| C7 | 7 | 294 | 293 | 1 | 0 | 0 | 0 | 29.51 s |
| C8 | 2 | 335 | 335 | 0 | 0 | 0 | 0 | 1.33 s |
| C9 | 2 | 92 | 92 | 0 | 0 | 0 | 0 | 10.13 s |
| C10 | 5 | 307 | 303 | 4 | 0 | 0 | 0 | 28.86 s |
| **Total** | **50** | **2,574** | **2,569** | **5** | **0** | **0** | 0 | — |

Reconciliation: JUnit XML for C1b–C10 reports `tests=2574`, `failures=0`, `errors=0`, `skipped=5`; the preserved `C1.xml` (attempt 1) holds the single collection error and is not part of the 2,574.

**C1 attempt 1 (preserved):** `ERROR tests/test_password.py` — `ModuleNotFoundError: No module named 'argon2'`. Cause: the ambient `python` on PATH is the global 3.14 interpreter, not the project venv; `requirements.txt` pins `argon2-cffi==25.1.0` and `.venv` has it (25.1.0). Re-run with `.venv/Scripts/python.exe` passed 190/190. No product defect; no test or dependency changed.

**Skips (all platform-conditional):**

| Node | Reason |
|---|---|
| `tests.test_audit_archive::test_archive_symlink_is_refused` | symlink creation not permitted on this platform |
| `tests.test_employee_export.TestSymlinkRefusal::test_symlinked_employee_directory_refused` | platform cannot create symlinks |
| `tests.test_employee_export.TestSymlinkRefusal::test_symlinked_manifest_refused` | platform cannot create symlinks |
| `tests.test_employee_export.TestSymlinkRefusal::test_symlinked_manifest_root_refused` | platform cannot create symlinks |
| `tests.test_employee_export.TestOutputProtection::test_output_permissions_are_owner_only` | POSIX permission bits only |

The plan predicted one C10 skip; four were observed (three symlink tests plus the POSIX-permission test) and one in C7. All are explicit `skipif` platform guards, none masks a Windows-relevant assertion; nothing was absorbed silently.

---

## E. Frontend results

- Executable: `frontend/node_modules/.bin/vitest` (verified executable; `vitest/5.1.0 win32-x64 node-v24.21.0`). No `npx`, no download, no lockfile change.
- Command: `./node_modules/.bin/vitest run tests/proxy.test.ts tests/auth-bff.test.ts tests/auth-security.test.tsx tests/authz-errors.test.tsx --reporter=verbose`.
- Result: **4 files passed, 111 tests passed, 0 failed**, exit 0, 8.19 s.
- Per file: `proxy.test.ts` 92, `auth-bff.test.ts` 8, `auth-security.test.tsx` 4, `authz-errors.test.tsx` 7.
- Collection reported 76 because `vitest list` prints unexpanded parameterized titles (`$method /$path`); execution expands them to 111. Execution result is authoritative (F-P82-02).
- All upstream HTTP is mocked (`vi.stubGlobal("fetch", fetchMock)`); no backend or server was started.

---

## F. CORS probe (in-process only)

Implementation: `tmp/p8_2/cors_probe.py`. `starlette.testclient` requires `httpx2`, which is not installed and was not added; the probe therefore invokes the real ASGI application directly with a hand-built scope — same in-process code path, no socket, no server, no dependency change.

| Case | Request | Status | Headers observed |
|---|---|---:|---|
| H1 | `GET /api/v1/health` | 200 | `content-length`, `content-type`, `x-request-id` |
| H2 | `GET /api/v1/employees` unauthenticated | 401 | `content-length`, `content-type`, `x-request-id` |
| H3 | `POST /api/v1/employees` as Operator with trusted Origin | 403 (`PERMISSION_DENIED`) | `content-length`, `content-type`, `x-request-id` |
| H4 | `OPTIONS /api/v1/health` with Origin/preflight headers | 405 | `content-length`, `content-type`, `x-request-id` |

- Case-insensitive inspection of every header name/value: **no `access-control-*` header on any response**.
- Database guards: `src.db.open_connection` and `psycopg.connect` replaced with raising stubs — **fired: False**. DSN keys asserted absent before app construction.
- Filesystem: `tempfile.mkdtemp(prefix="p8_2_cors_")` under the OS temp root (2 paths created), asserted outside the repository; nothing written to `data/` or `reports/`.
- Banned modules: `cv2` is loaded transitively by the application import graph (see F-P82-03); `mediapipe`, `onnxruntime`, `insightface` are not.
- Result: **PASSED (in-process only)**, exit 0.

**Limit:** this establishes in-process response behaviour only. Reverse-proxy, web-server, TLS, forwarded-header and deployment-level CORS behaviour remain **NOT TESTED**. Absence of `CORSMiddleware`/`allow_origins` in source is `VERIFIED FROM SOURCE` as an implementation fact, not a deployment security conclusion.

---

## G. Fail-closed traceability

| Error code | Test file | Exact node ID | Chunk | Result |
|---|---|---|---|---|
| `AUDIT_UNAVAILABLE` | `tests/test_audit_failure_regression.py` | `test_intent_failure_blocks_the_mutation_before_business[employee_create]`, `[…employee_update]`, `[…employee_deactivate]`, `[…attendance_checkout]` | C7 | passed |
| `AUDIT_UNAVAILABLE` | `tests/test_audit_service.py` | `test_writer_unavailable_before_append_maps_to_audit_unavailable` | C7 | passed |
| `AUDIT_UNAVAILABLE` | `tests/test_api_audit.py` | `test_restricted_subsystem_blocks_every_mutation_before_business` | C9 | passed |
| `AUDIT_UNAVAILABLE` | `tests/test_api_audit.py` | `test_unrepresentable_target_is_refused_before_business` | C9 | passed |
| `AUDIT_RESULT_UNCERTAIN` | `tests/test_api_audit.py` | `test_applied_mutation_result_failure_returns_audit_result_uncertain` | C9 | passed |
| `AUDIT_RESULT_UNCERTAIN` | `tests/test_audit_service.py` | `test_result_failure_after_applied_mutation_is_uncertain` | C7 | passed |
| `AUDIT_RESULT_UNCERTAIN` | `tests/test_audit_failure_regression.py` | `test_failed_result_leaves_a_durable_intent_and_refuses_later_writes` | C7 | passed |
| `DATABASE_OUTCOME_UNKNOWN` | `tests/test_api_audit.py` | `test_create_unknown_database_outcome_records_uncertain` | C9 | passed |
| `DATABASE_OUTCOME_UNKNOWN` | `tests/test_audit_service.py` | `test_unknown_outcome_records_uncertain` | C7 | passed |

Each node asserts the specific sanitized code or `AuditReasonCode`/`AuditOutcome` value (equality assertions on the response envelope or the service result), and each confirms the mutation is blocked before business work (`AUDIT_UNAVAILABLE`) or marked uncertain after an applied mutation (`AUDIT_RESULT_UNCERTAIN`, `DATABASE_OUTCOME_UNKNOWN`). Source-level behaviour is `VERIFIED FROM SOURCE`; the mapping above is `VERIFIED BY EXECUTED TESTS`.

### G.1 Clarification — subsequent-write refusal in Node 3

`tests/test_audit_failure_regression.py::test_failed_result_leaves_a_durable_intent_and_refuses_later_writes`, read against the committed test source (read-only; the test was not modified), verifies beyond the node name listed in the table above:

- the durable record left behind is the intent: `records[0].reason_code is AuditReasonCode.AWAITING_RESULT`, with `correlation_id is None`;
- if a second record exists, its `correlation_id` equals the intent's `audit_id`;
- the intent-only journal verifies successfully: `verify(...)` returns `verify_cli.EXIT_OK`;
- the journal bytes are captured (`durable = journal_path(tmp_path).read_bytes()`) **before** a subsequent mutation;
- a subsequent `create_employee(app)` returns **HTTP 503**;
- the journal bytes are **identical** after the refused operation (`journal_path(tmp_path).read_bytes() == durable`);
- `len(employees.calls) == 1`, proving no second business mutation occurred.

This test therefore explicitly verifies **refusal of a subsequent write** and that the refused write **does not modify the journal**.

Per-test attribution of the three `AUDIT_RESULT_UNCERTAIN` nodes — each assertion belongs only to the test that actually contains it:

| Node | Assertions present in that test |
|---|---|
| `tests/test_api_audit.py::test_applied_mutation_result_failure_returns_audit_result_uncertain` | HTTP 503; exact `error` envelope `{code: "AUDIT_RESULT_UNCERTAIN", message: "…Do not retry blindly."}`; subsystem state `ready`; exactly one business call and no automatic retry |
| `tests/test_audit_service.py::test_result_failure_after_applied_mutation_is_uncertain` | `AuditResultUncertainError` with `code == AUDIT_RESULT_UNCERTAIN_CODE`; message contains "may have been applied" and not the journal filename; **writer state `POISONED`**; `last_sequence == 1` |
| `tests/test_audit_failure_regression.py::test_failed_result_leaves_a_durable_intent_and_refuses_later_writes` | HTTP 503 and code; "Do not retry blindly" message; single business call; durable intent `AWAITING_RESULT`; intent-only journal verifies `EXIT_OK`; subsequent write refused with unchanged journal bytes and one business call |

Writer poisoning (`journal_writer.state.name == "POISONED"`) is asserted **only** by the service-level node; the other two assert the API envelope and the durable/refusal behaviour instead.

`tests/test_api_guard.py` (20 tests) was **excluded**, so its real-Uvicorn-on-loopback and subprocess kill/reap behaviour is **NOT TESTED** in P8.2.

---

## H. Security and reliability coverage

| Area | Evidence |
|---|---|
| Authentication | Executed: cookie-only principal, uniform 401, malformed/unknown/expired/revoked equivalence, no identity from body/query/header (C2, C3) |
| RBAC | Executed: closed role→permission matrix, fail-closed on unknown role, 403 sanitized (C2) |
| Sessions & cookies | Executed: 8 h idle / 12 h absolute, non-extendable, revoke one/all, HttpOnly/SameSite/Path/Secure attributes (C1) |
| Origin/CSRF | Executed: strict origin parse, exact allowlist, empty allowlist fails closed, mutations guarded (C3) |
| Login throttling | Executed: 5 attempts/window/normalized username, reservation prevents concurrency bypass, process-local (C1, C3) |
| BFF restrictions | Executed: allowlist-only routes/methods, ID traversal rejection, query restrictions, cookie/Origin forwarding flags, body cap, timeout, error passthrough (F1) |
| API error handling | Executed: sanitized envelopes, `X-Request-ID`, no DSN/path/traceback leakage; probe confirms response header set (C2, C3, C5, C9, probe) |
| Attendance persistence/recovery | Executed: append-only journal, corrupt/unreadable handling, uncertain outcomes, recovery boundaries (C6) |
| Audit integrity | Executed: hash chain, sequence/manifest, rotation/archive, detection without repair, restricted mode (C7, C8, C9) |
| Employee data privacy | Executed: export/import validation, symlink refusal (platform-skipped), permission guards, log privacy (C10) |
| Database isolation | Executed: guard fail-closed reasons, DSN identity normalization, no driver import in offline paths, withdrawn DSNs in process env (C4, probe) |

Claims are limited to source inspection and the executed evidence above; no deployment-level claim is made.

---

## I. Exclusions and limitations

**Excluded (not executed):**
- `tests/test_api_guard.py` — 20 tests; real Uvicorn on `127.0.0.1`, subprocess spawn/kill.
- `tests/test_tier2_*.py`, `tests/test_migration_v002.py`, `tests/test_apply_v002_owner_script.py` — infrastructure and DSN required.
- Camera, model inference and liveness-calibration tests (`test_camera.py`, `test_face_*`, `test_liveness*.py`, `test_yunet_model_download.py`).
- `data/` contents; deployment, TLS, reverse-proxy and load testing.

**Carried-forward limitations (unchanged):** F-P7414R-01/02/03 open; F-P748-04 deferred; corrupt-record availability limitation open; liveness calibration INCONCLUSIVE; liveness configuration not operationally wired; cross-session performance variance unresolved; camera/p99 unmeasured; H-O1 end-to-end latency INCONCLUSIVE; rate limiting process-local; deployment CORS untested; dotenv isolation depends on installed `python-dotenv` behaviour and must be re-verified after dependency changes.

---

## J. Findings

| ID | Severity | Description | Evidence | Impact | Scope | Disposition |
|---|---|---|---|---|---|---|
| F-P82-01 | Low (procedural) | First C1 invocation used the ambient global `python` (no `argon2`) instead of the project venv, producing a collection error (exit 2) | `C1.xml`, `C1b.xml`, `requirements.txt` pin `argon2-cffi==25.1.0`, venv 25.1.0 | Validation artifact only; no product impact | Execution procedure | CLOSED — corrected interpreter; documented for reproducibility |
| F-P82-02 | Low (evidence) | `vitest list` reported 76 while execution ran 111; parameterized titles are unexpanded in list output | `F1.log`, per-file counts 92/8/4/7 | Plan's collection figure understated execution count; no test changed | Evidence methodology | ACCEPTED — execution result authoritative; recorded |
| F-P82-03 | Informational | Importing `src.api` transitively loads OpenCV (`cv2`) even though the probe never invokes camera or model code | probe log `[banned modules loaded] ['cv2']` | Heavier native import surface in the API process; not a vulnerability | Import graph | OPEN (informational) — no startup-time measurement performed |

No product security or reliability defect was identified in executed scope.

---

## K. Final acceptance decision

**PASS WITH FINDINGS**

Rationale: every authorized backend chunk and the frontend subset executed with zero failures; isolation gates held; no database connection, real data access or external service contact occurred; all three fail-closed codes are evidenced by passing tests; the CORS probe shows no application-level `access-control-*` headers in process. The decision is not a clean PASS because five platform skips were observed, three procedural/informational findings are recorded, and material areas (deployment CORS/TLS, live PostgreSQL, real biometrics, OS lock behaviour) remain explicitly unverified.

---

## L. Artifact inventory

Under `tmp/p8_2/`:

- `C1.xml` — preserved first C1 attempt (collection error, 1 error)
- `C1b.log`, `C1b.xml` — corrected C1 (190 passed)
- `C2.log`, `C2.xml` … `C10.log`, `C10.xml` — remaining chunks
- `F1.log` — frontend BFF run (111 passed)
- `cors_probe.py` — probe source
- `cors_probe.log` — first probe attempt (`httpx2` unavailable, exit 1)
- `cors_probe2.log` — successful probe run (exit 0)

Documentation: `docs/P8_2_SECURITY_AND_RELIABILITY_ACCEPTANCE_REPORT.md` (this report).

No artifact was deleted or overwritten.

---

## M. Final integrity statement

Branch `main`, `HEAD` `e7ffd1a7bb31cb41fb47b8950691e03991b61f47`, `origin/main` unchanged. No source, test, configuration, dependency, `.env` or lockfile was modified; `git diff HEAD` is empty and the only new paths are this report and `tmp/p8_2/`. No Git mutation, no commit, no push. `data/` untouched. P8.1 report and harness preserved. **P8.3–P8.5 NOT STARTED.**
