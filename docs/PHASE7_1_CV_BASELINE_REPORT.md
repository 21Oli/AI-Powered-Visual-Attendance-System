# P7.1 — Computer Vision baseline measurement report

**Checkpoint:** P7.1 — Baseline Measurement & Benchmarking (Phase 7).
**Status: complete — measurement only. No optimization, no liveness code, no
behaviour change.**
**Recommendation: P7.1 ACCEPTED WITH FINDINGS** (see §14 — the findings are
measurement-scope limits, not failures).

Measurements were taken on the owner's Windows development machine against the
real `models/yunet.onnx` and `models/sface.onnx` artifacts already present in the
repository. No camera was opened, no biometric data was read or written, and no
repository data directory was touched.

---

## 1. Checkpoint status and scope

Authorized: read-only inspection, isolated benchmarking, one isolated benchmark
tool, this report, and planning-document updates recording measured results.

Not done (and not authorized): liveness implementation, embedding cache, frame
sampling, image-processing optimization, threshold changes, model replacement,
alignment, enrollment, camera capture, database/journal/API access, package
installation, model downloads, Docker operations, Git writes.

---

## 2. Git and environment baseline

| Item | Value |
|---|---|
| Branch | `main` |
| HEAD | `a5bc1299a86a34760829b82f8d906c14676677fd` |
| Working tree at start | 2 modified docs (`PROJECT_PLAN.md`, `DEVELOPMENT_STATUS.md`), 1 untracked doc (`docs/PHASE7_ADVANCED_LIVENESS_OPTIMIZATION_PLAN.md`) — all from the previous checkpoint, preserved |
| Working tree after | the same three, plus `tools/benchmark_cv_pipeline.py` and `tmp/p7_1_benchmark/` (new, untracked) |
| Commits made | none |

Environment (as reported by the harness at run time):

| Item | Value |
|---|---|
| OS | Windows 10 (10.0.19045), AMD64 |
| CPU | Intel Core i5-6300U @ 2.40 GHz |
| Logical CPUs | 4 |
| Total RAM | 7.88 GiB |
| Python | 3.14.7 |
| OpenCV | 5.0.0 (`cv2.getNumThreads()` = 4) |
| NumPy | 2.5.3 |
| Accelerator | none — CPU only (`gpu_used=False`) |
| Camera | none (`camera_used=False`) |
| Frame source | in-memory synthetic frames, 1280×720 and 640×360 |
| Models | `models/yunet.onnx` (232,589 B), `models/sface.onnx` (38,696,353 B) — present, read-only |
| Embedding dimension produced | 128 (real SFace output) |

`psutil` is **not installed**, so CPU/RAM figures come from stdlib/ctypes
(`GlobalMemoryStatusEx`, `GetProcessMemoryInfo`, `time.process_time`,
`winreg`). Missing values are reported as *Unavailable*, never invented.

---

## 3. Benchmark methodology

- **Harness:** `tools/benchmark_cv_pipeline.py` (new, isolated, opt-in). It is not
  imported by the application, the demo, the tests, any container entrypoint, or
  the Docker image.
- **Real code, real models:** each stage calls the project's own class
  (`FaceDetector`, `FaceQualityAssessor`, `_safe_crop`, `FaceEmbedder`,
  `EmbeddingStorageService`, `FaceRecognitionService`, `TemporalVerifier`,
  `AttendanceEngine`). Nothing is re-implemented or monkey-patched for
  measurement, except a **harness-only** file-open counter used to count I/O.
- **Isolation:** `LOG_DIR` is redirected to a temp directory before any `src`
  import (so `data/logs/app.log` is not appended to); all fixtures live under
  `tempfile.mkdtemp()`, which is deleted in a `finally` block
  (`temp_data_root_removed: true` in the JSON).
- **Warm-up separated from measurement:** 3 warm-up iterations per timed stage
  before the measured iterations; model-load time is measured separately from
  inference.
- **Iterations:** detection 20, quality 100, crop 200, embed 50, recognize 30 per
  dataset size, cosine 200, temporal 10,000 updates, end-to-end 5 passes × 40
  frames.
- **Repeatability:** the whole harness was run **twice** (`results.json`,
  `results-run2.json`); both runs are reported.
- **No fabricated scenes:** every metric below is a measured number. Nothing in
  this report is an accuracy metric.

---

## 4. Input dataset (no biometric data)

