# Phase 7.4.3 — In-Loop Performance & Failure-Path Evidence

**Checkpoint:** P7.4.3 — In-Loop Performance & Failure-Path Evidence
**Subject:** the real `run_live` orchestration in `src/integration_demo.py`, driven with
synthetic frames, a mock detector/assessor/recogniser, a recording attendance engine
and an injected clock
**Date:** 2026-11-29
**Status:** **PASS WITH FINDINGS**

This checkpoint measures and exercises the **existing** implementation. It does not
improve it. It establishes nothing about real-camera frame rate, real-time capability,
liveness accuracy, FAR/FRR, presentation-attack detection, threshold calibration, or
production readiness.

---

## 1. Executive summary

The real loop was executed 40+ times with every external boundary replaced: camera,
detector, quality assessor, embedder, embedding storage, recogniser and the
attendance engine. The liveness service, the temporal verifier, the attendance
engine's own logic, the gate and the loop itself stayed **real**. All frames were
zero-filled arrays; all identities were synthetic strings; all temp data went to
`%TEMP%`.

**Headline results**

| Item | Result |
|---|---|
| Failure-path scenarios executed | **18 of 20** reachable through the real loop; 2 not reachable in-loop (documented) |
| Scenarios with an attendance call where none was authorised | **0** |
| Loop cost (64 synthetic frames/run, n=27 measured runs) | total p50 **6.788 ms**, p95 11.040 ms, max 12.354 ms → per frame p50 **0.1061 ms** |
| `liveness.observe` (n=1728) | p50 **17.70 µs**, p95 40.40 µs, max 104.50 µs |
| `liveness.consume_live` (n=378) | p50 **2.60 µs**, p95 5.10 µs, max 30.90 µs |
| `attendance.update` (n=378) | p50 **8.10 µs**, p95 200.80 µs, max 297.00 µs |
| Liveness + temporal suites | **160 passed**, exit 0, 1.85 s |
| Full offline suite | **4250 passed, 1 failed, 43 skipped**, 306.86 s (failure = pre-existing F3) |

**Three substantive results**

1. **The gate holds under every synthetic failure.** No scenario produced an
   attendance call without a consumed, same-window `LIVE` result — including
   missing/invalid landmarks, zero faces, multiple faces, recognition failure,
   recognition without a match, an invalid frame, a quality rejection, a track jump,
   an interrupted stream and a liveness exception. Unauthorised calls: **0**.

2. **The frame-gap coupling is real and measurable in-loop (AUD-14 / F-P741-08).**
   With the fixture configuration, an observation interval of 0.50 s still allows
   decisions; 0.51 s makes **every** window terminate `UNKNOWN (frame_gap_exceeded)`.
   A 0.60 s downstream (recognition) step likewise pushes the observed gap past the
   limit. This is a **fail-closed denial** path, not a bypass: attendance becomes
   unreachable rather than unsafe.

3. **Loop overhead is small relative to the documented pipeline cost, but this
   harness cannot stand in for it.** The per-frame cost measured here (~0.1 ms) is
   dominated by synthetic doubles; the P7.1 real-pipeline figure is ≈185–506 ms per
   frame. The two must not be compared as if they measured the same thing.

**No CRITICAL or HIGH finding was identified.** Findings are two LOW/INFO items about
known constraints and one documentation nuance.

---

## 2. Authorization and scope

**Authorized and performed:** read-only source inspection; synthetic in-loop
execution of `run_live` with offline doubles; timing measurement of the existing
paths; failure injection with synthetic conditions; execution of existing test
suites; creation of this report; temporary harness files **outside** the repository.

**Not authorized and not performed:** code remediation; threshold calibration or
tuning; optimisation; production enablement; human, biometric, camera or deployment
testing; any change to application behaviour; any change to tests, configuration,
data, dependencies, Docker or Git state.

**Isolation rule applied:** every persistent or biometric dependency was replaced
before each run (camera, detector, assessor, embedder, storage, recogniser,
attendance engine), verified by the run completing with a *non-existent* data
directory afterwards (§6).

---

## 3. Preflight baseline

| Item | Value | Label |
|---|---|---|
| Repository root | `C:\Users\olibe\Desktop\AI-Powered-Visual-Attendance-System` | EXECUTED |
| Branch | `main` | EXECUTED |
| HEAD | `161d869adaae90b30020cf42de218b287fb87f02` | EXECUTED |
| Report path | `docs/PHASE7_4_3_IN_LOOP_PERFORMANCE_FAILURE_PATH_REPORT.md` — **absent** before creation | VERIFIED |
| Git writes | none | EXECUTED |

**Working tree at start and end (preserved, untouched)**

