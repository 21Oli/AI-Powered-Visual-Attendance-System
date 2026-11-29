# Phase 7.4.8 — Recognition Storage-Path Cost Review

**Status:** read-only source review / architectural analysis. No source, test, configuration, dependency, threshold or documentation file was modified. No benchmark, profile, camera, biometric, database or Git write operation was performed.

**Disposition:** see §19.

---

## 1. Checkpoint metadata and baseline

| Field | Value |
|---|---|
| Project | AI-Powered Visual Attendance System |
| Phase | 7 — Advanced Liveness & Optimization |
| Checkpoint | P7.4.8 — Recognition Storage-Path Cost Review |
| Mode | READ-ONLY SOURCE REVIEW / ARCHITECTURAL ANALYSIS |
| Executor | Freebuff |
| Date | 2026-11-29 |
| Branch | `main` |
| HEAD | `161d869adaae90b30020cf42de218b287fb87f02` |
| Baseline composition | HEAD **plus** the uncommitted P7.4.5 remediation delta (the same two-part baseline P7.4.6 and P7.4.7 used) |
| Working-tree delta (unchanged) | 8 modified files, `530` insertions / `52` deletions |
| Staged changes | none |
| Prior reports relied on | P7.4.5 (36,907 B), P7.4.6 (52,435 B), P7.4.7 (44,072 B) |
| Report produced | this file (only repository change) |
| Tests | **NOT RUN** (read-only checkpoint) |
| Benchmarks | **NOT RUN** |
| Camera / biometrics | **NOT ACCESSED** |
| Git | **read-only** (status / diff / rev-parse only) |

### 1.1 Evidence labels used in this report

| Label | Meaning |
|---|---|
| `SOURCE-VERIFIED` | Directly established by reading the cited source lines. |
| `DERIVED` | Logically calculated from `SOURCE-VERIFIED` behaviour (arithmetic on verified counts or on previously measured values). |
| `HISTORICAL` | Quoted from an earlier checkpoint's report; not re-measured here. |
| `HYPOTHESIS` | Plausible explanation consistent with the source and the historical numbers, but not experimentally tested in this checkpoint. |
| `NOT MEASURED` | Explicitly outside this checkpoint's authorisation or not attempted. |

No runtime figure in this report was produced by this checkpoint. Every millisecond value below is `HISTORICAL` (P7.1 or P7.4.7) and is used only for reconciliation.

---

## 2. Preflight results

Executed before any inspection.

| Check | Command (read-only) | Result | Verdict |
|---|---|---|---|
| Branch | `git rev-parse --abbrev-ref HEAD` | `main` | PASS |
| HEAD | `git rev-parse HEAD` | `161d869adaae90b30020cf42de218b287fb87f02` | PASS — matches the authorized baseline |
| Working tree | `git status --porcelain=v1` | 8 ` M` + 9 `??` entries exactly as expected | PASS |
| Staged changes | `git diff --cached --name-only` | empty | PASS |
| Delta magnitude | `git diff --stat` | 8 files, `530 insertions(+)`, `52 deletions(-)` | PASS — identical to the pre-P7.4.6 and pre-P7.4.7 figures |
| P7.4.5 present | `ls -la` | 36,907 B | PASS |
| P7.4.6 present | `ls -la` | 52,435 B | PASS |
| P7.4.7 present | `ls -la` | 44,072 B | PASS |
| P7.4.8 target path | `test -e` | `ABSENT` | PASS — safe to create |
| Source digests | `sha256sum` | recorded (§3), identical to P7.4.7's preflight values | PASS |

Modified files (pre-existing, preserved untouched): `DEVELOPMENT_STATUS.md`, `PROJECT_PLAN.md`, `README.md`, `docs/PHASE7_ADVANCED_LIVENESS_OPTIMIZATION_PLAN.md`, `src/integration_demo.py`, `src/liveness.py`, `tests/test_liveness.py`, `tests/test_liveness_integration.py`.

Untracked files (pre-existing, preserved untouched): the eight Phase-7 reports `PHASE7_2A`, `PHASE7_4_1` … `PHASE7_4_7`, and `tests/test_liveness_logging_privacy.py`.

No stop condition was triggered. Nothing required repair; nothing was repaired.

---

## 3. Files inspected with source paths and hashes

All hashes are SHA-256 of the on-disk working-tree file at review time.

| File | Lines | Bytes | SHA-256 |
|---|---:|---:|---|
| `src/face_recognition.py` | 719 | 30,824 | `18e6a167c7a1fde131e43c8cb5004550f31ddd2b1354ca70047dc6d0a97dd87e` |
| `src/embedding_storage.py` | 752 | 31,053 | `bc85882ecc5bea04e5e3b227d46a23801d205447abf3fe3960d7f703a595e6b5` |
| `src/enrollment.py` | 832 | 33,809 | `367faa9125147912664b97a364b0f61d02106ca12bc6b715bdcb7596d613f7a4` |
| `src/enrollment_bridge.py` | 357 | 14,744 | `d74774811c6df802e715f1974c81cae3eea7fc67ce53af2fc9e656a87a1985e2` |
| `src/employee.py` | 152 | — | `7b29acf1633788718dc3c724cda5680ce040bdbcef4bc5b9428d0db7b978fd75` |
| `src/integration_demo.py` (modified, working tree) | 1,666 | 68,069 | `db9f9b32efc432a6c88827236d450bf6e9e33a7ce63da73a83363778c8365c04` |
| `src/face_embedding.py` | 430 | — | `929870b7186b61b8cbbdb10d6661fa4f68c1ba79156a026cc0505967f1be5168` |
| `src/config.py` | 1,599 | — | `5b45c826acb19bcc52cd2d915ee5214dec9b5a42d86b829c4793488023b6fe93` |
| `src/employee_repository.py` | 218 | — | `17d138689986154467b7a6d9d0ee4c94519231b84b1da4721d5816c5c0348a8a` |
| `src/api_service.py` | 581 | — | `2377ec3c47559200757974208eca6df40bc6ca8594777e27baaa6bbc5abea37f` |
| `src/attendance.py` | 1,254 | — | `8b66c8b8abb0bd128b18223a6f76f97720d304eb5319e1048c888a3a0851b2e2` |
| `tools/delete_enrollment.py` | — | — | `211c7faea651a12f509c261603e49b1f8eedf1ffa304ec4b66a75adc908f8ef1` |
| `tools/enroll_employee.py` | — | — | `3e2544d581b79c618abfe1954f8009d6aab2fa0ecb3d709630470e2c031d33ab` |