| Property | Value |
|---|---|
| Content | synthetic BGR noise + gradient frames (`numpy` RNG, fixed seeds) — **no face content** |
| Frames | 1280×720 and 640×360 |
| Crops | 240×240, 400×400, 112×112 synthetic patches |
| Detections in scenes | **0** at both resolutions (measured) |
| Benchmark embeddings | 100 vectors produced by the **real SFace model** on 100 distinct synthetic patches (dimension 128) |
| Manifests | minimal synthetic `employee.json` fixtures (`BENCH-000`…`BENCH-099`) in a temp data root |
| Real employee data | **none** — the pre-existing real record in `data/embeddings/` was never read |
| Attendance/audit data | **none** |

Consequence: detection/recognition *latency, I/O and scaling* are real; detection
and recognition **accuracy are not measured and must not be inferred**.

---

## 5. CV architecture under measurement

```text
read_frame ─► detect (YuNet) ─► frame policy ─► quality ─► crop
   ─► embed (SFace) ─► recognize (candidates) ─► temporal ─► attendance decision
```

Per-frame relevance of each stage, per source inspection (`src/*.py`):

- detection runs on every frame at full resolution;
- quality runs on the frame + box, then crop is a plain slice;
- `recognize()` **re-embeds the crop** and re-reads every candidate's manifest and
  embedding file (no cache);
- temporal verification is a 3-frame same-ID streak over a 10-frame window;
- attendance decision is in-memory (journal writing is a separate component).

---

## 6. Benchmark setup summary

| Stage | Measured call | Notes |
|---|---|---|
| Input preparation | synthetic frame construction | not camera acquisition |
| Detection | `FaceDetector.detect(frame)` | real YuNet, both resolutions |
| Quality | `assess_face`, `assess_frame_faces`, plus `cvtColor`/`Laplacian.var`/`mean` components | real thresholds, synthetic crops |
| Crop | `integration_demo._safe_crop` | the pipeline's own crop helper |
| Embedding | `FaceEmbedder.load()` (once) and `embed()` | real SFace |
| Storage | `EmbeddingStorageService.save/load/list_employee_ids` | temp root, N = 1/10/100 |
| Recognition | `FaceRecognitionService.recognize(query)` | N = 1/10/100, file-open count |
| Temporal | `TemporalVerifier.update()` | 10,000 updates + frames-to-verify |
| End-to-end | quality → crop → recognize → temporal → in-memory decision | detection, camera, journal, DB, API excluded |

---

## 7. Results (per-stage latency, ms)

Run 1 / Run 2 p50 (and p95 where useful), n = measured iterations:

| Measurement | p50 run 1 | p50 run 2 | p95 run 1/2 | n |
|---|---|---|---|---|
| `detect()` 1280×720 | **140.76** | **141.60** | 175.99 / 206.05 | 20 |
| `detect()` 640×360 | 41.67 | 34.77 | 51.00 / 44.69 | 20 |
| `assess_face()` 240×240 | 0.876 | 0.627 | 3.24 / 2.54 | 100 |
| `assess_face()` 400×400 | 4.489 | 4.806 | 8.52 / 5.89 | 100 |
| `assess_frame_faces()` (1 detection) | 0.002 | 0.002 | 0.002 | 100 |
| `cvtColor(BGR2GRAY)` 240×240 | 0.038 | 0.037 | 0.052 / 0.037 | 100 |
| `Laplacian().var()` 240×240 | 0.419 | 0.502 | 2.33 / 1.70 | 100 |
| `gray.mean()` 240×240 | 0.110 | 0.108 | 0.35 / 0.36 | 100 |
| `_safe_crop()` 240×240 | 0.013 | 0.013 | 0.013 | 200 |
| `_safe_crop()` 400×400 | 0.033 | 0.039 | 0.25 / 0.22 | 200 |
| `embed()` 240×240 | **40.61** | **41.29** | 53.49 / 81.98 | 50 |
| `embed()` 112×112 | 38.29 | 38.95 | 54.92 / 54.98 | 50 |
| `recognize()` N=1 | 41.02 | 42.59 | 57.70 / 71.46 | 30 |
| `recognize()` N=10 | 68.52 | 69.23 | 85.62 / 124.52 | 30 |
| `recognize()` N=100 | **358.16** | **363.57** | 473.54 / 459.12 | 30 |
| cosine-only (matrix–vector) N=100 | 0.007 | 0.003 | 0.011 / 0.008 | 200 |

Model initialisation (measured once per run, cold vs warm file cache — **not**
per-frame cost):