```
 M DEVELOPMENT_STATUS.md
 M PROJECT_PLAN.md
?? docs/PHASE7_2A_THRESHOLD_CALIBRATION_DESIGN.md
?? docs/PHASE7_4_1_LIVENESS_VALIDATION_PLAN.md
?? docs/PHASE7_4_2_SYNTHETIC_CONTRACT_VALIDATION_REPORT.md
```

The two modified files and three untracked documents pre-date this checkpoint. This
checkpoint adds exactly one file: this report.

---

## 4. Source baseline verification

| File | P7.4.2 baseline (MD5) | Current (MD5) | Result |
|---|---|---|---|
| `src/liveness.py` | `040131db75693022abf03a1d46fd7f78` | `040131db75693022abf03a1d46fd7f78` | **MATCH** |
| `src/config.py` | `3d9b0d36a8ef0e1e70550cc3e45b2da3` | `3d9b0d36a8ef0e1e70550cc3e45b2da3` | **MATCH** |
| `src/integration_demo.py` | `622c4401ad652b5e5bb26f1b72d8743a` | `622c4401ad652b5e5bb26f1b72d8743a` | **MATCH** |
| `src/face_recognition.py` | (not in the P7.4.2 digest set) | `05495f9d75b889157a5bb7aefcd34d33` | recorded for this checkpoint |

**Baseline: VERIFIED.** The orchestration under test is byte-identical to the source
validated in P7.4.2.

---

## 5. Environment and machine details

| Item | Value |
|---|---|
| OS | Windows 10 (10.0.19045) |
| CPU | Intel Core i5-6300U @ 2.40 GHz, 4 logical processors |
| Python | 3.14.7 (CPython, MSC v.1944, 64-bit) |
| pytest | 9.1.1 |
| Interpreter | `.venv/Scripts/python.exe` (the project venv; the system interpreter lacks `argon2`) |
| Shell | Git Bash |
| Network / external services | none |
| Concurrent workload | none intentionally introduced (measurements ran alone) |
| OpenCV | imported by `run_live` for `destroyAllWindows`; no camera device opened |

Timing resolution: `time.perf_counter()`. Small-operation measurements at the µs
scale carry scheduler and interpreter noise; medians are meaningful, individual
samples are not.

---

## 6. Isolation strategy and evidence

| Boundary | Replaced with | Guarantee |
|---|---|---|
| `src.camera.CameraService` | `FakeCamera` yielding `np.zeros((240,320,3))` | no device, no image |
| `FaceDetector` | `FakeDetector` returning synthetic `FaceDetection` boxes/landmarks | no model file, no pixels |
| `FaceQualityAssessor` | `FakeAssessor` returning `ACCEPT`/`REJECT` with constant metrics | no image processing |
| `FaceEmbedder` | returns a zero vector | no biometric template |
| `EmbeddingStorageService` | `SimpleNamespace()` | no storage root touched |
| `FaceRecognitionService` | `FakeRecognizer` returning synthetic statuses | no matching, no identity store |
| `attendance.AttendanceEngine` | subclass recording `update()` calls | no DB/journal access |
| Durable attendance service | not constructed (`durable=False`) | no durable write path |
| Settings | `AppSettings(data_dir=<temp>, log_dir=<temp>)` | nothing inside the repo |

**Executed isolation check:** after a full 8-frame run, the configured data
directory **did not exist** (`data_dir_exists=False`), i.e. no attendance store,
journal, database or file was created. The attendance engine emitted its normal
in-memory event log line, but nothing was persisted.

---

## 7. In-loop execution architecture

Per-frame order in `run_live` (`src/integration_demo.py`), source-reviewed:

1. **Frame read** → `frame_observed_at = monotonic()` captured *before* detection, so
   processing time is never attributed to the face (P7.2 §8.4).
2. `detect(frame)` → detections.
3. `assess_frame_faces(detections)`; a policy rejection or no detections routes to
   `_record_liveness_rejection(...)` with `len(detections)` and **no** observation is
   built (no fabricated geometry).
4. `assess_face(frame, detection)`; a `REJECT` routes to
   `_record_liveness_rejection(..., face_count=1)`.
5. `recognizer.recognize(crop)` → `RecognitionResult`.
6. `liveness.observe(_liveness_observation(...))` — **after** recognition, so the
   window sees this frame's identity outcome.
7. `_apply_liveness_result(...)` — terminal non-`LIVE` resets the temporal verifier;
   a track change also resets it.
8. If `MATCHED`: `verifier.update(...)`; if `VERIFIED`:
   `_liveness_allows_attendance(liveness, live_result)` → requires `LIVE` status,
   matching `track_id`, and a successful `consume_live()`.
9. Only then `attendance.update(...)` (or the durable service).

