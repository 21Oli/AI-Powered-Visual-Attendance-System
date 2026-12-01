# Phase 7.4.14 — PostgreSQL Timeout & Connection Lifecycle Validation Report

**Checkpoint:** P7.4.14 — measurement-only validation of the P7.4.13 eligibility timeout remediation
**Disposition:** `BLOCKED` — the guard-authorized disposable test database is unreachable in this environment, so no PostgreSQL statement, session or cancellation could be measured.
**Evidence actually produced:** the DB-free half of the plan was executed with the **real** production composition and the **real** driver, and is reported below as `MEASURED`.

No source file was modified. No database was contacted. No Git operation was performed.

Evidence labels used: `EXECUTED`, `MEASURED`, `VERIFIED`, `SOURCE-REVIEWED`, `NOT VERIFIED`, `NOT TESTED`, `INCONCLUSIVE`, `PROPOSED`, `OWNER-APPROVED`.

---

## 1. Executive summary

The primary objective of this checkpoint — establishing whether PostgreSQL operations actually terminate within the configured bounds, and whether sessions, workers and capacity recover — could **not** be achieved. The environment's only guard-authorized test target (`visual_attendance_tier2_test`) is declared on the Docker-Compose hostname `db`, which does not resolve on this machine and whose daemon is not running. The guard therefore returned `CONNECTION_FAILED`, which is a fail-closed refusal, not a verification.

What *was* established, by executing the real composition against unreachable targets:

* With the owner-approved defaults in force (connect **2 s**, statement **250 ms**, total **3 s**, capacity **1**), every failing lookup returned to its caller in **2.007 s – 2.781 s**, inside the 3 s budget, classified as `EligibilityUnavailable` (cause: `DatabaseUnavailableError`), with a **sanitized** message that contained no host, role, DSN or driver text.
* No worker thread ever outlived its caller: at every return `workers_at_return == 0`, peak workers **1**, thread count back to baseline **1** after each attempt, across **7 sequential attempts** — no accumulation.
* Capacity exhaustion was measured against a genuinely in-flight driver connect: the second request was refused in **0.5 ms** with the bounded-capacity message, no queue was created, no second worker was spawned, and the slot was usable again afterwards.
* No retry was observed: one call produced exactly one failed operation and one typed outcome.

**F-P7412-03 remains UNRESOLVED.** Statement termination, server-side session recovery and caller-timeout-while-statement-runs are all `NOT TESTED`, because testing them requires the disposable database that could not be reached without either starting a container against the project's persistent data volume or retargeting the DSN to an unidentified local server — both forbidden by this checkpoint's own restrictions.

---

## 2. Checkpoint objective

Verify empirically, against a dedicated disposable PostgreSQL database, the residual High finding from P7.4.12/P7.4.13:

> **F-P7412-03** — a database connection can outlive the 3 s budget; the operation is never cancelled.

Specifically: whether `statement_timeout` actually terminates the backend operation, whether the client returns promptly, whether connections/workers/slots recover, whether repeated failures accumulate resources, and whether late results are rejected.

This was a validation checkpoint. It did not authorize any change to behaviour.

---

## 3. Scope and restrictions

Authorized: PostgreSQL runtime measurement, connection lifecycle observation, statement timeout validation, worker/resource recovery measurement, repeated failure testing, late-result validation, capacity recovery, sanitized reporting.

Not authorized, and not performed: source changes, refactoring, remediation, timeout changes, new dependencies, camera, face detection/recognition, biometrics, attendance, production database access, Git operations.

Additional constraints honoured: no destructive SQL, no DDL, no truncation, no dropping, no Docker prune, no database environment recreation, synthetic identifiers only, no unbounded loops, no background processes left running, no previous report overwritten.

---

## 4. Preflight results

