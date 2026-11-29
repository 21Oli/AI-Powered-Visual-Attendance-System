# Phase 7.4.6 — Timing Policy & Calibration Protocol Approval

**Checkpoint:** P7.4.6 — Timing Policy & Calibration Protocol Approval
**Mode:** Read-only analysis, policy design, protocol preparation. **No measurement, no calibration, no source change.**
**Date:** 2026-11-29
**Baseline:** `main` @ `161d869adaae90b30020cf42de218b287fb87f02` **plus the uncommitted P7.4.5 working-tree changes** (verified intact, §3)
**Disposition:** **COMPLETE WITH FINDINGS**
**Calibration readiness:** **NOT MET**

**Evidence labels:** `EXECUTED` (read-only command run here), `VERIFIED` (read directly from current source),
`HISTORICAL` (recorded by an earlier checkpoint, not re-measured), `PROPOSED`, `NOT TESTED`,
`NOT MEASURED`.

---

## 1. Executive summary

This checkpoint answers the engineering questions that blocked calibration, and
prepares a calibration protocol that an owner can review. It performs **no
measurement, no calibration and no source change**.

**The timing architecture is now fully reconstructed from source** (`VERIFIED`).
The loop timestamps each frame **at read**, then runs detection → face-count
policy → quality → crop → **recognition** → liveness observation → verifier →
gate → attendance. Because the timestamp precedes all processing and the loop is
sequential, the interval the liveness component sees between two observations is
the **whole previous frame's processing period** (or the camera period, whichever
is longer) — recognition time is therefore inside the liveness timing budget, not
merely beside it.

**Three structural results matter more than any single number.**

1. **The gap bound and the window bound are not independently choosable**
   (`VERIFIED`). `max_frame_gap_s ≤ max_window_s` is enforced at construction, but
   nothing enforces the relation that actually decides feasibility:
   `(N−1)·T_period ≤ max_window_s`. A configuration can pass every validator and
   still be incapable of ever deciding, because the gap bound admits periods the
   window bound then rejects. This is a policy/validation gap, not a crash.
2. **`min_observations < 3` makes attendance structurally impossible**
   (`VERIFIED`, extending AUD-14/F-05). The temporal verifier needs
   `min_consistent_frames = 3` **inside one liveness window**, and the streak is
   reset whenever a new window opens. If the window can decide below 3
   observations, the `LIVE` arrives before the streak can complete and is then
   destroyed by the next frame (`UNKNOWN reset`). This must be an explicit
   calibration constraint.
3. **The real frame period is enrollment-size dependent** (`HISTORICAL`, P7.1):
   recognition measured ≈42.6 ms at N=1 but ≈363.6 ms at N=100 because of
   per-candidate file I/O. A single absolute gap bound therefore has a
   deployment-scale dependency that no current document quantifies.

**Historical evidence is reconciled, not combined.** P7.1's 184.8 / 505.8 ms are
an **arithmetic sum of separately measured stages** (detection-dominated), not a
loop measurement. P7.4.3's 6.788 ms p50 whole-loop is a loop in which the
detector, quality assessor, embedder and recogniser are **doubles** — it measures
orchestration + liveness + gate + engine overhead (≈0.106 ms/frame), not pipeline
latency. **Neither is real pipeline latency at HEAD, and neither supports an FPS
or real-time claim.** No timing number is proposed as a value.

**Recommendation.** Keep the implemented policy *shape* (bounded observation
count + minimum span + maximum gap + maximum window — Policy B, which the code
already is), and **derive every number from a measured frame-period distribution
per device class**, with an explicit declared deployment period. Reject runtime
adaptive timing (Policy C): widening bounds automatically could let a stalled
sequence look normal. Per the checkpoint's rules, every numeric value is marked
`OWNER DECISION REQUIRED — MEASUREMENT REQUIRED`. A supplementary idea worth
owner consideration is a *period-relative* gap bound (Policy D) that keeps static
numbers but ties them to the declared period.

**Calibration protocol is prepared** in full: separate objectives, eight metrics
with denominators and intervals, participant/session/device-level partitioning,
a testing-condition matrix, statistical method, and a governance gate. **Nothing
in the governance gate is met**, and no owner decision is made here.

**Prepared and reviewable; not authorized.** Calibration requires
`OD-03`, `OD-T01`…`OD-T12` plus governance items, all `PENDING`.

---

## 2. Checkpoint authorization and scope

**Authorized and used.** Read-only inspection of source, tests, configuration,
reports and Git state; mathematical timing analysis; policy alternatives;
calibration-protocol and statistical design; privacy/governance readiness
analysis; owner decision matrix; creation of the single authorized report.

**Not authorized and not performed.** No source, test or configuration change; no
threshold or constant change; **no calibration, benchmark, timing run, performance
measurement or parameter sweep**; no optimization; no camera opened; no image,
biometric, employee or attendance data created, captured or processed; no
human-subject work; no attendance/audit/database/auth/RBAC/security change; no
dependency change; no Docker/deployment change; no enablement; **no Git write of
any kind**.

**Scope boundary.** This report proposes a policy and a protocol. It does not
approve either, and it does not authorize calibration.

---

## 3. Preflight and baseline evidence

| Item | Value | Label |
|---|---|---|
| Repository root | `C:\Users\olibe\Desktop\AI-Powered-Visual-Attendance-System` | `EXECUTED` |
| Branch | `main` | `EXECUTED` |
| HEAD | `161d869adaae90b30020cf42de218b287fb87f02` | `EXECUTED` |
| `git status --short` | `M DEVELOPMENT_STATUS.md`, `M PROJECT_PLAN.md`, `M README.md`, `M docs/PHASE7_ADVANCED_LIVENESS_OPTIMIZATION_PLAN.md`, `M src/integration_demo.py`, `M src/liveness.py`, `M tests/test_liveness.py`, `M tests/test_liveness_integration.py`; untracked: five Phase 7 reports + `PHASE7_4_5…` + `tests/test_liveness_logging_privacy.py` | `EXECUTED` |
| P7.4.5 report | present, 36,907 bytes | `EXECUTED` |
| P7.4.6 report path | **absent** before creation (no collision) | `EXECUTED` |
| `git diff --stat` | 8 files, **530 insertions / 52 deletions** — identical to the P7.4.5 report's §10 | `EXECUTED` |

### 3.1 P7.4.5 remediation verification (`VERIFIED`)

The working tree is **exactly** the state P7.4.5 reported:

| Check | Evidence | Result |
|---|---|---|
| Change-set matches P7.4.5 §9/§10 | same 8 modified files, same insertion/deletion counts | **intact** |
| New privacy test module present | `tests/test_liveness_logging_privacy.py` (untracked, 283 lines) | **intact** |
| F-01 reason propagation present | `REASON_FACE_POLICY_REJECTED`, `REJECTION_REASONS`, `LivenessObservation.rejection_reason`, `_face_policy_rejection_reason()` | **intact** |
| F-02(a) clock enforcement present | `_expire(observed_at=…)`, non-finite/backwards guards, `_live_decided_at`, `_last_clock_read` | **intact** |
| No threshold or default introduced | `src/config.py` digest `3d9b0d36a8ef0e1e70550cc3e45b2da3` — unchanged since R1 | **intact** |
| Attendance logic untouched | `src/attendance.py` `82aa6fb86a4533525de030165e821de1` | **intact** |
| Temporal verifier untouched | `src/temporal_verification.py` `17ca1c608118cca5a66af489063d22ee` | **intact** |
| Liveness source digest | `src/liveness.py` `896983b051f18f725c1c011d2d02c6b8` (post-P7.4.5) | recorded for future checkpoints |
| Orchestrator digest | `src/integration_demo.py` `35d743b4df489d30b4de18d6d2ef2ae8` | recorded |

**No baseline mismatch, no overwritten remediation, no stop condition triggered.**
The historical HEAD alone does not describe the source; the P7.4.5 deltas above do,
and they match the report.

---

## 4. Source / report review inventory

**Source inspected (`VERIFIED`):** `src/liveness.py` (observation/window/`_expire`/
`consume_live`/rejection path), `src/config.py` (`LivenessConfig` 500–700,
`TemporalVerificationConfig` 355–420), `src/integration_demo.py` (`run_live`
timing region 1040–1210, `_apply_liveness_result`, `_liveness_allows_attendance`,
`_record_liveness_rejection`, `_face_policy_rejection_reason`),
`src/temporal_verification.py` (`update` streak/window, `reset`),
`src/face_recognition.py` (`recognize` embedding + per-candidate loop), and the
four liveness test modules.

**Reports reviewed (`VERIFIED` content):** P7.1 CV baseline; P7.2 architecture;
P7.3 implementation; P7.3 source audit; P7.3-R1 remediation; P7.4.1 validation
plan; P7.2a calibration design (§10 timing constraints read in full); P7.4.2
synthetic contract validation; P7.4.3 in-loop performance & failure paths (§9, §10
read in full); P7.4.4 findings gate; **P7.4.5 remediation report**; Phase 6
deployment report; `DEVELOPMENT_STATUS.md`; `PROJECT_PLAN.md`; the optimization
plan; `README.md`.

**Filenames verified on disk** (`EXECUTED`); no assumed name was substituted.

---

## 5. Current liveness timing architecture

### 5.1 Frame-processing order (`VERIFIED`)

The order hypothesized in the brief is **confirmed exactly**:

```
camera.read_frame()              ← blocking; returns (ok, frame)
      ↓
frame_observed_at = monotonic()  ← timestamp taken BEFORE any processing
      ↓
detector.detect(frame)                    T_d (detection)
      ↓
assessor.assess_frame_faces(...)          face-count policy (0 / 1 / >1)
      ↓
assessor.assess_face(frame, detection)    quality
      ↓
_safe_crop(frame, quality.box)            T_s (small)
      ↓
recognizer.recognize(crop)                T_r (query embedding + N candidates)
      ↓
liveness.observe(observation(observed_at=frame_observed_at, …))
      ↓
_apply_liveness_result(...)               verifier reset rules
      ↓
verifier.update(recognition) → VERIFIED?
      ↓
_liveness_allows_attendance(...)          consume_live()  ← same iteration
      ↓
attendance.update(...) / durable_service.process(...)
```

Location: `src/integration_demo.py:1071-1073` (timestamp), `1080` (detect),
`1081` (policy), `1092` (quality), `1128` (crop/recognize), `1132-1141` (observe),
`1142-1149` (apply), `1151` (verifier), `1176-1182` (gate), `1183-1196` (write).

### 5.2 Two clocks, two jobs (`VERIFIED`)

| Clock | Source | Used for | Consequence |
|---|---|---|---|
| `observation.observed_at` | `monotonic()` at frame read in `run_live` | window ordering, span, frame gap, rate, timestamp regression | the observed interval is **read-to-read**, i.e. it includes the *previous* frame's processing |
| injected `monotonic_clock` (LivenessService) | same `time.monotonic` in `run_live` | `LIVE`/terminal TTL only | TTL is nearly moot in-loop because the gate consumes in the same iteration |

P7.4.5 hardening now also rejects a non-finite or backwards clock reading, and
bounds a `LIVE` by frame time when the clock has not advanced since issuance
(`VERIFIED`, `_expire`).

### 5.3 What each termination means (`VERIFIED`)

| Condition | Comparison | Result |
|---|---|---|
| observations below minimum / span below minimum | `count < min_observations`, `span < min_window_s` | continue collecting (no decision) |
| inter-observation gap | `gap > max_frame_gap_s` (equality accepted) | `UNKNOWN (frame_gap_exceeded)` — window destroyed |
| burst | `gap < min_observation_interval_s` | frame dropped entirely: no evidence, no timing credit |
| window duration | `span > max_window_s` (equality accepted) | `UNKNOWN (window_timeout)` |
| effective rate | `(count-1)/span < min_observation_rate_hz` | `UNKNOWN (observation_rate_low)` |
| timestamp regression | `now < last_at` | `UNKNOWN (timestamp_regression)` |
| rejected frame (policy/quality) | reported through `record_rejected_frame` | window terminated as `UNKNOWN` with the stated reason |
| usable frame while `LIVE` | — | `UNKNOWN (reset)`; the unconsumed `LIVE` is destroyed |
| camera read failure | — | loop stops; no attendance |
| detector/recognizer exception | — | `run_live` re-raises after logging (session aborts, fail-closed) |

**A rejected frame is a gap-maker for the next window**: the next accepted
observation opens a fresh window, so a single lost frame costs the whole window.

### 5.4 Structural constraints the config enforces (`VERIFIED`, `src/config.py`)

`min_observations ≥ 2`; `max_observations ≥ min_observations`;
`min_window_s ≤ max_window_s`; **`max_frame_gap_s ≤ max_window_s`**;
`min_observation_interval_s < min_window_s`;
`static_ratio_floor ≤ max_motion_ratio`; all durations strictly positive and
finite. `TemporalVerificationConfig` enforces `window_frames ≥ min_consistent_frames`
(default 3) but imposes **no** relation to the liveness window.

---

## 6. Historical performance evidence reconciliation