**Consequence for timing:** because the observation timestamp is taken at frame read,
the *inter-observation interval* equals the wall-clock period between reads, which
includes the whole processing time of the previous frame. A slow recognition or
detection step therefore widens the next gap even though liveness itself is fast —
this is exactly what §10 measures.

---

## 8. Performance methodology

* Synthetic only: zero frames, fake detector/assessor/recogniser, recording engine.
* Clock: injected synthetic clock advanced 0.1 s per frame for the headline loop
  measurement; a real `perf_counter` clock used only for the downstream-latency
  experiment (§10.3).
* Warm-up: the first **3** runs of each batch were discarded and are not in any
  statistic.
* Measured batch: **27 runs × 64 frames = 1728 frames**.
* Stage timers wrap the real methods (`LivenessService.observe`,
  `consume_live`, `AttendanceEngine.update`) with `perf_counter` around the call;
  the wrapper adds ~0.1 µs.
* Stdout was redirected to an in-memory buffer during measurement: `print()` still
  executes (its cost is included) but terminal rendering is excluded.
* Batch timing: `perf_counter` around the whole `run_live` call.
* Percentiles: nearest-rank on sorted samples; p50 is the median.
* No threshold, interval, frame-limit or window setting was changed.
* No concurrent workload was introduced.

**Caveat that governs every number below:** the detector, assessor and recogniser are
doubles, so these figures measure **loop + liveness + gate + engine overhead**, not a
real pipeline. The P7.1 real-pipeline figures (≈184.8 ms/frame at N=1, ≈505.8 ms at
N=100) include real YuNet detection and SFace embedding and are not comparable.

---

## 9. Performance measurements

### 9.1 Headline loop (injected clock, 64 frames/run, n=27)

| Metric | n | p50 | p95 | max | min |
|---|---|---|---|---|---|
| Whole `run_live` call | 27 | **6.788 ms** | 11.040 ms | 12.354 ms | 6.124 ms |
| Per frame | 27 | **0.1061 ms** | 0.1725 ms | 0.1930 ms | 0.0957 ms |

### 9.2 Per-stage (same batch, all observations pooled)

| Stage | n | p50 | p95 | max | min |
|---|---|---|---|---|---|
| `liveness.observe` | 1728 | **17.70 µs** | 40.40 µs | 104.50 µs | 6.90 µs |
| `liveness.consume_live` | 378 | **2.60 µs** | 5.10 µs | 30.90 µs | 1.60 µs |
| `attendance.update` | 378 | **8.10 µs** | 200.80 µs | 297.00 µs | 6.30 µs |

`attendance.update` has a long tail because the recording engine's first call
allocates its in-memory event structures; the median is the honest summary. 378
consumes over 27 runs = 14 authorised frames per run.

### 9.3 Liveness window timing (fixture configuration)

| Quantity | Value | Source |
|---|---|---|
| Observations required before a decision | 3 (`min_observations`) | configuration |
| Minimum span before a decision | 0.30 s (`min_window_s`) | configuration |
| Observed decision point in the in-loop runs | first frame where the 3rd accepted observation also completes ≥0.30 s | EXECUTED |
| `LIVE`→consume latency | same frame (2.60 µs median) | EXECUTED |
| Time-to-decision at 0.1 s cadence | ≈0.3 s of synthetic time (3 frames) | EXECUTED |

These are synthetic-time figures. Real time-to-decision is governed by the real
frame period and is **NOT MEASURED** here.

---

## 10. Timing-coupling analysis (AUD-14 / F-P741-08)

### 10.1 Configured constraints (fixture values, unchanged)

| Constraint | Value | Effect |
|---|---|---|
| `min_observations` | 3 | a decision needs 3 accepted observations |
| `min_window_s` | 0.30 s | the 3 observations must span ≥0.30 s → average interval ≥0.15 s |
| `max_frame_gap_s` | 0.50 s | any interval > 0.50 s invalidates the window |
| `max_window_s` | 2.0 s | longer windows time out |
| `min_observation_rate_hz` | 2.0 | `(n-1)/span` must be ≥2.0 → span ≤ 1.0 s for n=3 |
| `min_observation_interval_s` | 0.02 s | closer frames are dropped |

**Derived feasible band (from the fixture values only):** observation interval
between ≈0.15 s and 0.50 s, i.e. ≈2.0–6.7 fps. This is arithmetic on test fixtures,
**not** a calibration result and not a deployment recommendation.

### 10.2 Executed sweep (same config, only the synthetic cadence varied)

Static face (20 frames), injected clock:

| Frame interval | Effective fps | Attendance calls | Final liveness state | Note |
|---|---|---|---|---|
| 0.05 s | 20.0 | 0 | collecting | decisions still occur; window shorter than `min_window_s` forces more frames |
| 0.10 s | 10.0 | 0 | collecting | decisions occur (SPOOF for the static face) |
| 0.15 s | 6.67 | 0 | collecting | decisions occur |
| 0.30 s | 3.33 | 0 | collecting | decisions occur |
| 0.50 s | 2.00 | 0 | collecting | **decisions still occur at the exact limit** |
| 0.51 s | 1.96 | **0** | unknown | **every window → `frame_gap_exceeded`** |
| 0.90 s | 1.11 | **0** | unknown | every window → `frame_gap_exceeded` |

Moving face (20 frames):

| Frame interval | Attendance calls | Consumes | Note |
|---|---|---|---|
| 0.10 s | 4 | 4 × `True` | normal operation |
| 0.50 s | 6 | 6 × `True` | normal operation at the exact limit |
| 0.60 s | **0** | none | `UNKNOWN (frame_gap_exceeded)` |

**Interpretation.** The boundary is exactly as documented: `>` strict, equality
accepted. Crossing it does not weaken the gate — it makes attendance **impossible**
for that session, a fail-closed denial. This is the in-loop confirmation of
F-P741-08 and AUD-14: a deployment whose real frame period exceeds
`max_frame_gap_s` will deny every user, and the denial looks like `UNKNOWN`, not
like an error.

### 10.3 Does a slow downstream step widen the gap?

Real `perf_counter` clock, 50 ms frame cadence, 8 frames, recognition artificially
delayed:

| Recognition delay | Attendance calls | Final outcome |
|---|---|---|
| 0.00 s | 0 | decisions proceed (SPOOF: static face) |
| 0.20 s | 0 | decisions proceed |
| 0.60 s | **0** | `UNKNOWN (frame_gap_exceeded)` |

**Yes.** Because `observed_at` is captured at frame read, the *next* read occurs only
after the previous frame's recognition completes; a 0.6 s step pushes the interval
past 0.5 s and invalidates the window. Liveness' own cost (17.7 µs) is negligible by
comparison. **Which timings are software-only:** every number in §9 and §10 is
synthetic. What remains unmeasured without a camera: the real detector/embedder
cost, real capture jitter, and therefore the real frame period that a deployment
would present to this loop.

---

## 11. Failure-path matrix

| ID | Scenario | Executed in-loop | Attendance calls | Result |
|---|---|---|---|---|
| FP-01 | Valid synthetic observation | yes | 1 | **PASS** |
| FP-02 | Missing landmarks | yes | 0 | **PASS** (`landmarks_missing`) |
| FP-03 | Invalid landmarks | yes | 0 | **PASS** (`landmarks_invalid`) |
| FP-04 | Detector returns zero faces | yes | 0 | **PASS** (rejections recorded, no decision) |
| FP-05 | Multiple-face policy rejection | yes | 0 | **PASS** |
| FP-06 | Recognition raises | yes | 0 | **PASS** (loop aborts, fail-closed) |
| FP-07 | Recognition returns no match | yes | 0 | **PASS** (`identity_ambiguous`) |
| FP-08 | Track discontinuity | yes | 0 | **PASS** (`excessive_motion`; see §12 note) |
| FP-09 | Frame-gap violation | yes | 0 | **PASS** (`frame_gap_exceeded`) |
| FP-10 | Observation-window interruption | yes | 0 | **PASS** (no stale `LIVE`) |
| FP-11 | Reset during collection | yes | 0 | **PASS** |
| FP-12 | Reset after `LIVE` | yes | 1 (the authorised one only) | **PASS** |
| FP-13 | `LIVE` expires | **no** | — | **NOT TESTED** (unreachable in-loop, §12) |
| FP-14 | `LIVE` consumed twice | **no** | — | **NOT TESTED** in-loop; single-use structurally enforced (§12) |
| FP-15 | Liveness exception | yes | 0 | **PASS** (loop aborts) |
| FP-16 | Quality rejection | yes | 0 | **PASS** |
| FP-17 | Attendance engine unavailable | yes | 0 recorded | **PASS** (loop aborts; no persistence) |
| FP-18 | Integration interrupted | yes | 0 | **PASS** (clean stop, frames=3) |
| FP-19 | Invalid synthetic frame | yes | 0 | **PASS** (loop aborts) |
| FP-20 | Consecutive window attempts | yes | 2 (one per authorised window) | **PASS** (no leakage) |

---

## 12. Detailed failure-path results

All lines below are **EXECUTED** through the real `run_live` loop.

