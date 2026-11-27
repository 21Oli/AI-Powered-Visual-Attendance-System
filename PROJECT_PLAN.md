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
PHASE 7 → Advanced liveness + optimization   ◻ UNLOCKED — NOT STARTED
```

**Current position: post-Phase-6 / pre-Phase-7.**

Phase 6 acceptance covers deployment scope only. It does not mean the application
is complete or production-ready. The accepted Phase 6 findings — two residual
sessions, logout replay not verified, one environment-coupled test failure,
attendance check-in/checkout lifecycle untested, biometric recognition unverified,
non-Admin runtime RBAC untested, and authenticated forged-`Origin` not re-tested —
are recorded in `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` and
`docs/PHASE6_DOCKER_DEPLOYMENT.md` §17, and are not repaired or reclassified by
this roadmap update.

### Phase 7 — Advanced Liveness + Optimization

**Status: UNLOCKED — NOT STARTED**

The original roadmap defines Phase 7 only by name. No detailed Phase 7 scope,
architecture, acceptance criteria or task list is established here, and no Phase 7
implementation is authorized. Phase 7 is unlocked. Detailed Phase 7 scope,
architecture, acceptance criteria, and implementation plan will be established in
a separate Phase 7 preflight and planning checkpoint before any code changes.

Intended checkpoint sequence:

```text
Phase 7 Preflight → Architecture/Scope Review → Implementation Plan
→ Explicit Authorization → Implementation
```

Do not begin Phase 7 without that authorization.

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