| Item | Run 1 | Run 2 |
|---|---|---|
| `FaceDetector.load()` (YuNet, 233 KB) | 725.9 ms | 16.8 ms |
| `FaceEmbedder.load()` (SFace, 38.7 MB) | 741.7 ms | 284.9 ms |

### 7.1 Stage share (run 1 p50, ASCII bars from measured values)

```text
detect 1280x720      ██████████████ 140.8 ms
recognize N=100      ████████████████████████████████████ 358.2 ms
embed (240x240)      ████ 40.6 ms
assess_face 240x240  ▏ 0.88 ms
crop 240x240         ▏ 0.01 ms
```

(1 block ≈ 10 ms. The embedding stage is included *inside* `recognize()` because
`recognize()` re-embeds the query on every call.)

---

## 8. Throughput

| Metric | Value | Basis |
|---|---|---|
| End-to-end per-frame (quality → decision, N=1, detection excluded) | **47.61 ms** (run 1) / **50.95 ms** (run 2) | measured |
| End-to-end throughput, same scope | **21.0 fps** / **19.6 fps** | derived from measured per-frame |
| Detection rate (frames/s, detection only) | 7.1 fps @1280×720; 24–29 fps @640×360 | derived from measured p50 |

**Arithmetic full-frame projection** (labelled *derived*, not measured as one
pipeline): detection + quality + crop + recognize
= 141.6 + 0.63 + 0.013 + 42.6 ≈ **184.8 ms/frame at N=1 (~5.4 fps)** and
≈ **505.8 ms/frame at N=100 (~2.0 fps)**. This is a sum of separately measured
stages; it is not a camera loop measurement. Camera frame rate itself is **not
measured** in this checkpoint (no camera).

Processing FPS must not be confused with camera FPS: this machine cannot sustain
30 fps at 1280×720 with per-frame detection.

---

## 9. Resource utilization

| Metric | Value |
|---|---|
| End-to-end workload CPU utilization | **222.4 %** (run 1) / **217.4 %** (run 2) — OpenCV uses multiple of 4 threads |
| Process working set before end-to-end pass | 250.45 MiB |
| Process working set after | 251.41 MiB |
| Process peak working set | 251.46 MiB |
| Memory growth across 200 frames | +0.96 MiB (no leak indication in this scope) |
| Per-call CPU time, end-to-end | ~46 ms CPU per ~47 ms wall at N=1 |

Memory figures are process-level (both models loaded, 128-d embeddings, one
dataset of 100 records); per-component memory was **not** isolated. NumPy/OpenCV
allocator behaviour across long runs (>200 frames) was not profiled.

---

## 10. Scalability with enrolled employees

| N | `recognize()` p50 | p95 | file opens per call | `list_employee_ids()` | single `load()` | cosine-only |
|---|---|---|---|---|---|---|
| 1 | 42.59 ms | 71.46 ms | **4** | 0.77–2.31 ms | 1.01–1.66 ms | 0.004 ms |
| 10 | 69.23 ms | 124.52 ms | **40** | 7.35–16.36 ms | 1.03–2.43 ms | 0.005 ms |
| 100 | 363.57 ms | 459.12 ms | **400** | 81.47–80.67 ms | 1.26–1.90 ms | 0.003 ms |

(Fifth/sixth columns show run-1/run-2 ranges.)

Derived from measured numbers:

- file opens per recognition call = **4 × N** exactly (manifest read + record
  array + record sidecar + one further open), measured by the harness counter;
- marginal cost per additional candidate ≈ **(363.6 − 42.6) / 99 ≈ 3.24 ms**;
- the cosine comparison itself is ≈ **0.003–0.007 ms**, i.e. about **0.1 %** of
  the per-candidate cost — the rest is file I/O, JSON/npz decoding and full
  re-validation;
- ≈ **81 ms** of the N=100 call is spent in `list_employee_ids()` alone, which
  scans and validates every sidecar before any comparison happens.

The curve is linear in N with a large constant (≈41 ms query embedding). At 300
employees the derived per-call cost is ≈ 1 s before detection is counted, so the
current design does not scale to a mid-size site without caching.

---

## 11. Benchmark limitations (explicit)

1. **No faces in any input.** Detection always returned 0 detections, so
   detection latency is for a **face-free scene**; multi-face scenes, face-count
   cost and detection recall/precision are **NOT MEASURED**.