| ID | Setup (synthetic) | Expected | Actual | Result |
|---|---|---|---|---|
| FP-01 | 8 moving frames, MATCHED recognition, 0.1 s cadence | one attendance call after `LIVE` | `updates=1`, `consumes=[True]`, no error | PASS |
| FP-02 | 3 frames with `landmarks=None` | fail closed, no attendance | 6 observations recorded; 3 × `UNKNOWN (landmarks_missing)`; `updates=0` | PASS |
| FP-03 | 3 frames whose landmarks lie far outside the box | fail closed | `UNKNOWN (landmarks_invalid)`; `updates=0` | PASS |
| FP-04 | detector returns `[]` | no false `LIVE` | 4 rejections recorded, **no decision emitted**; `updates=0` | PASS |
| FP-05 | detector returns 2 detections, policy rejects | no attendance | `updates=0`; no observation built | PASS |
| FP-06 | recogniser raises `RuntimeError` | fail closed, session aborts | `RuntimeError` propagated out of `run_live`; `updates=0` | PASS |
| FP-07 | recogniser returns `UNKNOWN` (no employee) | no attendance | `UNKNOWN (identity_ambiguous)`; `updates=0` | PASS |
| FP-08 | box jumps 60 px (half a face height) mid-window | window invalidated | `UNKNOWN (excessive_motion)`; `updates=0` | PASS |
| FP-09 | 0.9 s between frames | invalidation | 3 × `UNKNOWN (frame_gap_exceeded)`; `updates=0` | PASS |
| FP-10 | valid, valid, face lost, valid, valid | no stale `LIVE` | `UNKNOWN (landmarks_missing)` at the gap; `updates=0` | PASS |
| FP-11 | reset during collection then more frames | no decision from stale evidence | `updates=0`; state restarts | PASS |
| FP-12 | window reaches `LIVE` (1 call), then face lost, then partial window | exactly one attendance call | `updates=1`, `consumes=[True]`; later frames produce none | PASS |
| FP-13 | `LIVE` expires before consumption | not consumable | **not reachable in-loop**: the gate consumes in the same frame as `observe`; TTL expiry is impossible without changing behaviour. Evidence from P7.4.2 stands (`test_live_ttl_just_beyond_the_boundary_expires`, expired consume → `False`). | NOT TESTED |
| FP-14 | consume twice | second rejected | **not reachable in-loop** as a distinct path: the loop calls `consume_live()` at most once per frame and only after a `LIVE`; no run produced two `True` consumptions for one result. Structural single-use verified in P7.4.2. | NOT TESTED (in-loop) |
| FP-15 | `LivenessService.observe` raises | fail closed | `RuntimeError` propagated; `updates=0`; loop released resources in `finally` | PASS |
| FP-16 | quality assessor returns `REJECT` | no attendance | 5 rejections recorded; `updates=0` | PASS |
| FP-17 | `AttendanceEngine.update` raises | no persistence, no bypass | `RuntimeError` propagated; `updates=0` recorded. Note: the `LIVE` authorisation had already been consumed (see §13/§17) | PASS |
| FP-18 | stream ends after 3 frames (`max_frames=3`) | clean stop | `frames=3`, `updates=0`, no exception | PASS |
| FP-19 | detector raises on the frame | fail closed | `ValueError` propagated; `updates=0` | PASS |
| FP-20 | two full windows back to back | each authorised separately, no leakage | `updates=2`, `consumes=[True, True]` | PASS |

**FP-08 note (honest limitation).** The synthetic jump moved box *and* landmarks
together, so the window failed on the motion ceiling (`excessive_motion`) before the
continuity rule could report `track_broken`. `track_broken` is covered by the unit
suite (`test_track_discontinuity_terminates_the_window`) but was **not** produced by
this harness. Either way the outcome is `UNKNOWN` with zero attendance calls.

---

## 13. Exception handling

| Path | Where handled | State after failure | Stale `LIVE`? | Evidence label |
|---|---|---|---|---|
| Detector raises | outer `except Exception` in `run_live` → log, print, **re-raise** | session ends; `finally` releases camera/detector/window | no | EXECUTED (FP-19) |
| Recogniser raises | same | session ends | no | EXECUTED (FP-06) |
| Liveness `observe` raises | same (`LivenessInputError` or any exception) | session ends; no attendance | no | EXECUTED (FP-15) |
| Attendance engine raises | same | session ends; the consumed `LIVE` is spent, but nothing was written | no usable `LIVE` remains | EXECUTED (FP-17) |
| Broken clock in `consume_live` | caught inside `consume_live` → reset, return `False` | service `IDLE` | no | SOURCE-REVIEWED + P7.4.2 |
| Camera read failure | graceful break | loop returns `frames_processed` | no | EXECUTED (FP-18) |
| `KeyboardInterrupt` | caught, prints shutdown message | `finally` runs | no | SOURCE-REVIEWED (not injected) |

**Is liveness state reset after a failure?** For the exception paths the session
terminates, so the object is discarded; there is no "continue with old state" path.
For handled non-exception outcomes (terminal `SPOOF`/`UNKNOWN`, track change, face
lost) `_apply_liveness_result` resets the temporal verifier and liveness clears its
own window. **A failed frame does not affect the next window's evidence** (FP-10,
FP-11, FP-20): each new window starts empty.

