# Phase 7.4.7 — Frame-Period & Recognition-Cost Measurement Report

**Checkpoint:** P7.4.7 — Frame-Period & Recognition-Cost Measurement
**Mode:** Controlled measurement; read-only source inspection; isolated temporary harnesses
**Date:** 2026-11-29
**Baseline:** `main` @ `161d869adaae90b30020cf42de218b287fb87f02` + verified P7.4.5 working tree
**Disposition:** **COMPLETE WITH FINDINGS**
**Owner decisions:** all remain **PENDING** — nothing here selects a threshold

**Evidence labels:** `EXECUTED` (measured in this checkpoint), `VERIFIED` (read from
current source), `SOURCE-REVIEWED`, `HISTORICAL` (earlier checkpoint, not
re-measured), `DERIVED` (arithmetic on measured values, **not** an end-to-end
measurement), `NOT MEASURED`, `NOT COMPLETED`, `PROPOSED`.

---

## 1. Executive summary

Measurements were executed for all three authorised tracks. The results change
the timing picture in ways that matter more than the individual numbers.

**1. The camera does not deliver a uniform frame period.** On this device the
read-to-read interval is **strongly bimodal**: 69.5 % of intervals are under
10 ms and 22.9 % are ≥ 100 ms, with a mean of ≈34.6 ms and a p95 of ≈134 ms
(`EXECUTED`, 4 runs, 1,160 frames). The longest run of consecutive sub-10 ms
intervals is **4**, consistent with a ~4-frame driver buffer being drained and
then blocking. The nominal "30 fps" reported by the device is a *throughput*
figure only; **the interval distribution is not 33 ms ± jitter**.

**2. The shipped camera configuration cannot open this device at all.** `CameraService`
requests 1280×720 and the device reports 640×480, so `open()` fails closed with a
precise error (`EXECUTED`). This is correct fail-closed behaviour and a genuine
deployment finding: the 1280×720 detection cost measured below (156 ms) describes
a mode **this hardware cannot produce**.

**3. Recognition is linear in enrollment and I/O-bound, not math-bound.** The
project's real `cosine_similarity` over synthetic 128-dim vectors costs 5.86 ms
(p50) at N=100, while the synthetic per-candidate record *read* costs 98.6 ms —
**≈17× the scoring math** (`EXECUTED`). Per-candidate cost is flat at ≈1.1–1.3 ms
across N, so total cost is `≈ N × 1.2 ms` plus the 50 ms query embedding. The
current storage layout's per-candidate file I/O, not the comparison arithmetic,
is what scales badly.

**4. Detection and embedding are slower than the historical figures.** At the
device's native 640×480, YuNet costs 37–40 ms (p50) — consistent with P7.1. At
1280×720 it costs **156 ms p50 / 235 ms p95 / 306 ms max**, ~11 % above P7.1's
141 ms with a much heavier tail. SFace embedding costs **50 ms p50** vs P7.1's
38–41 ms (+22–32 %). The machine was **on battery at 76 %** for every run, which
is a plausible cause of both the higher medians and the tails (`NOT VERIFIED` —
no AC comparison was run).

**5. A processing-bound loop produces ~91 ms gaps, and staleness instead of
stalls.** Combining measured components (`DERIVED`, 640×480, N=1): detection 40.4
+ quality (historical 0.8) + embedding 50.1 + scoring 0.03 + liveness 0.018 +
attendance 0.008 ≈ **91 ms per frame**. Because that exceeds the 33 ms capture
period, the loop is processing-bound: every read returns a *buffered* frame, so
the ~134 ms camera stalls stop appearing as gaps and reappear as **frame staleness
of up to ~130 ms** (buffer depth 4 × 33 ms). The `observed_at` timestamp records
the *read*, not the capture, so a decision can be built from frames that are
already ~4 frames old.

**6. P7.4.3's 0.106 ms/frame is ~860× faster than the measured processing path**,
confirming that its synthetic-doubles loop measured orchestration only and must
never be compared with pipeline latency.

**Nothing is decided.** `OD-T02`, `OD-T03`, `OD-T04`, `OD-T05` and `OD-T07` now
have measurement evidence and **remain `PENDING`**. No threshold was selected, no
configuration changed, and no source file was touched.

---

## 2. Checkpoint authorization and scope

**Executed:** read-only inspection; empty-scene camera cadence measurement (no
frames retained); synthetic recognition scaling; real ONNX detector/embedder
latency on synthetic non-face arrays; statistical summaries; one report.

**Not executed / not authorised:** source, test, config or threshold changes; any
optimisation; face-representation calibration; liveness threshold selection;
real biometric data; human-subject testing; spoof testing; attendance, audit,
database or deployment interaction; dependency changes; any Git write.

**Interpretation boundary.** These are **performance measurements on one laptop**.
They are not accuracy measurements, not device-population statistics, and not
approval of any timing value.

---

## 3. Preflight and baseline integrity

| Item | Value | Label |
|---|---|---|
| Repository root | `C:\Users\olibe\Desktop\AI-Powered-Visual-Attendance-System` | `EXECUTED` |
| Branch | `main` | `EXECUTED` |
| HEAD | `161d869adaae90b30020cf42de218b287fb87f02` — unchanged since P7.4.6 | `EXECUTED` |
| `git status --short` | 8 modified + 6 untracked reports + `tests/test_liveness_logging_privacy.py` — identical to P7.4.5/P7.4.6 state | `EXECUTED` |
| `git diff --stat` | 8 files, 530 insertions, 52 deletions | `EXECUTED` |
| P7.4.5 report | present, 36,907 bytes | `EXECUTED` |
| P7.4.6 report | present, 52,435 bytes | `EXECUTED` |
| P7.4.7 report path | **absent** before creation | `EXECUTED` |
| Source digests | `liveness.py 896983b0…`, `integration_demo.py 35d743b4…`, `config.py 3d9b0d36…`, `temporal_verification.py 17ca1c60…` | `EXECUTED` |

