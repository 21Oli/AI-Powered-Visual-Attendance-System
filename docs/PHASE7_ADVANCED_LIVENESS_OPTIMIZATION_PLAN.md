# Phase 7 — Advanced Liveness + Optimization: preflight, architecture review and proposed plan

**Status: PHASE 7 — UNLOCKED — PLANNING ONLY — NOT STARTED.**
**No Phase 7 implementation has been performed.** This document records an
investigation and a *proposal*; it authorises nothing.

**Checkpoint:** pre-Phase-7 planning (documentation and read-only inspection only).
**Branch / HEAD at inspection:** `main`, `a5bc1299a86a34760829b82f8d906c14676677fd`.
**Working tree at inspection:** seven documentation files modified by the previous
documentation checkpoint, five pre-existing untracked files under
`tmp/cp6b-activation/`; no source, test, config, `.env`, Docker or data file
modified by this checkpoint.
**Prior milestone:** Phase 6 — Docker/Deployment, **COMPLETE — ACCEPTED WITH
FINDINGS (2026-11-27)** (`docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md`).

Evidence labels used throughout: **VERIFIED (source)** — read directly in the
implementation at the HEAD above; **PREVIOUSLY TESTED** — covered by existing
automated suites; **NOT TESTED** — no runtime evidence exists; **INFERRED** —
reasoned from source but not measured; **PROPOSED** — a design suggestion from
this checkpoint, not existing behaviour.

---

## 1. Why this document exists

`PROJECT_PLAN.md` names Phase 7 only as "Advanced liveness + optimization". No
scope, architecture, acceptance criteria or task list existed. This checkpoint
answers the twelve questions in the Phase 7 preflight brief from repository
evidence, and proposes a scoped plan that the owner can accept, amend or reject.

Three findings shape the whole plan:

1. **There is no liveness code of any kind.** The only matches for "liveness" in
   the source are the `/health` endpoint's *process liveness* and docstrings that
   explicitly exclude spoof detection. **VERIFIED (source).**
2. **The recognition path re-reads and re-validates every enrolled employee's
   files on every recognition call.** With N enrolled employees, one frame costs
   N manifest reads plus N `.npy` loads and full vector validation, with no
   cache. **VERIFIED (source)**; the cost is **NOT MEASURED**.
3. **No model artifacts exist in the deployment** (`/app/models` and
   `/app/data/embeddings` were empty at Phase 6 validation), so no recognition,
   liveness or accuracy behaviour can be validated today. **VERIFIED (Phase 6
   evidence).**

---

## 2. Current CV pipeline (as implemented)

### 2.1 Flow

```text
CameraService.read_frame()                      src/camera.py
  (cv2.VideoCapture.read; (False, None) on failure; no frame fabrication)
        │
        ▼
FaceDetector.detect(frame)                      src/face_detection.py
  (cv2.FaceDetectorYN / YuNet ONNX; 15-col rows → box + score + 5 landmarks)
        │
        ▼
QualityAssessor.assess_frame_faces(detections)  src/quality.py
  (frame policy: NO_FACES / MULTIPLE_FACES when require_single_face)
        │
        ▼
QualityAssessor.assess_face(frame, detection)   src/quality.py
  (OUT_OF_FRAME → TOO_SMALL → POSE/NO_LANDMARKS → BLUR → TOO_DARK → TOO_BRIGHT)
        │
        ▼
_safe_crop(frame, quality.box)                  src/integration_demo.py
  (plain bbox slice .copy(); NO padding, NO landmark alignment)
        │
        ▼
FaceEmbedder.embed(crop)                        src/face_embedding.py
  (cv2.FaceRecognizerSF / SFace ONNX; crop stretched to 112×112; float32 vector)
        │
        ▼
FaceRecognitionService.recognize(crop)          src/face_recognition.py
  (re-embeds the crop itself; cosine vs every eligible stored record;
   NO_CANDIDATES / UNKNOWN / AMBIGUOUS / MATCHED)
        │
        ▼
TemporalVerifier.update(recognition)            src/temporal_verification.py
  (VERIFIED after 3 consecutive MATCHED frames for the SAME employee id;
   any non-matched frame interrupts the streak)
        │
        ▼
AttendanceEngine.update(verification)           src/attendance.py
  (VERIFIED only; active gate; 300 s non-refreshing check-in cooldown;
   LRU-bounded state for 64 employees)
        │
        ▼
AttendanceEventStore / durable service          src/attendance_store.py,
  (append-only JSONL journal, fsync per record)  src/attendance_persistence.py
```

### 2.2 Stage-by-stage assessment

