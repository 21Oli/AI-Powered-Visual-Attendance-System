# Phase 7.4.13 — Eligibility Failure Recovery and Bounded Execution Remediation Report

**Checkpoint:** P7.4.13 — authorized remediation of the three High findings from P7.4.12
**Report status:** implementation + tests complete; **owner review required**.
**Verdict:** `PASS WITH FINDINGS` — two High findings are remediated and verified at source and test level; the residual driver-side guarantee in F-P7412-03 is **not** established here and is not established by any test in this checkpoint.

Nothing in this checkpoint connects to a real PostgreSQL server, opens a camera, loads biometric data, or is committed to Git. Every runtime statement below comes from an offline test run on this machine.

---

## 1. Report identity, scope and authorization boundary

| Field | Value |
|---|---|
| Checkpoint | P7.4.13 |
| Inputs | P7.4.12 audit report (findings F-P7412-01 … F-P7412-10) and the owner's P7.4.13 authorization |
| Repository | `AI-Powered-Visual-Attendance-System`, branch `main` |
| HEAD at start and end | `9f5d759d88f78ed144764b2a512157c8517d924f` |
| Interpreter | `./.venv/Scripts/python.exe` (Python 3.14.7) |
| Host | Windows 11, Git Bash |
| Git operations performed | `status`, `show`, `config` (read-only). No `add`, `commit`, `push`, `switch`, `reset`, `stash`, `clean`, `rebase`, `amend`. |

**In scope:** the three High findings (F-P7412-01, -02, -03) plus the directly related Medium/Low findings that share the same code paths (F-P7412-04, -05, -06, -07, -08), their tests, and this report.

**Explicitly out of scope (unchanged by this checkpoint):** F-P7412-09 (injection seams have no runtime guard), F-P7412-10 (permissive doubles in non-live tooling), F-P7411-01/-02/-03 (timeout-range owner decision and its dependants), the pre-existing failure `test_provision_negative_schema_cases.py::test_cli_refuses_a_wrong_target_before_connecting` (F-21 / OD-09), every earlier report, and any numeric timeout change.

**Authorized test seams reused:** `run_live(eligibility=...)`, `AttendanceQueryService(store, active_status=...)`, `EligibilityService(..., max_concurrent=...)`, `db.open_connection(..., connect_timeout=..., statement_timeout_ms=...)`, `monkeypatch`. No production seam was widened for test convenience.

---

## 2. Owner-approved policy restated (unchanged)

These were the constraints the remediation had to fit, and they were not renegotiated:

1. PostgreSQL `employee.is_active` is the **sole** current active-status authority at both boundaries.
2. The local manifest is never a fallback for eligibility, at any boundary, in any failure mode.
3. Missing employee → ineligible. Database error / timeout / exhaustion → fail closed.
4. No retries. No cross-call caching of eligibility. Snapshots are call-scoped.
5. Eligibility is checked at recognition **and** again immediately before the attendance mutation.
6. Mid-run failure policy at **both** boundaries: reject the frame, reset temporal *and* liveness evidence, continue the loop, print one sanitized warning, create no recognition and no attendance for that frame, no retry, no manifest fallback, and require fresh evidence afterwards.
7. Approved timeouts stand as-is: connect 2 s, statement 250 ms, total 3 s. **No numeric timeout bound was invented, tightened or loosened.**

A single deliberate addition, recorded here because it is new code and not in the original list: *bounded concurrent lookups* defaults to **1**. That is a **count**, not a timeout, and it takes its value from the approved property ("at most one connection and one statement per decision, and no accumulation across failures") rather than from a new time budget.

---

## 3. Preflight evidence

| Check | Result |
|---|---|
| Current branch | `main` |
| HEAD | `9f5d759d88f78ed144764b2a512157c8517d924f` |
| Staged files | 0 |
| Modified files | 14 |
| Untracked files | 9 |
| P7.4.12 report SHA-256 | `7b43a3e7…378c` — matches the recorded value |
| P7.4.11 report SHA-256 | `6c3b959a…2e4c` — matches the recorded value |
| P7.4.10b / P7.4.10c reports | `eb0bd732…9a8` / `f062f640…96d` — match |
| Baseline source hashes | All 22 P7.4.11 files matched the values recorded in the P7.4.12 preflight table, so the pre-edit hashes in §14 are the P7.4.12-recorded values |
| PostgreSQL contacted | no |
| Camera opened | no |
| Package installed | no |