**No discrepancy, no stop condition.** The P7.4.5 working-tree changes are intact:
the same eight files carry the same insertions/deletions, and every digest matches
the values recorded in P7.4.6 §21. The baseline therefore consists of HEAD **plus**
that uncommitted delta, not HEAD alone.

---

## 4. Hardware inventory

| Item | Value | Label |
|---|---|---|
| CPU | Intel Core i5-6300U @ 2.40 GHz (2 cores / 4 logical) | `EXECUTED` |
| RAM | 8,464,732,160 bytes (≈7.9 GiB) | `EXECUTED` |
| GPU | Intel HD Graphics 520, driver 31.0.101.2111 (integrated; no CUDA path) | `EXECUTED` |
| Inference target | CPU (`cv2.dnn` defaults; a runtime warning confirms the new graph engine ignored the preferred target) | `EXECUTED` |
| Camera | USB Camera, `USB\VID_0C45&PID_6321&MI_00` (USB 2.0 class device); enumerates as `OK` | `EXECUTED` |
| Camera modes | Device-reported: 640×480 @ 30 fps, backend MSMF, FourCC `22` (YUY2) | `EXECUTED` |
| Camera 1280×720 | **not supported** — device reports 640×480, `CameraService.open()` fails closed | `EXECUTED` |
| OS | Windows 10 Pro 10.0.19045 | `EXECUTED` |
| Power state | **On battery**, 76 % charge (`BatteryStatus = 1`) | `EXECUTED` |
| Power plan / thermal state | `NOT VERIFIED` | — |

**Why power state matters.** Every measurement in this report was taken on
battery. Windows applies frequency and thermal policy differently on battery, so
these numbers describe a *plausibly throttled* condition. The medians are higher
than P7.1's and the tails are heavy, which is consistent with that explanation but
does **not** prove it: no AC-powered comparison was run. This is the single
largest caveat in the report.

---

## 5. Software inventory

| Item | Value | Label |
|---|---|---|
| Python | 3.14.7 (`.venv/Scripts/python.exe`) | `EXECUTED` |
| OpenCV | 5.0.0 (`cv2.dnn` present; MSMF backend in use) | `EXECUTED` |
| NumPy | 2.5.3 | `EXECUTED` |
| Detector | YuNet ONNX, `models/yunet.onnx` (232,589 bytes), `cv2.FaceDetectorYN`, confidence 0.50 | `EXECUTED` / `VERIFIED` |
| Embedder | SFace ONNX, `models/sface.onnx` (38,696,353 bytes), `cv2.FaceRecognizerSF`, crop-only (no landmark alignment) | `EXECUTED` / `VERIFIED` |
| Embedding dimension | **128**, dtype **float32** (measured from a real `embed()` call) | `EXECUTED` |
| Distance metric | cosine, `src.face_recognition.cosine_similarity` (float64 cast + norms, clamped to [-1, 1]) | `VERIFIED` |
| Recognition implementation | `FaceRecognitionService.recognize` — embed, assemble eligible candidates, validate each, score, rank by `(-score, employee_id)`, decide | `SOURCE-REVIEWED` |
| Camera service | `src.camera.CameraService` (MSMF, `cv2.VideoCapture`), unmodified | `VERIFIED` |
| New dependencies | **none** | `EXECUTED` |

---

## 6. Measurement methodology