**Can a failed recognition bypass the gate?** No. Non-`MATCHED` frames go to
`verifier.update(recognition)` and never reach the gate; `updates=0` (FP-07).

---

## 14. Attendance gate evidence

The gate is `_liveness_allows_attendance`, an `and` of three conditions (status
`LIVE`, matching `track_id`, `consume_live()` success). The recording engine is the
**only** attendance sink in these runs.

| Requirement | Observed | Evidence |
|---|---|---|
| `LIVE` required before any attendance action | every call in every run was preceded by `consume_live() == True` | EXECUTED |
| `SPOOF` rejected | 0 calls (static sweep, FP-02/03) | EXECUTED |
| `UNKNOWN` rejected | 0 calls (FP-07, FP-09, FP-10) | EXECUTED |
| Recognition failure rejected | 0 calls (FP-06, FP-07) | EXECUTED |
| Invalid input rejected | 0 calls (FP-03, FP-19) | EXECUTED |
| `LIVE` single-use | no run consumed one result twice; `consumes` length ≤ `updates` per window | EXECUTED |
| Reset invalidation | FP-12: one call only, none after the reset | EXECUTED |
| Engine failure | 0 recorded calls; exception aborts the session | EXECUTED |
| Incomplete window | 0 calls (FP-02/03/10/11) | EXECUTED |
| Interrupted sequence | 0 calls (FP-18) | EXECUTED |

**Total unauthorised attendance calls across all scenarios: 0.**

---

## 15. Reset and recovery evidence

| Behaviour | Observed | Evidence |
|---|---|---|
| Face lost mid-window invalidates the window | `UNKNOWN (landmarks_missing)`, next frames start a fresh window | EXECUTED (FP-10) |
| Reset during collection discards evidence | no decision, `updates=0` | EXECUTED (FP-11) |
| Reset after `LIVE` prevents reuse | the pre-reset call stands; no second call | EXECUTED (FP-12) |
| New window after terminal result | `test_terminal_result_is_reported_once_then_a_new_window_opens`; FP-20 shows independent windows | EXECUTED |
| Recovery after a terminal decision | subsequent windows can reach `LIVE` and authorise again | EXECUTED (FP-20: 2 windows → 2 calls) |
| Recovery after an exception | none in-session: `run_live` re-raises and the session ends; a new call starts clean | EXECUTED (FP-06/15/19) |

**No cross-window state leakage was observed.** Each window's authorisation was
consumed independently (`consumes=[True, True]`, `updates=2`).

---

## 16. Existing test-suite results

Environment: `.venv/Scripts/python.exe`, Python 3.14.7, pytest 9.1.1.

### 16.1 Liveness + temporal verification

```
.venv/Scripts/python.exe -m pytest tests/test_liveness.py \
    tests/test_liveness_integration.py tests/test_liveness_live_wiring.py \
    tests/test_temporal_verification.py -q -p no:cacheprovider
160 passed in 1.85s      EXIT=0
```

Breakdown: `test_liveness.py` 74, `test_liveness_integration.py` 25,
`test_liveness_live_wiring.py` 10, `test_temporal_verification.py` 51.

### 16.2 Full offline suite

```
.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider
1 failed, 4250 passed, 43 skipped in 306.86s (0:05:06)      EXIT=1
```

| Metric | Value |
|---|---|
| Passed | 4250 |
| Failed | 1 |
| Skipped | 43 |
| Errors | 0 |

**The single failure** is
`tests/test_provision_negative_schema_cases.py::test_cli_refuses_a_wrong_target_before_connecting`
— the documented pre-existing Phase 6 **F3** case (expects `target_database_mismatch`,
receives `target_forbidden_database`). It is unrelated to liveness and was **not**
fixed. The counts match P7.4.2 exactly (4250/1/43), so no regression was introduced.

---

## 17. Findings and severity

| ID | Severity | Finding | Effect | Status |
|---|---|---|---|---|
| P743-01 | LOW | Frame-gap coupling confirmed in-loop: an observation interval > `max_frame_gap_s` invalidates every window (`UNKNOWN frame_gap_exceeded`), and a slow downstream step widens the interval because `observed_at` is taken at frame read | Fail-closed **denial**, not a bypass. A deployment slower than its gap bound denies every user | Known (F-P741-08 / AUD-14); not remediated |
| P743-02 | LOW | On `AttendanceEngine` failure the `LIVE` authorisation has already been consumed before the write is attempted | The user must complete a new window; no persistence occurs and no bypass exists | Not remediated |
| P743-03 | INFO | In-loop `LIVE` expiry (FP-13) and in-loop double consumption (FP-14) are **unreachable** without changing behaviour | Coverage gap only; both are covered by P7.4.2 unit evidence | Limitation |
| P743-04 | INFO | The measured loop cost excludes real detection/embedding/recognition cost | Figures must not be read as pipeline latency | Limitation |
| P743-05 | INFO | A large geometric jump reports `excessive_motion` rather than `track_broken` | Both are `UNKNOWN`; no behavioural difference at the gate | Observation |

