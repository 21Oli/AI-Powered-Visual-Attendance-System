# PROJECT_PLAN.md

Roadmap and intended architecture for the AI-Powered Visual Attendance
System. This file describes the *plan*; for what is actually implemented,
see [DEVELOPMENT_STATUS.md](DEVELOPMENT_STATUS.md).

## Development philosophy

```text
ONE STEP → IMPLEMENT → RUN → VERIFY → FIX → DOCUMENT → COMMIT → APPROVAL → NEXT STEP
```

Rules:

1. One step at a time — never implement multiple roadmap steps together.
2. Inspect before modifying.
3. Do not guess: stop and ask when an architectural decision is unclear.
4. Preserve working code.
5. No hidden changes: report every file created or modified.
6. Test every step with an explicit verification procedure.
7. Documentation follows implementation — never claim unimplemented work.
8. Local commits only; the repository owner alone pushes to GitHub.

## Core architectural principle

Identity, Recognition, and Attendance are three separate components:

* **Identity** — who is this person? (enrollment, face samples, embeddings)
* **Recognition** — how confident are we that a detected face belongs to
  that person?
* **Attendance** — should this recognition create an attendance event?

Pipeline:

```text
Camera → Face Detection → Face Quality → Recognition → Confidence
       → Temporal Verification → Attendance Decision → Attendance Event
```

A face being recognized does NOT automatically mean attendance is recorded.

## Phase 1 — Computer Vision Core

```text
01. Project structure & environment            ✅ complete
02. Configuration & constants                  ✅ complete
03. Employee data model                        ✅ complete
04. Live camera service                        ✅ complete
05. Face detection                             ✅ complete
06. Face quality assessment                    ✅ complete
07. Multi-image face enrollment                ✅ complete
08. Face embedding generation                  ✅ complete
09. Embedding storage                          ✅ complete
10. Face recognition                           ✅ complete
11. Temporal / multi-frame verification        ✅ complete
12. Unknown-face handling                      ✅ complete
13. Attendance event engine                    ✅ complete
14. Testing & evaluation                       ◐ software regression
                                               green; empirical CV eval
                                               BLOCKED (missing artifacts)
15. Phase 1 integration demo                   ◐ integration &
                                               smoke tests green;
                                               real-camera demo not
                                               run; empirical CV eval
                                               BLOCKED (Step 14
                                               limitation stands)
```

(Completion markers are updated only after a step is verified. See
DEVELOPMENT_STATUS.md for details.)

## Later phases — roadmap status (updated 2026-11-27)

```text
PHASE 2 → Attendance/business rules          ✅ complete
PHASE 3 → PostgreSQL + FastAPI               ✅ complete
PHASE 4 → Web dashboard                      ✅ complete (P4.9 acceptance)
PHASE 5 → Security / RBAC / audit            ✅ complete — owner-accepted
                                             2026-11-20 with disclosed
                                             limitations (real-PostgreSQL
                                             Tier-2 concurrency BLOCKED)
PHASE 6 → Docker / deployment                ✅ COMPLETE — ACCEPTED WITH
                                             FINDINGS (2026-11-27)
PHASE 7 → Advanced liveness + optimization   ◐ IN PROGRESS — P7.1 + P7.2
                                             accepted with findings; P7.3
                                             implemented, AWAITING REVIEW
                                             (uncalibrated, stage off by
                                             default); no optimization
```

**Current position: Phase 7 in progress. The liveness stage exists in code and is
tested, but it is disabled by default because no liveness threshold has a
validated value, and no optimization exists.**

Phase 6 acceptance covers deployment scope only. It does not mean the application
is complete or production-ready. The accepted Phase 6 findings — two residual
sessions, logout replay not verified, one environment-coupled test failure,
attendance check-in/checkout lifecycle untested, biometric recognition unverified,
non-Admin runtime RBAC untested, and authenticated forged-`Origin` not re-tested —
are recorded in `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` and
`docs/PHASE6_DOCKER_DEPLOYMENT.md` §17, and are not repaired or reclassified by
this roadmap update.

### Phase 7 — Advanced Liveness + Optimization

**Status: IN PROGRESS — the basic liveness component is implemented (P7.3),
source-audited and remediated (P7.3-R1), uncalibrated and disabled by default; no
optimization exists.**

The pre-Phase-7 planning checkpoint is **complete**: the current pipeline, the
absent liveness capability, the optimization candidates and a proposed
six-subphase plan are recorded in
[docs/PHASE7_ADVANCED_LIVENESS_OPTIMIZATION_PLAN.md](docs/PHASE7_ADVANCED_LIVENESS_OPTIMIZATION_PLAN.md).
That document is a **proposal**; it authorizes nothing.

Completed so far, both reviewable and neither changing runtime behaviour:

- **P7.1 — CV baseline measurement: COMPLETE — ACCEPTED WITH FINDINGS.**
  [docs/PHASE7_1_CV_BASELINE_REPORT.md](docs/PHASE7_1_CV_BASELINE_REPORT.md);
  harness `tools/benchmark_cv_pipeline.py`. Measured p50: YuNet detection 141 ms
  at 1280×720 (35–42 ms at 640×360), SFace embedding 41 ms, `recognize()` 42 / 69 /
  361 ms at N = 1 / 10 / 100, quality 0.6–0.9 ms, end-to-end 48–51 ms per frame
  excluding detection (~20 fps at N = 1). Accuracy was **not** measured.
- **P7.2 — Liveness architecture and decision contract: COMPLETE — AWAITING
  OWNER REVIEW.**
  [docs/PHASE7_2_LIVENESS_ARCHITECTURE.md](docs/PHASE7_2_LIVENESS_ARCHITECTURE.md):
  verified pipeline map, threat model, A1–A5 evaluation, recommended interleaved
  ordering, three-outcome `LIVE`/`SPOOF`/`UNKNOWN` fail-closed contract, fps-
  independent temporal window, state machine, identity binding, reset rules,
  integration API, privacy/security requirements, performance budget, threshold
  table (all values TBD), attack coverage matrix and test strategy. Design only.
- **P7.3 — Basic liveness implementation: COMPLETE — AWAITING INDEPENDENT
  REVIEW.**
  [docs/PHASE7_3_LIVENESS_IMPLEMENTATION_REPORT.md](docs/PHASE7_3_LIVENESS_IMPLEMENTATION_REPORT.md):
  `src/liveness.py` (three outcomes, fps-independent window, geometric identity
  and track binding, single-use `LIVE`, fail-closed resets, 19 reason codes),
  `LivenessConfig` with **no defaults**, opt-in pipeline wiring, 83 new tests.
  Every threshold remains `TBD` (P7.2 §15), so the stage runs only when a caller
  supplies a reviewed configuration; the pipeline default is off.
- **P7.3-R1 — Source-audit remediation: COMPLETE — ACCEPTED WITH FINDINGS.**
  [docs/PHASE7_3_R1_AUDIT_REMEDIATION_REPORT.md](docs/PHASE7_3_R1_AUDIT_REMEDIATION_REPORT.md):
  repairs the two MEDIUM audit findings (durable live-mode initialization;
  per-frame durable outcome) and adds real-`run_live` wiring tests plus temporal
  boundary tests. No threshold, schema, storage format or attendance policy
  changed; the stage remains disabled by default.

No optimization (O1–O7 — caching, detection-resolution reduction, frame
sampling, threading) has been implemented or authorized.

No Phase 7 implementation, test, source change or optimization has been
performed. Implementation (P7.3) requires the owner's explicit review of the P7.2
architecture and a separate authorization.

Checkpoint sequence, current position marked:

```text
Phase 7 Preflight → Architecture/Scope Review → Implementation Plan   ✅ complete
→ P7.1 Baseline Measurement                                           ✅ complete
→ P7.2 Liveness Architecture (design only)                          ✅ complete
→ P7.2 Review & Acceptance                                          ✅ accepted
→ P7.3 Liveness Implementation                                      ✅ complete
→ P7.3 Source Audit (read-only)                        ✅ pass with findings
→ P7.3-R1 Audit Remediation                                        ✅ complete
→ P7.3 Sign-off + P7.2a Threshold Calibration Design                  ◻ next
→ P7.4–P7.6 Validation, Optimization, Integration                     ◻ not authorized
```

Do not begin P7.4 validation, and do not begin any optimization (O1–O7),
without explicit authorization. Liveness must not be enabled with invented
thresholds.

## Intended repository structure

```text
visual-attendance/
├── README.md  PROJECT_PLAN.md  DEVELOPMENT_STATUS.md
├── ARCHITECTURE.md  CHANGELOG.md  LICENSE
├── requirements.txt  .env.example  .gitignore
├── notebooks/            # experimentation & demonstration
├── src/                  # reusable production code
│   ├── config.py         # Step 02
│   ├── employee.py       # Step 03
│   ├── camera.py         # Step 04
│   ├── face_detection.py # Step 05
│   ├── quality.py        # Step 06 (implemented)
│   ├── enrollment.py     # Step 07
│   ├── embeddings.py     # Step 08 (implemented as face_embedding.py)
│   ├── embedding_storage.py # Step 09
│   ├── recognition.py    # Step 10 (implemented as face_recognition.py)
│   ├── verification.py   # Step 11 (implemented as temporal_verification.py)
│   ├── unknown_faces.py  # Step 12 (implemented as unknown_face_handler.py)
│   └── attendance.py     # Step 13
├── data/                 # employees, face_samples, embeddings, logs
├── models/  tests/  reports/  docs/
```

Stable logic moves gradually from notebooks into `src/`.
