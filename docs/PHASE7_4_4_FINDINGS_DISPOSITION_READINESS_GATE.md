# Phase 7.4.4 — Findings Disposition & Readiness Gate

**Checkpoint:** P7.4.4 — Findings Disposition & Readiness Gate
**Checkpoint type:** Read-only assessment and decision planning. **No remediation executed.**
**Date:** 2026-11-29
**Branch / HEAD:** `main` / `161d869adaae90b30020cf42de218b287fb87f02` (unchanged; no Git write of any kind)
**Status:** **COMPLETE WITH FINDINGS**

**Label system used throughout:** `EXECUTED` (a read-only command run in this
checkpoint), `SOURCE-VERIFIED` (read directly from current source),
`REPORT-VERIFIED` (read directly from a Phase 7 report in this repository),
`HISTORICAL` (recorded in an earlier checkpoint and not re-established here),
`PROPOSED` (a recommendation, not performed), `OWNER DECISION REQUIRED`,
`NOT ASSESSED`, `NOT AUTHORIZED`.

---

## 1. Executive summary

Phase 7 has accumulated findings across five checkpoints (P7.3 source audit,
P7.3-R1 remediation, P7.4.1 validation plan, P7.2a calibration design, P7.4.2
synthetic contract validation, P7.4.3 in-loop performance and failure paths).
This checkpoint consolidated them into one traceable register, re-verified the
still-open items against the **current source**, and assessed readiness
independently across five gates.

**What is established.** The security-critical properties of the liveness
component are enforced in code and are unaffected by anything open today: the
attendance gate is a three-term conjunction whose default is closed
(`SOURCE-VERIFIED`, `src/integration_demo.py:1454-1479`); `LIVE` is single-use
and cleared before `consume_live()` returns `True` (`SOURCE-VERIFIED`,
`src/liveness.py:755-779`); every exception and rejection path terminates
non-`LIVE`; and the component remains **disabled by default** with **no
threshold value anywhere in the repository** (`SOURCE-VERIFIED`:
`run_live(..., liveness_config=None)`, `src/integration_demo.py:804-812`;
construction only at `1048-1053`).

**What remains open.** 24 open items: **0 CRITICAL, 0 HIGH, 2 MEDIUM, 10 LOW,
12 INFO**. Six audit findings are closed by P7.3-R1 and were re-confirmed closed
by inspection of the current source and tests. No open item is an authorization
bypass. The two MEDIUM items are **scope and coupling** findings, not defects
that can create an attendance event:

1. **F-05** — timing/frame-gap coupling (`AUD-14` / `F-P741-08` / `P743-01`):
   a deployment slower than its gap bound denies **every** window. Fail-closed
   denial is the safe direction, but it is also a silent-availability risk that
   must be an explicit calibration constraint and, later, a policy decision.
2. **F-06** — no product enablement path (`F-P741-03`): liveness cannot be
   turned on outside tests, so Gate 3 (calibration) has no operator surface and
   Gate 5 (production) is structurally unreachable.

**Readiness verdicts.**

| Gate | Verdict |
|---|---|
| 1 — Synthetic software contract | **PASS WITH FINDINGS** |
| 2 — Remediation readiness | **READY TO PROCEED** (authorization not implied) |
| 3 — Calibration readiness | **NOT MET** |
| 4 — Controlled real-world validation | **NOT MET** |
| 5 — Production readiness | **NOT MET** |

**Bottom line.** The software is ready for a **small, ordered remediation
checkpoint**, not for calibration, human testing, optimization, enablement or
deployment. Synthetic validation is not production readiness, and no Phase 7
document supplies an accuracy, FAR/FRR, PAD-effectiveness or real-FPS figure —
none exists (`REPORT-VERIFIED`, and `NOT MEASURED` in P7.4.1 §13).

**Owner decisions required:** 12 (`OD-01` … `OD-12`, §12). **None is decided
here.** The single most important one is `OD-03` (timing policy), because it
constrains which threshold sets are even admissible.

---

## 2. Authorization

### 2.1 Authorized and used

- Read-only repository inspection (`EXECUTED`: `git rev-parse`, `git status`,
  `git log`, `ls`, `md5sum`, `grep -c`, `sed -n`).
- Read-only source, test and documentation inspection (`SOURCE-VERIFIED`,
  `REPORT-VERIFIED`).
- Finding consolidation, duplicate identification, severity assessment,
  dependency and blocking analysis, readiness assessment.
- Proposed remediation and validation plans (marked `PROPOSED`).
- Creation of this report at the authorized path.

### 2.2 Explicitly not authorized and not performed

No source, configuration, threshold, test, fixture, dependency, Docker,
migration or data change. **No test or experiment was executed** (no `pytest`, no
harness, no probe). No camera, video, photograph, biometric sample, employee
record, embedding or attendance/audit journal was opened, produced or modified.
No database access. No calibration, parameter sweep, timing measurement or
optimization. No deployment or enablement. No Git index/history operation of any
kind — no stage, commit, push, pull, fetch, switch, reset, stash, clean, rebase,
amend or branch creation. No implementation branch was created. No remediation
was executed. `NOT AUTHORIZED` for every one of the above in this checkpoint.

---

## 3. Preflight baseline

| Item | Value | Label |
|---|---|---|
| Repository root | `C:\Users\olibe\Desktop\AI-Powered-Visual-Attendance-System` | `EXECUTED` |
| Branch | `main` | `EXECUTED` |
| HEAD | `161d869adaae90b30020cf42de218b287fb87f02` (`Add  CV pipeline baseline benchmark tool and results`) | `EXECUTED` |
| Staged | none | `EXECUTED` |
| Modified (tracked) | `DEVELOPMENT_STATUS.md`, `PROJECT_PLAN.md` | `EXECUTED` |
| Untracked | `docs/PHASE7_2A_THRESHOLD_CALIBRATION_DESIGN.md`, `docs/PHASE7_4_1_LIVENESS_VALIDATION_PLAN.md`, `docs/PHASE7_4_2_SYNTHETIC_CONTRACT_VALIDATION_REPORT.md`, `docs/PHASE7_4_3_IN_LOOP_PERFORMANCE_FAILURE_PATH_REPORT.md` | `EXECUTED` |
| Report path | `docs/PHASE7_4_4_FINDINGS_DISPOSITION_READINESS_GATE.md` — **absent before this checkpoint** (no collision) | `EXECUTED` |

### 3.1 Source baseline digests (`EXECUTED`, MD5)

| File | Digest | vs accepted baseline |
|---|---|---|
| `src/liveness.py` | `040131db75693022abf03a1d46fd7f78` | identical |
| `src/config.py` | `3d9b0d36a8ef0e1e70550cc3e45b2da3` | identical |
| `src/integration_demo.py` | `622c4401ad652b5e5bb26f1b72d8743a` | identical (post-R1 value) |
| `tests/test_liveness.py` | `f20a078b83eef21d64a4e6abdb9e5d2b` | as recorded after R1's +16 tests |
| `tests/test_liveness_integration.py` | `bc4cd197a70ca1b20af607f8ef28aa67` | identical |
| `tests/test_liveness_live_wiring.py` | `fdcaabc6c2b0f271e060ac9234670ab0` | as recorded after R1 |
| `tests/test_temporal_verification.py` | `7bf41adf59cbdc34dbdf79a3a41d06e9` | unchanged |

### 3.2 Baseline verdict

The workspace matches the accepted P7.4.3 baseline exactly. The two tracked
modifications are the ones P7.4.1 left in place; the four untracked documents are
the Phase 7 deliverables this checkpoint reviews. **No baseline mismatch, no
unexpected drift, no stop condition triggered** (§13 of the brief). The only new
state produced by this checkpoint is this report.

---

## 4. Source / report inventory

### 4.1 Phase 7 reports present and reviewed (`REPORT-VERIFIED`)

| Document | Reviewed for | Note |
|---|---|---|
| `docs/PHASE7_1_CV_BASELINE_REPORT.md` | measured pipeline period (~185–506 ms/frame) used by the timing coupling finding | present |
| `docs/PHASE7_2_LIVENESS_ARCHITECTURE.md` | contract, state machine, threat model, five recorded deviations | present |
| `docs/PHASE7_3_LIVENESS_IMPLEMENTATION_REPORT.md` | implementation surface, findings, limitations | present |
| `docs/PHASE7_3_SOURCE_AUDIT_REPORT.md` | the AUD-01…AUD-16 register (primary evidence source) | present, read in full |
| `docs/PHASE7_3_R1_AUDIT_REMEDIATION_REPORT.md` | which findings R1 closed, and how | present, read in full |
| `docs/PHASE7_4_1_LIVENESS_VALIDATION_PLAN.md` | F-P741-01…F-P741-10, four acceptance levels, owner decisions D1–D12 | present |
| `docs/PHASE7_2A_THRESHOLD_CALIBRATION_DESIGN.md` | parameter inventory, couplings, readiness gate, D1–D13 (all PENDING) | present |
| `docs/PHASE7_4_2_SYNTHETIC_CONTRACT_VALIDATION_REPORT.md` | contract matrix A–I, AUD-06/AUD-08 re-confirmation, P742-01…05 | present |
| `docs/PHASE7_4_3_IN_LOOP_PERFORMANCE_FAILURE_PATH_REPORT.md` | in-loop perf, 18/20 failure scenarios, P743-01…05 | present |
| `docs/PHASE6_DOCKER_DEPLOYMENT.md` | Phase 6 F3 documented failure (~line 799), F4 attendance lifecycle untested | present |
| `docs/PHASE7_ADVANCED_LIVENESS_OPTIMIZATION_PLAN.md` | optimization status (unauthorized) | present |

