# Phase 7 — P7.4.10 Recognition Eligibility Remediation Design

**Project:** AI-Powered Visual Attendance System
**Phase:** 7 — Advanced Liveness & Optimization
**Checkpoint:** P7.4.10 — Recognition Eligibility Remediation Design
**Mode:** DESIGN-ONLY / READ-ONLY SOURCE REVIEW
**Date:** 2026-11-29
**Executor:** Freebuff
**Inputs:** P7.4.9 (F-P749-01, High, CONFIRMED/OPEN), P7.4.8 (F-P748-01; storage cost model)
**Predecessor disposition:** P7.4.9 `COMPLETE WITH FINDINGS`

> **Epistemic contract for this document.** Every statement about existing code is labelled `SOURCE-VERIFIED` (read at the hashes in §3) or `DERIVED` (a conclusion drawn from verified facts, not observed). Every proposal is labelled `DESIGN-RECOMMENDATION` and is unimplemented. Anything requiring an organizational or policy choice is `OWNER DECISION REQUIRED`. **No runtime behaviour was tested in this checkpoint**: no test, benchmark, database query, camera, biometric or attendance access occurred.

---

## 1. Checkpoint metadata

| Item | Value |
|---|---|
| Branch / HEAD | `main` / `161d869adaae90b30020cf42de218b287fb87f02` (`SOURCE-VERIFIED`) |
| Working tree | 8 modified · 10 prior untracked · 0 staged (`SOURCE-VERIFIED`) |
| Tracked diff | `8 files changed, 530 insertions(+), 52 deletions(-)` — identical to P7.4.9 (`SOURCE-VERIFIED`) |
| Prior reports present | P7.4.5 36,907 B · P7.4.6 52,435 B · P7.4.7 44,072 B · P7.4.8 51,434 B · P7.4.9 54,531 B (`SOURCE-VERIFIED`) |
| Target report | absent before creation (`SOURCE-VERIFIED`) |
| Authorization | design-only; one new report; no code, no tests, no DB, no camera, no Git writes |

---

## 2. Preflight

| # | Condition | Result |
|---|---|---|
| 1 | Branch/HEAD recorded | `main` / `161d869a…` |
| 2 | Baseline unchanged | **PASS** |
| 3 | P7.4.5/P7.4.6 modifications intact | **PASS** — same 8 paths, same 530+/52− |
| 4 | P7.4.7/P7.4.8/P7.4.9 reports exist | **PASS** |
| 5 | P7.4.10 report path absent | **PASS** |
| 6 | Source hashes match P7.4.9 | **PASS** — all 11 shared hashes identical (see §3) |

No stop condition was triggered. Nothing was repaired, regenerated or reverted.

---

## 3. Source facts with paths and hashes

### 3.1 Inspected code (SHA-256 of working-tree bytes)

| Path | Lines | SHA-256 | Design-critical fact taken from it |
|---|---:|---|---|
| `src/employee_repository.py` | 347 | `17d138689986154467b7a6d9d0ee4c94519231b84b1da4721d5816c5c0348a8a` | `get()` returns `Employee \| None` (:236–245); `_run` opens **one fresh connection per statement** (:177–184); `_DEACTIVATE_SQL` (:100–103); five-operation surface, no delete |
| `src/db_employee_repository.py` | 218 | `44dada8d7269a16fe547710ec7e3e541d9a15a3458f6b03a8434736180622425` | `open_employee_repository(dsn=None, *, read_only=False, connection_opener=None)` (:~176–218); `read_only` is **server-enforced and read back** (:101–121, `_connection_scope` :155–175); one commit-or-rollback scope per operation |
| `src/db.py` | 295 | `6b180afbb4f401f53aa673c8fcbbed01c983e0b810ae69158377c8881e48dbdd` | `open_connection()` re-resolves `load_settings().database_url` on **every** call (:267); **no connect or statement timeout is set anywhere** (:~112–119 `psycopg.connect(conninfo=conninfo)`, called at :283); failures become `DatabaseUnavailableError` with elapsed time (:~285–294); no retry |
| `src/api_service.py` | 581 | `2377ec3c47559200757974208eca6df40bc6ca8594777e27baaa6bbc5abea37f` | `_operator_engine` derives `active_lookup` from the already-read row (:458–470); `build_default_services` refuses to build without a configured DSN (:571–574) |
| `src/api.py` | 1472 | `daa3964d716f1e9e4aecffe0f2c68e112d7b59dfe871c0ca2e8ba1e6e0a9e96b` | eight-route inventory (:232–239); deactivate route (:1196–1237); checkout lookup via `get()` (:1287–1291) |
| `src/face_recognition.py` | 719 | `18e6a167c7a1fde131e43c8cb5004550f31ddd2b1354ca70047dc6d0a97dd87e` | `recognize` (:385); candidate enumeration (:433–444); `_is_eligible` (:552–622); `_resolved_active` (:628–651); `RecognitionStatus` (:152–158); `RecognitionResult` (:180–202); `CandidateScore.eligible` (:162–176) |
| `src/attendance.py` | 1254 | `8b66c8b8abb0bd128b18223a6f76f97720d304eb5319e1048c888a3a0851b2e2` | `_refuse_inactive` (:880–903) runs **before** every policy gate and before any state change (:604); operator gate (:869); `active_lookup=None` ⇒ no gate (:884–885) |
| `src/integration_demo.py` | 1666 | `db9f9b32efc432a6c88827236d450bf6e9e33a7ce63da73a83363778c8365c04` | `run_live` signature (:805–813) takes no repository/DSN/lookup; durable engine (:942–948); recognizer (:1033–1037); non-durable engine (:1057–1060); loop (:1062–1214) |
| `src/config.py` | 1599 | `5b45c826acb19bcc52cd2d915ee5214dec9b5a42d86b829c4793488023b6fe93` | `AppSettings.database_url` default `None` (:1453, no env read in `__post_init__`); `load_settings()` is the only env reader (:1569); `TemporalVerificationConfig` 3-of-10 frames (:378–382); `AttendanceConfig` cooldowns/max tracked (:698–712) |
| `src/embedding_storage.py` | 752 | `bc85882ecc5bea04e5e3b227d46a23801d205447abf3fe3960d7f703a595e6b5` | candidate discovery/load only; no status field |
| `src/enrollment.py` | 832 | `367faa9125147912664b97a364b0f61d02106ca12bc6b715bdcb7596d613f7a4` | manifest written once at enrollment (:668–699) |
| `src/employee.py` | 152 | `7b29acf1633788718dc3c724cda5680ce040bdbcef4bc5b9428d0db7b978fd75` | `to_dict()` (:136–150) is the manifest's `employee` section |
| `tools/run_integration_demo.py` | 303 | — (not previously hashed; read-only) | live CLI calls `run_live(settings=AppSettings(), ...)` (:283–287) — i.e. **the live process builds default settings, not `load_settings()`** |

