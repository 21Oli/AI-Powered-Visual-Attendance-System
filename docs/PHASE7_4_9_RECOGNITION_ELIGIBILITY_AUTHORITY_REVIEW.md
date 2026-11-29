# Phase 7 — P7.4.9 Recognition Eligibility Authority Review

**Project:** AI-Powered Visual Attendance System
**Phase:** 7 — Advanced Liveness & Optimization
**Checkpoint:** P7.4.9 — Recognition Eligibility Authority Review
**Mode:** READ-ONLY SOURCE REVIEW / CORRECTNESS & SECURITY ANALYSIS
**Date:** 2026-11-29
**Executor:** Freebuff
**Predecessor:** P7.4.8 — Recognition Storage-Path Cost Review (F-P748-01, High, OPEN)

---

## 1. Checkpoint metadata and baseline

| Item | Value | Evidence |
|---|---|---|
| Branch | `main` | `SOURCE-VERIFIED` (`git rev-parse --abbrev-ref HEAD`) |
| HEAD | `161d869adaae90b30020cf42de218b287fb87f02` | `SOURCE-VERIFIED` (`git rev-parse HEAD`) |
| Working tree | 8 tracked modifications, 10 untracked files, 0 staged changes | `SOURCE-VERIFIED` (`git status --porcelain`, `git diff --cached --name-only`) |
| Tracked-diff shape | `8 files changed, 530 insertions(+), 52 deletions(-)` | `SOURCE-VERIFIED` (`git diff --stat`) |
| Baseline definition | HEAD `161d869a…` **plus** the uncommitted P7.4.5 delta | `DERIVED` (HEAD alone does not describe the reviewed tree) |
| Target report | `docs/PHASE7_4_9_RECOGNITION_ELIGIBILITY_AUTHORITY_REVIEW.md` | Absent before creation — `SOURCE-VERIFIED` (`ls` → `No such file or directory`) |
| Prior reports | P7.4.5 36,907 B · P7.4.6 52,435 B · P7.4.7 44,072 B · P7.4.8 51,434 B | `SOURCE-VERIFIED` (`ls -l`) |

The authorization for this checkpoint is read-only source review. Nothing in this document was produced by executing project code: no test suite, no benchmark, no profiling run, no database connection, no camera, no biometric read, no Docker or deployment action, and no Git write. The only filesystem mutation in the entire checkpoint is the creation of this one report.

---

## 2. Preflight evidence

All preflight conditions were satisfied before any inspection:

| # | Condition | Result |
|---|---|---|
| 1 | Branch/HEAD recorded | `main` / `161d869a…` |
| 2 | Baseline unchanged (`main` @ `161d869a…`) | **PASS** |
| 3 | P7.4.5/P7.4.6 pre-existing modifications intact | **PASS** — same 8 modified paths, identical `git diff --stat` (530+/52−) as recorded in P7.4.8 §2 |
| 4 | P7.4.7 and P7.4.8 reports exist | **PASS** — 44,072 B / 51,434 B |
| 5 | P7.4.9 report path absent | **PASS** — creation was permitted |
| 6 | Relevant source paths identified and hashed | **PASS** — §3 |

Working-tree inventory at preflight (unchanged from the P7.4.8 baseline):

```
 M DEVELOPMENT_STATUS.md
 M PROJECT_PLAN.md
 M README.md
 M docs/PHASE7_ADVANCED_LIVENESS_OPTIMIZATION_PLAN.md
 M src/integration_demo.py
 M src/liveness.py
 M tests/test_liveness.py
 M tests/test_liveness_integration.py
?? docs/PHASE7_2A_THRESHOLD_CALIBRATION_DESIGN.md
?? docs/PHASE7_4_1_LIVENESS_VALIDATION_PLAN.md
?? docs/PHASE7_4_2_SYNTHETIC_CONTRACT_VALIDATION_REPORT.md
?? docs/PHASE7_4_3_IN_LOOP_PERFORMANCE_FAILURE_PATH_REPORT.md
?? docs/PHASE7_4_4_FINDINGS_DISPOSITION_READINESS_GATE.md
?? docs/PHASE7_4_5_BOUNDED_FINDINGS_REMEDIATION_REPORT.md
?? docs/PHASE7_4_6_TIMING_POLICY_CALIBRATION_PROTOCOL_APPROVAL.md
?? docs/PHASE7_4_7_FRAME_PERIOD_RECOGNITION_COST_MEASUREMENT_REPORT.md
?? docs/PHASE7_4_8_RECOGNITION_STORAGE_PATH_COST_REVIEW.md
?? tests/test_liveness_logging_privacy.py
```

No stop condition in authorization §2 was triggered: the branch and HEAD matched, the pre-existing delta matched, the target path was free, and the review was completable from source without database, biometric or camera access.

---

## 3. Files inspected and source hashes

Hashes are SHA-256 of the working-tree bytes at preflight, and were re-verified unchanged before completion (§15).

### 3.1 Code