**No required report is missing.** Note the naming: the brief's
"`PHASE7_1_CV_BASELINE_REPORT.md` or its actual equivalent", "P7.3 implementation
report", "P7.3 source audit", "P7.3-R1 audit remediation report" all resolve to
the filenames above; no substitution was needed.

### 4.2 Source inspected to re-verify findings (`SOURCE-VERIFIED`)

- `src/liveness.py` — `consume_live()` (755-779), `_expire()` (1062-1082),
  `_reset_internal()` (1083-1093), the seven log statements (698, 771, 791, 898,
  977, 986, 1038).
- `src/integration_demo.py` — `run_live()` signature and liveness composition
  (804-812, 1048-1053), face-count rejection path (1078-1086), quality rejection
  path (1089-1108), recognition → observe → verifier ordering (1120-1180),
  presenter/attendance write (1179-1205), `_record_liveness_rejection()`
  (1422-1452), `_liveness_allows_attendance()` (1454-1479).
- `src/config.py` — `TemporalVerificationConfig.min_consistent_frames = 3` (378).
- `tools/run_integration_demo.py` — `run_live(...)` call without
  `liveness_config` (283-287).
- `backend/` — **zero** files reference `liveness` (`EXECUTED`:
  `grep -rl liveness backend/ | wc -l` → `0`).
- `README.md:9-14`, `DEVELOPMENT_STATUS.md:18,245-261`.

### 4.3 Test inventory (`EXECUTED` counts, `HISTORICAL` results)

| Module | Test functions | Collected cases | Evidence of last recorded run |
|---|---|---|---|
| `tests/test_liveness.py` | 74 | 74 | P7.4.2/P7.4.3: pass |
| `tests/test_liveness_integration.py` | 25 | 25 | pass |
| `tests/test_liveness_live_wiring.py` | 10 | 10 | pass |
| `tests/test_temporal_verification.py` | 41 | 51 (parametrised) | pass |

74 + 25 + 10 + 51 = **160**, matching P7.4.3's recorded "liveness + temporal:
160 passed, exit 0" (`HISTORICAL`). **No test was run in this checkpoint.**

---

## 5. Findings register

Consolidated register. Original IDs are preserved; `F-nn` is a display key for
this report only. **No two distinct risks were merged** (see §7).

### 5.1 Open findings

| F-ID | Original ID(s) | Title | Severity | Status | Evidence source | Technical impact | User impact | Scope | Blocking level | Owner decision |
|---|---|---|---|---|---|---|---|---|---|---|
| F-01 | AUD-06, F-P741-04, P742-02 | Face-count-policy rejection labelled `quality_rejected` | LOW | OPEN | `src/integration_demo.py:1078-1086, 1422-1452` (`SOURCE-VERIFIED`); audit §17; P7.4.2 §13.3 | Reason code derived from `face_count`, not from the rejecting path | None directly; misleads diagnosis and any per-reason metric | Runtime / calibration metrics | Blocks per-reason-code reporting only; unreachable under the default single-face policy | Yes (`OD-01`) |
| F-02 | AUD-08, F-P741-05, P742-01, P742-03 | TTL expiry uses `>`: a stalled/backwards clock never expires an unconsumed `LIVE` | LOW | OPEN | `src/liveness.py:1062-1082` (`SOURCE-VERIFIED`); P7.4.2 §13.2 runtime probe (`REPORT-VERIFIED`) | Under a non-monotone injected clock a `LIVE` stays consumable | None in production (`time.monotonic`); affects harness/TTL claims | Unit / TTL semantics | Blocks TTL claims under a non-monotone clock only | Yes (`OD-02`) |
| F-03 | AUD-09, F-P741-06 (part) | `track_id` is per-instance and compared as an integer | LOW | OPEN | audit §17; gate at `src/integration_demo.py:1454-1479` (`SOURCE-VERIFIED`) | A result from service A can satisfy the track check for service B (B still consumes its own `LIVE`) | None — one instance exists in `run_live` | Unit / defence-in-depth | None today; becomes relevant only with a second instance | Yes (`OD-10`) |
| F-04 | AUD-10, F-P741-06 (part) | Identity-consistency rule is inert when `recognition_status is None` | LOW | OPEN | audit §17 | Guaranteed identity binding rests on a caller contract | None — pipeline always supplies the status | Unit / contract | None (documented contract) | Yes (`OD-10`) |
| F-05 | AUD-14, F-P741-08, P743-01 | Timing / frame-gap coupling: 3 matched frames must fit one window, and a gap bound below the real period invalidates every window | **MEDIUM** | OPEN | `src/config.py:378`; `src/integration_demo.py:1131-1145, 1454-1479` (`SOURCE-VERIFIED`); P7.1 period 185–506 ms; P7.4.3 §coupling (`REPORT-VERIFIED`) | A configuration slower than its own gap bound yields `UNKNOWN (frame_gap_exceeded)` for **every** window; the 0.51 s interval case did exactly that | Total, silent attendance denial — safe direction, bad outcome | Runtime / calibration / production | **Blocks any threshold selection and calibration execution** | Yes (`OD-03`) |
| F-06 | F-P741-03 | No enablement path outside tests | **MEDIUM** | OPEN | `src/integration_demo.py:804-812, 1048-1053`; `tools/run_integration_demo.py:283-287`; `backend/` zero references (`SOURCE-VERIFIED`) | Liveness cannot be enabled by an operator; Gate 3 has no product surface | No user-facing capability; no calibration harness entry point | Product / production | Blocks Gate 3 as-written and Gate 5 entirely | Yes (`OD-07`, `OD-08`) |
| F-07 | F-P741-09 | Privacy logging claim not asserted by a test | LOW | OPEN | audit §12; `src/liveness.py` seven log sites (`SOURCE-VERIFIED`); P7.4.2 §21 (`REPORT-VERIFIED`) | A future log line could interpolate geometry/identity undetected | Potential disclosure only if a future change adds one | Unit / privacy | Does not block calibration; blocks the privacy *assertion* | Yes (`OD-05`) |
| F-08 | P743-02 | `LIVE` is consumed before the attendance write is attempted | LOW | OPEN | `src/integration_demo.py:1176-1196` (`SOURCE-VERIFIED`: gate consumes, then `attendance.update`) | On attendance-engine failure the authorization is already burned | User must repeat the window after a transient persistence failure | Runtime / usability | Does not block calibration; needs a design decision before any recovery feature | Yes (`OD-04`) |
| F-09 | F-P741-02 | `README.md:9-14` stale (P7.3 "awaiting review", no R1, "P7.4 not started") | LOW | OPEN | `README.md:9-14` (`SOURCE-VERIFIED`) | Misstates project state to a reader | Documentation only | Documentation | None | No (routine, but a doc edit is outside this checkpoint) |
| F-10 | AUD-11 | Opening observation is not identity-checked | INFO | ACCEPTED (recommended) | audit §17 | One unmatched opening frame may contribute one observation; identity cannot change later | None (attendance still needs a `VERIFIED` streak) | Unit | None | Optional (`OD-10`) |
| F-11 | AUD-12 | `LivenessObservation.__repr__` / `LivenessInputError` can embed geometry | INFO | ACCEPTED (recommended) | audit §12; `src/liveness.py:290-390` | Coordinates could appear if an observation is logged | None today (never logged) | Unit / privacy | None | No |
| F-12 | AUD-13 | Window evidence retained in memory until reset/expiry | INFO | ACCEPTED | audit §17; bounded by `max_observations` | Bounded in-memory geometry only; never serialised | None | Unit / privacy | None | No |
| F-13 | AUD-16 | `observe()` re-raises `LivenessInputError`, aborting the session | INFO | ACCEPTED | `src/liveness.py:693-706` | Fail-closed abort, no attendance call | Session ends on an input-contract breach (unreachable with the real detector) | Runtime | None | No |
| F-14 | AUD-15 | P7.3 harness includes `reset()` in the timed region; p95 over 20 batches | INFO | SUPERSEDED | audit §15; P7.4.3 used a different, disclosed harness | Historical measurement caveat only | None | Evidence quality | None | No |
| F-15 | F-P741-07 | Older documents say "83 liveness tests"; current count is 109 | INFO | OPEN (doc-only) | P7.3 documents vs `EXECUTED` counts above | Reader may under-count evidence | None | Documentation | None | No |
| F-16 | F-P741-10 | No liveness threshold value exists anywhere (correct by design) | INFO | ACCEPTED | `src/config.py` (`LivenessConfig` has no defaults) | No shipped configuration can be described as calibrated | None | Config | None — and it is the reason no rate is quotable | No |
| F-17 | P743-03 | In-loop `LIVE` expiry (FP-13) and double consumption (FP-14) are unreachable without behaviour change | INFO | OPEN (coverage gap) | P7.4.3 §findings (`REPORT-VERIFIED`) | In-loop coverage gap; both covered by P7.4.2 unit evidence | None | Validation coverage | None | No |
| F-18 | P743-04 | Measured loop cost excludes real detection/embedding/recognition cost | INFO | OPEN (limitation) | P7.4.3 perf method (`REPORT-VERIFIED`) | Figures must not be read as pipeline latency | None | Evidence interpretation | None | No |
| F-19 | P743-05 | A large geometric jump reports `excessive_motion` rather than `track_broken` | INFO | ACCEPTED | P7.4.3 (`REPORT-VERIFIED`); both are `UNKNOWN` | None at the gate | None | Unit | None | No |
| F-20 | P742-04 | Full suite cannot run under the system interpreter (`argon2` missing); `.venv` required | INFO | OPEN (environmental) | P7.4.2 §findings (`REPORT-VERIFIED`) | A naive `pytest` invocation yields spurious collection errors | None | Reproducibility | None | No |
| F-21 | P742-05, Phase 6 F3 | One pre-existing full-suite failure (CLI wrong-target pre-connect) | LOW | OPEN — independent of Phase 7 | `docs/PHASE6_DOCKER_DEPLOYMENT.md:799-805` (`REPORT-VERIFIED`) | Suite is not fully green; the guard still fails closed with the expected exit code | None for Phase 7 | Regression / release | **Does not block calibration; blocks a "full regression passes" claim** | Yes (`OD-09`) |
| F-22 | NEW (P7.4.4-PRE-01) | Checkpoint numbering conflict: P7.4.1 §15 and `DEVELOPMENT_STATUS.md:260-261` assign **P7.4.4** to the constrained real-world pilot; this checkpoint is P7.4.4 Findings Disposition | LOW | OPEN (documentation) | `DEVELOPMENT_STATUS.md:260-261`; P7.4.1 §15 (`SOURCE-VERIFIED`, `REPORT-VERIFIED`) | A future reader may believe the pilot has been replaced, or that this gate was the pilot | None | Documentation / governance | None, if recorded here | Yes (`OD-11`) |
| F-23 | NEW (P7.4.4-PRE-02) | Status documents still say "P7.4 validation not started" while P7.4.2 and P7.4.3 are complete | LOW | OPEN (documentation) | `README.md:9-14`, `DEVELOPMENT_STATUS.md:18,245-261` (`SOURCE-VERIFIED`) | Overstates remaining work; hides completed evidence | None | Documentation | None | No |
| F-24 | NEW (P7.4.4-PRE-03) | The P7.4.2/P7.4.3/P7.2a reports are **untracked**, so the evidence is not in version control | INFO | OPEN | `git status --porcelain` (`EXECUTED`) | Evidence can be lost or diverge from the tree it describes | None | Governance / reproducibility | None | Yes (`OD-12`) |