Documents read for reconciliation only (not modified): `docs/PHASE7_1_CV_BASELINE_REPORT.md` §7, §10; `docs/PHASE7_ADVANCED_LIVENESS_OPTIMIZATION_PLAN.md` lines 76, 107, 256; `docs/PHASE7_4_7_FRAME_PERIOD_RECOGNITION_COST_MEASUREMENT_REPORT.md` lines 144, 176, 289–304, 328–340.

`src/quality.py`, `src/unknown_face_handler.py`, `src/db_employee_repository.py` and `src/api.py` were reviewed only for call-site relevance; their storage behaviour is not part of the recognition path.

---

## 4. Recognition call graph

The production recognition path begins at the live loop in `src/integration_demo.py` and never reaches a database.

```
[1] integration_demo.run_live  (src/integration_demo.py:1128)
        recognizer.recognize(crop)
        candidate_employee_ids omitted ⇒ None

[2] FaceRecognitionService.recognize  (src/face_recognition.py:385)
    ├─ _validate_crop_shape(face_crop)                      :657   — shape/dtype only, no I/O
    ├─ self._embedder.embed(face_crop)                      (src/face_embedding.py:295)
    │     └─ model inference (SFace). Cost is the constant term of the call.
    ├─ _extract_vector(embedding)                           :700
    ├─ _vector_contract(query_vector, label="query")        :712   — isfinite + norm
    │
    ├─ (3)  requested_ids = list(self._storage.list_employee_ids())        :434
    │        └─ EmbeddingStorageService.list_employee_ids  (src/embedding_storage.py:414)
    │             ├─ settings.embeddings_dir.is_dir()                        (1 stat)
    │             ├─ sorted(embeddings_dir.iterdir())                        (1 dir enumeration, 2N names)
    │             └─ for each *.meta.json:  _read_metadata                   :659
    │                     ├─ read_text(encoding="utf-8")                     (1 open + read)
    │                     ├─ json.loads                                       (1 deserialization)
    │                     ├─ field/schema/timestamp validation
    │                     └─ _safe_record_stem(meta.employee_id)              :225  (Employee model validation + quote)
    │                  plus _record_path(stem).is_file()                      (1 stat)
    │
    ├─ (4)  per candidate: _is_eligible(employee_id)                      :552
    │        ├─ (employees_dir / safe_dir_name(id) / "employee.json").is_file()   (1 stat)
    │        ├─ manifest_path.read_text()                                  (1 open + read)
    │        ├─ json.loads                                                 (1 deserialization)
    │        ├─ format_version / employee / employee_id / is_active validation
    │        └─ _resolved_active(...)  :628   — manifest is_active or injected active_lookup
    │
    ├─ (5)  per candidate: self._storage.load(employee_id)                (src/embedding_storage.py:381)
    │        ├─ _safe_record_stem(employee_id)                            (Employee validation + quote)
    │        └─ _read_record(stem, requested_id)                          :557
    │             ├─ record_path.is_file(), metadata_path.is_file()        (2 stats)
    │             ├─ _read_metadata(metadata_path)                         :659  (1 open + read + 1 JSON parse)
    │             ├─ metadata.employee_id == requested_id, dimension checks
    │             ├─ np.load(record_path, allow_pickle=False)              (1 open of the .npz zip + member read)
    │             ├─ array.dtype.hasobject / float32 / ndim / size checks
    │             ├─ _validate_vector(requested_id, array)                 :183  (isfinite, float64 norm)
    │             └─ np.array(array, copy=True); setflags(write=False)     (second full copy)
    │
    ├─ (6)  per candidate scoring                                        :468–510
    │        ├─ _extract_vector(record)                                   :700
    │        ├─ dimension equality check (hard error on mismatch)
    │        ├─ _vector_contract(candidate_vector)                        :712  (isfinite + float64 norm)
    │        ├─ cosine_similarity(query, candidate)                       :210
    │        │     ├─ input validation (array/1-D/empty/floating/finite)  — incl. the QUERY again
    │        │     ├─ norm_a = norm(a.astype(float64)); norm_b = norm(b.astype(float64))
    │        │     ├─ dot(a.astype(float64), b.astype(float64)) / (norm_a*norm_b)
    │        │     └─ clamp to [-1, 1]
    │        └─ math.isfinite(score) guard
    │
    └─ (7)  decision                                                      :514–547
             ├─ sorted(scores, key=lambda c: (-c.score, c.employee_id))    O(N log N)
             ├─ NO_CANDIDATES if empty
             ├─ UNKNOWN if best < config.min_similarity
             ├─ AMBIGUOUS if min_margin set and margin < min_margin
             └─ MATCHED(best.employee_id)
```

Call-site inventory for `FaceRecognitionService.recognize`:

| Caller | File:line | `candidate_employee_ids` | Purpose |
|---|---|---|---|
| `run_live` | `src/integration_demo.py:1128` | omitted (all enrolled) | the production live loop |
| `run_smoke` | `src/integration_demo.py:678` | omitted | smoke pipeline with stub embedder + temp root |
| `tools/benchmark_cv_pipeline.py` | `:560`, `:716` | omitted | the P7.1 benchmark |
| tests | `tests/test_face_recognition.py`, `tests/test_enrollment_bridge.py` | mixed | unit/contract tests |

`SOURCE-VERIFIED`: no production path supplies an explicit candidate subset, so every live recognition call enumerates **all** discoverable records. The database (`src/db_employee_repository.py`, `src/api_service.py`) is never consulted by this path.

---

## 5. Embedding storage architecture

### 5.1 On-disk layout (`src/embedding_storage.py`, module docstring; `_record_path` :448, `_metadata_path` :451)

```
<AppSettings.embeddings_dir>/
    <percent-encoded employee id>.npz         # NumPy .npz (zip), one member: "embedding"
    <percent-encoded employee id>.meta.json   # JSON sidecar, format_version: 1
```

