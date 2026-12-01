# P7.4.14-R — Safe PostgreSQL Validation & Lifecycle Revalidation Report

**Checkpoint:** P7.4.14-R (re-run of the BLOCKED P7.4.14 checkpoint)
**Finding under test:** F-P7412-03 — PostgreSQL statement termination and connection lifecycle after timeout
**Disposition:** **PASS WITH FINDINGS**
**Date:** 2026-12-01
**Evidence classes used:** `EXECUTED`, `MEASURED`, `VERIFIED`, `SOURCE-REVIEWED`, `NOT VERIFIED`, `NOT TESTED`, `INCONCLUSIVE`, `PROPOSED`

---

## 1. Executive summary

P7.4.14 was BLOCKED because no positively verifiable disposable PostgreSQL target existed. This checkpoint removed that blocker **without reusing any existing database environment**: a brand-new PostgreSQL 18.6 cluster was created with `initdb` into the system temp folder, listening on `127.0.0.1:55433` only, with its own data directory — no Compose `db-data` volume, no existing local instance, no Docker daemon.

The target was provisioned with the project's real migrations (V001, V002), the guard's approved `_phase3_test_guard` marker (schema version 2, matching the ledger), and a least-privilege runtime role. The project's own approval authority then returned **`GUARD_READY`** — the first time this checkpoint chain has obtained a verified target.

All eight scenarios (A–H) were executed against that target using the real eligibility composition (`open_postgres_eligibility`) and, for the statement bound, the real repository SQL stalled by a transactional table lock.

