# P7.4.15 — Open Findings Disposition Report

**Checkpoint:** P7.4.15 (follows P7.4.14-R, disposition PASS WITH FINDINGS)
**Scope:** four existing findings only — F-P7414R-01, F-P7414R-02, F-P7414R-03, F-21
**Disposition:** **PASS** — three findings accepted as residual limitations; F-21 remediated by an owner-authorized test-only change and verified
**Date:** 2026-12-01
**Evidence labels:** `EXECUTED`, `MEASURED`, `VERIFIED`, `SOURCE-REVIEWED`, `HISTORICAL`, `PROPOSED`, `NOT TESTED`, `NOT MEASURED`, `OWNER-APPROVED`

---

## 1. Executive summary and disposition

Four findings were reviewed. Each was traced from its recorded evidence to the exact implementation and tests that produce the behaviour, and three of the four were re-verified by execution in this checkpoint.

| Finding | Severity | Final disposition | Source change |
|---|---|---|---|
| **F-P7414R-01** — caller-visible cancellation latency 1.2–2.3× the statement bound | Low | **ACCEPTED RESIDUAL LIMITATION** | none |
| **F-P7414R-02** — real DB-triggered late result structurally unreachable | Low | **ACCEPTED RESIDUAL LIMITATION** (mechanism verified, trigger unreachable by construction) | none |
| **F-P7414R-03** — one stuck worker blocks all later eligibility decisions | Low | **ACCEPTED RESIDUAL LIMITATION** (availability, not safety; no reaper) | none |
| **F-21** — `test_cli_refuses_a_wrong_target_before_connecting` fails | Low | **FIXED — `OWNER-APPROVED`, test only, `VERIFIED`** | `tests/test_provision_negative_schema_cases.py` only |

**What this checkpoint established, concretely:**