### 6.1 P7.1 (`HISTORICAL` — derived, not a loop measurement)

P7.1 reports **≈184.8 ms/frame at N=1** and **≈505.8 ms/frame at N=100**, explicitly
labelled an *arithmetic full-frame projection*: detection 141.6 ms (1280×720) +
quality 0.63 ms + crop 0.013 ms + `recognize` 42.6 ms (N=1) or 363.6 ms (N=100).
It states that this "is not a camera loop measurement" and that camera frame rate
was not measured (no camera). Supporting figures: detection 35–42 ms at 640×360,
SFace embed ≈41 ms, cosine ≈0.003–0.007 ms, 4 file opens per candidate.

### 6.2 P7.4.3 (`HISTORICAL` — loop with component doubles)

Whole synthetic loop p50 **6.788 ms**, p95 11.040, max 12.354; per frame p50
**0.1061 ms**; `liveness.observe` p50 **17.70 µs** (n=1728); `consume_live` p50
2.60 µs; `attendance.update` p50 8.10 µs. The report states the detector,
assessor and recogniser are **doubles**, so the figures measure loop + liveness +
gate + engine overhead only.

### 6.3 Why they are not comparable (`VERIFIED` reasoning)

| Dimension | P7.1 | P7.4.3 |
|---|---|---|
| What was timed | individual stages, summed arithmetically | one `run_live` call with component doubles |
| Detection | real YuNet ONNX at 1280×720 | none (scripted) |
| Recognition | real SFace + storage I/O | none (double) |
| Camera | none | fake camera, injected clock |
| Result's meaning | *estimate* of a real frame budget's shape | *overhead* the liveness path adds to a loop |
| Dominant term | detection (≈77 % of the N=1 sum) | none (all negligible) |

**Conclusion.** P7.1 bounds the *shape and scale* of a real budget (detection
dominates; recognition is enrollment-size dependent). P7.4.3 bounds the
*orchestration overhead* (~0.1 ms/frame, with `observe` ≈18 µs). Averaging them,
summing them, or reading either as pipeline latency would be wrong. **Real
pipeline latency, real camera period and real recognition latency at HEAD are
`NOT MEASURED`.**

---

## 7. Timing dependency table