**Counts:** CRITICAL 0, HIGH 0, MEDIUM 0, LOW 2, INFO 3.

---

## 18. Known findings disposition

| Finding | Treatment in this checkpoint |
|---|---|
| **AUD-06** — rejection reason classification | Not exercised as a defect here; the in-loop rejection paths were used only as failure injection. No remediation. The P7.4.2 evidence (LOW) stands. |
| **AUD-08** — TTL / non-monotone clock | **Not re-probed** (the P7.4.2 evidence is sufficient, per the brief). Relevant here only as a limitation: in-loop expiry is unreachable (FP-13), so no new clock evidence was created. |
| **AUD-14** — timing coupling | **Investigated in-loop** (§10): 3 observations must fit a window whose span is bounded by `max_observation_interval` and `max_window_s`; confirmed feasible at ≤0.50 s intervals with the fixture config. No threshold change. |
| **F-P741-03** — no production enablement path | **Not addressed.** The loop was invoked directly from a harness, exactly as the tests do; no CLI or backend path was added. |
| **F-P741-08** — frame-gap/timing coupling | **Primary investigation focus** — confirmed and quantified (§10.2, §10.3). |
| **F-P741-09** — privacy logging assertion | **Source-reviewed only.** No biometric inputs were used; the new evidence lines print status+reason codes and counts, never geometry or identities. No log-content assertion was added (tests untouchable). |

---

## 19. Limitations

* All performance figures are **synthetic**: detector/assessor/recogniser are
  doubles. They measure loop + liveness + gate + engine overhead only and are **not**
  pipeline latency, camera FPS, or real-time capability.
* Real frame period, capture jitter, YuNet/SFace cost and CPU contention under a real
  camera are **NOT MEASURED**.
* FP-13 (expiry) and FP-14 (double consume) are unreachable in-loop and are covered
  only by unit-level evidence from P7.4.2.
* `track_broken` specifically was not produced by the harness (§12 note).
* The durable attendance composition (`durable=True`) was deliberately **not**
  exercised, to avoid any persistent store; its gating was verified in P7.4.2 with a
  recording durable double.
* The harness runs in one process; module attributes were patched and restored per
  run, so runs do not leak state into each other, but the process itself is not
  sandboxed.
* One machine, one interpreter, one OS; no cross-platform claim.
* Test fixtures were used as configuration; they are **not** calibrated values.

---

## 20. Privacy and data handling

* No camera, image, video, photograph, biometric template, embedding, employee record,
  enrollment image or attendance record was read or produced.
* Frames were `numpy.zeros((240,320,3))`; identities were the literal string
  `EMP-SYNTH`.
* All temporary data lived under `%TEMP%`; the configured data directory was never
  created, so nothing was persisted anywhere.
* The report contains no secrets, tokens, personal data or biometric data.

---

## 21. Files changed

| Path | Change |
|---|---|
| `docs/PHASE7_4_3_IN_LOOP_PERFORMANCE_FAILURE_PATH_REPORT.md` | **new** (this report) |

No other repository file was created, modified or deleted. Temporary harness files
(`p743_inloop.py`, `patch743*.py`) and logs lived in `%TEMP%` and were removed after
use.

---

## 22. Git status and history verification

```
$ git rev-parse HEAD
161d869adaae90b30020cf42de218b287fb87f02
$ git status --porcelain
 M DEVELOPMENT_STATUS.md
 M PROJECT_PLAN.md
?? docs/PHASE7_2A_THRESHOLD_CALIBRATION_DESIGN.md
?? docs/PHASE7_4_1_LIVENESS_VALIDATION_PLAN.md
?? docs/PHASE7_4_2_SYNTHETIC_CONTRACT_VALIDATION_REPORT.md
?? docs/PHASE7_4_3_IN_LOOP_PERFORMANCE_FAILURE_PATH_REPORT.md
```

HEAD unchanged; index untouched; no stage/commit/push/pull/fetch/switch/reset/stash/
clean/rebase/amend was performed. The two modifications pre-date this checkpoint.

---

## 23. Acceptance assessment