| Path | Lines | SHA-256 | Role in this review |
|---|---:|---|---|
| `src/employee_repository.py` | 347 | `17d138689986154467b7a6d9d0ee4c94519231b84b1da4721d5816c5c0348a8a` | Authoritative `is_active` write for deactivation (`_DEACTIVATE_SQL` :100, `deactivate` :320) |
| `src/db_employee_repository.py` | 218 | `44dada8d7269a16fe547710ec7e3e541d9a15a3458f6b03a8434736180622425` | PostgreSQL wiring only; no SQL, no second implementation |
| `src/api_service.py` | 581 | `2377ec3c47559200757974208eca6df40bc6ca8594777e27baaa6bbc5abea37f` | Employee service facade; operator-checkout `active_lookup` composition (:464); `build_default_services` (:552) |
| `src/api.py` | 1472 | `daa3964d716f1e9e4aecffe0f2c68e112d7b59dfe871c0ca2e8ba1e6e0a9e96b` | Route inventory (:232–239); create (:1074); retrieve (:1138); rename (:1173); deactivate (:1221); checkout (:1283) |
| `src/employee.py` | 152 | `7b29acf1633788718dc3c724cda5680ce040bdbcef4bc5b9428d0db7b978fd75` | `Employee` model; `to_dict()` (:136) is the manifest payload source |
| `src/enrollment.py` | 832 | `367faa9125147912664b97a364b0f61d02106ca12bc6b715bdcb7596d613f7a4` | Manifest write (only writer): `MANIFEST_FILENAME` :154, `enroll` :310, `_persist` :636 |
| `src/face_recognition.py` | 719 | `18e6a167c7a1fde131e43c8cb5004550f31ddd2b1354ca70047dc6d0a97dd87e` | Eligibility authority consumer: `recognize` :385, `_is_eligible` :552, `_resolved_active` :624 |
| `src/embedding_storage.py` | 752 | `bc85882ecc5bea04e5e3b227d46a23801d205447abf3fe3960d7f703a595e6b5` | Candidate discovery/load only; carries no status |
| `src/attendance.py` | 1254 | `8b66c8b8abb0bd128b18223a6f76f97720d304eb5319e1048c888a3a0851b2e2` | Second gate: `_refuse_inactive` :880, called at :604 (biometric) and :869 (operator) |
| `src/integration_demo.py` | 1666 | `db9f9b32efc432a6c88827236d450bf6e9e33a7ce63da73a83363778c8365c04` | Live composition: `run_live` :805, recognizer :1033, engines :942/:1060, loop :1062 |
| `src/config.py` | 1599 | `5b45c826acb19bcc52cd2d915ee5214dec9b5a42d86b829c4793488023b6fe93` | `RecognitionConfig` :298 (`require_enrollment` :321) |
| `src/enrollment_bridge.py` | 357 | `d74774811c6df802e715f1974c81cae3eea7fc67ce53af2fc9e656a87a1985e2` | `_validate_eligibility_manifest` :143; `storage.save(..., replace=False)` :335 |
| `src/temporal_verification.py` | 344 | `bde415d5b42681b61f6ebce5959813f9395bbed9b3ec8e204e83a1356c76e115` | Consumes `RecognitionResult`; no active-state input |
| `tools/enroll_employee.py` | 403 | `3e2544d581b79c618abfe1954f8009d6aab2fa0ecb3d709630470e2c031d33ab` | Only enrollment CLI; calls `enroll(employee_id, full_name)` (:227) |
| `tools/delete_enrollment.py` | 457 | `211c7faea651a12f509c261603e49b1f8eedf1ffa304ec4b66a75adc908f8ef1` | Artifact removal (no DB effect) |

### 3.2 Documents consulted (design intent, not behaviour)

| Path | SHA-256 |
|---|---|
| `ARCHITECTURE.md` | `5a862535ec3405c13c89207257f403be9be0abff3ea0fe1ac1d651c4e4085592` |
| `DB_DESIGN.md` | `e70b4bf4c1fbfb76b57f1f52839c8ae1ecc58d7ddfb7d585f7c572baf301a31b` |
| `DEVELOPMENT_STATUS.md` | `62ebfc1cef3c9b83ca78e24a4f345fef05019191c286280f29c39c282081d46f` |

`DEVELOPMENT_STATUS.md` is a pre-existing modification of this baseline and was read, not altered.

### 3.3 Explicitly not read

No embedding `.npz`, no `.meta.json` sidecar, no `employee.json` instance from the data tree, no attendance journal, no audit journal, no PostgreSQL row, no camera frame, and no face-sample image. Only source and design prose were opened.

---

## 4. Employee active-state authority map

### 4.1 Where `is_active` lives

| Representation | Written by | Read by (eligibility-relevant) | Label |
|---|---|---|---|
| PostgreSQL `employee.is_active` (`BOOLEAN NOT NULL DEFAULT TRUE`, `migrations/V001__employee.sql`) | `EmployeeRepository.create` (from the request default `true`) and `EmployeeRepository.deactivate` (`_DEACTIVATE_SQL`, `src/employee_repository.py:100–103`, invoked at :329) | `GET /employees*`, `PATCH /employees/{id}`, operator check-out (`api_service._operator_engine` :464) | `SOURCE-VERIFIED` |
| Enrollment manifest `employee.is_active` (`<DATA_DIR>/employees/<enc>/employee.json`) | `EnrollmentService._persist` only (`src/enrollment.py:668–681`: `"employee": employee.to_dict()`), plus the smoke fixture `_write_smoke_manifest` (`src/integration_demo.py:1633`) and the benchmark fixture (`tools/benchmark_cv_pipeline.py:500`) | `FaceRecognitionService._is_eligible` → `_resolved_active` (`src/face_recognition.py:607–616`, :624–651); `enrollment_bridge._validate_eligibility_manifest` (type check only, :190) | `SOURCE-VERIFIED` |
| Embedding record + sidecar (`<enc>.npz`, `<enc>.meta.json`) | `EmbeddingStorageService.save` (`src/embedding_storage.py:319`, `_persist` :458) | Nothing — sidecars carry `format_version`/`employee_id`/`dimension`/`dtype`/`stored_at` and **no status field** | `SOURCE-VERIFIED` |
| In-process `Employee` dataclass | DB read-back, manifest parse, API request | Per-request only | `SOURCE-VERIFIED` |

There are exactly **two persistent copies** of an employee's active status: the database column and the enrollment manifest field. The embedding store deliberately holds none.

### 4.2 Which component is authoritative today

Strictly by what the code executes:

* For **CRUD, listing, rename, audit and operator check-out**, the database column is authoritative. `_operator_engine` states it explicitly in-source: *"The repository row this request already read is the active-status authority; the engine invents nothing and issues no I/O."* (`src/api_service.py:462–466`).
* For **camera recognition eligibility**, the enrollment manifest is authoritative. `FaceRecognitionService._resolved_active` returns the manifest's `is_active` whenever no `active_lookup` was injected (`src/face_recognition.py:624–651`), and the class docstring defines `active_lookup=None` as *"trust the enrollment manifest's stored `is_active` (Step 07 semantics)"* (:334–341). `ARCHITECTURE.md:347–354` and `DEVELOPMENT_STATUS.md:4809–4820` document the same contract.

So the system has **two authorities for one fact**, selected by caller, with no reconciliation between them. That is the structural root cause examined in §10.

### 4.3 Does deactivation update every representation?

**No.** `EmployeeRepository.deactivate` issues one statement — `UPDATE employee SET is_active = FALSE … RETURNING …` (`src/employee_repository.py:100–103`) — inside the wiring's per-operation connection scope (`src/db_employee_repository.py`, module docstring). Its own docstring delimits the responsibility: *"Set `is_active = FALSE` and return the read-back row. … (Inactivity enforcement stays downstream, engine/API — this layer persists status only.)"* (:321–324). Nothing in the repository, the service facade (`api_service.EmployeeQueryService.deactivate` :288–290), or the route (`src/api.py:1196–1237`) touches the filesystem, the manifest, the embedding records or any in-process recognizer. `SOURCE-VERIFIED`.