| # | Check | Result |
|---|---|---|
| 1 | Working directory / repository | `C:\Users\olibe\Desktop\AI-Powered-Visual-Attendance-System` — correct repository `EXECUTED` |
| 2 | Branch / baseline | `main` at `204ff6e5f438f2455d66e854ecd96437388b7e96` `EXECUTED` |
| 3 | Working-tree state | **0** modified, **0** staged, **0** untracked before this checkpoint `EXECUTED` |
| 4 | Pre-existing changes preserved | none existed (the owner committed the P7.4.13 work in `204ff6e5`); nothing was overwritten `VERIFIED` |
| 5 | Earlier reports untouched | P7.4.13 report present, unmodified; no report overwritten `VERIFIED` |
| 6 | Timeout implementation inspected | `src/eligibility.py` §`EligibilityTimeouts`, §`active_status`, §`open_postgres_eligibility`; `src/db.py` §`_with_timeouts` `SOURCE-REVIEWED` |
| 7 | Connection configuration identified | `open_connection(dsn, connect_timeout=…, statement_timeout_ms=…)` → libpq `connect_timeout` + session `options=-c statement_timeout=<ms>` `SOURCE-REVIEWED` |
| 8 | Test DB guards / allowlists identified | `src/test_database_guard.py` (marker `_phase3_test_guard` = `VISUAL_ATTENDANCE_PHASE3_TEST_ONLY`, distinctness vs `ATTENDANCE_DATABASE_URL`, read-only enforcement, ledger cross-check); `src/db_target.py`; `tests/tier2_support.py` `SOURCE-REVIEWED` |
| 9 | Test DB explicitly disposable **and reachable** | disposable by design (`visual_attendance_tier2_test`), **not reachable** — see §5 `NOT VERIFIED` |
| 10 | Target identity verified before connecting | guard attempted; **refused** with `CONNECTION_FAILED` before any query `EXECUTED` |
| 11 | Production DSN cannot be selected | guard's distinctness check passed (declared identities differ); the application DSN was never connected to `VERIFIED` |
| 12 | Server version / environment | **could not be read** (no authenticated session was permitted) `NOT VERIFIED` |
| 13 | Test design reviewed before running | review recorded in §8; only non-destructive, DB-free measurements were run `VERIFIED` |

**Preflight conclusion: condition 9/10 could not be satisfied → the checkpoint is BLOCKED for every scenario that requires the database.** The DB-free scenarios were executed because they were authorized, non-destructive, and produce evidence relevant to the same finding.

---

## 5. Database identity and safety verification (sanitized)

Sanitized declared identities, from `src.db_target.normalized_target_identity` (no user, no password, no DSN text):

| Variable | `(dbname, host token, port)` |
|---|---|
| `ATTENDANCE_DATABASE_URL` (application) | `('attendance', 'db', 5432)` |
| `ATTENDANCE_TEST_DATABASE_URL` (test) | `('visual_attendance_tier2_test', 'db', 5432)` |

Guard outcome (unmodified `src.test_database_guard.verify_test_database`):

```
GUARD_READY checks reached: TEST_DSN_MISSING? no · APP_DSN_MISSING? no · DSN_UNPARSABLE? no
TARGETS_NOT_DISTINCT? no  → declared identities differ (passed)
CONNECTION_FAILED       → could not connect through the configured test DSN
```

Reachability probes (`EXECUTED`, `MEASURED`):

| Target | DNS | TCP 5432 |
|---|---|---|
| `db` (the configured test host) | **fails** (`socket.gaierror`) | not attempted |
| `localhost` / `127.0.0.1` | resolves | open (a host `postgres` process, PID 4960) |

Additional environment facts:

* Docker CLI present; **Docker daemon not running** (`failed to connect to the docker API … dockerDesktopLinuxEngine`).
* Windows service `postgresql-x64-18` is **Stopped**; a `postgres` process is nevertheless listening on `0.0.0.0:5432`. Its role set, databases and provenance are **unknown** and it is **not** the guard-verified target. It was **not** contacted: doing so would require retargeting the DSN (changing the identity this checkpoint must verify) and authenticating with credentials that were never authorized for that server.
* No `psql`, `initdb`, `pg_ctl` or `postgres` client binary is on `PATH`.

**Why the checkpoint did not work around this.** The two available workarounds are both forbidden:

1. *Start the Compose `db` service.* That attaches the project's existing persistent volume (`db-data`), i.e. an **existing database environment**, which §3 forbids; and it would place the application database and its data on the same server as the test database.
2. *Retarget the DSN to `127.0.0.1`.* The host is part of the target identity the guard exists to verify; substituting it would mean measuring a database whose identity was never positively established — exactly the `BLOCKED` condition in §10.

