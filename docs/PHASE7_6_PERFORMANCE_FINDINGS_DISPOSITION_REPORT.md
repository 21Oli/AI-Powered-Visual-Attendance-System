# P7.6 — Performance Findings Disposition Report

**Checkpoint:** P7.6 — Performance Findings Disposition
**Scope:** existing performance-related findings only; no optimization implemented
**Date:** 2026-12-01
**Baseline:** `main` @ `f8e2447505870b201ce049a68fdff34475332869`
**Disposition:** **PASS WITH FINDINGS**
**Source changes:** **none** — no optimization was authorized or implemented

**Evidence labels:** `EXECUTED` · `VERIFIED` · `SOURCE-REVIEWED` · `HISTORICAL` · `PROPOSED` · `NOT TESTED` · `NOT MEASURED` · `INCONCLUSIVE` · `OWNER-APPROVED`

---

## A. Executive summary

Every performance finding raised by P7.4.3, P7.4.6, P7.4.7, P7.4.8, P7.4.9/P7.4.10 and carried through P7.4.15 and P7.5 was reviewed individually, re-measured where a safe reproducible benchmark exists, and dispositioned. **No optimization was implemented or is claimed.**

**Four results decide this checkpoint.**

1. **A reproducible cross-session variance of ≈2× exists on this same machine, uniformly across every stage.** Re-running the *unmodified* P7.1 benchmark tool today produced p50 values almost exactly **half** of P7.1's for detection (70.6 vs 140.8 ms @1280×720), embedding (20.1 vs 40.6 ms), recognition at N=100 (198.9 vs 358.2 ms) and end-to-end per-frame (24.3 vs 47.6 ms → 41.1 vs 21.0 fps) — including trivially cheap operations that cannot have been optimized (cosine-only 0.0032 vs 0.0067 ms; crop 0.0121 vs 0.0125 ms is the exception and stayed flat). The stage sources that produce those numbers (`face_detection.py`, `face_embedding.py`, `quality.py`, `embedding_storage.py`) have **not been modified since the P7.1 baseline commit** (`git log`, §C). A uniform factor across unrelated workloads is a machine-state effect (power/thermal/frequency/contention), not a code improvement. **Consequence: absolute baselines from different sessions are not comparable, and any future optimization must be validated A/B inside one session.** Recorded as **F-P76-01 (MEDIUM)**.

2. **F-P747-05 ("detection and embedding are 11 % / 22 % above P7.1") is `NOT REPRODUCED`** — in the opposite direction. Today's figures are 50 % *below* P7.1 and 55 % below P7.4.7, which confirms that the three measurements differ by session state rather than by any trend.

3. **The one substantive, structural performance finding survives re-measurement: recognition at scale is dominated by per-candidate storage I/O.** `list_employee_ids()` alone costs 41.3 ms at N=100 — **21 % of the 198.9 ms `recognize()` call** — reproducing P7.1's ≈22 % share almost exactly despite the 2× session shift. Per-record `load()` costs 0.94 ms each, so ~68 % of the N=100 call is file-system work (`DERIVED` from today's numbers). Cosine scoring is 0.0032 ms. This is **F-P747-04 / F-P748-03 / F-P748-05**, and it is the only family that merits an optimization proposal (§H).

4. **Every timing/diagnostic finding remains an accepted limitation**, not a defect: the frame-gap coupling kills windows fail-closed rather than weakening the gate; the bimodal camera interval distribution is a device property; `observed_at` measures read time by design; and the constraint violations measured in P7.5 (§7.3/§7.6) are configuration-selection problems that cannot be resolved without the calibration decisions still pending (`OD-03`, `OD-T02…T07`).

**No source file was changed. No performance improvement is claimed.** The only artifacts created are this report and `tmp/p7_6_performance/`.

---

## B. Scope and authorization

**Authorized and used.** Review of existing performance findings and reports; source and test inspection; establishment of reproducible baselines with the repository's existing benchmark tool and a copied liveness micro-benchmark; measurement of existing behaviour; bottleneck identification supported by measurement; non-destructive performance tests; per-finding disposition proposals.

**Explicitly not authorized and not performed.** No source, test or configuration change; no threshold change; no dependency; no refactoring; no caching layer, index, parallelization, pool or new service; no camera session; no real biometric processing; no production or staging database; no external service; no load test; no Git write.