### 3.2 Three facts that change the design

1. **The live process has no settings-derived DSN.** `tools/run_integration_demo.py:284` passes `AppSettings()`, whose `database_url` default is `None` (`config.py:1453`, and `__post_init__` reads no environment). Meanwhile `open_connection()` ignores that object and re-resolves `load_settings().database_url` per connection (`db.py:267`). A design that gates on `settings.database_url` inside `run_live` would therefore see `None` on a correctly configured machine and refuse to recognize — a silent, total operational failure. `SOURCE-VERIFIED` (both halves); the failure conclusion is `DERIVED`.
2. **Per-candidate lookup is N connections, not N queries.** `EmployeeRepository._run` acquires a connection per call, and a connection is a new `psycopg.connect` (`db.py:~112–119`). Candidate counts of 10² made this the dominant cost even with a warm server. `SOURCE-VERIFIED`.
3. **Supplying `active_lookup` already demotes the manifest's `is_active` value.** `_resolved_active` returns the lookup's answer before consulting the manifest (`face_recognition.py:636–651`). The manifest's **presence** and its **type** validity still gate eligibility (`require_enrollment`; non-bool ⇒ `ManifestIntegrityError`), but its **value** stops mattering. Option A below therefore needs **zero** change to `_resolved_active` semantics. `SOURCE-VERIFIED`.

---

## 4. Current authority chain

```
WRITE SIDE (two stores, one writer each, no linkage)
  POST /employees                      → EmployeeRepository.create     → DB is_active = true        (no manifest)
  POST /employees/{id}/deactivate      → EmployeeRepository.deactivate → DB is_active = false       (manifest untouched)
  tools/enroll_employee.py             → EnrollmentService._persist    → employee.json is_active=true (DB untouched)
  tools/delete_enrollment.py           → removes manifest+embedding+samples                          (DB untouched)
  tools/import_employee_metadata.py    → create/get only; never update, never deactivate             (no manifest)

READ SIDE (authority chosen by caller)
  API routes / operator checkout  → DB    (`api_service._operator_engine` :458–470)
  camera recognition              → manifest (`face_recognition._resolved_active` :628–651)
  live attendance engines         → nothing (`active_lookup=None` at integration_demo :942–948, :1057–1060)
```

There is no reconciliation, no cross-check, no logging of disagreement, and no process through which the two stores learn about each other (`P7.4.9` §4.6/§7 re-verified at these hashes). Reactivation is impossible through the application; deletion has two incompatible meanings.

---

## 5. Existing eligibility wiring (what the design must reuse or replace)

| Seam | Existing contract | Reuse assessment |
|---|---|---|
| `FaceRecognitionService(active_lookup=...)` | Callable `(str) -> bool`; non-bool ⇒ `ManifestIntegrityError`; exceptions propagate; `None` ⇒ trust manifest (`:321`, :367, :636–644) | **Reuse unchanged** — this is the intended injection point |
| `AttendanceEngine(active_lookup=...)` | Same contract; `_refuse_inactive` runs before cooldown/session/event creation and before any state mutation (`:880–903`, call at :604); non-bool ⇒ `AttendanceInputError` | **Reuse unchanged** — closes the post-recognition window |
| `open_employee_repository(read_only=True)` | Per-operation connection, server-enforced read-only, verified by read-back | **Reuse** — a read-only eligibility repository is constructible today |
| `EmployeeRepository.get()` | Returns `Employee \| None`, one connection per call | Reusable for the attendance-time re-check (one call per VERIFIED decision); **not** for per-candidate filtering |
| Batch status query | **Does not exist** — no `ANY(...)`, no `get_many`, no active-flags projection | **Must be added** (design §7B) |
| `RecognitionResult` | Four statuses; `reason` free text; no "eligibility unavailable" status; no excluded-count field | Design must avoid overloading `NO_CANDIDATES`/`UNKNOWN` (§8) |
| `run_live` composition | No repository, no DSN, no lookup parameter | **Must be extended** (design §13) |
| `_row_to_employee` | Rebuilds a full `Employee`, raising `RuntimeError` on an unexpected row shape and re-running model validation | Avoid for eligibility: a malformed `created_at` would otherwise break eligibility (`DERIVED`) |

---

## 6. Recommended eligibility contract

`DESIGN-RECOMMENDATION` — one authority, one lookup, two enforcement points.

### 6.1 Authority

**PostgreSQL `employee.is_active` is the sole authority for recognition and attendance eligibility.**

* The enrollment manifest's `is_active` is **demoted to an enrollment-time record** and must never be consulted for an authorization decision when an authority lookup is present. (This is already the code's behaviour — §3.2 fact 3.)
* The manifest keeps its **non-security** roles: the "enrollment exists" marker (`require_enrollment`), identity-consistency validation, and the sample inventory. Those stay exactly as they are.
* `employee.json` is **never rewritten by deactivation** in this design. That keeps `enrollment._persist` the single writer of that file and avoids giving the HTTP process a filesystem mandate.

Rationale (`DERIVED` from §4): the DB is already the authority for the only *human-authorized* status decision in the system (operator check-out) and is already the record that a deactivation mutates. Choosing it makes the fix a composition change instead of a second writer, and makes "deactivated" mean one thing everywhere.

### 6.2 Lookup granularity and timing

* **Granularity: one batch query per recognition decision**, executed after candidate enumeration and before scoring.
* **Timing: per `recognize()` call**, immediately before eligibility filtering — not at startup, not cached across calls.
* **Second read: at attendance authorization**, one `get()` per VERIFIED decision (§9).
* Query count per recognition frame: **exactly 1** statement + 1 connection. Per attendance event: **exactly 1**. Bounded and assertable in tests.

