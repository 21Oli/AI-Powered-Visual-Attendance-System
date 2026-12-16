# ARCHITECTURE.md

Technical architecture and architectural decisions for the AI-Powered
Visual Attendance System. This file records decisions as they are made.

## 1. Core principle: Identity ≠ Recognition ≠ Attendance

The three concerns are deliberately separate components:

* **Identity** — who is this person? (enrollment records, face samples,
  embeddings per employee)
* **Recognition** — how confident are we that a detected face belongs to
  that person? (similarity scores, thresholds)
* **Attendance** — should this recognition create an attendance event?
  (temporal verification, business rules, duplicate protection)

Pipeline:

```text
Camera → Face Detection → Face Quality → Recognition → Confidence
       → Temporal Verification → Attendance Decision → Attendance Event
```

A recognized face does not automatically produce an attendance event.
Each stage is an independent module in `src/` and is individually testable.

## 2. Code organization

* `notebooks/` — experimentation and demonstration.
* `src/` — reusable production code. Stable logic graduates from
  notebooks into `src/`.
* `tests/` — pytest suite; every roadmap step ships a verification test.

## 3. Decisions log

### D1 — Python 3.14 with empirical verification (Step 01)

The development machine has Python 3.14.7 only. Wheel support for the
Phase 1 stack was verified on PyPI before choosing it:

* `onnxruntime` 1.30.0 — official `cp314` Windows x64 wheels.
* `mediapipe` 1.0.1 — `py3-none` Windows wheels (classifiers lag at 3.12;
  importability is verified empirically in Step 05).
* `opencv-python` 5.0.0.93 — installed and imported successfully on 3.14.

**Fallback policy:** if any future package fails to install or import on
3.14, recreate the venv on Python 3.12 (maximum CV-stack compatibility)
and pin the interpreter version in this document and the README.

**Package timing policy:** `requirements.txt` contains only the packages
the implemented steps actually use (currently numpy, opencv-python,
python-dotenv, pytest). `mediapipe` is added in Step 05 (face detection);
`insightface` + `onnxruntime` in Step 08 (embeddings). This keeps commits
honest and confines version risk to the step that introduces a package.

### D2 — Logging foundation is a separate, minimal module (Step 01)

`src/logging_setup.py` provides `get_logger(name)`: a console handler
(stderr) plus a rotating file handler under `data/logs/` (5 MB × 5
backups). Configuration is idempotent — repeated calls never duplicate
handlers. Level and directory come from `LOG_LEVEL` / `LOG_DIR` (see
`.env.example`). Step 02 (`src/config.py`) builds on this contract.

### D3 — Biometric data never enters Git

`data/employees/`, `data/face_samples/`, and `data/embeddings/` are
git-ignored. The repository contains only directory skeletons (`.gitkeep`).
Model weights under `models/` are likewise ignored (downloaded at runtime
by the libraries in later steps).

### D5 — Configuration: env-vs-constants split, fail-fast, no import side effects (Step 02)

`src/config.py` is the single source of truth for configuration:

* **Environment variables only for environment-specific values**:
  `APP_ENV`, `DEBUG`, `DATA_DIR`, `LOG_DIR`. Application constants
  (camera index/frame size, face-processing thresholds, enrollment
  sample counts) are frozen dataclass instances in `src/config.py` —
  they must not migrate into `.env`. `.env.example` documents this split.
* **Frozen everything**: all configuration objects are frozen
  dataclasses; there is no global mutable state. Future steps tune
  thresholds in this one module instead of scattering magic numbers.
* **Fail fast**: invalid constants raise `ValueError` at import; invalid
  environment values raise `ConfigError` (a `ValueError` subclass) from
  `load_settings()`.
* **Working-directory independence**: `PROJECT_ROOT` derives from
  `__file__`; relative env paths anchor to `PROJECT_ROOT`. Verified by a
  subprocess test importing the module from a foreign cwd.
* **No import side effects**: importing `src.config` creates no
  directories, opens no devices, and imports no CV/ML stack. Directory
  creation happens only via explicit `ensure_directories()` at startup.
* **Logging continuity**: Step 01's `src/logging_setup.py` contract is
  unchanged; `LOG_LEVEL`/`LOG_DIR` remain the interface between the two
  modules.

### D6 — Employee identity is a pure, frozen model (Step 03)

`src/employee.py` defines the identity layer's contract:

* **Pure standard library.** The model depends on nothing beyond the
  Python stdlib — no OpenCV, mediapipe, insightface, numpy, database
  drivers, or network services. Verified by a fresh-interpreter test.
* **Frozen dataclass.** Instances are immutable; the recognition and
  attendance layers later *reference* employees by `employee_id` but
  never mutate or extend this model with biometric fields (embeddings,
  face samples, confidence, attendance state).
* **Validation at construction**, never coercion: empty/whitespace
  IDs or names, non-boolean `is_active`, and naive `created_at`
  datetimes all raise `EmployeeValidationError` (a `ValueError`).
* **Minimal documented normalization**: `employee_id` is trimmed only
  (leading zeros, hyphens, underscores, and case are preserved —
  real business IDs must survive); `full_name` is trimmed with
  internal whitespace collapsed to single spaces, case preserved.
* `created_at` is timezone-aware only (defaults to `datetime.now(UTC)`).
* `to_dict()` is an explicit dict serialization for
  logging/tests/interchange — it is **not** persistence. Uniqueness of
  `employee_id` is a storage-layer concern enforced in later steps.

### D7 — Camera service: strict lifecycle, injected backend (Step 04)

`src/camera.py` defines the pipeline's frame source:

* **Single backend, injected for tests.** `cv2.VideoCapture` is the only
  camera backend (already a pinned dependency — no new frameworks);
  tests replace it deterministically at `src.camera.cv2.VideoCapture`
  so the suite runs without physical hardware.
* **Configuration flows one way**: all camera parameters come from
  `src.config.CAMERA` (Step 02); the module hardcodes nothing.
* **Fail fast, never fabricate**: a failed open raises
  `CameraOpenError` after releasing the half-initialized handle (no
  leak, clean retry); a failed read returns `(False, None)` — stale or
  synthetic frames are never returned to callers.
* **Lifecycle errors**: `CameraStateError` guards misuse (read before
  open, re-open while open); `release()` is idempotent, logs its own
  failures, and never masks an in-flight exception from a `with` block.
* **Import hygiene**: importing the module touches no device —
  acquisition happens only on explicit `open()` / `__enter__`.
* Deferred by design: reconnection, background streaming, multi-camera
  management, and liveness are later-phase concerns.

### D8 — Face detection: YuNet via FaceDetectorYN, operator-supplied model (Step 05)

`src/face_detection.py` adds the first recognition-pipeline component:

* **Backend**: `cv2.FaceDetectorYN` (YuNet) — verified empirically that
  opencv-python 5.0.0.93 ships no cascade XMLs and no bundled YuNet
  model, making legacy cascade usage impossible without a runtime
  download (not permitted). FaceDetectorYN is part of the existing
  pinned opencv wheel: **no new dependency**.
* **Model lifecycle**: the ONNX model file is operator-supplied at
  `models/yunet.onnx` and is never auto-downloaded or auto-created;
  `load()` is explicit, idempotent, and raises `FaceDetectorLoadError`
  with an actionable message when the file is missing or corrupt.
* **Contract**: frames are BGR uint8 `(H, W, 3)`; invalid inputs raise
  `FaceDetectionInputError` (a `ValueError` subclass); backend failures
  raise `FaceDetectorError` and are never misreported as "no faces";
  the caller's frame is never mutated.
* **Results**: `FaceDetection` dataclass — `(x, y, width, height)`
  pixel boxes, clamped to frame bounds; confidence is
  backend-supplied only (never invented), filtered when non-finite.
* **Configuration**: score threshold flows from
  `FACE_PROCESSING.detection_confidence` (Step 02); no constants are
  hardcoded in the detector module.

### D9 — Face quality: pure deterministic metrics, policy split (Step 06)

`src/quality.py` gates image quality between detection (D8) and
enrollment (Step 07):

* **Pure metric layer.** No camera (frames and `FaceDetection` results
  are caller-supplied), no model load, no filesystem, no network, no
  enrollment, no persistence. Importing or constructing the assessor
  performs no side effects.
* **Two explicitly separate concerns.** `assess_face()` is per-face
  *image* quality (size, Laplacian-variance sharpness, grayscale mean
  brightness, optional landmark orientation proxy);
  `assess_frame_faces()` is the *face-count policy* only
  (`no_faces` / `multiple_faces` / `None`). A policy-rejected
  multi-face frame never blocks per-face assessment — future phases
  can score each face independently.
* **Explicit decisions, stable reasons.** Results are frozen
  dataclasses with an `ACCEPT`/`REJECT` decision enum and a
  machine-readable `FaceQualityReason` naming the single first-failed
  check in a documented stable order. Measured metrics are always
  reported when computable — even on rejection; metrics that could
  not be computed stay `None` (never invented). Contract-violating
  inputs raise `FaceQualityInputError` (a `ValueError`), mirroring
  Step 05; valid-but-unusable inputs (out-of-frame box) are documented
  rejections, not exceptions.
* **Configuration centralization.** All thresholds live in the frozen
  `QualityConfig` (`src/config.py`, ARCHITECTURE.md D5): defaults are
  initial, testable calibration starting points — never claims of
  production biometric accuracy — and are tuned in Phase 2 in exactly
  one place.
* **Pose honesty.** The orientation check is a geometric landmark
  proxy (nose-tip offset from the eye midpoint, normalized by box
  width/height) — **not** 3D pose estimation. Without landmarks the
  check is skipped (`pose_policy="optional"`, metrics `None`) or
  rejects (`pose_policy="required"`, `no_landmarks`); values are
  never synthesized.
* **Backward-compatible detector extension.** `FaceDetection` gained
  an optional `landmarks` field populated only from real backend rows
  (15-column YuNet format); legacy 5-column behavior and construction
  sites are unchanged, guarded by regression tests.

### D10 — Enrollment: bounded session orchestration, staged persistence (Step 07)

`src/enrollment.py` consumes Steps 03–06 and hands accepted face
samples to Step 08. It owns no new algorithms — only orchestration,
limits, and safe persistence:

* **Injectable pipeline.** Camera factory, detector, assessor,
  enrollment config, and `AppSettings` are constructor parameters;
  tests run without a webcam, the YuNet model, or any real data
  directory. Importing or constructing the service performs no
  camera/model/filesystem side effects; directory creation happens
  only inside a real persistence run.
* **Explicit statuses, non-overloaded errors.** COMPLETED /
  CANCELLED / FAILED never collapse into a boolean. Bad identity input
  or traversal-shaped IDs raise `EnrollmentInputError` before capture;
  existing enrollment data raises `DuplicateEnrollmentError` before
  the camera opens; staging/publish failures raise
  `EnrollmentPersistenceError` after best-effort cleanup. Camera
  read failures and quality/face-count rejections are *attempts*
  (bounded by `EnrollmentConfig.max_capture_attempts`), while camera
  open errors and detector/assessor exceptions are fatal session
  errors — a hardware failure can never be misread as "keep trying".
* **Bounded sessions.** `min_samples` → COMPLETED; caller
  `should_cancel` (polled before every attempt) → CANCELLED with
  nothing persisted, even mid-session after the minimum was reached;
  attempt budget exhausted → FAILED. Release happens on every exit
  path.