The manifest's `is_active` is written **once**, at enrollment, from `EnrollmentService.enroll(..., is_active=True)`'s validated `Employee` (`src/enrollment.py:310–336` → `_persist` :636 → manifest :668–681). Every other manifest write in the tree is a test/benchmark/smoke fixture. `SOURCE-VERIFIED` (`grep` for `MANIFEST_FILENAME`/`employee.json` writes yields only `enrollment._persist`, `integration_demo._write_smoke_manifest`, and `tools/benchmark_cv_pipeline`).

### 4.4 Reactivation

**No supported reactivation path exists.** The only statement that mutates `is_active` in the application is `_DEACTIVATE_SQL`, which hard-codes `FALSE`; there is no `set_active(True)`, no `PUT`, no "activate" route in the approved eight-route inventory (`src/api.py:232–239`), and no CLI. Reactivation would require a manual SQL statement outside the application. `SOURCE-VERIFIED`.

### 4.5 Employee deletion

**No employee-deletion operation exists.** The repository interface, as enforced at construction, is exactly `create`, `get`, `list`, `update_full_name`, `deactivate` (`src/api_service.py:240`), and the route inventory contains no `DELETE`. `tools/delete_enrollment.py` deletes **enrollment artifacts** (embedding → sidecar → manifest → directories, per its own docstring) and cannot touch the DB row, which therefore survives as an active/inactive metadata record with no manifest and no embedding. `SOURCE-VERIFIED`.

### 4.6 Can the two representations diverge, and is divergence detected?

They **can** diverge, and today they routinely do after any API deactivation. There is no detection, no logging, no comparison and no repair path:

* no code reads both values and compares them;
* `employee_export` (`src/employee_export.py`) exports the **manifest** value as the record's `is_active` (`DB_DESIGN.md` §9.2), so an export after an API deactivation would carry `true`;
* `tools/import_employee_metadata.py` reports a differing `is_active` as a conflict and **never updates** (`DB_DESIGN.md` §9.3; `tools/import_employee_metadata.py:33–34`), so the flip side of a manual DB change would also be reported as an unresolvable conflict rather than reconciled.

`DB_DESIGN.md:904–906` already records the risk in prose — *"Post-enrollment name/status changes are impossible today (nothing writes `is_active` after enrollment), so the manifest cannot currently be stale relative to the database — but recognition keeps reading the manifest's status, so a divergence window exists once DB-backed reads arrive. That is recorded, not resolved, here."* That premise is **no longer true** at this baseline: the P6 API deactivation path exists and writes the DB column. `SOURCE-VERIFIED` for the code; `DERIVED` for the conclusion that the design note is now stale (see F-P749-03).

---

## 5. Recognition composition call graph

### 5.1 Live composition (`src/integration_demo.py`)

```
run_live(settings, config, window_factory, max_frames, monotonic, wall_clock, liveness_config)   :805–813
│   ── signature accepts NO employee repository, NO DSN, NO lookup callable ──
│
├── prerequisites (YuNet / SFace file probes)                                              :~866–909
├── if config.durable:                                                                     :923
│     AttendanceEngine(config=ATTENDANCE, monotonic_clock, clock_wall,
│                      open_session_lookup=make_journal_open_session_lookup(store))        :942–948
│        └─ active_lookup NOT passed  → self._active_lookup is None
│     recover_attendance_startup_state(...)                                                :949–951
│     DurableAttendanceService(attendance, durable_store)                                  :952
├── camera.open() / quality assessor / unknown-face handler                                :~990–1015
├── if sface available:                                                                    :1018
│     FaceRecognitionService(embedder=..., storage=EmbeddingStorageService(...),
│                            settings=settings)                                            :1033–1037
│        └─ active_lookup NOT passed  → manifest is_active is the only gate
├── verifier = TemporalVerifier()                                                          :1041–1042
├── if verifier and not durable: attendance = AttendanceEngine()                           :1057–1060
│        └─ active_lookup NOT passed, and no config/lookup at all
└── loop: recognize(crop)                                                                  :1128
          → status MATCHED → verifier.update → VERIFIED
          → liveness gate (optional, :1160–1173)
          → durable_service.process(verification)  or  attendance.update(verification)     :1177–1184
```

Consequences, all `SOURCE-VERIFIED` as wiring facts:

1. The live recognizer has **no** active-status dependency other than the manifest.
2. Both attendance engines in the live path (durable :942–948, non-durable :1057–1060) have `active_lookup=None`, and `AttendanceEngine._refuse_inactive` returns `None` immediately in that case (`src/attendance.py:884–885`). The `INACTIVE_EMPLOYEE` status is therefore unreachable in the live loop.
3. `run_live` cannot consult the database because it is never given anything that could: no repository, no DSN, no callable. Adding an authority here is a **composition** change, not a wiring tweak inside an existing dependency. (`DERIVED` from the signature and composition.)
4. The smoke composition is identical in this respect: `FaceRecognitionService(..., config=RecognitionConfig(min_similarity=0.4, min_margin=None), settings=settings)` (:473–478) with no `active_lookup`, and its engines (:501–507, :526–528) likewise.

### 5.2 Eligibility path inside the recognizer (`src/face_recognition.py`)

```
recognize(face_crop, candidate_employee_ids=None)                                   :385
├─ _validate_crop_shape                                                            :~408
├─ embedder.embed(crop) → RecognitionModelError on failure                         :~410–419
├─ _vector_contract(query_vector, "query")                                          :~421–425
├─ candidate IDs: storage.list_employee_ids()  or explicit subset                   :434–444
├─ for employee_id in requested_ids:                                                :446
│    ├─ _is_eligible(employee_id)                            → ManifestIntegrityError│
│    │    ├─ manifest_path = employees_dir / safe_dir_name(id) / "employee.json"     :561–566
│    │    ├─ absent + require_enrollment=True → False                                :567–575
│    │    ├─ read_text + json.loads → ManifestIntegrityError                        :576–585
│    │    ├─ format_version must be int == 1                                        :586–600
│    │    ├─ employee.employee_id must be a non-empty str and equal the requested ID :601–612
│    │    ├─ employee.is_active must be a bool → ManifestIntegrityError otherwise    :613–619
│    │    └─ _resolved_active(id, manifest_present=True, manifest_active=active)     :620–622
│    │         ├─ active_lookup is not None → call it; non-bool → ManifestIntegrityError :636–644
│    │         ├─ manifest_active is False → False                                     :645–649
│    │         └─ otherwise → True                                                     :650
│    ├─ except ManifestIntegrityError: fail_closed → re-raise; "skip" → continue     :449–458
│    ├─ storage.load(employee_id); KeyError → RecognitionStorageError                :459–470
│    └─ candidates.append((id, record))
└─ scoring loop: dimension check, _vector_contract, cosine_similarity, isfinite       :472–505
```