| Aspect | Value |
|---|---|
| Clock | `time.perf_counter()` (Windows QPC-backed, high resolution) |
| Timing granularity observed | sub-microsecond resolution on this host |
| Warm-up | camera: 15 frames discarded per run; recognition: 5 iterations per path; models: 3 iterations per configuration |
| Camera measured window | 10.0 s per run (bounded also at 600 frames), 4 runs |
| Recognition iterations | 50 per path per size, 6 sizes |
| Detection iterations | 30 (640×360, 640×480) / 15 (1280×720) per pattern |
| Embedding iterations | 25 per pattern |
| Percentiles | linear interpolation on the sorted sample set; p50/p90/p95/p99/max/min/mean/std reported |
| Exclusion rule | only the predeclared warm-up iterations were excluded; **no post-hoc outlier removal** |
| Harness location | `%TEMP%\freebuff_p747\` — outside the repository |
| Runs ordered | camera runs 1–3, then a 4th run for the interval histogram |

**Synthetic input definition (models).** Two deterministic patterns, seed
`20261129`: (a) flat grey 128, (b) uniform integer noise 0–255. Both are
**not face images** and produced **0 detections** on every call (recorded as a
sanity field), confirming no face-like content was constructed.

**Synthetic input definition (recognition).** `N` unit-norm `float32` vectors of
dimension 128 drawn from a seeded Gaussian (`default_rng(20261129 + tag)`),
query from a distinct tag. `N` is defined as **candidate embeddings = synthetic
employees (one vector each)**. Three measured paths: `math` (the project's real
`cosine_similarity` per candidate), `io` (reading N synthetic `.npz` records from
a temp directory), `loop` (read + score per candidate).

---

## 7. Camera cadence results

### 7.1 Device and open behaviour (`EXECUTED`)

| Property | Value |
|---|---|
| Requested project default | 1280×720 |
| Device-reported after request | 640×480 |
| `CameraService.open()` outcome (default) | **`CameraOpenError`** — `requested frame_width=1280, device reports 640`, `requested frame_height=720, device reports 480` |
| Harness mode used | 640×480 @ advisory 30 fps (`CameraConfig` constructed in the harness; project config untouched) |
| Backend | MSMF |
| Device-reported FPS | 30.0 |

### 7.2 Per-run interval statistics (`EXECUTED`, milliseconds)

| Run | Frames | Fails | Invalid | p50 | p90 | p95 | p99 | Max | Mean | Std | Throughput FPS |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 290 | 0 | 0 | 4.09 | 121.97 | 133.89 | 145.00 | 148.78 | 34.59 | 50.86 | 28.99 |
| 2 | 293 | 0 | 0 | 4.18 | 122.75 | 133.98 | 148.35 | 174.53 | 34.24 | 51.34 | 29.30 |
| 3 | 284 | 0 | 0 | 3.77 | 124.73 | 136.88 | 154.61 | 170.20 | 35.43 | 53.06 | 28.32 |
| 4 (histogram) | 293 | 0 | 0 | — | — | — | — | — | — | — | ≈29.3 |

**Aggregate across the three primary runs:** 867 frames, **0 failed reads**,
**0 invalid frames**, read-failure rate **0.000**, throughput **28.3–29.3 fps**,
interval mean 34.2–35.4 ms, p50 3.8–4.2 ms, p95 133.9–136.9 ms, max 148.8–174.5 ms,
std 50.9–53.1 ms.

**Lifecycle timings (`EXECUTED`):** open 101–213 ms (one outlier 705 ms on the
histogram run), release 480–593 ms, release verified not-open in all four runs.
Warm-up of 15 frames took **2.51–3.36 s** (≈167–224 ms/frame) — the buffer is cold
and the first reads block.

### 7.3 Distribution shape (`EXECUTED`)

Run 4 histogram (292 intervals):

| Interval bucket | Count | Share |
|---|---|---|
| 0–5 ms | 173 | 59.2 % |
| 5–10 ms | 30 | 10.3 % |
| 10–25 ms | 12 | 4.1 % |
| 25–50 ms | 0 | 0.0 % |
| 50–100 ms | 10 | 3.4 % |
| 100–150 ms | 61 | 20.9 % |
| ≥ 150 ms | 6 | 2.1 % |

- **69.5 %** of intervals are under 10 ms; **22.9 %** are ≥ 100 ms.
- **Longest run of consecutive sub-10 ms intervals: 4.**
- The 25–50 ms band is **empty** — there is no "around 33 ms" population.

**Interpretation (`DERIVED`).** This is a driver-buffer signature, not a camera
exposure limitation: the device produces ≈29–30 frames/s overall, MSMF queues up
to ~4 of them, and each `read()` returns a queued frame immediately until the
queue drains, after which the read blocks for the next capture (~130 ms). The
nominal 30 fps is a *throughput* fact; the *interval* distribution is bimodal with
a p95 of ≈134 ms, which is **4× the nominal period**.

**Consequence for any gap bound (`DERIVED`, not a recommendation).** A gap bound
derived from `1/30 s ≈ 33 ms` would reject ≈23 % of reads. On this device the
observable read-to-read interval distribution would require a bound at or above
the ~150 ms p99 band merely to accommodate the camera — before any processing is
considered.

### 7.4 Staleness (`DERIVED`)

Because the queue holds ~4 frames at 33 ms, a frame returned now may have been
captured **≈130 ms earlier**. `run_live` timestamps at `read_frame()`
(`VERIFIED`, `integration_demo.py:1071-1073`), so `observed_at` records when the
frame was *read*, not when it was *captured*. When processing is slower than
capture (§10), the queue stays full and this staleness is **persistent**, not
transient.

---

## 8. Recognition scaling results

### 8.1 Per-size latency (`EXECUTED`, milliseconds, n=50 per path)

| N (candidates) | math p50 | io p50 | loop p50 | loop p95 | loop p99 | loop max | per-candidate p50 |
|---|---|---|---|---|---|---|---|
| 1 | 0.026 | 1.26 | 0.83 | 2.70 | 3.18 | 3.22 | 0.83 |
| 5 | 0.216 | 4.69 | 4.90 | 9.64 | 9.90 | 10.00 | 0.98 |
| 10 | 0.544 | 10.48 | 11.88 | 13.59 | 13.74 | 13.77 | 1.19 |
| 25 | 1.283 | 24.61 | 28.98 | 36.88 | 48.02 | 49.96 | 1.16 |
| 50 | 1.638 | 48.50 | 63.49 | 93.62 | 100.42 | 101.26 | 1.27 |
| 100 | 5.858 | 98.58 | 109.38 | 133.71 | 155.15 | 163.46 | 1.09 |

**Scaling.** `loop` grows linearly: ≈1.1–1.3 ms per candidate (p50). Extrapolating
linearly (`DERIVED`, not measured): N=250 ≈ 0.27 s, N=500 ≈ 0.55 s, N=1000 ≈ 1.1 s
of per-query candidate work alone, before the 50 ms embedding.

**I/O dominates.** At N=100, reading 100 small `.npz` records costs 98.6 ms while
the project's real cosine scoring costs 5.86 ms — **17× more time in I/O than in
comparison**. The scoring math itself scales acceptably (0.026 → 5.86 ms over a
100× candidate increase); the storage access pattern does not.

**Initialisation (write) time:** 21.0 / 13.9 / 29.6 / 58.7 / 472.8 / 1154.1 ms for
N = 1/5/10/25/50/100 (first file pays a one-off ~14 ms directory/import cost;
≈11.5 ms per record thereafter). Reported separately, never inside the query
numbers.

### 8.2 What this benchmark is and is not

- **Is:** latency of the documented per-candidate comparison loop with a
  file-backed record read, using the project's real scoring function on synthetic
  vectors.
- **Is not:** the production `FaceRecognitionService`, which additionally performs
  manifest-existence eligibility checks, record validation and (historically)
  **≈4 file opens per candidate**. My proxy performs **1** read per candidate, so
  it **understates** production cost. P7.1 measured 363.6 ms at N=100
  (`HISTORICAL`) versus my 109.4 ms for the read+score loop — the gap is consistent
  with that difference in I/O per candidate, but I did **not** verify it, and the
  proxy must not be quoted as the production figure.
- **Is not:** any accuracy, FAR, FRR, identity-correctness or liveness claim. The
  vectors are noise; the scores are meaningless by construction.

### 8.3 Why the production path was not measured directly

Doing so would require constructing `FaceRecognitionService` with a real
`EmbeddingStorageService`, which reads the employee enrollment directory and
required manifests — both outside the authorised data scope. The workaround
(in-memory synthetic storage) is blocked by the strict
`isinstance(storage, EmbeddingStorageService)` contract **and** by manifest-based
eligibility, which would exclude every synthetic candidate. The proxy is the
honest alternative; the gap is documented rather than papered over.

---

## 9. Pipeline stage timing

### 9.1 Measured in this checkpoint (`EXECUTED`, milliseconds)

| Stage | Condition | p50 | p95 | Max | Notes |
|---|---|---|---|---|---|
| Camera open | 640×480 MSMF | 101–213 | 705 (1 run) | 705 | 4 opens |
| Camera read (interval) | 640×480, empty scene | 3.8–4.2 | 133.9–136.9 | 174.5 | bimodal (§7.3) |
| Camera release | — | 480–593 | — | 593 | verified |
| Detector load | YuNet | 112.3 | — | — | once per process |
| Detection | 640×360, flat | 41.85 | 46.42 | 52.93 | 0 detections |
| Detection | 640×360, noise | 42.00 | 51.57 | 74.15 | 0 detections |
| Detection | **640×480**, flat | 40.39 | 50.98 | 53.28 | native mode |
| Detection | **640×480**, noise | 37.19 | 42.59 | 51.69 | native mode |
| Detection | 1280×720, flat | 156.25 | 235.28 | 306.43 | mode **not supported** by this device |
| Detection | 1280×720, noise | 152.18 | 175.27 | 207.85 | mode **not supported** by this device |
| Embedder load | SFace | 755.7 | — | — | once per process |
| Embedding | 112×112, noise | 50.52 | 58.31 | 61.53 | 128-d float32 |
| Embedding | 112×112, flat | 50.10 | 99.72 | 165.24 | heavy tail |
| Candidate scoring | N=100, dim 128 | 5.86 | 11.21 | 14.11 | real `cosine_similarity` |
| Candidate record read | N=100 | 98.58 | 132.53 | 162.17 | synthetic proxy |

### 9.2 Stage availability matrix

| Stage | Measured here? | How |
|---|---|---|
| Camera open / read / release | **YES** (`EXECUTED`) | empty scene, no frames retained |
| Frame validation | **YES** (implicit) | `CameraService.read_frame` returned no invalid frames |
| Face detection | **YES** (`EXECUTED`) | real YuNet on synthetic non-face arrays |
| Quality assessment | **NOT MEASURED — OUTSIDE AUTHORIZED DATA SCOPE** | requires a face-like input; constructing one is prohibited |
| Crop | **NOT MEASURED** | coupled to a real detection box |
| Recognition | **PARTIAL** (`EXECUTED`) | embedding measured; per-candidate loop measured as a proxy; production service not measured (§8.3) |
| Liveness `observe` | **NO** — `HISTORICAL` 17.70 µs (P7.4.3) | component already measured; synthetic geometry available but not re-run |
| `consume_live` | **NO** — `HISTORICAL` 2.60 µs | — |
| Attendance write | **PROHIBITED** | no database/attendance interaction authorised |
| End-to-end `run_live` | **NOT MEASURED** | would require a face or a fabricated pipeline; not authorised |

---

## 10. Recognition/liveness timing interaction

### 10.1 Sequence (`VERIFIED` against source)

```text
read_frame()                    ← blocks; may return a buffered (stale) frame
    ↓
