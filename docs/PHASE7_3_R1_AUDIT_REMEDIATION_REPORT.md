# Phase 7.3-R1 — Audit Remediation Report

**Checkpoint:** P7.3-R1 — Source Audit Remediation
**Predecessor:** P7.3 Source Audit — `SOURCE AUDIT PASS WITH FINDINGS`
**Authorization:** limited implementation (AUD-01, AUD-02, AUD-03, AUD-05 only)
**Git:** read-only — no stage/commit/push/fetch/checkout/reset/stash
**Date:** 2026-11-28

---

## 1. Preflight baseline

| Item | Value |
|---|---|
| Branch / HEAD | `main` / `a5bc1299a86a34760829b82f8d906c14676677fd` (unchanged at the end) |
| Staged | none |
| Modified (tracked) | `DEVELOPMENT_STATUS.md`, `PROJECT_PLAN.md`, `README.md`, `src/config.py`, `src/integration_demo.py` |
| Untracked | `src/liveness.py`, three liveness test modules, five Phase 7 docs, `tools/benchmark_cv_pipeline.py`, `tmp/p7_1_benchmark/`, `tmp/p73_verify/` |
| Audit-baseline hashes | `src/liveness.py 040131db…`, `src/config.py 3d9b0d36…`, `src/integration_demo.py df4ba162…`, `tests/test_liveness.py 5de49314…`, `tests/test_liveness_integration.py bc4cd197…` — **all matched the audited source exactly** |

Stop-condition review: baseline established; no unexpected changes; the audited
source matched byte for byte; every remediation stayed inside the authorized files;
no test needs a camera, biometric data, a database or an attendance mutation; no
redesign of P7.2/P7.3 was required. **Preflight passed.**

Each finding was re-verified against the current source before editing (AUD-02
confirmed pre-existing at HEAD via `git show HEAD:src/integration_demo.py`).

---

## 2. AUD-02 — durable live-mode initialization

**Root cause (confirmed).** `run_live` bound the durable engine inside the
`config.durable` composition block, then unconditionally executed
`attendance = None` further down, immediately before the guard
`if verifier is not None and durable_service is None: attendance = AttendanceEngine()`.
In durable mode that guard is false, so the engine reference stayed `None` and the
frame branch's `elif ... attendance is None:` treated **every** accepted frame as
"blocked (sface.onnx missing)" — a false message, and no durable processing was
ever reachable. Present since the P2-5 composition (verified at HEAD), untested
because the existing live double yields zero frames.

**Contract established from existing source** (no invention): durable mode already
constructs exactly one engine, replays recovery into it, and wraps it in
`DurableAttendanceService`; that engine *is* the run's attendance authority. The
non-durable full chain constructs a fresh in-memory engine. There is no second
engine, no new storage path and no policy change.

**Repair** (`src/integration_demo.py`):
- `attendance = None` moved **above** the durable composition (a single binding for
  every path), with a comment explaining why it must not be cleared afterwards;
- the later unconditional reset was removed, so the existing guard keeps its
  meaning: *non-durable* mode binds a fresh engine, *durable* mode keeps the engine
  the durable service wraps.

Preserved: one attendance authority, cooldown authority, event schema, append-only
journal, database/audit boundaries, operator checkout, no parallel authority.

**Evidence:** `tests/test_liveness_live_wiring.py::test_durable_mode_processes_only_after_liveness`
now reaches the durable branch exactly once, prints `event_created`, never prints
`blocked (sface.onnx missing)`, and leaves **no journal file on disk** (the
transfer double returns a real engine decision and performs no persistence).
The pre-existing durable live tests still pass (they never drive a frame).

---

## 3. AUD-03 — `durable_outcome` state safety

**Repair** (`src/integration_demo.py`): `durable_outcome = None` is assigned at the
top of every frame iteration, and the follow-up report is guarded by
`durable_outcome is not None and …` instead of `durable_service is not None and …`.