| Stage | Existing implementation | Evidence / source | Current limitations | Phase 7 relevance |
|---|---|---|---|---|
| Camera capture | `CameraService` over `cv2.VideoCapture`; explicit `open`/`read_frame`/`release`; `CameraOpenError`, `(False, None)` on failed read | `src/camera.py` — **VERIFIED** | Synchronous blocking read; `target_fps=30` is advisory only (nothing calls `CAP_PROP_FPS`); frame size fixed at 1280×720 by config | Frame sampling / capture–processing overlap candidate |
| Frame acquisition policy | Single `while True` loop, no sampling, no rate limiting | `src/integration_demo.py::run_live` — **VERIFIED** | Every loop iteration reads and detects; no frame skipping, no idle backoff | Primary optimization target (measure first) |
| Face detection | `cv2.FaceDetectorYN` (YuNet), operator-supplied `models/yunet.onnx`, `detection_confidence=0.5`, full-frame input size set per call | `src/face_detection.py`, `src/config.py` — **VERIFIED** | Full-resolution detection every frame; only `detections[0]` is used by the live loop even if the single-face policy is disabled; no landmark-based alignment for downstream | Detection frequency + multi-face handling candidate |
| Frame face-count policy | `require_single_face=True` → `MULTIPLE_FACES` rejection | `src/quality.py::assess_frame_faces` — **VERIFIED** | Queue/multi-person use is impossible by policy; the live loop would pick one arbitrary face anyway | Out of Phase 7 scope unless the owner changes product intent |
| Quality gating | Laplacian-variance sharpness ≥ 50, mean brightness 40–220, box ≥ 80 px, landmark pose proxy (yaw ≤ 0.15, pitch ≤ 0.35) | `src/quality.py`, `src/config.py` — **VERIFIED** | Sharpness threshold is resolution/face-size dependent (variance grows with pixel count), defaults never calibrated on real footage; `_sharpness` and `_brightness` each convert the same crop to grayscale separately | Cheap micro-optimization (single gray conversion); calibration caveat for any accuracy claim |
| Face crop | Plain bounding-box slice, `copy()`, no padding, no alignment | `src/integration_demo.py::_safe_crop`, `src/enrollment.py` — **VERIFIED** | **Crop-only embeddings**: SFace's documented alignment path (`FaceRecognizerSF.alignCrop`, 5 landmarks) is unused, so similarity scale and accuracy differ from the literature workflow | Recognition-reliability candidate (has a re-enrollment consequence) |
| Embedding | `cv2.FaceRecognizerSF` (SFace ONNX), operator-supplied `models/sface.onnx`, validated float32 1-D output, zero-norm rejection | `src/face_embedding.py` — **VERIFIED** | Model absent in the deployment, so nothing is exercised end-to-end; `expected_dimension=0` means the dimension contract is not pinned | Shared dependency for any liveness model decision |
| Identity matching | Deterministic cosine over **every eligible candidate**; `min_similarity=0.36` default, `min_margin=None`; demo uses `0.4` | `src/face_recognition.py`, `src/config.py`, `src/integration_demo.py:465` — **VERIFIED** | Thresholds are explicitly provisional and never evaluated; `min_margin` disabled by default so two close candidates are not rejected as ambiguous; per-call disk I/O (below) | Optimization (caching) and evaluation scope |
| Candidate enumeration | For each id: read + validate `employee.json`, then `storage.load()` → read + fully re-validate the `.npy` record | `src/face_recognition.py::_is_eligible`, `src/embedding_storage.py::load` — **VERIFIED** | **O(N) file reads + full re-validation per recognition call**, no cache, no invalidation strategy | Highest-value measured optimization candidate |
| Temporal verification | 3 consecutive same-ID MATCHED frames; any non-MATCHED frame interrupts; bounded window of 10 | `src/temporal_verification.py` — **VERIFIED** | No face tracking: state is per verifier instance and the live loop uses one shared verifier, so two people alternating frames always interrupt; frame-rate-dependent (3 frames ≈ 100 ms at 30 fps but much longer at low fps) | Liveness stage must follow the same "bounded window, explicit states" convention; also a candidate to make frame-count windows time-based |
| Attendance decision | VERIFIED-only gate, active lookup, 300 s non-refreshing check-in cooldown, separate check-out cooldown + open-session marker, LRU 64 | `src/attendance.py`, `src/config.py` — **VERIFIED** | In-memory suppression state (durable replay exists separately); no policy for "liveness failed after recognition" because liveness does not exist | Must remain untouched by liveness except as an additional *pre-condition* |
| Persistence | Append-only JSONL journal, 5-key envelope, fsync per record, torn-tail recovery | `src/attendance_store.py` — **VERIFIED** | Not exercised in the deployment (no attendance data ever created) | Must stay unchanged; Phase 7 adds no fields to the envelope |
| API / backend coupling | The FastAPI backend serves employees, attendance reads, auth/admin; **no camera, recognition or liveness code path** is imported | `src/api_service.py`, `src/api.py` — **VERIFIED** | Recognition runs only in the CLI demo/enrollment tools; there is no kiosk service, no camera endpoint | Liveness must not be pushed into the API layer in Phase 7 |

### 2.3 What the pipeline does *not* contain

- **No liveness or spoof detection** — not implemented, not stubbed, not
  configured. `src/enrollment.py`, `src/face_recognition.py`,
  `src/face_embedding.py` and `src/integration_demo.py` all state it is out of
  scope. **VERIFIED (source).**
- **No face tracking** (no IoU/centroid tracker, no per-face verifier instances).
- **No performance instrumentation** in the CV loop: no `perf_counter`, no FPS
  counter, no per-stage timing. The only timing utilities are
  `src/api_timing.py` (HTTP) and `src/db.py` (connection). **VERIFIED (source).**
- **No caching** of embeddings, manifests or model outputs anywhere in the
  recognition path (`functools` appears only in database repositories).
- **No multi-face processing path** in the live loop (`detections[0]` only).
- **No benchmark harness** in `tools/`.

---

## 3. Where biometric recognition sits, and where liveness would sit

Recognition is **not** on the API request path. It runs in two CLI surfaces:

- `tools/run_integration_demo.py` → `src/integration_demo.py::run_live` (live
  camera) and `run_smoke` (deterministic, hardware-free).
- `tools/enroll_employee.py` → `src/enrollment.py` / `src/enrollment_bridge.py`
  (camera or image-directory enrollment).

The dashboard reads attendance **events** through the backend; it never triggers
or observes recognition. This separation is the strongest asset Phase 7 inherits:
a liveness stage can be added between quality and recognition without touching
the API, the database, the audit journal or the frontend. **VERIFIED (source).**

**PROPOSED insertion point** (design proposal, not implemented):

```text
detect → frame policy → quality gate → crop
   → LIVENESS (bounded window, per tracked face)   ← new stage
   → embed → recognize → temporal verify → attendance decision
```

Rationale: liveness evidence legitimately needs several frames (it is temporal
like `TemporalVerifier`); placing it **before** recognition means a spoof-suspected
crop never reaches the identity decision and never consumes SFace inference, and
placing it **before** temporal verification keeps the "only VERIFIED identity can
create an event" invariant intact rather than adding a second, competing veto
after the fact. The attendance engine stays unchanged.

---

## 4. Liveness detection: evaluation

### 4.1 What the environment currently permits

| Constraint | Reality | Consequence |
|---|---|---|
| Vision stack | OpenCV (`cv2`) only; YuNet + SFace ONNX provided by the operator | A liveness method reusing `cv2` adds no package |
| Available facial geometry | **5 landmarks only** (right eye, left eye, nose tip, two mouth corners) — `FaceDetection.landmarks`, **VERIFIED** | **Blink / eye-aspect-ratio liveness is impossible without an additional landmark model** (no eyelid points) |
| Camera | Single RGB webcam, no depth, no IR, no stereo | Depth/IR/structured-light liveness is unavailable without new hardware |
| Compute | CPU-only container (`python:3.14-slim`), no GPU in the topology | Any model must be CPU-viable; heavy CNNs per frame are questionable |
| Interaction surface | Console output only; no kiosk, no on-screen prompts, no camera UI in the dashboard | Multi-step *active* challenges have nowhere to prompt the user today |
| Model provenance | Only two operator-supplied ONNX artifacts; nothing downloaded automatically; **no model currently present** | A new model means a new artifact, licence review and deployment step |
| Evaluation data | None in the repository; Phase 1 empirical evaluation is **BLOCKED** on consented labelled data | No accuracy claim of any kind can be made now |

### 4.2 Candidate approaches

| Approach | Concept | Advantages | Limitations | Resource requirements | Integration effort | Recommendation |
|---|---|---|---|---|---|---|
| **A1** Single-frame image-quality heuristics (moiré/spectral, specular highlights, edge/bleed statistics, sharpness asymmetry) | Detect re-photographed screens/prints from texture statistics of one crop | No new dependency, no model, deterministic, testable with synthetic images | Empirically fragile: strongly lighting-, device- and print-dependent; high false-accept and false-reject rates likely; thresholds impossible to justify without data | CPU trivial | Low (one function over the crop) | **Use only as a cheap pre-filter inside the chosen gate, never as the sole evidence** |
| **A2** Temporal micro-motion + parallax using existing 5-point landmarks | Over a bounded frame window, measure natural landmark jitter and the relationship between face-box motion and background/edge motion; a rigid, still printed photo yields near-zero independent landmark motion | No new dependency (landmarks already emitted by YuNet), CPU-cheap, deterministic and unit-testable, fits the existing bounded-window convention, directly reuses the pipeline's own geometry | **Defeats only static, still presentation attacks.** A hand-held photo with natural hand tremor, a video replay, or a 3-D mask can pass; no security guarantee; behaviour depends on camera distance and fps | CPU trivial; numeric thresholds **TBD** | Medium (new module + pipeline wiring + config) | **Primary recommendation** — the only approach implementable honestly today |
| **A3** Active challenge-response (turn head, approach/retreat, blink) | Prompt the subject and verify the commanded motion via the existing pose proxy | Stronger against static prints; reuses the yaw/pitch proxy already implemented in `quality.py` | Needs a prompt/feedback surface that does not exist (console-only); a challenge adds latency and accessibility friction; blink variant is **not possible** with 5 landmarks; success criteria are themselves spoofable by a video that happens to perform the motion | CPU trivial, but new UI/state machine | High | **Defer.** Revisit only if a kiosk UI is authorised as its own milestone |
| **A4** Learned liveness classifier (small ONNX CNN via `cv2.dnn`) | Single-frame or few-frame classifier trained for presentation-attack detection | Potentially the only approach with meaningful accuracy against screens/replay | Model must be sourced, licensed, versioned and evaluated; accuracy on *this* camera and lighting unknown; CPU cost per frame unknown; no evaluation dataset exists | Model artifact + CPU inference; size/latency **unverified** | Medium–high (artifact management + evaluation harness + data) | **Fallback / follow-on**, conditional on licence, provenance and dataset approval |
| **A5** Depth, IR or multi-camera sensing | Physical depth cue | Strongest anti-spoofing in principle | New hardware; breaks the current single-webcam deployment; Docker/Compose unchanged but device access changes | Hardware | Very high | **Out of scope** for Phase 7 |

### 4.3 Recommendation

**Primary: A2 (temporal micro-motion/parallax gate over the existing landmark
stream), combined with A1 as a cheap pre-filter — implemented as one explicit,
fail-safe liveness stage with three outcomes.**