The pre-edit hashes of `src/api.py` and `tests/test_api_endpoints.py` were not in the P7.4.12 table because those two files were clean at `HEAD`; their pre-edit hashes were therefore taken from `git show HEAD:<path>`, and the method was validated against an unmodified control file (`src/config.py`), whose `git show` hash matched its working-tree hash byte for byte.

---

## 4. Executive summary

The escape path was real and is closed. At the attendance boundary the live loop previously performed its eligibility revalidation **outside** the recovery handler, so an outage that began between the recognition gate and the mutation boundary terminated the session (F-P7412-01). The handler now wraps the entire quality-accepted frame decision, and it invalidates both evidence stores before continuing.

The lookup mechanism is now bounded by construction rather than by expectation: one non-blocking capacity slot, owned by the worker and released only when the worker (and therefore its connection scope) has finished, with a per-request mailbox whose deadline is judged by the worker's own completion instant on one monotonic clock. A late result can no longer authorize anything, and an expired request can no longer be written to.

The operator check-out boundary no longer trusts the request-scoped `Employee` row: the service cannot be constructed without an authoritative source, and the value it consults is read immediately before the mutation.

What this checkpoint does **not** establish: that a statement which outlives its 250 ms bound actually stops executing on the server. That requires the driver and a real server; it is documented in §8 and §16 as `NOT VERIFIED`, and the optional caller-side `Connection.cancel()` remains unimplemented because it is new database runtime behaviour that the owner has not approved.

---

## 5. Findings register

Severity is the P7.4.12 severity. **No finding was silently downgraded**: every severity below is unchanged, and where an item is only partly addressed its status says so explicitly.

| ID | Severity (unchanged) | Title | Status after P7.4.13 | Evidence class |
|---|---|---|---|---|
| F-P7412-01 | High | Mid-run eligibility failure at the attendance boundary aborts the live session | **REMEDIATED** | `VERIFIED` by test (both boundaries, real engine + real journal) |
| F-P7412-02 | High | Eligibility lookup workers are not cancelled and are not bounded | **REMEDIATED** (application side) | `VERIFIED` by test |
| F-P7412-03 | High | A database connection can outlive the 3 s budget; the operation is never cancelled | **PARTIALLY REMEDIATED — OPEN** | count/lifecycle `VERIFIED`; real-cancellation timing `NOT VERIFIED` |
| F-P7412-04 | Medium | Operator/API boundary revalidation reuses a request-scoped row | **REMEDIATED** | `VERIFIED` by test (stale row cannot authorize; no append) |
| F-P7412-05 | Medium | A lookup that finishes after its deadline can still be accepted | **REMEDIATED** | `VERIFIED` by test (boundary case at, before, after) |
| F-P7412-06 | Low | The measured duration is never compared with the budget | **REMEDIATED** | `VERIFIED` by test |
| F-P7412-07 | Low | `BaseException` is swallowed in the worker; abandoned-worker failures are unobservable | **REMEDIATED** | `VERIFIED` by test (typed, sanitized, logged by type only) |
| F-P7412-08 | Low | Conninfo fidelity: `options` is replaced; sub-second connect bounds cannot be honoured | **REMEDIATED** | `VERIFIED` by test |
| F-P7412-09 | Low | Injection seams have no runtime guard | **OPEN (unchanged, out of scope)** | source observation only |
| F-P7412-10 | Low | Permissive doubles remain in non-live tooling | **OPEN (unchanged, out of scope)** | source observation only |
| F-21 / OD-09 | High, pre-existing | `test_cli_refuses_a_wrong_target_before_connecting` fails | **OPEN (untouched)** | failing test, unmodified |

---

## 6. Workstream A — attendance-boundary recovery (F-P7412-01)

### 6.1 The defect

In `run_live`, the recognition gate was inside `except EligibilityUnavailable:`, but the attendance call was outside it:

```
… frame accepted → recognition (EligibilityUnavailable handled) →
  liveness → verifier → attendance.update(...)   ← exception escaped here
```

A failure that began between the two gates therefore escaped the handler, propagated out of `run_live`, and terminated the session — the opposite of the approved "reject the frame, reset, continue" policy. P7.4.12 proved it with a live probe.

### 6.2 The change (`src/integration_demo.py`)