A third option — provisioning a fresh throwaway cluster — was rejected because the project designates Tier-2 provisioning as **owner-only** (`DB_DESIGN.md`: "Owner provisions the dedicated test database and establishes the `phase3_test_guard` marker"), and because it would create a database environment rather than validate an approved one.

**Database safety status: no database was contacted, no authentication was attempted, no statement was executed, nothing was created, altered or deleted.** `VERIFIED` by the code paths used (connect attempts to addresses that refuse/blackhole) and by §20.

---

## 6. Environment details

| Item | Value |
|---|---|
| OS | Windows 11, Git Bash |
| Interpreter | `./.venv/Scripts/python.exe`, Python 3.14.7 |
| Driver | psycopg **3.3.6** (`EXECUTED`, imported lazily by the production code) |
| PostgreSQL server | **not reached** — identity `NOT VERIFIED` |
| Docker | CLI present, daemon **down** |
| Configured bounds under test | connect **2.0 s**, statement **250 ms**, total **3.0 s**, `max_concurrent` **1** (`EXECUTED`: printed from the live `EligibilityTimeouts()` and a live `open_postgres_eligibility()`) |
| Checkpoint artifacts | `tmp/p7414/preflight.py`, `tmp/p7414/measure_no_db.py`, `tmp/p7414/measure_capacity.py` |

---

## 7. Baseline source and working-tree state

| Item | Value |
|---|---|
| Branch / HEAD | `main` / `204ff6e5f438f2455d66e854ecd96437388b7e96` |
| Working tree before | clean (0/0/0) |
| Working tree after | clean apart from this report and `tmp/p7414/` (see §20) |

Source hashes at the start of this checkpoint, matching the P7.4.13 post-edit values exactly (`VERIFIED`):

| File | SHA-256 |
|---|---|
| `src/eligibility.py` | `f1fb20430346862d381cf70053ea8b0b3ab6126cbb6fe2072d24b46fcbd05189` |
| `src/db.py` | `2930529ea4f9da6b85dc54f529201efb8d48149df34896c43f7a6ce3fd9765f2` |
| `src/api_service.py` | `20ff5df014936133b71150a372ead6202fba4172ff5741a2e0e12e44e82a72a0` |
| `src/api.py` | `ca68ac6e86c7dcbd83dd9b6312b2a86d4a450cdb7306a5678bb0d452f0a2eb68` |
| `src/integration_demo.py` | `c7d20fc1a4713bf0607e2a7b17f6a9dce1ce6bf70a91e7f025bf4c5f63512090` |
| `docs/PHASE7_4_13_…_REPORT.md` | `550818fbb967a9a8db69c8458fecd8b11e7f12e53ec82d0482d9a9903bb25265` |

The owner committed the P7.4.13 work between checkpoints, so the baseline advanced from `9f5d759d` to `204ff6e5`; nothing else changed in the validated sources.

---

## 8. Test methodology

Three scripts were created under `tmp/p7414/` and nothing else:

1. **`preflight.py`** — loads the application's own settings (`load_settings()`), prints only booleans and `(dbname, host, port)` identities, runs the unmodified guard, and — only if the guard returns `READY` — would read server version and default `statement_timeout`. It stopped at `CONNECTION_FAILED`.
2. **`measure_no_db.py`** — builds the **real** production service (`open_postgres_eligibility(dsn=…, timeouts=EligibilityTimeouts())`) against two non-database targets and measures each lookup:
   * *blackhole* `10.255.255.1:5432` — libpq's connect bound must fire;
   * *refused/local* `127.0.0.1:1` — the attempt completes without reaching a database.
   Per attempt it records caller elapsed, exception type/message (with a sanitization assertion), peak and final worker count sampled at 10 ms, and `last_lookup_seconds`.
3. **`measure_capacity.py`** — holds the capacity slot with a genuine in-flight libpq connect (worker of the real service, inside `threading`), then issues a second request from another thread and measures the refusal latency, then verifies recovery.

Design rules applied: one call = one decision; identifiers are synthetic (`P7414-SYNTHETIC-000n`) and never reach a database; no timeout value was overridden; no verification was retried to "make it pass"; every number below is a single observed run, not an average dressed as a guarantee.

---

## 9. Scenario-by-scenario results