**Open counts by severity.** CRITICAL **0**; HIGH **0**; MEDIUM **2** — F-05,
F-06; LOW **10** — F-01, F-02, F-03, F-04, F-07, F-08, F-09, F-21, F-22, F-23;
INFO **12** — F-10, F-11, F-12, F-13, F-14, F-15, F-16, F-17, F-18, F-19, F-20,
F-24. **Total open: 24.** Of these, **21** are carried forward from prior Phase 7
checkpoints and **3** are new in this checkpoint (F-22, F-23, F-24 — all
low-severity documentation or governance items, none technical).

### 5.2 Resolved findings (`HISTORICAL` R1; closure re-checked `SOURCE-VERIFIED`)

| Original ID | Title | Resolution | Re-verification in this checkpoint |
|---|---|---|---|
| AUD-01 | Real `run_live` wiring never executed by a test | CLOSED by R1 (`tests/test_liveness_live_wiring.py`, 10 tests) | Module exists with 10 test functions (`EXECUTED`); tests drive the real `run_live` |
| AUD-02 | Durable live mode unreachable (`attendance = None` overwrite) | CLOSED by R1 | `attendance` is bound once before the durable composition and not cleared afterwards (`SOURCE-VERIFIED`, `src/integration_demo.py:1053-1058`) |
| AUD-03 | `durable_outcome` unbound / stale | CLOSED by R1 | `durable_outcome = None` at the top of every iteration (`SOURCE-VERIFIED`, `src/integration_demo.py:1076`) |
| AUD-04 | Misleading "seconds not frames" test | CLOSED by R1 | test present; no behavioural risk either way |
| AUD-05 | No exact-boundary tests | CLOSED by R1 (16 tests; 58 → 74) | 74 test functions in `tests/test_liveness.py` (`EXECUTED`) |
| AUD-07 | `DEVELOPMENT_STATUS.md` phase-table contradiction | CLOSED by R1 | line 18 now names P7.3/P7.3-R1/P7.4.1 (`SOURCE-VERIFIED`) |

**Resolved total: 6.** No finding was downgraded because a suite passed.

---

## 6. Detailed findings review

### 6.A AUD-06 → F-01 — rejection reason classification

**Recording path (`SOURCE-VERIFIED`).** `run_live` has exactly two rejection call
sites that report to liveness:

- the face-count/quality frame policy: `if frame_policy is not None or not
  detections:` → `_record_liveness_rejection(..., len(detections), ...)`
  (`src/integration_demo.py:1078-1086`);
- the per-face quality gate: `if quality.decision is not FaceQualityDecision.ACCEPT`
  → `_record_liveness_rejection(..., 1, ...)` (`1089-1108`).

`_record_liveness_rejection` then derives the reason **from the count**
(`1422-1452`): `face_count == 1 → quality_rejected`, `> 1 → multiple_faces`,
otherwise `face_lost`.

**Is the behaviour reachable?** For the reason to be wrong, the *first* call site
must fire with exactly one detection. The policy rejects a single-face frame only
if the configured face-count policy forbids one face. Under the default
single-face policy a one-detection frame is accepted ("exactly one face (accept)",
`src/integration_demo.py:566-570`), so the mislabel is **unreachable with the
default policy** — `NOT TESTED` in the strong sense (no test constructs a
multi-face-required policy), and `SOURCE-VERIFIED` as *currently unreachable*
rather than *impossible*.

**Effect on control flow.** None. Both codes are fed to
`record_rejected_frame`, which terminates the window and yields a non-`LIVE`
outcome; the gate is unaffected. The finding is **diagnostic, not
authorization-relevant**: cosmetic in behaviour, material only for
per-`reason_code` metric breakdowns (P7.4.1 M-03) and operator diagnosis.

**Disposition recommendation (`PROPOSED`).** *Remediate, low priority.* The
minimal change is to pass the reason explicitly from each call site (or a
`policy=` keyword) instead of re-deriving it from the count, plus one targeted
test for the multi-face-policy path. Alternative acceptable disposition: **accept
as a documented caveat** and prefix every reason-code table with it. Either is
defensible; remediation is preferred because it also removes the need for a
permanent caveat in every calibration table.

**Does it block?** Synthetic completion: no (already passed). Calibration design:
no. Calibration *execution with reason-code metrics*: yes, until dispositioned.
Production: no.

### 6.B AUD-08 → F-02 — TTL / non-monotone clock

**Expiry logic (`SOURCE-VERIFIED`, `src/liveness.py:1062-1082`).** In
`LivenessState.LIVE`, expiry fires only when
`float(self._clock()) - self._live_at > live_ttl_s`. Equality is consumable.
Terminal states use the same shape against `terminal_ttl_s`.

**Original audit (`REPORT-VERIFIED`, audit §6, §8).** A *raising* clock fails
closed in `consume_live()` (log, `_reset_internal()`, `False`); a clock that
stalls or moves backwards never exceeds the TTL, so an unconsumed `LIVE` remains
consumable. The docstring's "broken clock" wording covers only the raising case.

**P7.4.2 runtime probe (`REPORT-VERIFIED`, §13.2).** Backwards clock → consume
`True`; stalled → `True`; raising → `False`; boundary `+ttl` → `True`;
`+ttl+0.001` → `False`. This upgraded the finding from source-reading to
**observed runtime behaviour**, but added no new defect.

**Semantics.** Issuance is a single point (the only path that sets
`LivenessState.LIVE`); TTL governs *how long an unconsumed* `LIVE` stays valid;
consumption clears state **before** returning `True` (`755-779`); every reset and
every terminal transition destroys the window and the anchor.

**Is single-use sufficient mitigation?** It bounds the damage but does not
restore TTL semantics. Two limits: (i) only one attendance decision can ever come
from one `LIVE`, so a stale authorization cannot be replayed; (ii) the temporal
`VERIFIED` identity must still match the same frame and the same window. What
remains is that a *stale* `LIVE` could authorize a decision later than the TTL
intended, under a non-monotone clock. In production `time.monotonic()` is
non-decreasing, so the exposure is confined to injected clocks and to harnesses —
which is exactly where calibration and tests run.

**Production clock behaviour (`SOURCE-VERIFIED`).** `run_live` passes
`monotonic_clock=monotonic` (`src/integration_demo.py:1048-1053`). Python's
`time.monotonic` is documented non-decreasing; a stalled value is possible only
under a broken platform clock, and a backwards value is not expected.

**Boundary semantics.** Equality at `+ttl` remains consumable — a deliberate
inclusive choice, already covered by R1's boundary tests. `>` is what makes the
stalled case fail *open* rather than closed.

**Disposition recommendation (`PROPOSED`).** Two acceptable options:

1. **Accept + document + test (recommended now).** State the monotone-clock
   assumption in every TTL claim; add one stalled-clock and one backwards-clock
   test that assert the *current* behaviour, so the assumption is visible rather
   than implied. No production behaviour changes.
2. **Harden (design first).** Clamp the elapsed value at zero and treat a
   non-monotone read as an error (`_reset_internal()`), making a stalled clock
   fail closed. This changes TTL semantics under injection and would need its own
   regression pass; it also affects harnesses that legitimately freeze the clock.

Option 1 is sufficient for calibration and for production, because production
uses `time.monotonic`; option 2 is defence-in-depth.