### 6.3 Candidate filtering

```
candidate IDs (storage listing or explicit subset)
        │
        ├─ batch: SELECT employee_id, is_active FROM employee WHERE employee_id = ANY(%s)
        │        → {id: bool}  (row missing ⇒ absent)
        │
        ├─ eligible  = manifest-exists AND (status is True)      # both conditions, no third source
        └─ excluded  = absent in DB | status False | no manifest
```

An ID **absent from the DB** is not eligible. A **failed** lookup is not "all inactive" and not "all active" — it is a typed failure (§8), never a decision input.

### 6.4 Attendance authorization

The same authority is injected into the live engine at construction; `_refuse_inactive` then yields `INACTIVE_EMPLOYEE` with no event and no state change, before cooldown evaluation. This also automatically covers the durable path, because `DurableAttendanceService.process` calls the engine's `update()` and only persists a returned event.

### 6.5 Deactivation immediately before/during recognition

* Before the call: the batch read sees `false`; the employee is not a candidate for that frame.
* During the call: the read is a single point-in-time statement; the decision reflects that instant.
* After the read but before the event: closed by the attendance-time re-check (§9), with a residual window documented in §10.

### 6.6 Avoiding manifest trust for security

Eligibility requires `status is True` from the DB. The manifest's `is_active` value is not read for the decision. `OWNER DECISION REQUIRED` on the one ambiguous case (manifest `false`, DB `true`) — §15 D-P7410-02.

---

## 7. Lookup strategy comparison

All four were analysed from source; **none was implemented or measured**. Any latency statement is structural (counts of round trips and connections), not a measurement.

### A. Per-candidate database lookup

| Dimension | Assessment |
|---|---|
| Query count | N statements, each on its **own new connection** (`_run` → `_connection_scope` → `psycopg.connect`) |
| Latency | Dominated by N × (TCP/auth/handshake + round trip). Structurally the worst option; at N=100 it is ~100 connection setups per frame |
| DB load | N connection churns per frame; at camera cadence this exhausts connection slots/pool-less server limits |
| Correctness | Per-candidate reads are **not** mutually consistent: an employee deactivated mid-loop is treated differently from one earlier in the same call |
| Failure behaviour | First failure aborts the loop; partial results are already in `candidates`, so a mid-loop exception leaves a partially built candidate list (only safe because the whole call raises) |
| Verdict | **Reject.** Correct only in the trivial sense; unacceptable cost and no consistency. `DERIVED` |

### B. Batch eligibility lookup per recognition request — **recommended**

| Dimension | Assessment |
|---|---|
| Query count | **1** statement, **1** connection per recognition call |
| Latency | One round trip per frame. Compatible with camera cadence *structurally*; the actual added latency is **NOT MEASURED** and must be recorded by the implementation checkpoint |
| DB load | One short indexed read per frame; `employee` is keyed by `employee_id` (`V001__employee.sql` primary key), so `= ANY(%s)` is index-driven |
| Consistency | Single statement ⇒ one snapshot of the statuses used for this decision; no intra-call skew |
| Candidate filtering | Filtering happens in the recognizer after the batch returns; the batch never decides policy |
| Repository API requirement | A **new** narrow read: `active_status(employee_ids) -> dict[str, bool]` returning only IDs present, `{}` for an empty input, raising typed availability/validation errors. Narrow projection deliberately avoids `_row_to_employee` (§5) |
| Availability | Any failure is a whole-call failure (§8); no partial answer is fabricated |
| Constraints | Must validate/normalize IDs exactly as `get()` does; must not log IDs beyond existing practice; must be read-only |
| Verdict | **Recommended.** One connection, one round trip, one consistency point, bounded query count. `DESIGN-RECOMMENDATION` |

### C. Per-recognition validated snapshot — **recommended as the packaging of B**

| Dimension | Assessment |
|---|---|
| Snapshot contents | Candidate IDs · DB status map for **those** IDs · embedding records (vector, dimension) · manifest-presence facts. Nothing else. |
| Lifetime | One `recognize()` call. Discarded before returning. Never stored on the service instance. |
| Active-state freshness | Fresh at snapshot creation; the snapshot is the decision's consistency point. Because it dies with the call, it cannot outlive the authority. |
| Embedding record freshness | Read per call from storage; the current contract (P7.4.8) has no cache, and the snapshot does not introduce one. |
| Error behaviour | Any failure while building the snapshot aborts the call with a typed error; a partially built snapshot is never used. |
| Can DB state be included? | **Yes — and only if the snapshot is scoped to one call.** The snapshot is not a cache: it is a per-call working set. This is the distinction that makes O1 safe when O5 is not. |
| Concurrent lifecycle change | Bounded by the call: a deactivation after the batch read is not visible to this decision, and is caught by the attendance re-check. |
| Verdict | **Recommended**, fused with B: one batch read defines the snapshot's status map. `DESIGN-RECOMMENDATION` |

### D. Cross-call cache (conceptual only)

| Dimension | Assessment |
|---|---|
| Staleness window | Unbounded unless a TTL is chosen; **no mechanism can invalidate it across processes** — the deactivating process is the API, the recognizing process is the camera loop, and no IPC, signal, event bus, file marker or version counter exists (`P7.4.9` §7, re-verified) |
| Invalidation: enrollment | Filesystem identity possible (`mtime_ns`/`size` of `employee.json`, `.npz`, `.meta.json`, directory signature) |
| Invalidation: deactivation | **Impossible via filesystem** — the DB lives outside the tree. Only DB polling can see it |
| Invalidation: deletion | Embedding/manifest removal is filesystem-visible; DB-row absence is not |
| Startup preload | Longest-lived snapshot in the process; maximum staleness |
| DB outages | Either the cache keeps serving stale `true` (unsafe) or the loop stops (fail-closed but availability-coupled) — an explicit choice, not a default |
| Concurrency | No reader-writer coordination; a deactivation can be invisible for the cache's entire lifetime |
| Memory bounds | `O(employees)`; trivial, not the concern |
| Verdict | **Blocked** until D-P7410-03 (staleness bound) and D-P7410-07. A cache of *embeddings* is a separate question (O5) with its own filesystem-invalidation story; a cache of *status* is a second authority and is rejected by §6.1. `DESIGN-RECOMMENDATION` |