| Scenario | Requirement | Status | Evidence |
|---|---|---|---|
| **A** Normal PostgreSQL operation | connect, query latency, closure, recovery | `NOT TESTED` — no reachable disposable database | — |
| **B** Connection timeout | duration, classification, bound, worker release, recovery | `EXECUTED` / `MEASURED` (unreachable-target case only) | §10 B |
| **C** Statement timeout | statement actually cancelled, backend termination, client promptness, reuse | `NOT TESTED` — requires the database | — |
| **D** Total execution budget | caller vs. worker completion, cleanup | `PARTIALLY MEASURED` — caller returned inside 3 s on all 7 DB-free attempts; a caller timing out **before** the worker finishes could not be produced with the approved values | §10 D |
| **E** Repeated timeout scenarios | accumulation of workers/sessions/slots | `PARTIALLY MEASURED` — 7 sequential failures, no accumulation; PostgreSQL session counts not measurable | §10 E |
| **F** Worker capacity exhaustion | occupied slot refuses the next request, no queue, no extra worker, recovery | `EXECUTED` / `MEASURED` | §10 F |
| **G** Late-result rejection | caller times out first; late result rejected | `NOT TESTED` — with connect 2 s < total 3 s the worker always finishes first | — |
| **H** Failure and cleanup | propagation, sanitization, worker/slot recovery, no retry | `EXECUTED` / `MEASURED` (DB-free paths) | §10 H |

No scenario produced a state that needed cleanup: no connection was established, no row was written, no session was created.

---

## 10. Actual measurements

### B — connection bound, unreachable targets (`MEASURED`)

| Path | Attempt | Caller elapsed | Classification | Sanitized? | Peak workers | Workers at return |
|---|---|---:|---|---|---:|---:|
| blackhole `10.255.255.1:5432` | 1 | **2 780.9 ms** | `EligibilityUnavailable` (cause `DatabaseUnavailableError`) | yes | 1 | 0 |
| blackhole | 2 | **2 018.7 ms** | same | yes | 1 | 0 |
| blackhole | 3 | **2 007.0 ms** | same | yes | 1 | 0 |
| local `127.0.0.1:1` (SYN dropped by the host stack) | 1 | **2 008.0 ms** | same | yes | 1 | 0 |
| local refused port | 2 | **2 007.7 ms** | same | yes | 1 | 0 |
| local refused port | 3 | **2 014.8 ms** | same | yes | 1 | 0 |
| recovery probe (same service after 3 failures) | 4 | **2 004.6 ms** | same | yes | 1 | 0 |

Observations:

* **The connect bound fires.** Six warm attempts landed in a **7.8 ms** band around 2 009 ms — the 2 s bound, not an indefinite hang. The first attempt took 2 781 ms: **772 ms of cold-start overhead** (driver import, DNS attempt) on top of the bound, still inside the 3 s budget but consuming 93 % of it.
* **The 3 s budget was never exceeded**, so the DB-free path never exercised "caller gives up first".
* **The failure is typed and sanitized**: `authoritative employee eligibility is unavailable (underlying exception type: DatabaseUnavailableError)` — no host, port, role, DSN, SQL or driver text (assertion `sanitized: true` on every attempt, `VERIFIED`).
* `last_lookup_seconds` stayed `None` on every failure — a failed lookup never publishes a duration (`VERIFIED`).
* The local "refused" port did **not** refuse immediately (2 008 ms), i.e. this host silently drops SYNs rather than sending RST; that is an environment property, not an application one, and it is why the two paths look identical.

### D/E — budget and repeated failures (`MEASURED`)

| Metric | Value |
|---|---|
| Caller elapsed range (7 attempts) | 2 004.6 – 2 780.9 ms |
| Budget headroom used (worst) | 2 780.9 / 3 000 ms = **92.7 %** |
| Worker lifetime vs caller return | worker finished **before** the caller in every attempt (`workers_at_return == 0`) |
| Peak concurrent workers | **1** (the configured bound) |
| Threads after each attempt (+250 ms) | **1** (main thread only) |
| Threads after the whole run | **1**, names `['MainThread']` |
| Failed outcomes published | **7 of 7**, all typed `EligibilityUnavailable` |
| Retries observed | **none** (one failed operation per call; no repeated attempt in the transcript) |

### F — capacity exhaustion with a real in-flight connect (`MEASURED`)