**Excluded from scope, deliberately.** Recognition-eligibility correctness (F-P748-01/F-P749-01 — resolved in code by P7.4.11, a security question, not a performance one); liveness accuracy and calibration (P7.5 — `INCONCLUSIVE`); attendance/audit/DB/RBAC/API/frontend behaviour; anything not already the subject of a recorded finding.

**Roadmap.** No phase, checkpoint, milestone or sub-checkpoint was added, reordered or begun. The ten-step roadmap is unchanged; **P7.7 has not started.**

---

## C. Initial repository state

| Item | Value | Label |
|---|---|---|
| Repository root | `C:/Users/olibe/Desktop/AI-Powered-Visual-Attendance-System` | `EXECUTED` |
| Project identity | AI-Powered Visual Attendance System | `VERIFIED` |
| Branch | `main` | `EXECUTED` |
| HEAD | `f8e2447505870b201ce049a68fdff34475332869` | `EXECUTED` |
| `git status --short` (initial) | `M tests/test_provision_negative_schema_cases.py`; `?? docs/PHASE7_4_15_…REPORT.md`; `?? docs/PHASE7_5_…REPORT.md`; `?? tmp/p7_5_liveness/` | `EXECUTED` |
| Existing user modifications | the P7.4.15 owner-authorized F-21 test edit, verified in that checkpoint | `OWNER-APPROVED` |
| Untracked artifacts preserved | P7.4.15 report, P7.5 report, `tmp/p7_5_liveness/`, `tmp/p73_verify/`, `tmp/p7414/`, `tmp/p7414r/`, `tmp/p7_1_benchmark/` | `VERIFIED` |
| Preservation precautions | no file overwritten; the liveness benchmark was **copied** to a new file so the P7.3 artifact `tmp/p73_verify/liveness_overhead.json` was not replaced; the CV benchmark was pointed at a new JSON path so `tmp/p7_1_benchmark/results.json` was not replaced | `VERIFIED` |
| Code drift since P7.1 baseline commit `161d869` | `face_detection.py`, `face_embedding.py`, `quality.py`, `embedding_storage.py`, `temporal_verification.py`: **no commits**. `face_recognition.py` and `integration_demo.py`: one eligibility commit each (`204ff6e`, `9f5d759`) — active-status authority only | `EXECUTED` (`git log`) |
| Git writes | **none** | `VERIFIED` |

---

## D. Existing performance findings inventory

Only findings that already exist in prior reports are listed; no new ID was invented for an unrelated problem.

| ID | Source report | Severity recorded | Subject |
|---|---|---|---|
| P743-01 | P7.4.3 §17 | LOW | Frame-gap coupling confirmed in-loop; slow downstream step widens the observed interval |
| P743-02 | P7.4.3 §17 | LOW | `LIVE` consumed before the attendance write is attempted (reliability, not throughput) |
| P743-03 | P7.4.3 §17 | INFO | In-loop `LIVE` expiry / double consume unreachable |
| P743-04 | P7.4.3 §17 | INFO | Loop cost excludes real detection/embedding/recognition cost |
| P743-05 | P7.4.3 §17 | INFO | Large geometric jump reports `excessive_motion` not `track_broken` |
| F-P746-01 | P7.4.6 §19 | MEDIUM | Gap bound and window bound not mutually constrained |
| F-P746-02 | P7.4.6 §19 | MEDIUM | Real frame period is enrollment-size dependent; the gap bound is a single absolute |
| F-P746-03 | P7.4.6 §19 | MEDIUM | `min_observations < 3` makes attendance structurally impossible |
| F-P746-04 | P7.4.6 §19 | LOW | Slow recognition and camera stall both surface as `frame_gap_exceeded` |
| F-P746-05 | P7.4.6 §19 | LOW | Camera capture interval unmeasured |
| F-P746-06 | P7.4.6 §19 | INFO | `live_ttl_s` has no measurement anchor |
| F-P746-07 | P7.4.6 §19 | INFO | P7.1 "per frame" = arithmetic sum; P7.4.3 = doubles loop; neither is pipeline latency |
| F-P746-08 | P7.4.6 §19 | INFO | Calibration protocol has no dataset/governance artefact |
| F-P747-01 | P7.4.7 §19 | MEDIUM | Shipped `CameraConfig` default 1280×720 cannot open the available camera |
| F-P747-02 | P7.4.7 §19 | MEDIUM | Camera read-to-read intervals bimodal (69.5 % < 10 ms, 22.9 % ≥ 100 ms) |
| F-P747-03 | P7.4.7 §19 | MEDIUM | `observed_at` records read time, not capture time (~130 ms staleness, derived) |
| F-P747-04 | P7.4.7 §19 | MEDIUM | Recognition dominated by per-candidate storage I/O, not comparison math |
| F-P747-05 | P7.4.7 §19 | LOW | Detection/embedding 11 %/22 % above P7.1 (battery/thermal suspected) |
| F-P748-02 | P7.4.8 §12 | Medium | One corrupt record denies recognition to every employee (availability) |
| F-P748-03 | P7.4.8 §12 | Low–medium | Same sidecar parsed twice per candidate; listing ≈22 % of the N=100 call |
| F-P748-04 | P7.4.8 §12 | Low | Scoring re-validates the query per candidate |
| F-P748-05 | P7.4.8 §12 | Low | `list_employee_ids()` is O(N) opens, not a listing |
| F-P748-06/07 | P7.4.8 §12 | Info | No embedding-replacement path; "production" recognition is the demo loop |
| F-P7410-03 | P7.4.10 (open) | Medium | No batch read; one connection per eligibility call |
| F-P7414R-01 | P7.4.14-R §19 | Low | Caller-visible cancellation latency 1.2–2.3× the statement bound |
| F-P75-04 / F-P75-05 | P7.5 §11 | Medium / Low | Timing params jointly unsatisfiable; very high frame rates disable the window |
| **F-P76-01** | **this checkpoint** | **MEDIUM** | **Same-machine cross-session measurement variance ≈2×, uniform across stages** |

