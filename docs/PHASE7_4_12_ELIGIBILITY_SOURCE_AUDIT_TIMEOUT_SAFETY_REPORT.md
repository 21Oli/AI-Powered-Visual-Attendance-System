# Phase 7 — P7.4.12 Eligibility Source Audit & Timeout Safety Review

**Project:** AI-Powered Visual Attendance System
**Phase:** 7 — Advanced Liveness & Optimization
**Checkpoint:** P7.4.12 — Recognition Eligibility Remediation Source Audit & Timeout Safety Review
**Date:** 2026-11-30
**Executor:** Freebuff
**Audited implementation:** P7.4.11 (`docs/PHASE7_4_11_RECOGNITION_ELIGIBILITY_REMEDIATION_IMPLEMENTATION_REPORT.md`)
**Audit posture:** independent, read-only, source-level
**Predecessors:** P7.4.9 authority review · P7.4.10 design · P7.4.10a decision record · P7.4.10b owner approvals · P7.4.10c mid-run policy closure · P7.4.11 implementation

> **No production-readiness claim.** This checkpoint read source and ran deterministic tests. No PostgreSQL server was contacted, no camera was opened, no real biometric data was read, and no application source was modified. A source-level audit cannot establish production readiness, calibration, FAR/FRR, spoof robustness, or real database latency.

---

## 1. Executive verdict

**`BLOCKED — REMEDIATION REQUIRED`**

The authority model itself is sound. PostgreSQL `employee.is_active` is the only active-status authority on every live path, the manifest is not a fallback anywhere, there is no cross-call cache, no retry, both gates revalidate, DB-less live startup refuses, and no live eligibility bypass was found.

The checkpoint is blocked on three **High** findings against the acceptance gate of §15:

| Gate condition (§15) | Result |
|---|---|
| No live eligibility bypass exists | **established** |
| No stale or late result can authorize a decision | **not established** — F-P7412-05 (post-deadline result accepted across the `is_alive()` race), Medium |
| Worker and database connection lifecycles are demonstrably bounded | **not established** — F-P7412-02, F-P7412-03 (both High) |
| Failure invalidation and recovery ordering are correct | **not established for the attendance boundary** — F-P7412-01 (High, verified) |
| Attendance mutation is blocked before any side effect when eligibility fails | **established** |
| Targeted tests pass | **established** (69/69) |
| No unrelated source or user work was changed | **established** (0 source bytes changed) |

Findings by severity: **3 High · 2 Medium · 4 Low · 1 Informational**.

Two of the three High findings (F-P7412-02, F-P7412-03) are properties of the new timeout mechanism itself — the exact mechanism the next step (real PostgreSQL validation) would be exercised against. Authorising that validation before remediation would measure an unbounded resource lifecycle rather than a bounded one, so the recommendation in §16 is **remediation first**.

Nothing found in this audit permits unauthorized attendance. All three High findings are fail-closed or resource-lifecycle defects: they cost availability, not eligibility integrity.

---

## 2. Preflight and repository baseline

| Item | Value | Evidence |
|---|---|---|
| Repository root | `C:/Users/olibe/Desktop/AI-Powered-Visual-Attendance-System` | `git rev-parse --show-toplevel` (`EXECUTED`) |
| Branch | `main` | `git rev-parse --abbrev-ref HEAD` (`EXECUTED`) |
| `HEAD` | `9f5d759d88f78ed144764b2a512157c8517d924f` | `git rev-parse HEAD` (`EXECUTED`) |
| Staged | 0 | `git status --porcelain` (`EXECUTED`) |
| Modified (unstaged) | 14 | (`EXECUTED`) |
| Deleted | 0 | (`EXECUTED`) |
| Untracked | 8 | (`EXECUTED`) |
| Python | `3.14.7` (`./.venv/Scripts/python.exe`) | `python -V` (`EXECUTED`) |