* **Traversal-proof, deterministic storage.** Employee IDs are
  percent-encoded into directory names (dots encoded → no `..`) while
  the manifest carries the exact ID (`format_version: 1`). Existing
  enrollments are never overwritten; enrollment existence is defined
  by the published manifest, published samples-first via rename and
  manifest-last via `os.replace`.
* **Biometric hygiene.** Face crops stay in the already-ignored
  `data/face_samples` tree; no image data is logged, echoed, or
  uploaded; on failure only current-attempt artifacts (tracked paths)
  are removed; pre-existing and unrelated employees are untouched.
  Duplicate handling is byte-level only — biometric similarity is
  explicitly a Step 08+ concern.

### D11 — Face embeddings: SFace crop-only generation, validated outputs (Step 08)

`src/face_embedding.py` turns accepted face crops into validated
float32 vectors — generation only (matching is Step 10, persistence
is Step 09):

* **Backend choice: SFace (`cv2.FaceRecognizerSF`), with evidence.**
  The documented insightface ArcFace path (`ArcFaceONNX.get` →
  `face_align.norm_crop`) *requires five landmarks*; Step 07
  deliberately persists plain crops without landmarks or source
  frames, so that path is not usable on the existing data as-is.
  SFace's documented preprocessing (crop → 112×112 blob, scale 1,
  mean 0, BGR→RGB) works directly on a plain crop, is Apache-2.0
  licensed (D4), and uses the DNN loader bundled in the pinned
  opencv-python wheel — **no new dependency, no `onnxruntime`**.
* **Crop-only honesty.** The alignCrop/landmark workflow remains the
  reference accuracy path; without alignment, SFace embedding
  accuracy is unknown until measured on real footage (Phase 2).
  Documented as a limitation rather than hidden.
* **Explicit lifecycle, injectable inference.**
  `FaceEmbedder(model_path, expected_dimension, normalize_output,
  backend_factory)`; `load()` is explicit and idempotent;
  construction/import perform no camera/model/filesystem/network
  side effects. The ONNX artifact is operator-supplied at
  `models/sface.onnx` (`DEFAULT_MODEL_PATH`), never downloaded.
* **Typed errors, validated outputs.** `FaceEmbeddingInputError`
  (ValueError) for bad crops (None/empty/wrong shape/dtype);
  `FaceEmbeddingModelError` for missing/invalid artifacts and init
  failures; `FaceEmbeddingOutputError` for inference/output failures
  (non-finite, wrong shape, contract dimension mismatch, zero norm —
  rejected, never divided by zero). L2 normalization happens only
  when `normalize_output=True` (contract-driven). Results are frozen
  with write-protected float32 vectors so callers can never mutate
  backend state. Error messages carry no image or vector content.
* **Biometric hygiene.** No persistence in this step; nothing is
  logged, uploaded, or written; Step 07's `.gitignore` protections
  are unchanged; tests use only synthetic crops and injected fakes.

### D12 — Embedding storage: validated per-employee record files, no silent overwrites (Step 09)

`src/embedding_storage.py` persists Step 08's validated embeddings
under the existing `AppSettings.embeddings_dir` (`data/embeddings/`,
D3) without competing directories or identity sources:

* **Format: `.npz` + JSON sidecar.** One array file per employee
  (`np.savez` write, `np.load(allow_pickle=False)` read — pickle and
  object arrays are structurally excluded) plus a small validated
  JSON sidecar (schema `format_version: 1`: exact employee ID,
  declared dimension, dtype marker, UTC `stored_at`). Chosen over a
  text codec for value-exactness and over SQLite/any DB for zero new
  dependencies. Face images are never part of embedding storage.
* **Single identity source-of-truth.** IDs are validated through the
  existing `Employee` model rules and Step 07's traversal-proof
  percent-encoding (dots encoded); enrollment manifests are never
  read or modified, and no employee is created by a storage request.
  Verifying that a recognized match is an enrolled employee is left
  to Step 10's policy.
* **Validation before write, re-validation on read.** Save rejects
  non-1-D, empty, non-finite (NaN/±inf), non-zero-norm violations and
  enforces the constructor's `expected_dimension` contract on save
  and load (cross-model dimension mismatches are typed format
  errors, never silent feature-space mixing). Load treats files as
  untrusted input and re-checks schema, ID association, readability,
  dtype, shape, and metadata-vs-array agreement on every call;
  corruption raises typed errors instead of degrading into an empty
  vector or an inclusive not-found answer.
* **No silent overwrite.** A record exists iff both files exist;
  `save()` refuses by default and `replace=True` is the explicit,
  documented update path. Non-replacing publication hard-links staged
  files into place so a concurrent winner surfaces as a duplicate
  error rather than being clobbered; replacing publication is one
  `os.replace` per file, array first and sidecar last, so a crash can
  leave an unpublished array but never a declared record without
  validated metadata. Failed attempts clean only their own artifacts.
* **Biometric hygiene.** Embeddings live only in the already-ignored
  tree; nothing is logged (counts and IDs only), uploaded, or echoed;
  tests use synthetic vectors in temporary directories. Returned
  records are frozen with write-protected vectors.

### D13 — Recognition: cosine decision over Steps 08/09, provisional thresholds, fail-closed eligibility (Step 10)

`src/face_recognition.py` implements the recognition stage between
storage (D12) and temporal verification (later phases):

* **Pure cosine decision, honest scale.** score = `a·b / (‖a‖‖b‖)`
  over validated float64 dot products, in [-1, 1]; inputs validated
  (1-D, non-empty, finite, equal dimensions, non-zero norms) on both
  query and candidates — zero-norm/NaN/inf vectors raise typed errors
  instead of producing scores, and no Euclidean distance or borrowed
  threshold is used. Because Step 08's crop-only mode stores **raw**
  embeddings, the literature's 0.6 *normalized*-feature threshold is
  deliberately NOT reused; `RecognitionConfig.min_similarity=0.36`
  and `min_margin=None` are documented **provisional** starting
  points requiring Phase 2 empirical calibration (D5 conventions).
* **Deterministic decision procedure.** Eligible candidates ranked by
  `(-score, employee_id)`; `NO_CANDIDATES` when nothing is eligible;
  `UNKNOWN` when best < threshold; `AMBIGUOUS` when a configured
  margin separates top two too narrowly; `MATCHED` otherwise.
  Boundary semantics are explicit (best == threshold ⇒ MATCHED;
  margin == boundary ⇒ MATCHED; equal top scores ⇒ AMBIGUOUS — ties
  never resolve into identity). Unknown/ambiguous results never
  carry an employee ID; results carry scores, status and a short
  reason — never crops or vectors.
* **Eligibility from existing authorities (no new identity store).**
  Candidates must have a published Step 07 enrollment manifest
  (the "enrollment exists" marker) and pass the active gate — trusted
  from the manifest's recorded `is_active` (Step 07 semantics) or
  overridden by an injectable `active_lookup`. Manifests are untrusted
  input: unreadable/malformed/schema-mismatched/identity-contradicting
  manifests raise `ManifestIntegrityError` (fail-closed default;
  documented `"skip"` policy is the operator escape hatch). Inactive
  employees are excluded from decisions — never deleted or modified.
* **Failure honesty.** Corrupt stored records (explicit candidate
  requests) surface as their typed Step 09 errors; a record vanishing
  between listing and load raises `RecognitionStorageError`; embedder
  failures raise `RecognitionModelError` — none of these ever
  degrade into an ordinary unknown-person result.
* **Model compatibility honesty (D12 unchanged).** Step 09 sidecars
  record no model identifier and none was invented; dimension
  equality is not claimed to prove provenance. The documented remedy
  is operational: one known, consistent embedding-model generation
  per deployment (re-embed after model changes). No metadata format
  change was made — existing records stay byte-compatible.
* **Composition not bypass.** The recognizer uses only the public
  Step 09 storage API (`list_employee_ids`/`load`) plus a public
  `safe_dir_name` wrapper over Step 07's encoder so eligibility reads
  and writes share one path scheme; private storage files are never
  read directly. Auto-listed corrupt sidecars follow Step 09's
  documented skip-policy (tested composition: NO_CANDIDATES, never
  an identity decision).
* **Privacy & scope.** All computation is local; logs/results carry
  IDs, statuses, reasons and scores only. No temporal verification,
  liveness, unknown-face capture, attendance events, camera loop, or
  persistence of recognition results; tests are fake-backed (no real
  SFace artifact) and no recognition-accuracy claim is made.

### D14 — Temporal verification: conservative streak policy over Step 10 results, bounded state, one sequence per instance (Step 11)

`src/temporal_verification.py` implements the temporal stage between
single-frame recognition (D13) and attendance decisions (Step 13):

* **Composition not duplication.** The verifier consumes existing
  `RecognitionResult` values one at a time and invents no matching,
  thresholds, storage, or manifest logic; a `MATCHED` result without
  a valid employee ID is refused with a typed error (contract
  violation — never de-escalated into non-evidence).
* **Conservative evidence policy.** Only consecutive `MATCHED`
  frames for the **same** employee ID build a streak;
  `UNKNOWN`/`AMBIGUOUS`/`NO_CANDIDATES` are never positive evidence
  and **interrupt** it (uncertain instants cannot contribute to or
  preserve a verification). A matched frame for a different ID
  discards the old streak (cross-ID evidence never combines).
  `VERIFIED(employee_id)` requires `min_consistent_frames`
  consecutive consistent frames; interrupted results carry
  `employee_id=None` so prior evidence can never be re-reported as a
  newly verified identity.
* **Bounded, minimal state.** Retained evidence is one candidate ID,
  one counter, and a bounded deque of at most `window_frames` recent
  statuses (deterministic oldest-first advance). No frames, crops,
  embeddings, scores, or names; logs carry counters/statuses/reasons
  only — never IDs or biometric data. IDs are preserved verbatim
  (`"007"`, `"EMP-0042"`). No persistence, camera, model, or network
  at import or construction time (subprocess-verified).
* **Session semantics.** One verifier manages one tracking sequence;
  the caller owns one instance per tracked face / camera session
  (instances share no state; `reset()` is instance-scoped and clears
  streak + window). Frame order is the caller's feeding order — no
  sequence numbers are invented. Post-verification frames are
  idempotent state reporting (no recurring verification events);
  verification ends the moment a non-MATCHED frame arrives, so an
  identity cannot remain verified without new evidence.
* **Provisional defaults, honest scope.**
  `TemporalVerificationConfig(min_consistent_frames=3,
  window_frames=10)` are initial engineering defaults requiring
  Phase 2 real-camera calibration; strict validation rejects
  bool/float and impossible (`window < min_consistent`) settings.
  Temporal verification is **not** an attendance event and no
  real-camera accuracy is claimed.

### D15 — Unknown-face handling: conservative outcomes over Steps 10/11, bounded unresolved-episode policy, no identity leakage (Step 12)

`src/unknown_face_handler.py` sits between temporal verification
(D14) and future attendance decisions (Step 13), doing nothing but
handling unresolved faces conservatively:

* **Trust boundary.** `observe_temporal()` is authoritative: only a
  `VERIFIED` temporal result is treated as a temporally verified
  presence (`NO_ACTION`, or `EPISODE_ENDED` when it resolves an
  active episode) and the outcome carries no identity;
  `COLLECTING`/`INTERRUPTED` stay unresolved observations.
  `observe_recognition()` is observability-only: raw `MATCHED` is
  classified `MATCH_UNVERIFIED` — a single-frame match is never an
  identity here. No entry point can assign an identity to an unknown,
  ambiguous, or unverified face, and attendance events are not
  generated.