### 7.1 Summary

| | Connections/call | Statements/call | Consistency | Fails closed | Safe pre-decision |
|---|---:|---:|---|---|---|
| A per-candidate | N | N | none | yes (aborts) | no (not recommended) |
| **B batch** | **1** | **1** | **single snapshot** | **yes** | **yes** |
| **C snapshot (B-scoped)** | **1** | **1** | **single snapshot, call-scoped** | **yes** | **yes, if call-scoped** |
| D cross-call cache | 0 (amortized) | 0 | stale by design | only with an outage policy | **no** |

---

## 8. Failure policy matrix

`DESIGN-RECOMMENDATION` per row. "Decision" means what the recognizer/engine is allowed to conclude.

| Condition | Required design behaviour | Decision produced | Must NOT happen |
|---|---|---|---|
| Lookup succeeds; employee **active** | Eligible (subject to manifest presence and embedding integrity) | normal `MATCHED/UNKNOWN/AMBIGUOUS` | — |
| Lookup succeeds; employee **inactive** | Excluded from candidates before scoring | not a candidate (`NO_CANDIDATES` if that empties the set) | must not be scored and then dropped; must not be `UNKNOWN` |
| Employee **absent** in DB | Excluded; no eligibility | not a candidate | must not be treated as "active by default"; must not be indistinguishable from a lookup failure |
| **DB unavailable** | Typed failure. **No fallback to the manifest**, no cached answer, no optimistic default | `EligibilityUnavailableError` (new, typed) — never a recognition decision | must not become `UNKNOWN`, `NO_CANDIDATES`, or `INACTIVE_EMPLOYEE` |
| **Lookup timeout** | Bounded wait, then typed failure, same class as unavailable | same as above | must not hang a frame indefinitely (today nothing bounds it — §11 R2) |
| Manifest says active, DB says inactive | **DB wins** (excluded) | excluded | manifest must not be consulted |
| Manifest says inactive, DB says active | Explicit policy: **recommend DB wins (eligible)** — otherwise a stale manifest permanently locks out a reactivated employee | eligible | must not silently prefer either without the decision being recorded (D-P7410-02) |
| Manifest **unreadable/malformed/non-bool `is_active`** | Unchanged: `ManifestIntegrityError`, fail-closed default | typed error (whole decision) | must not be softened by the presence of a lookup |
| **Embedding corrupt** | Unchanged: typed `RecognitionStorageError` / `EmbeddingRecordFormatError` / `CorruptEmbeddingRecordError` | typed error | must not degrade to `UNKNOWN` |
| **Partial batch failure** | The statement is atomic; there is no "partial". If the candidate set must be chunked, **any chunk failure fails the whole call** | typed error | must not use the chunks that succeeded |
| **Enrollment concurrent with recognition** | New employee either appears in the listing and is absent from the DB read (excluded) or is not yet listed (not a candidate) | both safe | must not fabricate a status for an unknown ID |
| **Deactivation concurrent with recognition** | Recognition may use a status up to one call old; the attendance re-check bounds the authorization window | see §10 | must not claim stronger freshness than one lookup interval |
| **DB outage after startup** | Every subsequent recognition call fails closed; there is no degraded mode and no startup-only validation | typed error each call | must not "keep working" on a startup-validated snapshot |
| **Non-bool lookup return** | Existing contracts already reject it (`ManifestIntegrityError` / `AttendanceInputError`) | typed error | must not coerce (`bool(x)`, truthiness) |

**Recognition failure vs attendance authorization (must stay distinct):** a recognition failure (including eligibility unavailability) means *no decision was made for this frame*. It is never "the person is not who they are"; and it never becomes an attendance event. An attendance refusal (`INACTIVE_EMPLOYEE`) means *the identity was established but is not authorized*. The two must be reported differently in logs and in the live loop's console line, because an operator reading "unknown" instead of "database unavailable" would draw the wrong operational conclusion.

---

## 9. Recognition vs attendance authorization

`DESIGN-RECOMMENDATION`: **enforce at both boundaries.**

| Boundary | What it buys | Cost | Source basis |
|---|---|---|---|
| **1. Candidate filtering (recognition)** | Deactivated employees never score; they cannot match, cannot extend a temporal streak, and cannot appear in a ranking. Removes the primary defect cheaply (one batch read per frame). | 1 query/frame | `face_recognition.py:434–470` |
| **2. Attendance authorization (engine)** | Closes the temporal-verification window. Temporal verification needs **3 consistent frames** (`config.py:378`) within a **10-frame** window (`:382`), so a recognition-only gate authorizes an employee on the strength of a status read up to several frames old — and the liveness stage adds further frames when enabled. | 1 `get()` per VERIFIED decision (rare) | `attendance.py:604` runs `_refuse_inactive` before every policy gate and before any state mutation |
| 3. Operator check-out | Already enforced from the DB row | already present | `api_service.py:458–470` |

**Why both is correct and not redundant** (`DERIVED`): the two gates answer different questions at different times. Gate 1 answers "may this employee compete for an identity at time T?"; gate 2 answers "may this *established* identity produce an event at time T+k?". Because `k` is at least two more frames and can be much larger under load, a single gate cannot satisfy both.

**The race the authorization asks about — deactivated after recognition, before the event:**

```
t0  frame N : batch read → active            → candidate → MATCHED
t1  frame N+1 .. N+2 : streak continues      → VERIFIED
t2  frame N+3 : attendance.update()          → `_refuse_inactive` re-reads  ← catch point
                 ├─ inactive now → INACTIVE_EMPLOYEE, no event, no state change
                 └─ active now   → event created → (durable) append + fsync
t3  deactivation commits (API)               → before the append?
```

Required behaviour, stated without changing implementation: **the attendance gate must re-read the authority, and its answer — not the recognition-time answer — is the one that authorizes the event.** If that re-read fails, no event is created (fail-closed). If the re-read says inactive, the decision is `INACTIVE_EMPLOYEE` and the live loop prints a distinct, status-specific line.