Result: **F-P7412-03 is resolved**. PostgreSQL terminated timed-out statements server-side (14 `canceling statement due to statement timeout` entries in the cluster's own log, client SQLSTATE `57014`), the backend was immediately reusable (0.6–3.0 ms), connections closed, worker threads and capacity slots were released, and late results were discarded without contaminating subsequent lookups. Two low/informational residuals and one structural limitation of late-result testing are recorded in §17–§19; none was remediated.

---

## 2. Previous P7.4.14 context

P7.4.14 (`docs/PHASE7_4_14_POSTGRES_TIMEOUT_CONNECTION_LIFECYCLE_VALIDATION_REPORT.md`, SHA-256 `ff4385ebf00e2e3b4ca58b77d7caeb86c21dd3bdc74d11b2053519becb34648c`) returned **BLOCKED**:

- both DSNs resolved to host `db`, which did not resolve (`socket.gaierror`);
- the Docker daemon was down and the Compose `db` service was unreachable;
- the `db-data` volume was not disposable;
- a local `postgres.exe` held `127.0.0.1:5432` with unverified identity;
- the guard returned `GUARD_BLOCKED reason=CONNECTION_FAILED`;
- no database was contacted, no authentication attempted, no query executed.

Its DB-free half measured connection-timeout behaviour, capacity refusal at 0.5 ms, and worker recovery across 7 failures. Its own recommendation for a re-run was: *"the owner supplies an `ATTENDANCE_TEST_DATABASE_URL` pointing at a disposable local instance with the `_phase3_test_guard` marker present."* This checkpoint satisfies that precondition itself, in an isolated, provably disposable way.

---

## 3. Checkpoint objective

Gather the missing real evidence for F-P7412-03 by preparing a safe, isolated, disposable PostgreSQL target and measuring:

1. statement-timeout behaviour with **server-side** termination evidence;
2. connection acquisition/closure and session lifecycle;
3. worker-thread lifetime, capacity-slot release and resource recovery;
4. late-result rejection and absence of cross-request contamination;
5. failure classification, sanitization, and absence of retry/fallback.

---

## 4. Scope and restrictions

**Authorized and performed:** repository/environment inspection; creation of an isolated disposable test cluster; provisioning (role, database, real migrations, guard marker); guard verification; scenarios A–H; measurement; documentation; this report.

**Not performed (out of scope):** no source-code change, no refactor, no remediation, **no timeout value changed** (2 s / 250 ms / 3 s used exactly as configured), no `Connection.cancel()` added, no new package or dependency, no camera/biometric/attendance activity, no production/staging database access, no Git mutation, no P7.4.15 work.

---

## 5. Preflight

| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | Repository root correct | `C:/Users/olibe/Desktop/AI-Powered-Visual-Attendance-System` | `EXECUTED` |
| 2 | Branch / HEAD | `main` / `204ff6e5f438f2455d66e854ecd96437388b7e96` | `EXECUTED` |
| 3 | Working tree before work | 2 untracked entries only (`PHASE7_4_14_…REPORT.md`, `tmp/p7414/`) | `EXECUTED` |
| 4 | Prior P7.4.14 report inspected | 24 sections, hash `ff4385eb…48c`, unchanged | `VERIFIED` |
| 5 | Retained `tmp/p7414/` scripts inspected | 3 scripts read in full, hashes unchanged (`e4a6d2ab…`, `a3a5f18a…`, `3052d0a3…`) | `VERIFIED` |
| 6 | Guard + identity rules reviewed | `src/test_database_guard.py`, `src/db_target.py` read | `SOURCE-REVIEWED` |
| 7 | Guard-approved identity requirements identified | distinct `(dbname, host, port)` from `ATTENDANCE_DATABASE_URL`; `_phase3_test_guard` row with literal `VISUAL_ATTENDANCE_PHASE3_TEST_ONLY`; `schema_version` = ledger `MAX(version)`; readable `pg_control_system().system_identifier`; enforced read-only session | `SOURCE-REVIEWED` |
| 8 | Available PostgreSQL/Docker services identified (no modification) | PostgreSQL 18.6 binaries at `C:\Program Files\PostgreSQL\18\bin`; Windows service `postgresql-x64-18` **Stopped**; Docker CLI present, daemon **down**; unrelated `postgres.exe` on `0.0.0.0:5432` (PID 4960) | `EXECUTED` |
| 9 | Existing volumes/storage enumerated | Compose `db-data` declared in `docker-compose.yml`; not touched (daemon unreachable) | `SOURCE-REVIEWED` |
| 10 | Existing disposable target available? | **No.** No reachable target with the marker existed | `VERIFIED` |
| 11 | All test operations non-destructive | See §6 and §22 | `EXECUTED` |
| 12 | No production/staging DSN selectable | The only DSNs used are the checkpoint-owned cluster and an unreachable blackhole probe address | `VERIFIED` |

---

## 6. Database identity and safety evidence (sanitized)

The target is **created by this checkpoint**, not selected from anything pre-existing:

| Property | Value |
|---|---|
| Engine | PostgreSQL 18.6 (installed binaries, `initdb` + `postgres`) |
| Data directory | `%TEMP%\p7414r\pgdata` (system temp folder, **outside the project**) |
| Listen address | `127.0.0.1` only (`listen_addresses=127.0.0.1`, `port=55433`) |
| Authentication | `trust`, loopback only — **no password or credential exists anywhere** |
| Database name | `visual_attendance_tier2_test` |
| Runtime role | `attendance_tier2_runtime` (LOGIN, NOSUPERUSER, NOCREATEDB, NOCREATEROLE, NOINHERIT; read-only grants) |
| Cluster fingerprint | `system_identifier=7714297505342716712` (64-bit fingerprint, not a credential) |
| Schema | real project migrations V001, V002 applied through the real executor |
| Ledger | `schema_version` MAX(version) = 2 |
| Guard marker | `_phase3_test_guard`: `VISUAL_ATTENDANCE_PHASE3_TEST_ONLY`, `schema_version=2`, `created_at` from `now()` (tz-aware) |
| Employee data | **0 rows** — no real employee, attendance or biometric data was ever present |

Guard outcome (`EXECUTED`, `VERIFIED`):

```
app_identity =('attendance', 'db', 5432)
test_identity=('visual_attendance_tier2_test', '_local_server_', 55433)
GUARD_READY dbname=visual_attendance_tier2_test host=127.0.0.1 port=55433
            system_identifier=7714297505342716712
            marker_schema_version=2 ledger_schema_version=2
```

Distinctness held (`db` is a distinct host token from the local-server token, and the database names differ). The guard's own checks — read-only enforcement, connected-dbname match, connected host/port match, marker literal, marker/ledger agreement, cluster identifier — all passed positively.

**Safety decisions taken explicitly:**

- The unrelated `postgres.exe` on `5432` (identity unverifiable without contacting it) was **never contacted** — it is an existing environment, not disposable, and its identity could not be established without the very connection that is forbidden.
- The Docker daemon was **not started**: bringing it up would attach the existing `db-data` volume and co-locate app and test databases — both forbidden.
- No DSN was retargeted to bypass the guard; the host/port in every `test_identity`/`app_identity` comparison is exactly what the DSN declares.
- The marker row and migrations are writes, but they occur **only** inside the brand-new checkpoint cluster's temp data directory, which was destroyed at the end of the checkpoint (§22).

---

## 7. Environment details

| Item | Value |
|---|---|
| OS / shell | Windows 11, Git Bash |
| Python | `./.venv/Scripts/python.exe` (3.14.7) |
| Driver | psycopg 3.3.6 |
| Server | PostgreSQL 18.6, loopback 55433, `max_connections=50` |
| Scope sessions | sequential, one per lookup; peak observed 1 |
| Duration | cluster lifetime ≈ 11 minutes, destroyed afterwards |
| Timeout settings | connect `2.0 s`, statement `250 ms`, total `3.0 s`, capacity `1` — **unchanged** |

---

## 8. Test methodology

- **A** used the full production composition `open_postgres_eligibility(dsn=…)` → real repository statement `SELECT employee_id, is_active FROM employee WHERE employee_id = ANY(%s)`, read-only session, bounded opener.
- **C (statement bound)** had two halves. `C1` measured the bound directly on a controlled `SELECT pg_sleep(5)` through the same `src.db.open_connection(dsn, connect_timeout=2, statement_timeout_ms=250)` path the service uses. `C2` exercised the **real composition**: a second session took a transactional `ACCESS EXCLUSIVE` lock on `employee` (rolled back, no row written), so the repository's own SELECT blocked until PostgreSQL's `statement_timeout` cancelled it.
- **Server-side truth** was read from the cluster's own log, not inferred from client exceptions.
- Session counts came from `pg_stat_activity` on a separate admin connection; worker counts from `threading.enumerate()` filtered by the `eligibility-lookup` name.
- **B** used an unreachable blackhole address (`10.255.255.1:5432`) so libpq's `connect_timeout` must fire.
- **E/H** ran repeated failures with a sampler measuring peak sessions/workers.
- **F/G** held the capacity slot with a genuinely in-flight lookup and issued the second request from another thread.

Every probe used synthetic identifiers only (`P7414R-SYNTH-*`). Nothing was written to any table.

---

## 9. Scenario results A–H

| Scenario | Result | Evidence |
|---|---|---|
| **A** Normal database operation | SUCCESS, `payload={}` (0 employees), caller 50.9 ms then 57.6 ms, `last_lookup_seconds` 0.0506 / 0.0573 s, sessions 0→0, workers 0, 0 active statements after | `EXECUTED`/`MEASURED` |
| **B** Connection timeout | FAILURE `EligibilityUnavailable` («underlying exception type: DatabaseUnavailableError») at 2025.4 ms and 2009.1 ms for a 2000 ms bound; sessions 0→0; slot recovered | `EXECUTED`/`MEASURED` |
| **C1** Statement timeout (direct) | CANCELLED at 261.8 / 255.4 / 275.5 ms for a 250 ms bound; SQLSTATE `57014`; server message «canceling statement due to statement timeout»; same connection usable in 0.6–3.0 ms; 0 active statements after | `EXECUTED`/`MEASURED`/`VERIFIED` |
| **C2** Statement timeout (real composition) | FAILURE `EligibilityUnavailable` («… QueryCanceled») at 564.9 ms; 1 session during the lock; 0 active statements after the cancel; no statement left executing | `EXECUTED`/`MEASURED` |
| **C3** Recovery after cancel | SUCCESS at 139.9 ms once the lock was released; sessions 0; 0 active statements | `EXECUTED`/`MEASURED` |
| **D** Total execution budget | Budget 3000 ms; caller returned at **3012.2 ms** with the budget refusal while the worker was **still running** (`workers_still_running=1`, `sessions=1`) — a caller can return while DB work remains active | `EXECUTED`/`MEASURED` |
| **E** Repeated timeouts and recovery | 6 consecutive statement-timeout failures, 311.3–324.6 ms each; sessions 0 → peak 1 → 0; workers 0 → peak 1 → 0; threads back to 1; accumulation **not observed**; recovery lookup SUCCESS at 65.0 ms | `EXECUTED`/`MEASURED` |
| **F** Bounded worker capacity | Slot occupied (`workers=1`, `sessions=1`); second request **REFUSED** at 0.7 ms with «bounded lookup capacity (1) … fails closed without starting a second lookup»; 1 worker during refusal (no second worker, no queue); holder completed SUCCESS at 143.0 ms; capacity recovered (SUCCESS 83.9 ms) | `EXECUTED`/`MEASURED` |
| **F** (repeat, scenario G) | Second request refused at 0.6 ms while the late worker still held the slot | `EXECUTED`/`MEASURED` |
| **G** Late-result rejection | Caller refused at 3012.2 ms (`exceeded the 3s budget`); worker completed after the deadline; late result **not** published; subsequent lookup returned the database's real answer (`{}`) with `late_payload_leaked=false`; sessions 0 after | `EXECUTED`/`MEASURED` |
| **H** Failure and cleanup | 3 failures 327.9 / 419.8 / 342.6 ms, all `EligibilityUnavailable` with sanitized messages (no DSN, host, port, role, SQL or driver text); sessions 0 throughout; workers 0; only `MainThread` left; no retry observed (one connection per attempt) | `EXECUTED`/`MEASURED` |

Skipped: none of A–H. Scenario G's *lateness* was injected (see §14 and §20) because it cannot be produced by SQL alone under the approved values.

---

## 10. Measurements

| Metric | Measured | Reference | Evidence |
|---|---:|---:|---|
| Connection acquisition + query (normal, A) | 50.9 / 57.6 ms | — | `MEASURED` |
| Connection acquisition (timeout path, B) | 2025.4 / 2009.1 ms | 2000 ms bound | `MEASURED` |
| Query duration (controlled statement, C1) | 255.4–275.5 ms until cancellation | 250 ms bound | `MEASURED` |
| Statement timeout observed | +5.4 to +25.5 ms overshoot (+2.2 % to +10.2 %) | 250 ms | `MEASURED` |
| Caller elapsed, cancelled real lookup (C2) | 564.9 ms | — | `MEASURED` |
| Caller elapsed, cancelled lookup (E/H) | 311.3–419.8 ms | — | `MEASURED` |
| Caller elapsed, normal lookup (A) | 50.9–57.6 ms | — | `MEASURED` |
| Total budget exit (D, G) | 3012.2 ms | 3000 ms budget | `MEASURED` |
| Worker count baseline / peak / after | 0 / 1 / 0 | capacity 1 | `MEASURED` |
| DB sessions baseline / peak / after | 0 / 1 / 0 | — | `MEASURED` |
| Connection close | verified (sessions return to 0 on every path) | — | `VERIFIED` |
| Backend termination after timeout | verified (14 server-log cancellations, SQLSTATE `57014`, connection reusable in <3 ms) | — | `VERIFIED` |
| Slot release | verified after success, failure and late completion | — | `VERIFIED` |
| Late-result acceptance | **no** | must be rejected | `VERIFIED` |
| Capacity recovery | verified after each scenario | — | `VERIFIED` |
| Resource accumulation | not observed across 6 sequential failures | — | `MEASURED` |

---

## 11. Connection lifecycle

1. Each lookup opens exactly one connection through the bounded opener.
2. `connect_timeout=2` is applied per connection; `statement_timeout=250` travels in that session's `options` — no server-global setting was changed (verified: `SHOW statement_timeout` on a plain connection returns `0`, i.e. the cluster default is untouched).
3. On success, failure and cancellation the connection is closed; `pg_stat_activity` returned to 0 sessions on the test database after every scenario, including while the sampler was running.
4. A cancelled connection is **not** poisoned: after `QueryCanceled`, `SELECT 1` on the same connection succeeded in 0.6–3.0 ms, so the repository scope's rollback-and-close path works on the aborted transaction.
5. No connection was left `idle in transaction`.

`EXECUTED`, `MEASURED`, `VERIFIED`.

---

## 12. Statement termination and cancellation evidence

Client-side evidence alone would be inconclusive, so termination was confirmed on the server:

- The cluster log contains **14** entries of `ERROR: canceling statement due to statement timeout`, emitted by the backends themselves during C1/C2/E/H.
- The client received `psycopg.errors.QueryCanceled` with SQLSTATE **`57014`** and the primary message «canceling statement due to statement timeout» — the server's own error, not a client timer.
- After each cancellation, `pg_stat_activity` showed **0** active statements on the test database: no abandoned operation continued executing.
- The blocked real repository SELECT (C2) was terminated the same way, proving the bound applies to the production statement path, not only to a hand-written probe.
- The backend did not need `Connection.cancel()`: server-side `statement_timeout` sufficed and the session remained usable.

`EXECUTED`, `MEASURED`, `VERIFIED`.

---

## 13. Worker lifecycle

- Workers are named `eligibility-lookup`; peak count never exceeded `max_concurrent = 1` in any scenario, including the repeated-failure run.
- `workers_at_return = 0` for every completed failure, and `thread_names_after = ["MainThread"]` at the end of each script.
- The one case with a worker at return is scenario D/G, where the caller legitimately returned while the worker was still running; that worker then finished, released the slot and left 0 workers behind.
- Capacity is held by the worker, not the caller: with the caller gone at 3012.2 ms, the second request was still refused (0.6 ms) until the worker actually finished — the intended fail-closed coupling.

`EXECUTED`, `MEASURED`, `VERIFIED`.

---

## 14. Late-result behaviour

Sequence actually observed (scenario G):

1. worker performs real DB work (`SELECT count(*) FROM employee`) and stays in flight;
2. caller returns at **3012.2 ms** with `authoritative employee eligibility lookup exceeded the 3s budget for this decision`;
3. the request is expired, so the worker's later `publish_result` is a no-op;
4. a second decision during that window is refused at 0.6 ms (capacity still held) — no queue, no second worker;
5. after the worker finishes, `workers=0`, `sessions=0`;
6. a fresh lookup returns the database's **real** answer (`{}`, no employees) — the late payload (`{P7414R-SYNTH-LATE: true}`) did **not** leak (`late_payload_leaked=false`), and `last_lookup_seconds` was updated only by that successful lookup.

**Caveat (`INCONCLUSIVE` for a real trigger):** under the approved values, SQL cannot outlive the 3 s budget — the statement bound is 250 ms and the connect bound 2 s — so the lateness had to be injected after the DB work. A *real* DB-backed late result was therefore not producible; see F-P7414R-02.

---

## 15. Resource recovery

| Probe | Baseline → after | Evidence |
|---|---|---|
| A (success) | sessions 0→0, workers 0→0 | `MEASURED` |
| B (2 connect timeouts) | sessions 0→0, workers 0→0 | `MEASURED` |
| C (cancel + recovery) | sessions 0→0, 0 active statements; recovery SUCCESS 139.9 ms | `MEASURED` |
| E (6 timeouts) | sessions 0→1→0, workers 0→1→0, threads → 1; recovery 65.0 ms | `MEASURED` |
| F (capacity) | slot refusable then reusable; recovery 83.9 ms | `MEASURED` |
| G (late result) | sessions 0 after worker completion; capacity reusable | `MEASURED` |
| H (3 failures) | sessions 0 throughout; workers 0; `MainThread` only | `MEASURED` |

Pooled across ~14 failures: **no session leak, no worker accumulation, no capacity loss, no retry amplification**.

---

## 16. Failure and unexpected behaviour

1. **First cluster start was lost.** `pg_ctl -w start` blocked on a pipe and the tool's 180 s timeout killed the shell's process tree; the postmaster survived in a crash-reinit loop (`0xC0000142`, «could not reserve shared memory region»). Resolution: stopped that checkpoint-owned process tree with `pg_ctl -m immediate`, cleared the stale pid file, and started the postmaster as a detached background process. Environment artefact, not an application defect.
2. **One probe used the wrong database.** An early `LOCK TABLE employee` was issued against the maintenance database (`/postgres`), producing `ERROR: relation "employee" does not exist`. Measurement script corrected to the test database; no data involved.
3. **A benign readiness probe appears in the log** as `FATAL: role "olibe" does not exist` — `pg_isready` connecting as the OS user. No access occurred.
4. **No unexpected application behaviour** was observed: every failure was the documented `EligibilityUnavailable`, every message was sanitized, and no result was ever produced from a failed lookup.

---

## 17. Findings

**F-P7412-03 — PostgreSQL statement termination and connection lifecycle after timeout → RESOLVED.**

| Claim | Evidence |
|---|---|
| Statement timeout is triggered | `MEASURED` (255.4–275.5 ms for 250 ms) |
| PostgreSQL stops executing the statement | `VERIFIED` (14 server-log cancellations; SQLSTATE `57014`; 0 active statements after) |
| The real repository statement is covered | `VERIFIED` (C2 blocked real SELECT cancelled) |
| Client receives a typed failure | `MEASURED` (`EligibilityUnavailable` ← `QueryCanceled`) |
| Connection closed / recovered | `VERIFIED` (sessions → 0; same connection reusable in <3 ms) |
| Worker terminates and releases its slot | `VERIFIED` (workers 0, capacity reusable) |
| No abandoned operation continues | `VERIFIED` (0 active statements; 0 sessions) |
| Late results are not accepted | `VERIFIED` (no publication, no contamination) |

**F-P7414-01 (from P7.4.14) — cold-start overhead 26 % of budget → SUPERSEDED.** Against a real target the connection-timeout path measured 2025.4 / 2009.1 ms (0.5–1.3 % over the 2000 ms bound), and normal lookups 50.9–57.6 ms. The earlier 2780.9 ms outlier did not recur; it was an environment effect of the unreachable blackhole path, not a systemic 26 % overhead.

---

## 18. Updated F-P7412-03 disposition

**RESOLVED (measured, server-confirmed)** for the finding's own claims, with two residual notes carried as new findings rather than reopening it:

- the bound is enforced server-side and the session survives cancellation;
- resource recovery is complete and bounded by `max_concurrent = 1`;
- the residual risk is *availability*, not *correctness or safety* (F-P7414R-03).

---

## 19. New findings

**F-P7414R-01 — Low (informational): caller-visible latency of a cancelled lookup is 1.2–2.3× the statement bound.**
Measured 311.3–419.8 ms (repeated failures) and 564.9 ms (real repository SELECT blocked by a lock) for a 250 ms statement bound. The excess is connect + cancellation + teardown + close, serialized inside the same decision. It remains comfortably inside the 3 s budget, so no action is implied; it matters only because operators reading "statement timeout 250 ms" may expect 250 ms end-to-end. `MEASURED`.

**F-P7414R-02 — Low (structural limitation): a late result cannot be produced by SQL under the approved values.**
With connect 2 s and statement 250 ms, DB work cannot outlive the 3 s budget, so the expiry path is reachable only through non-SQL stalls. Scenario G therefore proves the *mechanism* (expired request, discarded late publication, no contamination) but not a real DB-triggered instance. Closing this would require either a deliberately misconfigured bound (out of scope — timeout values must not change) or an injectable clock/slow driver at the repository boundary, which is a test-design decision for the owner. `MEASURED`/`INCONCLUSIVE` for a real trigger.

**F-P7414R-03 — Low: one stuck worker blocks all eligibility decisions, with no watchdog.**
Capacity is 1 and the slot is held until the worker truly finishes. Measured: with the caller gone at 3012.2 ms, later decisions were refused at 0.6 ms and would stay refused until that worker ended. This is correct fail-closed behaviour and preserves safety, but there is no bounded worker lifetime or reaper, so availability depends on the worker eventually returning. Proposal only (not implemented): decide whether a worker-lifetime bound or process-level recovery is warranted. `MEASURED`/`PROPOSED`.

---

## 20. Remaining limitations

1. Single-node, loopback, `trust`-auth cluster with default `postgresql.conf` tuning (no `shared_buffers`/`work_mem` tuning, no TLS): latency figures are indicative of this machine, not of a production deployment.
2. Windows scheduling granularity affects the 5–25 ms statement-bound overshoot; Linux results may differ.
3. Scenario G's lateness is injected (§14).
4. No concurrency beyond `max_concurrent = 1` was exercised (the bound makes further concurrency meaningless for this service).
5. No network partitioning, TLS renegotiation or server restart was induced.
6. The unrelated `postgres.exe` on `5432` was never identified or contacted; nothing here says anything about it.
7. No production-readiness claim is made or implied.

---

## 21. Source-change verification

| File | SHA-256 | Status |
|---|---|---|
| `src/eligibility.py` | `f1fb20430346862d381cf70053ea8b0b3ab6126cbb6fe2072d24b46fcbd05189` | unchanged |
| `src/db.py` | `2930529ea4f9da6b85dc54f529201efb8d48149df34896c43f7a6ce3fd9765f2` | unchanged |
| `src/test_database_guard.py` | `6c56cc58ae6a9d28a749f8239b5fcdad038c7c027763f426ab17526567965544` | unchanged |
| `src/db_target.py` | `8d989eb663665686408e93052c93be7f77d0a725552ea502176f72188eaaffc5` | unchanged |

No application source, guard, identity rule or timeout value was modified. `HEAD` is still `204ff6e5f438f2455d66e854ecd96437388b7e96`. `git status --short` shows only untracked checkpoint files.

**Tests:** `pytest tests/test_attendance_eligibility_gate.py tests/test_eligibility_bounded_execution.py tests/test_eligibility_service.py tests/test_live_eligibility_boundary_recovery.py tests/test_live_eligibility_wiring.py -q` → **105 passed**, exit 0.

---

## 22. Artifact and cleanup verification

| Item | Result |
|---|---|
| Cluster stopped | `pg_ctl -m fast stop` → `server stopped`; `pg_isready` → `no response` |
| Port released | `127.0.0.1:55433` free |
| Temp cluster data destroyed | `%TEMP%\p7414r` removed (checkpoint-owned, created by `initdb` in this checkpoint) |
| Checkpoint processes | none running; no `postgres.exe` from this cluster remains |
| Checkpoint DB connections | closed (final `pg_stat_activity`: 0 on the test database) |
| Unrelated 5432 instance | untouched (still PID 4960, its own process tree) |
| Docker daemon / volumes | never started, never modified |
| Retained P7.4.14 artifacts | unchanged — `preflight.py e4a6d2ab…`, `measure_no_db.py a3a5f18a…`, `measure_capacity.py 3052d0a3…` |
| Prior report | unchanged — `ff4385eb…48c` |
| New checkpoint artifacts | `tmp/p7414r/{cluster.sh,provision.py,preflight_r.py,measure_lifecycle.py,measure_late.py}` and this report (untracked) |
| Git operations | none (read-only inspection only) |

---

## 23. Final disposition

**PASS WITH FINDINGS**

A positively verified, isolated, disposable target was created and destroyed within this checkpoint. All eight scenarios executed. F-P7412-03 is resolved with server-side evidence. The findings are `Low`/informational: caller-latency amplification (F-P7414R-01), a structural limitation in producing a truly DB-triggered late result (F-P7414R-02), and availability coupling on a single capacity slot (F-P7414R-03). No remediation was performed; nothing in this report declares production readiness.

---

## 24. Recommended next step — proposal only

1. **Accept F-P7412-03 as resolved** and close it in the findings ledger.
2. Decide whether F-P7414R-03 (no worker-lifetime bound / no reaper) warrants a separate bounded checkpoint — it is an availability decision, not a safety defect.
3. If a DB-triggered late result must be proven, authorize a narrowly scoped test-design decision (injectable clock or slow driver seam at the repository boundary), since changing timeout values is not an option.
4. Optionally promote `tmp/p7414r/provision.py` + `tmp/p7414r/cluster.sh` into a documented, owner-runnable disposable-cluster recipe so future PostgreSQL checkpoints do not start from BLOCKED.

*No P7.4.15 work was started. Awaiting explicit owner authorization.*