* **Deterministic episode/cooldown policy.** One `OBSERVED` alert
  opens an episode per caller-managed session key; unresolved frames
  within `episode_cooldown_seconds` of the alert are `SUPPRESSED`
  (countered); the cooldown does not refresh and the episode expires
  exactly at alert + cooldown (lazy, injectable monotonic clock), so
  stale state never suppresses observations indefinitely, and a
  `VERIFIED` result or `reset()` ends an episode explicitly.
* **Bounded minimal state, no person claims.** At most `max_sessions`
  tiny episode records (LRU eviction); no frames, crops, embeddings,
  names, IDs, scores, or audit trail are retained or persisted.
  Without a stable face-track identifier, suppression is a
  caller-managed session policy — repeated suppressed frames are not
  proof of one person, and unknown people are never merged or
  distinguished by appearance.
* **Fail-safe inputs, limits documented.** Typed errors for wrong
  result types, synthetic bogus statuses, contract violations
  (`MATCHED`/`VERIFIED` without identity), oversized/whitespace
  session keys (never truncated), and non-callable clocks; defaults
  (`UnknownFaceConfig`) are engineering starting points pending
  Phase 2 calibration; real-camera integration remains future work.

### D16 — Attendance-event engine: temporal-verification trust boundary, bounded non-refreshing check-in cooldown, clock separation, no durable storage (Step 13)

`src/attendance.py` converts temporally verified identities into
structured check-in decisions and preserves the identity /
recognition / attendance separation:

* **Trust boundary (recognition never becomes attendance).** Only a
  structurally valid `VERIFIED` `TemporalVerificationResult`
  authorizes a decision; `COLLECTING`/`INTERRUPTED` yield
  `NOT_VERIFIED`; raw `RecognitionResult` values are rejected input,
  so a single-frame `MATCHED` can never create an event. Malformed
  results, invalid clock outputs, and contract violations fail
  safely with typed errors — never a fabricated event; inputs are
  never mutated and IDs stay verbatim (`"007"`, `"EMP-0042"`). An
  optional injectable `active_lookup` (the Step 10 hook pattern, no
  new manifest/storage reads) gates inactive employees
  (`INACTIVE_EMPLOYEE`); nothing is invented when the hook is absent.
* **Event & decision schema.** Frozen `AttendanceEvent(event_id,
  employee_id, event_type=CHECK_IN, occurred_at)` with the timestamp
  normalized to UTC (naive datetimes rejected) and a documented,
  validated `uuid4().hex` ID default (injectable factory); frozen
  `AttendanceDecision` exposes the event only on `EVENT_CREATED` —
  suppressed or unverified decisions never fabricate one. No crops,
  frames, embeddings, similarity diagnostics, or unknown-person data
  are carried or logged (statuses/counts only).
* **Duplicate suppression: in-memory, bounded, non-refreshing.** One
  `CHECK_IN` per employee per `check_in_cooldown_seconds=300.0`; the
  anchor is the created event's monotonic instant; boundary exact
  (elapsed `< cooldown` suppressed, `== cooldown` accepted); repeated
  frames never refresh the anchor, so the interval expires
  deterministically; employees tracked independently; anchors LRU-
  bounded at `max_tracked_employees=64` (worst case after eviction:
  one extra event); `reset()` clears one or all anchors. **Honest
  scope:** protection holds only for the engine-instance lifetime —
  restarts lose it; this is explicitly NOT durable storage,
  database-level, or cross-process exactly-once delivery, and no
  audit trail is written.
* **Explicit clock separation.** `clock_wall` (timezone-aware, naive
  and non-datetime outputs rejected) produces event timestamps;
  `monotonic_clock` (finite outputs enforced) governs suppression —
  backward wall-clock movement can neither bypass duplicate
  protection nor expire anchors. Defaults (`AttendanceConfig`) are
  initial engineering values, not calibrated workplace policies;
  real attendance business rules (check-out, shifts, lateness,
  daily dedup) and durable storage belong to Phase 2 / later
  approved steps. Big picture: the future orchestration layer feeds
  Step 11 verified results into the engine and consumes the frozen
  decision; the engine is not wired into the camera loop.

### D17 — Step 14 evaluation methodology: software regression vs empirical CV status, privacy-safe notebook, evidence labeling (Step 14)

`notebooks/09_phase1_evaluation.ipynb` +
`reports/phase1_evaluation.md` record Phase 1 evaluation evidence
under one rule: **every reported number is labeled** MEASURED /
TEST COVERAGE / NOT RUN / BLOCKED / NOT MEASURED, with its exact
reason when evidence is unavailable.

* **Two-track status (never conflated).** Software regression is
  deterministic (654 tests, no camera/model/network) and is the
  bankable signal; empirical computer-vision evaluation (detection
  precision/recall on annotated ground truth, quality under real
  lighting/pose, FAR/FRR recognition accuracy, spoof resistance) is
  **BLOCKED** on artifacts (sface.onnx) and consented labeled data —
  a missing-artifact environment record, not a code failure, and
  never a reason to weaken tests or fabricate metrics.
* **Notebook safety contract.** No camera opened at run time, nothing
  enrolled, production `data/` never read or written (all
  embedding experiments run in private temp dirs), no biometric
  prints, and no downloads; the only real-model cell (local
  `yunet.onnx` on a synthetic frame) is explicitly opt-in, and real
  content measurements are deferred until consented datasets exist.
* **Metrics honesty.** The IoU matching criterion for future
  detection evaluation is pre-defined in the notebook; thresholds
  are exercised with synthetic rows only and are labeled provisional
  (D5); no FAR/FRR or accuracy is ever inferred from synthetic unit
  tests; duplicate-suppression correctness is in-software and
  explicitly not a durable/cross-process exactly-once claim (D16).

### D19 — Durable attendance composition: engine and store stay authoritative, four explicit outcome states, no automatic retry (Phase 2, P2-2)

`src/attendance_persistence.py` (`DurableAttendanceService`) composes
the Step 13 engine and the P2-1 store without changing either. The
single new decision is what to do when a created event fails to
persist — answered explicitly, never by presenting an uncertain write
as a durable check-in.

* **Composition, not duplication.** The temporal result is passed to
  the engine unmodified and the decision is consumed as produced; the
  event object, if any, is appended exactly once via the store's
  public `append`. No decision logic, cooldown, threshold, or schema
  logic is re-implemented here. Collaborators are validated
  structurally (callable `update`/`append` — the engine's injectable
  pattern), so doubles can replace them in tests; construction does
  no filesystem work.
* **Four explicit outcome states** on the frozen
  `DurableAttendanceOutcome`: `NO_EVENT` (engine decided without an
  event — nothing appended, decision carried verbatim), `PERSISTED`
  (append returned; fsync confirmed), `PERSISTENCE_REJECTED`
  (append raised `AttendanceStoreInputError` — a **confirmed**
  failure: the store's input rejections occur before any write, so
  the journal is provably unchanged and the record is definitively
  absent), and `PERSISTENCE_UNCONFIRMED` (any other store error — an
  **uncertain** outcome: bytes may or may not have reached the
  journal). Both failure states carry the original exception object
  unmodified alongside the exact event and a short reason.
* **No automatic retry (deliberate).** After an uncertain append the
  journal may already hold the record (appends cannot be retracted),
  so a silent re-append could duplicate it; reconciliation by
  `event_id` belongs to the caller/operator layer. Engine input
  errors propagate unchanged (no append); only the store's documented
  error family maps to the unconfirmed state — other store exceptions
  propagate unlabeled as programming errors.
* **Scope honesty.** Live mode, smoke mode, and the CLIs are not
  wired to this service in P2-2 (no caller yet); cooldown anchors
  remain engine-instance-lifetime in P2-2 (restart recovery arrived
  in P2-3, D20); check-out/daily-dedup business rules remain future
  Phase 2 steps.

### D4 — Dependency licensing note

`insightface`'s library code is MIT, but its pretrained model packages
(buffalo/raccoon families) are licensed for **non-commercial research
only**. This is acceptable for a portfolio/educational project; a
production deployment would require commercially licensed models or
self-trained embeddings. Recorded here so the constraint is visible
before Step 08.

### D18 — Durable attendance event store: append-only JSON Lines journal, enforced five-key envelope, salvage-or-truncate torn-tail recovery (Phase 2, P2-1)

`src/attendance_store.py` (`AttendanceEventStore`) closes the Step 13
"no durable storage" gap at the storage layer only — it consumes
already-validated `AttendanceEvent` values and performs no face
processing, no engine logic, no camera work, and (in this step) no
live-mode wiring.

* **Format and privacy envelope (enforced, decorative-free).** One
  UTF-8 JSON object per line at `<DATA_DIR>/attendance/events.jsonl`
  with exactly `schema_version: 1`, `event_id`, `employee_id`,
  `event_type`, `occurred_at` (ISO-8601, UTC). The five-key set is
  enforced symmetrically: appends serialize nothing else, and loads
  reject extra keys outright — biometric, diagnostic, or merely future
  fields are typed corruption, never silently reinterpreted. No
  crops/images, embeddings, similarity scores, or unknown-person data
  are written or read. IDs stay verbatim (`"007"` stays `"007"`).
* **Append policy — safe append, not rewrite-per-event.** Normal
  appends use `open("a")` (O_APPEND) + `flush()` + `os.fsync()`, one
  record at a time; the whole-list rewrite cost grows with journal
  size and was explicitly not chosen. A record is "persisted" only
  after fsync returns; every failure raises
  `AttendanceStorePersistenceError` and the caller must treat the
  event as **unconfirmed**. Tested honesty: an fsync failure cannot
  retract already-buffered data, so the record may still be present —
  the store reports the uncertainty instead of pretending.
* **Torn-tail recovery (documented, never silent mid-file
  discards).** After an interrupted append, loading excludes an
  incomplete trailing fragment and *reports* it
  (`incomplete_trailing_record=True`); corruption of any other kind —
  malformed JSON, unknown schema version, invalid field, empty line —
  raises with the exact journal line number. Appending over a torn
  tail repairs it first: a trailing fragment that is a fully valid
  record is salvaged by appending the missing newline (pure append,
  record preserved); otherwise the complete-line prefix is
  republished via staged temp file → fsync → atomic `os.replace`
  (the Step 09 pattern) — the store's only rewrite path. A failed
  repair raises and leaves the journal byte-unchanged (tested), so
  mid-file corruption can never arise from the repair itself.
* **Validation policy.** Loading re-derives each record through the
  frozen `AttendanceEvent` constructor after schema checks; naive
  timestamps, unknown event types, wrong types, empty IDs, missing or
  duplicate keys are typed errors carrying line numbers. A missing
  journal is the normalized empty history; empty-but-present content
  is corruption, not emptiness. Unauthenticated, untrusted stored
  lines are treated with the same rigor as Step 09's sidecars.
* **Explicit non-goals (honest scope).** No cross-process file
  locking, no `event_id` uniqueness scan (retry/once policy belongs
  to the composition layer), fsync covers the file — not the
  directory entry — and there is no query/audit API yet (a later P2
  tool reads the journal read-only). Store touches no thresholds, no
  engine behavior, and no live-mode wiring in P2-1.

### D20 — Restart recovery of cooldown anchors: read-only replay, wall-to-wall ages, explicit clock-skew policy (Phase 2, P2-3)

`src/attendance_recovery.py` (`recover_cooldown_anchors`) replays
persisted attendance events into a fresh engine's cooldown state so
duplicate suppression survives a restart. Replay is read-only and the
engine stays the single cooldown authority; the journal schema, the
P2-1 store, and the P2-2 outcome contract are unchanged.