**Residual window, stated honestly:** between the t2 re-read and the journal append, a deactivation can still commit. Closing that would require a transaction spanning PostgreSQL and the attendance journal, which the architecture explicitly forbids (the journal is an append-only file with its own fsync discipline; no cross-store transaction exists). The residual is therefore **bounded by the append latency** and must be documented as an accepted limitation — `OWNER DECISION REQUIRED` only if the owner judges it insufficient (D-P7410-05).

**Behaviour when the authority is unavailable at gate 2:** the engine's `active_lookup` contract lets exceptions propagate; the live loop's handler ends the run. Whether an unavailable DB should stop the run or withhold the single event is D-P7410-03 and applies to both gates identically.

---

## 10. Concurrency and race analysis

| Race | Window | Current outcome | Designed outcome |
|---|---|---|---|
| **Deactivation during one `recognize()` call** | Between the batch read and the return of the decision | Eligible (manifest says true) | Uses the batch result; ≤1 call stale; attendance gate still catches it |
| **Deactivation between recognition and VERIFIED** | ≥ (min_consistent_frames − 1) frames, up to `window_frames` | Event created | Caught at gate 2 (fresh read) |
| **Deactivation between gate 2 and journal append** | Append latency | Event created | Same; documented residual (§9) |
| **Enrollment concurrent with recognition** | Between listing and batch read | Not a candidate (no record) | Not a candidate (absent in DB read or not listed) — both safe, no torn state |
| **Enrollment between listing and `storage.load`** | Between listing and load | `RecognitionStorageError` (typed, fail-closed) | Unchanged |
| **Two recognizers, one DB** | Per process | n/a | Each call is independent; no shared cache, so no cross-process divergence |
| **DB failover / DSN change** | At each connection | `open_connection` re-resolves the configured DSN per connection | Unchanged — no DSN is captured at startup (`SOURCE-VERIFIED` `db.py:267`) |
| **Clock skew between processes** | n/a | Authored by local clocks, authority is a DB read | No timestamp comparison is introduced; status is a boolean read, not a time |
| **Deactivation on a replica / stale read** | Replication lag | n/a | `OWNER DECISION REQUIRED` (D-P7410-06) if the deployment uses replicas: the design presumes a primary read |

**Maximum stale authorization window (design statement):** the event is authorized by a status read taken **at most one attendance-gate interval before the append**, and that interval is a single `get()` round trip. The recognition-time status contributes no authorization on its own. Nothing in the design claims stronger freshness than that.

---

## 11. Snapshot and cache contract

`DESIGN-RECOMMENDATION`.

**May be snapshotted within one call:** embedding vectors and dimensions · candidate ID list · manifest presence and validity verdicts · the **batch status map** for those IDs.

**Must never be snapshotted beyond one call:** `is_active` (any form) · "employee exists in DB" · the candidate ID set as a claim about the DB.

**Mandatory properties of any snapshot:**
1. **Lifetime = one public method call.** No instance attribute holds it after return.
2. **Built all-or-nothing.** Any step failing aborts the call; no partially built snapshot is ever read.
3. **Status included only from an authority read in the same call** — never from a previous call, a preload, or a file.
4. **Discarded on exception.**
5. **Not shared across threads/processes** (the recognizer is single-threaded per process).
6. **No logging of contents beyond IDs, counts and statuses** already permitted by existing practice — never vectors, never crops, never names.

**Cache rules (if a cross-call cache is ever authorized):** must carry an explicitly approved TTL (D-P7410-03) · must never serve a cached `true` while the authority is unreachable unless that is itself the approved policy · must be bounded in memory · must be invalidated by the filesystem identity of embeddings and manifests (for embedding entries only) · **must never exist for status**, because no filesystem signal can carry a DB change and no cross-process notification channel exists (`P7.4.9` §7).

---

## 12. Optimization implications

| Candidate | Design constraint | Status after this design |
|---|---|---|
| **O1** Per-call recognition snapshot | **Allowed, and is the recommended vehicle** — provided it carries no status captured in an earlier call, is call-scoped, and is discarded on exception. The batch status map belongs in this snapshot, not outside it. | **Unblocked** (constrained) |
| **O2** Bulk embedding reads | Must preserve per-record typed errors, "listed but vanished ⇒ `RecognitionStorageError`", and the `(-score, employee_id)` ranking input order-independence. Record integrity must not be traded for fewer opens. | **Unblocked** (independent) |
| **O3** Query-vector normalization | Must keep `_vector_contract` semantics (finite, non-zero norm, 1-D, equal dimensions) and the raw-cosine score scale — no renormalizing the candidate or changing the metric. | **Unblocked** (independent) |
| **O4** Matrix scoring | Must preserve: per-candidate dimension/contract checks with their own typed errors, `(-score, employee_id)` ordering, `min_similarity` boundary (`best == threshold ⇒ MATCHED`), `min_margin` boundary semantics, tie ⇒ `AMBIGUOUS`, and no identity on non-MATCHED results. | **Unblocked** (independent) |
| **O5** Cross-call cache | Requires an approved invalidation + freshness contract. Embedding entries: filesystem identity only. Status: **forbidden**. | **Blocked** (embeddings need D-P7410-07; status never) |
| **O6** Startup preload | Must not freeze eligibility at startup. A preload of *embeddings* with filesystem revalidation is conceivable; a preload of *status* is a second authority. | **Blocked** for status; embeddings deferred |
| **O7** Persistent index | Must maintain eligibility freshness, embedding consistency across CLI writers, and a rebuild/repair path; a durable index that can outlive a deactivation is disallowed as an authority. | **Blocked** |
| **O8** Directory-listing cache | Cannot become an authority for active status. It may cache the **listing** with a bounded TTL, but a DB-only deactivation changes no directory content, so a listing cache can never repair status staleness. | **Unblocked** (constrained, listing only) |

**Parallelism verdict:** O2, O3, O4 and a listing-only O8 may proceed independently of this design. O1 may proceed **only** in the form above. O5/O6/O7 remain blocked. No optimization may be used to justify deferring the eligibility fix: the fix is correctness, the optimizations are cost.

---

## 13. Proposed architecture

`DESIGN-RECOMMENDATION` — components, seams and sequencing; no code.

### 13.1 Components