**Does it block?** Calibration: only if a TTL claim is made under a
non-monotone clock. Production: no. **No change to the clock or TTL was made.**

### 6.C AUD-14 / F-P741-08 / P743-01 → F-05 — timing and frame-gap coupling

**Original architecture finding (`REPORT-VERIFIED`).** P7.2/audit: attendance
requires `TemporalVerificationConfig.min_consistent_frames = 3`
(`src/config.py:378`) matched frames, and R1-fixed `_apply_liveness_result`
resets the verifier whenever a new liveness window opens
(`src/integration_demo.py:1410-1417` per audit). Therefore **three matched frames
must fit inside one liveness window**. That is a hard coupling between the
temporal streak and every liveness timing parameter.

**P7.1 measured pipeline timing (`REPORT-VERIFIED`).** Accepted-observation
period ≈ **184.8 ms** at N=1 detections to **≈505.8 ms** at N=100 on the
measurement host.

**P7.2 timing constraints (`REPORT-VERIFIED`).** Timing is time-based, not
frame-count-based; `max_frame_gap_s` bounds continuity; `live_ttl_s` must exceed
the pipeline's own decision latency.

**P7.4.1 (`REPORT-VERIFIED`).** Recorded as F-P741-08 (MEDIUM) and listed as a
first-class calibration constraint (§12.2 couplings 3–4), with the explicit
warning that an unconsidered gap bound silently denies every frame.

**P7.2a (`REPORT-VERIFIED`).** §10 and §12.2 carry the same coupling; §11 lists
AUD-14/F-P741-08 as *blocking calibration execution*.

**P7.4.3 in-loop evidence (`REPORT-VERIFIED`).** Injecting a **0.50 s** interval
produced valid windows; **0.51 s** produced `UNKNOWN (frame_gap_exceeded)` for
**every** window; moving-face runs gave 4 updates at 0.10 s, 6 at 0.50 s and 0 at
0.60 s; and a real-clock run with a **0.60 s** recognition delay also ended in
`frame_gap_exceeded`.

**Recognition-before-observation ordering (`SOURCE-VERIFIED`).** `observed_at` is
captured at frame read (`src/integration_demo.py:1071-1073`), while
`recognizer.recognize(...)` runs before `liveness.observe(...)` (`1131-1145`). The
interval between *consecutive observations* therefore includes the detector,
quality, crop and recognition cost of the earlier frame — the ordering is
required by the identity rule, and it is why a slow downstream step widens the
gap.

**Is this correctness, usability, safety — or all three?** **All three, in
different senses.** As *correctness* it is faithful: a gap larger than the bound
means the sequence cannot be proven continuous, so refusing to decide is the
honest answer. As a *safety control* it is fail-closed: the failure direction is
denial, never a bypass — verified in-loop with **0 unauthorized attendance calls**
across the 18 executed scenarios. As *usability* it is a live risk: a deployment
whose frame period exceeds its gap bound denies **every** user, silently.

**Internal consistency.** The policy is consistent with itself — the same bound
is applied to real frames and to rejected-frame reporting, and equality at the
bound is accepted. The inconsistency is not in the code but in the *contract
between configuration and hardware*: nothing today prevents a gap bound that the
target device cannot meet. That is why it is a calibration constraint and an
owner policy decision (F-05 → `OD-03`), not a code defect.

**What is required before calibration.** (i) The frame-period distribution must
be measured on the target device *before* any threshold is chosen (P7.2a §6
Step 5.2); (ii) every candidate parameter set must be checked for
`max_frame_gap_s > p95(period)` and `3 × p95(period) ≤ max_window_s`;
(iii) the failure policy for a period that cannot be met (deny / instruct /
fallback) must be decided by the owner.

**What must be measured before real-camera use.** Real accepted-observation
period under the deployment's resolution, lighting and detection budget; the
distribution of `UNKNOWN` reason codes; and `time-to-LIVE` — none of which exist
today (`NOT MEASURED`).

**No timing parameter was altered.**

### 6.D F-P741-03 → F-06 — no production enablement path

**Integration surface (`SOURCE-VERIFIED`).** `run_live(..., liveness_config:
LivenessConfig | None = None)` (`804-812`); the service is constructed only when
that argument is supplied (`1048-1053`); the docstring documents it as an
optional Phase 7 argument. `tools/run_integration_demo.py:283-287` calls
`run_live` with `settings`, `config` and `max_frames` only — **no**
`liveness_config`, and the CLI exposes no liveness flag. `backend/` contains
**zero** references to liveness (`EXECUTED` count = 0). No environment variable,
`.env` key or `LiveModeConfig` field enables it.

**Disabled-by-default behaviour (`SOURCE-VERIFIED`).** Absent a caller-supplied
config the stage does not exist in the run at all: no service, no observations,
no console lines — byte-identical to the pre-P7.3 loop. `LivenessConfig` has **no
defaults** and no exported `LIVENESS` instance, so an invalid or partial
configuration fails at construction, not mid-run.

**Is there a controlled testing entry point?** Yes, **in-process only**:
`tests/test_liveness_live_wiring.py` drives the real `run_live` with substituted
external boundaries. That is sufficient for software validation, and it is what
P7.4.2/P7.4.3 used.

**Can a safe calibration surface be implemented later?** Yes, without enabling
production: a test/harness module (outside `src/` and `tools/`) that constructs
`LivenessConfig` explicitly, drives `run_live` in-process, and logs
configuration digests. That is a *calibration harness*, not an enablement path.
It must not add a CLI flag, a backend route, `.env` keys, or defaults.

**What protections must be in place before any enablement?** Explicit
configuration (no defaults), a startup validation failure path, a visible
operator state, a documented fallback (`operator_checkout`), no silent deny, a
recorded config digest, and Gate 3 evidence. **None of these exists.**

**Is production enablement appropriately blocked?** **Yes.** Enabling the stage
today would expose an uncalibrated mechanism with no accuracy, FAR/FRR or
real-FPS evidence, and no timing policy. Blocking is correct.

**No enablement path was created.**

### 6.E F-P741-09 → F-07 — privacy logging assertion not tested

**Relevant paths (`SOURCE-VERIFIED`).** `src/liveness.py` contains exactly
**seven** logging statements: `_logger.exception` at 698 and 771 and 977;
`_logger.debug` at 791, 898, 986 and 1038. None interpolates an observation, box,
landmark, embedding, employee id or trajectory — the arguments are status,
reason code, counts and rounded spans. `LivenessResult` carries no identity and
no geometry (asserted by `test_result_carries_no_identity_and_no_geometry`,
`HISTORICAL`). The pipeline's withheld line prints `verification.employee_id`,
matching the pre-existing `VERIFIED {id}` lines (`SOURCE-VERIFIED`,
`src/integration_demo.py:1176-1182`). `LivenessObservation.__repr__` *does*
include box and landmarks (AUD-12) and is never logged.