| Phase | Value |
|---|---|
| Slot occupied | worker alive, `max_concurrent = 1` |
| Second request outcome | `EligibilityUnavailable` — "the bounded lookup capacity (1) is still occupied by an earlier lookup that has not finished … fails closed without starting a second lookup" |
| Second request elapsed | **0.5 ms** |
| Extra workers spawned for the refused request | **0** (peak stayed 1) |
| Queue created | **none** |
| Holding request elapsed | 2 474.2 ms, then failed with the typed outage |
| After the holder finished | workers **0**, threads **1** |
| Recovery request | accepted (not a capacity refusal), 2 008.8 ms, same typed outage |

### Not measured

Connection acquisition latency for a successful connect, query latency, statement-timeout duration, PostgreSQL session counts, connection-close timing on a real socket, backend termination after `statement_timeout`, and caller-timeout-before-worker-finish: all `NOT TESTED` (see §18).

---

## 11. Worker lifecycle findings

`VERIFIED` (DB-free paths, real service, real driver):

* Exactly one worker thread named `eligibility-lookup` exists per in-flight lookup; peak never exceeded the configured `max_concurrent` (1) across 8 measured lookups plus one held overlap.
* The worker always finished before its caller returned in these scenarios, so no abandoned worker was produced; `threading.enumerate()` returned to `['MainThread']` after every attempt and after each run.
* The refused request created no thread at all — the capacity refusal happens before any thread is started.
* No worker survived a process-level exit; both scripts exited 0 with no lingering process.

`NOT TESTED`: a worker that outlives its caller (requires a lookup whose driver operation exceeds the 3 s budget), and the worker's own exit code path after a server-side cancellation.

---

## 12. PostgreSQL connection lifecycle findings

* No connection was ever established, so close-on-success, close-after-error and close-after-timeout could not be observed on a real socket: `NOT VERIFIED` in this checkpoint.
* What *is* `SOURCE-REVIEWED` and unchanged: `src/db_employee_repository._connection_scope` closes the connection in a `finally` on every path, and the P7.4.13 worker releases the capacity slot only after the reader (and therefore the connection scope) has finished.
* The connection-attempt failures observed here (7 attempts) left no session behind, because no session was created — the TCP connect never completed.

---

## 13. Statement cancellation / termination evidence

**None.** No `statement_timeout` event was produced, no backend was cancelled, no `canceling statement due to statement timeout` error was observed, and no server-side log was read. Claiming cancellation would be unsupported.

`NOT TESTED` — and this is the exact gap F-P7412-03 describes.

---

## 14. Late-result rejection findings

`NOT TESTED`. Producing the intended condition requires a worker that is still running when the caller's 3 s budget expires. With the approved values (connect 2 s, total 3 s) and a target that refuses or blackholes, the connect bound always fires ~1 s before the budget, so the worker is already finished. Manufacturing the condition would require either a reachable database with a slow statement (unavailable) or a shortened total budget (a timeout change, not authorized).

The P7.4.13 offline evidence for this property (scripted clocks, injected readers) remains the only evidence: `VERIFIED` offline, `NOT VERIFIED` against PostgreSQL.

---

## 15. Bounded-capacity recovery findings

`VERIFIED` for the DB-free paths:

* The slot is held while a real driver operation runs (observed with a live worker).
* A request arriving during that window is refused in **0.5 ms** with the capacity message, spawns nothing, queues nothing.
* After the holder fails and its worker exits, the next request is *accepted* by the capacity check (it fails later on the connect, as expected) — the slot was returned by the worker, not by the caller.
* Three sequential failures on the same service instance never produced a capacity refusal on the 4th attempt (recovery probe), i.e. capacity does not leak on failure.

`NOT TESTED`: capacity recovery after a *successful* lookup, and after a server-side statement cancellation.

---

## 16. Resource accumulation analysis

| Resource | Observation |
|---|---|
| Worker threads | peak 1, final 1 (main only); no growth across 7 failures `MEASURED` — **not observed** |
| Capacity slots | 1 available after every failure; no refusal on the recovery probe `MEASURED` — **not observed** |
| PostgreSQL sessions | no session was ever created; accumulation cannot occur on this path `MEASURED` (absence) |
| Sockets / connections | no connection completed; nothing to leak `MEASURED` |
| Processes | both scripts exited 0; no background process left `VERIFIED` |