```
src/employee_repository.py
  + active_status(employee_ids: Sequence[str]) -> dict[str, bool]
        SELECT employee_id, is_active FROM employee WHERE employee_id = ANY(%s)
        • bound array parameter; narrow (id, bool) projection — no Employee construction
        • empty input ⇒ {} without a statement
        • blank/non-str IDs ⇒ EmployeeValidationError (same rule as get())
        • any driver/availability error propagates unchanged (no retry, no default)

src/api_service.py            (unchanged surface)
  EmployeeQueryService already wraps the repository; expose the same call
  (or have the composition wrap the repository directly, read-only)

src/face_recognition.py       (no signature change required)
  recognize() builds the per-call snapshot: candidate IDs → authority batch (injected
  callable) → manifest/embedding checks → scoring. `_resolved_active` untouched.

src/attendance.py             (no change)
  active_lookup keeps closing the post-verification window at :604.

src/integration_demo.py
  run_live(..., eligibility_lookup: Callable[[Sequence[str]], Mapping[str, bool]] | None)
        • recognizer gets  active_lookup = lambda id: status.get(id, False)   ← single-ID adapter
        • live engines get  active_lookup = lambda id: get(id) is not None and get(id).is_active
        • both durable (:942) and non-durable (:1057) branches
        • no `settings.database_url` gate — build the repository with dsn=None (§3.2)
tools/run_integration_demo.py
        • build the read-only repository here and pass it in (the CLI owns process wiring)
        • a `--no-db` escape hatch, if approved, must be explicit and loud, never a silent fallback
```