Why it fits this system:

- It reuses what the pipeline already produces: `FaceDetection.landmarks`, the
  bounding box, and the same bounded-window, explicit-enum pattern as
  `TemporalVerifier` (whose conventions — frozen results, typed errors, no
  biometric payloads, no import side effects — the new module should copy).
- It adds **no dependency, no model artifact and no network access**, so the
  Docker image, requirements and deployment topology are unchanged.
- It is deterministic and therefore genuinely unit-testable without biometric
  data: synthetic landmark sequences can prove the decision logic; real-world
  accuracy remains explicitly unproven.

Why the alternatives are not first:

- **A1 alone** cannot distinguish a good print from a live face reliably; using
  it alone would invite a false sense of security.
- **A3** requires a UI and cannot do blink detection with 5 landmarks; it would
  silently expand Phase 7 into frontend/kiosk work.
- **A4** is attractive but currently unverifiable: no licensed model, no
  evaluation dataset, no measured CPU cost. Adopting it now would mean shipping
  an unevaluated security control.
- **A5** changes hardware and deployment posture.

**Fallback: A4**, only after a separate verification step establishes model
provenance, licence, size, CPU latency and an evaluation dataset. If A4 is
pursued, A2's gate should remain as an independent, cheaper first check rather
than be deleted.

**Mandatory honesty statement for any implementation:** A2/A1 are
*heuristic deterrents against casual still-image spoofing*. They are not a
certified presentation-attack-detection system, they cannot stop video replay or
3-D masks, and no FAR/FRR figure may be quoted until a consented evaluation
dataset and protocol exist.

### 4.4 What must be validated before implementation

1. Whether micro-motion thresholds can be expressed in **frame-rate-independent**
   terms (seconds, not frames) — the current temporal verifier uses frame counts
   and is therefore fps-dependent. **INFERRED risk; unmeasured.**
2. Whether landmark jitter is actually observable and separable from detector
   noise on this YuNet model at 1280×720 — requires a real camera session and is
   **NOT TESTED**.
3. Whether a static printed photo produces *near-zero* landmark variance under
   normal hand-held conditions — **INFERRED**, not measured; this is the single
   assumption the whole approach rests on.
4. Whether the quality gate's blur threshold (Laplacian variance, resolution-
   dependent) interferes with liveness measurement on small faces.

---

## 5. Optimization assessment

### 5.1 Confirmed vs unconfirmed

- **No baseline performance data exists.** Nothing in the repository measures
  frame latency, per-stage cost, throughput, CPU or memory in the CV loop.
  Therefore **no bottleneck claim is made here** and **no speedup is promised**.
- The only structurally certain cost is the per-call candidate re-read described
  in §2.2: it is **O(N) file I/O per recognition call by construction**, not by
  measurement.

### 5.2 Candidate optimizations

| Potential optimization | Existing bottleneck evidence | Expected benefit | Risk / trade-off | How to measure |
|---|---|---|---|---|
| **O1** Cache validated embeddings + eligibility (manifest `is_active`) with explicit invalidation on enrollment/rename/deactivation | `recognize()` calls `_is_eligible` (manifest read + JSON parse) and `storage.load()` (`.npy` read + full re-validation) for **every** candidate on **every** call — **VERIFIED (source)**, unmeasured | Proportional reduction in per-frame I/O and validation work as N grows; the largest structural win available | A stale cache could recognise a **deactivated** employee — unacceptable; invalidation must be explicit and testable, or the cache must be scoped per run with a bounded TTL and a documented refresh point | Time `recognize()` end-to-end with N = 1, 10, 100 synthetic records, cold vs warm |
| **O2** Sample detection/recognition frames instead of every frame | Loop detects on every iteration; no sampling exists — **VERIFIED (source)** | Higher effective FPS per unit CPU when the camera delivers faster than the pipeline consumes | Fewer frames per second delays temporal verification (3 consecutive frames) and raises miss risk for fast passers-by; must not reduce security | Frames consumed per second, end-to-end time-to-VERIFIED with fixed approach speed |
| **O3** Single grayscale conversion shared by sharpness and brightness | `_sharpness` and `_brightness` each run `cvtColor(BGR2GRAY)` on the same crop — **VERIFIED (source)** | Removes one redundant conversion per assessed crop | Behaviour-preserving only if the metric values are bit-identical; covered by existing quality tests | Micro-benchmark of `assess_face` on fixed crops; assert identical metrics |
| **O4** Resize before embedding / cheaper crop path | Crops are full bounding-box size; SFace resizes internally to 112×112 — **VERIFIED (source)** | Small; avoids a large allocation in the backend | Must not change the embedding input semantics or existing vectors | `embed()` latency on 112×112 vs 640×640 crops |
| **O5** Overlap capture and inference (producer/consumer thread) | Loop is strictly sequential: read → detect → embed/recognize → decide — **VERIFIED (source)** | Potentially higher throughput on multi-core hosts | Adds concurrency, lifecycle and shutdown complexity; ordering matters for temporal state; risk of dropped frames silently changing decisions. The project's D5/startup conventions favour explicit, bounded behaviour | Throughput and p95 latency before/after; must prove identical decisions on a recorded frame sequence |
| **O6** Reduce detection resolution (downscale frame before YuNet, scale boxes back) | Detection runs on the full 1280×720 frame — **VERIFIED (source)** | Likely large per-frame saving | Smaller faces may fall below `min_face_size_px`; changes detection behaviour and therefore recognition recall — needs an accuracy check, not just a timing check | Detection latency + detection recall on a fixed annotated frame set |
| **O7** Pin the embedding dimension contract (`expected_dimension=128` for SFace) | `FaceEmbedder` defaults to `expected_dimension=0` (accept any) — **VERIFIED (source)** | Not a speed win: catches configuration mistakes earlier | Could reject legitimate alternate models; must match the operator-supplied artifact | Existing tests + an explicit contract test |