* The single `try` now encloses the **entire** quality-accepted frame decision: recognition, liveness gating, temporal verification, the verifier's result handling, attendance **and** durable attendance processing, and the unknown-face reporting path.
* One handler, `except EligibilityUnavailable as exc:`, calls the new helper `_recover_eligibility_failure(...)`.
* The helper: resets the temporal verifier, resets the liveness evidence (`liveness.reset()` when the stage exists), prints exactly one sanitized line, increments the outage counter, and returns `None` so the loop's `last_liveness_track` is cleared — a subsequent frame can never reuse the failed frame's window as liveness evidence.
* There is no `continue`; the window still updates for the frame that was read, so the loop's timing behaviour is unchanged.
* If the reset itself fails, the helper prints a second sanitized line and **re-raises**: continuing with evidence that could not be invalidated is exactly the failure the policy forbids.

No retry is attempted; the failed frame produces no recognition output and no attendance event.

### 6.3 Proof

`tests/test_live_eligibility_boundary_recovery.py` (5 tests) drives the real `run_live` with the real `AttendanceEngine` and a real temporary `AttendanceEventStore`:

* `test_boundary_failure_resets_evidence_and_the_loop_continues` — the injected authority raises at the mutation boundary only; the session processes all 3 frames, asks the boundary exactly once (no retry), resets the verifier once, and the journal authority contains **zero** events. The printed line is asserted to contain the sanitized wording and **none** of: the DSN, the password, the employee ID.
* `test_boundary_failure_invalidates_liveness_evidence_too` — with the liveness stage present, the same failure produces exactly one liveness reset and one verifier reset.
* `test_durable_processing_failure_recovers_the_same_way` — the durable boundary (`DurableAttendanceService.process`) is inside the handler: attempted once, session continues, verifier reset once.
* `test_reset_failure_terminates_instead_of_continuing_on_stale_evidence` — a verifier whose `reset()` raises makes `run_live` propagate: only one frame was read, no attendance was attempted, the two sanitized lines are present and the failure text is absent.
* `test_no_attendance_side_effect_survives_a_recognition_failure` — the recognition boundary keeps the P7.4.11 guarantees (frame rejected, session continues, no attendance).

`VERIFIED` (offline, source and behaviour). Not verified: the same behaviour against a real database outage — `NOT AUTHORIZED` in this checkpoint (§15).

---

## 7. Workstream B — bounded lookup execution (F-P7412-02, -05, -06, -07)

### 7.1 Design actually implemented (`src/eligibility.py`)

* `DEFAULT_MAX_CONCURRENT_LOOKUPS = 1`; `EligibilityService` takes a keyword-only `max_concurrent` (validated positive `int`, exposed as a read-only property). The bound is **explicit and configurable**, not smuggled in as a timeout.
* Capacity is one `threading.BoundedSemaphore(max_concurrent)`, acquired **non-blocking before any work starts**. Exhaustion raises the typed `EligibilityUnavailable` immediately — no queue, no second thread, no wait — with a warning that names only the count.
* The capacity slot belongs to the **worker**, not the caller. It is released in the worker's `finally`, after the reader has returned (and therefore after its connection scope closed). A caller that gives up never frees it; that asymmetry is the whole point: freeing capacity while the operation may still be running is how unbounded operations accumulate.
* `_LookupRequest` replaces the shared `outcome` dict: `publish_result` / `publish_error` / `mark_finished` under a lock, `expire()` to make later publications no-ops, `snapshot()` for one consistent read.
* `_run` catches `BaseException`, records it as a typed failure, and logs **only** `type(exc).__name__` at debug level — never the message (F-P7412-07). It is neither swallowed nor re-raised into a daemon thread.
* The caller joins with `max(0.0, deadline - monotonic())`, then decides on `finished_at is None or finished_at > deadline`. `finished_at` is stamped by the worker on the same monotonic clock **before** the slot is released. A completion exactly at the deadline is accepted (`<=`), which is the documented boundary semantic. The `is_alive()` race (F-P7412-05) no longer exists because liveness of the thread is never consulted.
* On rejection the request is expired **before** the exception is raised, so an overrunning worker's later publication cannot be observed by anything, and `last_lookup_seconds` is set only from an accepted completion (F-P7412-06).
* Thread-start failure releases the slot and raises the typed outage — no capacity is leaked on that path.

### 7.2 What is guaranteed now