- **Cardinality:** exactly one record per employee (one `.npz` + one `.meta.json`). No multi-sample embeddings are stored; `enrollment_bridge.py` collapses N faces into one cosine centroid (`src/enrollment_bridge.py:318–330`) before `storage.save`.
- **Stem encoding:** `_safe_record_stem` (:225) rejects `/`, `\`, `.`, `..`, validates the ID through the `Employee` model, then `quote()` with `.`→`%2E`. `src/enrollment.py::safe_dir_name` (:823) is the identical scheme for manifest directories, so manifest and record directories agree byte-exactly.
- **Payload:** `float32`, shape `(128,)` in the current model (`SFACE_INPUT_SIZE = (112, 112)`, `embedded_dimension = 128`). On-disk array is 512 B.

### 5.2 Sidecar schema (`_read_metadata` :659; written in `_persist` :500–508)

`format_version` (int, must equal 1), `employee_id` (str), `dimension` (int), `dtype` (`"float32"`), `stored_at` (timezone-aware ISO-8601). Every field is re-validated on load; a schema-version mismatch raises `EmbeddingRecordFormatError`, other violations raise `CorruptEmbeddingRecordError`.

### 5.3 Read behaviour

| Operation | File opens | JSON parses | `np.load` | Stats | Notes |
|---|---:|---:|---:|---:|---|
| `list_employee_ids()` (:414) | N | N | 0 | 2N + N + 1 | enumerates **all** directory entries (2N); parses every sidecar; skips corrupt ones |
| `load(id)` (:381 → `_read_record` :557) | 2 (sidecar + npz) | 1 | 1 | 2 | full re-validation of vector values on every call |
| `exists(id)` (:402) | 0 | 0 | 0 | 2 | stat-only completeness probe |
| `save(id, vec, replace=False)` (:319) | 2 staging + 2 publish links | 1 write | 1 write | 2+ | refuses overwrite unless `replace=True` |

`SOURCE-VERIFIED`: **no bulk-read facility exists.** There is no `load_all`, `iter_records`, `index`, `pickle`, SQLite table or memory-map path anywhere in `src/embedding_storage.py`. `load()` is strictly one employee per call, and the vector is copied twice on the way out (`np.load` materialises it, then `np.array(array, copy=True)` at :652).

### 5.4 Write and failure behaviour (`_persist` :458)

Staging (`<stem>.rec-<uuid>.tmp`, `<stem>.meta-<uuid>.tmp`) → `flush` + `os.fsync` → publish **array first** (`os.link`, or `os.replace` when `replace=True`) → publish **sidecar last**. The sidecar is the "record exists" marker. Rollback removes only paths created by the current attempt (`_rollback_attempt` :739). Consequence, `SOURCE-VERIFIED`:

- a crash between the two publishes leaves an `.npz` without a sidecar → invisible to `list_employee_ids()`, and `load()` on that ID raises `CorruptEmbeddingRecordError` ("has a metadata sidecar but no array file" / "no metadata sidecar");
- a hard-link publish fails loudly with `FileExistsError` under a concurrent writer (TOCTOU-safe no-overwrite);
- no partial record can ever be declared a record.

---

## 6. Per-candidate storage operation analysis

For **one** recognition call with N discoverable, enrollment-eligible, active candidates and no explicit candidate subset. Every count below is `SOURCE-VERIFIED` from the call graph in §4; nothing was executed.

### 6.1 One candidate, complete breakdown

| # | Operation | Syscall / work | Source |
|---|---|---|---|
| 1 | Directory `is_dir()` | 1 stat | `embedding_storage.py:423` |
| 2 | `iterdir()` + `sorted()` | 1 opendir + readdir, 2N names sorted | `:425` |
| 3 | Per directory entry `is_file()` | 1 stat × 2N entries | `:427–431` |
| 4 | Sidecar read (discovery) | 1 open + read + 1 `json.loads` | `:433` |
| 5 | `_safe_record_stem(meta.employee_id)` | `Employee` construction + `quote` | `:434`, `:225` |
| 6 | `.npz` completeness stat | 1 stat | `:435` |
| 7 | Manifest `is_file()` | 1 stat | `face_recognition.py:566` |
| 8 | Manifest read (eligibility) | 1 open + read + 1 `json.loads` + field validation | `:583` |
| 9 | `_safe_record_stem` (load) | `Employee` construction + `quote` | `embedding_storage.py:394` |
| 10 | Record completeness stats | 2 stats (npz, sidecar) | `:561–562` |
| 11 | Sidecar read (load) | 1 open + read + 1 `json.loads` | `:571` |
| 12 | `np.load(.npz)` | 1 open of the zip + member read (inflate/decode) | `:601` |
| 13 | Object/dtype/ndim/size checks | pure Python + NumPy metadata | `:616–646` |
| 14 | `_validate_vector` | `isfinite().all()` over 128; `astype(float64)`; `norm` | `:183` |
| 15 | `np.array(array, copy=True)` | second 512 B copy + `setflags(write=False)` | `:652–653` |
| 16 | `_vector_contract` | `isfinite().all()`; `astype(float64)`; `norm` | `face_recognition.py:712` |
| 17 | `cosine_similarity` | 2× `isfinite` (query + candidate re-validated), 2× `astype(float64)`, 2 norms, 1 dot, clamp | `:210–273` |
| 18 | `CandidateScore` append | dataclass allocation | `:512` |

### 6.2 Per-candidate totals

| Resource | Count per candidate | Evidence |
|---|---:|---|
| File opens (real reads) | **4** — discovery sidecar, manifest, `.npz`, load sidecar | `SOURCE-VERIFIED` |
| JSON deserializations | **3** — discovery sidecar, manifest, load sidecar | `SOURCE-VERIFIED` |
| NumPy archive opens / member reads | **1** | `SOURCE-VERIFIED` |
| `stat` syscalls | **6** — 2 dir-entry, 2 listing-completeness+manifest, 2 load-completeness | `SOURCE-VERIFIED` |
| `Employee` model constructions | **2** (listing stem, load stem) | `SOURCE-VERIFIED` |
| `isfinite` scans over the vector | **4** — `_validate_vector`, `_vector_contract`, cosine(a), cosine(b) | `SOURCE-VERIFIED` |
| `float64` casts of 128 floats | **4** — `_validate_vector`, `_vector_contract`, cosine norm_a, cosine norm_b | `SOURCE-VERIFIED` |
| Cosine dot products | **1** | `SOURCE-VERIFIED` |
| Bytes read (payload) | ≈ 0.7 KB `.npz` + ≈ 0.2 KB sidecar ×2 + manifest ≈ 0.4–1.0 KB | `DERIVED` from the 512 B array + zip/sidecar/manifest structure |
| Bytes written | 0 | `SOURCE-VERIFIED` |

`SOURCE-VERIFIED`: the **same sidecar file is opened and JSON-parsed twice** inside a single recognition call — once by `list_employee_ids()` to discover the ID, once by `load()` to validate the record. No value is carried between the two.

`SOURCE-VERIFIED`: the **query vector is re-validated and re-normalised once per candidate** (`cosine_similarity` does not accept a pre-normalised query; `_vector_contract` at `:467` is the only place it is checked once).

---

## 7. N=1, N=10, N=100 source-derived cost structure

Counts assume N complete, eligible, active records — i.e. an `employee.json` exists for every recorded ID. If manifests are missing and `require_enrollment=True` (the default, `src/config.py:321`), those candidates cost 1 stat and no read; the counts below are therefore an **upper bound** for any state where eligibility already passed.

| Per call | N=1 | N=10 | N=100 |
|---|---:|---:|---:|
| File opens | 4 | 40 | 400 |
| JSON deserializations | 3 | 30 | 300 |
| `.npz` archive opens | 1 | 10 | 100 |
| `stat` syscalls | ≈ 8 | ≈ 62 | ≈ 602 |
| `Employee` constructions | 3 | 21 | 201 |
| Query re-normalisations | 1 | 10 | 100 |
| Cosine dot products | 1 | 10 | 100 |
| Sorting key evaluations | 1 | 10 | ≈ 664 comparisons |
| Constant term | 1 embedding inference + 1 dir enumeration | idem | idem |

Derived marginal structure: cost(N) ≈ **C_embed + a·log₂N·(negligible) + b·(4 opens + 3 JSON + 1 npz + 6 stats) · N**. The measure is *linear in N with a per-candidate constant dominated by syscall-count and JSON/zip decode*, not by arithmetic.

### 7.1 Growth relative to the historical measurements

| N | Opens | `HISTORICAL` `recognize()` p50 (P7.1) | Derived per-candidate cost | `HISTORICAL` `list_employee_ids()` (P7.1) | Source-derived listing share |
|---|---:|---:|---:|---:|---:|
| 1 | 4 | 42.59 ms | — (dominated by the ≈41 ms embedding) | 0.77–2.31 ms | 2–5 % |
| 10 | 40 | 69.23 ms | ≈ (69.23 − 42.59)/9 ≈ 2.96 ms | 7.35–16.36 ms | 11–24 % |
| 100 | 400 | 363.57 ms | ≈ (363.57 − 42.59)/99 ≈ 3.24 ms | 81.47–80.67 ms | 22 % |

Consistency check (`DERIVED`): the listing costs exactly one sidecar open per candidate. P7.1 measured `list_employee_ids()` at ≈81 ms for N=100 and ≈7.4–16.4 ms for N=10, i.e. ≈0.81 ms per sidecar open at scale against ≈0.74–1.6 ms at N=10 — the same order, and the N=100 figure matches the per-candidate constant above (3.24 ms / 4 opens ≈ 0.81 ms per open). The **listing alone reproduces the marginal constant**, which is direct evidence that per-open latency, not payload size, sets the slope.

### 7.2 Where the per-candidate 3.24 ms actually goes (`DERIVED`)

| Component | Historical basis | Share of 3.24 ms |
|---|---|---|
| 4 file opens + 1 zip decode + 3 JSON parses + 6 stats | P7.1 marginal cost; P7.4.7 proxy per-read 0.986 ms | ≈ 95 % |
| Vector validation/normalisation (4 casts, 4 isfinite, 3 norms) | P7.4.7 scoring p50 5.858 ms / 100 = 0.0586 ms | ≈ 1.8 % |
| Cosine dot product | P7.4.7, included above | < 0.1 % |
| `Employee` construction, dataclass, list/sort overhead | not isolated | remainder |

Note the correction this forces on the earlier "cosine is 0.1 %" statement: that figure (P7.1 §10) measured a **raw matrix–vector cosine** (0.003–0.007 ms). The production `cosine_similarity` costs **≈10× that** because it validates and normalises both vectors on every call. As a fraction of the total loop it is still ≈2 %, so the earlier qualitative conclusion ("scoring is not the bottleneck") survives — but the correct per-candidate scoring cost is ≈0.06 ms, not ≈0.005 ms.

---

## 8. Existing cache/optimization inventory

This is an exhaustively checked inventory of `src/face_recognition.py`, `src/embedding_storage.py`, `src/enrollment.py`, `src/integration_demo.py` and every call site.

| Candidate mechanism | Implemented? | Location | How it works | Used by production recognition? | Limitations / risks |
|---|---|---|---|---|---|
| In-memory embedding cache | **No** | — | — | — | — |
| Persistent cache (SQLite/index file) | **No** | — | — | — | — |
| Bulk embedding load (`load_all`) | **No** | — | `load()` is strictly per-ID | — | — |
| Vectorized/batched scoring | **No** | — | `cosine_similarity` is scalar, called once per candidate | — | Matrix–vector cosine exists only in the P7.1/P7.4.7 harnesses, never in `src/` |
| Lazy loading | **Partial by construction, no memoization** | `EmbeddingStorageService.__init__` :278 | constructor performs zero filesystem work; every `load()` re-reads | yes (it is the only path) | "lazy" here means "does no caching at all" |
| Preloaded recognition index | **No** | — | — | — | — |
| Cache invalidation | **N/A** | — | there is no cache to invalidate | — | — |
| Reload-on-change (watcher/`mtime` check) | **No** | — | — | — | — |
| Startup preload | **No** | — | `FaceDetector.load()`/`FaceEmbedder.load()` preload *models* only; no record is read at startup | — | — |
| Service-instance caching | yes, unrelated | `src/api.py:727–801` | caches constructed API service objects per app | not the recognition path | does not memoize any embedding |

`SOURCE-VERIFIED`: `run_live` constructs `EmbeddingStorageService` once (`src/integration_demo.py:1035`) and `FaceRecognitionService` once, but since neither caches anything, per-call cost is independent of how long the instances live. Constructing them once per frame would cost the same (their constructors do no I/O).

Also `SOURCE-VERIFIED`: `docs/PHASE7_ADVANCED_LIVENESS_OPTIMIZATION_PLAN.md:107` and `docs/PHASE7_1_CV_BASELINE_REPORT.md:286` already describe this design ("O(N) file reads + full re-validation per recognition call, no cache, no invalidation strategy"). This checkpoint **confirms those statements line-by-line and adds the exact operation counts and the double-parse detail**; it does not contradict them.

---

## 9. Employee lifecycle and invalidation requirements

Two independent stores describe an employee. Their divergence is the central lifecycle fact for any future cache.

| Store | Written by | Read by | Contains |
|---|---|---|---|
| `<employees_dir>/<stem>/employee.json` (manifest) | `EnrollmentService._persist` (`src/enrollment.py:668–699`), and the smoke fixture `_write_smoke_manifest` (`src/integration_demo.py:1633`) | `FaceRecognitionService._is_eligible` :552 | `format_version`, `employee{employee_id, full_name, is_active, created_at}`, `sample_count`, `samples[]` |
| `<employees_dir>`-independent DB table `employee` | `src/employee_repository.py` (`_INSERT`, `_UPDATE_NAME_SQL`, `_DEACTIVATE_SQL` :100) via `src/api_service.py` | `src/api.py` routes, `api_service` check-out authority | `employee_id`, `full_name`, `is_active`, `created_at` |
| `<embeddings_dir>/<stem>.{npz,meta.json}` | `EmbeddingStorageService.save` via `enrollment_bridge.embed_published_samples` (`src/enrollment_bridge.py:335`) | `list_employee_ids()` + `load()` | the 128-D centroid + validated sidecar |

| Lifecycle event | Path | Effect on the embedding record | Effect on recognition eligibility |
|---|---|---|---|
| Enrollment / creation | `tools/enroll_employee.py` → `EnrollmentService.enroll` → `embed_published_samples` (separate process) | one new record pair, `replace=False` | candidate appears (manifest + record both present) |
| Re-enrollment / embedding replacement | **no supported path** — `_reject_existing_enrollment` (`src/enrollment.py:619`) refuses if the manifest **or** the samples dir exists; `save()` refuses without `replace=True`, and **no production caller passes `replace=True`** (the flag appears only in `save`'s own docstring) | unchanged | unchanged |
| Full-name update | `employee_repository.update_full_name` (`src/api_service.py:288`-adjacent) → DB only | unchanged | unchanged; manifest keeps the old name (recognition never reads it) |
| Deactivation | `employee_repository.deactivate` (`_DEACTIVATE_SQL`) → DB only | unchanged | **unchanged** — see F-P748-01 |
| Deletion | `tools/delete_enrollment.py` (separate process): `.npz` → `.meta.json` → manifest → `employees_dir/<stem>` → `face_samples/<stem>` (reverse of publish order) | record removed | candidate disappears |
| Embedding save failure | `_persist` staging + `os.link` + rollback of this attempt only | nothing published | unchanged |
| Interrupted write | array published, sidecar missing | invisible to `list_employee_ids()`, `CorruptEmbeddingRecordError` on direct `load()` | candidate absent, never half-valid |

`SOURCE-VERIFIED` invalidation requirements for any future cache:

1. **Every mutation happens in another process.** Enrollment and deletion are CLI tools; the DB-backed API writes a store recognition never reads. There is **no in-process notification, event, version counter or generation number** to hook. A cache therefore cannot be invalidated by an in-process call — it must validate against filesystem identity.
2. **The available identity signals are** `employee.json` (existence + `mtime_ns` + `size`), `<stem>.npz` (`mtime_ns` + `size`), `<stem>.meta.json` (`mtime_ns` + `size` + the `stored_at` field the writer stamps at save time, `src/embedding_storage.py:497`). `stored_at` is the only content-level freshness marker; it is written once per save and is not monotonic across `replace=True`.
3. **`is_active` must be re-read from the manifest, not cached.** Deactivation does not touch the manifest today (F-P748-01), so caching the manifest's `is_active` would freeze whatever was true when the process started — but that is exactly what the current code already does *within* one call. A cache would extend the freezing window from one call to a process lifetime. (If deactivation were later wired to the manifest, the mtime of `employee.json` changes and rule 2 covers it.)
4. **A directory-level signature is required, not just per-ID checks.** A cache keyed by ID cannot notice a *newly added* employee; the ID set itself must be re-derived or its containing directory's `mtime` checked.
5. **Fail-closed semantics must survive.** Today one corrupt record aborts the whole call with a typed error (F-P748-02). A cache that "skips bad entries" would silently change verdicts (`MATCHED` instead of an exception), which is a correctness regression, not an optimization.

Employee **metadata** updates (name, `created_at`) demonstrably do **not** require embedding invalidation: `_is_eligible` reads only `format_version`, `employee.employee_id` and `employee.is_active` (`src/face_recognition.py:592–625`); `full_name` is never read by recognition. Name changes therefore cannot affect a recognition decision, and invalidating embeddings on them would be unnecessary work.

---

## 10. Storage and serialization bottleneck assessment

`SOURCE-VERIFIED` + `DERIVED`:

| Property | Assessment |
|---|---|
| Is recognition I/O-bound? | **Yes**, by count of syscalls, not bytes. 4 opens + 6 stats per candidate against 512 B of data. |
| Is it bandwidth-bound? | **No.** Total payload at N=100 is ≈ 0.1 MB. `DERIVED`: at 3.24 ms/candidate the machine is spending ≈ 3.2 ms to move ≈ 1 KB. |
| What dominates the per-open cost? | `HYPOTHESIS` (consistent with P7.1's note "storage numbers include Windows `fsync`/`FlushFileBuffers` cost" and P7.4.7's 0.986 ms per synthetic read): open/close handle cost + Python-level `Path.read_text` + JSON object construction + zip central-directory parsing on NTFS with a Defender-filtered filesystem. Not the data volume. |
| Serialization cost | 3 JSON parses per candidate for ≈1.2 KB of text; one zip member decode for 512 B. `HYPOTHESIS`: the JSON path is the more expensive half because each parse builds ~6 Python objects per file and is done twice for the same sidecar. |
| Validation cost | 4 `isfinite` scans and 4 `float64` casts of the same 128 floats per candidate, plus 2 `Employee` constructions. ≈0.06 ms/candidate (`HISTORICAL`, P7.4.7), i.e. ≈2 %. Removing all of it would not change the scaling shape. |
| Does the design scale? | `HISTORICAL` + `DERIVED`: 363.6 ms per call at N=100 (P7.1), of which ≈322 ms is storage; at N=300 the derived per-call cost is ≈1 s before detection (P7.1 §10). The linear term is structural: one file pair per employee, opened per call. |
| Any already-implemented batching? | **None.** The only batch-ish operation, `list_employee_ids()`, is itself N opens — it batch-reads *metadata only*, and that metadata is then re-read by `load()`. |

The precise causal chain, `SOURCE-VERIFIED`:

```
per-frame recognition
  → list_employee_ids()          N sidecar opens + N JSON parses + 3N stats     [discovery]
  → _is_eligible() per candidate N manifest opens + N JSON parses + N stats     [eligibility]
  → load() per candidate         N npz opens + N sidecar opens + N JSON parses  [record]
                                 + 2N stats + 2 full vector copies
  → cosine_similarity per candidate  1 dot + redundant query renormalisation    [scoring]