### 5.3 Priorities

1. **Baseline first** (P7.1). Without numbers, O2–O6 are guesses.
2. **O1** — structural, source-proven, and the only candidate whose benefit does
   not depend on unknown hardware behaviour.
3. **O3/O7** — trivial, behaviour-preserving hygiene.
4. **O2/O6** — only if the baseline shows detection/embedding dominating.
5. **O5** — last, and only if latency (not throughput) is the stated problem.

**Not proposed:** GPU support, ONNX Runtime, async frameworks, multiprocessing,
or any change to backend/frontend performance. None has demonstrated need.

### 5.4 Benchmarking plan (to run in a later authorised checkpoint)

- Harness: a new opt-in tool (e.g. `tools/benchmark_pipeline.py`) that drives the
  **existing** components with a **recorded or synthetic frame sequence** — no
  camera required for the reproducibility pass, optional live run for realism.
- Per-stage timing: `read` (or replay), `detect`, `quality`, `crop`, `embed`,
  `recognize`, `verify`, `decide`.
- Sweep: N ∈ {1, 10, 100} synthetic embeddings; resolutions {1280×720, 640×360};
  cold vs warm cache once O1 exists.
- Record: p50/p95/max per stage, frames/second end-to-end, peak RSS.
- Rule: results are reported as **measured on this machine, this build, these
  artifacts**, never as a general claim, and never as evidence of accuracy.

---

## 6. Proposed Phase 7 scope

Six subphases, each independently reviewable. **Nothing here is authorised.**

### P7.1 — Baseline assessment and measurement (no behaviour change)

- Task: add the opt-in benchmark/replay tool described in §5.4; capture a
  baseline report under `tmp/` or `docs/` (path decided at review).
- Task: record the exact environment (host CPU, Python, OpenCV build, frame
  resolution, N) with every number.
- Task: document the *current* behaviour of the temporal verifier with respect to
  frame rate (frame counts vs seconds) as a measured observation.
- Dependencies: none. **Does not require a camera or model artifacts** if it
  replays synthetic frames through injectable seams (which already exist).
- Exit criteria: reproducible baseline numbers for every stage at N ∈ {1, 10, 100};
  no production code path changed; no model downloaded.

### P7.2 — Liveness architecture and decision contract (design only)

- Task: specify the liveness module boundary (proposed
  `src/liveness.py`): explicit `load`/`assess`/`reset` lifecycle, frozen result
  dataclass, `LivenessStatus = LIVE | UNKNOWN | SPOOF_SUSPECTED`, typed errors,
  no import side effects — mirroring `src/temporal_verification.py`.
- Task: specify the **fail-safe policy**: only `LIVE` permits recognition →
  temporal → attendance; `UNKNOWN` and `SPOOF_SUSPECTED` produce no event.
- Task: specify configuration (`LivenessConfig` in `src/config.py`, validated,
  defaults marked provisional) and the frame-rate-independence rule.
- Task: specify where state lives (per tracked face; reset on interruption) and
  what is **never** retained (no crops, no images, no embeddings, no IDs in logs).
- Exit criteria: an approved design document; **no code written**.

### P7.3 — Liveness implementation (heuristic gate, primary approach A2 + A1)

**STATUS: IMPLEMENTED (2026-11-28) — source-audited (P7.3 audit) and remediated
(P7.3-R1), then validated synthetically (P7.4.2/P7.4.3); uncalibrated, stage
disabled by default.** This P7.3 status line is preserved as the historical
record of that checkpoint; current status lives in `DEVELOPMENT_STATUS.md`.
Report:
[docs/PHASE7_3_LIVENESS_IMPLEMENTATION_REPORT.md](PHASE7_3_LIVENESS_IMPLEMENTATION_REPORT.md).
`src/liveness.py` implements the accepted P7.2 contract with three outcomes, an
fps-independent window, geometric identity binding and single-use `LIVE`
authorization; `run_live(liveness_config=None)` keeps the stage out of the
pipeline unless a reviewed configuration is supplied, because no threshold has a
validated value yet. No optimization was implemented.

- Task: implement the module with an injectable clock/window so it is testable
  without a camera; no new dependency; no model.
- Task: wire it into `run_live` **and** `run_smoke` behind an explicit, default-off
  configuration flag so existing behaviour is unchanged when disabled.
- Task: keep recognition, temporal verification and attendance untouched except
  for the new pre-condition.
- Exit criteria: unit tests for every status and boundary; existing suites green;
  demo output shows the liveness status per frame; flag-default behaviour
  byte-identical to today.

### P7.4 — Liveness validation

- Task: offline validation on synthetic and consented/appropriately licensed
  material only (still photo vs live face vs screen replay), with a documented
  protocol and an explicit statement of what was and was not covered.
- Task: characterise false-accept / false-reject behaviour qualitatively, and
  state the security limitations in `docs/` and in the module docstring.