| Property | Status |
|---|---|
| At most 1 lookup in flight, ever | `VERIFIED` by test (a stuck lookup blocks the second call; ten further callers are refused, reader call count stays 1) |
| Repeated timed-out lookups do not accumulate workers or threads | `VERIFIED` by test (five sequential overruns: one attempt, one worker, threads return to zero) |
| A timed-out request never accepts a later result | `VERIFIED` by test (late publication is a no-op; the caller already raised) |
| A result finishing after the budget is rejected even though it arrived | `VERIFIED` by test |
| A result finishing exactly at the budget is accepted | `VERIFIED` by test |
| A worker exception becomes a typed outage, not a hang or a permissive result | `VERIFIED` by test (queued failure surfaces as `EligibilityUnavailable`) |
| The connection is closed by its owner on success, error and timeout paths | `VERIFIED` by test (fake connection records `close` on all three) |
| Read-only enforcement is preserved | `VERIFIED` by test |
| A lookup starting after the caller gave up cannot free a slot held by another | `VERIFIED` by test (the worker owns the release) |

### 7.3 What is not guaranteed

* **Cancellation.** A statement already executing is not interrupted by this design; it ends when the server honours `statement_timeout` or when the operation completes. Bounding *how many* can be outstanding is a real and testable guarantee; bounding *how long* one may run on the server is not established here (§8).
* Nothing in this checkpoint was measured against a real server, so wall-clock durations of a real 250 ms/3 s budget are `NOT VERIFIED`.

---

## 8. Workstream C — connection and deadline lifecycle (F-P7412-03)

### 8.1 What changed

Nothing in `src/db_employee_repository.py`'s connection scope was rewritten — it already closed the connection on every path in a `finally` (verified in P7.4.12). The lifecycle defect was that **nothing bounded how many of those scopes could be outstanding at once**, and that the caller's return was unrelated to the worker's completion. Both are now addressed structurally by §7:

* concurrency is bounded to 1, so the number of connections a process can have outstanding for eligibility is ≤ 1 at any instant;
* the caller's return is governed by the worker's own completion instant, so a decision is never authorized by a lookup that finished late;
* the connection is closed by the scope that opened it, after the reader returns, regardless of what the caller decided.

### 8.2 What did **not** change, deliberately

`psycopg.Connection.cancel()` was **not** added. The audit proposed it (`F-P7412-03` remediation), but it is new database runtime behaviour: it changes what the process does to a live server connection, and the owner's policy for this checkpoint authorizes remediation of the *lifecycle*, not new driver interactions. Adding it unapproved would also be untestable here (no server).

### 8.3 Honest status

`PARTIALLY REMEDIATED — OPEN`, severity **High, unchanged**. Specifically:

* *count and ownership:* `VERIFIED` by test.
* *time-bounded disposal of an in-flight statement:* `NOT VERIFIED`. With the approved 250 ms `statement_timeout`, the server is expected to abort the statement, and with the 3 s total budget the session is expected to see the failure as a typed outage. Both are properties of libpq and of the server, not of this code, and no test in this checkpoint exercises them.

The owner decides in §18 whether that residual is acceptable or whether caller-side cancellation is authorized as a follow-on.

---

## 9. Workstream D — conninfo fidelity and timeout representability (F-P7412-08)

`src/db.py` previously **replaced** any caller-supplied `options` and silently coerced a sub-second `connect_timeout` to `1`.

* Existing `options` are now preserved and the service's own settings appended, so `search_path`, `application_name` or any other operator setting survives.
* A `connect_timeout` that is not a whole number of seconds ≥ 1 is refused with `ValueError` instead of being silently rounded — a 0.5 s request can no longer become a 1 s (or 0 s) request behind the operator's back.
* A `statement_timeout_ms` below 1 ms is refused with `ValueError`; serializing 0 would **disable** the bound, which is the opposite of the intent.

`VERIFIED` by three tests in `tests/test_eligibility_bounded_execution.py` (`TestConnectionBounds`).

Known limitation, documented rather than hidden: `EligibilityTimeouts` still accepts a sub-second `connect_seconds` structurally, so such a configuration fails at the first lookup (fail-closed, typed) rather than at construction. Moving that validation into `EligibilityTimeouts` would touch an approved validation surface and is left as a proposed follow-on (§18).

---

## 10. Workstream E — operator check-out uses fresh authoritative eligibility (F-P7412-04)

`AttendanceQueryService` previously authorized the mutation with `active_status=lambda ids: {employee.employee_id: employee.is_active} …` — a **request-scoped row** read before the open-session fold and the append.

* `active_status` is now a **required keyword-only constructor argument**, validated as callable at construction. The service cannot be built without an authority, and there is no request-row fallback to fall back to.
* `_operator_engine` passes that argument through; nothing in the request path can substitute a row.
* `build_default_services` opens **one** employee repository and passes `repository.active_status` — the same production authority the recognition path uses. The check-out therefore costs one additional indexed lookup per check-out, read immediately before the mutation.