* **Additive engine API only.**
  `AttendanceEngine.restore_suppression_anchor(employee_id,
  *, elapsed_seconds)` places one anchor at
  `monotonic_now - elapsed_seconds` in the *current run's* monotonic
  domain and returns `False` when the age already meets or exceeds
  the configured cooldown (expired — equivalent to no anchor, nothing
  stored). Validation, bounded-state (LRU eviction beyond
  `max_tracked_employees`), and the cooldown constant are exactly the
  engine's own; a wall timestamp is never stored as or compared as a
  monotonic value.
* **Replay semantics (deterministic).** The journal is loaded in full
  through the store's `load_events()` **before** any engine mutation,
  so a failed load can never leave a partially recovered engine;
  `CorruptAttendanceJournalError` /
  `UnsupportedJournalSchemaVersionError` propagate unchanged (a failed
  load is never treated as an empty journal). Only `CHECK_IN` records
  count (explicit allowlist — future event types never silently
  affect check-in suppression); per employee the latest record by UTC
  `occurred_at` wins, ties resolved by journal position (later wins) —
  deterministic under out-of-order timestamps and under the store's
  documented duplicate-`event_id` retry limitation (duplicates carry
  identical timestamps and collapse to one anchor). Restores apply in
  first-seen journal order. A torn trailing fragment is excluded by
  the store's documented load semantics and never restores an anchor;
  the `incomplete_trailing_record` flag is passed through on the
  frozen `CooldownRecoveryReport` (restored IDs, expired and clamped
  counts, records scanned). No event is created and nothing is
  appended; the journal bytes are never modified.
* **Clock-skew policy (explicit, conservative).** Ages are measured
  wall-to-wall (`wall_now - occurred_at`, both UTC-aware; `wall_now`
  is supplied by the caller — recovery reads no hidden clock) and
  translated once into the monotonic domain. Wall clock moved
  **backward** across a restart (event dated after `wall_now`): the
  negative age is clamped to zero — the employee is suppressed for
  the full cooldown from the recovery instant, erring on the
  no-duplicate side (worst case one *delayed* legitimate check-in,
  never a duplicate) and preserving the engine's anchor≤now
  invariant. Wall clock moved **forward**: the age inflates and an
  expired cooldown is simply not restored — worst case one additional
  check-in, exactly the engine's documented bounded-state worst case;
  no invented compensation is applied. Honest limit: cross-run
  cooldown precision is bounded by wall-clock reliability between
  runs; within a run, suppression remains monotonic-exact.
* **Scope honesty.** Recovery is not wired into live mode (no
  caller); it neither retries writes nor appends anything, and its
  log lines carry counts only — never employee IDs, never biometric
  content.

### D21 — Read-only attendance report CLI: deterministic operator inspection, three-exit contract, UTC half-open filters (Phase 2, P2-4)

`tools/attendance_report.py` is an on-demand, **strictly read-only**
inspection utility over the P2-1 journal. It reuses
`AttendanceEventStore.load_events()` and the event model unchanged,
adds zero decision logic, and never appends, truncates, repairs,
rewrites, or locks the journal (byte-identity asserted in every
journal-touching test). It is **not wired into the live attendance
workflow** (the live demo remains unconnected to persistence).

* **Deterministic presentation.** Listing is chronological by default
  with `(occurred_at, original_index)` as the stable sort key — equal
  timestamps resolve by journal position, the same documented
  tie-break the recovery selection uses. `--journal-order` is the
  explicit append-order alternative. Duplicate `event_id` records
  print as-is (the store's documented retry limitation is reported,
  not silently hidden by de-duplication).
* **UTC half-open date filters.** `--since D` is inclusive at D's
  00:00:00Z; `--until D` covers D's whole day, ending exclusive at
  the next midnight (so fractional seconds such as 23:59:59.999999Z
  are covered without `<=` microsecond edge arithmetic); `--day D` is
  `[midnight, next midnight)`, exclusive with the pair. The cached
  bound covers all events through the day, removing `-1 microsecond`
  fragility. Site-local timezone display/filtering is intentionally
  unsupported in this first version (the journal stores UTC only) —
  a documented limitation, not an oversight. Employee filtering is
  verbatim (IDs never normalized, `"007"` stays `"007"`), repeatable,
  exact-match only.
* **Three-value exit contract (argparse's default exit overridden;
  only `error()` is subclassed so `--help` keeps the ordinary
  `SystemExit(0)` path).** `0` success — including an empty journal
  (a normal status, never an error) and an incomplete trailing
  record (the loader's excluded-fragment decision is *surfaced* as a
  stderr warning while valid rows print; the CLI repairs nothing).
  `2` journal read failure — corrupt mid-file lines, unsupported
  schema versions, unreadable data: the store's typed error is
  reported on stderr and NO event rows print (a failed load is never
  presented as an empty report — mirroring the P2-3 recovery
  principle). `3` invalid arguments or dates, all validated before
  any journal access (`YYYY-MM-DD` shape is enforced strictly so only
  one canonical spelling parses; `--day` cannot combine with
  `--since`/`--until`; an `--until` before `--since` is rejected)
  — the journal is never opened on that path.
* **Import/execution hygiene (enforced, tested).** The tool module
  imports no `src` modules at module level: the P2-1 store import is
  deferred into `main()` because the store's module graph
  transitively includes recognition-layer types (via the attendance
  engine's temporal-verification import). Executing a report imports
  the store — **necessary to reuse its loader unchanged — but never
  constructs a camera, detector, or recognizer model**, proven by a
  test that turns `cv2.VideoCapture` / `cv2.FaceDetectorYN` /
  `cv2.FaceRecognizerSF` / `onnxruntime.InferenceSession` into hard
  failures for the duration of a full report run, plus a subprocess
  assertion that plain import places no `cv2`/biometric module in
  `sys.modules` and creates no data-directory tree. Importing has no
  filesystem side effects; stdlib-only (no new dependencies; no
  `src/`, `requirements.txt`, or `pytest.ini` changes).
* **Summary and privacy.** `--summary` reports per-employee × per-day
  check-in counts in day order, then verbatim employee ID. Output
  carries exactly the four schema fields (UTC timestamp, event type,
  employee ID verbatim, event ID verbatim) — no scores, names,
  embeddings, or biometric content exist in the journal to print.
* **Scope honesty.** Not wired into the live attendance demo (which
  remains unconnected to persistence); no check-out/shift/daily-dedup
  business rules (a separate milestone, sequence unchanged); no
  stateful rendering, export formats, or cross-run history beyond the
  journal itself.

### D22 — Opt-in durable composition in the integration demo: one default-off flag, recovery before any event, fail-closed, unchanged default behavior (Phase 2, P2-5)

Step 25 wires the existing Phase 2 components (P2-1 store, P2-2
`DurableAttendanceService`, P2-3 recovery, P2-4 report CLI stays an
on-demand tool) into the integration demo's two execution paths behind
**one explicit `--durable` flag shared by `--smoke` and `--live`** —
default **off**. This is wiring only: no decision logic, threshold,
schema, store contract, outcome state, or unknown-face behavior
changed, and nothing in Phase 2 gained a new caller in the default
paths.

* **Default-off byte discipline (probe-tested).** Without the flag no
  store is ever constructed, `recover_cooldown_anchors` is never
  called, no journal directory is created, and smoke/CLI output is
  exactly the pre-P2-5 output. The flag is not mode-specific and its
  parsing never touches the camera or biometric models; live mode's
  other options are provably unaffected by its presence.
* **Recovery before any event (P2-3 ordering, enforced by
  construction).** Durable runs replay persisted cooldown anchors
  **before** the first attendance-processing call — before any frame
  is processed in smoke mode and before the detector loads or the
  camera opens in live mode. A journal-load or recovery error
  (`CorruptAttendanceJournalError`, unsupported schema versions, any
  store failure) therefore fails closed: smoke exits `1` with the
  typed error surfaced cleanly, live raises before anything is
  acquired. Durable mode never silently degrades to non-durable
  processing, and uncertain appends (`PERSISTENCE_UNCONFIRMED`) are
  reported and never automatically retried — the P2-2 four-state
  contract is consumed verbatim, never redefined. Recovery/report
  summary lines carry counts and statuses only — never employee IDs,
  never biometric content.
* **Deterministic where testable, honest where not.** `run_smoke` and
  `run_live` accept an injectable timezone-aware `wall_clock` (default
  `datetime.now(UTC)`) shared by the engine's event timestamps and the
  recovery age computation; the smoke journal is scoped to the run's
  temporary settings (removed with it), the live journal is the
  configured `data/attendance/events.jsonl`. Smoke-mode durable
  behavior is fully covered hardware-free (exactly one persisted
  event, positional-and-timestamp agreement, coupon boundary 299 s
  vs. exact 300 s, one-attempt persistence failures, restart
  simulation); live durable behavior is verified only through injected
  camera/detector doubles (recovery-before-hardware ordering, clean
  run writes nothing) and requires a real owner-supervised
  `--live --durable` session before any real-camera durability claim.
* **Privacy unchanged.** No unknown-face biometrics are stored (the
  unknown-face path is untouched); no frames, crops, embeddings, or
  similarity scores are logged; journal records keep the exact
  five-key envelope; live durable console lines add persistence
  statuses for already-verified frames only. Empirical CV accuracy
  evaluation remains BLOCKED pending consented labeled data; the
  check-out/shift/daily-dedup business-rules milestone remains
  explicitly future work.

### D23 — Check-out events, three independently bounded engine maps, journal-backed session recovery, one-snapshot startup (Phase 2, P2-6)

P2-6 adds `EventType.CHECK_OUT` (serialized value `check_out`) and
symmetric-but-independent state without changing the event envelope,
the journal schema version (still 1), or the decision authority.

* **Independent bounded state (S2).** The engine keeps three separate
  maps — check-in cooldown anchors, check-out cooldown anchors,
  open-session markers — each LRU-bounded at `max_tracked_employees`
  and evicted independently; eviction in one map never removes
  entries from another. Accepting a `CHECK_IN` opens/refreshes the
  open-session marker (last writer wins after the check-in cooldown);
  an accepted `CHECK_OUT` closes the marker and anchors the
  independent check-out cooldown (`check_out_cooldown_seconds`),
  never touching the check-in anchor; checkout cooldown rejections
  leave session and anchors untouched; a checkout with no known open
  session creates no event and mutates nothing. No session-capacity
  status was invented; on an evicted marker with an honest hookless
  miss, checkout is rejected as unknown-session.
* **Journal-backed adjudication, fresh per query (S2/S3).** On an
  in-memory session miss, the engine consults an injected
  `open_session_lookup` hook — wired, in durable composition, to
  `make_journal_open_session_lookup(store)`, which `load_events()`s
  the full journal, validates it through the unchanged P2-1
  fail-closed rules, and folds it to per-employee latest events.
  Latest `CHECK_IN` ⇒ open session; `CHECK_OUT` or no events ⇒ none.
  Corruption/I-O/loader errors propagate; they are never converted to
  “no open session”. The lookup is **never cached**: each miss reloads
  the journal.
* **Shared fold, no competing algorithms (S3).** One pure helper,
  `fold_latest_events(events)`, selects per employee the maximum of
  `(occurred_at, journal_position)` — later timestamp wins, equal
  timestamps by the later journal entry, UTC-normalized datetime
  comparison, deterministic. Recovery (check-in anchors over the
  `CHECK_IN` allowlist; session/checkout anchors over all events) and
  the lookup all consume it. Check-in anchor recovery remains exactly
  the pre-P2-6 contract.
* **Single-snapshot startup (S4).** Durable composition calls
  `recover_attendance_startup_state(engine, store, wall_now)`: one
  validated `load_events()` snapshot feeds both the P2-3 check-in
  anchor replay and the P2-6 open-session/check-out-anchor replay
  (byte-compatible with the separate functions, minus the duplicate
  journal read). Recovery completes fully before any attendance
  processing, detector load, or camera open, and session-lookup
  wiring precedes processing; a journal error fails closed before any
  hardware is touched. Default (non-durable) behavior, defaults, CLI
  flags, and the journal's check-in-only production path (no automatic
  checkout trigger) are unchanged.