| Timing mechanism | Source / location | Current behaviour | Evidence type | Risk / impact |
|---|---|---|---|---|
| Frame timestamp | `integration_demo.py:1071-1073` | `monotonic()` immediately after `read_frame()` | `VERIFIED` | makes gaps processing-inclusive (see §9) |
| Frame-gap bound | `liveness.py` continuity branch; `LivenessConfig.max_frame_gap_s` | `gap > bound` ⇒ `UNKNOWN (frame_gap_exceeded)`; equality accepted | `VERIFIED`; in-loop confirmation `HISTORICAL` (P7.4.3: 0.50 s decides, 0.51 s denies) | below the real period ⇒ every window fails (silent denial) |
| Observation cadence | emergent: one observation per accepted frame, sequential loop | ≈ max(camera period, previous frame's full processing) | `VERIFIED` (ordering); `NOT MEASURED` (numbers) | couples liveness to recognition cost |
| Burst filter | `min_observation_interval_s` | closer frames dropped with no credit | `VERIFIED`; boundary-tested `HISTORICAL` | too large ⇒ no window at all |
| Liveness window | `min_window_s` / `max_window_s` | minimum span required; exceeded ⇒ `window_timeout` | `VERIFIED` | must admit 3 matched frames (AUD-14) |
| Minimum observations | `min_observations` | no decision below it | `VERIFIED` | **< 3 ⇒ attendance structurally impossible** (§9.4) |
| Rate floor | `min_observation_rate_hz` | `(count−1)/span < floor` ⇒ UNKNOWN | `VERIFIED` | must be ≤ 1/period |
| TTL (LIVE) | `live_ttl_s`, `_expire` | expires; same-iteration consumption makes it a safety net | `VERIFIED` (P7.4.5 guards) | too short ⇒ stale-before-gate; too long ⇒ stale authorization window |
| Terminal TTL | `terminal_ttl_s` | expires `SPOOF`/`UNKNOWN` to IDLE | `VERIFIED` | housekeeping only |
| Recognition delay | `recognizer.recognize()` before `observe` | adds directly to the next observed gap | `VERIFIED` (ordering); `HISTORICAL` (0.60 s delay ⇒ `frame_gap_exceeded`) | principal coupling; enrollment-size dependent |
| Clock anomaly | `_expire` (P7.4.5) | non-finite/backwards ⇒ reset; stalled ⇒ frame-time bound | `VERIFIED`; unit-tested `HISTORICAL` | fail-closed, not an authorization path |
| Frame stall / camera interruption | camera read + gap bound | read failure stops the loop; stall ⇒ gap violation | `VERIFIED` | safe direction; indistinguishable from slow recognition (§19) |
| Rejected frame | `_record_liveness_rejection` | terminates the window with the stated reason | `VERIFIED`; tested `HISTORICAL` | one lost/quality-rejected frame costs a whole window |
| Reset | `_apply_liveness_result` | verifier reset on any terminal non-`LIVE`, and on a new window | `VERIFIED` | ties attendance to a single window |
| Single-use `LIVE` | `consume_live` | cleared before `True` | `VERIFIED`; tested | unchanged, not a timing risk |
| Attendance write | after gate | one call per authorised decision | `VERIFIED`; `HISTORICAL` p50 8.10 µs | negligible vs pipeline |

---

## 8. Timing-policy alternatives

### Policy A — strict fixed inter-frame gap

The **current** continuity rule: an absolute `max_frame_gap_s`, violation ⇒
`UNKNOWN`. *Strengths:* trivially auditable, fail-closed, no state, no adaptation,
exactly the direction a security control should fail. *Weaknesses:* an absolute
value cannot be right for both a 640×360 N=1 deployment (≈185 ms period) and a
1280×720 N=100 deployment (≈506 ms period); below the real period it denies
**everyone**; it cannot distinguish "the camera stalled" from "recognition was
slow"; hardware variability becomes a configuration hazard.

### Policy B — bounded count + bounded elapsed time (the implemented shape)

Requires `N` valid observations, a minimum span, a maximum gap **and** a maximum
window (with a rate floor). *Strengths:* bounds both evidence quantity and
duration; a burst cannot inflate `N`; a long window cannot be extended
indefinitely; this is already the code, so no new mechanism is needed.
*Weaknesses:* four interacting numbers; cadence-dependent (a slow device may be
unable to fit `N` observations inside `max_window_s`); the gap and window bounds
are **not** mutually constrained by validation (§9.3); long windows weaken
temporal proximity between the decision and the attendance write.

### Policy C — adaptive timing

Derive expectations at runtime from measured device performance. *Strengths:*
could fit heterogeneous hardware without per-device configuration. *Weaknesses
(disqualifying for this system):* adaptation widens bounds exactly when the host
is slow or loaded — including when it is slow **because** an attacker is
throttling it; an adaptive bound can make a stalled sequence look normal;
it adds unreviewed state to a security component; it cannot be validated
synthetically with confidence; and it makes the calibration target move.
**Not recommended.** A restricted variant (adapt only *downward*, i.e. tighten on
observed jitter) still needs a trusted measurement source and is not worth the
complexity now.

### Policy D — period-relative static bound (supplementary proposal)

Keep static, reviewable numbers but express the gap bound relative to an
**operator-declared nominal frame period** for the deployment (for example
`gap_bound = k · T_declared`, `k ≥ 1`, with `k` reviewed), rather than one
absolute seconds value. *Strengths:* ties the bound to deployment reality; no
runtime adaptation; the declared period is auditable and can be checked against a
measured distribution. *Weaknesses:* adds one declared parameter and one more
number to calibrate; a wrong declaration reproduces Policy A's failure mode.
**Worth owner consideration; not implemented.**

**Comparison.**

| Criterion | A | B | C | D |
|---|---|---|---|---|
| Fail-closed | yes | yes | **risk** | yes |
| Handles hardware variability | no | partly | yes | yes |
| Auditable / reviewable | high | high | low | high |
| Needs measurement | yes | yes | yes (+runtime trust) | yes |
| Can be validated synthetically | yes | yes | **no** | yes |
| New mechanism required | no | no (exists) | yes | small |

---

## 9. Recommended timing policy

**Recommendation: retain Policy B (already implemented) and derive its numbers
from measurement; consider Policy D as the way to express the gap bound. Reject
Policy C.** The recommendation is about *shape and evidence*, not about values.

| # | Element | Recommendation | Status |
|---|---|---|---|
| 1 | Timing source | Keep `observed_at` = monotonic instant at frame read, and the injected monotonic clock for TTL. Both already agree in `run_live`. Do **not** switch to a capture-hardware timestamp (unavailable and unverified in this stack). | `PROPOSED` (current behaviour) |
| 2 | Gap semantics | Gap between **accepted observations**, strictly `>` at the bound (equality accepted). Preserve. | `PROPOSED` (current behaviour) |
| 3 | Maximum accepted gap | `OWNER DECISION REQUIRED — MEASUREMENT REQUIRED`. Guard rail: must exceed the p95 (not p50) frame period of the slowest supported deployment, with margin for scheduling. | **PENDING** |
| 4 | Total window duration | `OWNER DECISION REQUIRED — MEASUREMENT REQUIRED`. Must admit `(N−1)` periods at the p95 period, with margin: `(N−1)·p95(period) ≤ max_window_s`. | **PENDING** |
| 5 | Minimum observation count | `OWNER DECISION REQUIRED`. Hard floor from source: **≥ 3** (§9.4). Measurement must confirm 3 observations are reachable at the p95 period. | **PENDING (floor known)** |
| 6 | TTL behaviour | Keep single-use + short TTL. Anchor: TTL must exceed the worst observe→gate latency (same iteration today, i.e. µs) with margin. `OWNER DECISION REQUIRED — MEASUREMENT REQUIRED` for the number. | **PENDING** |
| 7 | Frame stall behaviour | Deny (`UNKNOWN frame_gap_exceeded`); never extend. Preserve. | `PROPOSED` (current) |
| 8 | Clock anomaly behaviour | Deny: non-finite/backwards ⇒ reset; stalled ⇒ frame-time bound (P7.4.5). Preserve. | `PROPOSED` (current) |
| 9 | Recognition-delay interaction | Accept that recognition cost is inside the gap; **do not** reorder (re-timestamping after recognition would change window semantics and was explicitly excluded as F-05(ii)). Bound recognition instead, and measure it per enrollment scale. | `PROPOSED`; `OD-T05` |
| 10 | Reset conditions | Keep: any terminal non-`LIVE`, any new window. Preserve. | `PROPOSED` (current) |
| 11 | Single-use `LIVE` | Preserve exactly; no timing change may weaken it. | `PROPOSED` |
| 12 | Fail-closed response | Deny with a stable reason code; surface a retry prompt (owner policy, `OD-T06`). Never silent pass. | `PROPOSED`; `OD-T06` |
| 13 | Device variability | Handle by per-device-class *configuration* (static, reviewed), not runtime adaptation. | `PROPOSED` |

### 9.1 Why no numeric value is proposed

Choosing seconds without a measured period distribution would repeat exactly the
error P7.2/P7.3/P7.2a refused to make, and this checkpoint is forbidden to
measure. The rule adopted: **a number is admissible only with (a) a measured
period distribution for the declared device class, (b) a stated percentile
(p95, not p50), and (c) arithmetic showing the constraints of §10 hold for every
candidate set.**

### 9.2 What evidence would justify each value

| Value | Required evidence |
|---|---|
| `max_frame_gap_s` | p95 (and max) read-to-read period per device class, at the deployment's resolution and enrollment size; plus scheduling-jitter tails |
| `max_window_s` | same distribution + `N`; must satisfy `(N−1)·p95 ≤ max_window_s` |
| `min_window_s` | `≤ (N−1)·p05(period)` so a *fast* device still meets it, and small enough that the window is not artificially long |
| `min_observations` | ≥ 3; verified reachable at p95 |
| `min_observation_rate_hz` | `≤ 1/p95(period)`, with margin |
| `min_observation_interval_s` | below the p05 period, so genuine fast frames are not discarded |
| `live_ttl_s` | measured observe→gate delta (µs today) + scheduling margin |
| `terminal_ttl_s` | operational hysteresis only (no measurement dependency) |

### 9.3 The unenforced feasibility relation (`VERIFIED` finding)

Configuration validates `max_frame_gap_s ≤ max_window_s`. But feasibility requires

```
(N − 1) · T_period ≤ max_window_s      and      T_period ≤ max_frame_gap_s
```

so the *permitted* periods lie in `[min_window_s/(N−1), max_frame_gap_s]`. If
`max_frame_gap_s > max_window_s/(N−1)`, the gap bound admits periods that the
window bound rejects, and the operator's two numbers describe contradictory
contracts. Nothing prevents this today. It is a policy/validation gap, recorded as
`F-P746-01` (§19) — not repaired, because this checkpoint may not change code.

### 9.4 The `N ≥ 3` floor (`VERIFIED` finding)

`TemporalVerificationConfig.min_consistent_frames = 3`, and
`_apply_liveness_result` resets the verifier whenever a new window opens or a
terminal non-`LIVE` result arrives. With `min_observations = 2`:

1. frame 1 opens the window (streak 1); frame 2 → `LIVE` (streak 2, not `VERIFIED`);
2. the gate is not reached, so the `LIVE` stays unconsumed;
3. frame 3 terminates it (`UNKNOWN reset`) before the streak can be used.

Attendance is therefore **structurally impossible** for any configuration with
`min_observations < 3`. This is a stronger statement than AUD-14 and must appear
in the calibration protocol as a hard constraint (`F-P746-03`).

---

## 10. Timing feasibility model

### 10.1 Symbolic model (`PROPOSED`, grounded in `VERIFIED` ordering)

| Symbol | Meaning |
|---|---|
| `T_c` | camera capture interval (camera-limited frame availability) |
| `T_d` | detection |
| `T_q` | quality assessment |
| `T_s` | crop + misc per-frame overhead |
| `T_r` | recognition (query embedding + per-candidate work) |
| `T_l` | liveness `observe` |
| `T_a` | verifier + gate + attendance |
| `T_p` | processing period of one full frame = `T_d+T_q+T_s+T_r+T_l+T_a` |
| `T_gap,i` | observed interval between observation `i−1` and `i` |
| `N` | `min_observations` |
| `T_w` | window span actually achieved |
| `T_g` | `max_frame_gap_s` |
| `T_w,min`, `T_w,max` | `min_window_s`, `max_window_s` |
| `T_ttl` | `live_ttl_s` |

Because the timestamp is taken at read and the loop is sequential:

```
T_gap,i ≈ max(T_c , T_p)
```

i.e. the observed gap is the **previous** frame's processing when processing is
slower than the camera, and the camera period when the camera is slower.

```
T_w = Σ_{i=1}^{N−1} T_gap,i  ≈ (N−1) · max(T_c, T_p)
```

### 10.2 Feasibility conditions (necessary, from source)

| # | Condition | Consequence if violated |
|---|---|---|
| C1 | `max(T_c, T_p) ≤ T_g` | every window ⇒ `frame_gap_exceeded` (total denial) |
| C2 | `(N−1)·max(T_c,T_p) ≤ T_w,max` | `window_timeout` before `N` observations |
| C3 | `T_w,min ≤ (N−1)·max(T_c,T_p)` | the decision is never reachable (`min_window_s` unreachable) |
| C4 | `min_observation_interval_s < max(T_c,T_p)` | frames dropped as bursts ⇒ no window |
| C5 | `min_observation_rate_hz ≤ 1/max(T_c,T_p)` | `observation_rate_low` for every window |
| C6 | `N ≥ 3` | attendance structurally impossible (§9.4) |
| C7 | `T_ttl ≥` observe→gate delay | `LIVE` expires before the gate (in-loop today ≈ µs) |
| C8 | `T_g ≤ T_w,max` (validator) **and** `T_w,max/(N−1) ≥` the shortest admissible period | contradictory bounds (§9.3) |

### 10.3 Arithmetic with historical numbers (illustrative of the *method*, not a calibration)

Using P7.1's derived periods (`HISTORICAL`, detection-dominated, no camera):

| Deployment | `T_p` (derived) | `N=3` window | Required `T_g` | Required `T_w,max` |
|---|---|---|---|---|
| 1280×720, N=1 enrolment | ≈0.185 s | ≈0.37 s | > 0.185 s | ≥ 0.37 s |
| 1280×720, N=100 enrolment | ≈0.506 s | ≈1.01 s | > 0.506 s | ≥ 1.01 s |

**This is arithmetic on historical stage sums, not a measurement.** It shows the
*shape* of the problem: one absolute configuration cannot serve both rows without
being loose for the first and tight for the second, and the N=100 row needs a
window of at least ~1 s — which is a materially different user experience
(time-to-`LIVE`) from the N=1 row.

### 10.4 What the model cannot tell us

`T_c`, real `T_d`, real `T_r` at HEAD, real jitter and p95 tails are all
`NOT MEASURED`. Therefore **no feasibility verdict is claimed for any real
deployment**, and no timing target is asserted as met.

### 10.5 How the bounds fail in each direction

- **Too tight a gap bound** ⇒ systematic `UNKNOWN`, attendance unreachable —
  a silent availability failure (P7.4.3 demonstrated exactly this at 0.51 s).
- **Too loose a gap bound** ⇒ observations far apart are accepted as one
  continuous sequence, weakening the temporal-proximity argument that makes a
  window meaningful, and allowing a slow attacker-controlled presentation to be
  treated as continuous.
- **Too long a window** ⇒ the `LIVE` decision is temporally distant from the
  attendance write, and more frames are exposed to the reset rules.
- **Too short a window** ⇒ `N` observations cannot fit on slower devices.

These are the trade-offs the owner must arbitrate; the engineering cannot.

---

## 11. Calibration objectives and metrics

### 11.1 Objectives (deliberately separate — never collapsed into one score)

1. **Genuine acceptance** — a genuine presentation reaching `LIVE` and attendance.
2. **Spoof rejection** — a non-genuine presentation not reaching `LIVE`.
3. **Availability** — how often genuine users are denied (`UNKNOWN`/`SPOOF`).
4. **Timing feasibility** — how often the timing policy itself denies.
5. **Decision stability** — repeatability of decisions for the same input.
6. **Failure-path reliability** — every failure denies, never authorises.

### 11.2 Metrics (`PROPOSED`)

| Metric | Definition | Denominator | Required reporting |
|---|---|---|---|
| **FAR** | non-genuine windows ending `LIVE` | non-genuine windows attempted | count, denominator, 95 % CI |
| **FRR_dec** | genuine windows ending `SPOOF` | genuine windows attempted | count, denominator, 95 % CI |
| **FRR_att** | genuine attempts producing no attendance decision, having otherwise been verifiable | genuine attendance attempts | count, denominator, 95 % CI |
| **UNKNOWN rate** | windows ending `UNKNOWN` | windows attempted | count, denominator, CI, **split by reason code** |
| **SPOOF rejection rate** | non-genuine windows ending `SPOOF` | non-genuine windows attempted | count, denominator, CI |
| **Timing failure rate** | windows denied by gap/window/timeout/rate | windows attempted | count, denominator, split by code |
| **Capture failure rate** | attempts with no usable capture (no face, multi-face, quality) | attempts | count, denominator |
| **Reset/recovery rate** | windows destroyed and successfully restarted | windows destroyed | count, denominator |

**Interpretation caveats (must accompany every table).**

- `FRR_dec` and `FRR_att` are different questions; `UNKNOWN` counting decides the
  denominator (`OD-06`/D2 in P7.2a).
- Reason-code splits now correctly separate `face_policy_rejected` from
  `quality_rejected` (P7.4.5), so M-03 no longer carries the AUD-06 caveat.
- With small samples, a single error moves a rate by tens of percentage points; a
  rate must never be reported without its denominator and interval.
- Class imbalance hides FAR: with 10× more genuine than spoof attempts, a
  "99 % correct" figure can contain a 10 % FAR.
- Timing failures are **not** accuracy failures; mixing them inflates apparent
  spoof resistance.

### 11.3 What is *not* a metric here

No accuracy, FAR, FRR, PAD-effectiveness or real-FPS figure exists in this
repository (`NOT MEASURED`). Nothing in this report may be quoted as one.

---

## 12. Dataset partitioning protocol (`PROPOSED`)

**Four disjoint partitions, no reuse:**

| Partition | Purpose | Never used for |
|---|---|---|
| Development | harness building, exploratory inspection | any reported rate |
| Calibration | candidate parameter selection | validation/holdout reporting |
| Validation | assessing selected configurations | selection |
| Final holdout | one-time final assessment | anything else, ever |

**Leakage controls.**

- **Participant-level split** is the unit of independence: all sessions of a
  participant belong to exactly one partition. Splitting by frame or window
  guarantees optimistic bias.
- **Session-level**: no session may contribute to two partitions.
- **Device-level**: each device appears in calibration; at least one device is
  held out where the device scope allows (`OD-T07`).
- **Environmental leakage**: lighting/background conditions must not be unique to
  one partition; otherwise the model of "generalisation" is really "same room".
- **Repeated-attempt dependence**: attempts by one participant are correlated;
  they must be aggregated per participant before rates are computed.
- **Class imbalance**: report the genuine:non-genuine ratio and never balance by
  discarding genuine attempts silently.
- **Provenance**: every sample must carry participant (pseudonymous), session,
  device, condition and consent-reference metadata, with no biometric payload in
  the metadata itself.

**No data is collected, accessed or proposed as existing here.**

---

## 13. Future testing-condition matrix (`PROPOSED`)

| Dimension | Levels (proposed) | Why it matters to timing/decision |
|---|---|---|
| Lighting | bright indoor, dim indoor, backlit | detection/quality cost and failure rate |
| Distance | near / nominal / far | face size → displacement normalization, landmarks |
| Pose | frontal, ±15°, ±30° | landmark plausibility, track continuity |
| Device | ≥ 2 camera classes, defined resolutions | frame period and jitter |
| Frame rate | slow / nominal / fast classes | the timing policy's central variable |
| Motion | still, normal, exaggerated | `static_ratio_floor` / `max_motion_ratio` |
| Genuine participants | per `OD-T08` | FRR denominators |
| Presentation attacks | **coarse categories only** (e.g. "printed still", "screen replay") | risk evaluation; no operational detail is recorded here by design |

**Consent, safety and ethics are required for every dimension involving people.**
The matrix is a design for a *future authorized* study; nothing is executed.

---

## 14. Statistical methodology (`PROPOSED`)

- **Sample-size justification by precision, not by power alone**: choose `n` so the
  expected 95 % interval half-width on the primary rate is acceptable (e.g.
  ±0.05 absolute), then report what was achieved.
- **Intervals**: Wilson score interval for proportions (better than normal
  approximation near 0/1). For clustered data (participants), use a
  **participant-level bootstrap** or a cluster-robust interval; never treat
  attempts as independent.
- **Partition discipline**: thresholds selected on calibration data only; the
  validation set is evaluated once per candidate set; the holdout is touched once.
- **Repeated measures**: aggregate to participant-level rates first, then
  summarise across participants (mean with interval, or median with distribution).
- **Multiple comparisons / overfitting**: selecting many parameters on one dataset
  inflates apparent performance. Fix a small candidate grid in advance
  (`OD-T10`), predeclare the selection rule, and report the number of candidate
  sets tried.
- **Predeclared acceptance criteria**: error-rate targets and the `UNKNOWN`
  policy must be fixed *before* data collection (`OD-T10`), or the study becomes
  a search for a favourable number.
- **Zero-error caution**: observing 0 failures in `n` attempts does not prove a
  zero rate; the interval's upper bound is what the evidence supports.
- **Independent review**: the person who selects thresholds must not be the person
  who certifies the result (`OD-T11`).

**ILLUSTRATIVE — NOT PROJECT EVIDENCE.** With 0 errors in 40 independent
participant-level attempts, the one-sided 95 % upper bound is ≈7 % (rule of three:
≈3/n). With 200 attempts it is ≈1.5 %. These figures illustrate only that small
studies cannot support tight claims; they are **not** project data and must not be
quoted as such.

---

## 15. Privacy / consent / governance readiness

| Prerequisite | Status | Evidence |
|---|---|---|
| Participant informed consent | **NOT MET** | no consent text exists |
| Purpose limitation | **NOT MET** | no approved purpose statement |
| Data minimisation | **NOT MET** | design principle only (P7.2a proposes zero image retention); unapproved |
| Data access control | **NOT MET** | no dataset exists, so no access model exists |
| Secure storage | **NOT MET** | no approved store; `data/attendance` absent |
| Retention and deletion policy | **NOT MET** | proposed zero-retention, unapproved |
| De-identification where appropriate | **NOT MET** | not designed |
| Biometric-data sensitivity handling | **PARTIALLY MET** | the *component* holds no biometric payload and logs none (P7.4.5 asserts this for `src.liveness`); the *study* handling is undesigned |
| Research/ethical approval | **NOT MET** | none sought |
| Incident handling | **NOT MET** | no study-specific process |
| Dataset documentation | **NOT MET** | no dataset |
| Access logging | **NOT MET** | not designed for a study |
| No personal data in diagnostic logs | **PARTIALLY MET** | liveness log privacy asserted; the orchestrator prints employee IDs on `VERIFIED`/withheld lines (pre-existing) |
| Development/holdout separation | **PARTIALLY MET** | specified here (§12); not approved |
| Responsible test oversight | **NOT MET** | no named overseer |
| Owner approval | **NOT MET** | `OD-T12` |
| Independent review | **NOT MET** | `OD-T11` |

**Counts:** MET **0** · PARTIALLY MET **3** · NOT MET **14** · NOT ASSESSED **0**.
No governance item is marked met without evidence.

---

## 16. Calibration readiness gate

### Technical readiness

| Item | Status | Basis |
|---|---|---|
| Current source baseline verified | **MET** | §3 (`EXECUTED`/`VERIFIED`) |
| P7.4.5 remediation verified | **MET** | §3.1 |
| Liveness contract stable | **MET** | statuses, single use, fail-closed verified |
| Timing semantics defined | **MET** | §5, §10 (defined, not valued) |
| Frame-gap policy justified | **NOT MET** | `OD-03`/`OD-T02`; no measured period |
| Observation-window policy justified | **NOT MET** | `OD-T03`; no measured period |
| Recognition-delay interaction understood | **MET (qualitatively)** | ordering verified; 0.60 s case HISTORICAL; magnitude `NOT MEASURED` |
| TTL/reset/single-use verified | **MET** | P7.4.2 + P7.4.5 tests |
| Failure-path policy understood | **MET** | P7.4.3 (18/20, zero unauthorised) |
| Required tests specified | **MET** | §10 of the protocol below |

### Measurement readiness

| Item | Status |
|---|---|
| Camera/device scope defined | **NOT MET** (`OD-T07`) |
| Capture conditions defined | **NOT MET** (matrix proposed only) |
| Frame-cadence measurement methodology approved | **NOT MET** (method outlined §17, unapproved) |
| Real pipeline latency methodology approved | **NOT MET** |
| Participants/sample size justified | **NOT MET** (`OD-T08`) |
| Data partitioning finalized | **NOT MET** (proposed §12) |
| Metrics and intervals specified | **PARTIALLY MET** (defined here; targets not approved) |
| Acceptance criteria predeclared | **NOT MET** (`OD-T10`) |
| Holdout protocol approved | **NOT MET** |
| Independent review planned | **NOT MET** (`OD-T11`) |

### Governance readiness

All eight governance items **NOT MET** (§15), except the partially-met log-privacy
control.

### Gate verdict

**Calibration readiness: `NOT MET`.** Two MEDIUM technical blockers (`OD-03`
timing, `OD-T07` device scope) and the entire governance layer are open. This is
the expected state: the checkpoint's job was to *prepare* the protocol, not to
declare readiness.

---

## 17. Owner decision register

**No decision is made here.** Existing IDs are preserved; new IDs are added for
timing specifics.

| ID | Question | Options | Recommendation | Evidence required | Owner status |
|---|---|---|---|---|---|
| **OD-03** | Timing policy (carried from P7.4.4) | A strict gap / B bounded count+elapsed / C adaptive / D period-relative | **B, expressed via D**; reject C | measured period distribution per device class | **PENDING** |
| **OD-T01** | Timing source | monotonic at read / capture timestamp / combination | **monotonic at read** (current); capture timestamps unavailable and unverified | confirmation that the chosen camera API exposes no trustworthy capture time | **PENDING** |
| **OD-T02** | Maximum frame gap | numeric / measurement-dependent | measurement-dependent: `> p95(period)` with margin | p95 + max period per device class | **PENDING** |
| **OD-T03** | Total liveness window | numeric / measurement-dependent | `≥ (N−1)·p95(period)`, with a user-experience ceiling | same distribution + time-to-`LIVE` tolerance | **PENDING** |
| **OD-T04** | Observation count | 3 (floor) / more | **3** unless measurement shows 3 is unreachable at p95 | reachability measurement; §9.4 floor is mandatory | **PENDING** |
| **OD-T05** | Recognition timing coupling | keep current order / redesign | **keep** (redesign changes window semantics; excluded as F-05(ii)) | none to decide; measurement to bound | **PENDING** |
| **OD-T06** | Slow-device behaviour | UNKNOWN only / retry prompt / retry + operator checkout | **retry prompt with `operator_checkout` recourse** (never silent) | product decision; no measurement | **PENDING** |
| **OD-T07** | Calibration device scope | single device / defined classes | **two defined classes** (≥1 held out if feasible) | inventory of available cameras | **PENDING** |
| **OD-T08** | Participant & dataset scope | synthetic-only / small consented pilot / larger study | consented pilot after governance; synthetic cannot yield FAR/FRR | ethics + sample-size justification | **PENDING** |
| **OD-T09** | Privacy / retention | zero image retention / authorized retention | **zero image retention**, metrics only | governance approval | **PENDING** |
| **OD-T10** | Statistical acceptance criteria | targets / no targets | predeclared targets + `UNKNOWN` policy + candidate-grid size | owner risk appetite | **PENDING** |
| **OD-T11** | Independent reviewer | self / independent | **independent** | named reviewer | **PENDING** |
| **OD-T12** | Calibration authorization | approve / defer / reject | **defer** until `OD-03`, `OD-T07`, governance | all of the above | **PENDING** |

Related decisions that remain open and gate this work but are **not** renumbered:
`OD-04` (attendance-failure semantics, F-08), `OD-06` (study scope/governance),
`OD-07` (real-world testing), `OD-08` (enablement architecture, F-06), `OD-09`
(Phase 6 F3), `OD-10` (accept remaining LOW/INFO), `OD-12` (track evidence).

---

## 18. Dependency map

```text
P7.4.5 remediation verification                    ✅ MET (this checkpoint, §3.1)
          │
          ▼
Timing semantics review                            ✅ MET (§5)
          │
          ├──────────────► OD-T05 (order: keep)    ◻ owner, low risk
          ▼
Measured frame-period distribution (per device)     ◻ NOT MEASURED — requires authorized run
          │
          ▼
Timing policy decision OD-03 / OD-T01…T04 / T06     ◻ OWNER
          │
          ├──────────────► OD-T07 device scope      ◻ OWNER + inventory
          ▼
Measurement methodology approval                    ◻ OWNER
          │
          ▼
Privacy / consent / governance readiness            ◻ NOT MET (all)
          │
          ▼
Calibration protocol approval (OD-T08…T11)          ◻ OWNER
          │
          ▼
Calibration authorization (OD-T12)                  ◻ OWNER
          │
          ▼
Controlled calibration                              ✗ NOT AUTHORIZED
          │
          ▼
Independent validation                              ✗ NOT AUTHORIZED
```

**What can be approved now (no measurement required):** the protocol's structure
(§11–§14), the metrics and their denominators, the partitioning rules, the
decision register, and `OD-T05` (keep ordering).

**What requires measurement:** `OD-T02`, `OD-T03`, `OD-T04` (reachability), TTL
anchoring, and any feasibility verdict for a real deployment.

**What requires governance:** `OD-T09`, consent, ethics, retention, access roles.

**What remains blocked:** calibration execution, real-world testing, enablement,
optimization.

**Not authorized:** anything below "Calibration authorization" in the map.

---

## 19. Open findings and blockers

| ID | Severity | Finding | Evidence | Effect | Status |
|---|---|---|---|---|---|
| **F-P746-01** | **MEDIUM** | The gap bound and window bound are not mutually constrained: validation enforces `T_g ≤ T_w,max` but not that permitted periods fit `(N−1)` into the window, so an admissible configuration can describe contradictory contracts | `VERIFIED` (`config.py` validators; §9.3) | a configuration that looks valid can never decide; misleading operator contract | OPEN — not repaired (no code changes authorized) |
| **F-P746-02** | **MEDIUM** | Real frame period is enrollment-size dependent (recognition 42.6 → 363.6 ms at N=1 → N=100, per-candidate file I/O) while the gap bound is a single absolute value | `HISTORICAL` P7.1 | a bound tuned at small enrollment silently denies at scale | OPEN — needs measurement per enrollment scale |
| **F-P746-03** | **MEDIUM** | `min_observations < 3` makes attendance structurally impossible (verifier needs 3 frames in one window; streak resets on a new window) | `VERIFIED` (`temporal_verification.py`, `_apply_liveness_result`, §9.4) | a plausible configuration can disable attendance with no error | OPEN — must be a protocol constraint; optional later enforcement |
| **F-P746-04** | LOW | Slow recognition and a camera stall both surface as `frame_gap_exceeded`, because the observed gap includes previous-frame processing | `VERIFIED` ordering; `HISTORICAL` 0.60 s case | diagnostic ambiguity during calibration; operators cannot tell which cause applies | OPEN — a distinct reason code would help, not authorized |
| **F-P746-05** | LOW | Camera capture interval `T_c` is unmeasured; if the camera is slower than processing, the gap is capture-bound and the bound must exceed the camera period | `NOT MEASURED` | a bound set from processing alone may still fail | OPEN — measurement |
| **F-P746-06** | INFO | `live_ttl_s` has no measurement anchor; same-iteration consumption makes it nearly moot in-loop, but it is the only guard against a stale consume in any other composition | `VERIFIED`; `HISTORICAL` P7.4.3 (FP-13 unreachable) | low, but the value must still be justified | OPEN |
| **F-P746-07** | INFO | P7.1's "per frame" numbers are arithmetic sums of stage measurements, and P7.4.3's are doubles-based loop timings; neither is real pipeline latency | `HISTORICAL` | risk of misquoting; mitigated by §6 | RECORDED |
| **F-P746-08** | INFO | The calibration protocol is a design; no dataset, consent text or governance artefact exists | `NOT ASSESSED` (none exist) | cannot start a study | OPEN |

**Blocking summary.** Calibration is blocked by: no measured frame period
(`F-P746-02`, `F-P746-05`), undecided timing numbers (`OD-03`/`OD-T02…T04`),
undecided device scope (`OD-T07`), and the entire governance layer. `F-P746-01`
and `F-P746-03` do not block design approval but must be resolved or explicitly
constrained before any candidate configuration is accepted.

---

## 20. Deviations and limitations

**Deviations:** none. No source, test, configuration, threshold, dependency,
Docker or Git state was changed; the only file written is this report. No
measurement, benchmark or calibration was run.

**Limitations of this analysis.**

1. **No measurement was performed or permitted**, so every numeric statement is
   either `HISTORICAL` or arithmetic on historical values. No real deployment
   feasibility is claimed.
2. The feasibility model assumes a **sequential** loop, which is what the source
   shows; a future concurrent implementation would invalidate `T_gap ≈ max(T_c,T_p)`.
3. `T_c` (camera) is unmeasured; the model treats it as a lower bound on the gap.
4. Detection cost is resolution-dependent (P7.1: 141.6 ms at 1280×720 vs 35–42 ms
   at 640×360) and no resolution decision exists for a liveness deployment.
5. The statistical guidance is standard methodology; it is not tailored to a
   sample size this project can currently obtain.
6. The testing matrix is a design; no ethical review, consent instrument or
   retention policy exists.
7. `F-P746-01`/`F-P746-03` were found by reading the source; they were **not**
   exercised experimentally in this checkpoint.

---

## 21. Git / source integrity evidence

`EXECUTED`, read-only.

| Item | Value |
|---|---|
| Branch | `main` |
| HEAD | `161d869adaae90b30020cf42de218b287fb87f02` — unchanged |
| Staged | none |
| Working tree | exactly the P7.4.5 state: 8 modified files (530+/52−), 6 untracked docs + `tests/test_liveness_logging_privacy.py` |
| Files written by P7.4.6 | `docs/PHASE7_4_6_TIMING_POLICY_CALIBRATION_PROTOCOL_APPROVAL.md` **only** |
| Git writes | **none** — no stage, commit, push, pull, fetch, switch, reset, stash, clean, rebase, amend, branch creation |
| Source digests recorded | `src/liveness.py 896983b0…`, `src/integration_demo.py 35d743b4…`, `src/config.py 3d9b0d36…`, `src/temporal_verification.py 17ca1c60…` (all unchanged by this checkpoint) |
| Camera / data | no camera opened; no biometric, employee or attendance data accessed; `data/attendance` absent |

---

## 22. Final disposition and next-step recommendation

**Disposition: `COMPLETE WITH FINDINGS`.**

The timing architecture is fully reconstructed and internally consistent; the
policy alternatives are compared; a recommendation (Policy B, expressed via a
period-relative bound) is made with **no invented numbers**; the calibration
protocol, metrics, partitioning, statistics and governance gate are prepared; and
the owner decision register is complete. Findings remain, and two of them
(`F-P746-01`, `F-P746-03`) are new source-verified constraints that any candidate
configuration must respect.

**Calibration readiness: `NOT MET`.** This report does not authorize calibration,
real-world testing, optimization, enablement or deployment.

**Recommended next step (proposal only).** The cheapest unblocking action is a
**measurement checkpoint** — not calibration — that, on named hardware and
enrollment scales, measures only:

1. read-to-read frame period distribution (p05/p50/p95/max) with real detection
   and recognition at the deployment's resolution;
2. the recognition cost curve versus enrollment size;
3. camera capture interval `T_c`.

Those three produce the numbers that `OD-T02`/`OD-T03`/`OD-T04` need. With them,
the owner can fix the timing policy, after which governance remains the only
remaining gate before calibration. Doing governance work in parallel is
reasonable and requires no measurement.

**Suggested checkpoint name:** `P7.4.7 — Frame-Period & Recognition-Cost
Measurement` (owner-authorized; no calibration, no camera data retention beyond
timing metadata).

---

**End of report — P7.4.6 `COMPLETE WITH FINDINGS`. Calibration NOT authorized.**