- Task: verify the fail-safe path (detector unavailable, empty window, feature
  unavailable, camera drop mid-window).
- Exit criteria: validation report with labelled evidence (MEASURED / NOT RUN /
  BLOCKED); no accuracy claim without data; limitations documented.

### P7.5 — Vision pipeline optimization (only what the baseline justifies)

- Task: implement O1 (cached, explicitly invalidated embeddings/eligibility) with
  tests proving deactivation and rename invalidate correctly.
- Task: implement O3 and O7 (behaviour-preserving).
- Task: implement O2/O6 only if P7.1 shows they matter, each behind the same
  measurement protocol, each proving decisions unchanged on a fixed frame set.
- Task: re-run the P7.1 harness and report before/after side by side.
- Exit criteria: measured improvement (or a documented decision not to optimize);
  no reduction in recognition reliability; no change to attendance semantics.

### P7.6 — Integration and regression validation

- Task: prove attendance rules unchanged (cooldown, check-out, duplicate
  prevention) with and without liveness enabled.
- Task: prove the journal envelope, API responses, database schema and audit
  vocabulary are untouched.
- Task: run the full offline suite and record it honestly (the known
  environment-coupled failure from Phase 6 F3 is **not** to be hidden or
  silently fixed as part of Phase 7).
- Task: confirm Docker/deployment compatibility (no new packages, no new device
  requirements, no new volumes) — a static + local-build check, not a redeploy.
- Exit criteria: acceptance matrix filled with evidence labels; every UNTESTED
  item still marked UNTESTED.

**Sequencing:** P7.1 → P7.2 → (owner approval gate) → P7.3 → P7.4 → P7.5 → P7.6.
P7.1 and P7.2 are independent of each other and may run in either order.

---

## 7. Security, privacy and reliability requirements

**PROPOSED requirements** (design, not implementation):

1. **Fail-safe, never fail-open.** Any liveness uncertainty (`UNKNOWN`,
   exception, missing window, missing model, detector error) must yield **no
   attendance event**. There is no "skip liveness" runtime switch other than the
   explicit configuration flag that disables the stage entirely and is visible in
   configuration.
2. **Liveness can only subtract.** It must be impossible for liveness to create,
   resurrect or downgrade a decision: the chain stays
   `quality → liveness → recognition → temporal → attendance`, and the attendance
   engine continues to require `VERIFIED`.
3. **No bypass by configuration drift.** If the stage is enabled but its model or
   inputs are unavailable, the run refuses (typed error / no events) rather than
   proceeding as if live.
4. **No biometric retention.** The liveness stage must not write crops, frames,
   images, embeddings, scores-with-identity or employee IDs to disk, logs, the
   journal or the API. Log lines carry statuses, counters and reasons only —
   matching the existing `TemporalVerifier` privacy contract.
5. **No image persistence.** Buffered frames live in memory for the bounded
   window and are discarded on reset; nothing is written to `data/`.
6. **Model integrity and versioning.** Any future model artifact (A4) must be
   operator-supplied, hash-recorded, versioned and licence-reviewed before use;
   never downloaded at runtime. (Mirrors the YuNet/SFace convention.)
7. **Configuration safety.** All new knobs are validated in `src/config.py`
   (fail-fast, frozen dataclass, documented as provisional).
8. **Predictable resource cleanup.** Bounded windows, no unbounded per-face maps,
   release on interruption, camera release in `finally` (already the pattern).
9. **Camera / recognition / persistence failure handling** stays as today:
   explicit errors, no fabricated frames, no silent success.
10. **Duplicate attendance** semantics remain governed solely by
    `AttendanceEngine`; liveness adds a pre-condition and never touches cooldown
    anchors.
11. **User feedback** for retries is out of scope while there is no UI; console
    lines may report the liveness status without identity, and any real retry
    prompt belongs to a future kiosk milestone.

**Proposed decision flow (design proposal only):**

```text
frame ─┬─ detect ─ no face / multiple faces ─────────────────────► no event
       │
       ├─ quality reject ────────────────────────────────────────► no event
       │
       └─ crop ─ liveness window (bounded, per tracked face)
                     ├─ SPOOF_SUSPECTED → reset window, no entry ─► no event
                     ├─ UNKNOWN (insufficient evidence) ─────────► no event
                     └─ LIVE ─ embed → recognize
                                  ├─ MATCHED ─ temporal ─ VERIFIED ─ attendance
                                  └─ else ─ interrupt streak ────► no event
```

---

## 8. Acceptance criteria proposal

Targets marked **TBD** must be selected *after* P7.1 measurement or P7.4 data
collection — never invented now.

### Liveness

- [ ] Liveness stage is integrated at the proposed point, default-off, with the
      disabled path byte-identical to current behaviour.
- [ ] Exactly three outcomes exist (`LIVE` / `UNKNOWN` / `SPOOF_SUSPECTED`);
      `UNKNOWN` and `SPOOF_SUSPECTED` create no attendance event (proved by test).
- [ ] A spoof-suspected result cannot be converted into `LIVE` by the next frame
      without fresh evidence (explicit reset semantics, proved by test).
- [ ] Retry/recovery behaviour documented; window-emptying and interruption are
      deterministic.
- [ ] No threshold is described as validated; false-accept/false-reject
      **TBD pending dataset validation**, and the report says so.