* **Reporting semantics (S5).** `tools/attendance_report.py --summary`
  counts `check_in` events under `CHECK_INS` and `check_out` events
  under an additive `CHECK_OUTS` table (printed only when the
  selection contains check-outs); check-in-only histories keep the
  prior output. The report is count-oriented: no work duration,
  session window, break time, or payroll inference exists.
* **Schema/rollback boundary (verified from source).** The journal
  stays schema version 1 with the five-key envelope; `check_out`
  records are ordinary version-1 records. Older releases (up to and
  including the P2-5 checkpoint `38984f6`, whose event model lacks
  `CHECK_OUT`) map the unknown `check_out` value to
  `CorruptAttendanceJournalError` in `load_events()` — a whole-journal
  fail-closed rejection, not a per-record skip. Downgrading across
  that boundary to a journal containing checkouts leaves every
  consumer (report CLI exit 2, durable startup, session lookup)
  unable to read the journal; the documented practice is a verified
  backup restore, never hand-editing journal lines.

### D24 — Request IDs: server-generated only, echoed on every response (Phase 5, P5.4.3)

* **Generation.** A pure-ASGI middleware (`src.api_request_context.RequestIDMiddleware`,
  registered once in `create_app`) generates a canonical UUIDv4 from
  `uuid.uuid4()` for every HTTP request, before routing. It is published in
  `scope["state"]["request_id"]` (Starlette's per-request state) and in a
  `ContextVar`, and the `ContextVar` is reset in a `finally` block. There is no
  module-level "current request" object, so concurrent requests cannot overwrite
  or leak one another's ID; Starlette copies the context into its thread pool,
  so synchronous endpoints see it too.
* **Response header.** `X-Request-ID` is written on `http.response.start`, so it
  is present on successes and on every error the application renders. Assignment
  through `MutableHeaders` replaces rather than duplicates an existing value.
* **Caller-supplied IDs are not trusted.** An inbound `X-Request-ID` (or any
  correlation header) is never read or reused, and there is no configuration to
  trust one: letting a client choose the identifier that later appears in audit
  records and incident timelines would allow collisions or planted correlations.
  Proxy headers are not consulted for the same reason.
* **Handler access.** Routes read `request.state.request_id` (via
  `request_id_for(request)`); code without a `Request` uses
  `current_request_id()`.
* **One exception to the middleware path.** Starlette's `ServerErrorMiddleware`
  is outermost, so the catch-all `Exception` handler renders *above* the
  request-ID middleware. That handler therefore attaches the header itself from
  `request.state`; every other handled error passes back through the middleware.
* **Logging.** Refusal and unexpected-error log lines carry the request ID only.
  Request bodies, headers, cookies, authorization values, passwords, hashes,
  session tokens/digests, connection strings and employee/biometric data are
  never logged.
* **Limitations (deliberate).** IDs are per-process evidence, not distributed
  tracing: they are not propagated to other services, not persisted, and the
  log format still carries them as message text rather than a structured field.
  Non-HTTP scopes (lifespan, websocket) receive no ID.

### D25 — Session cookie and cookie-only authentication dependency (Phase 5, P5.4.4)

* **Single cookie source.** `src/api_cookies.py` is the only place a session
  token becomes a cookie. `set_session_cookie` and `clear_session_cookie` read
  every attribute from the approved P5.4.2 configuration (`SESSION_COOKIE`) and
  from `AppSettings.session_cookie_secure`; they define no second policy, no
  `Domain`, and no override. `Lax` is mapped explicitly (header attribute
  values are case-insensitive, RFC 6265 §5.2) rather than lowercased from
  caller text.
* **Attributes.** `va_session`, path `/api/v1`, `HttpOnly`, `SameSite=Lax`,
  `Max-Age=43200`, no `Domain`, `Secure` only when
  `session_cookie_secure` is true (staging/production). The browser lifetime is
  the absolute 12-hour session cap, never the 8-hour idle window: the cookie is
  a maximum age, not a renewal mechanism.
* **Deletion.** `clear_session_cookie` repeats the same name, path, `Secure`,
  `HttpOnly` and `SameSite` (a deletion cookie with different attributes
  addresses a different cookie and leaves the live one behind), sets an empty
  value, `Max-Age=0` and an epoch `Expires`, so removal does not depend on the
  client clock.
* **Credential handling.** The token travels only as the `Set-Cookie` value;
  neither helper accepts or produces a response body, and a malformed token is
  refused (`SessionTokenError`) instead of being written to a browser. Neither
  module logs. The raw token is never persisted: only its digest is stored.
* **Authentication dependency.** `src/api_auth.make_session_dependency(service)`
  returns a FastAPI dependency that reads **only** the `va_session` cookie, then
  calls the existing `SessionService.validate_session` (structural check, digest
  lookup, revocation, absolute cap, idle deadline, account activity). Query
  parameters, bodies, arbitrary headers and client-supplied user IDs/roles are
  never consulted; the identity is the `app_user` row the session points at.
  `AuthenticatedPrincipal` is a frozen dataclass with exactly four fields
  (`user_id`, `username`, `role`, `is_active`) projected from that row by
  `AuthenticatedPrincipal.from_session`.
* **Principal is credential-free (P5.4.4.1).** The principal does not retain the
  `User` or `UserSession` objects at all — not as hidden fields and not behind
  `repr=False`. Dropping the objects, rather than masking them, means neither
  `repr(principal)` nor `fastapi.encoders.jsonable_encoder(principal)` can emit
  `password_hash`, `session_token_hash`, a raw token or any other session
  internal, so the value is safe to return from a route or use in a response
  model. The credential-bearing rows exist only as locals inside
  `SessionService.validate_session` and the dependency call.
* **Failure mapping.** Every authentication outcome — missing, malformed,
  unknown, expired, revoked, inactive or vanished account — raises one
  `AuthenticationRequired`, rendered by `handle_authentication_required` as
  `401 AUTHENTICATION_REQUIRED` with the existing envelope and the P5.4.3
  `X-Request-ID` header. Reasons are not disclosed and the refusal logs only the
  request ID. Storage failures are not caught by the dependency:
  `DatabaseUnavailableError` still becomes `503 DATABASE_UNAVAILABLE`, never a
  401; unexpected failures stay 500.
* **Composition.** `build_session_service(settings)` mirrors
  `build_default_services` — availability is checked before the repository (and
  psycopg) imports, and no connection is opened at construction. `create_app`
  registers the 401 handler; **no route uses the dependency yet**, so the served
  inventory is still the approved eight unauthenticated business endpoints.
  No cookie is issued or refreshed by the dependency, and there is no CSRF,
  throttling, RBAC, audit logging or proxy change (later milestones).

### D26 — Login, password rehash and exact trusted-origin validation (Phase 5, P5.4.5)

* **Endpoint.** `POST /api/v1/auth/login` (`src/api_login.py`) accepts exactly
  `{username, password}` (`extra="forbid"`, username 1-64 chars, password
  1-1024 chars) and returns `200 {"user": {user_id, username, role,
  is_active}}`. Identity comes from the validated `app_user` row; the body never
  contains a token, digest, hash or session record.
* **Verification order** (`LoginService.authenticate`). Lookup through
  `UserRepository.find_by_username` (which derives the key with
  `username_key_for`, so the service never normalises the username itself); one
  real Argon2id verification in every case; then rejection, rehash, or session
  issuance, in that order. Passwords are never trimmed, normalised or logged.
* **Dummy hash.** An unknown account is verified against
  `api_login.DUMMY_PASSWORD_HASH`, a precomputed Argon2id hash (approved
  m=19456/t=2/p=1, 16-byte salt, 32-byte hash) of a random value discarded at
  generation. It is a constant, so no per-request hashing occurs; its plaintext
  is not stored and the value is never returned or logged.
* **Indistinguishable failures.** Unknown username, wrong password and inactive
  account all raise the existing `AuthenticationRequired` → one sanitized
  `401 AUTHENTICATION_REQUIRED`. An inactive account's *real* stored hash is
  verified before refusal, so timing and status reveal nothing. A malformed
  username (too short, control characters) also takes the dummy path and the
  same 401, never a 500.
* **Rehash.** After a successful verification, `PasswordService.needs_rehash`
  triggers `hash_password` and `UserRepository.update_password_hash(user_id,
  password_hash)`, which is `UPDATE app_user SET password_hash = %s, updated_at
  = %s WHERE user_id = %s RETURNING user_id` with `updated_at` from
  `src.clock.utc_now`; only those two columns change and a missing row raises
  `UserNotFound`. Persistence happens **before** session issuance, so a failed
  rehash (e.g. a 503) cannot produce a session; incorrect passwords and
  inactive accounts never rehash.
* **Session and cookie.** `SessionService.issue_session` keeps the approved
  8-hour idle / 12-hour absolute lifetimes and persists only the SHA-256 token
  digest; `set_session_cookie` emits the approved `va_session` cookie
  (`/api/v1`, HttpOnly, Lax, 43200 s, no Domain, Secure in staging/production).
  The raw token exists only as that header value. If issuance fails, the
  response is the existing sanitized 503 with no cookie.
* **Trusted origins.** `TRUSTED_ORIGINS` in `src/config.py` is an immutable
  per-environment mapping of exact defaults: development
  `http://localhost:3000`; testing, staging and production **empty** (login
  unavailable, fail closed). A deployment names its exact dashboard origins
  through `ATTENDANCE_TRUSTED_ORIGINS` (comma-separated); tests inject
  `https://attendance.test.invalid` through the single setting
  `AppSettings.login_trusted_origins`, the same name the login guard reads.
  Every entry — injected or environment-supplied — is canonicalised and
  validated at construction: a wildcard, URL with a path/query, malformed
  value, duplicate or non-tuple raises `ConfigError` instead of being ignored,
  and an unknown `app_env` is refused the same way. There is no wildcard entry
  and no switch that widens or disables Origin validation.
* **Origin validation.** `src/origin.py` parses one strict RFC 6454 origin
  (`http`/`https`, no userinfo, no path/query/fragment, valid host and port,
  canonical lowercasing, default port dropped). A `?` or `#` is refused
  wherever it appears — including a trailing one, which `urlsplit` would
  otherwise report as an empty query/fragment — and scoped IPv6 literals
  (`fe80::1%eth0`) are refused. Login requires **exactly one** `Origin` header
  that equals an allowlist entry; missing, empty, `null`, malformed,
  duplicated, comma-separated and untrusted values all raise
  `OriginNotAllowed` → sanitized `403 ORIGIN_NOT_ALLOWED`. `Host`, `X-Forwarded-Host`,
  `X-Forwarded-Proto` and similar headers are never consulted. An empty
  allowlist fails closed, so staging/production login and logout are
  unavailable until their exact origins are configured. The same guard now also
  covers the five cookie-authenticated mutations (CP6b-R2) — see the business
  BFF CSRF handling bullet below.
* **Proxy.** One strict allowlist (`src/lib/server/proxy.ts`) serves two
  same-origin entry points through one transport (`src/lib/server/handler.ts`):
  the dashboard business BFF at `/api/v1/backend/...` and the P5.4.8
  authentication boundary at `/api/v1/auth/...`. Exactly three auth pairs
  exist — `POST /auth/login`, `GET /auth/me`, `POST /auth/logout` — and every
  Phase 4 route keeps its behaviour. **Both** entry points live under
  `/api/v1` deliberately: the session cookie is issued with `Path=/api/v1`, so
  a browser only attaches it to `/api/v1/...` requests and a BFF outside that
  prefix can never be authenticated (CP6b-R moved the business BFF from
  `/api/backend` for exactly this reason). Widening the cookie path was
  considered and rejected: the narrow scope is the approved policy, so the
  route moved instead. No wildcard, arbitrary destination, dynamic method or
  open-proxy behaviour exists.
* **Business BFF credential handling (CP6b-R).** The cookie is forwarded on
  behalf of the browser only for the eight allowlisted authenticated business
  routes and for `/me`/logout — never for login (no session yet) and never for
  the public health route. The allowlist match happens first, so a route that
  is not in the table cannot receive the cookie at all; the destination stays
  the fixed server-only `BACKEND_BASE_URL`, no `Authorization`, `X-User-Id` or
  other client header is passed through, and a missing/malformed/duplicated
  cookie simply yields no cookie header, leaving the backend's generic 401 as
  the authority. The backend still validates the session and decides RBAC, so
  cookie presence is never treated as authentication.
* **Business BFF CSRF handling (CP6b-R2).** Once cookie forwarding made the
  five cookie-authenticated mutations reachable through the BFF (employee
  create/update/deactivate, attendance check-in and check-out), those routes
  also became CSRF-capable. The backend enforces `Origin` on them through
  `require_trusted_origin_for_mutations_dependency` — exactly one `Origin`
  header must canonicalise to an allowlist entry — and the BFF forwards the
  browser's `Origin` unchanged on exactly those five routes so the check is
  end-to-end. The guard is scoped to requests that actually present the session
  cookie (a forged cross-site request is dangerous precisely because the browser
  attaches its own cookie); cookie-less callers are decided by authentication
  and answer `401`, and the guard runs after authentication so an expired
  session stays `401` rather than a misleading `403`. Safe reads forward no
  `Origin` and carry no guard. There is no `Referer` fallback, no `Host` or
  `X-Forwarded-*` inference, no wildcard origin and no CSRF-token framework;
  `SameSite=Lax` remains the browser-side layer and the Origin check is the
  server-side one. The allowlist is the existing `ATTENDANCE_TRUSTED_ORIGINS`
  configuration login already requires, so no new setting was added; an empty
  allowlist fails closed, which means the mutations are unavailable until the
  exact dashboard origin is configured.
* **Authentication BFF (P5.4.8).** Login and logout forward the browser's
  `Origin` unchanged (never synthesised); `/me` and logout forward **only** the
  `va_session` cookie, extracted from the browser header and syntax-checked, so
  unrelated cookies and `Authorization`/`X-User-Id`-style headers never reach
  the backend. Upstream statuses and JSON bodies are preserved (401/403/503 and
  the credential-free 200/201 payloads), `/api/v1/auth/me` returns the
  backend's `Cache-Control: no-store`, and responses are never cached by the
  proxy. Login and logout alone pass the backend's `Set-Cookie` back to the
  browser, appended per header via `getSetCookie()` (never comma-joined), so
  `va_session`, `Path=/api/v1`, `HttpOnly`, `SameSite=Lax`, `Max-Age` and the
  absence of `Domain` survive verbatim; a 204 stays bodyless instead of being
  read as JSON. The token is never converted into a JSON field, so it cannot
  reach JavaScript, React state, `localStorage`, `sessionStorage` or
  IndexedDB. A failed or unreachable backend is never reported as a successful
  sign-out.
* **Login throttling (P5.4.9).** `src/login_throttle.py` is a **fixed-window**
  counter keyed by the normalized username (the same
  `src.user.username_key_for` the repository uses; a value that cannot form a
  key, e.g. `"ab"`, shares one isolated bucket that can never block a real
  account). Five failed attempts per 15-minute window are processed normally;
  from the fifth failure on, `LoginService.authenticate` raises
  `LoginRateLimited` **before** any lookup or password verification, no session
  is issued, and the API returns `429 LOGIN_RATE_LIMITED` with the fixed
  message `"Too many failed sign-in attempts. Try again later."` and a
  whole-second `Retry-After`. The body names no username, account, attempt
  count or window start. A successful sign-in deletes the key, an expired
  window starts clean (no permanent lockout), different usernames never affect
  each other, and nonexistent/malformed usernames are limited identically so
  the limiter cannot be used for account enumeration. Only a genuine
  credential failure is counted: `DatabaseUnavailableError` and unexpected
  faults abort their reservation, keeping the existing sanitized 503/500 and
  consuming no attempts. Time comes from `time.monotonic` through an injectable
  clock (tests use a fake; nothing sleeps), a `threading.Lock` plus a
  pre-verification slot reservation keeps `failures + in_flight` at or below
  five under concurrency, and expired entries are purged under a key cap so
  memory is bounded. Each attempt holds a `Reservation` (key + the window
  entry's generation), so finalising a stale attempt — an expired window, a key
  evicted by the cap, or a key reset by a concurrent successful sign-in — is a
  no-op for the newer entry and can never release another request's slot. An
  aborted reservation always decrements its own `in_flight`, keeps the failures
  already counted, and removes an entry left with no failures and no
  reservations; a stale failure is still counted in the current window. The application builds exactly one throttle in
  `_resolve_login_service` and injects it into the single cached login service;
  counters are **process-local**, so separate worker processes keep separate
  counters. Distributed rate limiting, IP throttling, CAPTCHA, MFA and account
  lockout are deliberately absent.
* **Business-route authorization (P5.4.10).** `src/authz.py` is the single
  authorization policy. It defines nine permissions
  (`employees:read`, `employees:create`, `employees:update`,
  `employees:deactivate`, `attendance:read`, `attendance:check_in`,
  `attendance:checkout`, `audit:read`, `users:manage`) and one immutable role
  table (`ROLE_PERMISSIONS`, a `MappingProxyType` of `frozenset`s) for exactly
  the four approved roles: Admin holds all nine; HR Manager holds
  `employees:read`, `employees:create`, `employees:update`, `attendance:read`,
  `attendance:check_in`, `attendance:checkout`; Operator holds
  `employees:read`, `attendance:read`, `attendance:check_in`,
  `attendance:checkout`; Auditor holds `employees:read`, `attendance:read`,
  `audit:read`. There is no hierarchy, inheritance, wildcard or default grant.
  Identity comes **only** from the validated server-side principal
  (`permission_dependency` wraps the existing `current_principal_dependency` →
  `make_session_dependency`), so no body field, query parameter or header can
  supply a role, user ID or permission. Unknown or non-`Role` values (e.g. the
  string `"Admin"`) and `is_active=False` principals are denied; a malformed
  permission refuses route construction instead of silently protecting
  nothing. The eight business routes each declare exactly one permission —
  `POST /employees` → `employees:create`, `GET /employees` and
  `GET /employees/{id}` → `employees:read`, `PATCH /employees/{id}` →
  `employees:update`, `POST /employees/{id}/deactivate` →
  `employees:deactivate`, `GET /attendance` → `attendance:read`,
  `POST /attendance/{id}/check-in` → `attendance:check_in`,
  `POST /attendance/{id}/checkout` → `attendance:checkout` — through one
  `guard()` factory over one identity resolver, so no business route can be
  added without choosing a permission. `GET /health` stays anonymous; login,
  logout and `/me` keep their existing contracts and never require a business
  permission. An unauthenticated request is the existing sanitized
  `401 AUTHENTICATION_REQUIRED`; an authenticated principal without the
  permission is the sanitized `403 PERMISSION_DENIED` (fixed message, no role,
  permission, username or account, plus the existing `X-Request-ID`); a storage
  failure during session validation stays the existing `503` and an unexpected
  fault the sanitized `500`. At P5.4.10 `audit:read` and `users:manage` were
  policy only; since P5.6 the four user-administration routes consume
  `users:manage` (D34), while `audit:read` still guards no endpoint.
* **Logout (P5.4.6).** `POST /api/v1/auth/logout` (`src/api_logout.py`) reads
  the raw token **only** from the configured `va_session` cookie (no query or
  body token exists), calls the existing
  `SessionService.revoke_session` — never `revoke_all_for_user` — and answers
  `204 No Content` with the approved deletion cookie from
  `clear_session_cookie` (same name/path/HttpOnly/SameSite/Secure policy, no
  `Domain`, `Max-Age=0`, epoch `Expires`). It is idempotent and never reveals
  session existence: absent/empty cookie, malformed token (rejected
  structurally before any lookup), unknown token (`SessionNotFound`),
  already-revoked and expired sessions all produce the same `204` and the same
  cookie clearing. The existing trusted-Origin dependency guards it, so a
  rejected Origin returns the sanitized 403 **before** any revocation and sets
  no cookie. Only *expected invalid-session* outcomes are treated as
  already-signed-out: a database failure stays the sanitized 503 and an
  unexpected failure the sanitized 500, and in both cases the deletion cookie
  is deliberately **not** sent so the caller keeps it and can retry.
* **Current user (P5.4.7).** `GET /api/v1/auth/me` (`src/api_me.py`) returns
  the session's identity using the existing
  `make_session_dependency`/`AuthenticatedPrincipal` — no second validation
  path, no manual token handling. The body is an explicit `MeResponse`
  (`user_id`, `username`, `role`, `is_active`, `extra="forbid"`) serialized
  with `model_dump(mode="json")` and sent with `Cache-Control: no-store`, so
  credential material cannot be added accidentally and a shared cache cannot
  replay one user's profile to another. Every unusable session (missing, empty,
  malformed, unknown, revoked, expired, inactive account) is the same 401
  `AUTHENTICATION_REQUIRED`; storage failure stays 503 and an unexpected fault
  500. The route is `GET` only and read-only, so it carries no Origin/CSRF
  requirement — login and logout keep theirs unchanged — and no body, query or
  header can select another user.
* **Error mapping.** Login and logout failures keep the existing conventions:
  401 `AUTHENTICATION_REQUIRED`, 403 `ORIGIN_NOT_ALLOWED`, 422
  `REQUEST_INVALID`, 503 `DATABASE_UNAVAILABLE`, 500 `INTERNAL_ERROR` for
  anything unexpected;
  every response carries the server-generated `X-Request-ID`, inbound request
  IDs are ignored, and no password, hash, dummy hash, token, digest or cookie
  is logged.

### D27 — Audit journal: separate chained JSONL, fail-closed mutations, archive-only retention (Phase 5 — design approved; P5.5.2 primitives implemented)

* **Store.** A separate append-only JSON Lines journal at
  `data/audit/audit.jsonl` (never the attendance journal, never PostgreSQL, no
  external logging service, no biometric data). One record per line, UTF-8,
  `\n` terminated, written `write` → `flush` → `os.fsync` before it counts as
  durable. Design record: `docs/AUDIT_JOURNAL_DESIGN.md`.
* **Schema.** Versioned records with global `sequence`, `segment_id`,
  `segment_sequence`, `audit_id`, application-generated UTC `timestamp`,
  actor (`actor_user_id`/`actor_role`, null for pre-authentication events),
  closed `action`/`outcome`/`reason_code` vocabularies, `target_type`/
  `target_id`, `correlation_id` (result → its intent), `request_id`, `source`
  (`api`/`cli`/`system`), allowlisted scalar `metadata`, `previous_hash` and
  `record_hash`. Records are bounded (≤ 8 KiB, ≤ 1 KiB metadata) and never carry
  passwords, hashes, tokens, cookies, digests, DSNs, request bodies, biometric
  data or unnecessary personal data; login failures retain no username.
* **Chain.** `record_hash = sha256(canonical JSON body)` with sorted keys,
  compact separators, UTF-8 and fixed-width UTC timestamps; `previous_hash`
  links each record to its predecessor. The first-ever record uses 64 zeroes;
  the first record of every later segment links to the previous segment's last
  `record_hash`, so rotation never resets the chain. `sequence` is global and
  contiguous; `segment_sequence` is segment-local. The property is
  tamper-evident, not tamper-proof.
* **Writer trust and durability.** A writer fully verifies the entire available
  chain (active journal, manifest and declared segments) before accepting any
  append — never just the tail hash, and with no trusted checkpoints. Appends
  are serialized by a process-local lock plus an OS advisory lock. Any
  ambiguous write/flush/`fsync` failure poisons the instance, which then refuses
  every append; recovery requires a restart and a fresh full verification. Torn
  or malformed records are never repaired or truncated.
* **Mutations fail closed.** Employee create/update/deactivate and attendance
  check-in/check-out write a durable intent record (`outcome=uncertain`,
  `reason_code=AWAITING_RESULT`) before executing and a correlated result record
  afterwards. Intent failure → no mutation, `503 AUDIT_UNAVAILABLE`. Result
  failure after a possibly applied operation → `503 AUDIT_RESULT_UNCERTAIN`
  (never success, no retry, no compensation). Outcomes are distinguished as
  confirmed-applied, confirmed-not-applied and unknown; a database exception is
  not assumed to be a rollback, and an intent record is never evidence of
  success.
* **Best-effort events.** Login success/failure, logout and permission denial
  are attempted without changing the HTTP response; failures are surfaced as
  sanitized structured warnings (action, request ID, error class) and are never
  recorded as an `AUDIT_WRITE_FAILED` event in the journal that just failed. No
  new throttling is introduced.
* **Startup and corruption.** A missing journal may be initialized only when the
  audit directory holds no journal, manifest or archive. Any corrupt, torn or
  unverifiable journal puts the application in restricted mode: audited
  mutations return `503 AUDIT_UNAVAILABLE`, reads and the existing authentication
  routes keep working, and a critical structured log records the failure class.
  No silent replacement or repair. (A strict refuse-to-start option is an owner
  decision.)
* **Retention and rotation.** Retain at least 365 days, archive-only: no
  automatic deletion and no deletion schedule. Rotation is operator-controlled
  (monthly target), performed with the application stopped or the writer
  exclusively locked, implemented in P5.5.7. A sealed segment is immutable; the
  separate append-only manifest (own SHA-256 chain) records sealed segments and
  retention dispositions, and the read-only `tools/audit_verify.py` reports
  full-chain, segment/manifest or anchor-only coverage with the stable exit codes
  0/1/2/3/4/5 (5 = recovery required).
  Manifest anchors never claim that removed records were verified.
* **Implemented so far (P5.5.2).** `src/audit_schema.py` provides the pure
  schema/hash/chain primitives: the closed vocabularies, the validated immutable
  event record, the metadata allowlist and bounds, canonical JSON, SHA-256
  record hashing with constant-time comparison, and `verify_chain` (genesis,
  predecessor links, global and segment-local sequences, unique
  `YYYY-MM-NNN` segment ids). Order is proven by links and sequences, never by
  comparing segment labels. It performs no I/O.

### D28 — Audit writer: verify before append, fsync is the durability boundary, ambiguity poisons (Phase 5 — P5.5.3 implemented, awaiting review)

* **Role.** `src/audit_writer.py` owns the single active journal
  (`data/audit/audit.jsonl`). It is infrastructure only: no HTTP route, service,
  manifest or database coupling; P5.5.4/P5.5.5 will call `append()`.
* **Initialization and verification.** A missing journal is created only when
  the audit directory has no manifest and no archived segments. An existing
  journal is fully verified before any write: UTF-8/JSON/schema per line,
  `verify_chain` (genesis, links, global and segment-local sequences, unique
  `YYYY-MM-NNN` ids, digests), duplicate `audit_id` rejection and non-decreasing
  timestamps. Any defect raises a typed error and no writer exists. A manifest
  or archive present makes startup refuse (P5.5.3 cannot verify them); nothing
  is repaired, truncated or rewritten.
* **Append.** Under one module-level process lock plus a non-blocking OS
  advisory lock on the journal, the writer builds and validates the event,
  appends one canonical JSON line, flushes, `os.fsync`s, confirms the new file
  size, and only then advances its sequence/hash/segment/timestamp state.
  Contention raises `AuditJournalContendedError` without a write.
* **Failure and poisoning.** A short write, any write/flush/`fsync` exception
  (including unexpected non-OS exceptions), a failed post-`fsync` confirmation,
  or a file-size/inode/path-identity change is an ambiguous outcome: the writer
  is poisoned permanently, refuses all later appends, and never retries,
  truncates or compensates. Failures before writing begins are sanitized and do
  not poison. Recovery is a new writer with full verification. Typed messages
  carry no path, OS error text or record contents.
* **Identity.** Before writing and after `fsync` the journal path must still
  name the opened handle's file (device/inode and size); otherwise the append is
  refused and poisoned. Where `st_ino` is unavailable the check degrades to
  size equality, and no stronger identity guarantee is claimed.
* **Not implemented.** Manifest, archives, rotation, retention tooling,
  verifier CLI, route integration and restricted-mode wiring (P5.5.5–P5.5.7).

### D29 — Audit service: policy-checked single entry point, intent/result protocol (Phase 5 — P5.5.4 implemented, awaiting review)

* **Role.** `src/audit_service.py` is the only component that turns an
  application decision into a record. It is constructed with an initialized
  `AuditJournalWriter` (never a path) and every write goes through
  `writer.append`, so schema validation, chaining, durability, locking and
  poisoning cannot be bypassed.
* **Context.** `AuditActor(user_id, role)` is projected from a validated
  principal (`AuditActor.from_principal` reads exactly those two attributes;
  the username is never read). `AuditContext` binds the actor and a
  server-generated UUIDv4 request ID; `record_best_effort` logs a sanitized
  warning (action, request ID, writer error class) and never alters the
  caller's response for `auth.login`, `auth.logout` and `authz.denied`.
* **Policy.** The approved §16.7 action/outcome/reason matrix, actor/target
  pairings and metadata allowlist are enforced before appending;
  `AuditPolicyError` means the event was never written and is never coerced
  into a valid one. Login failures use `account` + `null` target, retaining no
  username.
* **Intent/result.** `begin_mutation` durably writes `uncertain` /
  `AWAITING_RESULT` and returns a single-use, service-issued `MutationIntent`.
  Results correlate to its `audit_id` and carry its action/actor/target/source/
  request ID; applied is `success`/`OK`, not-applied is `error` + reason, unknown
  is `uncertain` + `DATABASE_OUTCOME_UNKNOWN` (or attendance check-in/check-out's
  `PERSISTENCE_UNCONFIRMED`).
* **Failure semantics.** A failed intent (or standalone write) raises
  `AuditUnavailableError` (`AUDIT_UNAVAILABLE`): the operation must not run. A
  failed result after an applied or unknown mutation raises
  `AuditResultUncertainError` (`AUDIT_RESULT_UNCERTAIN`): it may have applied, is
  not retried and has no compensating write. A failed result after a confirmed-
  not-applied mutation is logged and returns `None`, leaving the original
  business error response intact. Messages are fixed and sanitized; the stable
  codes are exposed for P5.5.5's HTTP mapping.
* **Not implemented.** Manifest, rotation, retention, verifier CLI and the
  audit read API (P5.5.6–P5.5.7).

### D30 — Audit route integration: one subsystem, fail-closed mutations, best-effort security events (Phase 5 — P5.5.5 implemented, awaiting review)

* **One subsystem.** `src/api_audit.py` owns the application's single lazily
  built `AuditJournalWriter` + `AuditService`. Routes never see the writer or
  the journal path. Production (`run_server` → `build_server_config` →
  `create_app(settings)`) installs it; offline test compositions that inject
  their own services keep `app.state.audit_subsystem = None`.
* **Restricted mode.** Any writer initialization/verification failure
  (`unavailable`, `corrupt`, `integrity`, `contended`) becomes a permanent
  sanitized `restricted` state with one `CRITICAL` log carrying only the error
  class. Nothing is created, repaired or replaced. The four audited mutations
  then answer the exact `503 AUDIT_UNAVAILABLE` before any business call;
  health, reads, login, logout and `/auth/me` keep working, and `/health` stays
  liveness-only.
* **Context.** The existing server-generated UUIDv4 request ID is reused; a
  client header is ignored. `AuditContext` uses the validated principal
  (`user_id` + `role` only), never a username, cookie or token.
* **Mutation ordering.** `POST /employees`, `PATCH /employees/{id}`,
  `POST /employees/{id}/deactivate` and `POST /attendance/{id}/checkout` write a
  durable intent before the business call and a correlated result after it:
  applied → `success`/`OK`; confirmed not applied → `error` + the matching
  approved reason; unknown → `uncertain`/`DATABASE_OUTCOME_UNKNOWN` (or
  checkout's `PERSISTENCE_UNCONFIRMED`). A database exception is never assumed
  to mean rollback.
* **Failures.** Intent failure → 503 `AUDIT_UNAVAILABLE`, no business call.
  Result failure after applied/unknown → 503 `AUDIT_RESULT_UNCERTAIN`, no retry,
  no compensating write. Result failure after confirmed-not-applied leaves the
  original business error response intact.
* **Best-effort events.** Login, logout and the centralized `PermissionDenied`
  handler emit their approved events through the subsystem wrapper; a failed or
  skipped write logs a sanitized warning and never changes the authentication/
  authorization response. Denials use the matched route template and uppercase
  method only; no raw path, query string or body is recorded.

### D31 — Audit verification is a separate, read-only operator surface (Phase 5 — P5.5.6 implemented, awaiting review)

* **One tool, one job.** `tools/audit_verify.py` loads and verifies the active
  JSONL journal without importing the API, the writer or any database/startup
  code. It reuses `src.audit_schema` (`AuditEvent.from_dict`, `verify_chain`,
  canonical hashing and constant-time digest comparison) rather than
  reimplementing serialization or chain rules.
* **Read-only by construction.** The verifier performs only `os.stat` and a
  binary read-only open. It cannot create a missing journal or directory,
  append, truncate, repair a torn tail, rewrite JSON, save hashes, change
  permissions, delete, create manifests/archives or construct
  `AuditJournalWriter`. Missing/corrupt journals are reported and left exactly
  as found.
* **Checks.** File/UTF-8/JSONL structure and final newline; schema validity;
  genesis; predecessor links across segment boundaries; canonical digests;
  global and segment-local sequence continuity from 1; non-repeating
  `YYYY-MM-NNN` segment ids in journal order; fixed UTC timestamps
  non-decreasing within each segment; duplicate `audit_id`.
* **Stable interface.** Exit `0` pass, `1` integrity/corruption, `2` missing/
  unreadable/changed, `3` usage, `4` internal. Output is a fixed sanitized
  report (no record bodies, identifiers, OS text or stack traces).
* **Concurrency.** No lock is taken, so the verifier cannot block or interfere
  with the writer's non-blocking exclusive append lock. A size/mtime/identity
  change during the read, or a changed path afterwards, reports
  `JOURNAL_CHANGED` and never PASS. This is change detection, not a
  transactional snapshot or cross-process coordination.
* **Deferred.** Manifest/archive verification, rotation, retention, repair,
  machine-readable output and an audit read API remain P5.5.7+.

### D32 — Audit manifest is a separate schema with its own chain (Phase 5 — P5.5.7.2 accepted)

* **Separate format, separate chain.** `src/audit_manifest.py` defines the
  manifest record as `ManifestEntry`: `manifest_version` 1, contiguous
  `manifest_sequence`, `entry_type` (`segment_sealed` | `retention_decision`),
  `segment_id`, `disposition` (`archived` | `archived_offsite`), `segment_file`,
  `first_global_sequence`, `last_global_sequence`, `record_count`,
  `first_previous_hash`, `last_record_hash`, `sealed_at`, `tool`,
  `tool_version`, `previous_manifest_hash`, `entry_hash`. Manifest entries are
  never written to `audit.jsonl` and audit events are never written to the
  manifest; the two chains share no hashes.
* **Reuse, not a second implementation.** Canonical JSON, the fixed UTC
  timestamp form and SHA-256 are taken from `src.audit_schema`. An entry hash is
  `sha256(canonical_json(body without entry_hash))`, compared in constant time;
  a claimed hash never influences its own verification.
* **Strict schema.** Unknown or missing fields, wrong types, unsupported
  versions, unknown vocabularies, oversized values, inverted or non-positive
  sequence bounds, a `record_count` that disagrees with the global bounds and a
  zero-record seal are refused. `segment_sealed` requires `archived` plus a
  `segment_file`; `retention_decision` requires `archived_offsite` and a null
  `segment_file`. Segment-local bounds are implied (1 and `record_count`).
* **Archive references.** `segment_file` must be exactly
  `archive/audit-<first>-<last>.jsonl` and its bounds must match the entry:
  relative POSIX path, approved `archive` component, no absolute path,
  drive/UNC/scheme prefix, backslash, `.`/`..`, other extension or leading
  zero. Validation is pure — no path is opened, resolved or created.
* **Chain rules.** Genesis `"0"*64` predecessor, contiguous
  `manifest_sequence`, canonical digest per entry, seal-once per `segment_id`,
  unique archive reference, global-sequence and anchor continuity between
  sealed segments, and a `retention_decision` only after its seal with
  identical bounds, count and anchors. Order is the manifest order; segment
  labels are never sorted and an allocation month is never compared with event
  timestamps. An empty manifest is valid.
* **What verification proves.** The manifest chain and its statements about
  segments. Not that a segment or archive exists, is complete, or matches the
  declared anchors — that needs the content verification of P5.5.7.3+.
* **Implemented in P5.5.7** (see D33): manifest file reading/appending, seal
  creation, archive movement, operator rotation, retention recording, explicit
  recovery and verifier integration. There is still **no** scheduler, no
  automatic deletion and no automatic repair.

### D33 — Audit rotation is an explicit operator operation over an append-only manifest (Phase 5 — P5.5.7 implemented, awaiting review)

* **Layout is one installation.** `data/audit/` holds the active `audit.jsonl`,
  the append-only `manifest.jsonl`, `archive/audit-<first>-<last>.jsonl` and the
  `.rotation.lock`. `src/audit_layout.py` derives every path from the journal's
  parent directory, so `--journal PATH` and the default path describe the same
  installation and a manifest can never be read from a different directory.
* **Rotation order.** Verify everything (manifest chain, every declared archive,
  the active journal's boundary, newline termination, destination absent,
  segment not already sealed) → `os.replace` the journal into the archive →
  best-effort directory fsync → append and durably confirm exactly one
  `segment_sealed` entry → mark the archive read-only where supported → create
  the next empty active journal exclusively. No `audit.rotate` event is written
  to the event journal and no historical byte is rewritten.
* **Durability.** `src/audit_manifest_store.py` re-reads and re-verifies the
  whole manifest before every append, validates the candidate entry in memory
  against the existing chain, then writes canonical JSONL + `\n`, flushes,
  `os.fsync`s, confirms size/identity/path and only then advances state. An
  ambiguous failure poisons the instance. There is no truncate, rewrite, repair
  or normalisation.
* **Locking is advisory.** `.rotation.lock` serialises rotation, recovery and
  manifest appends; the writer's own byte-0 journal lock is taken to prove that
  no writer is appending. Contention fails closed. Neither lock is a
  multi-process guarantee against a non-cooperating process, and Windows byte
  locks (mandatory for other handles) and POSIX `flock` (advisory) do not behave
  identically.
* **Recovery is explicit and documented.** The five design crash states map to
  distinct, non-destructive operator commands: re-run rotation (nothing
  changed), `--register-existing` (archive present, seal missing),
  `--create-active` (sealed, journal missing), deterministic id derivation
  (empty active file) and "refuse and investigate" (torn manifest tail, no
  repair). Each command re-verifies before writing and refuses ambiguity.
* **Writer integration.** `AuditJournalWriter` verifies the manifest, every
  declared archive and the active boundary before becoming `ready`, derives the
  pending segment id from the last sealed segment for an empty post-rotation
  journal, and continues to refuse on any missing, unregistered, duplicated or
  broken history. Append durability and poisoning semantics are unchanged.
* **Verification modes are reported, never inferred.** The read-only verifier
  states which of full-record-chain, segment-manifest-continuity or anchor-only
  coverage applied, lists anchor-only segments and lists segments not
  content-verified. Anchor-only is never presented as full historical
  verification, and a manifest entry never proves its archive's contents.
* **No automation.** No scheduler, startup hook, request path or background
  thread can rotate, delete, repair or register anything; retention is a
  recorded decision, not a deletion.
* **Validated offline only.** Rotation ordering, every crash stage, manifest
  durability, archive tampering, report honesty and the CLI are covered by
  temporary-directory tests. No live database, running deployment, network
  filesystem, distributed writer, camera or biometric input was exercised.

### D34 — User administration and first-Admin provisioning (Phase 5 — P5.6 implemented, awaiting review)

* **Endpoints.** `src/api_user.py` registers exactly four Admin-only routes
  under `/api/v1`: `GET /users` (keyset page with an optional `after` and a
  positive integer `limit`; a non-positive limit is `400 INVALID_LIMIT`),
  `POST /users` (`201`), `PATCH /users/{user_id}/role` (`200`) and
  `POST /users/{user_id}/deactivate` (`200`). There is no user-detail route, no
  password-reset route and no public registration or bootstrap endpoint.
  Requests are `extra="forbid"` models; responses are explicit models carrying
  `user_id`, `username`, `role`, `is_active` and timestamps only. Errors are
  fixed sanitized codes (`LAST_ADMIN_PROTECTED`, `SELF_ROLE_CHANGE`,
  `SELF_DEACTIVATION`, `USER_ALREADY_EXISTS`, `USER_NOT_FOUND`, `INVALID_ROLE`,
  `PASSWORD_TOO_SHORT`, `ADMIN_ALREADY_EXISTS`, `FORBIDDEN`, and
  `503 SESSION_REVOCATION_FAILED`) and never echo input, a hash, a token or a
  database message.
* **Authorization and composition.** Every route depends on
  `permission_dependency(Permission.USERS_MANAGE, principal_resolver)`, so the
  identity still comes only from the validated `va_session` cookie row; an
  anonymous request is `401 AUTHENTICATION_REQUIRED`, an authenticated
  non-Admin `403 PERMISSION_DENIED`. `register_user_routes` receives the
  application's cached `get_user_service` and `get_session_service` getters —
  no private attribute is read and no service, audit writer or journal is
  built per request. `create_app` resolves one `UserService` lazily through
  `_resolve_user_service`, wiring the app-owned `AuditService` and
  `SessionService`; a restricted audit subsystem fails closed with the existing
  `503 AUDIT_UNAVAILABLE` before any repository call.
* **Last-active-Admin invariant is database-serialised, at an enforced
  isolation level.** Admin creation, first-Admin provisioning, demotion and
  deactivation all use one repository section: `SET TRANSACTION ISOLATION
  LEVEL READ COMMITTED`, then `pg_advisory_xact_lock` on one fixed key, then
  (only when the target is an active Admin losing that status) the count, then
  the write — in the same transaction. The isolation level is set, not assumed:
  under `REPEATABLE READ`/`SERIALIZABLE` a waiter's snapshot would predate the
  winner's commit and it could take a stale decision. This needs the
  one-connection-per-operation model, because `SET TRANSACTION` is only valid
  before the transaction's first query. Non-Admin creation/updates cannot
  reduce the count and take no lock, and a non-Admin operation is never refused
  because only one active Admin exists. Limits: only cooperating operations
  are serialised (no database constraint enforces the invariant), the global
  key serialises these operations with each other, and correctness is asserted
  for `READ COMMITTED` only. A unique violation is always translated to a
  typed error.
* **Session revocation is mandatory.** `UserService` requires a session service
  (`sessions` has no default and no `None` bypass), and a successful
  deactivation always calls `revoke_all_for_user(target)`; a repeated request
  for an already-inactive user still revokes (idempotent, no new state, no
  second audit intent). `SessionService.validate_session` also refuses an
  inactive account, so a deactivated user cannot authenticate even before the
  revocation rows land. A revocation failure after the update is recorded as
  `DATABASE_OUTCOME_UNKNOWN` and answered `503 SESSION_REVOCATION_FAILED`
  ("deactivated, sessions not revoked, do not retry blindly") — never success
  and never a definite failure.
* **Audit.** Each mutation begins a durable intent before the write
  (`user.create`, `user.role_change`, `user.deactivate`,
  `first_admin.provision`) and records a correlated result afterwards; an audit
  failure before the write aborts the operation, and an uncertain database
  outcome is recorded as uncertain. Audit records carry actor, target, source
  (`api` or `cli`) and reason codes — never a password or hash.
* **First-Admin provisioning is operator-only.** `src/user_provision.py`
  (`python -m src.user_provision`) prompts for the account ID, username and a
  confirmed password (`getpass`, so it is absent from process listings and
  shell history), hashes it before the insert, refuses when an active Admin
  already exists, prints identity fields only, and exits `1` on
  refusal/failure and `2` on usage errors. It has no HTTP surface, no default
  credentials and no logging of secrets.
* **Verified offline only; database concurrency BLOCKED.** Service, API,
  repository and CLI behaviour are covered by fake/offline tests plus tests
  against the real `create_app`. `tests/test_tier2_user_concurrency.py` has
  seven genuine PostgreSQL scenarios (independent connections, a barrier,
  final-state assertions) but reports **BLOCKED**: the dedicated guarded test
  database is reachable and passes the guard, yet is still V001 and the
  configured DSN authenticates as `attendance_tier2_runtime`, a least-privilege
  role with no `CREATE` on schema `public` and no ownership of the existing
  tables. An attempt through `migrate()`/`PsycopgMigrationExecutor` was refused
  with `InsufficientPrivilege` and committed nothing. The suite detects the
  missing schema and skips with that exact reason; it never creates schema and
  no fake-only test is presented as concurrency verification. The owner must
  apply `migrations/V002__security.sql` with a privileged role, record its
  ledger checksum and grant the runtime role access (runbook in
  `docs/PHASE5_IMPLEMENTATION_PLAN.md` §10.1) before the race-safety claim can
  be verified.