monotonic()                     ← observed_at is taken HERE, before processing
    ↓
detection                       ← 37–156 ms measured
    ↓
face-count policy
    ↓
quality                         ← not measured
    ↓
crop
    ↓
recognition                     ← ≈50 ms embedding + ≈1.2 ms × N candidates
    ↓
liveness.observe(observed_at)
    ↓
temporal verifier
    ↓
consume_live
    ↓
attendance gate
```

The ordering is unchanged from P7.4.6 and confirmed again here. It has three
timing consequences.

**1. Recognition is inside the observed gap.** The interval between observation
*i−1* and *i* equals frame *i−1*'s full processing time whenever processing is
slower than capture. Recognition is therefore **not** a cost beside the liveness
window; it *is* most of the window's cadence.

**2. The dominant term is measured, not assumed.** At 640×480 with one candidate
(`DERIVED`): 40.4 (detect) + 0.8 (quality, historical) + 50.1 (embed) + 0.03
(score) + 0.018 (liveness) + 0.008 (attendance) ≈ **91 ms**. Embedding alone is
**55 %** of the frame period; detection is 44 %; every liveness-side operation
together is **< 0.1 %**.

**3. Enrollment size moves the cadence, not the liveness code.** With the proxy
per-candidate cost (`DERIVED`): N=1 ≈ 92 ms, N=10 ≈ 102 ms, N=100 ≈ 201 ms;
with production-scale I/O (P7.1-style ≈3.6 ms/candidate) N=100 would be ≈ **410 ms**
(`HISTORICAL` basis, not re-measured). The liveness timing contract is therefore
sensitive to a quantity that lives entirely outside `src/liveness.py`.

**Failure direction is safe.** A gap violation yields `UNKNOWN` and denial, never
authorisation (`VERIFIED`; P7.4.3 §10 behavioural evidence). Slow recognition
therefore *reduces availability*, it does not weaken the gate.

**A new asymmetry worth recording.** `observed_at` is the *read* time. Under a
processing-bound loop the queue is full, so consecutive reads are ~91 ms apart
while the frames themselves were captured ~130 ms apart in wall-clock terms
*before* the first read. The window's span therefore measures **read cadence**,
not **content cadence**. Two frames treated as "0.1 s apart" may depict the scene
0.3 s apart. This does not create a bypass (the gate still requires a consistent
sequence and a live decision), but it means a timing policy cannot claim to bound
*temporal proximity of the observed content* without knowing buffer depth and
processing cost.

---

## 11. Historical evidence reconciliation

### 11.1 Provenance check (`HISTORICAL`, verified in the original reports)

- P7.1: detection 141.6 ms @1280×720, 35–42 ms @640×360; embedding 41 ms;
  recognition 42.6 / 69 / 363.6 ms at N=1/10/100; projected 184.8 / 505.8 ms. All
  labelled in P7.1 as **arithmetic projections**, not loop measurements, with
  camera FPS explicitly **not measured**.
- P7.4.3: whole synthetic loop p50 6.788 / p95 11.040 / max 12.354 ms; per-frame
  p50 0.1061 ms, p95 0.1725, max 0.193 — measured with **component doubles**, so
  orchestration only.

### 11.2 Comparison table

| Evidence | Source | Hardware | Actual/synthetic | What it measures | Limitations |
|---|---|---|---|---|---|
| Detection 141.6 ms @1280×720 | P7.1 `HISTORICAL` | same laptop class | real model, no camera | detector forward pass | not this run; mode unsupported by this device |
| Detection 156.3 ms @1280×720 | **P7.4.7 `EXECUTED`** | same laptop, on battery | real model on synthetic frames | detector forward pass | battery-throttled; heavy tail |
| Detection 35–42 ms @640×360 | P7.1 `HISTORICAL` | — | real model | detector forward pass | — |
| Detection 37.2–41.9 ms @640×360/480 | **P7.4.7 `EXECUTED`** | same laptop, on battery | real model on synthetic frames | detector forward pass | confirms P7.1 |
| Embedding 38–41 ms | P7.1 `HISTORICAL` | — | real model | SFace forward pass | — |
| Embedding 50.1–50.5 ms | **P7.4.7 `EXECUTED`** | same laptop, on battery | real model on synthetic crops | SFace forward pass | +22–32 % vs historical |
| Recognition N=1 42.6 ms | P7.1 `HISTORICAL` | — | real service | embed + 1 candidate + I/O | includes storage I/O |
| Recognition N=100 363.6 ms | P7.1 `HISTORICAL` | — | real service | embed + 100 candidates + 4 opens each | not reproducible without biometric storage |
| Candidate loop N=100 109.4 ms | **P7.4.7 `EXECUTED`** | same laptop | synthetic vectors + 1 read each | read + score per candidate | **understates** production (fewer opens) |
| Cosine math N=100 5.86 ms | **P7.4.7 `EXECUTED`** | same laptop | synthetic vectors | pure scoring | not a pipeline figure |
| Loop p50 6.788 ms / frame 0.106 ms | P7.4.3 `HISTORICAL` | same laptop | doubles, fake camera | orchestration overhead | not comparable to any real work |
| Camera interval p50 4.1 / p95 134 ms | **P7.4.7 `EXECUTED`** | USB2 webcam, on battery | real device, empty scene | capture cadence | one device, one mode, battery |

### 11.3 Verdict per historical claim

| Claim | New evidence | Verdict |
|---|---|---|
| Detection at 640×360 is 35–42 ms | 37.2–42.0 ms measured | **CONFIRMED** |
| Detection at 1280×720 is ≈141 ms | 156.3 ms p50, 235 p95, 306 max | **DIFFERS (slower), not directly comparable** — different power state, heavy tail |
| Embedding ≈41 ms | 50.1 ms p50 | **DIFFERS (slower by 22 %)**; needs an AC-powered repeat |
| Recognition grows with N | cost is linear at ≈1.2 ms/candidate | **CONFIRMED in shape** |
| Recognition N=100 ≈360 ms | production path not measured | **NOT CONFIRMED / NOT REFUTED**; proxy understates by design |
| Synthetic loop ≈0.1 ms/frame | derived real frame period ≈91 ms | **NOT COMPARABLE** (≈860× apart); confirms it measured overhead only |
| Camera FPS not measured | 28.3–29.3 fps throughput, bimodal intervals | **RESOLVED**: throughput ≈29 fps, interval p95 ≈134 ms |

**No averaging of historical and new figures is performed anywhere in this
report**, and no improvement is claimed — every difference that appears is in the
*slower* direction, consistent with the battery/throttling caveat rather than with
a regression in the code (the code is byte-identical, §18).

---

## 12. Statistical summaries

**Camera intervals.** Mean 34.6 ms with a standard deviation of ≈51 ms exceeds the
mean, which is the signature of a bimodal distribution; the median (4.1 ms) is
therefore **not** a meaningful "frame period" and must not be used as one. The
defensible summary statistics are: `throughput ≈29 fps`, `p95 ≈134 ms`,
`p99 ≈145–155 ms`, `max 174.5 ms`. `n = 289, 292, 283` intervals per run.

**Recognition.** Tight distributions at small N (N=1 loop: p50 0.83, p95 2.70) and
wider at large N (N=100: p50 109.4, p95 133.7, p99 155.2). Coefficient of
variation ≈11 % at N=100 versus ≈65 % at N=1 — the small-N variance is Python
call overhead, the large-N behaviour is dominated by filesystem latency, which
explains the wider tail.

**Detection.** 640×480 noise (p50 37.2, std 4.4) is tighter than 640×480 flat
(p50 40.4, std 6.1) and far tighter than 1280×720 flat (p50 156.3, std 40.3,
max 306.4). The 1280×720 flat series shows a drift-shaped tail consistent with
thermal/frequency effects across the 15 iterations; the noise series, run second,
was calmer (p50 152.2, std 14.6).

**Outliers.** None were removed. The single 705 ms camera open and the 593 ms
release are reported as measured; suspected causes are driver enumeration and
MSMF teardown respectively, and both are `NOT VERIFIED`.

**No population inference.** One laptop, one webcam, one OS build, one power
state. These are not device-class statistics and must not be generalised to
"typical hardware".

---

## 13. Repeatability assessment

| Track | Runs | Agreement |
|---|---|---|
| Camera cadence | 4 (3 full + 1 histogram) | **Strong.** Throughput 28.3–29.3 fps (3.4 % spread); p50 3.77–4.18 ms; p95 133.9–136.9 ms; p99 145.0–154.6 ms; max 148.8–174.5 ms. Bimodality reproduced in every run, including the histogram run (69.5 % < 10 ms, 22.9 % ≥ 100 ms, longest fast run 4). |
| Camera lifecycle | 4 | **Moderate.** Open 101/115/213/705 ms — one 7× outlier. Release 480/491/593 ms — consistent. |
| Recognition | 6 sizes × 3 paths × 50 iterations | **Strong within a size.** Monotone in N; per-candidate p50 stays 0.83–1.27 ms across a 100× range; N=100 p95 133.7 vs p50 109.4. |
| Detection | 4 configurations × 15–30 iterations | **Moderate.** 640-wide figures agree within ~12 %; 1280×720 shows a 2× spread between p50 and max, so its p50 alone understates the cost. |
| Embedding | 2 patterns × 25 iterations | **Moderate.** Noise p50 50.5 / p95 58.3 is tight; flat p95 99.7 / max 165.2 shows an unexplained tail — the two patterns should have identical cost (fixed 112×112 input), so the tail is environmental, not input-dependent. |

**Repeatability limits.** All runs are single-session on battery; no run was
repeated on AC power, after a cool-down, or with another process's load varied.
Cross-session repeatability is `NOT MEASURED`.

---

## 14. Timing decision evidence

| Decision | Measurement evidence (this checkpoint) | What the evidence supports | What remains unknown | Status |
|---|---|---|---|---|
| **OD-T02** — maximum frame gap | Camera interval p50 3.8–4.2 ms, p95 133.9–136.9 ms, p99 145–155 ms, max 174.5 ms; derived processing period 91 ms (N=1) → 201 ms (N=100, proxy) | Any bound must exceed the **larger** of (camera stall p99, processing period); a bound near the nominal 33 ms period is indefensible on this device. The distribution is bimodal, so a bound must be justified from p95/p99, never from p50. | AC-powered figures; other devices; other resolutions; real production recognition latency at scale; whether a bound should be period-relative | **PENDING** |
| **OD-T03** — total window | 3 observations at 91 ms ≈ 182 ms (derived, N=1); at 201 ms ≈ 402 ms (N=100 proxy); camera stalls insert 134 ms gaps | A window of `(N−1) × period` is achievable at N=3 on this class of hardware; enrollment size, not the liveness code, sets its magnitude | chosen N; acceptable time-to-LIVE; behaviour when a stall coincides with the window | **PENDING** |
| **OD-T04** — minimum observations | ≥3 is reachable: 3 reads span ≈182 ms (derived with processing) versus a window that would be ≥0.3 s | The `N ≥ 3` floor is technically attainable on this device at 640×480; it is **not** attainable at 1280×720 on this device because that mode cannot be opened at all | unbounded-enrollment reachability; devices slower than this one | **PENDING** (floor unchanged) |
| **OD-T05** — recognition interaction | Embedding 50.1 ms; per-candidate ≈1.2 ms; N=100 loop 109.4 ms (proxy) / 363.6 ms (historical, 4 opens/candidate); recognition is 55 % of the derived frame period at N=1 | Recognition cost is inside the observed gap and is the dominant controllable term; the storage layout (per-candidate file read), not the cosine math (5.86 ms at N=100), drives scaling | production-path latency at realistic enrollment; whether a cache/index is ever authorised | **PENDING** |
| **OD-T07** — device scope | This device: USB2, 640×480 only, MSMF, ≈29 fps throughput, p95 stall 134 ms; default 1280×720 config **fails to open** | A single device class is insufficient for any calibration claim; a 1280×720 deployment requires hardware this laptop does not have; the shipped default config is incompatible with the only camera available here | inventory of other devices; whether 720p is a requirement | **PENDING** |

**Explicit non-translation.** No p95 or p99 above has been converted into a
threshold. A p95 of 134 ms does **not** imply `max_frame_gap_s = 0.134`; that
choice involves availability, security and UX trade-offs the measurements cannot
arbitrate. Likewise, nothing here recommends widening a bound to accommodate
slower hardware.

---

## 15. Reproducibility instructions

**Harness location (outside the repository):** `C:\Users\olibe\AppData\Local\Temp\freebuff_p747\`
containing `p747_synth_recog.py`, `p747_models.py`, `p747_camera.py`,
`p747_camera_hist.py`, `p747_detect_640x480.py` and their JSON outputs.

**Commands (Git Bash, project root):**

```bash
PY=".venv/Scripts/python.exe"
cd "C:/Users/olibe/AppData/Local/Temp/freebuff_p747"
"<project>/.venv/Scripts/python.exe" p747_synth_recog.py > recog.json
"<project>/.venv/Scripts/python.exe" p747_models.py     > models.json
"<project>/.venv/Scripts/python.exe" p747_camera.py     > camera.json      # needs an EMPTY scene
"<project>/.venv/Scripts/python.exe" p747_camera_hist.py > hist.json       # needs an EMPTY scene
"<project>/.venv/Scripts/python.exe" p747_detect_640x480.py > det640.json
```

**Harness fingerprints (SHA-256):**

| Harness | SHA-256 |
|---|---|
| `p747_camera.py` | `40e6c97efff478533cacdb6163c85f0f5caffe426cba8488ca2d7a3a236c8237` |
| `p747_camera_hist.py` | `e4c809c6c69b08e965f3f55b30dff02d68604093beb6bb329db305ebb319a7aa` |
| `p747_detect_640x480.py` | `48add645d3488d1ef6f1b964c6f9c02f287ba6a2c251aab6087e738aa2d88305` |
| `p747_models.py` | `cefd06f3a26ecca8a774c36ea99faa3384d3c5bf5f5527c22854700b5b23d28b` |
| `p747_synth_recog.py` | `b7fd68e945d409bb6f215f5c96057a731a7359a582a555f90159712444ddf57c` |
| raw outputs | `camera.json`, `hist.json`, `models.json`, `recog.json`, `det640.json` |

**Parameters required to reproduce each figure:** seed `20261129`; recognition
dim 128 / float32 / 6 sizes / 5 warm-up / 50 iterations / 3 paths; camera
640×480 MSMF / 15 warm-up frames / 10 s / 4 runs; detection 3 warm-up + 15–30
iterations per configuration; embedding 3 warm-up + 25 iterations.

**Statistical method:** sort samples ascending; percentile by linear interpolation
at index `(n−1)·p`; mean = arithmetic mean; std = sample standard deviation
(`n−1` denominator); throughput = frames / elapsed. No filtering beyond the
predeclared warm-up.

**Deviations from the brief.** (a) The camera was measured at **640×480**, not the
project default 1280×720, because the device cannot open 1280×720 (§7.1); a
`CameraConfig` instance was constructed **inside the harness** — project
configuration was not modified. (b) A fourth camera run was added solely to obtain
the interval histogram; the brief asks for "at least three". (c) A fifth harness
measured detection at 640×480, the device's native mode, which the original plan
did not list. (d) The recognition benchmark uses an I/O proxy instead of the
production service (§8.3).

**Cleanup.** The harnesses are outside tracked source and no repository file
references them. They are **retained** in `%TEMP%` so the numbers can be
re-derived; they can be deleted at any time with no effect on the project. No
frames, images or video exist anywhere (§17).

---

## 16. Files created and changed

| Path | Change |
|---|---|
| `docs/PHASE7_4_7_FRAME_PERIOD_RECOGNITION_COST_MEASUREMENT_REPORT.md` | **created** (only repository change) |
| `%TEMP%\freebuff_p747\*.py`, `*.json`, `*.err` | created outside the repository (temporary harnesses and raw outputs) |

**No** source, test, configuration, Docker, dependency or data file was modified,
created or deleted inside the repository.

---

## 17. Safety / privacy verification

| Requirement | Result |
|---|---|
| Empty-scene condition | **Owner-confirmed** before the first open ("view is empty"). The executor did **not** inspect imagery — doing so is outside scope — so the confirmation rests on the owner's statement, not on independent verification. |
| Frames saved / encoded / displayed | **None.** Each frame was read, its `.shape` recorded, and the reference dropped. No `imwrite`, `VideoWriter`, encoding, hashing or pixel inspection appears in any harness. |
| Video / snapshots | **None.** Post-run checks for `*.png *.jpg *.avi *.mp4` in the harness directory returned `none` after every run. |
| Detection / recognition / liveness on camera frames | **None.** The camera harness imports only `src.camera`; no detector, embedder or liveness object is constructed in that process. |
| Real embeddings read | **None.** No `data/` or enrollment path is touched by any harness. |
| Biometric / employee / attendance data | **None accessed, none created.** |
| Synthetic data | Recognition: seeded Gaussian unit vectors (dim 128, float32). Models: flat grey and uniform noise arrays; **0 detections** recorded on every call. |
| Face-like fixtures constructed | **None.** |
| Human-subject or spoof testing | **None.** |
| Camera release | **Verified not-open in all 4 runs** (`released_verified: true`), including after the deliberate default-open failure. |
| Database / attendance / audit writes | **None.** |
| Liveness enabled anywhere | **No.** |

---

## 18. Git integrity verification

`EXECUTED`, read-only.

| Item | Value |
|---|---|
| Branch / HEAD | `main` / `161d869adaae90b30020cf42de218b287fb87f02` — unchanged |
| Staged | none |
| Working tree | identical to the P7.4.6 state (8 modified, 530+/52−) **plus** this report |
| Source digests | `896983b0…`, `35d743b4…`, `3d9b0d36…`, `17ca1c60…` — **unchanged** |
| Test files | unmodified |
| Configuration / thresholds | unmodified (`src/config.py` digest identical) |
| Dependencies | unmodified (no install occurred) |
| Git writes | **none** — no stage/commit/push/pull/fetch/switch/reset/stash/clean/rebase/amend |

---

## 19. Remaining limitations and blockers

**Limitations.**

1. **Power state.** Every figure was taken on battery at 76 %. Medians sit above
   P7.1's and the tails are heavy; an AC-powered repeat is needed before these
   numbers are treated as the machine's capability.
2. **One device, one mode, one OS build.** 640×480 MSMF on a USB2 webcam. No
   device-class generalisation is possible, and 1280×720 is unavailable on this
   hardware.
3. **Camera emptiness rests on the owner's confirmation**, not independent
   inspection.
4. **Recognition is a proxy**, not `FaceRecognitionService` (§8.3). It understates
   production cost and cannot validate P7.1's 363.6 ms at N=100.
5. **Quality, crop and end-to-end `run_live` are not measured.** A full frame
   period is therefore `DERIVED` (91 ms at 640×480/N=1), not measured; the derived
   figure omits quality assessment and crop.
6. **No AC/battery or thermal comparison**, no long-duration soak, no concurrent
   load, no cross-session repeatability.
7. **Buffer depth is inferred** (longest fast run = 4) and not confirmed against
   the driver's actual queue configuration.
8. **Staleness magnitude (≈130 ms) is derived** from depth × capture period, not
   measured by correlating frame content with wall-clock capture time (which would
   require inspecting imagery).
9. Detection on synthetic frames is a **best-case** measurement: no face means no
   post-processing per detection, so a frame with real detections will cost
   slightly more than measured.

**Blockers to closing the timing decisions.**

- The values that `OD-T02`/`OD-T03` need (which percentile, what margin, what
  acceptable time-to-LIVE) are **owner judgement**, not measurements. No further
  benchmark resolves them.
- `OD-T05`'s production recognition latency at realistic enrollment requires a
  measurement that reads enrollment storage — currently outside the authorised
  data scope.
- `OD-T07` needs a hardware inventory the project does not yet have.
- A 1280×720 deployment is **impossible on this device**; if 720p is a
  requirement, hardware selection is a prerequisite, not a tuning exercise.

**New findings.**

| ID | Severity | Finding |
|---|---|---|
| **F-P747-01** | **MEDIUM** | The shipped `CameraConfig` default (1280×720) cannot open the only available camera; `CameraService` fails closed, so `run_live` cannot start on this hardware with default configuration. |
| **F-P747-02** | **MEDIUM** | Camera read-to-read intervals are bimodal (69.5 % < 10 ms, 22.9 % ≥ 100 ms, longest fast run 4); any policy reasoning from "1/fps" is invalid on this class of device. |
| **F-P747-03** | **MEDIUM** | `observed_at` records read time, not capture time; with a full driver buffer the observed sequence is up to ~4 frames stale (≈130 ms, derived), so window span bounds read cadence rather than content cadence. |
| **F-P747-04** | **MEDIUM** | Recognition cost is dominated by per-candidate storage I/O (98.6 ms of 109.4 ms at N=100, proxy) rather than comparison math (5.86 ms); scaling is a storage-design issue. |
| **F-P747-05** | LOW | Measured detection (156 ms @1280×720) and embedding (50.1 ms) are 11 % and 22 % above P7.1's historical figures; battery/thermal state is the plausible cause but unverified. |

---

## 20. Final checkpoint disposition

**Disposition: `COMPLETE WITH FINDINGS`.**

All three authorised tracks were executed; the results are reproducible across
runs; and the findings are substantive rather than incidental — notably that this
device's default configuration cannot open, that its interval distribution is
bimodal, and that timing behaviour is dominated by recognition I/O outside the
liveness component.

### Acceptance criteria

| Group | Criterion | Result |
|---|---|---|
| A | Empty-scene condition maintained | **MET** (owner-confirmed) |
| A | Camera mode verified where possible | **MET** (640×480, MSMF, 30 fps reported) |
| A | No frames saved | **MET** |
| A | Warm-up documented | **MET** (15 frames, 2.5–3.4 s) |
| A | Multiple runs attempted | **MET** (4) |
| A | Interval statistics calculated | **MET** |
| A | Read failures reported | **MET** (0 of 1,160) |
| A | Camera release verified | **MET** (all runs) |
| A | Hardware/software inventory recorded | **MET** |
| B | Synthetic data only | **MET** |
| B | Data generator documented | **MET** |
| B | Seed documented | **MET** (`20261129`) |
| B | Enrollment-size definition explicit | **MET** (candidates = synthetic employees, 1 vector each) |
| B | Initialisation timing separated | **MET** |
| B | Warm-up excluded and documented | **MET** (5) |
| B | Repeated measurements executed | **MET** (50 per path) |
| B | Latency percentiles reported | **MET** |
| B | No biometric accuracy claims | **MET** |
| C | Current source order verified | **MET** |
| C | Available stage timings documented | **MET** |
| C | Unmeasurable stages marked | **MET** (quality/crop/end-to-end/attendance) |
| C | Historical separated from new | **MET** (§11.2) |
| C | No attendance writes | **MET** |
| D | Source unchanged | **MET** (digests) |
| D | Configuration unchanged | **MET** |
| D | Tests unchanged | **MET** |
| D | Dependencies unchanged | **MET** |
| D | No data or biometric files created | **MET** |
| D | No Git writes | **MET** |
| D | No camera frames retained | **MET** |
| E | Measurements reproducible | **MET** with the §15 deviations |
| E | Results honestly labelled | **MET** |
| E | No fabricated values | **MET** |
| E | Limitations included | **MET** |
| E | Owner decisions remain pending | **MET** |
| E | No threshold selection or calibration | **MET** |

**Not completed (with reason):** the **production** recognition path and the
**end-to-end** frame period were not measured because both require data or inputs
outside the authorised scope (§8.3, §19). They are marked `NOT MEASURED`, not
estimated.

**Nothing in this checkpoint authorises calibration, threshold selection,
optimisation, enablement, real-world testing or deployment.**

---

## 21. Next checkpoint recommendation

**Recommendation only — no authorisation is implied.**

The measurements point to a different bottleneck than the timing policy itself.
The highest-value next step is therefore **not** a wider benchmark of thresholds:

**`P7.4.8 — Recognition Storage-Path Cost Review`** (design/review, read-only):
quantify *why* per-candidate cost is I/O-bound (4 file opens per candidate, one
manifest check each), and evaluate the already-proposed, never-authorised caching
option as a **design** question for `OD-T05`. No implementation.

If instead the owner wants the timing values finalised, the minimum additional
evidence is small and cheap:

1. **Repeat the same runs on AC power** — the single largest confound (§19.1);
2. **One device-class second sample** if any other camera is available (`OD-T07`);
3. **Production recognition timing at N = 1, 10, 100** — requires an explicit
   authorisation to read *synthetic* enrollment stored through the real
   `EmbeddingStorageService` in an isolated temporary directory, which is the only
   way to obtain the figure P7.1 reported without touching biometric data.

With (1) and (3), `OD-T02`, `OD-T03` and `OD-T04` would have the two inputs they
lack — a power-state-honest period distribution and a production-scale recognition
cost. The choice of percentile, margin and acceptable time-to-`LIVE` would still
be the owner's.

---

**End of report — P7.4.7 `COMPLETE WITH FINDINGS`. No threshold selected; all owner decisions `PENDING`.**