2. **No accuracy of any kind.** Recognition correctness, threshold calibration,
   FAR/FRR and quality-threshold behaviour are **NOT MEASURED** (no labelled
   data; unchanged Phase 1/2/6 status).
3. **Synthetic crops for embedding.** SFace inference timing is real, but the
   vectors are not faces; embedding *timing* generalises, embedding *quality*
   does not.
4. **Single machine, single session, no isolation.** Intel i5-6300U, 4 threads,
   Windows, plugged-in unknown; other workloads may have influenced the run
   (run-to-run spread up to ~10 %, and up to ~30 % on p95 for storage-bound
   calls).
5. **No camera**, so capture cost, device latency, back-pressure and true loop
   FPS are unmeasured; all "fps" figures are processing-derived.
6. **Detection cost includes OpenCV build specifics** — the wheel logs
   `Targets are not supported by the new graph engine` for DNN; another OpenCV
   build may differ substantially. This is a property of this environment.
7. **Cold vs warm file cache** dominates some one-shot numbers (model load 726 →
   17 ms, first record save 706 → 135 ms). Per-frame measurements were taken
   after warm-up, but cold-start behaviour is reported separately and should not
   be read as steady state.
8. **Storage numbers include Windows `fsync`/`FlushFileBuffers` cost**, which is
   not representative of a Linux container; the *relative* scaling (per-candidate
   file work) is the portable finding.
9. The harness measures the **quality→decision** chain plus detection separately;
   it does not measure the demo's console printing or window rendering.

---

## 12. Optimization candidates — ranked on measured evidence

| Optimization | Baseline evidence (measured) | Priority | Expected benefit | Risks | Verification method |
|---|---|---|---|---|---|
| **O1** Cache validated embeddings + eligibility with explicit invalidation | 4 file opens per candidate (400/call at N=100); recognize 42.6 → 363.6 ms from N=1 → 100; cosine is 0.003–0.007 ms (≈0.1 % of per-candidate cost); `list_employee_ids()` alone ≈ 81 ms at N=100 | **High** | Removes ~3.2 ms × N of I/O + re-validation per call; N=100 potentially ≈ 360 → ≈ 45 ms (dominated by the query embedding). Must be *measured* after implementation, not assumed | Stale cache could recognise a **deactivated** employee or serve a replaced vector; needs explicit invalidation (enrollment, rename, deactivation) and fail-closed behaviour on unknown state | Re-run this harness at N=1/10/100 and assert identical recognition outcomes on a fixed query set plus a deactivation-invalidation test |
| **O6** Lower detection resolution (downscale before YuNet) | detect 140.8 ms @1280×720 vs 41.7/34.8 ms @640×360 (≈4.1× fewer pixels, ≈4× faster) — detection is the single largest per-frame stage | **High** | ~100 ms/frame saved if small faces remain detectable | Small-face recall loss is **unmeasurable today** (no face fixtures); may reduce recognition for distant employees | Measure detection latency at 3 resolutions **and** small-face detection recall on an authorized labelled set before adopting |
| **O5** Overlap capture and inference | Loop is sequential; detection alone (141 ms) exceeds a 33 ms camera frame interval, so frames accumulate outside the loop; e2e CPU utilisation 217–222 % shows inference already saturates multiple cores | **Medium** | Higher sustained throughput (not lower latency) | Threading/lifecycle complexity; frame ordering feeds temporal state; risk of silently dropped frames changing decisions; on this 2-core/4-thread CPU there is little headroom | A/B throughput + identical decision sequences on a recorded frame list |
| **O2** Frame sampling (detect/recognize every k-th frame) | Per-frame cost is measured; temporal verification requires **3 consecutive** frames (measured `frames_to_verified=3`) over a 10-frame window | **Medium** | Direct reduction of average CPU per second | Delays time-to-VERIFIED and can miss fast passers-by; interacts with frame-count-based temporal windows; must not weaken attendance integrity | Time-to-verify and miss-rate on a recorded sequence; CPU per second |
| **O4** Crop/embedding-path tuning | `_safe_crop` 0.013 ms; embed 112×112 (38.95) vs 240×240 (41.29) ≈ 2.4 ms difference; crop cost is negligible | **Low** | ≤ ~6 % of the embedding stage | Changing the crop changes embeddings → re-enrollment requirement | Embedding latency A/B; decision equivalence check |
| **O3** Single grayscale conversion shared by sharpness + brightness | `cvtColor` 0.037 ms; `assess_face` total 0.63 ms; Laplacian variance 0.50 ms dominates quality | **Low** | ≈ 0.037 ms/frame (≈6 % of quality, ≈0.02 % of a full frame) | Behaviour change only if metrics differ; must stay bit-identical | Metric equality assertions + timing |
| **O7** Pin embedding dimension / config hygiene | No performance effect measured; `expected_dimension` defaults to 0 | **Low (correctness, not speed)** | Earlier failure detection on model mismatch | Rejects legitimate alternate artifacts if pinned wrongly | Contract test |