- [ ] Security limitations (video replay, 3-D masks, hand-held tremor) documented.

### Recognition

- [ ] Existing recognition decisions unchanged when liveness is disabled
      (regression on a fixed frame/vector set).
- [ ] Any alignment change (if proposed under P7.5) is treated as a **feature-space
      migration**: all stored embeddings must be regenerated, and the plan must say
      so explicitly. *(Currently zero embeddings exist, so the migration cost is
      theoretical — but the rule stands.)*
- [ ] `min_similarity` / `min_margin` documented as provisional; any change is
      evidence-backed and recorded.

### Performance

- [ ] Baseline recorded with environment, N, resolution (**P7.1**).
- [ ] Every claimed improvement ships with before/after numbers from the same
      harness on the same machine.
- [ ] Per-stage p50/p95 latency and end-to-end frames/second reported.
- [ ] CPU and peak-memory reported.
- [ ] Absolute targets **TBD pending baseline**; target: no regression in
      recognition decisions while improving the measured stage.
- [ ] No fabricated or extrapolated metric appears in any document.

### Integration

- [ ] Attendance cooldown, check-out and duplicate prevention unchanged
      (existing tests + explicit scenarios with liveness on and off).
- [ ] Attendance journal envelope unchanged (five keys, schema_version 1).
- [ ] API routes, RBAC, audit vocabulary, database schema and frontend unchanged.
- [ ] Failure behaviour validated: camera disconnect, model missing, liveness
      unavailable, attendance write failure.

### Testing

- [ ] Unit tests for the liveness state machine (all statuses, window bounds,
      resets, flag-off path).
- [ ] Mocked-frame / injected-clock tests; no real camera in CI.
- [ ] Regression tests for the pipeline with the stage enabled and disabled.
- [ ] Controlled evaluation on approved data only (see §9).
- [ ] No production data, no real employee biometrics, no destructive fixtures.

### Documentation

- [ ] `ARCHITECTURE.md` decision record for the liveness stage and its limits.
- [ ] Configuration documented in `README.md` / `docs/`.
- [ ] Dependency and model provenance recorded (or explicitly "none added").
- [ ] Limitations section stating what liveness does **not** protect against.
- [ ] Phase 7 status updated only after owner acceptance.

---

## 9. Proposed testing strategy

**Unit (no camera, no model, no data):**

- Liveness state machine: all three statuses, window fill/expiry, reset on
  interruption, insufficient-evidence path, injected clock for frame-rate
  independence.
- Feature computation on synthetic landmark sequences (zero jitter → static,
  bounded jitter → live, single-frame jump → suspect).
- Configuration validation (bounds, invalid types, defaults).
- Privacy: assert no employee ID, crop or embedding reaches logs/disk.

**Component / integration (injected seams that already exist):**

- `run_smoke` with the liveness stage on and off — deterministic, hardware-free.
- `_safe_crop`/quality interaction: liveness receives the same measured box.
- Attendance engine unchanged: same decisions with liveness forced to `LIVE`.

**Regression:**

- Full offline suite at the implementation HEAD; report exact pass/fail/skip
  counts. The Phase 6 F3 failure is expected to persist unless separately fixed —
  it must be reported, not hidden.

**Evaluation data requirements (P7.4):**

- Synthetic sequences (fully deterministic, always allowed).
- Consented, licensed real captures — **requires explicit owner authorisation**;
  a public research dataset may be used only after its licence and terms are
  verified and recorded.
- No employee biometric data from this deployment; no capture during this
  checkpoint.
- Protocol: fixed camera, fixed lighting description, N subjects, both live and
  presentation-attack classes, with the class definitions written down before
  measurement.

**Performance measurement plan:** §5.4. Runs on a recorded/synthetic frame
sequence for reproducibility; live runs are separate and labelled as such.

---

## 10. Dependencies, models and deployment impact

| Candidate | Purpose | Compatibility | Python / platform | CPU/GPU | Deployment impact | Licence / provenance | Maintenance | Downloads weights? | Docker change? | Risk |
|---|---|---|---|---|---|---|---|---|---|---|
| *(none — primary A1+A2)* | Heuristic liveness from existing landmarks and crop statistics | Uses `cv2` + `numpy` already pinned in `requirements.txt` | Same as project (3.14) | CPU only, trivial | **None** | n/a | Low (own code) | No | **No** | Heuristic strength only; no security guarantee |
| Learned liveness ONNX (A4, e.g. a MiniFASNet-family detector via `cv2.dnn`) | Single-frame presentation-attack classifier | Plausible via `cv2.dnn`, **not verified for this OpenCV build** | **Requires verification** | CPU inference cost **unverified** | New operator-supplied model file under `models/` + volume (already mounted) | **Must be verified before adoption** (licence, training data, redistribution terms) | Medium (model updates, versioning) | Must remain operator-supplied | Likely no (artifact only) — **verify** | Unevaluated control; provenance/licence unknown; accuracy on this camera unknown |
| Extra landmark model (e.g. 68/98-point) for blink-based active liveness | Would enable eye-aspect-ratio checks | New artifact + new inference call | **Requires verification** | CPU cost unverified | New model file | **Requires verification** | Medium | Operator-supplied | No | Adds a second model and a UI requirement for the challenge |

**Explicitly not proposed:** installing packages, upgrading OpenCV, adding
`onnxruntime`, pinning new versions, changing `requirements.txt`, Dockerfiles,
Compose files, volumes or environment variables. If a future step needs any of
these, it requires its own authorisation and a deployment re-verification.