`VERIFIED` by `tests/test_operator_checkout_freshness.py` (10 tests), all against a real temporary journal:

| Statement | Test |
|---|---|
| A stale `employee_lookup` row saying "active" cannot authorize | `test_a_stale_active_row_cannot_authorize_a_checkout` |
| A fresh "inactive" result blocks the check-out | same test (authority is the only deciding input) |
| A fresh "missing" result blocks the check-out | `test_a_missing_employee_at_the_boundary_blocks_the_checkout` |
| An unavailable authority produces no side effect and is asked once | `test_an_unavailable_authority_has_no_side_effect` |
| The outage propagates unchanged (never re-wrapped, never a business refusal) | same test (identity assertion) |
| A fresh "active" result authorizes exactly one append | `test_a_fresh_active_result_authorizes_exactly_one_append` |
| A deactivation landing between the row read and the boundary is honoured | `test_deactivation_between_the_row_read_and_the_boundary_is_honoured` |
| The service cannot be constructed without an authority | `test_an_authoritative_source_is_required` |
| A non-callable authority is refused | `test_a_non_callable_source_is_refused` |
| Production wiring passes the repository's own bound method | `test_production_composition_passes_the_repository_authority` |

Every "blocked" assertion also asserts that the journal is byte-length-identical to its pre-call state, so "nothing appended" is observed on the persistence authority rather than on a mock.

---

## 11. Related change — HTTP classification of an eligibility outage

`EligibilityUnavailable` is a `RuntimeError`, not a driver-shaped exception, so `_record_unexpected_failure` in `src/api.py` previously classified it by its fall-through branch. It is now classified with the not-applied / 503 branch: the read failed before any mutation, so the mutation audit must record "not applied" and the client must receive the sanitized database-unavailable envelope — not a 500 and not a success.

`VERIFIED` by `test_an_eligibility_outage_is_classified_as_not_applied` (audit recorder receives `not_applied` with 503; the envelope carries the public code and **no** driver detail).

---

## 12. Test evidence

Requirement numbers are not re-quoted: the authorization's §11 list (35 items) is answered below by the guarantee each item describes, and every guarantee that this checkpoint claims is named with the test that demonstrates it. Anything not demonstrated appears in §15/§16 as `NOT VERIFIED` or `OPEN` rather than being inferred.

### 12.1 New test files

| File | Tests | Covers |
|---|---|---|
| `tests/test_eligibility_bounded_execution.py` | 31 | capacity bound, no accumulation, slot ownership, late-result isolation, deadline before/at/after, queued-failure typing, connection closed on success/error/timeout, read-only, conninfo preservation, timeout representability |
| `tests/test_live_eligibility_boundary_recovery.py` | 5 | attendance-boundary recovery, liveness/verifier reset, durable boundary, reset-failure termination, sanitized output, zero journal events, recognition-boundary regression |
| `tests/test_operator_checkout_freshness.py` | 11 | construction gate, stale row, fresh inactive/missing, outage with no side effect, one append on success, mid-request deactivation, production wiring, route classification |

**47 new tests in total**, all collected and executed by the runs in §13.

### 12.2 Existing test files touched

| File | Change | Assertions weakened? |
|---|---|---|
| `tests/test_operator_checkout.py` | `_harness` passes `active_status=` to the now-required constructor argument | no — argument plumbing only |
| `tests/test_api_endpoints.py` | fixture passes `active_status=` for the same reason | no |

No existing test was deleted, skipped, marked xfail, or given a looser assertion. The known failure (F-21 / OD-09) was neither touched nor re-described.

### 12.3 Requirement coverage

| Guarantee | Demonstrated by |
|---|---|
| Both boundaries reset evidence and continue | `test_boundary_failure_resets_evidence_and_the_loop_continues`, `test_no_attendance_side_effect_survives_a_recognition_failure` |
| No recognition / no attendance for a failed frame | same, plus journal-emptiness assertions |
| No retry at either boundary | boundary-authority call count == 1 (both files) |
| No manifest fallback | `_Authority`/`_BoundaryAuthority` are the only eligibility inputs; faulted runs still produce no event |
| Fresh evidence required after a failure | verifier reset + `last_liveness_track` cleared + liveness reset assertions |
| Reset failure terminates instead of continuing | `test_reset_failure_terminates_instead_of_continuing_on_stale_evidence` |
| Sanitized warning only | assertions that DSN, password, employee ID and exception text are absent from stdout/stderr |
| Bounded concurrency, no queue | `test_capacity_is_held_by_the_worker_not_by_the_waiting_caller`, `test_no_unbounded_queue_exists` |
| No worker/thread accumulation | `test_repeated_timeouts_cannot_accumulate_workers` |
| Late result cannot authorize | late-publication and post-deadline groups |
| Deadline boundary semantics | at/before/after group |
| Worker failure is typed, not swallowed | queued-failure group |
| Connection closed on every path | close-on-success/error/timeout group |
| Conninfo fidelity and refused bounds | `TestConnectionBounds` |
| Production check-out authority | `test_production_composition_passes_the_repository_authority` |
| Route classification | `test_an_eligibility_outage_is_classified_as_not_applied` |
| Existing timeout values untouched | source diff: no literal changed in `config`, `db` defaults, or the service default |