**Ranking rationale:** measurement shows the pipeline is dominated by (a)
YuNet inference per frame at full resolution and (b) per-candidate file I/O in
recognition. Embedding inference (≈41 ms) is a fixed cost per recognised face;
quality and crop are negligible. No candidate was implemented.

---

## 13. Recommended next step

1. **P7.2 — liveness architecture and decision contract** (design only), as
   already planned; the liveness stage must budget for the measured per-frame
   cost (detection 141 ms dominates, so a landmark-based liveness check adds
   ~0.01–0.1 ms and is not a performance concern).
2. When optimization is later authorized, start with **O1**, because it is the
   only candidate whose benefit is proven by measurement *and* independent of
   unavailable face data.
3. **O6/O2** require an authorized labelled image set before any decision: the
   accuracy side of those trade-offs is currently unmeasurable.
4. Any future optimization report must reuse this harness and this machine to be
   comparable.

---

## 14. Verification evidence

| Check | Result |
|---|---|
| Harness path | `tools/benchmark_cv_pipeline.py` (new, untracked) — not imported by `src/`, tests, demo, Dockerfile or entrypoint |
| Harness imports | `src.face_detection`, `src.quality`, `src.face_embedding`, `src.face_recognition`, `src.temporal_verification`, `src.attendance`, `src.embedding_storage`, `src.enrollment`, `src.employee`, `src.config`, `src.integration_demo` (`_safe_crop` only) — **no** `src.camera`, `src.attendance_store`, `src.attendance_persistence`, `src.db*`, `src.api*` |
| Journal / DB writes | none; `data/attendance` **does not exist** after the runs; no `AttendanceEventStore`/`DurableAttendanceService` instantiated (both are imported lazily inside demo functions that were never called) |
| Repository data untouched | both files of the pre-existing record in `data/embeddings/` have unchanged mtimes (Oct 22); `data/employees`, `data/face_samples` empty and unchanged |
| Repository log untouched | `data/logs/app.log` mtime **Nov 27 19:05**, i.e. predates this checkpoint; the harness redirected `LOG_DIR` to a temp dir before importing `src` |
| Biometric data in output | none — no employee IDs from `data/`, no crops, no images; only synthetic fixture IDs `BENCH-*` and aggregate timings |
| Temp data cleaned | `temp_data_root_removed: true` in both JSON result files |
| Duplicate-suppression sanity (in-memory) | e2e counters: 200 decisions, **1** event created (300 s cooldown), engine instance discarded at exit |
| Git state after | `main` @ `a5bc129` unchanged; nothing staged, nothing committed; new untracked: `tools/benchmark_cv_pipeline.py`, `tmp/p7_1_benchmark/`, `docs/PHASE7_1_CV_BASELINE_REPORT.md`; pre-existing doc modifications preserved |
| Application behaviour changed | **no** — no file under `src/`, `tests/`, `frontend/`, `migrations/`, `docker-compose.yml`, Dockerfiles, `.env` or `requirements.txt` was modified |
| Optimization implemented | **no** |
| Liveness implemented | **no** |

**Not verified / not possible in this checkpoint:** detection and recognition
accuracy (no face fixtures, no labelled data), camera capture cost and true loop
FPS (no camera), container/Linux performance (no Docker operations authorized),
long-run memory stability (>200 frames), and multi-face cost (no detectable
faces in synthetic input).

### Result artifacts

- `tmp/p7_1_benchmark/results.json` — run 1 (raw JSON).
- `tmp/p7_1_benchmark/results-run2.json` — run 2 (raw JSON, repeatability check).

Both are untracked working-tree files produced by the harness; they contain only
environment data, synthetic fixture IDs and timings.

### Reproducing

```bash
.venv/Scripts/python.exe tools/benchmark_cv_pipeline.py
.venv/Scripts/python.exe tools/benchmark_cv_pipeline.py --json tmp/p7_1_benchmark/results.json
```

Expect ~40–60 s on the reference machine (100 SFace inferences for the scaling
fixtures dominate the wall time).