Modified tracked files (all are P7.4.11's own changes, carried in the working tree and **preserved untouched**): `DB_DESIGN.md`, `src/api_service.py`, `src/attendance.py`, `src/db.py`, `src/employee_repository.py`, `src/face_recognition.py`, `src/integration_demo.py`, `tests/test_attendance_engine.py`, `tests/test_enrollment_bridge.py`, `tests/test_face_recognition.py`, `tests/test_integration_demo.py`, `tests/test_liveness_live_wiring.py`, `tests/test_operator_checkout.py`, `tools/benchmark_cv_pipeline.py`.

Untracked files (also preserved untouched): `docs/PHASE7_4_10A_ELIGIBILITY_AUTHORITY_DECISION_RECORD.md`, `docs/PHASE7_4_10B_OWNER_DECISION_RESOLUTION_REPORT.md`, `docs/PHASE7_4_10C_MIDRUN_ELIGIBILITY_FAILURE_POLICY_CLOSURE.md`, `docs/PHASE7_4_11_RECOGNITION_ELIGIBILITY_REMEDIATION_IMPLEMENTATION_REPORT.md`, `src/eligibility.py`, `tests/test_attendance_eligibility_gate.py`, `tests/test_eligibility_service.py`, `tests/test_live_eligibility_wiring.py`.

**Checkpoint documents present** (`EXECUTED`, `ls docs/`): P7.4.10 design, P7.4.10a record, P7.4.10b report, P7.4.10c closure, P7.4.11 implementation report — all five exist, none modified.

**Preservation:** no file was written inside the repository except this report. One temporary probe module was created outside the repository (`%TEMP%/p7412_probe/test_p7412_probe.py`, §12) and is removed in §12.5. No Git command was issued beyond the read-only inspections above.

**Baseline drift:** none. The working tree's source hashes match the P7.4.11 report's recorded post-edit hashes exactly (§3), and `HEAD` is unchanged from P7.4.11's baseline. No ambiguity, so no review was stopped for drift.

---

## 3. Source hashes before and after

Taken with `sha256sum` before any inspection work and again after the audit (§12.6). **Identical rows mean this checkpoint changed zero bytes.**

| File | Before | After |
|---|---|---|
| `src/eligibility.py` | `854590c6f126132d4b950de9829c985472a84563a7520ba7f583740c6ad55973` | identical |
| `src/db.py` | `576298b10e4ea3747237064408670a6d7ff6bbf2ce7bea2032cdc3fc843c92ea` | identical |
| `src/employee_repository.py` | `78ad1ea5c172a971341f9a06c3d414d0b9c3212d677b71ec5e27f7cbc0f89b59` | identical |
| `src/face_recognition.py` | `c5ce8d15f66bc327f035010e5b7cd482702f5617aea9d4cfb15b5b3f9b2be5f9` | identical |
| `src/attendance.py` | `0563a367ab0c5ead1906d8a50cf01258c4be4d9e8b92f57a34905c8b79007d4b` | identical |
| `src/integration_demo.py` | `dcd2b610d50e65295a8d02e9c431669dc2896592e0f5f12d3b3805c7bdc2a150` | identical |
| `src/api_service.py` | `a566959c88eca5bbc060bc894880cb80df782e98d0c84eb8179a34c7d9fe4de4` | identical |
| `tools/benchmark_cv_pipeline.py` | `4515f0e5f364941f666c34d11a682d896bd658844fcf5391e1881cca477ac674` | identical |
| `tests/test_eligibility_service.py` | `e1c7980302d158ba7974d2d30be9ea383dad142e572fdc9b3b79c2ee10b83125` | identical |
| `tests/test_attendance_eligibility_gate.py` | `045cb3539557a9b1885845761a17781358be001e736b4e4d4292824182a2891b` | identical |
| `tests/test_live_eligibility_wiring.py` | `e34c030cb0dca60a01d358251f3212088f00946ebe107ba6f73efe7af4570a20` | identical |
| `tests/test_face_recognition.py` | `8e1c4bb6c2d46e2eab443b1d40463e76149af4178361f86a2e89d06235f523f6` | identical |
| `tests/test_attendance_engine.py` | `fae7986977f97eded2c4ddfea5892236b10399468a88466c1fba4bfd4ba5fa6e` | identical |
| `tests/test_operator_checkout.py` | `1dfb1a1d6d771e4824b82e2dc105396d7559eb8751b49809244d37aa052acc5e` | identical |
| `tests/test_enrollment_bridge.py` | `351db9e2c7c8ff6e6da60da7bc1ffe24d7c25557b0effcf9e82632b3b941f540` | identical |
| `tests/test_integration_demo.py` | `dc0d8e679d5427be82125ec85ad6deb0b100503f993ed8887bb2357dc63ce1d6` | identical |
| `tests/test_liveness_live_wiring.py` | `1aaad9f96dd18ad5a83e5a709167ee1366a33611292ba1851fed026cee11b282` | identical |
| `docs/PHASE7_4_10_..._DESIGN.md` | `061e5fe09c325fea07450a86b1ac130245f38583b6a0af07c2b7c3b95d88ead8` | identical |
| `docs/PHASE7_4_10A_..._RECORD.md` | `fde44ef3cc211239feab1afc5085a624cc2998248449bb010eae4487d2bc489b` | identical |
| `docs/PHASE7_4_10B_..._REPORT.md` | `eb0bd73209fc7003ae37706f3154dbf702c4e569019d4b709034584787e4e9a8` | identical |
| `docs/PHASE7_4_10C_..._CLOSURE.md` | `f062f640775bb1a973b67aacc5650fe343084564c59de08ae0dd09cef42c596d` | identical |
| `docs/PHASE7_4_11_..._REPORT.md` | `6c3b959afcb97d1b501ac4daffb2254254d0dd1cfa713f9b73e72b8ba4f52e4c` | identical |

All 22 values match the hashes recorded by P7.4.11 (`EXECUTED` + `HISTORICAL`). `src/eligibility.py`'s hash also matches P7.4.11's reported new-module hash, so the audited bytes are the reviewed bytes.

---

## 4. Files and symbols inspected

Every file below was read directly, not inferred from the P7.4.11 report.

| File | Symbols inspected |
|---|---|
| `src/eligibility.py` | `EligibilityError`, `EligibilityInputError`, `EligibilityUnavailable`, `EligibilityTimeouts.__post_init__`, `_positive_number`, `EligibilityService.__init__`, `.timeouts`, `.last_lookup_seconds`, `.active_status` (incl. `_run`, deadline/join/is_alive), `_validated_ids`, `_typed_failure`, `_validated_mapping`, `open_postgres_eligibility` (incl. `_bounded_opener`) |
| `src/db.py` | `resolve_dsn`, `_with_timeouts`, `_positive_timeout`, `open_connection`, `_connect`, `_make_conninfo`, `_redact`, `DatabaseUnavailableError`, `MalformedDsnError` |
| `src/db_employee_repository.py` | `_connection_scope` (open → read-only enforcement → yield → commit/rollback → always close), `_enforce_read_only`, `_close`, `open_employee_repository` |
| `src/employee_repository.py` | `_ACTIVE_STATUS_SQL`, `EmployeeRepository._run`, `.active_status` (validation, dedup, row-shape and bool checks) |
| `src/face_recognition.py` | `ActiveStatusLookup`, `FaceRecognitionService.__init__`, `.recognize` (steps 3b→6), `_resolve_active_snapshot`, `_is_eligible` |
| `src/attendance.py` | `AttendanceEngine.__init__`, `.update`, `.operator_checkout`, `_decide_check_out`, `_refuse_inactive`, `.reset`, `AttendanceDecisionStatus` |
| `src/integration_demo.py` | `run_smoke` wiring, `run_live` (startup refusal, authority composition, recognizer/verifier/liveness/attendance wiring, frame loop, `except EligibilityUnavailable` handler, outer `except Exception`, finally, outage summary), `_smoke_active_status`, `_record_liveness_rejection`, `_apply_liveness_result`, `_liveness_allows_attendance` |
| `src/api_service.py` | `checkout`, `_check_out_under_lock`, `_operator_engine` (§458-490), `_has_open_session` |
| `src/api.py` | `checkout` route (§1267-1310) and its `lookup` closure |
| `src/temporal_verification.py` | `TemporalVerifier.reset` (§312-327) |
| `src/liveness.py` | `LivenessService.reset` (§832-841), `track_id` |
| `tools/benchmark_cv_pipeline.py` | `_benchmark_active_status`, `bench_end_to_end` (§693-731) |
| `tools/run_integration_demo.py` | `_run_live_mode` call site, argparse surface (no eligibility flag) |
| tests | `tests/test_eligibility_service.py` (468 L), `tests/test_attendance_eligibility_gate.py` (218 L), `tests/test_live_eligibility_wiring.py` (443 L) read in full; `tests/test_face_recognition.py`, `tests/test_attendance_engine.py`, `tests/test_operator_checkout.py`, `tests/test_enrollment_bridge.py`, `tests/test_integration_demo.py`, `tests/test_liveness_live_wiring.py` searched for the eligibility call graph |
| docs | P7.4.10 design, P7.4.10a/b/c, P7.4.11 report (verdict, findings, gates, next-checkpoint section) |

Repository-wide searches performed (`EXECUTED`, ripgrep): `active_status`, `active_status_lookup`, `EligibilityService`, `EligibilityUnavailable`, `open_postgres_eligibility`, `eligibility=`, `active_lookup`, `is_active`, `Thread`, `daemon`, `join(`, `connect_timeout`, `statement_timeout`, `verifier.reset`, `liveness.reset`, `AttendanceEngine(`, `run_live(`, `run_smoke(`.

**No occurrence of `active_lookup` remains** outside this report's text — the pre-P7.4.11 per-employee hook is fully gone (`EXECUTED`, `VERIFIED`).

---

## 5. Eligibility call graph

### 5.1 Live camera path (`run_live`)

```
tools/run_integration_demo.py:_run_live_mode
  └─ integration_demo.run_live(settings, config, max_frames)      # eligibility=None
       ├─ [startup] src.db.resolve_dsn(settings.database_url)
       │     └─ None → print ABORTED, return 0                     # no camera, no DB
       ├─ [startup] open_postgres_eligibility(dsn=settings.database_url)
       │     └─ open_employee_repository(read_only=True,
       │           connection_opener=_bounded_opener)              # no connection opened
       │           └─ _bounded_opener(dsn) → db.open_connection(dsn,
       │                 connect_timeout=2.0, statement_timeout_ms=250.0)
       ├─ FaceRecognitionService(active_status_lookup=authority.active_status)   §1093
       ├─ AttendanceEngine(active_status=authority.active_status)                §1117 (flag-off)
       │  or AttendanceEngine(active_status=authority.active_status,
       │        open_session_lookup=journal lookup)                              §997  (durable)
       └─ per frame:
            recognizer.recognize(crop)            → _resolve_active_snapshot   [gate 1]
                 └─ EligibilityService.active_status(ids)
                      └─ thread → repository.active_status(ids)
                                  └─ conninfo(connect_timeout=2,statement_timeout=250)
                                  └─ SELECT employee_id, is_active ... = ANY(%s)
            verifier.update / liveness.observe
            attendance.update(verification)  |  durable_service.process(verification)   [gate 2]
                 └─ _refuse_inactive(employee_id)
                      └─ EligibilityService.active_status((employee_id,))  → SECOND lookup
```

### 5.2 Operator/API check-out path

```
src/api.py:checkout  §1267
  └─ lookup(key) → EmployeeQueryService.get(key) → EmployeeRepository.get
  └─ api_service.AttendanceService.checkout(employee_id, employee_lookup=lookup)
       └─ _check_out_under_lock(employee)
            ├─ store.load_events()                     # journal authority
            ├─ _operator_engine(employee, events)  §458
            │    └─ AttendanceEngine(active_status=lambda ids: {employee.employee_id:
            │           employee.is_active} if any(...) else {})
            └─ engine.operator_checkout(...) → _refuse_inactive → that lambda
```

### 5.3 Non-live paths

| Entry point | Authority supplied | Classification |
|---|---|---|
| `integration_demo.run_smoke` | `_smoke_active_status` (fixture ID only, `True`) | `SOURCE-REVIEWED` — device- and database-free by documented contract |
| `tools/benchmark_cv_pipeline.bench_end_to_end` (§722) | `_benchmark_active_status` (`True` for every requested ID) | `SOURCE-REVIEWED` — synthetic fixtures in a temp `AppSettings` |
| `AttendanceEngine()` with no argument | `None` (delegates upward) | `SOURCE-REVIEWED` — pre-P7.4.11 contract, documented; used by no wired live/API path |

### 5.4 Per-path answers (§5 checklist)

| Path | Constructs/requires real authority | Bypass possible | Failure behaviour |
|---|---|---|---|
| Live, flag-off | yes — startup refusal, then `authority.active_status` on recognizer **and** engine | no | frame rejected at gate 1; **session aborted at gate 2** (F-P7412-01) |
| Live, durable | yes — same authority instance flows into the engine *before* the camera opens (§997) | no | idem |
| API check-out | yes, but the boundary value is the request-scoped `Employee` row (F-P7412-04) | no | `EligibilityUnavailable` propagates → 5xx-class failure, nothing appended |
| Smoke | no (fixture double) | by documented contract | typed refusal only for manifest/mapping defects |
| Benchmark | no (permissive double) | tooling only, temp data | n/a |

`EXECUTED` for the grep scope, `SOURCE-REVIEWED` for each chain, `VERIFIED` for the live chains (tests below exercise them end to end with injected doubles).

---

## 6. `active_status=None` path analysis

| Question | Answer | Evidence |
|---|---|---|
| Can `active_status=None` reach a live **recognizer**? | **No.** `_resolve_active_snapshot` raises `EligibilityUnavailable` before any candidate is scored (`face_recognition.py` §621-631). `run_live` always passes `authority.active_status`. | `SOURCE-REVIEWED` + `VERIFIED` (`test_face_recognition`, `test_live_eligibility_wiring`) |
| Can it reach a live **attendance engine**? | Not on any wired path. `run_live` binds the engine only with `active_status=authority.active_status` (§997/§1117); `api_service._operator_engine` always supplies a callable. | `SOURCE-REVIEWED` |
| What happens if it does reach the engine? | `_refuse_inactive` returns `None` immediately (`attendance.py` §919-920): the engine **invents nothing** and delegates gating upward. This is the documented pre-P7.4.11 contract and is **not** an eligibility grant — but it is also not a runtime refusal. | `VERIFIED` (`test_no_authority_wired_keeps_the_documented_delegation`) |
| Can an initialization error bypass eligibility? | No. `open_postgres_eligibility` performs **no I/O** at construction; a broken DSN surfaces on first lookup as `DatabaseUnavailableError` → `EligibilityUnavailable`. A construction failure aborts `run_live` before the camera is acquired. | `SOURCE-REVIEWED` |
| Is a malformed/absent manifest `is_active` treated as eligibility? | No. It is type-checked for integrity and then ignored (`_is_eligible`); the eligibility decision is `db_active is True` and nothing else. | `SOURCE-REVIEWED` + `VERIFIED` |
| Missing employee IDs | Rejected at both gates: absent snapshot key → `db_active is None` → ineligible; absent mapping key at the engine → `INACTIVE_EMPLOYEE`. Blank/non-`str` candidate IDs raise typed input errors before any DB call. | `VERIFIED` |
| One batch per decision? | Yes: exactly one `active_status(ids)` call per recognition decision (`_ACTIVE_STATUS_SQL` with `= ANY(%s)`), and exactly one single-element call per attendance decision. | `VERIFIED` (`test_one_connection_and_one_statement_for_many_ids`, `test_status_is_asked_for_exactly_once_per_decision`) |
| Snapshot scoped to one decision / cross-call cache? | The snapshot is a local dict in `recognize`, discarded on return; `EligibilityService` retains only `_last_lookup_seconds` (a diagnostic, never consulted). No module-level or instance cache exists. | `VERIFIED` (`test_no_state_is_retained_between_calls`) |

**Injection seam.** `run_live(eligibility=...)` and `open_postgres_eligibility(connection_opener=...)` accept arbitrary objects with no runtime type guard. Neither is reachable from the CLI (`tools/run_integration_demo.py` calls `run_live` without `eligibility`; its argparse surface has no eligibility flag — `EXECUTED`), and both are documented as test/composition seams. Recorded as F-P7412-09 (Low, defence-in-depth), not as a bypass.

---

## 7. Timeout implementation and worker lifecycle analysis

The mechanism, verbatim (`src/eligibility.py` §258-292):

```python
def _run() -> None:
    try:
        outcome["mapping"] = self._batch_reader(ids)
    except BaseException as exc:
        outcome["error"] = exc

worker = threading.Thread(target=_run, name="eligibility-lookup", daemon=True)
worker.start()
worker.join(max(0.0, deadline - self._monotonic()))
if worker.is_alive():
    raise EligibilityUnavailable("... exceeded the 3s budget ...")
elapsed = self._monotonic() - started
```

### 7.1 The five distinct lifecycles (they are not equivalent)

| Layer | Mechanism | Bound | Established? |
|---|---|---|---|
| Caller wait | `worker.join(deadline - now)` | 3 s (monotonic) | `VERIFIED` (`test_total_budget_is_enforced_while_the_lookup_runs`) |
| PostgreSQL statement cancellation | `statement_timeout=250` in that session's conninfo `options` | 250 ms **server-side** | `SOURCE-REVIEWED`; **NOT VERIFIED** (no PostgreSQL contacted) |
| Worker termination | none — the thread is never cancelled, only abandoned (daemon) | unbounded | **not bounded** (F-P7412-02) |
| Connection closure | `with self._connection_factory()` in `EmployeeRepository._run` → `_connection_scope` `finally: _close(...)` | tied to worker completion, **not** to the 3 s budget | `VERIFIED` that close is deferred past the caller's return; real-driver timing `NOT VERIFIED` (F-P7412-03) |
| Late-result isolation | result lands in a closure-local `outcome` dict read only after `join` | structurally isolated | `VERIFIED` (probe B1/B3, `test_a_late_result_is_discarded`) |

### 7.2 Point-by-point answers (§6 checklist)

1. **What thread executes the PostgreSQL operation?** A new daemon `threading.Thread(name="eligibility-lookup")` created per `active_status` call (§277-280). `SOURCE-REVIEWED`.
2. **What happens when the 3 s deadline expires?** `join` returns and, if the thread is still alive, the caller raises `EligibilityUnavailable`. The caller stops waiting. `VERIFIED`.
3. **Is the underlying DB operation cancelled?** **No.** Nothing cancels it: no `cancel()`, no socket shutdown, no `psycopg` connection handle retained by the service (it never holds the connection). The *only* thing that could stop the statement is PostgreSQL's own `statement_timeout`. `SOURCE-REVIEWED`.
4. **Does the worker continue after timeout?** **Yes.** Probe B1: the worker was still inside the reader after the caller had already raised, and only completed when released. `VERIFIED`.
5. **When and where is the connection closed?** In `_connection_scope`'s `finally` (`db_employee_repository.py`), i.e. when the abandoned statement returns or raises. `SOURCE-REVIEWED`.
6. **Can a timed-out worker retain a connection indefinitely?** Structurally yes: nothing in the eligibility layer bounds it. In practice `connect_timeout=2` + `statement_timeout=250 ms` should force a return, but a driver blocked outside those bounds (DNS, TLS, a hung `close()`) would retain it. `SOURCE-REVIEWED`; real-driver behaviour `NOT VERIFIED`.
7. **Can repeated timeouts create an unbounded number of surviving threads?** **Yes.** Probe B2: 25 consecutive timeouts left exactly 25 live `eligibility-lookup` threads. `VERIFIED`.
8. **Is there any bounded concurrency mechanism?** **No** — no semaphore, executor, pool, or in-flight counter exists in `eligibility.py`. `SOURCE-REVIEWED`.
9. **Can a late worker result mutate shared state / be consumed later?** No. `outcome` is closure-local; `_last_lookup_seconds` is written only by the caller after a successful join. `VERIFIED` (probe B3 + `test_a_late_result_is_discarded`).
10. **Can a late result authorize recognition or attendance?** Only through the narrow `is_alive()` race in F-P7412-05 (Medium), not through a retained snapshot. `SOURCE-REVIEWED`.
11. **Are abandoned-worker exceptions observed?** No. `_run` catches `BaseException` into `outcome["error"]`, which is discarded with the dict; nothing is logged. Fail-closed, but diagnostics are lost (F-P7412-07). `VERIFIED` (probe B1) / `SOURCE-REVIEWED`.
12. **Does `statement_timeout` terminate the SQL statement, and is cleanup guaranteed?** By PostgreSQL's documented semantics, yes for the statement on that session; cleanup is guaranteed only insofar as psycopg returns from `execute`, which unblocks `_connection_scope`. `NOT VERIFIED` — no server was contacted, as required.
13. **Does the connect timeout cover the actual attempt?** Yes: `connect_timeout` is placed in that connection's conninfo (`db.py` §162) and consumed by libpq. Caveat: libpq takes integer seconds, and `db.py` raises sub-second values to `1` rather than honouring them (F-P7412-08). The approved 2 s value is transmitted exactly. `SOURCE-REVIEWED`.
14. **Is the budget measured monotonically?** Yes — `time.monotonic` by default, injectable for tests; `deadline = started + total_seconds` and the join uses monotonic remaining time. `SOURCE-REVIEWED`.
15. **Are deadline boundaries and races handled safely?** Mostly: `max(0.0, ...)` avoids a negative join. Two defects: the success path never compares `elapsed` with the budget (F-P7412-06), and the `is_alive()` decision is a race (F-P7412-05). `SOURCE-REVIEWED`.
16. **Caller times out while the worker is about to publish a success.** If the worker completes after `join` returns but before `is_alive()` is read, the result is **accepted** — a decision authorized by a lookup that finished past its budget. Window is scheduling-dependent (normally microseconds). F-P7412-05. `SOURCE-REVIEWED`, `NOT REPRODUCED` (timing-dependent).
17. **Worker completes after the caller already failed closed.** The result is discarded with the closure; no state is touched; the next call starts a fresh snapshot. `VERIFIED` (probes B1/B3).

### 7.3 Consequence for the live loop

The loop is synchronous and single-threaded: one recognition decision per frame, so at most one lookup is *in flight from the loop's perspective* per frame. But timeouts do not stop the loop from starting the next frame's lookup, so during a sustained outage up to one abandoned worker accrues per stuck lookup. With a 3 s budget and a permanently hung lookup, that is ≈1 abandoned thread per 3 s of camera time — unbounded over a long outage, and each holds a connection. Neither is demonstrated against real PostgreSQL; both are structurally unbounded.

---

## 8. Late-result race analysis

`outcome` is created anew per call (line 264), captured by the closure, and read only after `join` returns (§283-310). `threading.Thread.join` provides the happens-before edge, so a completed worker's writes are visible; a still-running worker's writes are never read because the function raises. `_last_lookup_seconds` is assigned only on the success path.

### 8.1 Timelines

**T1 — successful lookup** (`VERIFIED`, `test_one_connection_and_one_statement_for_many_ids`, `test_successful_lookup_records_only_a_duration`)
```
t0        started = monotonic();  deadline = t0 + 3.0
t0+ε      worker starts → _run → batch_reader → conninfo(2s/250ms) → SELECT ... = ANY(%s)
t0+δ      rows → validated mapping → outcome["mapping"] set → worker exits
join ≤3.0 returns; is_alive() False; no error; mapping validated → snapshot returned
          _last_lookup_seconds = δ;  caller builds ONE decision from ONE snapshot
```

**T2 — timeout with the worker still executing** (`VERIFIED`, probe B1)
```
t0+3.0    join returns;  worker.is_alive() True → raise EligibilityUnavailable
          caller fails closed: frame rejected, verifier.reset(), liveness.reset()
t0+3.0+   worker continues: connection OPEN, statement still running server-side
t0+T      statement returns/raises (statement_timeout 250 ms or normal completion)
          _connection_scope: commit → finally close()   ← close happens HERE, not at t0+3.0
          outcome["mapping"]/["error"] is discarded with the closure; nothing reads it
```

**T3 — worker completes immediately *before* the deadline** (`VERIFIED`, T1 path)
```
t0+2.999  worker publishes mapping, thread exits
join returns on thread exit; is_alive() False; result accepted; elapsed ≈ 2.999 ≤ 3.0
```

**T4 — worker completes immediately *after* the deadline** — two sub-cases
```
T4a (worker exits between join-timeout and is_alive())   ← F-P7412-05
t0+3.000  join times out; worker still marked alive
t0+3.000+x worker publishes and exits (x = scheduling gap)
          is_alive() now False → NO raise → result ACCEPTED although elapsed > budget
          SOURCE-REVIEWED, NOT REPRODUCED (timing-dependent)
T4b (worker exits after is_alive() was read)
          is_alive() True → raise; result discarded; connection closes later (T2)
          VERIFIED
```

**T5 — repeated timeouts** (`VERIFIED`, probe B2)
```
N calls, each of ≤3 s, against a hung reader:
  each call → 1 new "eligibility-lookup" thread;  none cancelled
  after 25 calls → 25 live threads (baseline 0)
  each abandoned thread holds its own connection until its statement returns
  no counter, semaphore, or cap exists → growth continues for the outage's duration
```

### 8.2 Isolation conclusions

| Property | Result |
|---|---|
| A timed-out result cannot be *retained* and reused | `VERIFIED` |
| A result cannot leak between decisions | `VERIFIED` — snapshot is a local dict; service stores only a duration |
| A timeout cannot leave an old successful map available | `VERIFIED` — no map is stored at all |
| Partial/malformed maps fail closed | `VERIFIED` — non-`Mapping` → `EligibilityUnavailable`; non-`bool`/non-`str` key → typed input error; absent key → ineligible |
| Exceptions cannot become a permissive result | `VERIFIED` — any reader exception → `EligibilityUnavailable`, message reduced to the exception *type name* |
| Recognizer cannot continue on stale manifest/previous-call status | `VERIFIED` — `_is_eligible` requires `db_active is True` from the current snapshot |
| Attendance performs its own fresh check | `VERIFIED` for the live path; request-scoped on the API path (F-P7412-04) |
| No side effect after eligibility failure | `VERIFIED` at both gates |
| Late result cannot authorize **at all** | **NOT established** — F-P7412-05 (T4a) |

---

## 9. Failure invalidation and recovery analysis

### 9.1 Gate 1 (recognition) — conforms

`integration_demo.py` §1190-1210 (`VERIFIED`, probe A, `test_frame_rejected_evidence_reset_and_loop_continues`, `test_liveness_state_is_reset_on_an_eligibility_failure`):

```
frame captured (timestamped at read)
  → recognizer.recognize(crop) raises EligibilityUnavailable
      → eligibility_outages += 1
      → verifier.reset()            # streak + window cleared (temporal_verification §312-327)
      → liveness.reset()            # evidence + track invalidated (liveness §832-840)
      → last_liveness_track = None
      → sanitized one-line status (class name only)
      → recognition = None
  → the frame's branch does nothing: no verifier.update, no liveness.observe,
    no unknown-face observation, no attendance call, no retry
  → next frame starts a brand-new lookup and brand-new evidence
```

Ordering is correct: the resets happen inside the same `except` block, before the loop can reach the next `recognizer.recognize`, and `recognition = None` short-circuits the later `attendance` branch. The consumed-liveness guard (`_liveness_allows_attendance`) can never see a stale result because `live_result` is re-initialized to `None` for every frame and `liveness.reset()` clears the instance state. `VERIFIED`.

Recovery requires (a) a new successful lookup — implicit, since eligibility is re-resolved every decision — and (b) fresh temporal and liveness evidence, because both were destroyed. `VERIFIED` (`test_recovery_requires_a_fresh_lookup_and_fresh_evidence`).

Reset failures are not swallowed: `verifier.reset()`/`liveness.reset()` are called unguarded inside the handler, so a failure there propagates and aborts the run, which is fail-closed (no stale evidence survives). `SOURCE-REVIEWED`.

### 9.2 Gate 2 (attendance boundary) — **does not conform** (F-P7412-01)

The `try/except EligibilityUnavailable` wraps **only** `recognizer.recognize` (§1190-1192). The attendance/durable calls sit outside it at §1272-1277, inside the outer `try … except Exception` (§1322) whose handler logs, prints `unexpected error`, and **re-raises**.

Probe A (`EXECUTED`, `VERIFIED`) drove one `MATCHED` frame whose attendance engine raised `EligibilityUnavailable`:

```
[PROBE A] raised = EligibilityUnavailable
[PROBE A] frames returned = None
[PROBE A] attendance calls = 1
[PROBE A] verifier resets = 0
[PROBE A] recognize calls = 1
```

Approved sequence (`P7.4.10c`) vs observed at gate 2:

| Approved step | Gate 1 | Gate 2 |
|---|---|---|
| reject the current frame | yes | yes (implicitly — the run ends) |
| invalidate verifier evidence | yes | **no reset executed** |
| invalidate liveness evidence | yes | **no reset executed** |
| continue the camera loop | yes | **no — the session aborts** |
| sanitized operator warning | yes (bounded line) | outer generic `unexpected error` only |
| no recognition/attendance for the frame | yes | yes |
| no retry of the frame | yes | yes (process ends) |
| no manifest fallback | yes | yes |
| recovery needs a fresh lookup + fresh evidence | yes | n/a (no continuation) |

Impact: a database blip **between** the two gates — the exact window P7.4.10c was written for, since the boundary lookup is a second round trip — terminates live attendance for the whole session instead of rejecting one frame. Nothing unauthorized is recorded (the engine raises before any map mutation or append), so this is an availability/policy-conformance defect, not an integrity defect. Severity **High** per §13 ("an important safety invariant can be bypassed": the approved mid-run policy's continuity clause).

---

## 10. Attendance mutation boundary analysis

Order inside `AttendanceEngine` (`SOURCE-REVIEWED`, plus the gate tests `VERIFIED`):

1. result/status/`event_type` type validation (raises: no state change);
2. `VERIFIED` gate — `NOT_VERIFIED` returns early for `COLLECTING`/`INTERRUPTED`;
3. `employee_id` validation;
4. **`_refuse_inactive(employee_id)`** — the authoritative batch lookup, *before* any monotonic read, anchor, marker, or event build;
5. policy gates: open-session adjudication → check-out cooldown / check-in cooldown;
6. `_build_event` (validates `occurred_at`, ID);
7. only then: anchor/marker writes, `EVENT_CREATED` returned;
8. the caller (`api_service._check_out_under_lock` / live loop / durable service) appends **after** `EVENT_CREATED`.

| Check (§9) | Result |
|---|---|
| Inactive employee rejected | `VERIFIED` (`test_inactive_employee_is_refused_without_side_effects`) |
| Nonexistent employee rejected (absent mapping key, not `False`) | `VERIFIED` (`test_nonexistent_employee_is_refused`) |
| DB failures propagate as typed failures | `VERIFIED` (`test_unavailable_authority_fails_closed_and_mutates_nothing`) |
| No event appended on failure | `VERIFIED` — append happens only on `EVENT_CREATED` |
| No cooldown/session/in-memory state mutated before the final eligibility result | `VERIFIED` (`test_refused_attempt_does_not_start_a_cooldown`; step 4 precedes step 5 in source) |
| Audit consistency | unchanged — no audit call was added or moved by P7.4.11 (`SOURCE-REVIEWED`) |
| No API/CLI/alternate caller bypasses the mandatory check | `SOURCE-REVIEWED`: `api.py` check-out → request-scoped row (F-P7412-04); smoke/benchmark use documented doubles (F-P7412-10) |

**Accepted residual race** (owner-approved, unchanged): the boundary read and the durable append are separate stores, so a deactivation landing between them can still record one event. No cross-store atomicity is claimed anywhere. `HISTORICAL` + `SOURCE-REVIEWED`.

`api_service._operator_engine` (§458-472) supplies `active_status=lambda ids: {employee.employee_id: employee.is_active} if any(candidate == employee.employee_id for candidate in ids) else {}`. The `Employee` came from `lookup → EmployeeQueryService.get → EmployeeRepository.get`, i.e. a real PostgreSQL read earlier in the same request. The batch contract shape is honoured, but the value is a **request-scoped snapshot**, not a read at the boundary — F-P7412-04.

---

## 11. Test inventory and gaps

### 11.1 Existing eligibility-related coverage (read, then run)

| Suite | Tests | Covers |
|---|---|---|
| `tests/test_eligibility_service.py` | 33 | one connection/one statement; `= ANY(%s)` parameterization; absent ≠ `False`; dedup; empty input opens nothing; non-bool/row-shape refusal; timeout **structural** validation + approved defaults; conninfo bounds; DSN resolution incl. env-when-settings-`None`; one reader call per batch; typed+sanitized failure; total budget enforced during the call; **late result discarded**; malformed mapping refusal; no retained state; message hygiene; postgres composition is read-only |
| `tests/test_attendance_eligibility_gate.py` | 11 | active proceeds; inactive refused without side effects; refusal starts no cooldown; nonexistent refused; unavailable authority fails closed and mutates nothing; exactly one status call per decision; non-mapping/non-bool typed errors; `None` delegation; check-out gated too; operator check-out gated |
| `tests/test_live_eligibility_wiring.py` | 10 | DB-less live startup refusal; env DSN honoured when the settings field is `None`; one authority reaches recognition **and** the boundary (flag-off and durable); frame rejected + evidence reset + loop continues; liveness reset; recovery needs fresh lookup + evidence |
| `tests/test_face_recognition.py`, `test_attendance_engine.py`, `test_operator_checkout.py`, `test_enrollment_bridge.py`, `test_integration_demo.py`, `test_liveness_live_wiring.py` | (modified) | manifest-ignored-for-eligibility, batch-lookup wiring, engine gate, operator path, bridge integrity |

### 11.2 Gaps identified

| Gap | Status |
|---|---|
| Mid-run `EligibilityUnavailable` **at the attendance boundary** (gate 2) — no test exists; `grep` finds no `EligibilityUnavailable` in `tests/test_integration_demo.py` or `tests/test_liveness_live_wiring.py` | became F-P7412-01 (`EXECUTED` proof) |
| Worker survival, worker accumulation, connection held past the budget | no test existed → probed externally (§12) → F-P7412-02/-03 |
| Late-success-boundary race (`is_alive()` vs `elapsed`) | untestable deterministically without clock injection into the join; `SOURCE-REVIEWED` only |
| `elapsed > budget` on the accepted path | not asserted anywhere → F-P7412-06 |
| Real `statement_timeout` cancellation and post-cancellation connection cleanup | **NOT TESTED** — requires a PostgreSQL server |
| API boundary revalidation freshness | not asserted (the tests inject the permissive lambda shape) → F-P7412-04 |
| Database latency / budget usability | **NOT TESTED** (P7.4.11 F-P7411-02 carried) |

No repository test was modified, added, deleted, or weakened by this checkpoint.

### 11.3 Extension probe (external, non-persistent)

`%TEMP%/p7412_probe/test_p7412_probe.py` — 5 tests, outside the repository, importing the repo via `sys.path` and loading `tests/test_live_eligibility_wiring.py` by path to reuse its scripted doubles. It proves:

| Probe | Assertion | Result |
|---|---|---|
| A | an `EligibilityUnavailable` at the attendance boundary escapes `run_live` (records raise type, frames, resets, calls) | **pass — raised `EligibilityUnavailable`, 0 verifier resets** |
| B1 | the worker is still executing after the caller raised | **pass** |
| B2 | 25 timeouts → 25 live `eligibility-lookup` threads | **pass (baseline 0)** |
| B3 | connection lifecycle is `open, execute` at caller timeout and `… commit, close` only after the worker finishes | **pass** |
| B4 | a reader failure carrying a DSN/credential/employee ID yields a sanitized message | **pass** (`authoritative employee eligibility is unavailable (underlying exception type: RuntimeError)`) |

---

## 12. Commands, results and test counts

### 12.1 Environment

`./.venv/Scripts/python.exe` — Python **3.14.7**. No package was installed, upgraded, or removed. No PostgreSQL server was contacted. No camera was opened. No real employee record, embedding, photo, or attendance journal was read or written; every test that touches storage uses `tmp_path`.

### 12.2 Focused suites (`EXECUTED`)

```
.venv/Scripts/python.exe -m pytest -q \
  tests/test_eligibility_service.py \
  tests/test_attendance_eligibility_gate.py \
  tests/test_live_eligibility_wiring.py
→ 69 passed in 10.00s        (exit 0)
```

### 12.3 Full suite (`EXECUTED`, background, log `/tmp/p7412_full.txt`)

```
.venv/Scripts/python.exe -m pytest -q
→ 1 failed, 4354 passed, 43 skipped in 451.38s   (exit 1)
FAILED tests/test_provision_negative_schema_cases.py::test_cli_refuses_a_wrong_target_before_connecting
```

Identical to the P7.4.11 baseline (**1 failed, 4,354 passed, 43 skipped**): same single failure, same test, no new failures, no new skips. `HISTORICAL` + `EXECUTED`.

### 12.4 Probe (`EXECUTED`)

```
cd "$TEMP/p7412_probe" && <repo>/.venv/Scripts/python.exe -m pytest -q -s -p no:cacheprovider test_p7412_probe.py
→ 5 passed in 1.39s          (exit 0)
```

The probe ran with `-p no:cacheprovider` and outside the repository, so it created no `.pytest_cache`, `__pycache__`, or report files inside the project.

### 12.5 Probe cleanup

The probe directory (`%TEMP%/p7412_probe/`) and its `__pycache__` were deleted after the run; its removal is verified in §12.6. Nothing it created lived inside the repository.

### 12.6 Post-audit verification (`EXECUTED`)

`sha256sum` of the 22 source/test/document files (§3) returned the same values as the pre-audit run; `git status --short` returned the same 14 modified + 8 untracked entries, plus this report. Zero staged.

---

## 13. Findings register

### F-P7412-01 — Mid-run eligibility failure at the attendance boundary aborts the live session

- **Severity:** High
- **Status:** OPEN
- **File/symbol:** `src/integration_demo.py::run_live` — `try/except EligibilityUnavailable` at §1190-1192 covers only `recognizer.recognize`; `durable_service.process(...)` §1272 and `attendance.update(verification)` §1277 sit outside it; outer `except Exception` §1322-1326 re-raises.
- **Reproduction:** probe A (`EXECUTED`) — one `MATCHED` frame, attendance engine raising `EligibilityUnavailable` → the exception escaped `run_live`; 0 verifier resets; session ended. Reachable in production whenever the second (boundary) lookup fails after the first succeeded — a window that exists precisely because P7.4.11 added a second round trip.
- **Impact:** violates the approved P7.4.10c sequence's "continue the camera loop" (and skips evidence invalidation) at gate 2. Availability loss only: no attendance is recorded, no state is mutated, nothing is authorized.
- **Evidence:** `EXECUTED` + `VERIFIED`.
- **Remediation (PROPOSED, not performed):** wrap the attendance/durable call in the same typed handler and apply the identical ordered sequence — reject the frame, `verifier.reset()`, `liveness.reset()`, `_liveness_track = None`, sanitized one-line warning, count the outage, continue. Add the missing regression test at gate 2 (a boundary-raising engine double, asserting loop continuation, one reset, no append, sanitized output).
- **Owner approval needed:** no for the fix; **yes** to confirm that the P7.4.10c continuity clause applies to both gates (the audit reads it as applying to live processing generally).

### F-P7412-02 — Eligibility lookup workers are not cancelled and are not bounded

- **Severity:** High
- **Status:** OPEN
- **File/symbol:** `src/eligibility.py::EligibilityService.active_status` §264-288 (`outcome`, `_run`, `threading.Thread(..., daemon=True)`, `worker.start()`, `worker.join(max(0.0, deadline - now))`, `if worker.is_alive(): raise`).
- **Reproduction:** probe B1 (worker still executing after the caller raised) and probe B2 (25 consecutive timeouts left exactly 25 live `eligibility-lookup` threads; baseline 0). Both `EXECUTED`.
- **Impact:** on a sustained outage the abandoned-worker population grows without limit and is reclaimed only when each underlying call returns. There is no semaphore, pool, executor, or in-flight cap anywhere in the module. With a 3 s budget the growth rate is ≈1 worker per 3 s of loop time; nothing in the code bounds the total.
- **Evidence:** `VERIFIED` (deterministic probes).
- **Remediation (PROPOSED):** bound in-flight lookups (single-slot semaphore/`BoundedSemaphore`, or a fixed single-worker executor with a per-call future), and treat "previous lookup still running" as an immediate `EligibilityUnavailable` rather than spawning another. A generation/epoch token would additionally let a late result be provably ignored.
- **Owner approval needed:** yes, for the concurrency policy (an owner-approved numeric cap on in-flight lookups), since P7.4.11 was explicitly forbidden from inventing numeric bounds.

### F-P7412-03 — A database connection can outlive the 3 s budget; the operation is never cancelled

- **Severity:** High
- **Status:** OPEN
- **File/symbol:** `src/eligibility.py::active_status` (no cancellation path) + `src/db_employee_repository.py::_connection_scope` (`finally: _close(...)` runs only when the body returns) + `src/db.py::_with_timeouts` §135-175.
- **Reproduction:** probe B3 (`EXECUTED`) — at the caller's timeout the lifecycle events were `['open', 'execute']`; `close` appeared only after the abandoned worker was released, as `['open','execute','execute-returned','commit','close']`.
- **Impact:** the *caller* returns inside the budget, but the *connection* does not. Whether the connection is released promptly depends entirely on PostgreSQL honouring `statement_timeout=250 ms` and on libpq honouring `connect_timeout=2`. Those bounds cover the connect and the statement, not the driver's post-statement work or a hung `close()`. So "bounded connection lifecycle" is an assumption about the driver and server, not a property the code enforces.
- **Evidence:** structure `VERIFIED`; real cancellation/cleanup **NOT VERIFIED** (no PostgreSQL contacted, per §1/§6 authorization limits).
- **Remediation (PROPOSED):** retain the connection handle in the service for the duration of a call, and on deadline expiry call `psycopg.Connection.cancel()` (or `close()`) from the caller side before raising — making cancellation explicit rather than relying on the server. Pair with F-P7412-02's single-flight rule so at most one connection is ever outstanding.
- **Owner approval needed:** yes, because `Connection.cancel()` is a new runtime behaviour on the DB session and needs explicit approval before it is introduced.

### F-P7412-04 — Operator/API boundary revalidation reuses a request-scoped row

- **Severity:** Medium
- **Status:** OPEN
- **File/symbol:** `src/api_service.py::AttendanceService._operator_engine` §458-472 (`active_status=lambda ids: {employee.employee_id: employee.is_active} ...`), fed by `src/api.py::checkout`'s `lookup` → `EmployeeQueryService.get` → `EmployeeRepository.get`.
- **Reasoning:** the status comes from one PostgreSQL read at the start of the request; the engine's "immediately before the mutation" gate then re-reads nothing, it re-evaluates that same value. D-P7410-05's *immediately* is therefore satisfied only in the weak, request-scoped sense.
- **Impact:** a deactivation committed between the row read and the journal append is not observed. Scope is one HTTP request and the approved cross-store race already covers the remaining window, so this is narrower than the accepted risk rather than a new one — but it is not the fresh authoritative read the policy describes, and it does not exercise the `EligibilityService` at all.
- **Evidence:** `SOURCE-REVIEWED`.
- **Remediation (PROPOSED):** pass the repository's batch `active_status` into `_operator_engine` so the boundary performs a real query, and keep the request row only for identity/404 purposes.
- **Owner approval needed:** no (conformance fix); owner may instead accept the request-scoped read explicitly.

### F-P7412-05 — A lookup that finishes after its deadline can still be accepted (boundary race)

- **Severity:** Medium
- **Status:** NOT REPRODUCED (timing-dependent) — source-level defect
- **File/symbol:** `src/eligibility.py::active_status` §281-289 (`worker.join(...)` then `if worker.is_alive()` then `elapsed = monotonic() - started`, with no comparison between `elapsed` and the budget).
- **Reasoning:** the deadline check is "is the thread alive right now", not "did the work finish within the budget". A worker that completes in the interval between `join` returning and `is_alive()` being read is observed as finished and its mapping is accepted, even though the lookup exceeded `total_seconds`.
- **Impact:** the §15 property "no late result can authorize a decision" holds for any meaningful overrun (those raise) but not for this scheduling-sized window. The accepted data is fresh, so the practical risk is very small; the invariant, however, is not literally true.
- **Evidence:** `SOURCE-REVIEWED`; `NOT REPRODUCED` (no deterministic clock seam through `join`).
- **Remediation (PROPOSED):** after `join`, explicitly `if self._monotonic() - started > self._timeouts.total_seconds: raise EligibilityUnavailable(...)` before reading `outcome`. This closes the race and, together with F-P7412-06, makes the budget the single authority.
- **Owner approval needed:** no.

### F-P7412-06 — The measured duration is never compared with the budget

- **Severity:** Low
- **Status:** OPEN
- **File/symbol:** `src/eligibility.py::active_status` §289-310 (`elapsed` is computed and stored, never gated).
- **Impact:** the only budget enforcement on the success path is `is_alive()`; `last_lookup_seconds` can legitimately exceed `total_seconds` and no code path notices. Contributes directly to F-P7412-05 and removes a cheap observability signal (a slow-but-successful lookup is silently indistinguishable from a fast one).
- **Evidence:** `SOURCE-REVIEWED`.
- **Remediation (PROPOSED):** the explicit post-join budget check above; optionally log a bounded warning when a successful lookup consumed a large fraction of the budget.
- **Owner approval needed:** no.

### F-P7412-07 — `BaseException` is swallowed in the worker; abandoned-worker failures are unobservable

- **Severity:** Low
- **Status:** OPEN
- **File/symbol:** `src/eligibility.py::_run` §266-271 (`except BaseException as exc: outcome["error"] = exc`).
- **Reasoning:** catching `BaseException` converts `KeyboardInterrupt`/`SystemExit` raised inside the lookup thread into an `EligibilityUnavailable`, and because an abandoned worker's `outcome` is discarded, its exception is never logged or surfaced anywhere.
- **Impact:** interpreter-level interrupts inside the worker are absorbed; during an outage there is no diagnostic trace of *why* abandoned lookups failed (the joined path is sanitized by design, but nothing at all is recorded for the abandoned one).
- **Evidence:** `SOURCE-REVIEWED`; abandonment `VERIFIED` (probe B1).
- **Remediation (PROPOSED):** catch `Exception` rather than `BaseException`; on abandonment log a bounded, sanitized line (exception type name only) so an outage leaves a durable trace.
- **Owner approval needed:** no.

### F-P7412-08 — Conninfo fidelity: `options` is replaced, and sub-second connect bounds cannot be honoured

- **Severity:** Low
- **Status:** OPEN
- **File/symbol:** `src/db.py::_with_timeouts` §135-175.
- **Reasoning:** (a) `make_conninfo(conninfo, options=...)` overwrites any `options` value present in the configured DSN, so an operator's `options` (for example `-c search_path=...`) is silently dropped whenever a statement bound is applied; (b) libpq's `connect_timeout` is integer seconds, so `str(max(1, int(seconds)))` turns a configured `0.5` into `1` — the configured bound is not honoured for sub-second values (the approved 2 s value is transmitted exactly).
- **Impact:** configuration surprised rather than unsafe; both behaviours are documented in the code comments but neither is asserted by a test.
- **Evidence:** `SOURCE-REVIEWED`.
- **Remediation (PROPOSED):** append to the existing `options` value instead of replacing it, and reject (rather than silently raise) a connect bound below 1 s at the `EligibilityTimeouts`/`_with_timeouts` boundary.
- **Owner approval needed:** no.

### F-P7412-09 — Injection seams have no runtime guard

- **Severity:** Low
- **Status:** ACCEPTED RISK
- **File/symbol:** `src/integration_demo.py::run_live(eligibility=...)` §823/§865-875; `src/eligibility.py::open_postgres_eligibility(connection_opener=...)`; `EligibilityService(batch_reader=...)`; `open_employee_repository(connection_opener=...)`.
- **Reasoning:** any object exposing `active_status(ids)` is accepted as the live authority, and any callable is accepted as the connection opener. This is what makes the implementation testable, and it is documented as a composition seam — but nothing verifies at runtime that a live run was handed an `EligibilityService` (or a PostgreSQL-backed object) rather than a double.
- **Impact:** no bypass exists in the wired product (CLI cannot pass it; `tools/run_integration_demo.py` does not), yet a future caller could construct a live run around a permissive double and receive no warning.
- **Evidence:** `SOURCE-REVIEWED`; CLI surface `EXECUTED` (`grep add_argument` — no eligibility flag).
- **Remediation (PROPOSED):** optionally require an `EligibilityService` instance (or an `is_authoritative` marker) for `run_live`, keeping duck-typed fakes for tests via an explicit flag. Deferred as an owner decision.
- **Owner approval needed:** yes (changes a documented test seam).

### F-P7412-10 — Permissive doubles remain in non-live tooling

- **Severity:** Informational
- **Status:** ACCEPTED RISK
- **File/symbol:** `tools/benchmark_cv_pipeline.py::_benchmark_active_status` §90-101 (returns `True` for **every** requested ID), used at §571 and §718-722; `src/integration_demo.py::_smoke_active_status` §1731-1743 (returns `True` for the single fixture ID).
- **Reasoning:** both are deliberate, documented, database-free doubles. The benchmark builds a real recognizer and a real `AttendanceEngine` over a temporary `AppSettings(data_dir=workdir / "data-n1")` with synthetic employees, so a genuine attendance event can be created inside disposable data; the smoke double answers only for its own fixture employee.
- **Impact:** none on a live path — neither tool is reachable from `run_live` — but the benchmark's double is the one place in the tree where "active" is answered affirmatively for arbitrary IDs. Worth knowing before anyone repoints the tool at real data.
- **Evidence:** `SOURCE-REVIEWED`.
- **Remediation (PROPOSED):** none required; if the benchmark is ever run against a real data directory, switch it to the authoritative service or refuse to run.
- **Owner approval needed:** no.

### Severity summary

| Severity | Count | IDs |
|---|---|---|
| Critical | 0 | — |
| High | 3 | F-P7412-01, -02, -03 |
| Medium | 2 | F-P7412-04, -05 |
| Low | 4 | F-P7412-06, -07, -08, -09 |
| Informational | 1 | F-P7412-10 |

No earlier finding was downgraded: P7.4.11's F-P7411-01 (Low) and F-P7411-03 (Info) are restated unchanged in §14, and F-21 (Low) in §15.

---

## 14. Status of F-P7411-01, F-P7411-02, F-P7411-03

| Finding | P7.4.11 status | P7.4.12 status | Evidence this checkpoint |
|---|---|---|---|
| **F-P7411-01** — no owner-approved numeric upper bound for the configurable timeouts | OPEN (Low) | **OPEN — unchanged, still Low.** Confirmed by reading `EligibilityTimeouts.__post_init__`: only structural invariants (finite, positive, statement ≤ total, connect ≤ total) and no ceiling. Defaults are exactly the approved 2 s / 250 ms / 3 s. This audit invented no bound and recommends none; F-P7412-02's proposed cap is flagged as needing owner approval for that reason. | `SOURCE-REVIEWED` + `VERIFIED` (`test_defaults_are_the_approved_values`, `test_configurable_within_the_structural_invariants`) |
| **F-P7411-02** — no real PostgreSQL timing measured | OPEN (Info) | **OPEN — unchanged, still Info.** Nothing in this checkpoint contacted a database, so the budget-versus-window analysis remains structural. This audit adds a *structural* argument only: `statement_timeout` is correctly placed in the session conninfo (`db.py` §166-172) and is the sole server-side cancellation mechanism (F-P7412-03). | `NOT TESTED` (by authorization), `SOURCE-REVIEWED` for placement |
| **F-P7411-03** — `AttendanceEngine(active_status=None)` still delegates gating upward | OPEN (Info) | **OPEN — unchanged, still Info, and now more precisely bounded.** `_refuse_inactive` returns `None` when no authority is supplied (`attendance.py` §919-920); no wired live path reaches that branch (recognition refuses first, and the live loop binds an authority at §997/§1117); the operator path always supplies the request-row callable. The delegation remains a documented pre-P7.4.11 contract, not a fallback to the manifest. | `VERIFIED` (`test_no_authority_wired_keeps_the_documented_delegation`), `SOURCE-REVIEWED` for each wired path |

No P7.4.11 finding was resolved or closed by this audit, and none was upgraded.

---

## 15. Known historical failure (F-21 / Phase 6 F3)

`tests/test_provision_negative_schema_cases.py::test_cli_refuses_a_wrong_target_before_connecting` failed in this run exactly as it failed in P7.4.11 and, before that, in Phase 6. It is the project's known open failure recorded as **F-21**, tracked as owner decision **OD-09**.

- Not caused by, not related to, and not touched by P7.4.11 or by this audit (the module under test is the provisioning CLI guard, not the eligibility path).
- Neither its test nor its code was read-modify-written here; the failure was **not** investigated, suppressed, marked xfail, or skipped.
- Classification: `HISTORICAL` (carried) + `EXECUTED` (observed in this run's output).

Full-suite arithmetic reconciles exactly with P7.4.11: 1 failed / 4,354 passed / 43 skipped.

---

## 16. Real PostgreSQL / camera validation gate recommendation

**Not authorized here, and not recommended yet.**

| Validation | Recommended timing | Reason |
|---|---|---|
| Real PostgreSQL validation (latency, `statement_timeout` cancellation, post-cancellation cleanup, truth of F-P7412-03) | **After** remediation of F-P7412-02 and F-P7412-03 | Measuring the budget against a server is only meaningful once the worker/connection lifecycle is bounded by code rather than by an assumption about the driver. Running it first would produce numbers for a mechanism that is scheduled to change. |
| Real-camera behavioural confirmation (F-P749-01, mid-run path on hardware) | **After** F-P7412-01 | The hardware run would otherwise abort the session on the first boundary-side outage and fail to demonstrate the mid-run policy. |
| Liveness thresholds / calibration / FAR/FRR / spoof robustness | **Not** in scope of either gate | Requires separate, explicit authorization; no evidence exists in this checkpoint. |

Minimum content of the PostgreSQL authorization when it is granted: a documented target database, approval to write nothing, a bounded measurement set (healthy/loaded/degraded), and an explicit check that `statement_timeout` fires and that the connection is released afterwards — the one fact this audit could not establish.

---

## 17. Limitations and unverified assumptions

1. **No PostgreSQL was contacted.** Every statement about `statement_timeout` cancellation, libpq `connect_timeout` behaviour, and post-cancellation cleanup is `SOURCE-REVIEWED` at best and `NOT VERIFIED`. In particular F-P7412-03's *practical* severity depends on server behaviour this audit could not observe.
2. **No camera, model, or biometric data.** Live-loop findings come from injected doubles that reproduce the call graph and control flow, not from hardware. Recognition quality, timing under a real camera, and hardware-specific behaviour are untouched.
3. **The boundary race (F-P7412-05) was not reproduced.** It needs a deterministic seam through `Thread.join`, which does not exist; the finding is established from source, not from an observed failure.
4. **The attendance-boundary probe used a raising double** rather than a real service, because a real one requires a database. It reproduces the exact exception type at the exact call site (`integration_demo.py` §1277, confirmed by the traceback the probe printed), so the control-flow conclusion holds; the *frequency* of real boundary outages is unknown.
5. **No lint/type/format tooling exists** in this project (no `pyproject.toml`, `setup.cfg`, `tox.ini`, `.ruff.toml`), so the audit's static checking is limited to reading and `grep`; nothing was compiled or type-checked as part of this checkpoint.
6. **Full-suite timing** (451 s) is a wall-clock observation on this machine, not a performance measurement of anything under review.
7. **Severity judgments are qualitative** per §13's definitions. F-P7412-01 is High because an approved policy clause is not met, not because attendance integrity is compromised; an owner who reads P7.4.10c's continuity clause as gate-1-only could reasonably re-grade it to Medium. That re-grade is an owner decision, not something this audit asserts.
8. **`api_service`'s request-scoped row (F-P7412-04) is graded Medium** on the reasoning that it is narrower than the already-accepted cross-store race; an owner applying D-P7410-05 literally could re-grade it High. The audit states the reasoning rather than hiding it.
9. **No claim of completeness.** The audit followed the call graph from the documented entry points; code reachable only through paths not enumerated in §5 was not exhaustively explored.

---

## 18. Final recommendation

**`BLOCKED — REMEDIATION REQUIRED`**

The P7.4.11 authority model is correct and should not be redesigned: PostgreSQL is the sole authority, the manifest is not a fallback, no retry or cross-call cache exists, both gates revalidate, DB-less live startup refuses, and no path lets a stale or partial snapshot authorize attendance. Those properties were verified, not merely annotated.

The block is narrower than it sounds, and it is about three specific things:

1. **F-P7412-01 (High)** — the approved mid-run recovery sequence is implemented for the recognition gate only. A failure at the attendance boundary ends the session. This is a conformance gap with a small, well-understood fix and a missing regression test.
2. **F-P7412-02 (High)** and **F-P7412-03 (High)** — the new timeout mechanism enforces the *caller's* wait but not the worker's life or the connection's life. Probes demonstrated one surviving thread per timeout (25 → 25) and a connection that stays open after the caller has already failed closed. Neither is bounded by any mechanism in the code; both depend on PostgreSQL honouring `statement_timeout`, which this audit was not authorized to verify.

Recommended order once the owner authorizes remediation:

1. F-P7412-01 (contained; unblocks any hardware demonstration of the mid-run policy);
2. F-P7412-02 + F-P7412-03 together (single-flight bound plus explicit cancellation) — these need the owner's numeric/approach approval, since P7.4.11 was forbidden from inventing bounds;
3. F-P7412-05/F-P7412-06 (one explicit post-join budget check closes both);
4. F-P7412-04, -07, -08 as tidy-ups;
5. **Then** the separately authorized real-PostgreSQL validation, which can finally measure what this audit could only read.

No finding was implemented here, no source byte was changed, no PostgreSQL or camera was accessed, and no Git operation of any kind was performed.

---

*End of P7.4.12 audit report.*