---

## 11. Explicit exclusions

Out of Phase 7 scope (each is a separate future milestone if wanted):

- Rebuilding the frontend, or adding a kiosk/camera UI, on-screen liveness
  prompts, or operator retry dialogs (A3 depends on this).
- Rewriting the backend, changing route inventory, RBAC, audit architecture,
  authentication, cookies or the proxy allowlist.
- Changing PostgreSQL schema, migrations or the identity model.
- Adding biometric data (or liveness scores keyed to identity) to PostgreSQL,
  the audit journal or the attendance journal.
- Changing the attendance event format, cooldown semantics or journal envelope.
- Replacing YuNet/SFace wholesale, or adopting a different recognition
  architecture.
- Cloud biometric processing, multi-tenant work, external APIs.
- GPU support, multi-camera, depth/IR hardware, production hardware procurement.
- Fixing the Phase 6 accepted findings (residual sessions, logout replay,
  the environment-coupled test, non-Admin RBAC runtime, attendance lifecycle,
  biometric end-to-end) — these stay **accepted findings** and are not silently
  absorbed into Phase 7. The environment-coupled test may be fixed only in a
  separately authorised change.
- Multi-face/queue processing (would require changing product intent, the
  single-face policy and the attendance semantics).

---

## 12. Risks to this plan

| Risk | Impact | Mitigation |
|---|---|---|
| Micro-motion heuristics may not separate live faces from hand-held photos | False sense of security; wasted milestone | P7.4 validity check gated before P7.5; document limitations; keep A4 as fallback |
| No model artifacts exist, so nothing recognition-related is currently exercisable | Liveness can be validated only in a synthetic/replay harness | Keep liveness dependent on landmarks/geometry only, not on SFace |
| Temporal state is frame-count based and fps-dependent | Liveness windows could behave inconsistently across machines | Design windows in seconds; measure at P7.1 |
| Caching (O1) risks recognising deactivated employees | Security regression | Explicit invalidation + tests; fail-closed on stale/unknown |
| Optimization could silently reduce recognition recall | Attendance misses | Fixed decision-set comparison before/after every optimization |
| Single shared `TemporalVerifier` in `run_live` | Two faces alternate and always interrupt | Out of scope unless multi-face is authorised; document the limitation |
| Threshold calibration remains unvalidated from Phase 1/2 | Any accuracy claim is unsupportable | No accuracy claims in Phase 7; only structural/behavioural evidence |

---

## 13. What must happen before implementation is authorised

1. Owner review of this document: accept, amend or reject the proposed scope.
2. Explicit confirmation of the **primary approach** (A1+A2 heuristics) and of the
   decision to defer A4 unless a model and dataset are approved.
3. Explicit authorisation for **P7.1 only** (measurement harness, no behaviour
   change) as the first implementation step — or for P7.1+P7.2 if design work is
   wanted in the same pass.
4. A decision on evaluation data: synthetic only, or a specific licensed dataset.
5. Confirmation that the accepted Phase 6 findings remain untouched.

Until then: **PHASE 7 — UNLOCKED — PLANNING ONLY — NOT STARTED.**

---

## 14. P7.1 baseline results (recorded after this plan)

P7.1 (baseline measurement) was authorized and completed after this plan was
written. Measurements and the full methodology are in
[PHASE7_1_CV_BASELINE_REPORT.md](PHASE7_1_CV_BASELINE_REPORT.md); the harness is
`tools/benchmark_cv_pipeline.py`.

Headline measured numbers (p50, reference machine — Intel i5-6300U, OpenCV 5.0.0,
CPU only, synthetic face-free input):

| Stage | Measured p50 |
|---|---|
| `detect()` 1280×720 (YuNet) | **141 ms** |
| `detect()` 640×360 | 35–42 ms |
| `assess_face()` 240×240 | 0.6–0.9 ms |
| `_safe_crop()` | 0.01 ms |
| `embed()` (SFace) | **41 ms** |
| `recognize()` N=1 / 10 / 100 | **42 / 69 / 361 ms** |
| cosine-only, N=100 | 0.003–0.007 ms |
| temporal update | ≈5 µs |
| end-to-end per frame (detection excluded, N=1) | 48–51 ms (≈20 fps) |

This **confirms and quantifies** the plan's hypotheses:

- **§5 O1 (caching) is now evidence-backed**: 4 file opens per candidate (400 per
  call at N=100), ≈3.2 ms marginal cost per candidate, with cosine at ≈0.08 % of
  that cost, and ≈81 ms of the N=100 call inside `list_employee_ids()`.
- **New high-priority candidate O6 (detection resolution)**: detection is the
  single largest per-frame stage (141 ms vs ≈4× less at 640×360), ranking above
the plan's original order; it needs labelled face data before adoption because
small-face recall is unmeasurable today.
- **O3/O4 are confirmed negligible** (crop 0.01 ms; duplicate gray conversion
  0.037 ms) and should not be prioritised.
- **Liveness budget**: a landmark-based liveness gate adds well under 1 ms per
  frame, so liveness itself is not a performance risk; the pipeline's cost is
  detection and per-candidate I/O.

P7.1 changed no application behaviour and implemented none of these candidates.
Status remains: Phase 7 in progress — baseline measurement stage; P7.2 not
started.