Verdict for the tested workload: **resource accumulation not observed**. This does not extend to a workload with successful connects and long statements, which was `NOT TESTED`.

---

## 17. Failures and unexpected behavior

| # | Observation | Interpretation |
|---|---|---|
| 1 | Guard returned `CONNECTION_FAILED` for the configured test target | Expected given `db` is a Compose-only hostname and the daemon is down; fail-closed behaviour is correct |
| 2 | `127.0.0.1:1` took 2 008 ms instead of refusing immediately | Host firewall drops SYNs instead of resetting; an environment property, not an application defect. It made the two measurement paths indistinguishable |
| 3 | First blackhole attempt used 2 780.9 ms vs 2 009 ms warm | Cold-start cost (driver import + first DNS attempt) consumes 26 % of the total budget on top of the connect bound |
| 4 | No DB-dependent scenario could run | Preflight blocker (§5); reported, not worked around |

No application defect was discovered, and none was fixed.

---

## 18. Limitations and untested scenarios

Not tested, each for the stated reason:

| Scenario | Reason |
|---|---|
| A — normal operation | no reachable, guard-verified database |
| C — statement timeout / backend termination | same |
| G — late-result rejection with a real driver | requires a worker outliving the 3 s budget; not producible with approved values on an unreachable target |
| Server default `statement_timeout`, server version, role privileges | no authenticated session |
| PostgreSQL session counts (baseline/peak/after) | no sessions created |
| Connection close on a real socket | no socket connected |
| Caller timeout before worker finish | would require changing a timeout value |
| Health of a *successful* lookup (latency, `last_lookup_seconds`) | no reachable database |
| Behaviour of the live camera loop | out of scope and unauthorized |

---

## 19. Source-change verification

`VERIFIED`: no application source or test file was modified in this checkpoint.

| File | SHA-256 at end | Matches start |
|---|---|---|
| `src/eligibility.py` | `f1fb2043…05189` | yes |
| `src/db.py` | `2930529e…9765f2` | yes |
| `src/api_service.py` | `20ff5df0…a72a0` | yes |
| `src/api.py` | `ca68ac6e…2eb68` | yes |
| `src/integration_demo.py` | `c7d20fc1…512090` | yes |
| `docs/PHASE7_4_13_…_REPORT.md` | `550818fb…b25265` | yes |

`git status --short` at the end of the checkpoint lists only this report and the `tmp/p7414/` measurement scripts (§20). No source file is listed as modified.

Relevant non-destructive tests re-run after the measurements:

```
.venv/Scripts/python.exe -m pytest -q tests/test_eligibility_bounded_execution.py \
  tests/test_live_eligibility_boundary_recovery.py tests/test_operator_checkout_freshness.py \
  tests/test_eligibility_service.py tests/test_attendance_eligibility_gate.py
109 passed in 18.06s     (exit 0)
```

This confirms the environment and the offline evidence are unchanged by the measurement work; it is **not** PostgreSQL evidence.

---

## 20. Artifact and cleanup verification

| Artifact | Owner | Status |
|---|---|---|
| `docs/PHASE7_4_14_POSTGRES_TIMEOUT_CONNECTION_LIFECYCLE_VALIDATION_REPORT.md` | this checkpoint | created (did not previously exist, nothing overwritten) |
| `tmp/p7414/preflight.py` | this checkpoint | created; retained as the method record |
| `tmp/p7414/measure_no_db.py` | this checkpoint | created; retained |
| `tmp/p7414/measure_capacity.py` | this checkpoint | created; retained |
| Database objects | — | **none created**; no DDL, no rows, no roles, no databases |
| Connections / sessions | — | none established; nothing to release |
| Processes | — | both scripts exited 0; no background process left |
| Earlier reports / user files | — | untouched (`VERIFIED` via `git status`) |

Cleanup was unnecessary because nothing was created outside the files above. The three scripts are plain text under the existing `tmp/` artifact area, are named for this checkpoint, and are safe to delete by the owner if preferred.

---

## 21. Findings mapped to prior P7.4.12 / P7.4.13 findings