### 12.4 Deliberately not used

No `sleep` is the primary means of creating a race: timing is driven by injected clocks and scripted readers, and the only real concurrency is the capacity group (many real threads, outcome decided by the semaphore, not by a delay). No test asserts a wall-clock duration.

---

## 13. Commands executed and exact results

| # | Command | Result |
|---|---|---|
| 1 | `python -m compileall -q src/eligibility.py src/db.py src/api_service.py src/api.py src/integration_demo.py` | exit 0 |
| 2 | `pytest -q tests/test_eligibility_service.py tests/test_attendance_eligibility_gate.py tests/test_live_eligibility_wiring.py tests/test_operator_checkout.py tests/test_api_endpoints.py` | **122 passed** |
| 3 | `pytest -q tests/test_eligibility_bounded_execution.py` | **28 passed** at the time of the run; the file now collects 31 (three conninfo/representability tests were added afterwards and are included in run 7) |
| 4 | `pytest -q tests/test_live_eligibility_boundary_recovery.py` | **5 passed** |
| 5 | `pytest -q tests/test_operator_checkout_freshness.py` | **10 passed** at the time of the run; the file now collects 11 (the route-classification test was added afterwards and is included in run 7) |
| 6 | `pytest -q` over 22 adjacent files (eligibility, attendance, api, live/demo/durable, liveness, db, repository, recognition, enrollment bridge) | **690 passed** (includes all 47 new tests) |
| 7 | `pytest -q` (whole suite) | see below |

Whole-suite result:

```
1 failed, 4401 passed, 43 skipped in 278.49s (0:04:38)
EXIT=1
```

The single failure is `tests/test_provision_negative_schema_cases.py::test_cli_refuses_a_wrong_target_before_connecting` (F-21 / OD-09) — pre-existing, unmodified, and unrelated to this checkpoint. The suite's collected total moved from 4 398 to 4 445, which is exactly the 47 new tests.

Baseline before this checkpoint: **1 failed, 4 354 passed, 43 skipped** — the single failure being F-21 / OD-09 (`tests/test_provision_negative_schema_cases.py::test_cli_refuses_a_wrong_target_before_connecting`), which is pre-existing, out of scope, and unmodified.

Two intermediate failures occurred while authoring the new tests and were fixed by correcting the tests, never by loosening them: an exhausted scripted clock left a teardown warning (clock now repeats its last value), and a fake reader answered absent IDs (now preserves absence, matching the documented batch contract). A third failure was a wrong assumption in my own test (it expected the boundary authority to see a recognition call that is scripted away); the assertion was corrected to the real contract — exactly one boundary call.

---

## 14. File inventory and hashes