= 4N opens, 3N JSON parses, ~6N stats, N dots
```

---

## 11. Optimization opportunities and ranked qualitative assessment

No implementation is proposed here and **no performance gain is claimed**; all impact statements are structural (which operations disappear), not measured. Ranking is by structural leverage first, then by risk.

| Rank | Opportunity | Structural effect | Implementation complexity | Correctness risk | Consistency risk | Memory cost | Empirical validation needed |
|---|---|---|---|---|---|---|---|
| **O1** | **Per-call snapshot of validated records** — one pass over `embeddings_dir` producing `[(id, StoredEmbedding, manifest_active)]`, then score from memory | Removes 3 of 4 opens and 2 of 3 JSON parses per candidate; `load()`'s double copy collapses to one; no cross-call staleness at all | Medium | **Low** (identical data, same validation, same call boundary, same fail-closed errors) | **None** (fresh every call) | 128×4 B × N + object overhead ≈ 512 B + ~300 B per record (`DERIVED`: ≈80 KB at N=100) | Yes — must confirm the one-pass code path yields byte-identical decisions and identical exception classes |
| **O2** | **Bulk read API in `EmbeddingStorageService`** (`iter_validated()` returning records + eligibility inputs in one directory enumeration) | Same as O1 but as a reusable storage API; also removes the listing/load double parse permanently | Medium | Low–medium (new public API surface in a module whose contract is "one record per ID") | None per call | Same as O1 if it returns a full snapshot | Yes — API contract tests only; no timing claim |
| **O3** | **Eliminate redundant per-candidate scoring work** — normalise the query once, reuse a pre-normalised candidate | Removes 2 of 4 casts and 2 of 4 `isfinite` scans per candidate; ≈1 % of current call at N=100, but becomes ≈9 % … ≈40 % of a *post-O1* loop, where math dominates | Low | **Medium** — `cosine_similarity` is a documented public function whose validation is part of its contract; a private fast path duplicates the numerical policy and can silently diverge (clamp, zero-norm rejection) | None | negligible | Yes — bit-identical score comparison over a fixed vector set |
| **O4** | **Batch/matrix scoring** (stack candidates into `(N,128)`, one matmul) | Replaces N dots with 1; removes Python loop overhead | Low | Medium (ranking must remain `(-score, employee_id)`; float32→float64 promotion must match scalar semantics) | None | `N×128×8 B` temporary ≈100 KB at N=100 | Yes — identical ranking over fixed inputs |
| **O5** | **Cross-call embedding cache with filesystem-identity validation** | Removes essentially all record I/O across frames | High | **High** — a stale cache can serve a replaced/deleted vector, and can recognise a deactivated employee unless `is_active` is re-derived; must reproduce today's fail-closed exception behaviour exactly | **High** — every mutation is in another process (§9); no event exists to hook | Bounded by enrollment; needs an explicit cap, LRU or per-run scoping | **Yes, mandatorily** — invalidation tests (delete + re-enroll + manifest rewrite while running) before any timing claim |
| **O6** | **Startup preload** | Moves the N-record cost to process start | Low | Medium (same staleness class as O5, plus "enrollment added while running is invisible") | Medium | Same as O5 | Yes |
| **O7** | **Persistent index (SQLite/`.npy` matrix)** | Removes JSON/zip deserialization entirely | High | Medium–high (new serialized format, migration, corruption handling; would need its own fail-closed contract) | Medium | small | Yes |
| **O8** | **Directory-listing cache (ID set only)** | Removes the `iterdir` + 2N entry stats | Low | Low | Low (`mtime` of `embeddings_dir`) | trivial | Yes |

Dependencies: O1 subsumes O8; O3 and O4 only become material once O1/O2 remove the I/O term; O5/O6/O7 are the only options that help *across* frames, and they are also the only ones with real consistency risk.

`HYPOTHESIS` (explicitly not measured): with O1 alone the per-call cost would become embedding + O(N) scoring; at N=100 that is ≈41 + ≈6 ms plus one directory scan, i.e. the storage term would stop dominating. **This is arithmetic on historical per-stage numbers and is not a measured prediction.** O1 is also the only option that requires no invalidation strategy at all, which is why it ranks first despite a smaller absolute ceiling than O5.

---

## 12. Correctness and security risks

New findings from this review. Severity is assigned relative to the recognition path's decision authority; none is a measured behaviour — each is a `SOURCE-VERIFIED` structural property.

| ID | Severity | Finding | Evidence | Status |
|---|---|---|---|---|
| **F-P748-01** | **High** | **Deactivation does not reach the recognition path.** `employee_repository.deactivate` writes only the DB row (`_DEACTIVATE_SQL`, `src/employee_repository.py:100`); the manifest's `is_active` is written exactly once, at enrollment (`src/enrollment.py:677`), and no code path rewrites it (grep for `MANIFEST_FILENAME` writes yields only `enrollment._persist` and the smoke fixture). `_is_eligible` trusts the manifest unless `active_lookup` is injected, and `run_live` constructs `FaceRecognitionService` **without** `active_lookup` (`src/integration_demo.py:1033–1037`). `run_live`'s non-durable `AttendanceEngine()` is also constructed without `active_lookup`, so `AttendanceEngine._refuse_inactive` (`src/attendance.py:880`) returns `None` (no gate). Net: an employee deactivated through the API/database remains an eligible recognition candidate and, subject to temporal verification and liveness, can still produce attendance evidence in the live loop. | `SOURCE-VERIFIED` (dependency); decision behaviour `NOT MEASURED` | **OPEN** |
| **F-P748-02** | Medium | **One corrupt record denies recognition to every employee.** `load()` errors propagate out of `recognize()` (`CorruptEmbeddingRecordError` / `EmbeddingRecordFormatError` are re-raised typed, never skipped). A single tampered/truncated `.npz` in `embeddings_dir` makes every recognition call fail for the whole site, while `list_employee_ids()` would have silently skipped its sidecar — the listing and the load disagree about failure posture. Fail-closed is documented and intentional for correctness; the availability consequence is not documented. | `SOURCE-VERIFIED` | **OPEN** |
| **F-P748-03** | Low–medium | **Redundant discovery work.** The same `.meta.json` is opened and JSON-parsed twice per candidate per call; `list_employee_ids()` resolves and parses every sidecar before any scoring happens (≈22 % of the N=100 call, P7.1). The listing is pure overhead: the ID is not needed as a separate object — it is inside the sidecar just parsed. | `SOURCE-VERIFIED` | **OPEN** |
| **F-P748-04** | Low | **Scoring re-validates the query per candidate.** `cosine_similarity` re-checks finiteness and recomputes the float64 norm of the query on every call, and the candidate is normalised twice (`_vector_contract` + `cosine_similarity`). Measured (P7.4.7) at ≈0.06 ms/candidate — ≈10× a raw dot product. Harmless at today's I/O share; becomes the dominant term if I/O is ever removed. | `SOURCE-VERIFIED` + `HISTORICAL` | **OPEN** |
| **F-P748-05** | Low | **`list_employee_ids()` is O(N) opens, not a listing.** Its name suggests a cheap enumeration; it parses and schema-validates every sidecar. Any future caller treating it as a cheap poll (e.g. a cache refresh check, a UI status line) inherits ≈81 ms at N=100. | `SOURCE-VERIFIED` | **OPEN** |
| **F-P748-06** | Info | **No supported embedding-replacement path exists.** `replace=True` appears only in `save`'s docstring; re-enrollment is refused by `_reject_existing_enrollment`; the only update route is delete-via-CLI then re-enroll. A cache designer cannot rely on "replace in place" happening, but must still handle it (the storage API permits it). | `SOURCE-VERIFIED` | **INFORMATIONAL** |
| **F-P748-07** | Info | **The "production recognition path" is the demo loop.** `FaceRecognitionService` is constructed only in `integration_demo` (live + smoke) and the benchmark harness; the API service layer never recognises. "Production" here means the live demo, which is what P7.1/P7.4.7 measured against. | `SOURCE-VERIFIED` | **INFORMATIONAL** |

Security posture of the storage path itself: employee IDs are traversal-screened twice (`_safe_record_stem`, `safe_dir_name`) with `Employee`-model validation and percent-encoding; `np.load(..., allow_pickle=False)` plus an explicit `dtype.hasobject` check closes the pickle surface; identity association is re-verified (`metadata.employee_id != requested_id` → typed error); stored vectors are write-protected copies. `SOURCE-VERIFIED`: no path in the reviewed code reads a file whose path is derived from untrusted input without those checks. No credential, session or biometric raw image is read by this path (`.npz` holds an embedding, not a face).

---

## 13. Comparison with P7.4.7 proxy measurements

P7.4.7's recognition scaling table (quoted, `HISTORICAL`):

| Candidates (N) | Math p50 | I/O p50 | Full proxy loop p50 |
|---|---:|---:|---:|
| 1 | 0.026 ms | 1.26 ms | 0.83 ms |
| 10 | 0.544 ms | 10.48 ms | 11.88 ms |
| 100 | 5.858 ms | 98.58 ms | 109.38 ms |

| Aspect | P7.4.7 proxy | Production (this review) | Reconciliation |
|---|---|---|---|
| Reads per candidate | **1** (one synthetic `.npz`, 512 B) | **4** (discovery sidecar, manifest, `.npz`, load sidecar) | Proxy understates the read count **4×** (`SOURCE-VERIFIED` vs `SOURCE-VERIFIED` in the harness) |
| Deserializations per candidate | 1 (`np.load`) | 3 JSON + 1 zip | Proxy understates parse count |
| Validation per candidate | none beyond `cosine_similarity`'s own | 4 `isfinite` scans, 4 casts, 2 `Employee` constructions, 3 stat pairs | Proxy understates |
| Math per candidate | **real** `cosine_similarity` | same function | **Exact match** — this is the one part the proxy measured truthfully |
| Per-read cost | 98.58 ms / 100 = **0.986 ms** | unknown, not measured here | `HISTORICAL` P7.1 gives ≈0.81 ms per open-equivalent (3.24 ms / 4) |
| Derived production I/O at N=100 | — | 0.986 × 4 ≈ **3.94 ms/candidate → ≈394 ms** | P7.1 measured ≈322 ms (363.6 − 41 embedding). Ratio 1.22 — within P7.1's documented run-to-run spread (up to ~30 % on p95 storage numbers) and **not refuted**. `DERIVED`, one consistent explanation |
| Derived production total at N=100 | — | ≈394 ms storage + ≈41 ms embedding + ≈6 ms math ≈ **441 ms** | P7.1 measured **363.6 ms**. The derived figure overshoots by ≈21 %, which is the same overshoot as the per-read comparison; the two independent bases (P7.4.7 proxy reads × 4, P7.1 direct measurement) therefore agree within measurement spread. `DERIVED` |
| Conclusion | "recognition is I/O-bound; the proxy understates production" (P7.4.7 §, lines 289–304) | **Confirmed.** The scaling shape is identical; only the constant differs, and by exactly the open-count ratio. | P7.4.7's caution was correct and can now be replaced by a source-derived factor: **approximately 4× the proxy's I/O term**, or ≈3.3× its total loop figure. |

`SOURCE-VERIFIED` nuance the proxy could not show: at P7.4.7's N=1 the proxy's full loop (0.83 ms) is **smaller** than its own I/O component (1.26 ms), which is a warm-up artefact of the harness ordering. The production N=1 call is dominated by the ≈41 ms embedding, not by storage — so no conclusion about N=1 should be drawn from the proxy's `0.83 ms`.

---

## 14. What is confirmed versus not measured

### 14.1 Confirmed in this checkpoint

1. The recognition path is `run_live → recognize → list_employee_ids → _is_eligible → load → scoring → decision`, with no database, no cache and no batching. `SOURCE-VERIFIED`
2. Per-candidate cost is **4 file opens, 3 JSON parses, 1 zip decode, ≈6 stats, 2 `Employee` constructions, 4 vector scans/casts, 1 dot**. `SOURCE-VERIFIED`
3. Cost is linear in N with a per-candidate constant set by syscall count, and the listing term (`list_employee_ids`) independently reproduces that constant (81 ms / 100 ≈ 0.81 ms). `DERIVED` from `SOURCE-VERIFIED` counts + `HISTORICAL` P7.1 numbers.
4. The same sidecar is parsed twice per candidate per call; the query is re-normalised once per candidate. `SOURCE-VERIFIED`
5. No cache, index, bulk read, preload or invalidation mechanism exists in `src/`. `SOURCE-VERIFIED`
6. Deactivation through the API/DB does not reach the manifest, and `run_live` injects no `active_lookup` into either the recognizer or the attendance engine. `SOURCE-VERIFIED` (dependency only).
7. Embeddings can be replaced only via `replace=True`, which no production caller uses; the sole mutation route is the delete CLI + re-enroll. `SOURCE-VERIFIED`
8. P7.4.7's "proxy understates production" statement is correct and its underestimate factor is the read-count ratio (≈4). `DERIVED`

### 14.2 Not measured / not established

| Item | Status |
|---|---|
| Actual latency of any path in this checkpoint | `NOT MEASURED` — no benchmark was run |
| Whether the 4×-read factor predicts production time exactly | `HYPOTHESIS` — consistent with P7.1, within spread, not tested |
| Behaviour of F-P748-01 (a deactivated employee actually matching) | `NOT MEASURED` — would require an employee, an embedding and a matching face |
| Behavioural effect of F-P748-02 (corrupt record blocking all recognition) | `NOT MEASURED` — would require writing a corrupt record |
| Cost of `_is_eligible` vs `load` separately | `NOT MEASURED` — only the composite marginal cost exists (P7.1) |
| Cold-cache vs warm-cache behaviour per operation | `NOT MEASURED` (P7.1 reports only model-load cold/warm) |
| Cost at realistic enrollment sizes for this deployment | `NOT MEASURED` — no enrollment data was read |
| Multi-process concurrency effects (recognition while an enrollment is published) | `NOT MEASURED` |
| Memory behaviour of any proposed cache | `DERIVED` estimate only (≈80 KB at N=100) |
| Filesystem-level split (Defender / NTFS / Python) of the ≈0.8–1.0 ms per open | `HYPOTHESIS` |
| Whether a matrix-scored implementation produces identical rankings | `NOT MEASURED` |

---

## 15. Open questions

1. **Is F-P748-01 intended?** Is the manifest the authoritative `is_active` source for recognition (in which case the DB deactivation path is the defect), or is the DB authoritative (in which case `run_live` must inject an `active_lookup`)? Either answer changes what a cache may hold.
2. **Which path is "production" for the purposes of Phase 7 timing?** Only the demo loop recognises; the API never does. If a deployed recognition service is planned, the call graph may change.
3. **What enrollment size should design targets assume?** Every conclusion here scales with N; the repository contains no representative figure.
4. **Is `list_employee_ids()` allowed to change semantics** (become a cheap listing instead of a validating parse), or is its validating behaviour depended upon by callers (`tools/enroll_employee.py:322`, `tools/delete_enrollment.py:370`, `enrollment_bridge.py:341`)?
5. **Is fail-closed-per-call (F-P748-02) the intended availability posture** for a site with 300 employees?
6. **Is any optimization authorised at all**, and if so, is the no-invalidation-risk option (per-call snapshot) preferable to the larger but riskier cross-call cache?
7. **Should `replace=True` get a supported operator path** (re-enrollment), which would make "embedding replacement" a real event a cache must handle?

---

## 16. Recommendations for the next checkpoint

Recommendation only — nothing is authorised by this report.

1. **Resolve F-P748-01 first.** It is the only finding here with a plausible identity/attendance consequence, and it is independent of performance work. A minimal checkpoint could establish, by source review plus a non-biometric contract test, which store is authoritative for `is_active` in the recognition path.
2. **Then a design-only checkpoint for O1 (per-call snapshot) plus O3/O4**, since it removes 3 of 4 opens per candidate without introducing any invalidation surface. Its acceptance criteria can be stated without timing: identical `RecognitionResult` and identical exception classes over a fixed synthetic vector set.
3. **Only if cross-frame caching is desired, a separate invalidation-design checkpoint** covering F-P748-06, §9's five requirements and the fail-closed preservation rule — before any implementation.
4. **Any timing claim must be measured after the change**, on the real `recognize()` with synthetic enrollment in an isolated temp root, and must not be derived from this report's arithmetic.
5. Suggested identifiers for a future work item, for continuity: `P7.4.9 — Recognition Eligibility Authority Review` (F-P748-01) and `P7.4.10 — Recognition Snapshot Design` (O1/O3/O4).

---

## 17. Deviations

| Deviation | Reason | Effect on conclusions |
|---|---|---|
| `grep`/`sed` were used through the shell in addition to the structured search/read tools | to extract exact line numbers and the `_DEACTIVATE_SQL` definition | none — read-only |
| The report is longer than the 19-section minimum | the operation-accounting tables required per-candidate detail | none |
| Prior reports were read for reconciliation (P7.1 §7/§10, P7.4.7 §, Phase 7 plan §O1) | required by §13 and §8's "already established?" question | none — they are `HISTORICAL` sources, quoted as such |
| No test, no import of any module, no Python execution at all | read-only checkpoint | conclusions are structural, not behavioural; stated throughout |
| P7.4.7 harness artefacts under `%TEMP%\freebuff_p747\` were **not** touched, read or modified | restriction §7 | none |

No stop condition occurred. No unexpected baseline change occurred. Nothing was repaired.

---

## 18. Verification and integrity checks

Executed after writing this report.

| Check | Command | Result |
|---|---|---|
| Source hashes unchanged | `sha256sum` on all §3 files | identical to the preflight values |
| No source/test/config change | `git status --porcelain=v1` | exactly the pre-existing 8 ` M` + 9 `??` entries, plus this one new file |
| No staged changes | `git diff --cached --name-only` | empty |
| Only the authorized file created | `git status` + path existence test | `docs/PHASE7_4_8_RECOGNITION_STORAGE_PATH_COST_REVIEW.md` is the sole new entry |
| Whitespace hygiene of tracked changes | `git diff --check` | clean, exit 0, no file modified (it covers tracked changes only; this new report is untracked) |
| Conflict markers / trailing whitespace in this report | `grep -c '^<<<<<<<\|^=======$\|^>>>>>>>'` and `grep -c ' $'` on the new file | `0` and `0` |
| Historical reports untouched | `ls -la` sizes | 36,907 / 52,435 / 44,072 B unchanged |
| Tests | — | **NOT RUN** (read-only) |
| Benchmarks | — | **NOT RUN** |
| Camera / biometric / DB access | — | **NONE** |
| Git writes | — | **NONE** (no stage, commit, checkout, stash, clean, fetch) |

Section count (`grep -c '^## '`): 19, matching the required list. This report: 549 lines, ≈51 KB (its own SHA-256 is reported in the delivery summary rather than embedded here, because writing it into the file would change it).

---

## 19. Final disposition

**`COMPLETE WITH FINDINGS`**

The review achieved its objective on source evidence alone: the recognition storage path is fully traced, its per-candidate operation counts are established exactly, the N=1/10/100 cost structure is derived from those counts, no cache or optimization exists anywhere in the path, the invalidation requirements are documented against the actual (cross-process) mutation routes, and P7.4.7's proxy is reconciled to production within measurement spread with its understatement factor identified as the 4× read count.

Findings raised: **F-P748-01** (High, OPEN — deactivation does not reach recognition eligibility), **F-P748-02** (Medium, OPEN — one corrupt record denies recognition to all), **F-P748-03** (Low–medium, OPEN — sidecar parsed twice per candidate, listing ≈22 % of the call), **F-P748-04** (Low, OPEN — per-candidate query revalidation, ≈10× raw dot), **F-P748-05** (Low, OPEN — `list_employee_ids()` is not a cheap listing), **F-P748-06 / F-P748-07** (Informational).

No optimization was implemented, no threshold or timing policy was selected, no calibration was performed, no benchmark was run, and no subsequent checkpoint was started or authorised. All owner decisions from P7.4.6/P7.4.7 (`OD-03`, `OD-T01`…`OD-T12`, `OD-04`, `OD-06`…`OD-10`, `OD-12`) remain **PENDING** and are unaffected by this review.

Readiness for the next checkpoint: **NOT ASSESSED** — this checkpoint does not evaluate liveness readiness, and F-P748-01 is recommended as the next unit of work (§16).