F-P76-01 is a genuinely new observation about the *evidence*, not about the code: it is raised because it invalidates comparisons across reports and therefore had to be dispositioned before any optimization could be recommended.

---

## E. Measurement methodology

| Item | Detail |
|---|---|
| Machine | Intel Core i5-6300U @ 2.40 GHz, 4 logical CPUs, 7.88 GiB RAM — **same machine as P7.1** |
| Software | CPython 3.14.7, OpenCV 5.0.0, NumPy 2.5.3, psycopg 3.3.6 (`EXECUTED`, from the benchmark's own environment report) |
| CV benchmark | `tools/benchmark_cv_pipeline.py --json tmp/p7_6_performance/cv_baseline_rerun.json` — the repository's own tool, unchanged |
| CV inputs | in-memory synthetic frames, no face content; synthetic embeddings built with the real SFace model; temporary data root created and removed by the tool |
| CV iterations | detection/quality/crop 20–200 per case with 3 warm-up iterations; embedding 50; `recognize()` 30 per N; cosine-only 200; end-to-end 5 passes × 40 frames |
| Liveness benchmark | copy of `tmp/p73_verify/measure_liveness_overhead.py` at `tmp/p7_6_performance/measure_liveness_overhead_rerun.py`; 20 batches × 100 windows × 4 observations = 2,000 windows, 200 warm-up windows |
| Warm-up | as implemented by each tool (3 iterations for the CV stages, 200 windows for liveness) |
| Percentiles | p95 reported where the tool reports it; **p99 not reported for the CV stages** because the sample sizes (20–50) do not support a meaningful p99 |
| Statistical caution | the liveness micro-benchmark aggregates per batch, so its p95/p99 describe batch means, not individual calls |
| Reproducibility | CV benchmark result consistent with P7.1 *proportionally* (~0.5×, uniform) but **not** reproducible in absolute terms — F-P76-01; liveness micro-benchmark reproduced its P7.3 shape (15.8 µs vs 22.85 µs p50, 63.2 µs vs 91.4 µs per window, 2,000/2,000 windows closed `LIVE`) |
| Power state | unknown this session; P7.4.7 recorded battery at 76 %. Not measured here → `NOT MEASURED` |
| Concurrency | one benchmark at a time; no background load controlled for; the liveness run and the CV run did not overlap |
| Limitations | one machine, one OS build, synthetic inputs, no camera, no real biometric data, no database, no long-duration soak, no thermal control |

**Deliberate choice:** the CV benchmark was run *before* reading its output to avoid selecting a favourable run, and it was run only **once**. A single run cannot establish a distribution, which is precisely why F-P76-01 is raised rather than a speed-up being claimed.

---

## F. Baseline results

All values are p50 in milliseconds unless stated. `HISTORICAL` = recorded by the cited report; `EXECUTED` = measured in this checkpoint.

| Finding | Operation | Baseline (historical) | Measurement (P7.6 rerun) | Status |
|---|---|---:|---:|---|
| F-P747-05 | detect() 1280×720 | 140.76 (P7.1) | **70.58** | NOT REPRODUCED (opposite direction) |
| F-P747-05 | detect() 640×360 | 41.67 (P7.1) | **17.47** | NOT REPRODUCED |
| — | quality 240×240 | 0.876 (P7.1) | **0.534** | per-stage variance |
| — | crop 240×240 | 0.0125 (P7.1) | **0.0121** | unchanged (no variance where there is no work) |
| F-P747-05 | embed() 240×240 | 40.61 (P7.1) | **20.06** | NOT REPRODUCED |
| F-P747-04 | recognize() N=1 | 41.02 (P7.1) | **22.39** | variance |
| F-P747-04 | recognize() N=10 | 68.52 (P7.1) | **37.80** | variance |
| F-P747-04 | recognize() N=100 | 358.16 (P7.1) | **198.87** | variance; still linear |
| F-P747-04 | cosine-only N=100 | 0.0067 (P7.1) | **0.0032** | variance; scoring remains negligible |
| F-P748-03/05 | `list_employee_ids()` N=100 | 80.67 (P7.1) | **41.33** | variance; **share of the call reproduces at 21 %** |
| F-P747-04 | `load()` one record | 1.904 (P7.1) | **0.94** | variance; per-record cost |
| F-P746-02 | end-to-end per-frame | 47.61 (P7.1) → 21.0 fps | **24.32 → 41.12 fps** | variance |
| — | `observe()` isolated | 22.85 µs (P7.3) | **15.80 µs** | reproduced shape |
| — | liveness window close | 91.38 µs (P7.3) | **63.21 µs** | reproduced shape |
| — | temporal `update` | 29.0 µs/call (P7.1) | **29.0 µs/call**, 29.658 ms/10k | reproduced |
| P743-01 / F-P746-01 | frame-gap boundary | 0.51 s interval ⇒ `frame_gap_exceeded` (P7.4.3) | **not re-run** (requires the in-loop harness; P7.4.3 evidence stands) | HISTORICAL |
| F-P747-02 | camera interval distribution | 69.5 % < 10 ms, 22.9 % ≥ 100 ms, p95 134 ms | **not re-run** (requires a camera session — not authorized) | NOT MEASURED here |
| F-P746-05 | camera capture interval | — | — | **NOT MEASURED** |
| F-P7410-03 | eligibility call with DB | 50.9 / 57.6 ms (P7.4.14-R) | **not re-run** (requires a DB) | HISTORICAL |
| F-P7414R-01 | cancelled lookup caller latency | 311.3–419.8 / 564.9 ms (P7.4.14-R) | **not re-run** (requires a DB) | HISTORICAL |

**Derived (not separately measured):** at N=100 the storage components inside one `recognize()` call are `list_employee_ids()` 41.33 ms + 100 × `load()` ≈ 94 ms ≈ **135 ms of 198.87 ms ≈ 68 %**, leaving ≈ 6 ms embedding and ≈ 0.003 ms scoring. Outside the benchmark the production path also opens the enrollment manifest per candidate (P7.4.8), so this is a lower bound on the I/O share.

---

## G. Finding-by-finding disposition

### P743-01 — frame-gap coupling confirmed in-loop · **ACCEPTED LIMITATION**
Impact: a deployment whose frame period exceeds `max_frame_gap_s` denies every user, fail-closed. Evidence: P7.4.3 §10 measured the boundary at exactly 0.50 s (equality accepted, 0.51 s kills the window) and showed a 0.6 s downstream step widens the interval. Root cause: `observed_at` is captured at frame read, so the observed gap includes the previous frame's whole processing period — plus a single absolute bound. No code change: the bound is a policy value pending `OD-03`, and the failure direction is safe. Remaining risk: silent total denial presented as `UNKNOWN`.

### P743-02 — `LIVE` consumed before the write · **ACCEPTED LIMITATION (not a performance finding)**
Impact: on engine failure the user must complete a new window; no bypass, no persistence. Evidence: P7.4.3 §14. Kept in the inventory because it appears in the performance report, but it is a reliability ordering property. No change.

### P743-03 / P743-04 / P743-05 — **ACCEPTED LIMITATIONS (INFO)**
Coverage gaps and figure-interpretation limits, all still true. P743-04 is the one that matters most operationally: the 6.788 ms loop figure measures orchestration with doubles and **must never be quoted as pipeline latency**. This checkpoint measured the real stages separately (§F); they are 10–30× larger.

### F-P746-01 — gap and window bounds not mutually constrained · **DEFERRED (to the calibration decision)**
Impact: a configuration can pass every constructor invariant and be incapable of deciding. Evidence: P7.4.6 §9.3 (`SOURCE-REVIEWED`) and P7.5 §7.3/§7.6 (**measured**: at the N=100 period, 0.5058 s, the fixture family produces no decision — `frame_gap_exceeded` at the first gap *and* a rate floor of 2.0 Hz that is unreachable because 1/0.5058 = 1.977). Root cause: the relation `max_frame_gap_s > T_period` (and `min_observation_rate_hz < 1/T_period`) is a deployment property no validator can see without a declared period. Deferred rather than fixed: any enforcement needs the period to be a declared input, which is exactly the calibration decision (`OD-03`) still open. No code change.

### F-P746-02 — frame period is enrollment-size dependent · **ACCEPTED LIMITATION (confirmed, magnitude re-measured)**
Evidence today: `recognize()` p50 22.39 ms at N=1 → 198.87 ms at N=100 (**8.9×**), driven by per-record file reads; P7.1 recorded 41.02 → 358.16 ms (8.7×). The *ratio* is stable across sessions even though the absolute values halved — a stronger confirmation than either single report. Root cause: one file pair per employee, opened per call (P7.4.8 §6). Remaining risk: a bound tuned at small enrollment denies at scale. The structural fix is the §H proposal; the timing consequence needs `OD-T05`.

### F-P746-03 — `min_observations < 3` disables attendance · **ACCEPTED LIMITATION (documented constraint)**
`SOURCE-REVIEWED`: the temporal verifier needs 3 consecutive matched frames inside one window and resets when a new window opens; no `LivenessConfig` validator rejects `< 3`. Evidence unchanged from P7.4.6. No code change (P7.5 §12-R2 proposes the invariant and awaits approval); it is a configuration constraint, not a performance issue.

### F-P746-04 — slow recognition and camera stall both surface as `frame_gap_exceeded` · **ACCEPTED LIMITATION**
Evidence: P7.4.3 §10.3 measured the 0.6 s recognition-delay case producing `frame_gap_exceeded`. Diagnostic ambiguity only; a new reason code would be a behaviour change and is not authorized.

### F-P746-05 — camera capture interval unmeasured · **INSUFFICIENT EVIDENCE / DEFERRED**
P7.4.7 measured read intervals (bimodal), not capture intervals. Closing it needs a camera session, which is not authorized. No action.

### F-P746-06 / -07 / -08 — **ACCEPTED LIMITATIONS (INFO)**
`live_ttl_s` has no measurement anchor; historical figures are not pipeline latency; the calibration protocol has no dataset. All three were re-confirmed by P7.5 (which added that no liveness configuration exists at all).

### F-P747-01 — default 1280×720 cannot open the available camera · **DEFERRED (operability, not performance)**
Impact: `run_live` cannot start with defaults on this hardware; the camera service fails closed. Not a performance finding and not fixable by optimization — it is a configuration/hardware decision belonging to P8.3 (deployment) or P8.4 (documentation). Recorded, not actioned. Note that today's benchmark measured 1280×720 *detection on synthetic frames* at 70.6 ms, which says nothing about whether the camera can deliver that mode.

### F-P747-02 — bimodal camera intervals · **ACCEPTED LIMITATION (device property)**
Evidence: P7.4.7, 4 runs, 69.5 % < 10 ms and 22.9 % ≥ 100 ms, p95 ≈ 134 ms, longest fast run 4, reproduced across every run. Not re-measured here (no camera). Consequence: "1/fps" reasoning is invalid on this device class and any budget must be derived from p95/p99. No code change is possible or appropriate.

### F-P747-03 — `observed_at` is read time, not capture time · **ACCEPTED LIMITATION**
Evidence: P7.4.7 §10 (derived ≈130 ms staleness from buffer depth × capture period), consistent with P7.4.6's ordering analysis. Root cause: the loop timestamps at read, deliberately, so a frame's processing period cannot be attributed to the face. Changing it would alter the liveness timing contract; not authorized and not a performance defect.

### F-P747-04 — recognition dominated by per-candidate storage I/O · **OPTIMIZATION RECOMMENDED**
Impact: at N=100, `recognize()` is 198.87 ms of which ≈68 % is file I/O (41.33 ms listing + ≈94 ms loading 100 records) and ≈0.003 ms is scoring. At N=300 this is the difference between a usable frame period and an unusable one. Evidence: today's `EXECUTED` figures plus P7.4.8's `SOURCE-VERIFIED` call-graph (4 opens, 3 JSON parses, ~6 stats per candidate). Root cause: one file pair per employee, opened per call, with the sidecar parsed twice. Proposal: §H-O1. **Needs owner approval.** No change made.

### F-P747-05 — detection/embedding 11 %/22 % above P7.1 · **NOT REPRODUCED**
Today's unmodified tool measured detection **50 % below** P7.1 (70.58 vs 140.76 ms) and embedding **51 % below** (20.06 vs 40.61 ms) on the same machine with unchanged stage sources. The "drift" is therefore not a trend and not attributable to P7.1; P7.4.7's higher figures are a third point on the same scatter. Superseded by F-P76-01.

### F-P748-02 — one corrupt record denies recognition to everyone · **ACCEPTED LIMITATION (availability)**
`SOURCE-VERIFIED`: typed errors propagate; fail-closed is intentional and correct for identity safety. The availability consequence for a large site is a policy question, not a performance defect. No change.

### F-P748-03 — sidecar parsed twice per candidate; listing ≈22 % of the call · **OPTIMIZATION RECOMMENDED (reproduced)**
Evidence: **reproduced today** — `list_employee_ids()` = 41.33 ms of a 198.87 ms N=100 call = **20.8 %**, against P7.1's ≈22 %. Root cause: discovery enumerates and parses every sidecar, then `load()` re-opens and re-parses the same sidecar. Proposal: §H-O1 removes the discovery pass entirely. No change made.

### F-P748-04 — scoring re-validates the query per candidate · **DEFERRED**
Evidence: P7.4.7's proxy measured ≈0.06 ms/candidate; today's benchmark measures cosine-only at 0.0032 ms per call, so the earlier figure is **not reproduced** on this tool. Either way the term is ≤3 % of the call and becomes material only *after* the I/O term is removed. `INCONCLUSIVE` on magnitude, `DEFERRED` on action. Not worth a change that risks the documented validation contract of a public function.

### F-P748-05 — `list_employee_ids()` is O(N) opens · **OPTIMIZATION RECOMMENDED (same fix as F-P748-03)**
Evidence: today 41.33 ms at N=100 for a "listing" (0.41 ms per sidecar) — cheap per item, linear in employees, and it exists only to feed a loop that then re-reads everything. Its name still invites a future caller to poll it. Proposal §H-O1 subsumes it.

### F-P748-06 / F-P748-07 — **ACCEPTED (INFORMATIONAL)**
No replacement path; "production recognition" is the demo loop. Both remain true and constrain any cache design (which is why no cache is proposed).

### F-P7410-03 — one connection per eligibility call, no batch read · **ACCEPTED LIMITATION**
Evidence: P7.4.14-R measured 50.9 / 57.6 ms per eligibility call against a disposable cluster, dominated by connection establishment; the guard/DSN/identity rules and single-slot capacity are deliberately unchanged by P7.4.15. A pool would be an architecture change (new lifecycle, new failure modes, new timeouts) and is not justified by a 50 ms cost on a decision that is bounded at 3 s. No change.

### F-P7414R-01 — caller-visible cancellation latency · **ACCEPTED LIMITATION (carried, dispositioned in P7.4.15)**
Already dispositioned; no new evidence here and no DB was contacted. The 250 ms figure is a server-side statement bound, not an end-to-end promise.

### F-P75-04 / F-P75-05 — timing feasibility · **INCONCLUSIVE (carried)**
Measured in P7.5 §7.3/§7.6: at the N=100 period the fixture family cannot decide; at 0.02 s intervals every frame is dropped. These are configuration-selection findings whose resolution is the calibration decision, not an optimization.

### F-P76-01 — same-machine cross-session variance ≈2× · **FIX REQUIRED (methodology), no code**
Impact: it invalidates every cross-report comparison and would silently corrupt any before/after optimization measurement taken in different sessions. Evidence: §F table — a uniform ≈0.5× factor on detection, embedding, recognition, listing and end-to-end, with unchanged stage sources, against a stage whose cost did not move (crop 0.0125 → 0.0121 ms). Root cause: machine state (power plan/battery, thermal throttling, CPU frequency, background load) — `NOT MEASURED` here, so the *cause* is a hypothesis while the *effect* is measured. **Remediation is procedural, not code:** any future optimization must record a same-session A/B baseline, and no performance claim may span sessions. Recorded as a constraint on P7.7 and on any later optimization work.

---

## H. Proposed optimizations

**Status of every proposal: `PROPOSED` — none implemented, none authorized.**

### H-O1 — per-call validated snapshot for recognition (subsumes F-P747-04, F-P748-03, F-P748-05)

| Field | Detail |
|---|---|
| Exact files/functions | `src/embedding_storage.py` (new internal `iter_validated()` yielding `(employee_id, StoredEmbedding, manifest_active)` from a single directory enumeration; existing `load`, `list_employee_ids`, `_read_metadata`, `_persist` unchanged and still authoritative for their own callers); `src/face_recognition.py::FaceRecognitionService.recognize` (build the candidate list from that one pass instead of `list_employee_ids()` + per-candidate `_is_eligible` + `load`) |
| Minimal change | one new read path private to the storage service, and one call site in `recognize`. No signature change to public APIs, no new dependency, no cache, no persistence, no format change |
| Expected benefit | removes the discovery pass and one of the two sidecar parses per candidate: structurally 3 of 4 opens and 2 of 3 JSON parses per candidate disappear (P7.4.8 §11-O1). At today's numbers the removable share is `list_employee_ids()` 41.33 ms (21 %) plus one redundant sidecar parse per candidate. **No numeric gain is claimed** — it has not been implemented or measured |
| Risk | correctness: must reproduce byte-identical decisions, the same eligible/ineligible set, and the same typed exceptions (`CorruptEmbeddingRecordError`, `EmbeddingRecordFormatError`, `RecognitionStorageError`) — including fail-closed on the first bad record. Security: eligibility inputs must come from the same manifest read as today, so no widening of who is a candidate (F-P749-01 must not regress). Fresh every call, so no staleness class is introduced |
| Required tests | existing `tests/test_embedding_storage*.py` and `tests/test_face_recognition*.py` unchanged must pass; new equivalence test over a fixed fixture asserting identical scores/decisions/exception classes between the old and new paths; a fail-closed test with one corrupt record |
| Required benchmark | same-session A/B (`F-P76-01`): old vs new `recognize()` at N=1/10/100, ≥30 iterations each, interleaved to cancel drift |
| Approval | **not requested here**; requires explicit owner authorization |

### H-O2 — none

No other optimization is proposed. In particular, **no cross-call cache, preload, index, connection pool or parallel recognition is proposed** (P7.4.8 §11 O5/O6/O7): each introduces a staleness or consistency surface, and the eligibility authority work has just made "who is active" a database read. The remaining costs — detection at 70.6 ms and embedding at 20.1 ms — are model inference and would require changing the model or hardware, which is out of scope.

---

## I. Changes implemented

**No source-code changes were authorized or implemented during this disposition review.**

The repository's production and test files are byte-identical to their state at checkpoint start (§M). Only new files were created under `tmp/p7_6_performance/` and this report.

---

## J. Test and verification results

| Command | Result | Duration | Label |
|---|---|---|---|
| `./.venv/Scripts/python.exe tmp/p7_6_performance/measure_liveness_overhead_rerun.py` | 2,000 windows, 2,000 `LIVE` closes, p50 15.80 µs/observation, 63.21 µs/window; JSON written | ~10 s | `EXECUTED` |
| `./.venv/Scripts/python.exe tools/benchmark_cv_pipeline.py --json tmp/p7_6_performance/cv_baseline_rerun.json` | completed all stages, JSON written, temp data root removed (`temp_data_root_removed` true) | ≈1 min | `EXECUTED` |
| `git log 161d869..HEAD -- <stage files>` | no commits for `face_detection`, `face_embedding`, `quality`, `embedding_storage`, `temporal_verification` | — | `EXECUTED` |
| `git status --short` | unchanged set (see §M) | — | `EXECUTED` |
| Test suite | **not run** — no code changed, so there is nothing for a suite to validate; the liveness suites' status is recorded in P7.5 (189 passed) | — | `NOT TESTED` |
| Camera, database, production paths | not exercised | — | `NOT TESTED` |

**Interpretation guard.** These are synthetic-input, single-machine, single-session figures. They establish the *shape* of the cost (I/O-bound, linear in candidates, ~2× session-shifted) and nothing about production latency, camera throughput or user-visible performance.

---

## K. Security, reliability, and privacy impact

- **No change was made**, so nothing in this checkpoint alters fail-closed behaviour, RBAC, sessions, audit integrity, attendance decisions, timeouts, worker lifecycle, locking or database safeguards.
- **Proposed H-O1 touches the recognition read path**, which is security-adjacent: it must preserve the eligibility decision (F-P749-01 remediation) exactly, keep fail-closed typed errors, and not widen the candidate set. That is why the proposal states the equivalence and fail-closed tests as prerequisites rather than optional extras.
- **Privacy:** no biometric material was read. The CV benchmark uses in-memory synthetic frames and synthetic embeddings derived from synthetic crops; the liveness benchmark uses invented integers. No employee ID, name, embedding, image, attendance record or audit line was accessed, printed or written. No credential or DSN appears in this report or in the artifacts.
- **No test used real employee data, a camera, or a production database.**

---

## L. Residual findings

| Item | Status | Note |
|---|---|---|
| F-P76-01 cross-session variance | OPEN (procedural) | every future A/B must be same-session |
| F-P747-04 / F-P748-03 / F-P748-05 storage I/O | OPTIMIZATION RECOMMENDED, unapproved | §H-O1 |
| F-P748-04 scoring revalidation | DEFERRED / INCONCLUSIVE magnitude | becomes relevant only after O1 |
| F-P746-01 / F-P746-02 / F-P75-04 / F-P75-05 timing feasibility | DEFERRED to calibration (`OD-03`, `OD-T02…T07`) | blocked by the P7.5 `INCONCLUSIVE` calibration |
| F-P746-05 camera capture interval | NOT MEASURED | needs a camera session |
| F-P747-02 / F-P747-03 | ACCEPTED LIMITATION | device properties; not re-measured |
| F-P7410-03 one connection per call | ACCEPTED LIMITATION | pooling = architecture change |
| F-P7414R-01 cancellation latency | ACCEPTED LIMITATION | dispositioned in P7.4.15 |
| F-P747-01 default camera mode cannot open | DEFERRED to P8.3/P8.4 | operability, not performance |
| Production-path latency at realistic enrollment | NOT MEASURED | the benchmark is a harness, not `run_live` |
| Camera throughput under load, thermal soak | NOT MEASURED | not authorized |

---

## M. Final repository state

| Item | Initial | Final |
|---|---|---|
| Branch | `main` | `main` (unchanged) |
| HEAD | `f8e2447…32869` | `f8e2447…32869` (unchanged) |
| `git status --short` | `M tests/test_provision_negative_schema_cases.py`; 3 untracked paths | same `M` line and 3 previous untracked paths **plus** this report and `tmp/p7_6_performance/` |
| Changed files | — | **none** (no tracked file modified by this checkpoint) |
| Created artifacts | — | `docs/PHASE7_6_PERFORMANCE_FINDINGS_DISPOSITION_REPORT.md`; `tmp/p7_6_performance/measure_liveness_overhead_rerun.py`; `tmp/p7_6_performance/liveness_overhead.json`; `tmp/p7_6_performance/cv_baseline_rerun.json`; `tmp/p7_6_performance/logs/` |
| User changes preserved | yes | yes — the P7.4.15 test edit and both prior reports untouched; `tmp/p73_verify/liveness_overhead.json` and `tmp/p7_1_benchmark/results.json` **not** overwritten |
| Git writes | none | none |

---

## N. Final disposition

**PASS WITH FINDINGS.**

The checkpoint did what it was authorized to do: it inventoried every existing performance finding, re-measured what could be measured safely, established that one finding is not reproducible, confirmed the one structurally significant finding with an independently reproduced share, and produced one optimization proposal without implementing it.

It is not a `PASS` because the evidence base has a real defect — the ≈2× cross-session variance (F-P76-01) means the project cannot currently compare performance across reports, and the only substantive optimization (H-O1) remains unapproved. It is not `FAIL`: nothing measured contradicts the architecture, no performance target is violated (there is no approved target), and every finding is either accepted, deferred to a named decision, or proposed for approval.

**No performance improvement is claimed.** No before/after comparison was performed, because no change was made.

---

## O. Checkpoint boundary

- **P7.6 is complete** with this report.
- **P7.7 has NOT started.** No future checkpoint was executed, planned in detail, or begun.
- No phase, checkpoint, milestone or sub-checkpoint was added, reordered or skipped.
- The owner must review and approve this report before authorizing **P7.7 — Phase 7 Final Regression**.
- If H-O1 is approved, it requires its own authorization and a same-session A/B benchmark before any claim is made.

*Nothing in this report may be read as production performance readiness, camera throughput, or a measured speed-up.*