**Single-ID adapter note (`DERIVED`):** `FaceRecognitionService` calls its hook per candidate, so a *batch* read must be performed before filtering and adapted to a per-ID boolean. Performing the batch inside the recognizer (as the snapshot's first step) is cleaner than adapting a per-ID function, and keeps the query count at one.

### 13.2 Sequence (one frame, recommended design)

```
frame ──► recognize(crop)
            │
            ├─ 1. validate crop, embed query                     (unchanged)
            ├─ 2. enumerate candidate IDs                        (unchanged: storage)
            ├─ 3. SNAPSHOT: authority batch(1 query)             ← new
            │        └─ failure ⇒ EligibilityUnavailableError (typed, frame refused)
            ├─ 4. eligibility filter: manifest-present ∧ status[id] is True   ← manifest value unused
            ├─ 5. load + validate + score + rank                 (unchanged)
            └─ 6. decision                                       (unchanged)
                     │
                     ├─ MATCHED ──► verifier.update (3-of-10 frames)
                     │                  └─ VERIFIED ──► liveness gate (optional, unchanged)
                     │                         └─► attendance.update()
                     │                               ├─ _refuse_inactive: fresh authority read (1 query)  ← new source
                     │                               │     ├─ inactive → INACTIVE_EMPLOYEE (no event)
                     │                               │     └─ unavailable → typed failure (no event)
                     │                               └─ policy gates → event → (durable) append+fsync
                     └─ otherwise ──► unchanged reporting
```

### 13.3 Startup and availability

* **No startup validation of the authority.** A startup probe would create exactly the "validated once, then assumed" failure mode this design forbids; the first recognition call must be the first check.
* **No degraded mode.** If the authority is unavailable, recognition refuses; the loop's behaviour (continue-with-refusal vs stop) is D-P7410-03.
* **Read-only, server-enforced** (`open_employee_repository(read_only=True)`) so the live process cannot mutate employee metadata even by accident. `SOURCE-VERIFIED` capability at `db_employee_repository.py:~99–121`.
* **Connection per call** is retained (no pool is introduced): the existing wiring owns lifecycle, and adding a pool would be a separate, unapproved change.

---

## 14. Proposed verification matrix (for a future implementation)

All rows are **proposed tests, not executed**. "Fake" rows must run offline with an injected repository double; "DB" rows require the existing opt-in Tier-2 harness and are out of scope for the ordinary suite.

| # | Scenario | Method | Expected result | Must-not assertion |
|---|---|---|---|---|
| V1 | Active employee, valid embedding | Fake (status map `{id: True}`) | `MATCHED` as today; scores identical to pre-change | behaviour change for active employees |
| V2 | Inactive employee with retained manifest+embedding | Fake (`{id: False}`) | excluded; `NO_CANDIDATES` if the only candidate; **no** attendance event | scoring then dropping; `UNKNOWN`; any event |
| V3 | Employee absent from DB | Fake (`{}`) | excluded, no error | "active by default" |
| V4 | DB unavailable | Fake raising `DatabaseUnavailableError` | typed `EligibilityUnavailable`; no decision; no event | `UNKNOWN`, `NO_CANDIDATES`, manifest fallback |
| V5 | Lookup timeout | Fake raising a timeout-shaped availability error | same as V4, bounded | unbounded wait; retry loop |
| V6 | Manifest `true`, DB `false` | Fake + real fixture | excluded; no event | reading the manifest value |
| V7 | Manifest `false`, DB `true` | Fake + real fixture | policy per D-P7410-02; assertion records the chosen answer | silent override either way |
| V8 | Manifest non-bool `is_active` with lookup present | Fake | still `ManifestIntegrityError` | softening by lookup presence |
| V9 | Corrupt embedding record | Fake + corrupt fixture | unchanged typed error; no event | downgrade to `UNKNOWN` |
| V10 | Batch correctness | Fake repository capturing arguments | exactly the enumerated IDs, one call; correct map; empty input ⇒ no statement | ID duplication/mutation; coercion to `Employee` |
| V11 | **Query count bounds** | Fake counting `active_status`/`get` calls | exactly 1 per `recognize`; exactly 1 per VERIFIED attendance decision; 0 on non-VERIFIED | >1 per call |
| V12 | Deactivation during a recognition call | Fake with a status map mutated between calls | next call excludes; current call unaffected | cross-call leakage of status |
| V13 | Deactivation between recognition and attendance | Fake lookup returning `True` then `False` | `INACTIVE_EMPLOYEE`; no event; no state change | event creation; cooldown consumption |
| V14 | Enrollment/embedding change mid-run | Filesystem fixtures | new employee becomes a candidate on the next call; no stale listing | caching across calls |
| V15 | Snapshot freshness | Fake with call counter | status read every call; snapshot discarded after return | instance-level retention |
| V16 | Read-only enforcement | Wiring test | every connection requested read-only and verified | any write attempt succeeding |
| V17 | Existing active-employee behaviour | Existing suites unmodified | pass unchanged | threshold/status/margin drift |
| V18 | Existing attendance protections | Existing suites unmodified | cooldown, suppression, open-session, operator authorization unchanged | gating changes to non-eligibility policy |
| V19 | Privacy | Log-capture test | IDs/statuses/counts only; no vectors, crops, names, DSNs | credential or biometric text in any message |
| V20 | Failure recovery | Fake raising once, then healthy | next call succeeds; no poisoned state | permanent degradation |
| V21 | DSN unset on the live path | Config test | explicit refusal with a clear message at the composition boundary | silent permissive start; `settings.database_url`-based gating |
| V22 | Operator check-out unchanged | Existing tests | identical outcomes | new query per request beyond the existing `get()` |

Acceptance requires V1–V13, V15–V19 and V21; V14/V20 are strongly recommended; V22 guards regression.

---

## 15. Owner decisions required

| ID | Decision | Recommended option | Why it cannot be silently chosen |
|---|---|---|---|
| **D-P7410-01** | Authority: DB or manifest | **DB** (§6.1) | Reverses a documented Step-07 semantic (`active_lookup=None` ⇒ manifest) and changes what a deactivation means operationally |
| **D-P7410-02** | Manifest `false` + DB `true` | **DB wins (eligible)** | This *widens* eligibility relative to today for a state that supported tooling cannot currently produce (F-P749-07) — a security-relevant direction change |
| **D-P7410-03** | Failure posture on unavailability | **Withhold the frame, keep the loop alive, log loudly** (alternative: stop the run) | Availability vs safety trade-off with operational consequences |
| **D-P7410-04** | Timeout bound | Set `connect_timeout`/`statement_timeout` on the eligibility connection (DSN conninfo passthrough supports it — `SOURCE-VERIFIED` `db.py:_make_conninfo`) | Any finite bound is a policy value; today none exists |
| **D-P7410-05** | Is the attendance gate mandatory, and is the residual append race acceptable? | **Gate mandatory; residual accepted and documented** | The residual cannot be closed without a forbidden cross-store transaction |
| **D-P7410-06** | Replica/stale-read tolerance | **Primary read only** | If replicas are ever used, the staleness bound becomes a policy |
| **D-P7410-07** | Cross-call cache staleness bound (for O5/O6/O7) | **None for status; TTL for embeddings** | Determines whether any cache may exist |
| **D-P7410-08** | Offline/dev mode for the live loop when no DB is configured | No silent fallback; explicit loud flag or refusal | Determines whether the demo can run without a database at all |
| **D-P7410-09** | Correct `DB_DESIGN.md` §9.1 (F-P749-03) in a separate documentation unit | Yes | Documentation change outside this authorization |

---

## 16. Risks and trade-offs

| # | Risk | Likelihood | Impact | Mitigation in this design |
|---|---|---|---|---|
| R1 | **Availability coupling**: the camera loop now depends on PostgreSQL; an outage stops recognition | Certain during an outage | High (attendance capture halts) | Explicit fail-closed posture; no manifest fallback; D-P7410-03 chooses withhold-vs-stop; operator visibility |
| R2 | **Unbounded wait today**: no connect/statement timeout is configured anywhere | Certain on a hung TCP connect | High (frame stalls; run appears frozen) | D-P7410-04; bounded failure required before implementation |
| R3 | **`settings.database_url` is `None` in the live CLI** (§3.2) — a settings-based gate would silently disable recognition | High if implemented naively | High (total loss of recognition on a configured machine) | Design forbids settings-based gating; build with `dsn=None`; V21 asserts the refusal is explicit |
| R4 | **New driver dependency in the camera process** (psycopg import at first use) | Certain | Low (import hygiene preserved by lazy import) | Composition builds the repository only when the authority is wired; existing lazy import path reused |
| R5 | **Added latency per frame** (1 connection + 1 round trip) | Certain | **NOT MEASURED** | Implementation checkpoint must measure; O1/O2 keep the rest of the path cheap |
| R6 | **Residual deactivation race before the append** (§9) | Low | Low–medium (one stale event) | Attendance-time re-read bounds the window; residual documented, not hidden |
| R7 | **Test isolation**: DB-backed tests must not enter the offline suite | Certain if done carelessly | Medium (suite unusable offline) | Fakes for V1–V13/V15–V20; DB only via the existing opt-in Tier-2 harness |
| R8 | **Manifest's `is_active` becomes misleading metadata** | Certain | Low (confusion) | Documented demotion; `employee_export` semantics reviewed in the implementation unit |
| R9 | **Operator expectation drift**: a deactivated employee silently stops being recognized | Medium | Medium (support load) | Distinct console/log line for exclusion, not a silent absence |
| R10 | **Over-coupling eligibility to full metadata validity** if `Employee` is constructed per candidate | Medium if implemented naively | Low–medium | Narrow `(id, bool)` projection; explicit in §7B |
| R11 | **Scope creep**: the fix grows into reactivation/deletion/reconciliation | Medium | Medium (schedule) | §17 excludes them explicitly |

**Trade-off summary:** the design deliberately buys *correctness and one authority* at the cost of *availability coupling and one extra round trip per frame*. It refuses the alternative that keeps availability by trusting a manifest that cannot be updated — that is the defect.

---

## 17. Recommended implementation checkpoint scope

`DESIGN-RECOMMENDATION` for a future unit (not authorized here):

**In scope (minimum viable remediation):**
1. `EmployeeRepository.active_status(ids)` narrow batch read + its tests (including empty input and ID validation).
2. Composition wiring: `run_live` gains an eligibility dependency; the read-only repository is built by the CLI (`dsn=None`), never gated on `settings.database_url`.
3. Per-call snapshot in `recognize`: batch status → eligibility filter (manifest presence ∧ status).
4. Attendance-time re-check wired into **both** live engine branches.
5. Typed `EligibilityUnavailable` error + the chosen failure posture (D-P7410-03) and timeout bound (D-P7410-04).
6. Verification matrix V1–V13, V15–V19, V21–V22.
7. Documentation: `ARCHITECTURE.md` eligibility paragraph, `DB_DESIGN.md` §9.1 correction (D-P7410-09), `DEVELOPMENT_STATUS.md` entry.

**Explicitly out of scope:** reactivation, employee deletion, DB/manifest reconciliation tooling, any cache (O5–O7), manifest rewriting, schema/migration changes, threshold changes, and performance work beyond O1's snapshot shape.

**Sequencing constraint:** D-P7410-01/02/03 must be decided *before* code, because all three change observable behaviour; D-P7410-04 may be decided during implementation but must be settled before verification.

---

## 18. Findings, deviations and disposition

### 18.1 Findings (new, from this design review)

| ID | Severity | Finding | Evidence | Status |
|---|---|---|---|---|
| **F-P7410-01** | **High** | The live CLI builds `AppSettings()` (no environment read), so `settings.database_url` is `None` in the recognizing process while `open_connection()` resolves the DSN from `load_settings()` per connection. Any eligibility wiring gated on `settings.database_url` would refuse to recognize on a correctly configured installation — a silent total failure of the very fix. | `tools/run_integration_demo.py:283–287`; `config.py:1436–1453`, `:1569`; `db.py:267` | **OPEN** (`SOURCE-VERIFIED`; failure conclusion `DERIVED`) |
| **F-P7410-02** | **High** | No connect or statement timeout is configured anywhere on the DB path; a hung connect blocks the caller indefinitely. Adding an authority lookup without a bound would make a frozen TCP connection freeze the camera loop. | `db.py:~112–119`, `:283–294` (no timeout parameter; elapsed time only reported after failure) | **OPEN** (`SOURCE-VERIFIED`) |
| **F-P7410-03** | Medium | No batch/`ANY(...)` or multi-ID read exists; the only per-ID read acquires a **new connection per call**, so a per-candidate strategy is N connections per frame, not N queries. Any implementation must add a narrow batch method rather than looping `get()`. | `employee_repository.py:177–184`, `:236–245`; `db_employee_repository.py:_connection_scope` | **OPEN** (`SOURCE-VERIFIED`) |
| **F-P7410-04** | Low | `_row_to_employee` re-validates the whole row and raises `RuntimeError` on shape/value violations, so routing eligibility through `get()` couples authorization to unrelated metadata validity (e.g. a bad `created_at`). | `employee_repository.py:120–143` | **OPEN** (`SOURCE-VERIFIED` + `DERIVED`) |
| **F-P7410-05** | Low–medium | `RecognitionResult` has no representation for "eligibility could not be determined"; `NO_CANDIDATES` and `UNKNOWN` both exist and would silently absorb that meaning if reused. The design forbids reuse and requires a typed error instead. | `face_recognition.py:152–202` | **OPEN** (`SOURCE-VERIFIED`) |
| **F-P7410-06** | Low | The residual window between the attendance gate's read and the durable append cannot be closed without a cross-store transaction the architecture forbids; it must be an accepted, documented limitation rather than an implied guarantee. | `attendance.py:604`; `attendance_persistence.py` composition; P7.4.9 §7 | **ACCEPTED RISK** (`DERIVED`) |
| **F-P7410-07** | Info | Temporal verification uses **3 consistent frames** inside a **10-frame** window, so a recognition-only gate authorizes on evidence up to several frames old — a structural argument for the layered contract rather than an implementation preference. | `config.py:375–382`; `integration_demo.py` smoke uses `min_consistent_frames=3, window_frames=5` (:479–481) | **INFO** (`SOURCE-VERIFIED`) |

F-P749-01 remains **OPEN**; this checkpoint designs its remediation but neither implements nor closes it. F-P749-02/03/04/05/06/07/08/09 remain as recorded in P7.4.9.

### 18.2 Deviations

1. **No runtime verification of any kind** — the design's latency and query-count claims are structural (connection/statement counts), not measurements. R5 is explicitly `NOT MEASURED`.
2. **Two source files were read without prior hashes** (`tools/run_integration_demo.py`, `src/db.py`); both are unmodified in this baseline and are hashed in §3 where applicable (`db.py`), with the CLI identified by path and line range.
3. **The live CLI's line count (303) is from `wc`; its hash was not recorded** because it is not part of the design's change surface. Recorded here rather than omitted.
4. **`attendance_persistence.py` was read in P7.4.9 but not re-hashed here**; the composition facts used (engine reuse, append only on `EVENT_CREATED`) follow from `DurableAttendanceService.process` and the live wiring at `:952` (and the smoke analogue at `:519`).
5. **No policy was decided.** Every behavioural direction in §6–§13 that changes observable outcomes is routed to §15.
6. **One transcription defect was found and corrected during this checkpoint** (a line count in the P7.4.9 §3 table, `config.py` 581 → 1,599) — noted for transparency because it was in the predecessor report, not this one.

### 18.3 Disposition

**COMPLETE WITH FINDINGS.**

* Preflight passed on the recorded baseline; all shared source hashes match P7.4.9; nothing was repaired.
* The design establishes: DB as sole authority; one batch lookup per recognition decision packaged as a call-scoped snapshot; a second authoritative read at attendance authorization; an explicit failure matrix that forbids every unsafe fallback; no cross-call status cache; O2/O3/O4/list-only-O8 unblocked, O1 constrained, O5/O6/O7 blocked.
* Seven new findings are recorded (two High) — notably that the live process's `AppSettings()` does not carry the DSN, and that nothing bounds a DB connect.
* Nine owner decisions are pending. No code, test, configuration, dependency, schema or data was changed. No test, benchmark, database query, camera, biometric or attendance access occurred. Git remained read-only.
* The only repository change is this report.

Stopping here as authorized: no remediation, no optimization, no benchmarking, and no authorization of P7.4.11.

---

## 19. Next checkpoint recommendation

**Recommendation only — not authorized.**

`P7.4.11 — Recognition Eligibility Remediation Implementation` is the natural successor, but **only after D-P7410-01/02/03 are recorded**, because all three change observable behaviour and none can be inferred from source. Its scope should be exactly §17, with the §14 matrix as its acceptance gate and a first task of measuring the per-frame lookup cost (R5) so the added latency is a number rather than an assumption.

If the owner prefers to keep decisions and code separate, an intermediate `P7.4.10a — Eligibility Authority Decision Record` (decision-only, no source inspection) could capture D-P7410-01…06 in one page and unblock implementation immediately.