| Prior finding | Severity | P7.4.14 effect |
|---|---|---|
| F-P7412-01 — attendance-boundary recovery escape | High | Remains **REMEDIATED** (offline evidence unchanged); no PostgreSQL path exercised here |
| F-P7412-02 — unbounded lookup workers | High | Offline remediation unchanged; the DB-free measurement independently confirms peak workers = 1, refusal path spawns nothing, threads return to baseline |
| **F-P7412-03 — connection outlives the budget; never cancelled** | High | **Unchanged — still OPEN.** See §22 |
| F-P7412-04 — request-scoped row authorized check-out | Medium | Offline evidence unchanged |
| F-P7412-05 — post-deadline result accepted | Medium | Offline evidence unchanged; not re-exercised against a driver |
| F-P7412-06 — duration not compared with budget | Low | `last_lookup_seconds` stayed `None` on failure as designed (`MEASURED`, minor corroboration) |
| F-P7412-07 — `BaseException` swallowed in the worker | Low | Failure surfaced as a typed, sanitized outage on all 7 attempts (`MEASURED`) |
| F-P7412-08 — conninfo fidelity / timeout representability | Low | `connect_timeout=2` demonstrably reached libpq (2 009 ms) (`MEASURED`, minor corroboration) |
| F-P7412-09 — injection seams unguarded | Low | Unchanged; the measurement used the same seam the production CLI does not |
| F-P7412-10 — permissive doubles in tooling | Low | Unchanged |
| **F-P7414-01 (new)** — cold-start overhead consumes 26 % of the total budget | Low, informational | New observation, see §17 #3; no remediation performed or proposed as authorized work |

---

## 22. Updated status of F-P7412-03

**Status: `OPEN` — `NOT VERIFIED`, unchanged severity (High).**

What this checkpoint adds:

* The *count* claim is independently corroborated outside the offline suite: with a real driver, peak concurrent workers/operations stayed at 1, a concurrent request was refused in 0.5 ms, and nothing accumulated across 7 failures (`MEASURED`).
* The *connect* bound is real and observable: 2 009 ms warm (`MEASURED`).

What remains entirely unestablished:

* Whether an executing statement is terminated at 250 ms.
* Whether the backend operation ends at that point, and how long the server-side work continues after the client has returned.
* Whether the connection is closed promptly after such a termination, and whether the session is reusable.
* Whether a caller can time out while the underlying PostgreSQL work continues (the scenario the finding is about).

No claim in this report should be read as evidence of PostgreSQL cancellation.

---

## 23. Recommendations for the next checkpoint (proposals only)

`PROPOSED`, for the owner's decision. None was implemented.

1. **P7.4.14-R (re-run, same scope):** make the authorized test target reachable without touching an existing database environment — either the owner starts Docker Desktop and brings up a *dedicated* test database service with its own volume, or the owner supplies a `ATTENDANCE_TEST_DATABASE_URL` pointing at a disposable local instance with the `_phase3_test_guard` marker present. Nothing else in this checkpoint's plan needs to change; the scripts and scenarios are ready.
2. **Consider a cold-start note in the timeout documentation:** the first lookup in a process can consume up to ~28 % more of the 3 s budget than a warm one (2 781 ms vs 2 009 ms). Whether that matters is an owner judgement; changing a bound is not proposed here.
3. **Do not add caller-side `Connection.cancel()`** until C and G have been measured — the measurement, not the assumption, should decide.
4. If the owner prefers not to provision a database at all, close F-P7412-03 explicitly as "accepted residual, unverified" rather than leaving it open indefinitely; that is a policy decision, not a technical one.

---

## 24. Final disposition

`BLOCKED`

Reason: the only guard-authorized, disposable PostgreSQL target cannot be reached from this environment (`CONNECTION_FAILED`; the configured host `db` exists only inside the Docker-Compose network, whose daemon is not running), and every workaround available (starting the project's existing database environment, retargeting the DSN to an unidentified local server, or provisioning a new cluster that the project designates owner-only) is outside this checkpoint's authorization or would violate its database-safety rules.

The DB-free half of the plan was executed and is reported as `MEASURED` — it corroborates the bounded worker/capacity claims and the connect bound, and it confirms sanitized failure output — but it cannot substitute for statement-cancellation and session-lifecycle evidence. **F-P7412-03 is unresolved.**

No production readiness is claimed. No source change, remediation or advance to P7.4.15 was made; the checkpoint stops here for the owner's review.