| File | Before (SHA-256) | After (SHA-256) | Kind |
|---|---|---|---|
| `src/eligibility.py` | `854590c6f126132d4b950de9829c985472a84563a7520ba7f583740c6ad55973` | `f1fb20430346862d381cf70053ea8b0b3ab6126cbb6fe2072d24b46fcbd05189` | modified |
| `src/db.py` | `576298b10e4ea3747237064408670a6d7ff6bbf2ce7bea2032cdc3fc843c92ea` | `2930529ea4f9da6b85dc54f529201efb8d48149df34896c43f7a6ce3fd9765f2` | modified |
| `src/api_service.py` | `a566959c88eca5bbc060bc894880cb80df782e98d0c84eb8179a34c7d9fe4de4` | `20ff5df014936133b71150a372ead6202fba4172ff5741a2e0e12e44e82a72a0` | modified |
| `src/api.py` | `0b03db3bc3bb648de59b8f8a0fbb7f90209f5a28ef92196e3bc31f3c2899a9e3` (HEAD) | `ca68ac6e86c7dcbd83dd9b6312b2a86d4a450cdb7306a5678bb0d452f0a2eb68` | modified |
| `src/integration_demo.py` | `dcd2b610d50e65295a8d02e9c431669dc2896592e0f5f12d3b3805c7bdc2a150` | `c7d20fc1a4713bf0607e2a7b17f6a9dce1ce6bf70a91e7f025bf4c5f63512090` | modified |
| `tests/test_operator_checkout.py` | `1dfb1a1d6d771e4824b82e2dc105396d7559eb8751b49809244d37aa052acc5e` | `903db34b1d4752c5abbbf519acb52d99251bbb11f93f4eadb67f8276262db0fd` | modified |
| `tests/test_api_endpoints.py` | `3f9e7d56ec906221c65230436dc96ce67dd0f55645863921039f412acd505ddf` (HEAD) | `6ca6226d1779b041ea302f0025d0ab156a696b29f5d3ce2572d55046aee6b3f6` | modified |
| `tests/test_eligibility_bounded_execution.py` | — (new) | `4d62b2797c641a3c05748017acc394e6f4975dadc88e8cfaed941bef4294553a` | new |
| `tests/test_live_eligibility_boundary_recovery.py` | — (new) | `9d21f2a168e9ab554f9880ef187ecbae61f887d255bbcd753ec37bd6b70da101` | new |
| `tests/test_operator_checkout_freshness.py` | — (new) | `a2d4cc6387df34ed48b3b2f278a01d95b0f4c109c9203193296238edc424707b` | new |
| `docs/PHASE7_4_13_…_REPORT.md` | — (new) | `0956bef65adec84e1c89e1b32d39abf2f6aa576271cde543ca035d244452e473` (hashed while §19 still held its placeholder; filling it in is the only later change) | new |

No other file was modified by this checkpoint. The 14 pre-existing modifications and 9 pre-existing untracked files are untouched apart from the two test files listed above (which were already modified before this checkpoint and needed the constructor argument).

---

## 15. Claims classification

| Claim | Class |
|---|---|
| The mid-run failure policy holds at the attendance boundary in source and in executed tests | `VERIFIED` (offline) |
| The mid-run failure policy holds at the attendance boundary against a real PostgreSQL outage | `NOT VERIFIED` — PostgreSQL `NOT AUTHORIZED` |
| At most one eligibility lookup (one connection, one statement) is outstanding at any instant | `VERIFIED` (offline) |
| Repeated timeouts do not accumulate threads or connections | `VERIFIED` (offline; resident-thread count is bounded by the semaphore) |
| A result completing after the budget can never authorize a decision | `VERIFIED` (offline) |
| An in-flight statement stops executing at its 250 ms bound | `NOT VERIFIED` — driver/server behaviour, no server available |
| The connection is closed on success, error and timeout paths | `VERIFIED` (offline, connection-double); real-driver timing `NOT VERIFIED` |
| Caller-side cancellation (`Connection.cancel()`) is used | **NOT IMPLEMENTED** — unapproved new runtime behaviour |
| The operator check-out consults fresh authoritative eligibility | `VERIFIED` (offline, real journal) |
| Production composition wires the repository authority | `VERIFIED` (offline; connection not opened) |
| The approved numeric timeouts are unchanged | `VERIFIED` (source diff) |
| No manifest fallback, no retry, no cross-call cache | `VERIFIED` (source + tests) |
| The live demo still works with a camera | `NOT VERIFIED` — camera `NOT AUTHORIZED` |
| The full suite is green apart from the known F-21 failure | see §13 |

---

## 16. Residual risks and open findings

1. **F-P7412-03 (High, unchanged).** Time-bounded disposal of an in-flight statement is not established by this code; it rests on `statement_timeout` being honoured by the server. The application-side lifecycle (count, ownership, close) is fixed and tested. If the owner wants an application-side guarantee, caller-side cancellation must be authorized and then validated against a real server.
2. **F-P7412-09 (Low, unchanged).** `run_live(eligibility=...)` and `open_postgres_eligibility(connection_opener=...)` still accept arbitrary objects without a runtime type guard. Not reachable from the CLI; documented as a composition seam.
3. **F-P7412-10 (Low, unchanged).** Smoke and benchmark paths still use permissive doubles, so their green result says nothing about eligibility.
4. **`EligibilityTimeouts` still accepts a sub-second `connect_seconds`** structurally; it now fails at connection time with a typed outage rather than being silently rounded. Failing earlier would require changing an approved validation surface.
5. **Fail-closed under load.** With the bound at 1, a second concurrent decision while a lookup is in flight is refused. That is the approved policy (no queue, no retry), but it is a capacity decision the owner should confirm: a single stuck lookup will refuse *all* eligibility decisions for its duration.
6. **One extra lookup per check-out** in production composition. Indexed and read-only; measured only by reasoning, not by benchmark (`NOT VERIFIED`).
7. **F-21 / OD-09** remains open and untouched; the full suite therefore contains exactly one failure, as it did before this checkpoint.

