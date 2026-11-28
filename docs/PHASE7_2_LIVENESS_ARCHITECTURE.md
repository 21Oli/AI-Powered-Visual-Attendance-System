# Phase 7.2 — Liveness Architecture and Decision Contract

**Checkpoint:** P7.2 — Liveness Architecture & Decision Contract
**Phase:** Phase 7 — Advanced Liveness & Optimization
**Date:** 2026-11-28
**Status:** ARCHITECTURE — accepted with findings; **implemented in P7.3**
**Implementation authorization:** granted separately, for P7.3 only (this design, no redesign)
**Implementation record:** [docs/PHASE7_3_LIVENESS_IMPLEMENTATION_REPORT.md](PHASE7_3_LIVENESS_IMPLEMENTATION_REPORT.md)

**Implementation note (added 2026-11-28, P7.3).** The design below was implemented
as specified. Five deliberate deviations are recorded in the implementation
report §9.1: the order inside one frame (recognize, then observe, so the
observation carries that frame's recognition outcome for the §10.3 identity
rule); a public `LivenessState` enum instead of `LivenessStatus \| None`; a
`record_rejected_frame()` convenience; a temporal-verifier reset on every *new*
window (implementing §10.4's membership rule); and `landmark_box_slack` as an
explicit configuration field implied by §5.1. The text below is otherwise
unchanged, and every threshold in §15 remains `TBD`.

This document specifies what a future basic presentation-attack-resistance stage
should be, what it must never be allowed to do, and exactly how it would be
wired into the existing pipeline. It contains no executable liveness code.
(It did not when written; the P7.3 implementation lives in `src/liveness.py` and
is reported separately.)

Related documents:

- [docs/PHASE7_ADVANCED_LIVENESS_OPTIMIZATION_PLAN.md](PHASE7_ADVANCED_LIVENESS_OPTIMIZATION_PLAN.md) — the pre-Phase-7 proposal (plan).
- [docs/PHASE7_1_CV_BASELINE_REPORT.md](PHASE7_1_CV_BASELINE_REPORT.md) — the accepted baseline measurement (P7.1).

Evidence labels used throughout: `SOURCE-VERIFIED` (read directly in the current
working tree), `TEST-VERIFIED` (asserted by an existing offline test),
`PREVIOUSLY-REPORTED` (asserted by an earlier accepted document, not re-derived
here), `INFERRED` (reasoned from verified facts, not directly observed),
`NOT-VERIFIED` (explicitly unknown).

---

## 1. Scope of this checkpoint

**Authorized:** read-only source/test/config inspection, architecture
comparison, contracts, state machines, pseudocode and thresholds *tables* in
documentation, and status reconciliation in `PROJECT_PLAN.md` /
`DEVELOPMENT_STATUS.md`.

**Not authorized and not performed:** any change under `src/`, `tests/`,
`frontend/`, `migrations/`, Docker files, `.env`, `requirements.txt`, any model
or dataset download, any camera access, any enrollment/recognition against real
employee data, any attendance/audit/DB write, any Git write, any optimization,
and any liveness implementation (P7.3).

**Stop condition:** this checkpoint ends at the architecture. P7.3 is not
started, the next checkpoint prompt is not generated, and no optimization work
(including O1 and O6) is begun.

---

## 2. Preflight and Git baseline

### 2.1 Git baseline — `SOURCE-VERIFIED` (measured at the start of this checkpoint)

| Item | Value |
|---|---|
| Branch | `main` |
| HEAD | `a5bc1299a86a34760829b82f8d906c14676677fd` |
| HEAD subject | `Add Final employee-lifecycle probe for strict observation layer` |
| Modified (tracked) | `DEVELOPMENT_STATUS.md`, `PROJECT_PLAN.md` |
| Untracked | `docs/PHASE7_1_CV_BASELINE_REPORT.md`, `docs/PHASE7_ADVANCED_LIVENESS_OPTIMIZATION_PLAN.md`, `tools/benchmark_cv_pipeline.py`, `tmp/p7_1_benchmark/` |
| Diffstat vs HEAD (preflight) | `2 files changed, 51 insertions(+), 21 deletions(-)`; by path, `DEVELOPMENT_STATUS.md` 45 changed lines and `PROJECT_PLAN.md` 27 changed lines (both from the P7.1 status reconciliation) |

**Comparison with the accepted P7.1 baseline:** identical commit, identical
branch, identical set of modified and untracked paths. No new source, test,
config, Docker, migration or frontend change has appeared between P7.1 and this
checkpoint. The two modified docs are the P7.1 status reconciliation; the four
untracked paths are the P7.1 deliverables. All were preserved untouched by this
checkpoint (verified again in §20 and the checkpoint report §L).

### 2.2 Environment — `SOURCE-VERIFIED`

Windows 10 (19045), Intel Core i5-6300U @ 2.40 GHz, 4 logical CPUs, 7.88 GiB RAM,
Python 3.14.7 (CPython, MSC v.1944), OpenCV 5.0.0 (DNN), NumPy 2.5.3, CPU only.
Operator-supplied models present on this host: `models/yunet.onnx`
(232,589 B, 2026-10-10) and `models/sface.onnx` (38,696,353 B, 2026-10-14). The
deployment container has **no** model artifacts (`PREVIOUSLY-REPORTED`, Phase 6
and P7.1 §5), so liveness is not exercisable in the deployed environment today.

### 2.3 Files inspected for this checkpoint — `SOURCE-VERIFIED`

`src/camera.py`, `src/face_detection.py`, `src/quality.py`,
`src/face_embedding.py`, `src/face_recognition.py`,
`src/temporal_verification.py`, `src/attendance.py`, `src/config.py`,
`src/integration_demo.py` (`run_live`, `_safe_crop`, `_synthetic_frame`,
`_demo_detection`), `src/embedding_storage.py` (via the P7.1 map and
`recognize()` call sites), `src/unknown_face_handler.py` (referenced, not
re-derived), plus `tests/test_face_detection.py`, `tests/test_quality.py`,
`tests/test_face_embedding.py`, `tests/test_face_recognition.py`,
`tests/test_temporal_verification.py`, `tests/test_attendance_engine.py`,
`tests/test_unknown_face_handler.py` (existence and naming confirmed; contents
consulted only where cited below).

Liveness-absence re-check: a repository-wide case-insensitive search for
`liveness|spoof|anti-spoof|presentation attack` returns **no liveness code**.
Every hit is either (a) the `/health` endpoint's process-liveness claim,
(b) a docstring stating liveness is out of scope, or (c) prior documentation
stating no liveness exists. `src/enrollment.py`, `src/face_recognition.py`,
`src/face_embedding.py` and `src/integration_demo.py` each say so explicitly.
**`SOURCE-VERIFIED`: the liveness capability is absent — not implemented, not
stubbed, not configured, not tested.**

---

## 3. Existing architecture, verified from source

### 3.1 Actual execution flow (`src/integration_demo.py::run_live`) — `SOURCE-VERIFIED`

```text
while True:
    ok, frame = camera.read_frame()                     # no timestamp returned
    detections = detector.detect(frame)                 # full-frame YuNet pass
    policy = assessor.assess_frame_faces(detections)    # NO_FACES / MULTIPLE_FACES
    if policy is not None or not detections:
        print(...)                                      # verifier NOT touched
        continue                                        # no reset, no interruption
    detection = detections[0]                           # first face only
    quality = assessor.assess_face(frame, detection)
    if quality.decision is not ACCEPT: print(...); continue
    crop = _safe_crop(frame, quality.box)               # bbox slice + .copy()
    recognition = recognizer.recognize(crop)            # embeds internally
    if recognition.status is MATCHED:
        verification = verifier.update(recognition)
        if verification.status is VERIFIED:
            decision = attendance.update(verification)  # or durable_service.process
    else:
        verification = verifier.update(recognition)     # interrupts streak
```

### 3.2 Verified facts that constrain any liveness design

| # | Fact | Evidence | Consequence for liveness |
|---|---|---|---|
| 1 | **No frame timestamps exist anywhere in the CV path.** `CameraService.read_frame()` returns `(bool, frame)`; `CAP_PROP_POS_MSEC` is never read; `CameraConfig.target_fps` is advisory and `_apply_framing()` only sets width/height | `src/camera.py`, `src/config.py` — `SOURCE-VERIFIED` | A time-based liveness window needs a clock injected at the *observation* boundary (§8). No existing component can supply frame time. |
| 2 | **`TemporalVerifier.update()` accepts only a `RecognitionResult`** — no timestamp, no frame index, no track id | `src/temporal_verification.py` — `SOURCE-VERIFIED` | Time cannot be smuggled in through the existing verifier; liveness must own its own clock and window. |
| 3 | **`TemporalVerifier.reset()` exists but has zero call sites in `src/`** (repository-wide search for `.reset()` in `src/` returns no match) | `SOURCE-VERIFIED` | Face disappearance, multi-face frames and camera gaps currently *do not* invalidate a streak. Liveness must not inherit this laxness; the orchestration must call `reset()` (§10, §11). |
| 4 | **Landmarks are integer-quantized and optional.** `FaceDetection.landmarks` is `tuple[tuple[int,int], ...] \| None`, exactly 5 points in YuNet order (subject-right eye, subject-left eye, nose tip, mouth-right, mouth-left), populated only when the backend row has ≥15 columns and all 10 values are finite; non-finite landmarks are dropped while the box is kept. Landmarks may fall outside the box | `src/face_detection.py` — `SOURCE-VERIFIED` | Sub-pixel jitter is quantized away. Motion measurement resolves at **1 px** only. A missing landmark set is a normal, expected condition, not an error. |
| 5 | **Detection runs on the full 1280×720 frame** with `setInputSize(frame_w, frame_h)` on every call; `detection_confidence=0.5` at construction | `src/face_detection.py` — `SOURCE-VERIFIED`; latency 141 ms `PREVIOUSLY-REPORTED` P7.1 | Liveness must reuse *this* detection pass. A second detector call would add ≈141 ms per observation and is rejected in §14/§18. |
| 6 | **Only `detections[0]` is used**, after `assess_frame_faces()` rejects >1 face (`require_single_face=True`) | `src/quality.py`, `src/integration_demo.py` — `SOURCE-VERIFIED` | Liveness observes exactly one face per accepted frame; a >1-face frame is an invalidating event, not a face-selection problem. |
| 7 | **Quality gate order** is `OUT_OF_FRAME → TOO_SMALL → NO_LANDMARKS/POSE → BLUR → TOO_DARK → TOO_BRIGHT`; pose uses the nose-tip offset from the eye midpoint normalized by box size, with `pose_yaw_tolerance=0.15`, `pose_pitch_tolerance=0.35`, `pose_policy="optional"` (no landmarks ⇒ check skipped, metrics `None`) | `src/quality.py`, `src/config.py` — `SOURCE-VERIFIED` | Liveness receives only quality-accepted faces. A quality-rejected frame is *missing evidence*, never spoof evidence. The pose proxy is already a landmark-derived structural signal — relevant to A1. |
| 8 | **`recognize(crop)` embeds internally** (`FaceRecognitionService` owns the embedder); the live loop never calls `embed()` separately. Recognition reads + re-validates every eligible candidate's manifest and record per call (4 file opens per candidate, measured) | `src/face_recognition.py`, P7.1 — `SOURCE-VERIFIED` / `PREVIOUSLY-REPORTED` | Liveness must not add candidate enumeration or storage reads, and must not duplicate embedding. |
| 9 | **Attendance authorizes only `VERIFIED`**, applies an injectable monotonic cooldown, and is the *sole* duplicate-suppression authority. `operator_checkout()` is a separate, explicitly non-biometric path | `src/attendance.py` — `SOURCE-VERIFIED` | Liveness may only be an additional pre-condition on the biometric path. It must not touch anchors, the operator path, or the journal. |
| 10 | **The live loop is strictly sequential and single-threaded** — no sampling, no worker, no overlap | `src/integration_demo.py` — `SOURCE-VERIFIED` | Per-observation liveness cost adds directly to the frame period. It must be O(1) arithmetic, not pixel work. |
| 11 | **No `/health` coupling.** `GET /health` is a process-liveness probe with no camera/recognition awareness | `src/api.py` — `SOURCE-VERIFIED` | Name collision only: "liveness" in this document means presentation-attack resistance, never process health. Keep them lexically distinct in code (`LivenessStatus` vs health). |
| 12 | **Configuration is frozen dataclasses validated in `__post_init__`** | `src/config.py` — `SOURCE-VERIFIED` | A future `LivenessConfig` must follow the same convention; no env-var knobs, no mutable globals. |

### 3.3 Architectural facts that do **not** exist (verified absent)

- No face tracking: no IoU/centroid tracker, no per-face verifier instances; the
  live loop instantiates **one** `TemporalVerifier` and shares it across whatever
  face is present. `SOURCE-VERIFIED`.
- No frame sampling, rate limiting, or FPS measurement. `SOURCE-VERIFIED`.
- No caching of embeddings/manifests. `SOURCE-VERIFIED` (P7.1 measured the cost).
- No instrumentation (`perf_counter`, frame counter) in the CV loop.
  `SOURCE-VERIFIED`.
- No acknowledgement that faces move: no motion, jitter, or stability metric of
  any kind exists today. `SOURCE-VERIFIED`.

### 3.4 Two structural defects this design must not reproduce

**D-1 — the streak survives face disappearance.** Because `no faces` and
`multiple faces` frames `continue` without touching the verifier and nothing
calls `reset()`, a streak accumulated for one face persists while the face is
gone and can be continued by a *different* face that later produces `MATCHED`
for the same employee ID. Mitigation in this design: liveness owns a track
identity and the orchestration resets the verifier on every invalidating event
(§10, §11). **`INFERRED` from verified control flow** (no test asserts the
cross-face case).

**D-2 — the window is frame-count, not time.** `min_consistent_frames = 3` means
≈100 ms at 30 fps but ≈1 s at 3 fps, and `window_frames = 10` bounds evidence by
count, not duration. Liveness must not adopt frame counts (§8). Fixing the
verifier itself is **out of scope** for P7.2 and would require its own
authorization and its own regression evidence.

---

## 4. Threat model

### 4.1 Vocabulary — what each layer is and is not

| Layer | Question it answers | What it does **not** establish |
|---|---|---|
| Face detection | "Are there face-like regions here?" | Who, or whether the region is a real face |
| Face recognition | "Does this crop's embedding match an enrolled template?" | That the crop came from a live person |
| Temporal consistency | "Was the same identity reported repeatedly?" | Anything about presentation; a video replay satisfies it trivially |
| Motion detection | "Did the observed geometry change over time?" | That the change came from a 3-D face rather than a moving display or a hand |
| **Basic presentation-attack resistance (this design)** | "Is the observed sequence inconsistent with a live face, on cheap geometric grounds?" | Genuineness. It is a deterrent, not a proof. |
| Robust biometric liveness / PAD | "Is this presentation genuine, with measured attack-detection error rates?" | Requires a trained model plus an evaluation protocol and labelled attack data |

**The system must never be described as secure against replay attacks because it
checks facial movement.** A2 measures geometry change; a replayed video is
geometry change. Motion is a *filter against still images*, nothing more.

### 4.2 Attack classes and the design's honest position

| ID | Attack | Description | Design's classification |
|---|---|---|---|
| **P1** | Printed photograph | Static print held in front of the camera | `MAY DETECT` — only for a *rigidly still* print, and only as `SPOOF`; a hand-held print with natural tremor is `NOT RELIABLY DETECTABLE` |
| **P2** | Static image on phone/tablet | Photo displayed on a screen | `MAY DETECT` — same condition as P1; screen refresh, glare and hand tremor usually defeat A2 |
| **P3** | Replayed video | Prerecorded video of a genuine person, with natural head motion | **`NOT RELIABLY DETECTABLE`** — the observation is quantitatively indistinguishable from a live face on 5 integer landmarks + a box |
| **P4** | Moved still image | Print/display translated, tilted, rotated by hand to fake motion | **`NOT RELIABLY DETECTABLE`** — the geometry *does* move, and A2 has no way to attribute motion to a 3-D source |
| **P5** | Poor capture conditions | Low light, blur, occlusion, noise, low fps, dropped frames, unstable detection, partial face | `OUT OF SCOPE` as an attack; treated as **`UNKNOWN`** (a capture-validity problem), never as `SPOOF` |
| — | 3-D mask / silicone | Physical 3-D presentation | `NOT RELIABLY DETECTABLE` |
| — | Camera-loop injection / virtual camera | Software feeds synthetic frames | `OUT OF SCOPE` — no OS-level device attestation exists |

**Explicit non-claim:** P1/P2 "MAY DETECT" means only that a perfectly static
presentation *can* be labelled `SPOOF` under the strict staticness rule (§7.3).
It is not a false-accept rate, and no such rate may be quoted until an
authorized evaluation exists (§17).

### 4.3 Consequences the owner must weigh

1. **Security gain is narrow**: it raises the cost of the *casual still-photo*
   attack and nothing else, at the cost of latency and false rejections.
2. **The main availability risk is a genuine, motionless user.** A person
   sitting perfectly still (a common kiosk behaviour) can satisfy the staticness
   rule and receive `SPOOF`. Framing must therefore treat `SPOOF` as "retry, move
   naturally", not as an accusation. FRR is **unmeasured**.
3. **Fail-closed is the only defensible default**: `UNKNOWN` blocks attendance
   exactly like `SPOOF` (§7.4), so the stage's *failure modes* are safe even
   where its *detection* is weak.
4. **Operational honesty**: the operator path (`operator_checkout`) remains the
   documented recourse when the camera path cannot establish liveness.

---

## 5. Candidate approaches, evaluated against the current source

### 5.1 A1 — single-frame structural plausibility (recommended, **narrowed**)

Signals genuinely available from the current source, with no new dependency and
no new inference:

| Signal | Actually available? | Source | Usable as |
|---|---|---|---|
| Bounding box | yes | `FaceDetection.x/y/width/height` | Plausibility (aspect ratio band, minimum size, frame containment) |
| Detector confidence | yes — row's last column, in `[0,1]`, threshold 0.5 | `FaceDetection.confidence` | Weak plausibility floor only. It is a detector score, **not** a probability of liveness |
| 5 landmarks | yes, when present (often absent) | `FaceDetection.landmarks` | Landmark-consistency geometry (see below) |
| Face size | yes | box | A size floor for measurement resolution: at 80 px inter-ocular distance is ~25 px, so 1 px quantization is ~4 % noise |
| Blur / brightness | yes, already computed by the quality gate | `FaceQuality.sharpness/brightness` | Already used upstream; **not re-computed** by liveness |
| Landmark/box consistency | yes, by construction | landmarks + box | Structural check: inter-ocular distance vs box width, eye-line tilt, nose/mouth vertical ordering, all 5 points inside a bounded multiple of the box |

**Deliberate narrowing (disagreement with the plan's A1 wording).** The plan
lists moiré/spectral analysis, specular-highlight detection and edge/bleed
statistics under A1. This design **excludes them from any first
implementation**, because:

- they require pixel statistics whose decision thresholds are device-, print-,
  lighting- and screen-dependent;
- nothing in this repository can validate them (no attack data, no consented
  captures, `P7.1` measured latency only, accuracy explicitly not measured);
- an unvalidatable texture heuristic is exactly the kind of control that creates
  a false sense of security while producing unbounded false rejections.

So A1 here means **structural plausibility of the geometry the pipeline already
produces** — cheap, deterministic, unit-testable, and honest about its power
(near zero against a competent attacker).

**Why A1 can never authorize attendance alone:** none of these signals is
evidence about a *presentation*. A printed photo has a valid box, five valid
landmarks and a high detector score. A1 is a *sanity and measurement-validity*
layer: it prevents nonsense geometry from being treated as motion evidence, and
it guards the temporal stage's inputs. Its only legitimate decision power is to
produce `UNKNOWN` (unusable/inconsistent geometry).

### 5.2 A2 — temporal geometric variation (recommended, primary)

What the existing data can and cannot support:

| Measurement | Feasible with 5 int landmarks + box? | Notes |
|---|---|---|
| Landmark translation across frames | yes | Quantized to 1 px; must be normalized by face size |
| Box translation / scale change | yes | Box is also int, clamped, and detector-rounded |
| Inter-landmark distance change (e.g. inter-ocular) | yes | A proxy for scale/depth change; noisy |
| Eye-line tilt change | yes | `atan2` over the eye pair; sensitive to quantization at small faces |
| Landmark **relative** configuration change (shape vs rigid transform) | weak | With 5 points and ±1 px quantization, a rigid-transform residual is dominated by noise. `NOT RELIABLY MEASURABLE` at small face sizes |
| Statistical micro-jitter (variance over a window) | yes — this is the usable signal | A still print yields a near-degenerate distribution; a live face yields quantized dithering |
| Rotation/pose beyond the eye-line tilt | no | No yaw/pitch angles exist; the quality pose proxy is a 2-D offset ratio, not a pose |
| Blink / eye aspect ratio | **no** | Requires eyelid points; YuNet emits none. `NOT POSSIBLE` |

**Honest statement of A2's power:** the usable discriminator is *whether the
observed geometry exhibits any variation at all over a bounded time span*, at a
resolution of 1 px per landmark. That separates a perfectly rigid presentation
from a moving one. It does **not** separate a live face from a replayed video, a
moving photo, or a 3-D mask, all of which vary.

**Therefore the design's positive path is weaker than its negative path:** A2 can
occasionally and conservatively say "this was too still to be a face"
(`SPOOF`), and it can say "I lack enough valid observations" (`UNKNOWN`), but a
`LIVE` result means only *"this sequence was variable and consistent enough to be
treated as a face observation"* — never "genuine".

### 5.3 A3 — active challenge-response (deferred)

- Requires a prompt/feedback surface. Today the only UI is a console line and an
  optional OpenCV window (`_OpenCvWindow`); the dashboard has no camera path.
  A challenge therefore implies new kiosk/frontend work — a separate milestone.
- Blink is impossible (no eyelid landmarks). "Turn left / look right" is
  measurable only through the crude eye-midpoint/nose-offset ratio already used
  by the quality pose proxy, which cannot distinguish head rotation from facial
  shape variation (`src/quality.py` documents this).
- Predictable challenges are replayable: a video that performs the commanded
  motion passes. Randomization helps only against static media.
- Accessibility cost: users with restricted mobility cannot perform commands,
  and the system has no alternative authorization path in the camera flow.

**Verdict: `DEFERRED`.** Not implementable in P7.3 without new UI, and not
honest as a security improvement today.

### 5.4 A4 — learned liveness classifier (deferred, conditional)

Open questions that must be answered *before* adoption, none of which can be
answered now: model provenance and licence compatibility (the project ships only
Apache-2.0-compatible artifacts and never downloads at runtime); training-set
provenance and consent; generalization across lighting, cameras, skin tones,
ages and environments; CPU latency on a 2-core container; ONNX integration via
`cv2.dnn` (already used) versus a new runtime (**not** permitted without
dependency review); artifact integrity (hash, version, operator-supplied path,
mirroring `models/yunet.onnx`); FAR/FRR on *this* deployment; image-size and
memory impact.

**Verdict: `DEFERRED` — requires its own authorization, artifact review,
evaluation protocol and dataset.**

### 5.5 A5 — depth / IR / stereo (out of scope)

Requires new hardware (depth or IR camera), new device access in Docker, new
calibration, and it breaks the single-RGB-webcam deployment that Phase 6
accepted. **`OUT OF SCOPE`** for Phase 7.

### 5.6 Summary

| Approach | New dependency | New model | Measurable today | Honest security value | Verdict |
|---|---|---|---|---|---|
| A1 (narrowed structural) | none | none | yes (synthetic geometry) | near zero alone | **include as a validity gate** |
| A2 (temporal variation) | none | none | yes (synthetic sequences) | narrow, static-presentation only | **primary** |
| A3 challenge | none | none | no (no UI) | moderate, replayable | defer |
| A4 learned PAD | likely | yes | no (no data/model) | potentially meaningful | defer |
| A5 depth/IR | hardware | maybe | no | strongest | out of scope |

**Recommendation: A1(narrowed) + A2 as a single fail-closed stage — the same
primary choice the plan proposed, with A1's texture heuristics explicitly
removed and with the sequencing revised (§6.2).**

---

## 6. Recommended architecture

### 6.1 Where the stage sits

```text
CameraService.read_frame()                        (existing)
        │  frame (no timestamp)
        ▼
FaceDetector.detect(frame)                        (existing, 141 ms @1280×720)
        │  detections[0] (single-face policy)
        ▼
FaceQualityAssessor.assess_face(frame, det)       (existing, 0.6–0.9 ms)
        │  quality.box  (ACCEPT only)
        ├──────────────────────────────────────────────────────────┐
        ▼                                                          │
LivenessService.observe(observation)   ◄── NEW (O(1), no pixels)   │
        │  LivenessResult(LIVE | SPOOF | UNKNOWN)                  │
        ▼                                                          ▼
FaceRecognitionService.recognize(crop)            (existing, 41 ms + I/O)
        │  RecognitionResult
        ▼
TemporalVerifier.update(recognition)              (existing, frame-count)
        │  TemporalVerificationResult(VERIFIED)
        ▼
  ┌─────────────────────────────────────────┐
  │ Authorization gate (orchestrator, NEW)  │  requires:
  │   liveness.status is LIVE               │   • LIVE
  │   AND temporal.status is VERIFIED       │   • VERIFIED
  │   AND same track / identity stable      │   • consistent binding
  └─────────────────────────────────────────┘
        │ (all three)                         │ (any failure)
        ▼                                     ▼
AttendanceEngine.update(verification)      no call at all
        │
        ▼
AttendanceEventStore / durable service     (unchanged, schema untouched)
```

### 6.2 Sequencing: interleaved, not "liveness-then-recognize" (revised from the plan)

The plan proposed `quality → liveness → recognition`, i.e. recognition starts
only after liveness returns `LIVE`. Evaluated against the source, that ordering
has two costs and one benefit:

| Ordering | Time to first event | Wasted inference | Identity bound to live frames? | Verdict |
|---|---|---|---|---|
| **Sequential** (plan): wait for `LIVE`, then recognize | `window + 3 × frame_period` ≈ 2.0 s + ~0.15 s (with a 2 s window) | none | yes | workable but slower |
| **Interleaved** (recommended): observe + recognize every accepted frame; authorize only on `LIVE ∧ VERIFIED` | `max(window, 3 × frame_period)` ≈ 2.0 s | SFace runs on frames that may later prove spoofed (41 ms + I/O each, in memory only) | yes, **if** the temporal streak is required to lie inside the window | **recommended** |
| **Post-hoc veto**: authorize on `VERIFIED`, then check liveness | same as interleaved | same | no — a `VERIFIED` from before the window could stand | rejected (weakest binding) |

**Recommendation: interleaved, with an explicit membership rule** — attendance
authorization requires that the `VERIFIED` streak's evidence frames are a subset
of the frames observed by the *same* liveness window that returned `LIVE` (§10.4).
This is strictly stronger than the plan's ordering in identity binding and no
weaker in security, while being faster, and it preserves both existing
components unmodified: the orchestrator feeds `TemporalVerifier` normally and
calls `reset()` whenever liveness invalidates the window.

Rejected alternative — "recognize only after `LIVE`, then a fresh 3-frame
window": strongest binding, but latency ≈ window + 3 frames *and* the operator
sees a face-recognition delay after an already-long wait. Not worth it.

### 6.3 The eight design questions, answered

1. **Before or after recognition?** *Interleaved* (concurrent per frame), with
   the authorization gate after both. Recognition is never *blocked* by liveness,
   and liveness is never *informed* by identity.
2. **Concurrent or sequential?** Sequential within the single-threaded loop
   (observe → recognize in the same iteration). No threading: the loop has none,
   ordering matters for temporal state, and P7.1 measured CPU at 217–222 %, so a
   worker would contend rather than help.
3. **May recognition identify a face that fails liveness?** It may *compute* a
   provisional result — the computation is unavoidable in interleaved mode — but
   a non-`LIVE` window must **never authorize**, and the orchestrator must
   `reset()` the verifier so no pre-failure streak can be reused.
4. **Must identity stay consistent across the window?** Yes. At most one
   `MATCHED` employee ID may appear inside a window; a change of matched ID
   invalidates the window and the streak (§10.3).
5. **How is temporal evidence shared with `TemporalVerifier`?** Not shared —
   *coupled by the orchestrator only*. Two independent states (liveness window,
   verifier streak) linked by two rules: (a) authorize only when both are
   positive; (b) `reset()` the verifier on every liveness invalidation. Neither
   module imports the other (no new inter-module dependency; the existing import
   direction `attendance → temporal → recognition` is unchanged).
6. **Separate service/component?** A separate **in-process component**
   (`src/liveness.py`), stateless per construction, stateful per track instance.
   Not a network service, not a thread, not a process: it has no I/O, no camera,
   no model, and a per-observation cost in microseconds; process isolation would
   add failure modes and deployment change with no benefit.
7. **How is attendance isolated from incomplete liveness?** `AttendanceEngine`
   is only ever *called* with a `TemporalVerificationResult` that the gate has
   already admitted. Liveness cannot construct, mutate or downgrade attendance
   state, and it never receives an `AttendanceDecision`. Missing liveness ⇒ no
   call ⇒ no event (§12.4).
8. **How is it added without changing the journal?** The journal's five-key
   envelope and `schema_version` are untouched: liveness has no persistence and
   no field in any event. Liveness evidence is ephemeral by contract (§13).

### 6.4 Why this shape is the smallest honest one

- No new dependency, no new model artifact, no new deployment requirement.
- Reuses the landmarks and box the detector already emits → **zero** additional
  detector calls, zero additional pixels touched.
- Deterministic and unit-testable from synthetic landmark sequences (no biometric
  data, no camera).
- Fail-closed by construction: the gate is an *and*, and its default is closed.

---

## 7. Decision contract

### 7.1 Proposed module types (design only — not written)

```python
class LivenessStatus(Enum):
    LIVE = "live"
    SPOOF = "spoof"
    UNKNOWN = "unknown"

@dataclass(frozen=True)
class LivenessResult:
    status: LivenessStatus
    reason_code: str                 # stable machine code, see 7.5
    observations: int                # valid observations in the window
    window_span_s: float             # decided_at - first_observation_at (>= 0)
    track_id: int                    # opaque per-window counter, not an identity
    decided_at: float                # monotonic seconds, injected clock
```

**Deliberately absent fields, with reasons:**

- `confidence` / `score` — a heuristic staticness ratio is **not** a calibrated
  probability. Shipping a number invites threshold misuse and false precision.
  Omitted, not deferred.
- `identity_binding: employee_id` — liveness must not receive or emit biometric
  identity (§10.1). `track_id` is an opaque integer that only correlates a
  result with a window; it carries no identity and is not persisted.
- Any landmarks, boxes, pixels, vectors, crops, frame references, or employee
  IDs — none may cross the boundary (§13).

### 7.2 `LIVE`

*Meaning:* the current observation window accumulated sufficient valid,
internally consistent evidence to pass the configured basic liveness checks.

Required simultaneously:

- **Fresh evidence only** — the window's observations belong to this window
  (since its `reset`), each from an accepted, single-face, quality-passing frame.
- **Valid sequence** — monotonic timestamps, no gap beyond the maximum, no
  identity change, no track violation, no missing-landmark frame inside the
  window that invalidated it.
- **Sufficient observations** — `≥ min_observations`.
- **Valid window** — `min_window_s ≤ window_span_s ≤ max_window_s`.
- **No invalidating event** and **no unresolved state** (§11).
- **Thresholds satisfied** — variation is neither below the static floor (that
  would be `SPOOF`) nor above the excessive-motion ceiling (`UNKNOWN`).

**`LIVE` does not mean genuine, spoof-proof, or identity-verified.** It means
"this sequence was usable and adequately variable". Attendance additionally
requires `VERIFIED` from the temporal stage.

### 7.3 `SPOOF`

*Meaning:* the observed sequence contains positive evidence meeting **one**
defined rejection condition.

Version 1 defines exactly **one** `SPOOF` condition:

> **`STATIC_SEQUENCE`** — a *complete* window (`≥ min_observations`,
> `window_span_s ≥ min_window_s`, geometry continuously bound to one track, no
> invalidating event) in which the **maximum** observed landmark/box displacement
> falls below the strict static tolerance for the entire span, while landmark
> geometry remained structurally plausible.

Rationale: this is the only condition where the evidence is *positively
inconsistent* with a live face observation on the available signals. It is
deliberately narrow:

- A hand-held print (tremor) does **not** trigger it → the sequence is variable →
  `LIVE`. Documented limitation, not a bug.
- A replayed video does **not** trigger it → `LIVE`.
- A genuine motionless user **may** trigger it → false rejection. Accepted
  trade-off pending FRR measurement; the user prompt is "retry, move naturally",
  never an accusation.

**Everything else that looks suspicious is `UNKNOWN`, not `SPOOF`.** In
particular `EXCESSIVE_MOTION`, `IMPLAUSIBLE_GEOMETRY`, `LOW_OBSERVATION_RATE`,
blur, occlusion, low light, dropped frames and camera stalls are capture-validity
problems. Classifying them as `SPOOF` would be inventing evidence and would
punish ordinary users (§11.3).

### 7.4 `UNKNOWN`

*Meaning:* insufficient, invalid, incomplete, inconsistent, ambiguous, or
unusable evidence. Exactly the cases enumerated by the brief — insufficient
observations, timeout, face lost, identity changed, quality failure, missing
landmarks, invalid sequence, excessive dropped frames, unreliable timing, state
reset, uncertain evidence — plus `EXCESSIVE_MOTION` and `IMPLAUSIBLE_GEOMETRY`.

`UNKNOWN` is **not** an error, **not** an exception, and **not** a pass. It is
the normal outcome of an interrupted attempt and the correct outcome whenever the
stage cannot justify `LIVE`.

### 7.5 Authorization rule and reason codes

> **Only `LIVE` may proceed to the next authorization gate. `SPOOF` and
> `UNKNOWN` never authorize attendance. The default is closed.**

The gate is a single predicate in the orchestrator; there is no code path where
absence of a liveness result is treated as success. An **exception** inside
liveness is converted to `UNKNOWN` at the boundary (logged without geometry) and
therefore also blocks.

Stable `reason_code` values (machine-readable; never prose-dependent):

| Outcome | `reason_code` | Meaning |
|---|---|---|
| `LIVE` | `variation_observed` | window complete, variation above the static floor, below the motion ceiling |
| `SPOOF` | `static_sequence` | window complete, variation below the strict static floor |
| `UNKNOWN` | `insufficient_observations` | fewer than `min_observations` accepted observations |
| `UNKNOWN` | `window_too_short` | span below `min_window_s` at decision time |
| `UNKNOWN` | `window_timeout` | span exceeded `max_window_s` without a decision |
| `UNKNOWN` | `face_lost` | a frame in the window had no face |
| `UNKNOWN` | `multiple_faces` | a frame in the window violated the single-face policy |
| `UNKNOWN` | `quality_rejected` | an accepted-frame sequence was broken by a quality rejection |
| `UNKNOWN` | `landmarks_missing` | a frame in the window carried no landmark set |
| `UNKNOWN` | `landmarks_invalid` | landmark count ≠ 5, or non-finite/implausible geometry |
| `UNKNOWN` | `track_broken` | box/landmark continuity test failed between observations |
| `UNKNOWN` | `identity_changed` | matched employee ID changed inside the window |
| `UNKNOWN` | `identity_ambiguous` | a non-`MATCHED` recognition status inside the window |
| `UNKNOWN` | `timestamp_regression` | non-monotonic observation timestamp |
| `UNKNOWN` | `frame_gap_exceeded` | inter-observation gap above `max_frame_gap_s` |
| `UNKNOWN` | `observation_rate_low` | effective observation rate below `min_observation_rate_hz` |
| `UNKNOWN` | `excessive_motion` | variation above the motion ceiling |
| `UNKNOWN` | `reset` | explicit reset before a decision |
| `UNKNOWN` | `internal_error` | any unexpected exception, converted at the boundary |

Reason codes are additive-only and never renamed (the `FaceQualityReason`
convention).

---

## 8. Temporal window and FPS independence

### 8.1 Why frame counts are unacceptable

`TemporalVerifier` counts frames: 3 consecutive `MATCHED` frames is ~100 ms at
30 fps, ~300 ms at 10 fps, ~1 s at 3 fps, and *seconds* when the pipeline is
detection-bound (P7.1 measured ~185 ms/frame at N=1 including detection ⇒
≈5.4 fps ⇒ 3 frames ≈ 555 ms). A liveness window expressed in frames would have
the same defect, and worse: staticness over 3 frames says nothing about time.

**Rule: the liveness window is expressed in seconds and in face-relative
(normalized) distances. It never contains a frame count as a *duration*, and
never a pixel threshold as a *distance*.**

### 8.2 Proposed temporal contract

| Concept | Definition | Parameter |
|---|---|---|
| Clock | Injected `monotonic_clock: Callable[[], float]` returning non-decreasing elapsed seconds (`time.monotonic` default) — same convention as `AttendanceEngine` | — |
| Observation | One accepted (single-face, quality-passing, landmark-carrying) frame with `observed_at` | — |
| Window start | `observed_at` of the first observation after a reset | — |
| Span | `last_observed_at − first_observed_at` | `min_window_s`, `max_window_s` |
| Minimum observations | Count of valid observations required | `min_observations` |
| Minimum interval | Observations closer than this are *coalesced* (the earlier is dropped) so a burst cannot inflate evidence | `min_observation_interval_s` |
| Maximum gap | If `observed_at − last_observed_at >` this, the window is invalidated (`frame_gap_exceeded`) and resets | `max_frame_gap_s` |
| Minimum rate | `(observations − 1) / span` must be ≥ this at decision time | `min_observation_rate_hz` |
| Staleness | An observation older than `max_window_s` is never used | `max_window_s` |
| Decision point | As soon as `span ≥ min_window_s` **and** `observations ≥ min_observations` **and** rate ≥ minimum: classify `LIVE`/`SPOOF` | — |
| Timeout | If `span > max_window_s` without satisfying the minima: `UNKNOWN (window_timeout)` | `max_window_s` |

**No assumption of 30 fps anywhere.** At 5.4 fps (the measured full-frame
projection) a 2 s window contains ~10 observations; at 30 fps it contains ~60.
`min_observations` must be low enough to be reachable at the slowest supported
rate and `min_observation_rate_hz` low enough that detection-bound operation is
not automatically `UNKNOWN` — both **`TBD — REQUIRES EMPIRICAL VALIDATION`**
(§15). This is precisely the trap the current frame-count design fell into, and
the reason liveness must not copy it.

### 8.3 Timestamp rules

- **Monotonic clock only.** Wall clock is never used for windows (it can jump
  backwards; `AttendanceEngine` already separates the two clocks for this
  reason).
- **Non-decreasing required.** `observed_at < last_observed_at` ⇒
  `timestamp_regression` ⇒ `UNKNOWN` + reset. Equal timestamps are permitted
  (coalesced), not treated as evidence.
- **Stale observations are rejected**, never clipped or interpolated.
- **The window is bounded at both ends**: it must reach `min_window_s` (so a
  burst of frames in 40 ms cannot decide) and cannot exceed `max_window_s`.
- **Invalidation resets**, it does not "repair": there is no partial credit, no
  decayed memory, and no reuse of observations from a previous track.

### 8.4 Where the timestamp comes from

The frame itself has no time (fact 1, §3.2). The orchestrator records
`monotonic_clock()` **at the moment the frame is read**, before detection, and
passes it as `observed_at`. It must not timestamp after recognition: that would
attribute the whole frame period to the face and inflate spans. Injecting the
clock keeps the component testable without a camera.

---

## 9. State machine

### 9.1 States (5) — with one justified revision of the proposed set

| State | Meaning |
|---|---|
| `IDLE` | No active window. Terminal outcomes have been consumed or expired. |
| `COLLECTING` | A window is open and accumulating valid observations. |
| `LIVE` | Terminal for this window: sufficient evidence was accumulated. |
| `SPOOF` | Terminal for this window: a defined rejection condition was met. |
| `UNKNOWN` | Terminal for this window: evidence was insufficient/invalid. |

**Revision of the brief's list:** `RESET` is **not** modelled as a state. Reset is
a *transition trigger* available from every state, always landing in `IDLE`. A
`RESET` state would be observed (and could be confused with "some evidence
survives"), whereas reset semantics are "all evidence is gone, now". For the
same reason there is no `ERROR` state: exceptions become `UNKNOWN` with
`internal_error`.

### 9.2 State-transition table

| From | Event / condition | To | Result emitted | Reason code |
|---|---|---|---|---|
| `IDLE` | first valid observation arrives | `COLLECTING` | — | — |
| `IDLE` | `observe()` called with unusable input | `IDLE` | `UNKNOWN` | `landmarks_invalid` / `multiple_faces` |
| `COLLECTING` | valid observation, span < `min_window_s` | `COLLECTING` | — | — |
| `COLLECTING` | minima met, variation ≥ static floor, ≤ motion ceiling | `LIVE` | `LIVE` | `variation_observed` |
| `COLLECTING` | minima met, variation < static floor | `SPOOF` | `SPOOF` | `static_sequence` |
| `COLLECTING` | span > `max_window_s`, minima not met | `UNKNOWN` | `UNKNOWN` | `window_timeout` |
| `COLLECTING` | variation > motion ceiling | `UNKNOWN` | `UNKNOWN` | `excessive_motion` |
| `COLLECTING` | gap > `max_frame_gap_s` | `UNKNOWN` | `UNKNOWN` | `frame_gap_exceeded` |
| `COLLECTING` | rate < `min_observation_rate_hz` at timeout | `UNKNOWN` | `UNKNOWN` | `observation_rate_low` |
| `COLLECTING` | no face in a frame | `UNKNOWN` | `UNKNOWN` | `face_lost` |
| `COLLECTING` | >1 face in a frame | `UNKNOWN` | `UNKNOWN` | `multiple_faces` |
| `COLLECTING` | quality rejection breaks the sequence | `UNKNOWN` | `UNKNOWN` | `quality_rejected` |
| `COLLECTING` | landmarks absent | `UNKNOWN` | `UNKNOWN` | `landmarks_missing` |
| `COLLECTING` | landmark count ≠ 5 / non-finite / implausible | `UNKNOWN` | `UNKNOWN` | `landmarks_invalid` |
| `COLLECTING` | box/landmark continuity fails | `UNKNOWN` | `UNKNOWN` | `track_broken` |
| `COLLECTING` | matched ID changes; or non-`MATCHED` status appears | `UNKNOWN` | `UNKNOWN` | `identity_changed` / `identity_ambiguous` |
| `COLLECTING` | `observed_at` < previous | `UNKNOWN` | `UNKNOWN` | `timestamp_regression` |
| any | `reset(reason)` | `IDLE` | `UNKNOWN` | `reset` |
| any | unexpected exception | `IDLE` | `UNKNOWN` | `internal_error` |
| `LIVE` | consumed by the authorization gate | `IDLE` | — | — |
| `LIVE` | `live_ttl_s` elapses without consumption | `IDLE` | — | — |
| `LIVE` | new `observe()` without consumption/reset | `IDLE` (then a fresh window) | — | — |
| `LIVE`/`SPOOF`/`UNKNOWN` | `reset(reason)` | `IDLE` | `UNKNOWN` | `reset` |

**Terminal persistence:** `SPOOF` and `UNKNOWN` are terminal *for the attempt*
and are reported once. They persist only until the orchestrator resets (which it
must, on the same event loop iteration, before further observations are accepted)
and are capped by `terminal_ttl_s` as a safety net so a stale terminal state can
never be mistaken for a current decision.

**`LIVE` is single-use.** It expires after `live_ttl_s` and is consumed by one
authorization decision. This is the primary defence against reusing a stale
`LIVE` result (§13.2).

### 9.3 Mermaid state diagram

```mermaid
stateDiagram-v2
    [*] --> IDLE
    IDLE --> COLLECTING: first valid observation
    IDLE --> IDLE: unusable input / reset

    COLLECTING --> COLLECTING: valid observation, minima not yet met
    COLLECTING --> LIVE: minima met and variation in band
    COLLECTING --> SPOOF: minima met and variation below static floor

    COLLECTING --> UNKNOWN: face lost / multiple faces
    COLLECTING --> UNKNOWN: quality rejected / landmarks missing or invalid
    COLLECTING --> UNKNOWN: track broken / identity changed or ambiguous
    COLLECTING --> UNKNOWN: timestamp regression / frame gap exceeded
    COLLECTING --> UNKNOWN: excessive motion / window timeout

    LIVE --> IDLE: consumed by the gate
    LIVE --> IDLE: live_ttl_s expired

    SPOOF --> IDLE: reset / terminal_ttl_s expired
    UNKNOWN --> IDLE: reset / terminal_ttl_s expired

    COLLECTING --> IDLE: reset
    IDLE --> [*]
```

### 9.4 Plain-language transitions

- **Starting.** Nothing is open in `IDLE`. The first *usable* observation opens a
  window: one face, quality passed, five landmarks, plausible geometry, fresh
  timestamp.
- **Collecting.** Each subsequent usable observation extends the window. There is
  no scoring and no accumulated confidence — only counts, a span, and running
  extrema of displacement.
- **Deciding.** Once the window has the required span, count and rate, the
  variation extrema are compared to two band edges. Above the static floor and
  below the motion ceiling ⇒ `LIVE`. Below the static floor ⇒ `SPOOF`. The
  decision is made once per window.
- **Interruption.** Anything that makes the sequence *not the same face observed
  continuously* closes the window as `UNKNOWN` and clears all evidence: a lost
  face, a second face, a quality rejection, missing or malformed landmarks, a
  continuity failure, an identity change, a clock regression, or too long a gap.
- **Excessive motion** is `UNKNOWN`, because "the user moved too fast" is a
  capture problem, not evidence of an attack.
- **Terminal states** are answers, not resting places: the orchestrator resets
  immediately after reading one, and a TTL guarantees that an un-consumed answer
  cannot linger.
- **`LIVE` is consumed exactly once** and expires quickly; it can never be
  replayed for a second attendance decision.

### 9.5 Pseudocode (non-executable)

```pseudo
class LivenessService:
    config, clock, state = IDLE
    track_id = 0
    first_at = last_at = None
    observations = []
    max_disp = 0.0            # normalized, running maximum
    terminal_at = None        # TTL bookkeeping
    live_at = None

    function observe(observation):
        # -- input validity ------------------------------------------------
        if observation.faces != 1:      return terminate(UNKNOWN, "multiple_faces")
        if observation.face_absent:     return terminate(UNKNOWN, "face_lost")
        if not observation.quality_ok:  return terminate(UNKNOWN, "quality_rejected")
        if observation.landmarks is None: return terminate(UNKNOWN, "landmarks_missing")
        if length(observation.landmarks) != 5
           or not finite(observation.landmarks): return terminate(UNKNOWN, "landmarks_invalid")
        if not plausible_geometry(observation):
            return terminate(UNKNOWN, "landmarks_invalid")

        now = observation.observed_at
        if state is LIVE and now - live_at <= config.live_ttl_s:
            return terminate(UNKNOWN, "reset")     # never extend a LIVE window
        if state is SPOOF or state is UNKNOWN:
            reset()                                # terminal answer already given

        if state is IDLE:
            track_id = track_id + 1
            first_at = now; last_at = now
            observations = [observation]; max_disp = 0.0
            state = COLLECTING
            return None                             # no decision yet

        # -- sequence continuity -------------------------------------------
        if now < last_at:                return terminate(UNKNOWN, "timestamp_regression")
        gap = now - last_at
        if gap > config.max_frame_gap_s: return terminate(UNKNOWN, "frame_gap_exceeded")
        if gap < config.min_observation_interval_s:
            last_at = now                           # coalesce a burst
            return None
        if not continuous(observations[-1], observation):
            return terminate(UNKNOWN, "track_broken")
        if observation.matched_id != observations[0].matched_id:
            return terminate(UNKNOWN, "identity_changed")
        if observation.recognition_status != MATCHED:
            return terminate(UNKNOWN, "identity_ambiguous")

        # -- accumulate -----------------------------------------------------
        observations.append(observation)
        last_at = now
        max_disp = max(max_disp, normalized_displacement(observations, observation))

        span = last_at - first_at
        if span > config.max_window_s:
            return terminate(UNKNOWN, "window_timeout")
        if max_disp > config.max_motion_ratio:
            return terminate(UNKNOWN, "excessive_motion")

        # -- decision -------------------------------------------------------
        count = length(observations)
        if count < config.min_observations or span < config.min_window_s:
            return None
        if rate(count, span) < config.min_observation_rate_hz:
            return terminate(UNKNOWN, "observation_rate_low")
        if max_disp < config.static_ratio_floor:
            return terminate(SPOOF, "static_sequence")
        if state is ... :  # state is COLLECTING here
            live_at = now
            state = LIVE
            return result(LIVE, "variation_observed", count, span, track_id, now)

    function terminate(status, reason):
        state = status; terminal_at = clock()
        emit counters-only log (status, reason, count, span)   # no geometry, no IDs
        return result(status, reason, length(observations), span(), track_id, last_at)

    function reset(reason = "reset"):
        state = IDLE; first_at = last_at = None
        observations = []; max_disp = 0.0; live_at = terminal_at = None
        # NOTE: this clears evidence for this instance only; no other state exists

    function consume_live() -> bool:      # called by the authorization gate
        if state is LIVE and clock() - live_at <= config.live_ttl_s:
            reset("consumed"); return true
        reset("expired"); return false

    # -- geometric helpers (pure, normalized, no pixels) --------------------
    function normalized_displacement(previous, current):
        # scale = current face height (px); displacement in units of face height
        return max over all 5 landmarks and the box centroid of
               euclidean(previous_point, current_point) / max(current.face_height, 1)

    function continuous(previous, current):
        return centroid_distance / face_height <= config.track_centroid_ratio
           and iou(previous.box, current.box) >= config.track_iou_floor
           and eye_distance_drift / face_height <= config.track_scale_drift
```

Notes for the future implementer: `observations` is a bounded ring
(`maxlen = max_observations`, derived from `max_window_s × min_observation_rate_hz`
with a hard cap) — never an unbounded list; only running extrema and the previous
observation are actually needed for the rules above.

---

## 10. Identity binding

### 10.1 What binds a window to a face

Three purely geometric signals, all already available, in order of strength:

1. **Landmark-shape continuity** — the relative configuration of the 5 landmarks
   (inter-ocular distance, eye-line tilt, nose/mouth offsets, each normalized by
   face height) must not change faster than a face can plausibly move.
2. **Box overlap (IoU)** — successive boxes must overlap ≥ `track_iou_floor`.
3. **Centroid displacement** — normalized by face height, ≤ `track_centroid_ratio`
   per interval.

Deliberately **not** used as the binding mechanism:

- **Recognition identity** — a spoof *can* be recognized as a valid employee;
  using identity to bind evidence would make the spoof easier to pass. Identity is
  an *additional consistency requirement*, never the binding.
- **A tracker** — none exists; introducing one is out of scope (§18, D2).
- **A persisted track ID** — `track_id` is an in-memory counter, never stored,
  never logged, never exposed in an API.

### 10.2 Why not "just use recognition identity"

If `matched_id` alone bound the window, then: face A leaves, face B arrives,
recognition still says `EMP-0007` (a spoof of A, or a mis-recognition), and the
accumulated staticness/variation evidence from A would be attributed to B. The
geometric continuity test rejects exactly this: B's landmarks do not continue A's.

### 10.3 Defined behaviours

| Scenario | Behaviour | Reason code |
|---|---|---|
| **Face A opens the window** | `track_id = n`, evidence accumulates | — |
| **Face A disappears** (no face in a frame) | window terminated `UNKNOWN`, all evidence cleared, track counter not reused; orchestrator resets the verifier | `face_lost` |
| **Face B appears** (while A's window is closed) | new window, new `track_id`; **no** evidence carries over | — |
| **Face A reappears** after a gap | new window from zero, even if within `max_frame_gap_s` (a disappearance already terminated the window) | — |
| **Recognition changes A → B inside a window** | window terminated `UNKNOWN`; no event; verifier reset | `identity_changed` |
| **Recognition becomes non-`MATCHED` inside a window** | window terminated `UNKNOWN` | `identity_ambiguous` |
| **Two faces in a frame** | window terminated `UNKNOWN`; single-face policy is authoritative | `multiple_faces` |
| **Box/landmark continuity ambiguous** (e.g. two faces swapping) | continuity test fails ⇒ `UNKNOWN` | `track_broken` |

### 10.4 The membership rule (the anti-transplant guarantee)

> Attendance may be authorized only when the `TemporalVerifier` streak that
> produced `VERIFIED` consists of frames that lie inside the **same** liveness
> window that returned `LIVE` (same `track_id`), and that window has not been
> reset between the first and the last of those frames.

Consequences:

- Evidence from window *n* can never authorize window *n+1* (the verifier is
  reset on every liveness reset, so a streak surviving a reset is impossible).
- A `VERIFIED` computed before the liveness window opened cannot stand: the
  orchestrator resets the verifier when the window opens for a *new* track.
- A `LIVE` result can never be applied to a different face: it is single-use,
  ties to `track_id`, and expires.

**This is exactly what closes defect D-1 (§3.4) for the new path** — the old path
(no liveness) keeps its existing behaviour untouched.

### 10.5 Multi-face

No multi-face implementation is authorized or designed. The current
`require_single_face=True` policy makes >1 face an invalidating event, and the
design keeps that: one window, one face, one track. Any future multi-face work
would need per-track service instances and its own review.

---

## 11. Reset and fail-closed requirements

### 11.1 Invalidation table

| Event | Classification | Result | State |
|---|---|---|---|
| Face disappearance (0 detections) | sequence invalid | `UNKNOWN` | → `IDLE` |
| Second face in frame (>1 detections) | sequence invalid | `UNKNOWN` | → `IDLE` |
| Quality gate rejection | missing evidence | `UNKNOWN` | → `IDLE` |
| Missing landmark set | missing evidence | `UNKNOWN` | → `IDLE` |
| Landmark count ≠ 5 / non-finite | malformed evidence | `UNKNOWN` | → `IDLE` |
| Implausible landmark geometry | malformed evidence | `UNKNOWN` | → `IDLE` |
| Track/continuity failure | different subject | `UNKNOWN` | → `IDLE` |
| Identity change (`MATCHED` ID differs) | ambiguous authority | `UNKNOWN` | → `IDLE` |
| Non-`MATCHED` recognition in window | interrupted identity | `UNKNOWN` | → `IDLE` |
| Inter-observation gap > `max_frame_gap_s` | continuity lost | `UNKNOWN` | → `IDLE` |
| Window span > `max_window_s` | timeout | `UNKNOWN` | → `IDLE` |
| Non-monotonic timestamp | unreliable timing | `UNKNOWN` | → `IDLE` |
| Observation rate < minimum | unreliable timing | `UNKNOWN` | → `IDLE` |
| Excessive motion | capture failure | `UNKNOWN` | → `IDLE` |
| Camera read failure / stall | capture failure | `UNKNOWN` | → `IDLE` |
| Application restart | all evidence gone | (no result; `IDLE`) | → `IDLE` |
| Any unexpected exception | unknown | `UNKNOWN` (`internal_error`) | → `IDLE` |
| Static sequence over a complete window | positive spoof evidence | `SPOOF` | → terminal, then `IDLE` |

### 11.2 Nothing above is ever `SPOOF` except the last row

Ordinary capture failure is **never** classified as an attack. The one
instrument-failure case that could look like an attack — a frozen camera
returning the same frame repeatedly — is indistinguishable from a still photo on
the available signals; the design accepts that it will be `SPOOF` only if the
freeze also yields plausible, continuously-tracked geometry with zero
displacement, and otherwise `UNKNOWN`. This is documented as a known ambiguity,
not hidden.

### 11.3 Fail-closed principle

1. **Default deny.** No liveness result ⇒ no attendance call. `LIVE` must be
   *positively* obtained and *explicitly* consumed.
2. **Errors are `UNKNOWN`.** Any exception crossing the liveness boundary becomes
   `UNKNOWN (internal_error)`; it never propagates as a pass and never leaves a
   half-open window.
3. **No partial credit.** Reset clears everything: counts, span, extrema, track
   ID. There is no decay, no "confidence carried forward", no retry bonus.
4. **No bypass vocabulary.** There is no `SKIPPED`/`BYPASSED` status that a caller
   could treat as success. Disabling the stage is a **startup configuration
   decision** that removes it from the pipeline — never a per-request flag and
   never an HTTP-settable value (§13.2).
5. **Stale authorization is impossible by construction**: `LIVE` is single-use,
   TTL-bounded, `track_id`-scoped and consumed by exactly one gate evaluation.
6. **Attendance semantics are untouched**: cooldowns, open-session markers and
   duplicate suppression remain `AttendanceEngine`'s alone; liveness neither
   reads nor writes them.

---

## 12. Integration contract

### 12.1 Responsibility and state ownership

| Component | Input | Output | Owns | Must never |
|---|---|---|---|---|
| `CameraService` (existing) | device | `(ok, frame)` — **no timestamp** | capture handle | fabricate frames; own timing (the orchestrator timestamps reads) |
| `FaceDetector` (existing) | BGR frame | `list[FaceDetection]` incl. box, confidence, optional 5 landmarks | model handle | run twice per frame for liveness; select the face |
| `FaceQualityAssessor` (existing) | frame + detection | `FaceQuality` (+ `assess_frame_faces` policy) | nothing (stateless) | be re-run by liveness; be relaxed to help liveness |
| **`LivenessService` (proposed)** | one `LivenessObservation` per accepted frame | `LivenessResult \| None` (None = still collecting) | its window, track counter, terminal TTL, `LIVE` TTL | see pixels/crops/embeddings; receive an employee ID as an output; call recognition; touch attendance; persist anything |
| `FaceEmbedder` (existing) | crop | `FaceEmbedding` | model handle | be called by liveness |
| `FaceRecognitionService` (existing) | crop | `RecognitionResult` | none | be called by liveness |
| `TemporalVerifier` (existing) | `RecognitionResult` | `TemporalVerificationResult` | one streak + bounded window | be modified; be fed fabricated results |
| `AttendanceEngine` (existing) | `TemporalVerificationResult` | `AttendanceDecision` | cooldowns, sessions, anchors | learn that liveness exists |
| **Authorization gate (orchestrator, proposed)** | `LivenessResult`, `TemporalVerificationResult`, `track_id` | authorize / deny | the *composition rule* | duplicate recognition, quality, cooldown or attendance logic |

### 12.2 Smallest reasonable API

```python
# proposed src/liveness.py surface — design only, nothing implemented
class LivenessInputError(ValueError): ...        # contract-violating observation

@dataclass(frozen=True)
class LivenessObservation:
    observed_at: float                     # monotonic seconds, captured at frame read
    box: tuple[int, int, int, int]         # quality-clamped (x, y, w, h)
    landmarks: tuple[tuple[int, int], ...] | None   # 5 points or None
    face_count: int                        # 0 or 1 accepted; >1 invalidates
    quality_accepted: bool                 # the gate already ran upstream
    recognition_matched_id: str | None     # used ONLY for consistency (§10.3)
    recognition_status: str                # stable enum value, consistency only

class LivenessService:
    def __init__(self, *, config: LivenessConfig, monotonic_clock: Callable[[], float]) -> None: ...
    def observe(self, observation: LivenessObservation) -> LivenessResult | None: ...
    def consume_live(self) -> bool: ...            # single-use authorization check
    def reset(self, reason: str = "reset") -> None: ...
    @property
    def state(self) -> LivenessStatus | None: ...  # None = IDLE (read-only introspection)
```

Design notes:

- **One entry point** (`observe`), one consumer (`consume_live`), one clearer
  (`reset`) — mirroring `TemporalVerifier.update` / `reset` conventions.
- No lifecycle `load()`: nothing is loaded, so there is no model-error state.
- `recognition_matched_id` is a *consistency input*, never stored beyond the
  window, never logged, never emitted. Alternative rejected: keeping liveness
  identity-blind and enforcing consistency purely in the orchestrator — it works,
  but then the window could be `LIVE` while identity flipped mid-window, leaving
  the composition rule as the only guard. Passing the ID in makes the window
  itself invalidate on an identity change, which is the fail-closed direction.
  The ID is not retained after the window closes.
- No `LivenessResult.confidence`, no score, no geometry out (§7.1).

### 12.3 Orchestration (future `run_live` sketch — pseudocode only)

```pseudo
observed_at = monotonic()          # BEFORE detect: the frame-read instant
dets        = detector.detect(frame)
policy      = assessor.assess_frame_faces(dets)
quality     = assessor.assess_face(frame, dets[0]) if exactly one else None

live = liveness.observe(LivenessObservation(
           observed_at,
           quality.box if quality else None,
           dets[0].landmarks if exactly one else None,
           face_count, quality_accepted, matched_id, status))

if live is not None and live.status is not LIVE:
    verifier.reset()                 # closes D-1 for the liveness path
    report_status(live)              # console: status + reason only

if quality rejected or no face:
    report(); continue               # liveness already invalidated above

recognition  = recognizer.recognize(crop)
verification = verifier.update(recognition)

if live is not None and live.status is LIVE
   and verification.status is VERIFIED
   and liveness.consume_live()               # single-use, TTL-checked
   and live.track_id == current_track_id:    # membership rule (§10.4)
        decision = attendance.update(verification)
else:
        no attendance call at all
```

### 12.4 Boundaries that must not be crossed

- **No pixels or crops** enter `LivenessService` — only integers and floats.
- **No embeddings, vectors, or similarity scores** enter or leave it.
- **No employee ID** is returned, stored or logged by it.
- **No attendance state** is read or written by it.
- **No persistence, no files, no network, no threads, no subprocess.**
- **No duplicated logic**: liveness does not compute sharpness/brightness (quality
  owns them), cosine similarity (recognition owns it), streak counting (temporal
  owns it), or cooldown (attendance owns it).
- **Failure behaviour**: a liveness exception becomes `UNKNOWN` at the boundary;
  the pipeline continues (camera loop unaffected) but **no event** can be created
  for that attempt.

### 12.5 How the stage can be added without touching journal formats

`AttendanceEngine` is called with an unchanged `TemporalVerificationResult`; no
new field, key or `schema_version` appears in `AttendanceEvent` or the JSONL
envelope. Liveness leaves no trace in any persisted artefact — its only outputs
are an in-memory status, a reason code, and counters-only log lines.

---

## 13. Privacy and security

### 13.1 Data-handling requirements (binding on any implementation)

| Requirement | Concretely |
|---|---|
| Process in memory only | No liveness artefact is ever written to disk |
| No frame storage | The stage never receives a frame; the pipeline's existing in-memory frame is not copied for it |
| No crop storage | No crop is created by liveness; `_safe_crop` remains recognition's business |
| No landmark persistence | Landmarks live in the bounded window deque and die with it |
| No motion traces | Only running extrema (two floats) survive, never a trajectory |
| No biometric vectors | Liveness computes no embedding and stores none |
| No identity-linked sequences | `matched_id` is used for a consistency comparison only; never logged, never emitted |
| No API exposure | `LivenessResult` never reaches an HTTP response; error messages stay generic |
| Ephemeral decisions | terminal TTL + `LIVE` TTL + single-use consumption |
| No network | no HTTP, no DNS, no telemetry, no third-party biometric service |

**Permitted non-biometric operational logging** (counters and codes only):
status (`LIVE`/`SPOOF`/`UNKNOWN`), `reason_code`, observation count, window span
rounded to 0.1 s, track ID (an opaque integer), and aggregate per-session counts.
**Forbidden in logs**: landmark coordinates, boxes, pixel values, employee IDs,
names, embeddings, scores, and any per-frame geometry.

### 13.2 Abuse scenarios and architectural safeguards

| Abuse | Vector | Safeguard (architectural) |
|---|---|---|
| **Reuse an old `LIVE` result** | cache a positive result, replay it later | `LIVE` is single-use (`consume_live` clears it), TTL-bounded and tied to `track_id`; a consumed or expired `LIVE` returns **false** |
| **Reuse evidence across identities** | let face B inherit face A's window | geometric continuity binding + identity-change invalidation + verifier `reset()` on every liveness reset (§10) |
| **Bypass the gate** | a caller path that skips liveness | the gate is a single `and` in one place; the attendance call site exists only inside it; a disabled stage is a startup configuration decision, not a per-request flag, and is not reachable over HTTP |
| **Manipulate timestamps** | inject a future/past `observed_at` to fake a span | clock is injected once by the orchestrator, not supplied per call by untrusted code; non-monotonic ⇒ `UNKNOWN`; span bounded at both ends; bursts coalesced |
| **Inject invalid observations** | craft a landmark set to satisfy the variation band | geometry plausibility + continuity + count + span + rate must all hold; a crafted but *plausible and continuous* sequence is indistinguishable from a real face — **documented limitation**, mitigated only by liveness never authorizing alone |
| **Retain stale state after a crash** | reuse pre-crash windows | nothing is persisted; a restart starts at `IDLE` with an empty window |
| **Fail open after exceptions** | let an exception skip the gate | exceptions become `UNKNOWN (internal_error)`; the gate's default is deny; no blanket `except: pass` around the composition |
| **Silent downgrade by configuration drift** | enable the stage but lose inputs | missing landmarks ⇒ `UNKNOWN`, never `LIVE`; the stage cannot produce a positive result without complete input |

### 13.3 Residual security reality

The stage **cannot** stop replay video, a moved photo, a 3-D mask, or a software
virtual camera (§4.2). It reduces the *casual* still-image attack and adds no
new attack surface, but any claim of "spoof-proof", "certified liveness" or a
quoted FAR/FRR would be false today.

---

## 14. Performance budget

### 14.1 Measured baseline (P7.1, accepted — `PREVIOUSLY-REPORTED`, this machine)

| Stage | p50 | Notes |
|---|---|---|
| Detection, 1280×720 | **140.8 / 141.6 ms** (run 1 / run 2) | dominates the frame |
| Detection, 640×360 | 34.8 – 41.7 ms | accuracy not evaluated |
| Quality `assess_face` | 0.63 – 0.88 ms (240 px), 4.5 – 4.8 ms (400 px) | |
| Crop | 0.013 ms | |
| SFace embed | 38.3 – 41.3 ms | |
| `recognize()` N=1 / 10 / 100 | 41.0 / 68.5 / 358.2 ms | 4 file opens per candidate |
| Temporal update | ~5 µs | |
| End-to-end per frame, detection excluded, N=1 | 47.6 – 50.9 ms (≈21 fps) | |
| Full-frame projection (derived) | ≈185 ms at N=1 (≈5.4 fps) | **derived arithmetic**, not measured |
| Working set | 250.45 → 251.41 MiB, peak 251.46 MiB | |
| CPU | 217 – 222 % | |

### 14.2 Proposed liveness budget — `PROPOSED — NOT YET MEASURED`

| Quantity | Proposed target | Basis |
|---|---|---|
| Incremental cost per observation | **≤ 0.05 ms** | pure arithmetic over 5 points + 1 box, no allocation in the hot path |
| Incremental cost per window close | **≤ 0.1 ms** | one pass over a bounded deque |
| Additional detector calls | **0** | landmarks reused from the existing pass |
| Additional model inference | **0** | no model |
| Additional model loading | **0** | nothing is loaded |
| Additional memory | **≤ 8 KiB per window** | bounded observation records (≤ ~120 × ~56 B), no pixels |
| Additional network / disk I/O | **0** | none by contract |
| Change to end-to-end latency | **≈ 0** (< 0.5 % of a 185 ms frame) | arithmetic vs the measured 185 ms |

**These are targets, not measurements.** They are consistent with the P7.1
arithmetic (0.05 ms is ~0.03 % of the measured 141 ms detection) but no liveness
code exists, so nothing here has been timed.

### 14.3 The no-new-model advantage and its limits

**Advantage:** no artifact to source, licence, hash, version or ship; no CPU
inference; no container size change; no new failure mode (missing model, DNN
opcode incompatibility such as the observed `Targets are not supported by the new
engine` warning); deterministic and unit-testable from synthetic sequences.

**Limits (the same reason it is cheap):** five integer landmarks cannot provide
texture, depth, reflectance or sub-pixel motion evidence, so the achievable
discrimination is small and the residual attack surface (§13.3) is large. A
cheap control is not a strong control.

### 14.4 Interaction with the measured bottleneck

Detection is ~76 % of the per-frame cost. Liveness does not touch it, does not
add to it, and must not be tempted to "improve" it: running a second, downscaled
detector pass for liveness would add ~35–42 ms **and** degrade landmark
precision — rejected. Liveness is evaluated on the existing landmark output only.

---

## 15. Thresholds and validation

**No threshold is invented here.** Values are marked
`TBD — REQUIRES EMPIRICAL VALIDATION` unless an existing configured value already
governs the behaviour.

| Parameter | Purpose | Proposed value | Status |
|---|---|---|---|
| `min_observations` | evidence quantity | TBD | Requires validation — must be reachable at ~5 fps (measured worst case) |
| `max_observations` | bounded-memory cap | TBD (~2–3× `min_observations`) | Requires validation |
| `min_window_s` | minimum temporal span | TBD | Requires validation — must exceed the frame period at the slowest supported rate |
| `max_window_s` | hard window duration / timeout | TBD | Requires validation |
| `min_observation_interval_s` | burst coalescing | TBD | Requires validation |
| `max_frame_gap_s` | sequence continuity | TBD | Requires validation |
| `min_observation_rate_hz` | effective-rate floor | TBD | Requires validation — bounded below by detection-bound throughput |
| `static_ratio_floor` | staticness → `SPOOF` | TBD | Requires validation — the most consequential value; sets the false-reject rate |
| `max_motion_ratio` | excessive motion → `UNKNOWN` | TBD | Requires validation |
| `track_centroid_ratio` | continuity (displacement) | TBD | Requires validation |
| `track_iou_floor` | continuity (overlap) | TBD | Requires validation |
| `track_scale_drift` | continuity (landmark scale) | TBD | Requires validation |
| `live_ttl_s` | `LIVE` freshness | TBD (short: ≤ ~1 frame period) | Requires validation |
| `terminal_ttl_s` | terminal-state expiry | TBD | Requires validation |
| Quality thresholds (`min_sharpness` 50.0, brightness 40–220, `min_face_size_px` 80, `pose_yaw_tolerance` 0.15, `pose_pitch_tolerance` 0.35) | input suitability | **existing values, unchanged** | Source-verified defaults; explicitly provisional for production |
| Detector confidence (`detection_confidence` 0.5) | detection floor | **existing value, unchanged** | Source-verified; a detector score, not a liveness probability |
| Retry/backoff (user-facing) | capture retry | out of scope | No UI exists |

All distances are expressed as **fractions of face height**, never pixels, so a
uniform change of resolution or distance does not silently change behaviour.

### 15.1 Validation strategy (future, authorized checkpoints only)

| Dimension | Method | Data requirement |
|---|---|---|
| Static printed image | present a print, record the outcome distribution | consented/owned capture, no real employee |
| Static screen image | present a photo on a phone/tablet | as above |
| Consented replay video | play a video of a **consenting volunteer** | explicit consent recorded |
| Genuine live capture | volunteer session, natural motion | explicit consent, no attendance events |
| Distance / face size | 0.5 m, 1 m, 2 m (≈ 320 / 160 / 80 px face) | same volunteer |
| Lighting | daylight, indoor, backlit, low light | same volunteer |
| Cameras | ≥ 2 distinct devices if available | otherwise `NOT RUN` |
| Frame rates | 5, 10, 15, 30 fps (or throttled) | synthetic replay acceptable |
| Dropped frames / stalls | synthetic gap injection | synthetic only |
| Face disappearance | leave / re-enter frame | volunteer |
| Identity switching | two consented volunteers alternating | two volunteers |
| Motion / no-motion | deliberate motion vs deliberate still hold | volunteer |

**Data rules:** no production employee data; no enrollment; no attendance writes;
no persistence of captures; synthetic sequences preferred wherever the question is
algorithmic rather than perceptual. Metrics to report (once authorized):
per-scenario outcome counts (`LIVE`/`SPOOF`/`UNKNOWN`), the false-reject rate for
genuine motionless users, and time-to-`LIVE` — **never** a FAR/FRR claim without a
protocol.

**During P7.2 no experiment was run, no data was collected, and no camera was
opened.**

---

## 16. Attack coverage matrix

Realistic position for A1 (narrowed structural plausibility) + A2 (temporal
geometric variation). "Expected outcome" is the *design intent*, not a measured
result.

| Attack / condition | A1 heuristics | A2 temporal motion | Expected outcome | Limitation |
|---|---|---|---|---|
| Static printed image (rigidly still) | box + 5 landmarks plausible → passes (A1 does **not** detect print) | zero displacement over a full window → `SPOOF` | **`SPOOF`** (when truly rigid) | hand tremor, glare, curled paper defeat it → `LIVE` |
| Static phone/tablet image | as above | as above, but screen glow / hand tremor usually present | **`MAY DETECT`** (`SPOOF` only if rigid) | a held phone almost always moves; A1 has no screen cue (moiré excluded) |
| Manually moved print | passes | displacement present → not static | **`NOT RELIABLY DETECTABLE`** → likely `LIVE` | motion is indistinguishable from a face's motion |
| Replayed video | passes | natural head motion → not static | **`NOT RELIABLY DETECTABLE`** → likely `LIVE` | the core, unavoidable limitation |
| 3-D mask | passes | moves → not static | **`NOT RELIABLY DETECTABLE`** | no texture/depth cue |
| Genuine live face (normal motion) | passes | varied → `LIVE` | **`LIVE`** | — |
| Genuine live face (deliberately motionless) | passes | zero displacement | **`SPOOF` (false reject)** | main availability risk; false-reject rate unmeasured; prompt is "retry, move naturally" |
| Face disappears mid-window | passes (single frame) | sequence broken | **`UNKNOWN`** (`face_lost`) | none — correct by design |
| Identity changes mid-window | passes | `identity_changed` | **`UNKNOWN`** | correct by design |
| Poor lighting | may pass the structural checks | fewer valid observations | **`UNKNOWN`** (often at the quality gate first) | the quality gate does the real work; borderline lighting yields `UNKNOWN`, not `SPOOF` |
| Low FPS | passes | fewer observations; rate floor enforced | **`UNKNOWN`** if the minima are unreachable | thresholds must come from measured throughput, not an assumed 30 fps |
| Camera stall (frozen frame) | passes | zero displacement | **`SPOOF` or `UNKNOWN`** — ambiguous | a frozen buffer is observationally identical to a still photo |
| Excessive motion (user moving fast) | passes | above the motion ceiling | **`UNKNOWN`** (`excessive_motion`) | never `SPOOF`: capture failure is not an attack |
| Virtual camera / injected frames | passes | passes | **`LIVE`** | no device attestation exists; `OUT OF SCOPE` |

**Summary:** A1+A2 is a *deterrent against casual still images*, not a PAD
system. Its positive decisions must never be described as proof, and the honest
one-line claim is: *"a still presentation that does not move may be rejected; a
moving replay will not be."*

---

## 17. Testing strategy (design only — no tests written)

All future tests must be offline, camera-free, and use **synthetic landmark/box
sequences** (no faces, no biometric data, no files under `data/`). Clocks are
injected. No test may create an attendance event, touch a journal, or read an
embedding.

### 17.1 Unit tests

| # | Test | Assertion |
|---|---|---|
| U1 | state initialisation | new service is `IDLE`; `observe` returns `None` for a first valid observation |
| U2 | valid accumulation | observations accumulate; no decision before the minima |
| U3 | minimum observation count | below `min_observations` at the span minimum ⇒ no decision |
| U4 | valid time window | span below `min_window_s` ⇒ no decision even with many observations |
| U5 | `LIVE` on variation in band | varied synthetic sequence over the span ⇒ `LIVE (variation_observed)` |
| U6 | `SPOOF` on static sequence | identical landmarks/box over the full span ⇒ `SPOOF (static_sequence)` |
| U7 | excessive movement | displacement above the ceiling ⇒ `UNKNOWN (excessive_motion)` |
| U8 | missing landmarks | `landmarks=None` ⇒ `UNKNOWN (landmarks_missing)` |
| U9 | invalid landmark count | 4 or 6 points, or non-finite ⇒ `UNKNOWN (landmarks_invalid)` |
| U10 | quality rejection (reported) | `quality_accepted=False` ⇒ `UNKNOWN (quality_rejected)` |
| U11 | face disappearance | `face_count=0` ⇒ `UNKNOWN (face_lost)` |
| U12 | multiple faces | `face_count=2` ⇒ `UNKNOWN (multiple_faces)` |
| U13 | identity change | matched ID changes mid-window ⇒ `UNKNOWN (identity_changed)` |
| U14 | timestamp regression | decreasing `observed_at` ⇒ `UNKNOWN (timestamp_regression)` |
| U15 | timestamp gap | gap > `max_frame_gap_s` ⇒ `UNKNOWN (frame_gap_exceeded)` |
| U16 | timeout | span > `max_window_s` with minima unmet ⇒ `UNKNOWN (window_timeout)` |
| U17 | low observation rate | sparse observations reaching the span ⇒ `UNKNOWN (observation_rate_low)` |
| U18 | burst coalescing | observations closer than the minimum interval do not inflate the count |
| U19 | reset clears everything | `reset()` ⇒ `IDLE`, no residual counts/extrema/track reuse |
| U20 | terminal TTL | an un-consumed `SPOOF`/`UNKNOWN` expires to `IDLE` |
| U21 | `LIVE` single use | first `consume_live()` is `True`; the second is `False` |
| U22 | `LIVE` TTL | `consume_live()` after `live_ttl_s` is `False` |
| U23 | fail-closed | `SPOOF`/`UNKNOWN`/exception/`None` ⇒ gate denies, attendance never called |
| U24 | exception → `UNKNOWN` | a raising dependency yields `UNKNOWN (internal_error)`, no partial state |
| U25 | purity | `observe` never mutates its input observation; no I/O performed |

### 17.2 Sequence tests

| # | Sequence | Expected |
|---|---|---|
| S1 | stable genuine-like (small dither) | `LIVE` |
| S2 | perfectly static | `SPOOF` |
| S3 | small plausible motion | `LIVE` |
| S4 | excessive motion | `UNKNOWN` |
| S5 | irregular frame timing (jittered within limits) | decision unaffected by jitter |
| S6 | dropped frames within `max_frame_gap_s` | decision unaffected |
| S7 | dropped frames beyond the gap | `UNKNOWN`, then a fresh window |
| S8 | Face A → Face B | `UNKNOWN (track_broken)` and a new `track_id` |
| S9 | A disappears → A reappears | new window from zero; no carried evidence |
| S10 | A disappears → B appears | new window, new track, no carried evidence |
| S11 | identity changes during the window | `UNKNOWN (identity_changed)`; verifier reset |
| S12 | identical sequence replayed at 5 vs 30 fps | same outcome class (fps independence) |

### 17.3 Integration tests

| # | Scenario | Assertion |
|---|---|---|
| I1 | liveness disabled (startup config) | existing behaviour byte-identical; no new console lines; existing suites unchanged |
| I2 | liveness enabled, `LIVE` + `VERIFIED` | the attendance path is reached exactly as today |
| I3 | `UNKNOWN` | attendance engine never called |
| I4 | `SPOOF` | attendance engine never called; verifier reset observed |
| I5 | exception inside liveness | no attendance call; loop continues; log carries no geometry |
| I6 | reset mid-window | no stale authorization survives (a later `VERIFIED` needs a fresh window) |
| I7 | membership rule | a `VERIFIED` streak spanning a liveness reset cannot authorize |
| I8 | journal untouched | no attendance file created in any liveness scenario |

**No test in this strategy writes to real attendance or biometric storage.**

---

## 18. Optimization relationship

| Question | Assessment |
|---|---|
| Does liveness need additional detector calls? | **No.** It consumes the landmarks/box from the single existing pass. A second pass would cost ~35–141 ms and change precision. |
| Can landmarks be reused from the existing detector safely? | **Yes, with caveats:** they are integers (1 px resolution), optional (often `None`), and not guaranteed inside the box. The design treats all three as normal input conditions, not errors. |
| Does frame sampling (O2) impact temporal evidence? | **Yes, materially.** Sampling lowers the observation rate and the window has a rate floor; sampling below it makes `LIVE` unreachable. O2 must re-validate `min_observation_rate_hz` and the time-to-`LIVE` budget. Liveness never assumes a frame every 33 ms. |
| Does reduced detection resolution (O6) impact landmark stability? | **Yes.** Normalizing by face height keeps distances scale-invariant, but integer quantization noise grows relative to face size as resolution drops: at 640×360 an 80 px face becomes 40 px and 1 px is ~7 % of inter-ocular distance. O6 therefore requires re-validation of `static_ratio_floor` and `track_iou_floor` at the reduced resolution — a deliberate threshold change, not a silent one. |
| Can embedding caching (O1) be independent of liveness? | **Yes, fully.** O1 optimizes `recognize()`'s candidate I/O (measured 4 opens/candidate); liveness never reads storage or embeddings. O1 can proceed with no liveness interaction. |
| Can optimization be deferred without compromising the design? | **Yes.** Liveness is O(1) arithmetic and adds no work for an optimizer to remove. Deferring O1/O6 delays *throughput*, not the liveness contract. The dependency runs the other way: O6 must not land without re-validating liveness thresholds. |

**Ordering recommendation:** liveness implementation (P7.3) does not need O1/O6.
If O6 is adopted later it must be treated as a **liveness-affecting change**
(threshold re-validation + a sequence regression test at both resolutions). O1 is
orthogonal. No optimization is implemented or begun here.

---

## 19. Risks and limitations

| # | Risk | Severity | Mitigation / status |
|---|---|---|---|
| R1 | **Replay video, moved photos, 3-D masks pass** (`NOT RELIABLY DETECTABLE`) | High (security) | Documented as the core limitation in the module docstring and operator docs; never described as spoof-resistant; the remaining defence is human/operator supervision |
| R2 | **Genuine motionless users are rejected** (`SPOOF`) | High (availability) | retry prompt wording; `static_ratio_floor` is the tuning knob; false-reject rate **unmeasured** until an authorized evaluation |
| R3 | **Integer-quantized landmarks** limit motion resolution | Medium | all distances normalized by face height; thresholds must be set for the smallest supported face size; sub-pixel methods excluded |
| R4 | **Often no landmarks at all** → frequent `UNKNOWN` | Medium | treated as a normal condition; `pose_policy="optional"` upstream means quality can accept a landmark-less face, so liveness will say `UNKNOWN` where quality said OK. Visible in operation, and the honest outcome |
| R5 | **Thresholds are all TBD** | High | no `LIVE` may be claimed as validated; §15 forbids invention; implementation cannot be accepted without a calibration checkpoint |
| R6 | **FPS-dependence of the existing verifier is not fixed** (D-2) | Medium | liveness is fps-independent; the verifier's frame-count window remains as-is and is out of P7.2 scope |
| R7 | **Streak-survives-disappearance defect (D-1) remains on the non-liveness path** | Medium | unchanged behaviour preserved deliberately (no unrequested fix); the liveness path closes it via `reset()`; fixing the old path needs its own authorization |
| R8 | **A frozen camera looks like a still photo** | Low | documented ambiguity; outcome is `SPOOF` or `UNKNOWN`, both fail-closed |
| R9 | **Added latency** to reach `LIVE` (≈ window duration) | Medium | interleaved design makes time-to-event `max(window, 3 frames)`; the window must be as short as evidence allows; **TBD** |
| R10 | **Owner/operator expectation gap** — "we added liveness" may be heard as "we are secure" | High (governance) | §4.3 and §16 require the limitation statement to travel with the feature (README/ARCHITECTURE) at implementation time |
| R11 | **No UI to explain retries** | Medium | console-only today; a real prompt belongs to a future kiosk milestone; `operator_checkout` remains the documented recourse |
| R12 | **Untested against real faces** | High | P7.2 ran nothing; P7.4 (validation) is required before any effectiveness statement |

**Unresolved questions carried forward:** (a) are the staticness and rate
thresholds simultaneously satisfiable at the measured ~5 fps full-frame rate?
(b) does YuNet assign landmarks *consistently* across frames for a moving face, or
is the ordering stable while the positions jump (the 5-point identity is fixed, but
quantization jumps are not)? (c) what is the real distribution of
zero-displacement windows for genuine users? All three require measurement
(P7.4); none may be assumed.

---

## 20. Acceptance criteria

| # | Criterion | Status in this checkpoint |
|---|---|---|
| 1 | Git baseline verified | **met** (§2.1) |
| 2 | Existing architecture verified from source | **met** (§3) |
| 3 | Liveness absence verified from source | **met** (§2.3) |
| 4 | Threat model documented | **met** (§4) |
| 5 | A1/A2 recommendation evaluated against actual source | **met** (§5) |
| 6 | Replay-video limitations explicitly documented | **met** (§4.2, §13.3, §16) |
| 7 | Three-outcome contract defined | **met** (§7) |
| 8 | Only `LIVE` passes the future gate | **met** (§7.5) |
| 9 | `UNKNOWN` and `SPOOF` fail closed | **met** (§7.4, §11.3) |
| 10 | FPS-independent temporal design proposed | **met** (§8) |
| 11 | State machine and transitions defined | **met** (§9) |
| 12 | Identity-binding design specified | **met** (§10) |
| 13 | Reset conditions defined | **met** (§11) |
| 14 | API integration contract proposed | **met** (§12) |
| 15 | Privacy and security requirements documented | **met** (§13) |
| 16 | Performance budget separated from measured facts | **met** (§14) |
| 17 | Thresholds are not invented | **met** (§15) |
| 18 | Attack coverage matrix completed | **met** (§16) |
| 19 | Test strategy documented | **met** (§17) |
| 20 | Optimization interactions documented | **met** (§18) |
| 21 | Documentation reviewed for consistency | **met** (§21 and the cross-references in this file) |
| 22 | No implementation or runtime mutation performed | **met** (no `src/`, `tests/`, config, Docker, `.env`, DB, camera or Git write) |
| 23 | All changes within authorization | **met** (three docs touched: this file plus the two status docs) |

### 20.1 Additional criteria for the future implementation (P7.3)

- The gate has exactly one code path to an attendance call, and it is an `and`
  containing `LIVE`.
- `consume_live()` is the only way to authorize; it is single-use and TTL-checked.
- Every invalidation in §11.1 has a unit test asserting `UNKNOWN` **and** that the
  attendance engine was not called.
- `TemporalVerifier.reset()` is called on every liveness reset (closing D-1 for the
  new path), with a test asserting the old streak cannot authorize.
- Disabled-stage behaviour is byte-identical to today (existing suites + an
  explicit regression).
- No landmark, box, ID or geometry appears in any log line or error message.
- The limitation statement (§16 summary) appears verbatim in the module docstring
  and the operator documentation.

---

## 21. Next checkpoint and authorization boundary

**This checkpoint stops at the architecture.**

Not started and not authorized by this document: P7.3 (implementation), any
executable liveness code, any `src/` or `tests/` change, any config key, any
pipeline wiring, embedding caching (O1), detection-resolution reduction (O6),
frame sampling (O2), concurrency changes (O5), any experiment or data collection,
and any Git write.

The next step is **owner review of this document**. If accepted, this sequence
applies, each step independently authorized:

1. **P7.2 Review & Acceptance** — decide whether the interleaved ordering (§6.2),
   the narrowed A1 (§5.1), the single-`SPOOF`-condition rule (§7.3) and the
   membership rule (§10.4) are the intended design. These are the four substantive
   departures from the plan and are best reviewed together.
2. **P7.2a (optional, recommended) Threshold Calibration Design** — specify *how*
   the TBD values in §15 would be measured and with what data, before any code.
3. **P7.3 Liveness Implementation** — only after (1) and, ideally, (2).

**Position at the end of this checkpoint:**

- `P7.1 — BASELINE: COMPLETE — ACCEPTED WITH FINDINGS`
- `P7.2 — LIVENESS ARCHITECTURE: COMPLETE — AWAITING OWNER REVIEW`
- `P7.3 — LIVENESS IMPLEMENTATION: NOT AUTHORIZED`
- `OPTIMIZATION IMPLEMENTATION: NOT AUTHORIZED`