This makes the value per-frame by construction: unreadable before assignment,
impossible to inherit from an earlier frame, and unaffected by a withheld or failed
frame. No refactor of the loop.

**Regression test:** `test_withheld_frame_does_not_report_a_previous_durable_outcome`
drives five frames — a LIVE frame that reports `durable: persisted`, then a frame
whose observation is invalid and whose attendance is withheld. It asserts the
durable service was called **once**, that exactly **one** `durable: persisted`
line exists (a stale value would print a second), and that the withheld line is
present. Without the repair this test fails with `UnboundLocalError` (the path
AUD-02 previously made unreachable) or a duplicated durable line.

---

## 4. AUD-01 — actual `run_live()` wiring tests

New module `tests/test_liveness_live_wiring.py` (10 tests) drives the **real**
`run_live` orchestrator. Doubles replace only external boundaries: camera
(`src.camera.CameraService`), detector and quality assessor (module names in
`integration_demo`), embedder, embedding storage, recognizer, attendance engine
(subclassed — real behaviour, recorded calls), and the durable service (recorded;
returns the real engine's decision). The liveness service is a transparent spy
subclass (records `observe`/`consume_live`, delegates); the temporal verifier,
attendance engine logic and durable composition are real. Frames are zero-filled
arrays; the identity is the synthetic constant `EMP-AUD01`; settings point at
`tmp_path`.

| Case | Test | Asserted evidence |
|---|---|---|
| 1 disabled | `test_liveness_disabled_never_constructs_the_stage` | constructing `LivenessService` raises; 1 attendance update; `"liveness"` absent from output |
| 2 LIVE | `test_live_is_consumed_once_and_authorizes_one_update` | 4 observations, `consumes == [True]`, 1 update, exactly one `event_created`, frame 3 withheld |
| 3 SPOOF | `test_spoof_withholds_and_never_calls_attendance` | no consume, 0 updates, `spoof (static_sequence)` |
| 4 UNKNOWN | `test_unknown_withholds_attendance` | no consume, 0 updates, `unknown (landmarks_missing)` |
| 5 invalid observation | `test_invalid_observation_cannot_reuse_the_previous_live` | consume list `[True]`, 1 update, frame 5 VERIFIED-but-withheld |
| 6 recognition failure | `test_recognition_failure_withholds_and_never_reuses_identity` | 0 updates, `identity_ambiguous` |
| 7 track change | `test_track_change_withholds_until_a_new_window_passes` | `track_broken`, withheld, exactly one update from the new window |
| 8 durable LIVE | `test_durable_mode_processes_only_after_liveness` | 1 durable call, no "blocked" line, no journal file |
| 8b durable SPOOF | `test_durable_spoof_never_calls_the_durable_service` | 0 durable calls, no journal file |
| AUD-03 | `test_withheld_frame_does_not_report_a_previous_durable_outcome` | 1 durable call, 1 durable line |

Frames are timestamped by a shared fake monotonic clock advanced by the camera
double (0.1 s per frame), so window spans and TTLs are deterministic. The frame
branch is exercised end-to-end: detection policy → quality → crop → recognition →
liveness → verifier → gate → attendance/durable.

**Limitations:** the harness substitutes components rather than running ONNX
inference, so it proves *wiring and ordering*, not detector/recognizer accuracy;
a real camera is never opened by design.

---

## 5. AUD-05 — boundary coverage

16 new tests in `tests/test_liveness.py` (58 → 74). Values are exactly
representable (halves, quarters, `0.1 × k` products, and `1 / 120`, the identical
float the implementation computes), so no approximate assertion is needed.

| Boundary | Test | Semantics verified |
|---|---|---|
| min observation count, exactly | `test_minimum_observation_count_exactly_met_decides` | `count == min` decides (`LIVE`) |
| min count, one below | `test_minimum_observation_count_one_below_never_decides` | still `COLLECTING` |
| min span, exactly | `test_minimum_span_exactly_met_decides` | `span == min` decides |
| min span, one step below | `test_minimum_span_one_step_below_never_decides` | no decision |
| max frame gap, exactly | `test_maximum_frame_gap_exactly_met_is_accepted` | equality accepted (exclusive check) |
| max gap, exceeded by 1e-6 | `test_maximum_frame_gap_exceeded_by_a_tiny_step_is_rejected` | `frame_gap_exceeded` |
| max window, exactly | `test_maximum_window_duration_exactly_met_is_accepted` | equality accepted, still `LIVE` |
| max window, exceeded | `test_maximum_window_duration_exceeded_times_out` | `window_timeout` |
| min rate, exactly | `test_minimum_observation_rate_exactly_met_is_accepted` | 2.0 Hz accepted |
| min rate, just below | `test_minimum_observation_rate_just_below_is_rejected` | `observation_rate_low` |
| static floor, exactly | `test_static_ratio_floor_exactly_met_is_live_not_spoof` | strict `<` ⇒ `LIVE` at equality |
| displacement just below floor | `test_displacement_just_below_the_static_floor_is_spoof` | `SPOOF` |
| LIVE TTL, exactly | `test_live_ttl_exactly_at_the_boundary_remains_consumable` | consumable at equality |
| LIVE TTL, beyond | `test_live_ttl_just_beyond_the_boundary_expires` | expired, `consume_live() is False` |
| non-finite timestamps | `test_every_non_finite_timestamp_is_rejected` | `±inf`, `nan` raise `LivenessInputError` |
| timestamp regression | `test_timestamp_regression_boundary_is_strictly_backwards` | equal coalesced, backwards rejected |

Inclusive/exclusive summary: `count >= min`, `span >= min`, `gap <= max`,
`span <= max`, `rate >= min` are inclusive; timeout and gap-exceeded are strictly
greater-than; staticness is strictly less-than (equality is `LIVE`, i.e. a
boundary case never manufactures a `SPOOF`). Pre-existing coverage retained for
clock failure at decision time and at consumption.

**AUD-04 corrected** (it made this coverage misleading): the
`test_window_uses_seconds_not_frame_counts` "slow" branch now feeds the same four
frames but requires a 0.6 s span, and asserts **no** decision plus four retained
observations — the docstring now describes exactly what is tested.

---

## 6. Files modified

| File | Change |
|---|---|
| `src/integration_demo.py` | AUD-02 (single `attendance` binding before the durable composition) and AUD-03 (per-frame `durable_outcome`, guarded report) |
| `tests/test_liveness.py` | AUD-05 boundary suite (+16) and the AUD-04 correction |
| `tests/test_liveness_live_wiring.py` | **new** — AUD-01 (10 real-loop tests) |
| `docs/PHASE7_3_R1_AUDIT_REMEDIATION_REPORT.md` | **new** — this report |
| `DEVELOPMENT_STATUS.md` | P7.3-R1 status; phase-table cell corrected (AUD-07) |
| `PROJECT_PLAN.md` | P7.3-R1 status and sequence |

Unchanged: `src/liveness.py`, `src/config.py` (hashes identical to the audited
baseline — no threshold, contract or architecture change), `src/attendance.py`,
`src/temporal_verification.py`, `src/face_recognition.py`, `requirements.txt`,
`.env`, Docker/migrations/frontend, and every existing test module other than
`tests/test_liveness.py`.

---

## 7. Tests executed and results

| Command (summary) | Result |
|---|---|
| `pytest tests/test_liveness.py tests/test_liveness_live_wiring.py tests/test_liveness_integration.py -q` | **109 passed** (74 + 10 + 25) |
| `pytest` over liveness, temporal verification, attendance engine/persistence/recovery/store, integration demo, run-demo CLI, durable live mode, config | **686 passed in 23.45 s** |
| `py_compile` on all three changed/added Python files | exit 0 |

## 8. Full offline suite

`.venv/Scripts/python.exe -m pytest -q` (run in background, log
`tmp/p73_r1_full_suite.log`):

**1 failed, 4250 passed, 43 skipped in 303.10 s** — the only failure is the known,
pre-existing, environment-coupled **Phase 6 F3** test
`tests/test_provision_negative_schema_cases.py::test_cli_refuses_a_wrong_target_before_connecting`
(`target_forbidden_database` vs `target_database_mismatch`, because the workspace
`.env` names a forbidden database). Identical to the P7.3 and audit baselines; not
caused, concealed or repaired here. Passing count rose 4224 → 4250, exactly the
26 new tests.

---

## 9. Static checks

| Check | Result |
|---|---|
| `py_compile` (changed files) | **pass** (exit 0) |
| `git diff --check` | **pass** (exit 0, no whitespace errors) |
| Lint | **not available** — no linter configured in this repository |
| Type check | **not available** — no type checker configured |

---

## 10. Integrity verification

- HEAD `a5bc1299…` unchanged; **nothing staged**; no Git write of any kind.
- No attendance journal and no audit journal changed; no database access; no migration.
- `data/embeddings` mtimes unchanged (Oct 22); `models/*.onnx` unchanged; `.env`
  unchanged (Nov 25); `data/attendance` still absent.
- No camera accessed, no image or biometric sample read or produced, no
  calibration or threshold experiment, no optimization.
- No dependency, Docker or configuration-file change.

---

## 11. Remaining findings

| ID | Status after R1 |
|---|---|
| AUD-01 | **CLOSED** — real `run_live` wiring covered (10 tests) |
| AUD-02 | **CLOSED** — durable live attendance authority restored and exercised |
| AUD-03 | **CLOSED** — per-frame outcome + regression test |
| AUD-04 | **CLOSED** — misleading test corrected |
| AUD-05 | **CLOSED** — 16 boundary tests, both sides |
| AUD-06 | **OPEN** — a face-count-policy rejection with one detection is still labelled `quality_rejected`; cosmetic reason-code accuracy only, no decision effect. |
| AUD-07 | **CLOSED** — `DEVELOPMENT_STATUS.md` phase table reconciled with the checklist. |
| AUD-08 | **OPEN, unchanged** — TTL uses `>` and a stalled injected clock does not expire an unconsumed `LIVE`; single-use consumption bounds it and production uses `time.monotonic`. Per the checkpoint brief this was **not** modified; no proposal is made here. |
| AUD-09 | **OPEN** — per-instance `track_id` compared as an int (unreachable with one service). |
| AUD-10 | **OPEN** — identity rule inert when a caller omits recognition status (documented contract). |
| AUD-11–16 | **OPEN as recorded** — accepted trade-offs, evidence caveats and conventions; none is a defect affecting authorization. |

No CRITICAL or HIGH finding exists, before or after this checkpoint.

---

## 12. Explicit limitations

- The `run_live` harness substitutes detection/recognition/quality, so it verifies
  orchestration, ordering and gating — **not** CV accuracy or real-frame behaviour.
- Durable tests exercise the composition with a double service: the durable
  *contract* (call ordering, gating, no persistence) is verified, the journal I/O
  itself is covered by the existing durable smoke/live tests.
- No camera, no consented biometric data, no liveness calibration: FAR/FRR,
  spoof-resistance and fps satisfiability remain unmeasured (P7.4).
- Lint and type checking remain unavailable; no tooling was added.
- The liveness stage is still **disabled by default** and **uncalibrated**; this
  checkpoint does not make it usable.

---

## 13. Checkpoint recommendation

**`P7.3-R1 COMPLETE — ACCEPTED WITH FINDINGS`**

All four authorized findings are repaired and regression-tested, the two MEDIUM
audit gaps are closed, every preservation requirement holds (single attendance
authority, unchanged schema/journal/cooldown/operator path, fail-closed gate,
single-use `LIVE`, disabled by default), and the only test failure in the full
suite is the documented pre-existing Phase 6 F3 environment case. The residual
items are the audit's already-recorded low-severity findings (AUD-06, AUD-08–16),
which do not affect authorization and were deliberately left unchanged.