The eligibility decision is therefore a **pure function of the manifest file plus an optional injected callable**. It performs no database access, has no cache, and holds no state between calls. `SOURCE-VERIFIED`.

### 5.3 Operator check-out path (`src/api_service.py`)

```
POST /attendance/{employee_id}/checkout                                              src/api.py:1283–1300
└─ lookup(key) = get_employee().get(key)   ← live DB read, EmployeeNotFound→None      :1287–1291
   └─ AttendanceQueryService.check_out(employee_id, employee_lookup)                  :~395–420
      └─ _check_out_under_lock(employee)                                              :~415
         └─ _operator_engine(employee, events)                                        :~445–490
            └─ AttendanceEngine(..., active_lookup=lambda id: id == employee.employee_id
                                                     and employee.is_active)          :458–466
```

This is the **only** place in the tree where a live composition injects a real active-status authority, and it is derived from a row already read for the request — zero extra I/O. `SOURCE-VERIFIED` (§4.2 cites the in-source comment).

---

## 6. Deactivation lifecycle trace

Entry point: `POST /api/v1/employees/{employee_id}/deactivate` (`src/api.py:1196–1237`). The operation was **not executed**; the trace is read from source.

| Step | What happens | Where | Label |
|---|---|---|---|
| 1 | Session identity + `employees:deactivate` permission enforced; foreign-Origin refused before business work | `guard(...)` / `mutation_origin_guard` params :1202–1203, module docstring :58–66 | `SOURCE-VERIFIED` |
| 2 | Audit intent opened (`EMPLOYEE_DEACTIVATE`, target = employee ID) | `_begin_mutation(...)` :1212–1219 | `SOURCE-VERIFIED` (call only) |
| 3 | **DB row updated**: `UPDATE employee SET is_active = FALSE … RETURNING` | `get_employee().deactivate(id)` :1221 → `EmployeeQueryService.deactivate` (`api_service.py:288–290`) → `EmployeeRepository.deactivate` (`employee_repository.py:320–336`) → `_DEACTIVATE_SQL` :100–103 | `SOURCE-VERIFIED` |
| 4 | Missing row → typed `EmployeeNotFound` → sanitized `404 EMPLOYEE_NOT_FOUND` | :1222–1229 | `SOURCE-VERIFIED` |
| 5 | Success → audit `applied(status=200)` and the four-field employee payload (`is_active:false`) | :1237 + `employee_payload` | `SOURCE-VERIFIED` |
| 6 | **Embedding metadata updated?** No. Sidecars have no status field and are not opened | `embedding_storage` sidecar contract | `SOURCE-VERIFIED` |
| 7 | **Embeddings removed?** No. No delete call exists on this path; `EmbeddingStorageService` has no delete API in this call graph | grep `deactivate` across `src/` and `tools/` | `SOURCE-VERIFIED` |
| 8 | **Recognition eligibility changes immediately?** No. The manifest still says `true` and the live recognizer reads only the manifest | §5.1, §5.2 | `SOURCE-VERIFIED` |
| 9 | **Attendance eligibility changes immediately?** Only for operator check-out (DB-derived hook, step 3 fed it). Not for the biometric live loop (`active_lookup=None`) | `attendance.py:884–885`, :604, :869 | `SOURCE-VERIFIED` |
| 10 | **Audit persisted?** An `EMPLOYEE_DEACTIVATE` intent is opened and closed around the DB call; journal durability is the existing audit writer's contract | :1212, :1237; writer internals out of scope here | `SOURCE-VERIFIED` (intent) / not further traced |
| 11 | **Can it partially fail?** Yes, in one direction only: the DB commit and the audit close are separate operations, so a failure after commit can leave an applied DB change with an uncertain audit outcome (the route's generic handler answers a sanitized 5xx). Nothing else can be half-updated because nothing else is updated | :1231–1235 | `DERIVED` |

**Net lifecycle result:** deactivation is a **single-store operation** (PostgreSQL) plus an audit record. It is complete with respect to metadata CRUD and operator check-out, and **incomplete with respect to recognition**, because the recognition authority is a different store that this operation never touches.

---

## 7. Cross-process consistency findings

| Question | Finding | Label |
|---|---|---|
| Does recognition run in a separate process from CRUD? | Yes in every supported deployment. The API (`src/api.py`, DB-backed, no camera) and the live camera loop (`src/integration_demo.py run_live`, camera + models, no DB) are distinct executables/compositions; `run_live` is not a route and receives no repository. | `SOURCE-VERIFIED` |
| Do CLI enrollment/update/deactivation run outside recognition? | Yes. `tools/enroll_employee.py` and `tools/delete_enrollment.py` are separate processes that write files; `tools/import_employee_metadata.py` writes only the DB and never a manifest; `tools/delete_enrollment.py` writes only files and never the DB. | `SOURCE-VERIFIED` |
| Is there any notification/refresh/invalidation mechanism? | **None.** No event bus, no inotify/watch, no signal, no IPC, no version counter, no cache at all in the recognizer (P7.4.8 established zero caches). | `SOURCE-VERIFIED` |
| Can recognition rely on in-process events? | No — the deactivating process is the API, and the recognizing process cannot observe API memory. | `DERIVED` from §7 row 1 |
| What freshness guarantees exist? | **None.** The manifest is read on every `recognize` call, but the value it contains is fixed at enrollment and never refreshed, so "fresh read of a permanently stale value" is the actual guarantee. | `SOURCE-VERIFIED` |
| What happens when the DB is unreachable during recognition? | Nothing, because recognition never contacts the DB. DB outage is currently **invisible** to recognition eligibility — which is precisely why the defect cannot be detected or failed-safe today. | `SOURCE-VERIFIED` (`recognize` performs no DB import or call) |

**Cross-process implication for any future fix:** because the writer and reader are different processes and the embedding/manifest mutation surface is file-based CLIs, a cache-based fix cannot use in-process invalidation. P7.4.8 §12 established that invalidation would require filesystem identity (`mtime_ns`/`size` of `employee.json`, `.npz`, `.meta.json`, plus `stored_at`) and a directory-level signature for newly added employees; this checkpoint adds that a DB-sourced `is_active` **cannot** be invalidated by any filesystem signal at all, because the DB lives outside the file tree. `DERIVED`.

---

## 8. State-behavior table

"Current" is what the reviewed source executes today; "Intended" is what the in-source docstrings/design documents assert; "Gap" names the discrepancy. No policy is invented here.

| Employee state | Current recognition eligibility | Current attendance outcome (live loop) | Intended (as documented) | Gap |
|---|---|---|---|---|
| **Active, valid embedding + manifest** | Eligible (manifest `true`, no override) | Event created after VERIFIED (+liveness when enabled) | Same | none |
| **Deactivated via API, embedding retained** | **Still eligible** (manifest untouched) | **Event can be created** for a verified identity | ⚠️ Unresolved — docs call the DB "the active-status authority" for the request path while recognition trusts the manifest | **F-P749-01** |
| **Active, embedding missing (never bridged)** | Not a candidate: `storage.list_employee_ids()` never yields it, so it is absent before eligibility is even evaluated | No event (cannot be MATCHED) | Same | none |
| **Active, manifest missing (embedding present)** | Excluded when `require_enrollment=True` (default); eligible when `False` | No event by default | Same | none |
| **Corrupt embedding (candidate listed, record unreadable/malformed)** | `Recognize` raises typed `RecognitionStorageError` / `EmbeddingRecordFormatError` / `CorruptEmbeddingRecordError`; no decision at all — the whole frame fails | No event for that frame; the live loop's generic handler ends the run | Same (fail-closed, `SOURCE-VERIFIED`) | none here — related P7.4.8 F-P748-02 remains OPEN |
| **Corrupt manifest (`is_active` non-bool, bad version, ID mismatch)** | `ManifestIntegrityError` → under default `fail_closed`, the entire decision raises | No event; run aborts | Same | none |
| **DB unavailable** | Unchanged: recognition succeeds/fails exactly as without the DB | Unchanged | Not documented | Silent — no detection, no fail-closed path (`DERIVED` consequence of §5.1) |
| **DB says inactive, manifest says active** | Eligible (manifest wins) | Event can be created | Contradictory documents (§4.2) | **F-P749-01 / F-P749-04** |
| **DB says active, manifest says inactive** | Excluded (manifest wins) | No event | Not documented | Reverse divergence, also undetected |
| **Newly created employee (DB row only, no enrollment)** | Not a candidate (no stored record) | No event | Same | none — CRUD-before-enrollment is expected |
| **Manifest exists with `is_active:false`, embedding bridged** | Excluded by `_resolved_active` | No event | Same | `enrollment_bridge` permits bridging it (bool type check only, `:190`) — F-P749-08 (Info) |
| **Reactivated employee** | **Unreachable state** — no activation path exists | n/a | Not documented | **F-P749-02** |
| **Deleted employee** | Two incompatible meanings: DB-row deletion unsupported; artifact deletion (CLI) leaves the DB row and removes manifest+embedding → becomes ineligible for recognition while remaining an active DB employee | No event | Not documented | **F-P749-05** (semantic, see §14) |

---

## 9. Fail-closed analysis

The authorization asks whether the system can safely reject or deny when active-state authority is unavailable, distinguishing recognition result, attendance decision, candidate eligibility and system availability.

**Today the question is vacuous, and that is the finding.** There is no active-state authority lookup on the recognition path to be unavailable. `_resolved_active` either consults an injected callable or reads a local file; the live composition injects nothing (`§5.1`). Consequently:

| Dimension | Current behaviour | Assessment |
|---|---|---|
| **Recognition result** | Never depends on DB availability. Deterministic from manifest + storage. | Not a fail-closed question today; becomes one the moment a lookup is injected |
| **Candidate eligibility** | A deactivated employee remains eligible. Eligibility is "fail-open" with respect to deactivation. | **Fail-open by omission** (`SOURCE-VERIFIED`) |
| **Attendance decision** | Live engines have no hook ⇒ `_refuse_inactive` returns `None` ⇒ no `INACTIVE_EMPLOYEE` possible. A VERIFIED identity therefore produces an event regardless of status. | **No gate on the biometric path** (`SOURCE-VERIFIED`) |
| **System availability** | Recognition keeps working during a DB outage — desirable, but only because it is ignorant of the DB | Trade-off to be decided, not a defect in itself |

**A recognition failure today cannot silently become a successful attendance event** in the narrow technical sense: `recognize` raising a typed error aborts the frame before the attendance stage, and the run terminates rather than continuing. `SOURCE-VERIFIED` at `src/face_recognition.py:446–505` and `src/integration_demo.py:1128` (the `recognize` call is unguarded inside the frame branch) plus the loop's `except Exception` handler (:1216–1221) which logs, prints, and re-raises. **But the inverse holds:** a *successful* recognition of a deactivated employee does become an attendance event, which is the real correctness failure.

**Derived consequence that constrains any fix:** if a DB-backed `active_lookup` is injected naively, a `DatabaseUnavailableError` would propagate from `_resolved_active` (no `except` covers it beyond `ManifestIntegrityError`) through `recognize` into the frame loop, where the generic handler aborts the entire live run. That is fail-closed but coarse: total unavailability instead of a per-candidate refusal. Whether that is acceptable is an **OWNER DECISION REQUIRED** (D-P749-02 in §13).

---

## 10. F-P748-01 disposition

**Disposition: CONFIRMED** (source-verified at this baseline; not behaviourally exercised).

The authorization's ten required conclusions, answered explicitly:

1. **Is F-P748-01 confirmed, partially confirmed, or refuted?** **Confirmed.** Deactivation does not reach recognition eligibility, and the live composition injects no active-state authority into either the recognizer or the attendance engine.
2. **Exact root cause.** A single fact (`is_active`) has two persistent representations (`employee.is_active` in PostgreSQL; `employee.is_active` in the enrollment manifest) with **one writer each and no reconciliation**: `EmployeeRepository.deactivate` writes only the DB row (`_DEACTIVATE_SQL`, :100–103), `EnrollmentService._persist` writes the manifest exactly once at enrollment (:668–681), and the consumer (`FaceRecognitionService._resolved_active`, :624–651) defaults to the manifest whenever `active_lookup is None` — which is exactly how `run_live` constructs it (`src/integration_demo.py:1033–1037`). The missing piece is not a bug in any single unit; it is an absent **composition** decision about which store is authoritative for recognition.
3. **Authoritative source for active status today.** Ambiguous by construction: the DB for CRUD and operator check-out (`api_service.py:462–466`), the manifest for camera recognition (`face_recognition.py:334–341`, `ARCHITECTURE.md:349–353`). There is no single authority.
4. **Is recognition eligibility different from attendance authorization?** **Yes, and inconsistently so.** Operator check-out authorizes against the live DB row; biometric check-in authorizes only against the manifest; the temporal verifier carries no status at all. Two operators of the same system would refuse the same employee's check-out while the camera still checks them in.
5. **Can deactivated employees still be recognition candidates?** **Yes**, provided their enrollment manifest and embedding remain on disk — which nothing in the deactivation path changes.
6. **Can the defect be exploited or produce incorrect attendance outcomes?** **Yes, both.** It produces an incorrect attendance outcome (an accepted event attributed to a deactivated employee) whenever that employee's face is presented. Exploitation requires physical presence of the person (or a presentation attack that defeats the optional liveness stage) plus a running live loop; no credentials, no network access, and no code execution are needed. There is no evidence of exploitation and none is claimed; this is a capability statement, `DERIVED` from the source.
7. **Safe expected behaviour if the DB lookup fails?** **Undefined today** (no lookup exists). A fail-closed posture requires that a lookup failure never yields `MATCHED`. Which of "exclude the candidate", "refuse the frame", or "stop the run" applies is an **OWNER DECISION REQUIRED**.
8. **Minimum safe remediation boundary.** Declare one authority for recognition eligibility; supply it through the existing `active_lookup` seam at the live composition; define its failure posture; propagate the same authority to the live attendance engine (or explicitly document that recognition-only gating suffices). No manifest rewrite, no reactivation feature, no caching, no schema change. See §11.
9. **Which optimization designs must be blocked or constrained?** O5 (cross-call cache), O6 (startup preload) and O7 (persistent index) are **blocked** for any cached status field and constrained even for embeddings; O1 is allowed only if the snapshot carries no active state. Full matrix in §12.
10. **Can the optimization program proceed in parallel?** **Yes, partially.** O2, O3, O4 and O8 are independent of eligibility authority and may proceed. O1 may proceed only under the "no status in the snapshot" constraint. O5–O7 must wait for D-P749-01 (authority declaration), because a cache designed before the authority is settled would hard-code the wrong staleness model.

F-P748-01 is **not closed** by this checkpoint: closure requires the authority decision plus code change plus behavioural verification (a deactivated employee with a retained embedding must be excluded, and must not generate an attendance event). Nothing was implemented or verified behaviourally here.

---

## 11. Minimum safe remediation contract

Proposed, **not implemented**. This is a boundary definition, not a design document and not an authorization.

### 11.1 Boundary

**In scope (minimum):**

| # | Requirement | Rationale |
|---|---|---|
| R1 | One declared authority for recognition eligibility — DB or manifest — recorded as an explicit approved decision | Two authorities is the root cause; fixing either side without the decision just moves the disagreement |
| R2 | Supply that authority through the **existing** `active_lookup` seam (`FaceRecognitionService.__init__`, :321/:367); no new eligibility logic inside the recognizer | The seam already validates the return type and already fails closed on non-bool (`:636–644`) |
| R3 | Wire it at the live composition (`run_live`), which today receives no repository and no DSN — the composition signature is part of the change | §5.1 fact 3 |
| R4 | Give the live attendance engine the **same** authority (or explicitly record that the recognition gate alone is sufficient) | Otherwise the two attendance entry points keep diverging (`§4.6`, `§8`) |
| R5 | Define a failure posture for lookup errors and non-bool returns, and make it explicit in the composition | Today an exception would abort the run; that must be a decision, not an accident |
| R6 | Keep the existing fail-closed recognition behaviour intact (corrupt manifest/record still raises; never downgraded to `UNKNOWN`) | Do not trade one silent failure for another |
| R7 | Behavioural verification criteria: (a) deactivated employee with retained embedding is excluded; (b) no attendance event is produced for them; (c) an active employee is unaffected; (d) a lookup failure never yields `MATCHED`; (e) operator check-out behaviour is unchanged | These are criteria, not executed tests |

**Explicitly out of scope:** rewriting manifests, adding a reactivation surface, adding employee deletion, changing the embedding storage format, adding caches/indexes, changing thresholds, or altering the audit contract.

### 11.2 Two structurally different fixes (both compliant with the boundary)

* **Option A — DB is the authority for recognition.** Inject a read-only, DB-backed `active_lookup` at the live composition. Recognition becomes DB-dependent: it gains correctness and loses outage independence, and requires a defined failure posture (R5). Cost: one query per candidate unless batched — which is exactly where O1/O2 become relevant and why §12 constrains them.
* **Option B — the manifest is the authority for recognition.** Then the *deactivation path* is what must change: deactivation would have to update the manifest too. This conflicts with the current single-writer discipline (`enrollment._persist` owns `employee.json`), with `enrollment_bridge`'s no-overwrite stance, and with the fact that the API process has no mandate to write employee data files. It also leaves the DB and the manifest in two places still, just written together.

`DERIVED` assessment: Option A uses an existing seam and keeps the API as the only metadata writer; Option B requires a new cross-store write on a mutating HTTP path. Neither is chosen here — **D-P749-01**.

### 11.3 What must NOT be treated as the fix

* Rewriting `employee.json` at deactivation while leaving `active_lookup` unset is Option B implemented without the decision, and would create a second writer of a file whose ownership is currently single.
* Injecting a lookup that returns `True` on error ("optimistic") inverts fail-closed and is prohibited by R6.
* Caching the status inside a recognition snapshot without R5 and a staleness bound would convert a known-stale read into an *unknown*-staleness read (§12, O1).

---

## 12. Optimization impact matrix O1–O8

Columns: **Depends on authority?** (does the candidate's correctness assume a settled eligibility authority); **Can preserve stale status?**; **Requires DB reads?**; **Requires invalidation?**; **Consistency/concurrency risk**; **Designable without resolving F-P748-01?**

| ID | Candidate | Depends on authority | Can preserve stale `is_active` | DB reads | Needs invalidation | Concurrency/consistency risk | Designable now? |
|---|---|---|---|---|---|---|---|
| **O1** | Per-call validated snapshot (embedding records for one decision) | **Only if it carries status.** The snapshot's purpose is bypassing repeated `_is_eligible`/`load` I/O | **Yes, if status is included** — a snapshot taken once per call is stale for the rest of that call | No (unless the lookup is DB-backed) | Per-call only, if it holds records; none if it holds IDs | Low within a call; **must not** be reused across calls | **Constrained yes** — permit record/ID snapshot, forbid caching `is_active` in it |
| **O2** | Bulk-read storage API (one directory scan instead of N opens) | No — it returns records/IDs, not status | No (returns no status) | No | None beyond the call | Low; must preserve "listed but vanished → typed error" | **Yes, independently** |
| **O3** | Remove redundant query-vector re-validation/normalization per candidate | No | No | No | None | None (pure arithmetic) | **Yes, independently** |
| **O4** | Vectorized/matrix scoring | No | No | No | None | Low; must keep per-candidate typed errors and `(-score, id)` tie rule | **Yes, independently** |
| **O5** | Cross-call embedding cache with filesystem identity | **Yes** — a cache is a second representation; if it also holds status, a third | **Yes, structurally** — a cross-call cache is exactly the mechanism that would keep a deactivated employee eligible after the authority changed | Possibly, if the authority is DB-backed (cache would need DB invalidation too) | **Yes** — `mtime_ns`/`size` of `employee.json`, `.npz`, `.meta.json`, `stored_at`, plus directory signature | High: two processes, no notification channel (§7) | **BLOCKED** for status; embeddings-only still needs the staleness contract |
| **O6** | Startup preload | **Yes** — a preload is the longest-lived snapshot in the process | **Yes, maximally** — hours-old status | Possibly | **Yes**, same problem as O5 with a longer horizon | High | **BLOCKED** until D-P749-01 defines the freshness model |
| **O7** | Persistent index (rebuildable on-disk catalogue) | **Yes** — same as O5/O6 plus durability | **Yes** — an index can outlive the process | Possibly | **Yes**, plus a rebuild/repair policy | Highest: durable divergence survives restarts | **BLOCKED** |
| **O8** | Directory-listing cache (`list_employee_ids`) | Weak — affects which IDs are candidates, not their status | Only by omitting newly added/deactivated candidates, and only if TTL is long | No | TTL or directory signature | Low–medium | **Yes, with a TTL**, but note it interacts with the DB-authority option: a DB-only deactivation does **not** change directory content, so no listing cache can repair status staleness |

**Programme-level reading.** O2/O3/O4 are I/O-and-arithmetic optimizations that touch neither authority nor freshness and can proceed. O8 is safe only as a bounded-TTL listing cache and cannot be relied on for status. O1 is the natural place to *place* the authority lookup efficiently (one validated snapshot per call, status resolved once per call rather than per candidate), but only after the authority is declared. O5/O6/O7 are structurally incompatible with an unresolved authority: each is a second persisted representation of a fact that already has two unreconciled representations.

---

## 13. Open owner decisions

No decision is made here. Each is required before remediation or before O5–O7 design.

| ID | Decision | Why it blocks | Options (not ranked) |
|---|---|---|---|
| **D-P749-01** | **Which store is authoritative for recognition eligibility** — PostgreSQL `employee.is_active`, or the enrollment manifest | Root cause; determines whether the fix is in composition (Option A) or in the deactivation write path (Option B) | A: DB via injected lookup; B: manifest via deactivation rewrite; C: DB authoritative with the manifest demoted to enrollment-time record (documentation + `active_lookup` always injected) |
| **D-P749-02** | **Failure posture when the authority is unavailable** | Determines whether a DB outage excludes candidates (`skip`-like), refuses the frame, or stops the run | Exclude-candidate; refuse-frame; stop-run; hybrid (refuse-frame with bounded retry) |
| **D-P749-03** | **Acceptable staleness bound** for eligibility | Blocks O5/O6/O7 and any per-call vs per-second caching decision | Zero (read every decision); per-call; bounded seconds; process-lifetime (preload) |
| **D-P749-04** | **Whether the live attendance engine needs its own gate** once recognition is gated | Duplicate gating vs defence in depth; affects `run_live` construction and any future headless entry point | Recognition-only gate; engine gate too; single shared authority function used by both |
| **D-P749-05** | **Reactivation and deletion semantics** (F-P749-02) — currently activation is impossible through the application and deletion has two incompatible meanings | Determines whether the eligibility contract needs a `reactivated` state and what a deleted artifact means | Add activation path; DB row is the only record and files are derived; declare artifacts authoritative — all currently unsupported |
| **D-P749-06** | **Whether a manifest/DB reconciliation check should exist** (detect + log divergence, no auto-repair) | Without it, divergence stays invisible even after the authority is settled | Periodic/startup check with sanitized logging; explicit "no check" decision |
| **D-P749-07** | **Status of the `DB_DESIGN.md` §9.1 premise** (`nothing writes is_active after enrollment`) | It is now false and informs downstream design/export reasoning | Correct the design record in a separate authorized documentation checkpoint |

---

## 14. Findings severity/status

| ID | Severity | Finding | Evidence | Status |
|---|---|---|---|---|
| **F-P749-01** | **High** | Deactivation does not reach recognition eligibility: DB-only write, manifest unchanged, no `active_lookup` in `run_live`, no gate in either live attendance engine. A deactivated employee with a retained embedding remains an eligible candidate and can generate an attendance event. | `employee_repository.py:100–103`, :320–336; `enrollment.py:668–681`; `face_recognition.py:434–470`, :613–651; `integration_demo.py:942–948`, :1033–1037`, :1057–1060, :1128–1184; `attendance.py:884–885` | **CONFIRMED / OPEN** (`SOURCE-VERIFIED`; behaviour `NOT MEASURED`) |
| **F-P749-02** | Medium | No reactivation path exists anywhere: `_DEACTIVATE_SQL` hard-codes `FALSE`, no activate route/CLI/repository method. A mistakenly deactivated employee can only be restored by manual SQL outside the application. | `employee_repository.py:100–103`; route inventory `api.py:232–239`; `api_service.py:240` | **OPEN** (`SOURCE-VERIFIED`) |
| **F-P749-03** | Medium | `DB_DESIGN.md:904–906` records that "nothing writes `is_active` after enrollment" and therefore the manifest "cannot currently be stale". That premise is false at this baseline, and the same section already predicted this divergence window. Design/export reasoning that trusts it is unsound. | `DB_DESIGN.md:898–906`; `api.py:1196–1237`; `employee_export` manifest-as-source (`DB_DESIGN.md` §9.2) | **OPEN** (`SOURCE-VERIFIED` text vs code) |
| **F-P749-04** | Medium | Two unreconciled persistent representations of `is_active` with no detection, logging or repair in either direction; `employee_export` propagates the manifest value and the importer can only report the difference as an unrepairable conflict. | §4.6; `tools/import_employee_metadata.py:33–34`; `DB_DESIGN.md` §9.2–9.3 | **OPEN** (`SOURCE-VERIFIED`) |
| **F-P749-05** | Medium | Policy asymmetry: operator check-out refuses a deactivated employee from the live DB row (`api_service.py:464–466`, `attendance.py:869`), while the biometric live loop would check the same person in. One system, two answers for one fact. Also: `tools/delete_enrollment.py` removes artifacts but not the DB row, making "deleted" mean "ineligible but still an active employee". | `api_service.py:458–470`; `integration_demo.py:1057–1060`; `tools/delete_enrollment.py` docstring; `api_service.py:240` | **OPEN** (`SOURCE-VERIFIED`) |
| **F-P749-06** | Medium | No failure posture exists for an injected eligibility authority. Source-derivable: a DB error raised inside `_resolved_active` is not caught (only `ManifestIntegrityError` is, `face_recognition.py:449–458`) and would propagate through the unguarded `recognize` call in the frame loop to the generic `except Exception` that terminates the run. Any remediation must choose this behaviour deliberately. | `face_recognition.py:449–458`, :636–644; `integration_demo.py:1128`, :1216–1221 | **OPEN** (`DERIVED`) |
| **F-P749-07** | Info | The only enrollment CLI calls `enroll(employee_id, full_name)` (`tools/enroll_employee.py:227`), so the manifest's `is_active` is always `true` in practice; `EnrollmentService.enroll` accepts `is_active` but no caller passes `False`. A manifest can therefore never record `false` through supported tooling. | `tools/enroll_employee.py:227–229`; `enrollment.py:310–326` | **INFO** (`SOURCE-VERIFIED`) |
| **F-P749-08** | Info | `enrollment_bridge._validate_eligibility_manifest` requires `is_active` to be a **bool**, not to be `True` (`:190–195`). Bridging a manifest marked `false` therefore succeeds and creates a stored-but-permanently-ineligible record. Harmless today; relevant if Option B is chosen. | `enrollment_bridge.py:143–197` | **INFO** (`SOURCE-VERIFIED`) |
| **F-P749-09** | Info | `AttendanceEngine._refuse_inactive` silently returns `None` when no hook is supplied. This is documented ("the engine invents no active status") but means the *absence* of a gate is indistinguishable from an *active* employee at the decision layer — a fail-open default that only a caller can correct. | `attendance.py:31–37`, :880–903 | **INFO** (`SOURCE-VERIFIED`) |

Nothing is closed by this review. F-P748-01 from P7.4.8 is superseded in detail by F-P749-01 and remains **OPEN**.

---

## 15. Verification/integrity results

| Check | Result |
|---|---|
| Source hashes unchanged before/after the review | **PASS** — all 16 code hashes and 3 document hashes from §3 re-computed identically |
| Only the authorized report created | **PASS** — one new untracked file, `docs/PHASE7_4_9_RECOGNITION_ELIGIBILITY_AUTHORITY_REVIEW.md` |
| Existing modified/untracked files intact | **PASS** — same 8 ` M` paths and same 10 prior `??` paths as preflight |
| No staged changes | **PASS** — `git diff --cached --name-only` empty |
| No database connection or query | **PASS** — no driver invocation, no `psql`, no repository call; DB behaviour is read from source only |
| No employee/attendance/audit record inspection | **PASS** — no data directory, journal, or export artifact opened |
| No biometric/embedding/camera access | **PASS** — no `.npz`, `.meta.json`, `employee.json` instance, sample image, camera or model file opened |
| No tests or benchmarks run | **PASS** — no `pytest`, no timing harness, no profiling |
| Git remained read-only | **PASS** — only `rev-parse`, `status`, `diff --stat`, `diff --cached --name-only`, `ls`, `sha256sum`, `wc` |
| `git diff --check` | **PASS** — clean for tracked changes (it does not examine untracked files; the new report was checked separately: 0 conflict markers, 0 trailing-whitespace lines) |

---

## 16. Deviations

1. **No behavioural confirmation.** Every finding is a source-structure property. Confirming F-P749-01 empirically would require a real enrolled employee, a matching face presentation (or a corrupted record) and a running camera loop — prohibited by §7 and outside a read-only checkpoint. All findings are therefore labelled `SOURCE-VERIFIED` (wiring) or `DERIVED` (consequences), never `MEASURED`.
2. **Audit-writer internals not traced.** The deactivation trace (§6) follows the audit *intent* open/close at the route level but does not descend into `AuditJournalWriter` durability, because the finding does not depend on it. Recorded as a scope limit, not a gap in the finding.
3. **`DEVELOPMENT_STATUS.md` was read as design prose** even though it is a pre-existing modification in this baseline. It was not modified; its §"Employee eligibility" paragraph is treated as documentation of intent, never as evidence of behaviour.
4. **No P7.4.5–P7.4.8 report content was treated as evidence.** Prior checkpoints were referenced only for baseline continuity; every claim in this report derives from the source at §3's hashes.
5. **§12's O1–O8 wording follows P7.4.8's ranking** so the two reports can be read together; the dependency analysis here is new.
6. **No performance numbers appear in this report.** P7.4.7/P7.4.8 timings are deliberately not quoted: this checkpoint is about correctness, and mixing historical measurements into a security analysis would invite treating them as current evidence.

---

## 17. Recommended next checkpoint

**Recommendation only — not authorized, not started.**

`P7.4.10 — Recognition Eligibility Remediation Design` (design-only, no implementation), scoped to producing the decision inputs for D-P749-01, D-P749-02 and D-P749-04: the authority choice with its consequences, the composition change to `run_live`, the failure posture, and the verification plan that will later close F-P749-01.

Only after D-P749-01 and D-P749-02 are settled does it become safe to design O5/O6/O7; until then the optimization programme is limited to O2, O3, O4, O8 and a status-free O1.

A documentation-only unit to correct `DB_DESIGN.md` §9.1 (D-P749-07 / F-P749-03) is independent and could be sequenced wherever the owner prefers.

---

## 18. Final disposition

**COMPLETE WITH FINDINGS.**

* All mandatory preflight conditions passed; the baseline was the recorded one and no stop condition was triggered.
* F-P748-01 is **confirmed** at this baseline as F-P749-01 (High, OPEN): deactivation writes only the database, the enrollment manifest keeps `is_active: true`, `run_live` injects no `active_lookup` into the recognizer or either attendance engine, and therefore a deactivated employee with a retained embedding remains a recognition candidate and can still produce an attendance event.
* Root cause is an unresolved **authority** question (two persistent representations, one writer each, no reconciliation), not a defect in an individual unit. Six further findings and three info-level observations are recorded; none was repaired and none was closed.
* The remediation contract is proposed (§11) and not implemented; all resulting owner decisions remain `PENDING` (§13).
* No source, test, config, dependency or data was modified. No test, benchmark, database query, camera, biometric read, Docker or deployment action occurred. Git remained read-only.
* The only repository change is this report: `docs/PHASE7_4_9_RECOGNITION_ELIGIBILITY_AUTHORITY_REVIEW.md`.

Stopping here as authorized. No remediation, cache design, benchmark, contract change, or further checkpoint is authorized by this document.