| Criterion (Section 15) | Met? |
|---|---|
| Required in-loop evidence completed | **Yes** — 18 of 20 scenarios executed; 2 documented as unreachable |
| Isolation verified | **Yes** — data directory never created; every boundary replaced |
| Results match expected behaviour | **Yes** — 18/18 executed scenarios PASS |
| No material issues remain | **Yes** — 0 CRITICAL/HIGH/MEDIUM; 2 LOW are known constraints |
| Performance measured with disclosed method | **Yes** — 27 measured runs after 3-run warm-up, per-stage timers |
| No prohibited activity | **Yes** |

**Result: `PASS WITH FINDINGS`.** This applies **only** to synthetic in-loop behaviour
and software-contract consistency. It does not validate real-camera performance,
real-time capability, liveness accuracy, FAR/FRR, PAD effectiveness, calibration, or
production readiness.

---

## 24. Recommended next checkpoint (proposal only, not authorized)

**P7.4.4 — constrained real-world pilot** (owner authorization and data-governance
approval required), or an owner decision on the AUD-06/AUD-08 dispositions first. A
calibration execution checkpoint per the P7.2a design is the other open option. None
of these is authorized by this report.

---

## 25. Explicit list of NOT PERFORMED activities

* No source, configuration, test, fixture, or data modification.
* No new test added to the repository.
* No threshold change, calibration, sweep-as-calibration, or optimisation.
* No remediation of any finding.
* No camera, video, photograph, biometric, enrollment or employee data access.
* No human-subject or biometric-accuracy evaluation.
* No PAD-effectiveness or security-effectiveness claim.
* No attendance, audit, database, embedding or journal mutation.
* No durable attendance path exercised.
* No dependency install/upgrade/removal.
* No Docker, deployment, backend or frontend change.
* No Git stage/commit/push/pull/fetch/switch/reset/stash/clean/rebase/amend.
* No modification of `README.md`, `DEVELOPMENT_STATUS.md`, `PROJECT_PLAN.md` or any
  earlier deliverable.

---

## 26. Reproducibility appendix

```
# Identity
git rev-parse HEAD            # 161d869adaae90b30020cf42de218b287fb87f02
md5sum src/liveness.py src/config.py src/integration_demo.py
#  040131db75693022abf03a1d46fd7f78
#  3d9b0d36a8ef0e1e70550cc3e45b2da3
#  622c4401ad652b5e5bb26f1b72d8743a

# Tests
.venv/Scripts/python.exe -m pytest tests/test_liveness.py \
    tests/test_liveness_integration.py tests/test_liveness_live_wiring.py \
    tests/test_temporal_verification.py -q -p no:cacheprovider    # 160 passed
.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider          # 4250/1/43

# In-loop harness (outside the repo, deleted afterwards)
#   %TEMP%/p743_inloop.py --all      failure matrix (FP-01..FP-20)
#   %TEMP%/p743_inloop.py --perf     loop/stage timings (3 warm-up + 27 measured)
#   %TEMP%/p743_inloop.py --couple   timing-coupling sweep (injected clock)
#   %TEMP%/p743_inloop.py --couple2  moving-face reachability
#   %TEMP%/p743_inloop.py --slow     downstream-latency effect (real clock)
#   %TEMP%/p743_inloop.py --why      reason codes per scenario
```

Fixture configuration used throughout (test values, not thresholds):
`min_observations=3, max_observations=16, min_window_s=0.30, max_window_s=2.0,
min_observation_interval_s=0.02, max_frame_gap_s=0.5, min_observation_rate_hz=2.0,
static_ratio_floor=0.002, max_motion_ratio=0.2, track_centroid_ratio=0.25,
track_iou_floor=0.5, track_scale_drift=0.25, landmark_box_slack=0.5,
live_ttl_s=0.5, terminal_ttl_s=5.0`.

---

## 27. Evidence summary

| Area | Executed | Verified | Outcome |
|---|---|---|---|
| In-loop normal path (FP-01) | yes | yes | 1 authorised call, no error |
| Failure matrix (18 reachable) | yes | yes | 0 unauthorised calls |
| Unreachable scenarios (FP-13/14) | no | — | documented, unit evidence from P7.4.2 |
| Timing coupling | yes | yes | 0.50 s OK; 0.51 s → every window `frame_gap_exceeded` |
| Downstream latency effect | yes | yes | 0.6 s recognition delay → `frame_gap_exceeded` |
| Loop overhead | yes | yes | p50 0.1061 ms/frame (synthetic doubles) |
| `liveness.observe` | yes | yes | p50 17.70 µs (n=1728) |
| Attendance gate | yes | yes | 0 unauthorised calls |
| Reset/recovery | yes | yes | no cross-window leakage |
| Liveness + temporal suites | yes | yes | 160 passed |
| Full offline suite | yes | yes | 4250 passed / 1 pre-existing failure / 43 skipped |

**Final status: `PASS WITH FINDINGS`** — synthetic in-loop evidence only. No commit
or push was performed.