---

## 17. Guarantees provided vs not provided

| Guarantee | Status |
|---|---|
| Sole authority is PostgreSQL `employee.is_active` at both boundaries | provided |
| No manifest fallback, ever | provided |
| Missing → ineligible; error/timeout/exhaustion → fail closed | provided |
| No retries; call-scoped snapshots only | provided |
| Mid-run failure invalidates temporal and liveness evidence at both boundaries | provided |
| Session survives a mid-run outage (unless evidence cannot be invalidated) | provided |
| At most one lookup / one connection outstanding per process | provided |
| Late results cannot authorize anything | provided |
| Sanitized warnings; no identifiers or driver text in operator output or HTTP envelopes | provided |
| Approved numeric timeouts unchanged | provided |
| An in-flight statement is cancelled at its bound | **not provided** (server/driver dependent, `NOT VERIFIED`) |
| Behaviour against a real server | **not established** in this checkpoint |

---

## 18. Owner decision required

Everything authorized for P7.4.13 is implemented, tested offline, and documented. What remains cannot be settled without either new authorization or a real server.

**Recommendation: `PASS WITH FINDINGS`, and authorize P7.4.14 as a *real-PostgreSQL validation* checkpoint (not a code-change checkpoint) with no new behaviour, so that F-P7412-03's timing claims, the 250 ms/3 s budgets under a live server, and the mid-run outage at both boundaries can be measured instead of asserted.** Caller-side `Connection.cancel()` should not be added until that measurement shows the server-side bound is insufficient — adding it now would be unverifiable new behaviour.

Two smaller decisions ride along, and either answer is safe:

* Confirm that refusing a concurrent eligibility decision while one lookup is in flight (bound = 1) is the intended production behaviour, or set a higher `max_concurrent` (count only, no timeout change).
* Decide whether `EligibilityTimeouts` should reject a sub-second `connect_seconds` at construction (a validation-surface change) or keep failing at connection time (current behaviour, fail-closed).

---

## 19. Completion summary

```
P7.4.13 completion summary
--------------------------
Checkpoint: P7.4.13 — eligibility failure recovery and bounded execution remediation
Verdict: PASS WITH FINDINGS
Owner decision required: yes — authorize a real-PostgreSQL validation checkpoint (no code change)
                         before caller-side cancellation is considered
Findings remediated: F-P7412-01 (High), F-P7412-02 (High), F-P7412-04 (Medium),
                     F-P7412-05 (Medium), F-P7412-06 (Low), F-P7412-07 (Low), F-P7412-08 (Low)
Findings partially remediated: F-P7412-03 (High, unchanged severity) — count/ownership/close verified,
                               real cancellation timing NOT VERIFIED
Findings open (out of scope, unchanged): F-P7412-09 (Low), F-P7412-10 (Low), F-P7411-01/-02/-03,
                               F-21 / OD-09 (pre-existing failing test, untouched)
Source files modified: 5 (src/eligibility.py, src/db.py, src/api_service.py, src/api.py,
                        src/integration_demo.py)
Test files added: 3 (47 new tests)
Test files modified: 2 (constructor plumbing only; no assertion weakened)
Tests: focused 122 passed | new 31 + 5 + 11 passed | adjacent 690 passed |
       full suite 1 failed (known F-21), 4401 passed, 43 skipped
Numeric timeouts changed: none (connect 2 s, statement 250 ms, total 3 s)
PostgreSQL contacted: no
Camera opened: no
Biometric data used: no
Packages installed: no
Git mutations: none (read-only inspection only)
Report: docs/PHASE7_4_13_ELIGIBILITY_FAILURE_RECOVERY_BOUNDED_EXECUTION_REMEDIATION_REPORT.md
Report SHA-256: 0956bef65adec84e1c89e1b32d39abf2f6aa576271cde543ca035d244452e473
                 (hashed with this line still holding a placeholder; filling it in is
                 the only later change to the file)
Next checkpoint: P7.4.14 — authorized real-PostgreSQL validation (no behaviour change)
Stop condition: reached — awaiting owner review
```