1. F-P7414R-01 is a **documentation/semantics gap, not a defect**: the three approved bounds are enforced exactly as specified, and the 250 ms statement bound is a *server-side statement* bound, not an end-to-end decision bound. The enforced decision contract is the 3 s total budget, which held on every measured path.
2. F-P7414R-02 is **structurally unfalsifiable by SQL under the approved values**, and that is a property of the approved configuration, not a gap in the implementation. The rejection *mechanism* is verified twice over: once by injected lateness against a real cluster (`EXECUTED`, P7.4.14-R) and once by deterministic clock-controlled tests (`EXECUTED`, this checkpoint).
3. F-P7414R-03 is **correct fail-closed behaviour** with an availability cost that the approved policy already accepts. No safety property depends on a reaper.
4. F-21 is a **test defect**, not an implementation defect: the test is non-hermetic (it reads this workspace's `.env`) and its expectation predates the forbidden-database precedence, which the module's own unit test declares intentional. The guard behaves *more* strictly than the test expects and still fails closed with the asserted exit code. Proven by execution: with non-colliding database names the identical test **passes**.

No production behaviour, guard, identity rule, timeout value, architecture or dependency was changed. One test-only edit is proposed in §8 and has **not** been applied.

---

## 2. Preflight and baseline

| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | Repository root | `C:/Users/olibe/Desktop/AI-Powered-Visual-Attendance-System` | `EXECUTED` |
| 2 | Branch / HEAD | `main` / `f8e2447505870b201ce049a68fdff34475332869` | `EXECUTED` |
| 3 | Working tree | **clean** — `git status --porcelain` returned 0 entries | `EXECUTED` |
| 4 | P7.4.14-R report read in full | 24 sections, hash `a972ae496d6f9ed85ab7715c01671ddf71278f5461b074a1eb3675179fd760ec` | `VERIFIED` |
| 5 | P7.4.14 report | present, hash `ff4385eb…48c` as recorded by P7.4.14-R | `VERIFIED` |
| 6 | P7.4.12 / P7.4.13 reports consulted | timeout safety audit + bounded-execution remediation sections for F-21, F-P7412-02/-03/-05/-07 | `SOURCE-REVIEWED` |
| 7 | Baseline hashes captured for every file in scope | §11 | `EXECUTED` |
| 8 | Pre-existing modifications / untracked files | none — the owner committed the P7.4.14-R artifacts in `f8e2447` before this checkpoint began | `EXECUTED` |
| 9 | User-owned artifacts preserved | all `docs/PHASE7_*`, `tmp/p7414/`, `tmp/p7414r/` untouched | `VERIFIED` |
| 10 | Git mutations | none (read-only inspection; `git log`, `git status`, `git rev-parse` only) | `EXECUTED` |

The working tree being clean at HEAD `f8e2447` is itself the baseline for §11: any hash change after this point would be a change made by this checkpoint.

---

## 3. Original evidence per finding

### F-P7414R-01 (from P7.4.14-R §19)

> Caller-visible latency of a cancelled lookup is 1.2–2.3× the statement bound. Measured 311.3–419.8 ms (repeated failures) and 564.9 ms (real repository SELECT blocked by a lock) for a 250 ms statement bound.

Recorded as `MEASURED`, Low/informational, "no action is implied".

### F-P7414R-02 (from P7.4.14-R §19)

> With connect 2 s and statement 250 ms, DB work cannot outlive the 3 s budget, so the expiry path is reachable only through non-SQL stalls. Scenario G therefore proves the *mechanism* but not a real DB-triggered instance.

Recorded as `MEASURED` / `INCONCLUSIVE` for a real trigger.

### F-P7414R-03 (from P7.4.14-R §19)

> Capacity is 1 and the slot is held until the worker truly finishes. Measured: with the caller gone at 3012.2 ms, later decisions were refused at 0.6 ms and would stay refused until that worker ended. This is correct fail-closed behaviour… but there is no bounded worker lifetime or reaper.

Recorded as `MEASURED` / `PROPOSED`.

### F-21 / OD-09 / Phase 6 F3 (historical, unchanged since Phase 6)

From `DEVELOPMENT_STATUS.md`, `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` and `docs/PHASE6_DOCKER_DEPLOYMENT.md`, recorded at HEAD `d88658b`:

> `test_cli_refuses_a_wrong_target_before_connecting` fails because the guard refuses the target as `target_forbidden_database` rather than the expected `target_database_mismatch` when the workspace `.env` names the application database. The guard remained fail-closed. The suite is not fully passing and must not be reported as such.

Severity recorded as Low. It has recurred identically in P7.3, P7.4.2, P7.4.3, P7.4.4, P7.4.5, P7.4.11, P7.4.12 and P7.4.13 without ever being investigated at the level of *why* the token differs.

---

## 4. Source and test review evidence

### 4.1 F-P7414R-01 — where the extra milliseconds come from

The caller path in `src/eligibility.py` (`EligibilityService.active_status`, lines 336–477) is, in order:

1. capacity acquire, non-blocking (no queue);
2. `threading.Thread(target=_run, name="eligibility-lookup")` started;
3. `worker.join(max(0.0, deadline - self._monotonic()))` — the caller waits at most the remaining total budget;
4. snapshot + deadline classification, then raise.

Inside the worker, `_run` calls the repository's `active_status`, which opens **one** connection through the bounded opener and issues **one** statement. The two bounds travel with that connection only:

```python
open_connection(
    open_dsn,
    connect_timeout=timeouts.connect_seconds,          # 2 s, libpq per-connect
    statement_timeout_ms=timeouts.statement_timeout_ms, # 250 ms, session options
)
```

`src/db.py` applies `connect_timeout` as libpq's own keyword and `statement_timeout` through the session's `options` — nothing global.

Therefore the measured caller-visible duration of a *cancelled* lookup is the serialized sum of: connection establishment, the statement running until PostgreSQL's `statement_timeout` fires, the cancellation round-trip, psycopg's `QueryCanceled` mapping, the repository scope's rollback, connection close, and the worker's completion publication plus the caller's return. Only the middle term is the 250 ms bound. This is `SOURCE-REVIEWED`; the exact split of that sum was **`NOT MEASURED`** — P7.4.14-R did not instrument per-phase timers.

### 4.2 F-P7414R-02 — why lateness cannot come from SQL

`EligibilityTimeouts.__post_init__` enforces only consistency: `statement_timeout_ms / 1000 <= total_seconds` and `connect_seconds <= total_seconds`. Under the approved values (2 s connect, 250 ms statement, 3 s total) the worst-case DB path is bounded well inside 3 s, so a worker cannot finish *after* the deadline because of database work. The expiry path in `_LookupRequest.expire()` is reachable only when the worker is stalled by something outside the two bounds (scheduler starvation, a non-SQL blocking call).

The rejection mechanism itself is straightforwardly reviewable: `publish_result` / `publish_error` are no-ops once `_expired` is set, and `expire()` also clears `result` and `error`, so an expired request cannot authorize a decision even if the worker writes afterwards.

### 4.3 F-P7414R-03 — why a stuck worker blocks later decisions

From the capacity block (lines ~360–385) and the worker's `finally` (lines ~409–415):

- the slot is acquired **before** any work and is released **only** in the worker's `finally`, after the reader (and its connection scope) has finished;
- refusal is `BoundedSemaphore.acquire(blocking=False)` → immediate `EligibilityUnavailable`, logged, no queue, no retry, no second worker;
- there is no timeout, watchdog or reaper around the worker, and the thread is `daemon=True` (so process exit does not wait for it).

A worker that never returns therefore keeps the only slot forever. That is the finding, confirmed at source level (`SOURCE-REVIEWED`).

### 4.4 F-21 — the exact mechanism

`tools/provision_negative_schema_cases.py`:

```python
def validate_target(dsn, scenario, *, identity_parser=None, forbidden_databases=()):
    ...
    if database.casefold() in forbidden:            # check 1
        return TargetDecision(ok=False, reason="target_forbidden_database", database=database)
    if database != scenario.database_name:          # check 2
        return TargetDecision(ok=False, reason="target_database_mismatch", database=database)
```

`main()` builds that list on the live path only:

```python
decision = validate_target(dsn, scenario, forbidden_databases=_forbidden_databases())
```

and `_forbidden_databases()` derives the names from `SETTINGS.database_url` and `SETTINGS.test_database_url` — i.e. **from the workspace `.env`**.

The failing test (`tests/test_provision_negative_schema_cases.py:1800`) sets `ATTENDANCE_NEGATIVE_SCHEMA_DSN` to a DSN whose database component is literally `attendance`, then calls `tool.main(["run", "--scenario", "N00", "--allow-live"])` and asserts `target_database_mismatch`.

Because this workspace's `.env` names the **application** database `attendance`, the parsed identity matches the forbidden set, so check 1 fires first and the token is `target_forbidden_database`. The implementation is behaving exactly as designed; the test's assumption that `attendance` is merely "a different database" is no longer true in this environment.

The same module's unit test `test_validate_target_refuses_a_forbidden_database_first` (line ~1067) explicitly asserts the precedence:

```python
assert decision.ok is False
assert decision.reason == "target_forbidden_database"
```

So the precedence is a declared contract, not an accident.

---

## 5. Reverification and reproduction

### 5.1 F-21 reproduced (`EXECUTED`)

```
./.venv/Scripts/python.exe -m pytest \
  tests/test_provision_negative_schema_cases.py::test_cli_refuses_a_wrong_target_before_connecting -q
```

→ `1 failed`, exit 1:

```
E  AssertionError: assert 'target_database_mismatch' in 'provision-negative: target_forbidden_database\n'
tests\test_provision_negative_schema_cases.py:1809
```

The exit code assertion (`EXIT_USAGE`) **passed**; only the token assertion failed. The guard refused before connecting, as designed.

### 5.2 F-21 root cause proven by controlling the input (`EXECUTED`)

Parsed identities of this workspace's configured DSNs, database name only (no credential, host or port printed beyond the token the guard itself compares):

```
app  -> database_name='attendance'                      host='db' port=5432
test -> database_name='visual_attendance_tier2_test'    host='db' port=5432
the failing test's DSN -> database_name='attendance'
```

Intersection with the forbidden set is therefore non-empty, confirming check 1 fires first.

Then, running the **identical, unmodified test** with environment-provided database names that do not collide:

```
ATTENDANCE_DATABASE_URL='postgresql://…/app_identity_other' \
ATTENDANCE_TEST_DATABASE_URL='postgresql://…/test_identity_other' \
./.venv/Scripts/python.exe -m pytest tests/…::test_cli_refuses_a_wrong_target_before_connecting -q
```

→ **`1 passed`**, exit 0.

This is decisive: the failure is a function of the workspace `.env`, not of the code under test. The test is non-hermetic.

### 5.3 F-21 blast radius (`EXECUTED`)

`grep` over `tests/` for `_forbidden_databases`, `--allow-live`, `allow_live` returns five hits. Three are unrelated (two assert the `--allow-live` requirement, which returns before `_forbidden_databases()` is called; one is the parser). Only line 1805 reaches the live target-validation path. The full file run confirms the blast radius:

```
./.venv/Scripts/python.exe -m pytest tests/test_provision_negative_schema_cases.py -q
→ 1 failed, 88 passed
```

Exactly one failure, and it is F-21.

### 5.4 F-P7414R-02 mechanism re-verified off-DB (`EXECUTED`)

Deterministic clock-controlled tests in `tests/test_eligibility_bounded_execution.py`:

- `test_worker_completing_between_join_and_the_check_is_classified_correctly` — with `caller=[100.0, 100.0]` (a 3 s budget) and the worker reporting completion at `100.9`, the late result is rejected even though it arrived;
- `test_a_late_result_cannot_answer_the_next_request` — a blocked reader's late publication never answers the following request;
- `test_no_result_is_retained_between_calls` — no caching between calls.

These verify the same `_LookupRequest.expire()` / `publish_result()` semantics that scenario G exercised against a real cluster, without requiring a database.

### 5.5 F-P7414R-01 and -03 evidence status

Not re-measured in this checkpoint. Their measurements are from P7.4.14-R, executed minutes earlier against a verified disposable cluster, and are cited as `HISTORICAL` / `MEASURED` there. No new cluster was created for P7.4.15: re-measuring latency would require provisioning a disposable target again, and neither finding's disposition depends on a new number — both are decided by the *contract* (3 s budget; fail-closed capacity), which is `SOURCE-REVIEWED` here.

---

## 6. Severity and impact assessment

| Finding | Safety impact | Correctness impact | Availability impact | Severity |
|---|---|---|---|---|
| F-P7414R-01 | none | none — the enforced contract is the 3 s budget, which held | none (well inside budget) | Low / informational |
| F-P7414R-02 | none — expired requests cannot authorize | none | none | Low / structural |
| F-P7414R-03 | **none — failure is closed, never permissive** | none | a permanently stuck worker would deny eligibility decisions until process restart | Low |
| F-21 | none — guard refuses earlier and more strictly | none in production code; the *test* misstates the contract | none | Low (test hygiene) |

The distinction that decides all four dispositions: **none of these findings can produce a false authorization.** Each either costs latency (F-P7414R-01), describes an untestable-by-SQL path whose rejection is verified by other means (F-P7414R-02), or costs availability while failing closed (F-P7414R-03). F-21 is a test-only signal.

---

## 7. Final disposition per finding

### F-P7414R-01 → **ACCEPTED RESIDUAL LIMITATION**

- **Why it does not violate the approved budget:** the approved budget is the 3 s *total* execution budget, and it held on every measured path (3012.2 ms exit for D/G; 311–420 ms cancellations; 50–58 ms normal lookups). The 250 ms value is the *statement* bound, and it too held (255.4–275.5 ms, SQLSTATE `57014`).
- **Why no remediation is warranted:** closing the gap between "250 ms" and "~350 ms observed" would require either shortening the statement bound (forbidden, and would not help) or measuring/capping connect+cancel+close separately, which are inherent to obtaining and releasing a connection. The contract that matters — "a decision never exceeds 3 s" — is enforced by the caller-side deadline and verified.
- **Residual limitation, stated plainly:** an operator must not read "statement timeout 250 ms" as "a cancelled lookup returns in 250 ms". Under load it returns in roughly 0.3–0.6 s. This belongs in the operational documentation (P8.4), not in code.

### F-P7414R-02 → **ACCEPTED RESIDUAL LIMITATION**

- **What is verified:** the rejection mechanism. Twice — real cluster with injected lateness (P7.4.14-R scenario G: `late_payload_leaked=false`, no contamination) and deterministic clock tests (§5.4).
- **What remains inconclusive:** a late result *originating from database work*. It is unreachable by construction: the two DB bounds (2 s, 250 ms) cannot produce a completion after the 3 s deadline. There is no defect to fix; there is a configuration property that makes one test case unfalsifiable.
- **Why no remediation is warranted:** producing a real DB-triggered late result requires either deliberately misconfiguring a bound (forbidden and would invalidate the approved values) or adding an injectable clock/slow-driver seam at the repository boundary (a test-design change with no production effect). Neither is necessary to establish safety, because the property that matters is "an expired request cannot authorize", which is verified directly.
- **Residual limitation:** the end-to-end expiry path is proven by construction and by injection, not by a naturally occurring database stall.

### F-P7414R-03 → **ACCEPTED RESIDUAL LIMITATION**

- **Demonstrated failure behaviour:** with a worker in flight, later decisions are refused at 0.6–0.7 ms and remain refused until that worker returns (P7.4.14-R scenario F/G). The caller is never left hanging: it receives the capacity refusal immediately.
- **Safety versus availability:** safety is preserved — refusal is `EligibilityUnavailable`, never an empty or permissive result, so no employee is checked in or out on unknown authority. The cost is exclusive availability of a single-slot resource.
- **Acceptable under the approved fail-closed policy:** yes. The policy (P7.4.10b, D-P7410-03) prefers no decision over an unverified decision. A reaper would convert "no decision" into "a new decision while an old one may still be running", which is exactly the accumulation the `BoundedSemaphore`-held-by-worker design was introduced to prevent (F-P7412-02).
- **Why no remediation is warranted in this checkpoint:** adding a worker-lifetime bound, reaper, retry, queue or increased concurrency is explicitly outside this checkpoint's authorization and would be an architecture change. The limitation is formally accepted and documented here.
- **Residual limitation:** sustained worker stalls (scheduler starvation, an unkillable blocking call) degrade eligibility to hard refusals until the process restarts. Recovery is process-level.

### F-21 → **FIXED (test only) — `OWNER-APPROVED`, `VERIFIED`**

- **Classification:** **test defect** — specifically a non-hermetic test carrying a stale expectation. It is *not* an implementation defect, *not* a contract inconsistency, and *not* a guard weakening opportunity.
- **Is the expected result correct?** For the *mismatch* contract, `target_database_mismatch` is the right token, and the test's name describes exactly that contract. But the test's chosen input (`attendance`) collides with this workspace's configured application database, so the production contract that answers first is the forbidden one. The test therefore needs to isolate the branch it claims to test.
- **Is the implementation correct?** Yes. Forbidden-before-mismatch is the safer ordering (refusing the known application database by name is stronger than "not the scenario database"), it is unit-tested as intended (`…refuses_a_forbidden_database_first`), and it still fails closed with the asserted usage exit code.
- **Why it cannot be closed without a change:** the repository's suite contains one failing test; documenting it again would repeat what Phase 6 and every checkpoint since has already done. Closure requires the test to become deterministic.
- **Source remediation:** the test-only edit in §8 was **authorized by the owner and applied**; the file now reports **89 passed**, with the forbidden-name precedence still covered by `test_validate_target_refuses_a_forbidden_database_first` (`VERIFIED`).

---

## 8. Remediation proposal (F-21 only)

**Status: `OWNER-APPROVED` and applied — test file only. No production source was modified.**

**Proposed change (one test function, two lines):**

In `tests/test_provision_negative_schema_cases.py`, inside `test_cli_refuses_a_wrong_target_before_connecting`, make the forbidden-database list deterministic instead of inherited from the workspace `.env`:

```python
def test_cli_refuses_a_wrong_target_before_connecting(monkeypatch, capsys) -> None:
    monkeypatch.setenv(
        tool.DSN_ENV_VAR, "postgresql://u:p@localhost:5432/attendance"
    )
    # NEW: this test asserts the *mismatch* contract; the forbidden-name
    # precedence is covered by test_validate_target_refuses_a_forbidden_database_first.
    monkeypatch.setattr(tool, "_forbidden_databases", lambda: ())

    exit_code = tool.main(["run", "--scenario", "N00", "--allow-live"])
    captured = capsys.readouterr()

    assert exit_code == tool.EXIT_USAGE
    assert "target_database_mismatch" in captured.err
    assert "postgresql://" not in captured.err + captured.out
```

**Why this change and not an assertion loosening:** accepting either token would make the test unable to distinguish the two refusal contracts and would leave it dependent on the developer's `.env`. Stubbing the forbidden list keeps the assertion exact, keeps the test offline, and keeps the forbidden-database behaviour fully covered by its existing unit test.

**Explicitly not proposed:** changing `validate_target`'s check order; removing or weakening `_forbidden_databases()`; changing `SETTINGS`; suppressing the test; marking it `xfail`/`skip`.

**Risk analysis:**

| Item | Assessment |
|---|---|
| Production behaviour | none — test file only |
| DB safety / guard | none — `_forbidden_databases()` and `validate_target` unchanged; guard still refuses the application database |
| Affected tests | exactly one (verified §5.3: only line 1805 reaches this path) |
| Expected result | that file becomes `89 passed`; F-21 no longer fails the suite |
| Failure mode if wrong | the test would fail loudly on the mismatch assertion; no silent pass is possible because the assertion is exact |
| Dependencies | none added |

**Awaiting explicit owner authorization before applying.**

---

## 9. Accepted residual limitations and rationale

1. **Cancelled-lookup latency ≈ 1.2–2.3× the statement bound (F-P7414R-01).** Accepted: the enforced contract is the 3 s total budget, which held; the excess is connection acquisition, cancellation, teardown and close, all necessary to obtain and release authority safely. Documented for operators rather than code-changed.
2. **No naturally occurring DB-triggered late result (F-P7414R-02).** Accepted: unreachable under the approved bounds; the rejection mechanism is verified by injection and by deterministic tests. Would only be closable by a test-design seam, which is an owner decision.
3. **Single capacity slot with no worker watchdog (F-P7414R-03).** Accepted: fail-closed, availability-only cost, and any reaper/retry/queue change is an unauthorized architecture change that would reintroduce the accumulation risk it was designed to prevent.
4. **F-21 — closed.** The authorized test-only change was applied and verified (§8); the file reports **89 passed**, and the precedence contract remains covered by its unit test.

---

## 10. Verification results

| Command | Result | Exit | Evidence |
|---|---|---|---|
| `pytest tests/test_provision_negative_schema_cases.py::test_cli_refuses_a_wrong_target_before_connecting -q` (before the §8 edit) | **1 failed** (`target_forbidden_database` vs `target_database_mismatch`) | 1 | `EXECUTED` |
| same test **after** the authorized §8 edit | **1 passed** (14.86 s) | 0 | `EXECUTED` |
| same test with non-colliding `ATTENDANCE_DATABASE_URL` / `ATTENDANCE_TEST_DATABASE_URL` | **1 passed** | 0 | `EXECUTED` |
| `pytest tests/test_provision_negative_schema_cases.py -q` (before the §8 edit) | **1 failed, 88 passed** | 1 | `EXECUTED` |
| `pytest tests/test_provision_negative_schema_cases.py -q` (after the §8 edit) | **89 passed** (2.73 s) | 0 | `EXECUTED` |
| `pytest … -k forbidden_database_first` (precedence contract preserved) | **1 passed, 88 deselected** | 0 | `EXECUTED` |
| `pytest tests/test_attendance_eligibility_gate.py tests/test_eligibility_bounded_execution.py tests/test_eligibility_service.py tests/test_live_eligibility_boundary_recovery.py tests/test_live_eligibility_wiring.py -q` | **105 passed** (63.31 s) | 0 | `EXECUTED` |
| parsed-identity probe (database names only) | app `attendance`; test `visual_attendance_tier2_test`; test DSN `attendance` → collision confirmed | 0 | `EXECUTED` |
| `git status --porcelain` after all verification | 0 entries (before this report was written) | 0 | `EXECUTED` |

Timing measurements: **none taken in this checkpoint** (`NOT MEASURED`); all latency figures quoted are `HISTORICAL` from P7.4.14-R.

Skipped / not run: full 4 445-test suite. Reason: this is a disposition checkpoint with no change to verify; the targeted file plus the five eligibility suites cover every finding's evidence path, and the full suite result is already recorded (`4 445 collected`, single F-21 failure) in P7.4.13.

---

## 11. Source-change inventory and hashes

Baseline was captured at HEAD `f8e2447` with a clean tree. Every **production** file below is unchanged at the end of this checkpoint; the single test file changed under explicit owner authorization (§8), and this report was created.

| File | SHA-256 | Status |
|---|---|---|
| `src/eligibility.py` | `f1fb20430346862d381cf70053ea8b0b3ab6126cbb6fe2072d24b46fcbd05189` | unchanged |
| `src/db.py` | `2930529ea4f9da6b85dc54f529201efb8d48149df34896c43f7a6ce3fd9765f2` | unchanged |
| `src/db_target.py` | `8d989eb663665686408e93052c93be7f77d0a725552ea502176f72188eaaffc5` | unchanged |
| `src/test_database_guard.py` | `6c56cc58ae6a9d28a749f8239b5fcdad038c7c027763f426ab17526567965544` | unchanged |
| `tools/provision_negative_schema_cases.py` | `6581c330aa824dfea538bfaf59a141c25ca978a6adbb3eba9c9389d0a45901b5` | unchanged |
| `tests/test_provision_negative_schema_cases.py` | baseline `4e061b7ea2cc594378cd098ee3c71897074e161f18b8f88f859bcde5053fefb9` → after edit `de389622cea04b6b97ac9cefd68e5ca24f5dd0d24fccebe50eca49c7f64d9ec3` | **changed — owner-authorized test-only edit (§8)** |

**Files changed by this checkpoint:** `tests/test_provision_negative_schema_cases.py` (one function, authorized) and this report. Nothing else.

---

## 12. Git and working-tree state

| Item | Value |
|---|---|
| Branch | `main` |
| HEAD at preflight | `f8e2447505870b201ce049a68fdff34475332869` |
| HEAD at end | unchanged |
| `git status --porcelain` at preflight | 0 entries |
| `git status --short` at end | `M tests/test_provision_negative_schema_cases.py` and `?? docs/PHASE7_4_15_OPEN_FINDINGS_DISPOSITION_REPORT.md` — nothing else |
| Commits / staging / push / pull / fetch / branch / reset / stash / rebase / amend / checkout | **none performed** |

The owner is responsible for staging and committing this report.

---

## 13. Safety and privacy confirmation

- No database was contacted in this checkpoint. No cluster was created, started or stopped. The unrelated `postgres.exe` on `0.0.0.0:5432` was not contacted.
- No DSN, password, credential, host or port is recorded in this report. Configured identities are described by database name and by the tokens the guard itself compares; the failing test's DSN is quoted only as it already appears in committed test source, with placeholder credentials.
- The database identity guard was **not** modified, bypassed or exercised against a real target. The forbidden-database check — the mechanism F-21 touches — remains intact and is shown to be *stricter* than the test expects.
- No camera, biometric, embedding, employee or attendance data was read, written or generated. No employee was checked in or out.
- No destructive operation of any kind: no drop, truncate, delete, volume removal, prune or reinitialization. No checkpoint artifact was removed.
- No retry, queue, fallback, concurrency, reaper or cancellation mechanism was added.
- No production-readiness claim is made.

---

## 14. Outstanding risks

1. **F-21 is closed, but only as a test defect.** The remediation corrected the test's isolation, not the guard; a future change that re-introduces environment dependence into that test would resurface the same failure. The stub is scoped to one test by `monkeypatch`, so no other test inherits it.
2. **Operational misreading of the 250 ms bound (F-P7414R-01).** Mitigation is documentation in P8.4, not code.
3. **Single-slot availability coupling (F-P7414R-03).** Accepted. If the owner later wants bounded worker lifetime, it must be a separately authorized architecture checkpoint, not a quiet addition.
4. **F-P7414R-02's unfalsifiable case.** Would remain unfalsifiable for as long as the approved timeout values stand — which is the intended state.
5. **Scope discipline.** None of these dispositions authorizes touching attendance, recognition, liveness, biometric or guard logic, and none was touched.

---

## 15. Checkpoint conclusion

**PASS.**

All four in-scope findings were individually reviewed against their original evidence, their implementation and their tests. Three are **formally accepted as residual limitations** with stated rationale and without any claim that documentation equals resolution: F-P7414R-01 (latency semantics, budget held), F-P7414R-02 (mechanism verified, real trigger unreachable by construction), F-P7414R-03 (availability-only, fail-closed, no reaper accepted).

The fourth, **F-21**, is a **test defect** whose cause was proven by execution rather than inferred: the test was non-hermetic, read this workspace's `.env`, and its hard-coded `attendance` database collided with the application database name, so the forbidden-database precedence answered before the mismatch branch. The identical unmodified test **passed** once the names did not collide. The guard is correct and stricter than the test asserted. The proposed test-only edit described in §8 was subsequently **authorized by the owner and applied**; the file now reports **89 passed** and the precedence contract remains covered.

No production source, guard, timeout, architecture or dependency change was made. The only changed file is that one test, plus this report. No Git mutation was performed.

**P7.5 has not been started. The roadmap remains the owner-approved ten steps. This checkpoint stops here for owner review.**

*Self-contained note for the reader: nothing in this report may be read as a production-readiness determination.*