**Are there existing assertions?** No test asserts log *content*. The privacy
claim rests on inspection (`REPORT-VERIFIED`: audit §12; P7.4.2 §21 records "no
new coverage added").

**Can synthetic execution test the claim safely?** Yes. A `caplog`-based test can
(a) drive a synthetic window through `LIVE`, `SPOOF` and each `UNKNOWN` reason,
(b) assert that no formatted record contains a coordinate, an employee id, a
landmark tuple or an embedding — using sentinel values that are unique to the
test, so the assertion cannot pass vacuously — and (c) assert the allowed fields
are present. It uses integer geometry only, opens no camera and touches no real
data. A second variant can exercise the exception path to confirm no observation
is embedded in an error message.

**Could sensitive data appear in exceptions, logs, reports or debug output
today?** By inspection: not in log records. Yes in `LivenessInputError` messages
(an offending coordinate can be embedded, AUD-12) and in
`LivenessObservation.__repr__` **if** someone interpolated an observation into a
message — which nothing does.

**Recommendation (`PROPOSED`).** Add the `caplog` assertion in the next
authorized test checkpoint; no logging code change is required. **No biometric
data was used and no logging code was touched.**

### 6.F P743-02 → F-08 — `LIVE` consumed before the attendance write

**Actual order (`SOURCE-VERIFIED`).**

1. `live_result = liveness.observe(...)` (`src/integration_demo.py:1132-1141`).
2. `_apply_liveness_result(...)` — verifier reset rules (`1142-1149`).
3. `verification = verifier.update(recognition)`; `VERIFIED` required
   (`1151-1157`).
4. Gate: `_liveness_allows_attendance(liveness, live_result)` (`1454-1479`) —
   returns `liveness.consume_live()` **at the moment it is called**.
5. Only in the `else` branch: `durable_service.process(...)` or
   `decision = attendance.update(verification)` (`1179-1196`).
6. Reset/recovery: the engine decides cooldown/suppression; the next frame opens
   a new window (an unconsumed `LIVE` is destroyed by a usable frame).

So consumption (step 4) strictly precedes the write attempt (step 5).

**Is it intentionally fail-closed?** Yes. The gate is written as a conjunction
whose default is closed, and consuming inside the gate guarantees one `LIVE`
cannot authorize two writes even if a caller retried. It is the safer ordering
against *bypass*.

**Usability consequence.** If `attendance.update` (or `durable_service.process`)
raises or returns a non-event, the authorization is already burned and the user
must produce a fresh window. Because `run_live` re-raises unexpected exceptions
after logging, a raising engine ends the session; a *returned* failure (e.g.
cooldown suppression) simply means no event, with the `LIVE` spent.

**Would retrying violate single-use semantics?** Retrying the *write* with the
same `LIVE` would — the state is cleared, so `consume_live()` returns `False`.
Any future recovery must therefore mint a new authorization, not reuse one.

**Is there a safe recovery mechanism today?** No. There is no queue, no
compensation, no idempotency key tied to the liveness authorization. The
attendance engine's own cooldown/suppression is the only existing mechanism, and
it is unrelated.

**Recommendation (`PROPOSED`).** **Retain as-is now** (it is the fail-closed
direction and there is a plausible recourse path — repeat the window), and
**formally record it as a design question** to be resolved only if a
persistence-failure recovery feature is ever specified. That future design must
distinguish *authorization consumption* (single-use, cannot be replayed) from
*persistence outcome* (retryable, idempotent keyed by event/verification
identity). This is a design decision, not a bug fix, and it interacts with
Phase 6 F4 (attendance lifecycle untested). **No attendance logic was altered.**

### 6.G Phase 6 F3 → F-21 — CLI wrong-target pre-connect test

**Documented (`REPORT-VERIFIED`, `docs/PHASE6_DOCKER_DEPLOYMENT.md:799-805`).**
At HEAD `d88658b`: 4,141 passed, 1 failed, 43 skipped, exit 1. The failure is
`tests/test_provision_negative_schema_cases.py::test_cli_refuses_a_wrong_target_before_connecting`,
which expects `target_database_mismatch` and receives `target_forbidden_database`
because the workspace `.env` names the application database. The source
documents that **the guard still fails closed with the expected usage exit code**
and that the suite "is not fully passing" and is not described as such anywhere.

**Is the failure still accurately documented?** Yes as of P7.4.2/P7.4.3's recorded
runs (4,250 passed / 1 failed / 43 skipped, 306.86 s at P7.4.3). This checkpoint
did **not** run the suite, so the *current* reproduction is `HISTORICAL`, not
`EXECUTED`.

**Independent of Phase 7?** Yes. It exercises the provisioning CLI's target
validation; liveness code is not on that path, and the failing assertion is about
which of two error codes is emitted for a forbidden target — a test
expectation travelling with an environment value (`.env`), not a security
regression.

**Does it block Phase 7 calibration?** **No.** Calibration runs against
`LivenessConfig` and `run_live`; this test neither gates nor informs it.

**Does it block final project regression/release acceptance?** **Yes**, in the
narrow sense that "the full suite passes" cannot be claimed while it fails. Any
release-level statement must either (a) repair the expectation or the target
validation, or (b) formally accept a documented, environment-coupled exception.

**Evidence required to close it.** A decision on the intended semantics (is a
forbidden database a `*_mismatch` or a `*_forbidden_database`?), then either a
test-expectation update or a CLI branch change, then a full-suite run showing
0 failures with the `.env` in its normal state, plus a note confirming the guard
still exits non-zero. **No test was run and nothing was repaired here.**

### 6.H Additional findings

Beyond §6.A–§6.G, the following carried-forward items remain open or require
formal disposition, each reviewed at the level it warrants:

- **F-03 / AUD-09** (`SOURCE-VERIFIED`): `track_id` starts at 1 per instance and
  the gate compares integers. Unreachable with one service in `run_live`. Keep as
  a stated assumption; revisit only if a second instance ever appears.
- **F-04 / AUD-10** (`SOURCE-VERIFIED`): the identity rule is inert without
  `recognition_status`. `_liveness_observation` always supplies both status and
  matched id (`src/integration_demo.py:1350-1365`), so the pipeline satisfies the
  contract. Keep documented.
- **F-10 / AUD-11**: opening observation not identity-checked. Accepted
  trade-off; no identity can change later in the window and attendance still
  needs a `VERIFIED` streak.
- **F-11 / AUD-12**, **F-12 / AUD-13**, **F-13 / AUD-16**: repr/error-message
  nuance, bounded in-memory evidence, and fail-closed on input-contract breach.
  All accepted; the operational rule "never log an observation" is the control.
- **F-14 / AUD-15**: P7.3 harness caveats; superseded by P7.4.3's disclosed
  method (3 warm-up + 27 measured runs × 64 frames, whole-call and per-frame
  percentiles, `liveness.observe` n=1728). No action.
- **F-15 / F-P741-07**, **F-23**: documentation drift in *counts* and *status*.
  Documentation-only; the numbers are corrected in this report.
- **F-16 / F-P741-10**: no threshold exists anywhere. This is the correct state
  and the reason no rate can be attributed to a shipped configuration. It also
  means calibration must *create* the first configuration — a fact any
  calibration plan must state.
- **F-17 / P743-03, F-18 / P743-04, F-19 / P743-05**: in-loop coverage gap,
  measurement-scope caveat, and a reason-code label with no gate effect. All
  recorded, none actionable now.
- **F-20 / P742-04**: the venv interpreter is required for the full suite
  (system `python` lacks `argon2` and produces collection errors). Environment
  caveat for every future run.
- **F-22, F-24**: numbering conflict and untracked evidence. Governance items
  (§12, `OD-11`, `OD-12`).

No additional open finding from P7.2a or P7.3 beyond the AUD/F-P741/P742/P743
series was found; the P7.2a owner-decision register is carried into §12 rather
than duplicated as findings, because a pending owner decision is not a defect.
This review deliberately did **not** expand into a general security audit.

---

## 7. Duplicate / consolidation mapping

Findings that describe the **same risk** were grouped and their original IDs
preserved. Nothing distinct was merged.

| Consolidated | Original IDs | Relationship |
|---|---|---|
| F-01 | AUD-06 → F-P741-04 → P742-02 | One root cause (reason derived from `face_count`), re-confirmed three times without change |
| F-02 | AUD-08 → F-P741-05 → P742-01; P742-03 folded in | Same `>` comparison; P742-03 is the *docstring wording* aspect of the same item, kept as part of F-02 rather than a separate finding |
| F-03 | AUD-09 → F-P741-06 (part) | F-P741-06 bundled AUD-09/10/11–16; split back into F-03 (AUD-09), F-04 (AUD-10), F-10/F-11/F-12/F-13 (AUD-11–16) because they are distinct risks |
| F-04 | AUD-10 → F-P741-06 (part) | as above |
| F-05 | AUD-14 (**INFO**) + F-P741-08 (**MEDIUM**) + P743-01 (**LOW**) | Three views of one coupling: the 3-frame-in-window constraint (AUD-14), its threshold consequence (F-P741-08), and its in-loop demonstration (P743-01). Consolidated severity = **MEDIUM** (the highest original), not the average |
| F-06 | F-P741-03 | Single item |
| F-07 | F-P741-09 | Single item |
| F-08 | P743-02 | Single item; not merged with any audit finding |
| F-09 | F-P741-02 | Single item |
| F-10 | AUD-11 | Single item |
| F-11 | AUD-12 | Single item |
| F-12 | AUD-13 | Single item |
| F-13 | AUD-16 | Single item |
| F-14 | AUD-15 | Single item |
| F-15 | F-P741-07 | Single item |
| F-16 | F-P741-10 | Single item |
| F-17 | P743-03 | Single item |
| F-18 | P743-04 | Single item |
| F-19 | P743-05 | Single item |
| F-20 | P742-04 | Single item |
| F-21 | P742-05 + Phase 6 **F3** | Same test; P742-05 is Phase 7's restatement of Phase 6 F3. Phase 6's F4 (attendance lifecycle untested) is **referenced, not merged**: it is a different risk and is not a Phase 7 liveness finding |
| F-22 | NEW P7.4.4-PRE-01 | New, discovered in this checkpoint |
| F-23 | NEW P7.4.4-PRE-02 | New, discovered in this checkpoint |
| F-24 | NEW P7.4.4-PRE-03 | New, discovered in this checkpoint |

**Deliberately not consolidated:** AUD-09/10/11–16 were one row in P7.4.1
(F-P741-06) but are separate risks here. F-08 (P743-02) is *not* merged with
F-05 even though both concern timing/recovery, because one is controllability of
authorization and the other is configuration coupling. F-06 and F-22 are not
merged: one is a product-surface gap, the other a documentation/numbering
conflict.

---

## 8. Severity rationale

Severity reflects **impact if the item is real and unaddressed**, not the effort
to fix it, and is capped where reachability is excluded.

| Severity | Criteria applied | Items |
|---|---|---|
| **CRITICAL** | Can create, replay or forge an attendance decision; bypass the gate; leak biometric data; or fail open | **none** |
| **HIGH** | Can cause a systematic wrong decision, or an unrecoverable operational failure, under normal deployment | **none** |
| **MEDIUM** | Can silently disable the feature, or makes a whole evidence class unclaimable, or has no product surface | F-05, F-06 |
| **LOW** | Affects diagnostics, documentation, defence-in-depth, or a claim under a non-default condition; no decision effect | F-01, F-02, F-03, F-04, F-07, F-08, F-09, F-21, F-22, F-23 |
| **INFO** | Accepted trade-off, coverage gap, evidence caveat, or convention | F-10, F-11, F-12, F-13, F-14, F-15, F-16, F-17, F-18, F-19, F-20, F-24 |

**No CRITICAL or HIGH finding exists, before or after this checkpoint**
(`REPORT-VERIFIED` across all six prior checkpoints; re-checked `SOURCE-VERIFIED`
for F-01…F-08).

**Why F-05 is MEDIUM and not HIGH.** The failure mode is *total denial*, not
bypass: the gate stays closed, no unauthorized attendance can occur, and the
outcome is visible as `UNKNOWN (frame_gap_exceeded)`. It is not HIGH because it
requires a mis-set configuration (no value is shipped) and because the safe
direction of failure is taken.

**Why F-06 is MEDIUM and not HIGH.** It blocks a capability rather than
corrupting one, and the blocked capability is exactly the one that should be
blocked today. It becomes a scope decision, not a risk.

**Why F-01/F-02 stay LOW.** Both are confined to non-default conditions
(non-default face-count policy; non-monotone injected clock), neither affects the
gate, and both are bounded by single-use consumption.

**Why nothing was downgraded.** Several closed findings (AUD-01…AUD-05) were
verification gaps whose severity was argued in the audit; they are marked
**RESOLVED** by evidence, not "downgraded because tests pass". Conversely, the
passing suites did not move any open finding.

---

## 9. Readiness gate assessments

Assessed independently. A gate verdict is **not** an authorization.

### Gate 1 — Synthetic software contract: **PASS WITH FINDINGS**

| Consideration | Evidence | Verdict |
|---|---|---|
| State transitions | `SOURCE-VERIFIED` branch trace (audit §5); unit suite | Covered |
| `LIVE` / `SPOOF` / `UNKNOWN` separation | single producers; `SPOOF` only from `static_sequence` after window completion | Covered |
| Single-use consumption | `consume_live()` clears before returning; gate is the only consumer | Covered |
| TTL | before/at/after boundary + raising clock; **stalled/backwards is F-02** | Covered with finding |
| Reset | reset sites, streak invalidation, bolted evidence | Covered |
| Boundaries | 16 exact-equality tests (R1, AUD-05) | Covered |
| Track / identity | continuity, change, discontinuity reset, missing status | Covered |
| In-loop failure paths | 18/20 scenarios through real `run_live`, 0 unauthorized attendance calls; FP-13/FP-14 unreachable (F-17) | Covered with gap |
| Full suite | 4,250 passed / 1 failed (F-21) / 43 skipped (`HISTORICAL`) | Passes except the declared F3 |

Synthetic contracts are sufficiently tested for Level 1/Level 2 purposes. The
findings are the two open LOW items and the declared coverage gap. **This is not
evidence of spoof resistance or accuracy.**

### Gate 2 — Remediation readiness: **READY TO PROCEED**

The project is ready to begin a *limited* remediation checkpoint **if the owner
authorizes one**. The findings are few, independent, and each has a bounded
blast radius (§10). Required conditions:

- Every remediation touches one concern and one file family.
- No remediation changes a threshold, a default, or enables the stage.
- Each ships with a targeted test and a regression run of the liveness trio plus
  the full suite (accepting the declared F3).
- F-08 and F-02 option 2 require **design** before code.

### Gate 3 — Calibration readiness: **NOT MET**

| Dimension | Assessment |
|---|---|
| Unresolved software defects | Two MEDIUM (F-05 coupling, F-06 surface) and open LOW items; F-05 explicitly blocks threshold selection |
| Timing consistency | The coupling is *understood* but no timing policy exists; no `max_frame_gap_s` can be justified yet |
| Data collection protocol | `PROPOSED` only (P7.2a §6); not approved |
| Consent and governance | Not approved (`OD-06`) |
| Data retention | Proposed zero image retention; not approved |
| Participant / sample design | Not defined |
| Environment | Not fixed (device, resolution, distance, lighting) |
| Metrics | Defined in P7.2a §7 but not approved; M-03 biased by F-01 |
| Statistical methodology | Proposed (§8); no confidence level chosen |
| Threshold selection methodology | Proposed (§9); no priority order (`OD-03`) |
| Independent test data | None exists; partitioning proposed only |
| Acceptance criteria | No numeric targets exist, by design (`OD-03`, D7/D8) |

A calibration-ready decision is **not** made here, and calibration itself is
`NOT AUTHORIZED`.

### Gate 4 — Controlled real-world validation: **NOT MET**

Required before any human/camera study — all currently absent: ethics and
governance approval; consent text; participant count and recruitment; a defined
"attempt" and attack set; environment scope; data minimisation and disposal; an
approved metric set with stated uncertainty; a reviewer independent of the
calibration; and an authorized harness. Also required: a resolution of F-06
(there is no operator surface) and of F-05 (the timing policy that determines
whether a real device can even produce `LIVE`). **The study is not approved and
not executed.**

### Gate 5 — Production readiness: **NOT MET**

| Dimension | Status |
|---|---|
| Robustness | Fail-closed paths verified synthetically; no real-camera evidence |
| Accuracy evidence | **None** — FAR/FRR/PAD **NOT MEASURED** |
| Attack resistance | Not measured; only a static-sequence mechanism exists and is uncalibrated |
| Operational behaviour | No operator surface (F-06); no fallback defined |
| Security | Gate closed by default; single-use; no bypass found |
| Privacy | Inspection-strong; assertion untested (F-07); bounded in-memory evidence |
| Logging | Seven lines, no payloads (`SOURCE-VERIFIED`) |
| Performance | In-loop component cost measured; real pipeline latency **NOT MEASURED** |
| Failure recovery | None for a consumed-then-failed write (F-08); session aborts on unexpected exceptions |
| Configuration | No defaults, no shipped instance (`F-16`) — cannot be enabled |
| Monitoring | None for liveness (no metrics, no counters) |
| Documentation | Drifted (F-09, F-15, F-22, F-23) |
| Deployment / rollback | Liveness has no deployment surface; Phase 6 scope only |
| Regression evidence | Full suite has one declared failure (F-21) |

**Synthetic validation alone is explicitly not treated as production readiness.**

---

## 10. Remediation dependency sequence

`PROPOSED` — dependency-ordered. **Nothing here is authorized or executed.** File
references are `SOURCE-VERIFIED`; risk and test requirements are estimates.

| # | Item | Scope | Files likely affected | Risk | Targeted tests | Regression | Depends on | Owner approval |
|---|---|---|---|---|---|---|---|---|
| 1 | **F-01** reason classification | Pass an explicit reason from each rejection call site instead of deriving it from `face_count` | `src/integration_demo.py` (`1078-1108`, `1422-1452`); `tests/test_liveness_live_wiring.py` | **Low** — diagnostic only, no gate path | multi-face-policy rejection records the policy reason; quality rejection still `quality_rejected`; `face_lost` unchanged | liveness trio + full suite | none | Recommended, not strictly required (alternative: accept with caveat) |
| 2 | **F-02** clock/TTL | (a) *accept*: document the monotone-clock assumption and add stalled/backwards tests asserting current behaviour; (b) *harden*: clamp elapsed at 0 and treat a non-monotone read as failure | `tests/test_liveness.py`; for (b) `src/liveness.py:1062-1082` | (a) **none**; (b) **medium** — changes TTL semantics under injection; harnesses that freeze the clock would start failing closed | stalled clock → behaviour asserted; backwards clock → asserted; raising clock unchanged | liveness + temporal + live-wiring + full suite | none | **Yes** if (b); no if (a) |
| 3 | **F-08** attendance-failure / consumed authorization | **Design decision, then implementation only if a recovery feature is specified** | design doc first; later `src/integration_demo.py:1176-1196` | **High if done casually** — touching the gate risks the one property that must not break | would require: consume-then-failure path, no double attendance, no replay | full attendance + durable + liveness suites | owner decision `OD-04`; Phase 6 F4 | **Yes** |
| 4 | **F-07** privacy logging assertion | Add `caplog` content assertions over `LIVE`/`SPOOF`/`UNKNOWN`/exception paths | `tests/test_liveness_live_wiring.py` or a new test module; no source change | **Very low** | log records contain no coordinates/ids/landmarks (sentinel-based); allowed fields present | liveness trio + full suite | none | No (test-only), but a test edit needs authorization |
| 5 | **F-05** timing/frame-gap policy | Two parts: (i) *constraint enforcement* — a documented, checkable prerequisite that `max_frame_gap_s > p95(period)` and `3 × p95(period) ≤ max_window_s`; (ii) *orchestration consistency* — decide whether `observed_at` should remain frame-read time | (i) calibration protocol + a validator in the harness; (ii) `src/integration_demo.py:1071-1073, 1131-1145` | (ii) is **medium** — re-timestamping after recognition would change observed gaps and window semantics; (i) is documentation-level | timing-policy tests: period > gap denies with `frame_gap_exceeded`; 3-frame reachability at the configured period; candidate-set validator rejects an inconsistent set | liveness + temporal + live-wiring | `OD-03`; measured period distribution | **Yes** |
| 6 | **F-06** controlled enablement / calibration surface | Design only: a harness entry point that constructs an explicit `LivenessConfig` and drives `run_live` in-process. **No CLI flag, no backend, no defaults** | harness module + design section; **not** `tools/`, **not** `backend/` | **Medium if mis-scoped** — the boundary between "harness" and "enablement" is the whole point | the harness must be shown to run with liveness *explicitly* configured and to leave the product CLI unchanged | full suite; CLI behaviour comparison | `OD-07`, `OD-08` | **Yes** |
| 7 | **F-21** Phase 6 F3 | Decide intended semantics, then expectation or CLI branch. **Separate regression issue**, not a Phase 7 liveness change | `tests/test_provision_negative_schema_cases.py`; possibly the provisioning CLI | **Low** — must not weaken a security guard | the failing test passes *and* the guard still exits non-zero for a forbidden target | full suite | `OD-09` | **Yes** (touches security-adjacent validation) |
| 8 | **F-09, F-15, F-22, F-23** documentation | One documentation pass: README status, test counts, checkpoint numbering, P7.4 status | `README.md`, `DEVELOPMENT_STATUS.md`, `PROJECT_PLAN.md`, this report | **None** | n/a (review by reading) | n/a | `OD-11` for numbering | No, once a doc change is authorized |
| 9 | **F-03, F-04, F-10…F-13** hardening (optional) | Bind the gate to result+service identity; require recognition status in the pipeline path; keep repr/error-message rules | `src/liveness.py`, `src/integration_demo.py` | **Low–medium**; no caller exists today that would break | identity/instance-binding tests | liveness trio + full suite | none | Optional |

**Ordering rationale.** Items 1, 2(a), 4 and 8 are independent, low-risk, and
shrink the open register before any measurement. Item 5 must precede *any*
threshold work because it determines admissibility. Item 3 must not be
implemented before its design decision. Item 6 must follow the owner's scope
decision, and item 7 is deliberately last because it is unrelated and
security-adjacent.

**Explicitly risky and requiring design first:** item 3 (gate-adjacent), item 5
part (ii) (timestamp semantics), item 6 (boundary between harness and enablement).
**No remediation prompt is created in this checkpoint.**

---

## 11. Calibration prerequisites

Definitive list. Status vocabulary: **MET** / **PARTIALLY MET** / **NOT MET** /
**NOT ASSESSED**. This checkpoint does not declare the project calibration-ready.

| # | Prerequisite | Status | Basis |
|---|---|---|---|
| 1 | Findings dispositioned (F-01…F-24 dispositioned or formally accepted) | **NOT MET** | This report *proposes* dispositions; none is decided (`OD-01`, `OD-02`, `OD-09`, `OD-10`) |
| 2 | Software remediation complete (items 1–4 of §10, as authorized) | **NOT MET** | Nothing remediated |
| 3 | Unit and integration tests pass | **PARTIALLY MET** | Liveness suites pass (`HISTORICAL`: 160 passed); full suite has 1 declared failure (F-21) |
| 4 | Timing policy established | **NOT MET** | `OD-03`; F-05 open; no `max_frame_gap_s` justifiable |
| 5 | Calibration protocol reviewed | **PARTIALLY MET** | P7.2a §6 proposes a 7-step protocol; not approved |
| 6 | Consent and data governance approved | **NOT MET** | P7.2a D3/D4 PENDING |
| 7 | Participant / sample plan approved | **NOT MET** | Not defined; P7.2a §8 proposes methodology only |
| 8 | Data partitioning specified | **PARTIALLY MET** | Four-way separation proposed (P7.2a §6 Step 4), not approved (`OD-06`) |
| 9 | Privacy controls approved | **NOT MET** | Zero-image-retention proposed; not approved; F-07 assertion absent |
| 10 | Metrics defined | **PARTIALLY MET** | M-01…M-12 defined in P7.4.1/P7.2a §7; M-03 biased by F-01; not approved |
| 11 | Statistical uncertainty method chosen | **NOT MET** | P7.2a §8 proposes participant-level analysis; no confidence level (`OD-06`) |
| 12 | Threshold-selection rules defined | **NOT MET** | Trade-off framework exists; priority order undecided (`OD-03`) |
| 13 | Independent holdout data available | **NOT MET** | No data exists |
| 14 | Failure / `UNKNOWN` policy decided | **NOT MET** | Retry vs `operator_checkout` vs deny is `OD-04`-adjacent / P7.2a D9 PENDING |
| 15 | Quality criteria defined | **PARTIALLY MET** | Upstream quality gate exists and is unchanged; no liveness-specific criterion |
| 16 | Performance criteria defined | **NOT MET** | In-loop component cost known (`HISTORICAL`); no budget accepted (`OD-03`) |
| 17 | Reproducibility requirements met | **PARTIALLY MET** | Digests and environment recorded; interpreter caveat (F-20); evidence untracked (F-24) |
| 18 | Approval authority identified | **NOT MET** | P7.2a D12/D13 PENDING; independent review not arranged |
| 19 | Documentation current | **NOT MET** | F-09, F-15, F-23 |

**Counts:** MET 0 · PARTIALLY MET 6 · NOT MET 13 · NOT ASSESSED 0.

---

## 12. Owner decision matrix

`OWNER DECISION REQUIRED`. **No decision is made on the owner's behalf.** Options
list the realistic choices; the recommendation is technical, not a risk
acceptance.

| ID | Question | Options | Technical recommendation | Risks / trade-offs | Authorized only after approval |
|---|---|---|---|---|---|
| **OD-01** | AUD-06 / F-01: remediate the reason code, or accept as a caveat? | (a) fix by passing the reason explicitly; (b) accept + caveat every reason-code table | **(a) fix** — small, testable, removes a permanent caveat | (a) touches the rejection path (diagnostic only); (b) carries the caveat into all future metrics | A one-file change plus a targeted test |
| **OD-02** | AUD-08 / F-02: accept with a monotone-clock assumption, or harden expiry? | (a) accept + stalled/backwards tests; (b) clamp elapsed and fail closed on a non-monotone read | **(a) now**, (b) as defence-in-depth later | (b) changes TTL semantics and could break frozen-clock harnesses | (a) test-only; (b) a `src/liveness.py` change plus full regression |
| **OD-03** | Timing policy: what must a deployment guarantee, and who owns the bound? | (a) calibrate the gap bound to the measured period and declare the assumption; (b) require a minimum frame rate as a deployment precondition; (c) both | **(c) both** — measure, then state the precondition | A bound too tight denies everyone; a bound too loose admits stalled sequences. **This is the gating decision for calibration** | Any threshold selection, any timing test, any real-camera measurement |
| **OD-04** | F-08 / P743-02: retention vs redesign of consume-before-write | (a) retain fail-closed and require a new window; (b) design a retryable persistence path with idempotency; (c) defer | **(a) retain now, (c) defer redesign** until recovery is specified | (b) touches the gate's single-use guarantee — highest-risk change in the register | (b) requires design approval before any code |
| **OD-05** | F-07: is a log-content privacy assertion required before calibration? | (a) add `caplog` assertions first; (b) accept inspection-based privacy for now | **(a) add** — cheap and permanent | Test-only; no behaviour change | A test addition |
| **OD-06** | Calibration study scope, data governance, sample and statistics | (a) approve P7.2a §6/§8 as written; (b) amend; (c) synthetic-only | **(a) with amendments** for device/environment scope | Defines the entire evidentiary ambition; cannot be delegated | Any data collection, any participant contact |
| **OD-07** | Real-world testing authorization (Gate 4) | (a) no human/camera study; (b) constrained pilot after remediation; (c) full study | **(a) now → (b) later**, only after OD-01/02/03/05 and Gate 3 | Ethics, employment context, privacy exposure | Any camera or human-subject work |
| **OD-08** | Enablement architecture scope (F-06) | (a) no enablement path; (b) calibration harness only; (c) product CLI/config path | **(b) harness only** until Gate 3 evidence exists | (c) exposes an uncalibrated mechanism; (b) must not drift into (c) | Any harness creation, any `tools/`/`backend/` change |
| **OD-09** | Phase 6 F3 disposition | (a) repair test expectation; (b) repair CLI branch; (c) formally accept as environment-coupled | **(a) or (b) after deciding intended semantics** — prefer the test fix if the CLI's code is the intended contract | Touches a security-adjacent guard; must not weaken it | A test or CLI change plus a full-suite run |
| **OD-10** | Acceptance of remaining LOW/INFO items (F-03, F-04, F-10…F-13) | (a) accept all as documented assumptions; (b) harden AUD-09/AUD-10; (c) defer | **(a) accept**, with (b) optional | Hardening has no current caller; accepting keeps the register honest | Nothing (acceptance is a recording act) |
| **OD-11** | Checkpoint numbering: P7.4.4 is now the findings gate, not the pilot | (a) adopt this numbering and renumber the pilot to P7.4.5+; (b) keep the old numbering and rename this checkpoint | **(a) adopt** and correct `DEVELOPMENT_STATUS.md` / P7.4.1 §15 | Historical documents keep their text; only forward references change | A documentation edit |
| **OD-12** | Are the Phase 7 evidence reports to be tracked in version control? | (a) commit the four untracked reports; (b) keep them untracked | **(a) track** — evidence must be reproducible against the tree it describes | A Git write, which this checkpoint forbids | A Git commit (owner action or explicit authorization) |

---

## 13. Phase 6 F3 disposition

**Status:** OPEN, independent of Phase 7, **not blocking calibration**,
**blocking a "full suite passes" claim**.

| Question | Answer | Label |
|---|---|---|
| Is the failure still accurately documented? | Yes at `docs/PHASE6_DOCKER_DEPLOYMENT.md:799-805`, including the caveat that the guard still fails closed and that the suite is not fully passing | `REPORT-VERIFIED` |
| Does it reproduce today? | Not re-run in this checkpoint; P7.4.2/P7.4.3 recorded 4,250 passed / 1 failed / 43 skipped at this HEAD | `HISTORICAL` |
| Is it independent of Phase 7? | Yes — provisioning CLI target validation, no liveness code on the path | `SOURCE-VERIFIED`/`REPORT-VERIFIED` |
| Does it block calibration? | No | assessment |
| Does it block release acceptance? | Yes, unless formally accepted as a documented exception | assessment |
| Evidence to close | A semantics decision, then a test-expectation or CLI-branch change, then a 0-failure full run *and* proof the guard still exits non-zero for a forbidden target | `PROPOSED` |
| Disposition | `OWNER DECISION REQUIRED` — `OD-09`; **not repaired here** | — |

Related but distinct: **Phase 6 F4** (no check-in route, attendance lifecycle
untested) is referenced by F-08's future design but is **not** a Phase 7 liveness
finding and is **not** dispositioned here (`NOT ASSESSED`).

---

## 14. Residual risks

| ID | Risk | Likelihood | Impact | Current control | Residual |
|---|---|---|---|---|---|
| RR-01 | A passing synthetic suite is read as liveness accuracy | High | Overstated security claims | P7.4.1 prohibited-claims list; `NOT MEASURED` labels | **Open** — needs discipline in every report |
| RR-02 | A calibration set is chosen that cannot be met by the device, denying everyone | Medium | Total attendance denial | F-05 identified; fail-closed | **Open** until `OD-03` |
| RR-03 | A threshold set is promoted to a default without evidence | Medium | Unvalidated behaviour shipped | `LivenessConfig` has no defaults; no instance exported | **Low** |
| RR-04 | The gate is modified during a "small" remediation and single-use breaks | Low | Authorization bypass | Single consumer; tests assert consume-once | **Low** — mitigated by ordering F-08 last |
| RR-05 | Evidence documents are lost because they are untracked | Medium | Loss of reproducibility | Local files only | **Open** until `OD-12` |
| RR-06 | The measured environment (one 4-core mobile CPU) is generalised | High | Wrong operational assumptions | Disclosed in every figure | **Open** |
| RR-07 | A stalled clock invalidates TTL claims | Low (production uses `time.monotonic`) | Stale `LIVE` under a broken clock | Single-use consumption; assumption stated | **Low** |
| RR-08 | Privacy assertion remains inspection-only and a later change logs geometry | Low | Disclosure | "never log an observation" rule; seven log sites | **Low** — closed by `OD-05` |
| RR-09 | A consumed-then-failed write is reported as a system fault | Low | User confusion; repeat capture | Fail-closed; new window required | **Low**, design question `OD-04` |
| RR-10 | Checkpoint numbering confusion causes the pilot to be skipped or double-run | Medium | Governance error | This section and F-22 | **Open** until `OD-11` |

**No residual risk is an authorization bypass.**

---

## 15. Acceptance assessment

| Criterion (from the brief) | Assessment |
|---|---|
| All relevant findings reviewed | **Yes** — 30 items (24 open, 6 resolved), each mapped to a source or report |
| Original IDs preserved | **Yes** — AUD-nn, F-P741-nn, P742-nn, P743-nn, Phase 6 F3 all retained; new IDs prefixed `P7.4.4-PRE-nn` |
| Consolidation traceable | **Yes** — §7, including explicit non-merges |
| Evidence sufficient | **Yes for dispositions and gates**; the only unverified aspect is the *current* reproduction of the test suites, which was deliberately not run |
| Readiness gates assessed | **Yes** — five gates, independently |
| Remediation dependencies defined | **Yes** — §10, nine ordered items with risk and test requirements |
| Owner decisions explicit | **Yes** — §12, twelve decisions, none made |
| Report complete | **Yes** — 20 required sections |

**Result: `COMPLETE WITH FINDINGS`.**

The assessment is complete. Unresolved findings (24), unresolved uncertainty (no
runtime re-verification in this checkpoint; no measured timing on any device) and
owner decisions (12) all remain, so the stronger `COMPLETE` is not claimed.

**This checkpoint does not authorize** calibration, human testing, optimization,
enablement or production use, and it does not authorize the next checkpoint.

---

## 16. Recommended next checkpoint

`PROPOSED` only. The owner chooses; nothing below is authorized.

**Primary recommendation: a limited remediation checkpoint, `P7.4.5 — Finding
Remediation (Bounded)`**, containing only the low-risk, independent items:

1. F-01 reason classification (`OD-01`).
2. F-02 option (a): monotone-clock assumption + stalled/backwards tests (`OD-02`).
3. F-07 `caplog` privacy assertions (`OD-05`).
4. Documentation reconciliation: F-09, F-15, F-22, F-23 (`OD-11`).

Each item would ship with a targeted test and one regression run (liveness trio +
full suite, with F-21 declared). Explicitly **excluded** from that checkpoint:
F-08, F-05 part (ii), F-06 and anything touching the gate or a threshold.

**Blocked until `OD-03`:** any calibration execution checkpoint.
**Blocked until `OD-06`/`OD-07`:** any real-world pilot.
**Blocked until Gate 3 evidence:** any enablement proposal.

Alternative, if the owner prefers to keep the register open and move on:
a *calibration-protocol approval* checkpoint that changes no code and only
finalizes the P7.2a §6 protocol — but F-05 still blocks any value selection.

---

## 17. Files changed

| Path | Change |
|---|---|
| `docs/PHASE7_4_4_FINDINGS_DISPOSITION_READINESS_GATE.md` | **NEW** — this report, the only artifact written by this checkpoint |

**No other file was created, modified, renamed or deleted.** `README.md`,
`DEVELOPMENT_STATUS.md`, `PROJECT_PLAN.md`, every `src/` and `tests/` file, every
pre-existing document, configuration, fixture, dependency and Docker file are
byte-identical to the preflight state (§3.1 digests). No temporary file was
created, and none remains.

---

## 18. Git state

`EXECUTED`, read-only inspection only.

| Item | Value |
|---|---|
| Branch | `main` |
| HEAD | `161d869adaae90b30020cf42de218b287fb87f02` — **unchanged** |
| Staged | none |
| Modified (tracked) | `DEVELOPMENT_STATUS.md`, `PROJECT_PLAN.md` — pre-existing, untouched |
| Untracked | the four Phase 7 documents listed in §3, plus this report |
| Git writes performed | **none** — no stage, commit, push, pull, fetch, switch, reset, stash, clean, rebase, amend, branch creation or index operation |
| Reflog | untouched |

The working tree differs from preflight **only** by the presence of this report.

---

## 19. Explicit activities NOT performed

- **No implementation, remediation or refactor.** No source file edited.
- **No test or experiment executed** — no `pytest`, no harness, no probe, no timing run, no parameter sweep, no calibration, no optimization.
- **No threshold changed, proposed as a value, or defaulted.**
- **No configuration, fixture, dependency, Docker, migration or backend/frontend change.**
- **No camera, video, image, biometric sample, embedding or employee record accessed, produced or processed.**
- **No attendance, audit, journal, database, embedding store or file mutation.**
- **No liveness or production enablement; no enablement path created.**
- **No deployment or publication.**
- **No Git index/history operation and no implementation branch.**
- **No new finding created without evidence**, and no finding closed without evidence.
- **No security audit beyond the Phase 7 register** (deliberately bounded).
- **No authorization of the next checkpoint, calibration, human testing or production use.**

---

## 20. Reproducibility / evidence summary

**Environment.** Windows 10 19045; Intel Core i5-6300U @ 2.40 GHz, 4 logical CPUs;
project virtual-env interpreter `.venv/Scripts/python.exe` (Python 3.14.7,
pytest 9.1.1). The full suite requires this interpreter — the system `python`
lacks `argon2` (F-20).

**Commands actually run in this checkpoint** (`EXECUTED`, all read-only):

| Purpose | Command |
|---|---|
| Repository state | `pwd`; `git rev-parse --abbrev-ref HEAD`; `git rev-parse HEAD`; `git status --porcelain`; `git log --oneline -5` |
| Document inventory | `ls -la docs/`; glob `docs/PHASE7*` |
| Baseline digests | `md5sum` over the seven source/test files in §3.1 |
| Test-function counts | `grep -c "^def test_"` / `"    def test_"` over the four modules |
| Report-path collision check | `ls docs/PHASE7_4_4_FINDINGS_DISPOSITION_READINESS_GATE.md` |
| Enablement surface | `grep -rl "liveness" backend/ \| wc -l` → `0` |
| Source anchors | `grep -n` for `consume_live`, `_expire`, `_liveness_allows_attendance`, `_record_liveness_rejection`, `attendance.update`, `min_consistent_frames` |
| Documentation state | `sed -n '1,20p' README.md` |

**Evidence hierarchy used.** `SOURCE-VERIFIED` claims rest on the digests in
§3.1, so they describe the tree at HEAD. `REPORT-VERIFIED` claims rest on the
Phase 7 reports listed in §4.1. `HISTORICAL` claims (test results, timings,
in-loop evidence) come from P7.4.2/P7.4.3 and were **not** re-executed —
deliberately, because this checkpoint forbids test execution.

**Known limits of this report.** (i) No suite was run, so current pass/fail is
`HISTORICAL`; (ii) no measurement was taken, so no timing claim is refreshed;
(iii) AUD-06 reachability was established by reading the policy branch, not by
constructing a multi-face-required policy; (iv) no linter or type checker exists
in this repository, so static verification is `NOT ASSESSED`; (v) Phase 6 F4 was
referenced but not assessed.

**Claim boundary.** Nothing in this report is evidence of liveness accuracy,
FAR/FRR, PAD effectiveness, spoof resistance, calibration, real-camera FPS,
real-time capability or production readiness. Those remain **NOT MEASURED** and
**NOT AUTHORIZED**.

---

**End of report — P7.4.4 `COMPLETE WITH FINDINGS`.**
No next checkpoint is authorized.
