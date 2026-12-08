# Documentation Index

Starting point for the documentation in this repository. Each entry names what the document
contains and how it should be read. Current guidance and checkpoint evidence are catalogued
below; evaluation artifacts under [`../reports/`](../reports/) and scratch runs under
`tmp/` are referenced where relevant but are not catalogued individually.

**How to read the labels**

| Label | Meaning |
|---|---|
| **Current** | Guidance that describes the system as it is now. Update it when behaviour changes. |
| **Evidence** | A record of what a checkpoint executed or measured. Scoped to that moment. |
| **Historical** | Preserved for traceability. Superseded as guidance; not rewritten. |
| **Authoritative** | The single source of truth for its subject. |

**Phase status is dated, not live.** The phase-status prose in
[`../README.md`](../README.md) (and in [`../DEVELOPMENT_STATUS.md`](../DEVELOPMENT_STATUS.md))
describes the checkpoint that last wrote it; it is not updated by every acceptance. The
newest status block in the [owner acceptance ledger](PHASE_OWNER_ACCEPTANCE_LEDGER.md) is
the authoritative statement of which checkpoints are accepted, and every earlier status
line is preserved rather than rewritten.

Nothing here is a claim that the project is production-ready. The authoritative statement
of what is open, unverified or limited is
[`CONFIGURATION_AND_LIMITATIONS.md`](CONFIGURATION_AND_LIMITATIONS.md) §9 and §10 and the
[owner acceptance ledger](PHASE_OWNER_ACCEPTANCE_LEDGER.md).

---

## A. Current user and developer guidance

| Document | Contents | Label |
|---|---|---|
| [`../README.md`](../README.md) | Project overview, checkpoint-dated phase status (the ledger's newest status block is authoritative), security corrections, container deployment notes, project-memory pointers. | **Current** |
| [`../CONTRIBUTING.md`](../CONTRIBUTING.md) | Contributor guidance: architecture and layout, setup, test/lint/typecheck/build commands, security and privacy invariants, documentation duties, verification evidence and the owner-controlled Git workflow. | **Current** — developer and contributor guidance |
| [`../ARCHITECTURE.md`](../ARCHITECTURE.md) | Technical architecture: layers, components, data flow and recorded decisions. The decision log runs D1–D34 and stops at Phase 5 P5.6, so it records no Phase 6–8 decisions: read it as foundational material and use [`API_REFERENCE.md`](API_REFERENCE.md), [`CONFIGURATION_AND_LIMITATIONS.md`](CONFIGURATION_AND_LIMITATIONS.md), [`OPERATIONS_RUNBOOK.md`](OPERATIONS_RUNBOOK.md) and the Phase 6–8 evidence documents for current behaviour. | **Current** — foundational, incomplete after Phase 5 P5.6 (open finding **DOC-12**) |
| [`../DB_DESIGN.md`](../DB_DESIGN.md) | Database design: tables, keys, constraints and the migration catalog, including the V002 `app_user` and `user_session` tables (§12). Its title still scopes it to the Phase 3 Step 1.5a planning record: read it as foundational material and use [`API_REFERENCE.md`](API_REFERENCE.md) and [`CONFIGURATION_AND_LIMITATIONS.md`](CONFIGURATION_AND_LIMITATIONS.md) for current behaviour. | **Current** — foundational, title and scope incomplete after later phases (open finding **DOC-17**) |
| [`../DEVELOPMENT_STATUS.md`](../DEVELOPMENT_STATUS.md) | What is actually done, in progress or blocked, with the open findings and limitations. | **Current** |
| [`../CHANGELOG.md`](../CHANGELOG.md) | The change record: implemented changes per checkpoint, newest first. It records what was done — not what is planned, in progress or accepted; acceptance is the ledger's subject. | **Current** — change record |
| [`../frontend/README.md`](../frontend/README.md) | Dashboard setup, the same-origin BFF (`/api/v1/backend/...`, `/api/v1/auth/...`), the 11-rule allowlist, session-cookie and role-aware UI rules. | **Current** |
| [`API_REFERENCE.md`](API_REFERENCE.md) | The backend HTTP contract as implemented: 15 routes, authentication, authorization, payloads, error codes, Origin rules, audit behaviour, limitations. | **Current**, **Authoritative** for the API |
| [`CONFIGURATION_AND_LIMITATIONS.md`](CONFIGURATION_AND_LIMITATIONS.md) | Every environment variable with source-verified defaults and failure behaviour, session constants, trusted origins, CSRF status, and the findings register. | **Current**, **Authoritative** for configuration and limitations |
| [`OPERATIONS_RUNBOOK.md`](OPERATIONS_RUNBOOK.md) | Operating a single-host deployment: prerequisites, start/stop, migrations, audit rotation, backup/restore, troubleshooting, checklists. | **Current**, **Authoritative** for operations |
| [`TROUBLESHOOTING.md`](TROUBLESHOOTING.md) | Diagnosing common symptoms safely: startup, configuration, database and migrations, authentication and authorization, BFF proxy, attendance and employee errors, audit and archive problems, backup and recovery, test workflow, escalation criteria. | **Current** — operational guidance |

---

## B. Architecture and design records

| Document | Contents | Label |
|---|---|---|
| [`../PROJECT_PLAN.md`](../PROJECT_PLAN.md) | Roadmap and intended architecture. Intent, not implemented behaviour. | **Historical** for status; see **Current** guidance above |
| [`AUDIT_JOURNAL_DESIGN.md`](AUDIT_JOURNAL_DESIGN.md) | The audit journal: record schema, intent/result correlation, hash chaining, rotation and verification model. | **Current** design of record |
| [`PHASE6_DOCKER_DEPLOYMENT.md`](PHASE6_DOCKER_DEPLOYMENT.md) | Container topology, networks, volumes, environment wiring, migration procedure and the §13.3/§17 runtime validation record. | **Current** for deployment design |
| [`S8_CONTRACT_V1_2.md`](S8_CONTRACT_V1_2.md) | The v1.2 contract definition used by the schema/contract checks. | **Current** contract |
| [`S7_MILESTONE_E_READINESS.md`](S7_MILESTONE_E_READINESS.md) | Milestone E readiness assessment. | **Historical** |
| [`YUNET_MODEL.md`](YUNET_MODEL.md) | Face-detection model provenance, verification and usage. | **Current** for the model artifact |
| [`PHASE4_DASHBOARD_PROPOSAL.md`](PHASE4_DASHBOARD_PROPOSAL.md) | The original dashboard proposal. | **Historical** |
| [`PHASE4_IMPLEMENTATION_PLAN.md`](PHASE4_IMPLEMENTATION_PLAN.md) | Phase 4 implementation plan. | **Historical** |
| [`PHASE5_IMPLEMENTATION_PLAN.md`](PHASE5_IMPLEMENTATION_PLAN.md) | Phase 5 implementation plan. | **Historical** |
| [`PHASE7_ADVANCED_LIVENESS_OPTIMIZATION_PLAN.md`](PHASE7_ADVANCED_LIVENESS_OPTIMIZATION_PLAN.md) | Phase 7 liveness/optimization plan. | **Historical** |
| [`PHASE7_2_LIVENESS_ARCHITECTURE.md`](PHASE7_2_LIVENESS_ARCHITECTURE.md) | Liveness stage architecture. | **Current** design of record (stage disabled by default) |
| [`PHASE7_2A_THRESHOLD_CALIBRATION_DESIGN.md`](PHASE7_2A_THRESHOLD_CALIBRATION_DESIGN.md) | Threshold-calibration design. Calibration itself remains unperformed. | **Current** design, calibration `INCONCLUSIVE` |
| [`PHASE7_4_10A_ELIGIBILITY_AUTHORITY_DECISION_RECORD.md`](PHASE7_4_10A_ELIGIBILITY_AUTHORITY_DECISION_RECORD.md) | Decision record for the recognition-eligibility authority. | **Current** decision record |
| [`PHASE7_4_10B_OWNER_DECISION_RESOLUTION_REPORT.md`](PHASE7_4_10B_OWNER_DECISION_RESOLUTION_REPORT.md) | Owner resolution of that decision. | **Historical** (decision history) |
| [`PHASE7_4_10C_MIDRUN_ELIGIBILITY_FAILURE_POLICY_CLOSURE.md`](PHASE7_4_10C_MIDRUN_ELIGIBILITY_FAILURE_POLICY_CLOSURE.md) | Closure of the mid-run eligibility-failure policy. | **Historical** (decision history) |

---

## C. Phase acceptance and validation evidence

Every report below is scoped to its checkpoint. Test counts in them are checkpoint
evidence, **not** the current size of any suite.

### Phase 8 (current)

| Document | Contents | Label |
|---|---|---|
| [`P8_1_FULL_SYSTEM_INTEGRATION_VALIDATION_REPORT.md`](P8_1_FULL_SYSTEM_INTEGRATION_VALIDATION_REPORT.md) | Full-system integration validation; 948 backend / 641 frontend test executions and 5 harness runs at baseline `e7ffd1a`. | **Evidence** — accepted with findings (2026-12-02) |
| [`P8_2_SECURITY_AND_RELIABILITY_ACCEPTANCE_REPORT.md`](P8_2_SECURITY_AND_RELIABILITY_ACCEPTANCE_REPORT.md) | Security and reliability acceptance: 2,574 backend executions (2,569 passed, 5 skipped), 111 frontend tests, CORS probe, fail-closed audit traceability. | **Evidence** — accepted with findings (2026-12-02) |
| [`P8_3_CLEAN_DEPLOYMENT_AND_RECOVERY_REPORT.md`](P8_3_CLEAN_DEPLOYMENT_AND_RECOVERY_REPORT.md) | Clean-deployment and recovery validation: 70 assertions (config, synthetic, recovery, startup), database serving `NOT TESTED`. | **Evidence** — accepted with findings (2026-12-02) |
| [`P8_4_1_DOCUMENTATION_AUDIT_REPORT.md`](P8_4_1_DOCUMENTATION_AUDIT_REPORT.md) | Documentation inventory and audit; findings **DOC-01–DOC-18** with severities. | **Evidence** — accepted with findings (2026-12-07); findings **OPEN** |
| [`P8_4_8_FINAL_DOCUMENTATION_CONSISTENCY_AUDIT_REPORT.md`](P8_4_8_FINAL_DOCUMENTATION_CONSISTENCY_AUDIT_REPORT.md) | Final documentation consistency and release readiness audit: 8 new findings (2 Medium, 4 Low, 2 Informational), every existing finding retained, documentation readiness separated from software and deployment readiness. | **Evidence** — execution complete, **PENDING OWNER ACCEPTANCE** (2026-12-07) |
| [`PHASE_OWNER_ACCEPTANCE_LEDGER.md`](PHASE_OWNER_ACCEPTANCE_LEDGER.md) | Owner decisions only: Phase 5, Phase 6 (F1–F7), Phase 8 checkpoints, and the limitations retained with each acceptance. | **Authoritative** acceptance record |

### Phase 7

| Document | Contents | Label |
|---|---|---|
| [`PHASE7_1_CV_BASELINE_REPORT.md`](PHASE7_1_CV_BASELINE_REPORT.md) | Computer-vision baseline measurements. | **Evidence** |
| [`PHASE7_3_LIVENESS_IMPLEMENTATION_REPORT.md`](PHASE7_3_LIVENESS_IMPLEMENTATION_REPORT.md) | Basic-liveness implementation report. | **Evidence** |
| [`PHASE7_3_SOURCE_AUDIT_REPORT.md`](PHASE7_3_SOURCE_AUDIT_REPORT.md) | Source audit of the liveness stage. | **Evidence** |
| [`PHASE7_3_R1_AUDIT_REMEDIATION_REPORT.md`](PHASE7_3_R1_AUDIT_REMEDIATION_REPORT.md) | Remediation of that audit. | **Evidence** |
| [`PHASE7_4_1_LIVENESS_VALIDATION_PLAN.md`](PHASE7_4_1_LIVENESS_VALIDATION_PLAN.md) | Liveness validation plan. | **Historical** plan |
| [`PHASE7_4_2_SYNTHETIC_CONTRACT_VALIDATION_REPORT.md`](PHASE7_4_2_SYNTHETIC_CONTRACT_VALIDATION_REPORT.md) | Synthetic contract validation. | **Evidence** |
| [`PHASE7_4_3_IN_LOOP_PERFORMANCE_FAILURE_PATH_REPORT.md`](PHASE7_4_3_IN_LOOP_PERFORMANCE_FAILURE_PATH_REPORT.md) | In-loop performance and failure-path evidence. | **Evidence** |
| [`PHASE7_4_4_FINDINGS_DISPOSITION_READINESS_GATE.md`](PHASE7_4_4_FINDINGS_DISPOSITION_READINESS_GATE.md) | Findings disposition and readiness gate. | **Evidence** |
| [`PHASE7_4_5_BOUNDED_FINDINGS_REMEDIATION_REPORT.md`](PHASE7_4_5_BOUNDED_FINDINGS_REMEDIATION_REPORT.md) | Bounded findings remediation. | **Evidence** |
| [`PHASE7_4_6_TIMING_POLICY_CALIBRATION_PROTOCOL_APPROVAL.md`](PHASE7_4_6_TIMING_POLICY_CALIBRATION_PROTOCOL_APPROVAL.md) | Timing-policy calibration protocol approval. | **Historical** approval |
| [`PHASE7_4_7_FRAME_PERIOD_RECOGNITION_COST_MEASUREMENT_REPORT.md`](PHASE7_4_7_FRAME_PERIOD_RECOGNITION_COST_MEASUREMENT_REPORT.md) | Frame-period recognition cost measurement. | **Evidence** |
| [`PHASE7_4_8_RECOGNITION_STORAGE_PATH_COST_REVIEW.md`](PHASE7_4_8_RECOGNITION_STORAGE_PATH_COST_REVIEW.md) | Recognition storage-path cost review. | **Evidence** |
| [`PHASE7_4_9_RECOGNITION_ELIGIBILITY_AUTHORITY_REVIEW.md`](PHASE7_4_9_RECOGNITION_ELIGIBILITY_AUTHORITY_REVIEW.md) | Recognition-eligibility authority review. | **Evidence** |
| [`PHASE7_4_10_RECOGNITION_ELIGIBILITY_REMEDIATION_DESIGN.md`](PHASE7_4_10_RECOGNITION_ELIGIBILITY_REMEDIATION_DESIGN.md) | Remediation design for the eligibility authority. | **Historical** design |
| [`PHASE7_4_11_RECOGNITION_ELIGIBILITY_REMEDIATION_IMPLEMENTATION_REPORT.md`](PHASE7_4_11_RECOGNITION_ELIGIBILITY_REMEDIATION_IMPLEMENTATION_REPORT.md) | Implementation of that remediation. | **Evidence** |
| [`PHASE7_4_12_ELIGIBILITY_SOURCE_AUDIT_TIMEOUT_SAFETY_REPORT.md`](PHASE7_4_12_ELIGIBILITY_SOURCE_AUDIT_TIMEOUT_SAFETY_REPORT.md) | Eligibility source audit: timeout safety. | **Evidence** |
| [`PHASE7_4_13_ELIGIBILITY_FAILURE_RECOVERY_BOUNDED_EXECUTION_REMEDIATION_REPORT.md`](PHASE7_4_13_ELIGIBILITY_FAILURE_RECOVERY_BOUNDED_EXECUTION_REMEDIATION_REPORT.md) | Eligibility failure recovery and bounded execution. | **Evidence** |
| [`PHASE7_4_14_POSTGRES_TIMEOUT_CONNECTION_LIFECYCLE_VALIDATION_REPORT.md`](PHASE7_4_14_POSTGRES_TIMEOUT_CONNECTION_LIFECYCLE_VALIDATION_REPORT.md) | PostgreSQL timeout / connection lifecycle validation. | **Evidence** |
| [`PHASE7_4_14R_POSTGRES_LIFECYCLE_REVALIDATION_REPORT.md`](PHASE7_4_14R_POSTGRES_LIFECYCLE_REVALIDATION_REPORT.md) | Revalidation of that lifecycle work. | **Evidence** |
| [`PHASE7_4_15_OPEN_FINDINGS_DISPOSITION_REPORT.md`](PHASE7_4_15_OPEN_FINDINGS_DISPOSITION_REPORT.md) | Disposition of the then-open findings. | **Evidence** |
| [`PHASE7_5_LIVENESS_CALIBRATION_AND_LIMITATIONS_VALIDATION_REPORT.md`](PHASE7_5_LIVENESS_CALIBRATION_AND_LIMITATIONS_VALIDATION_REPORT.md) | Calibration and limitations validation: calibration **`INCONCLUSIVE`**, stage disabled by default. | **Evidence** |
| [`PHASE7_6_PERFORMANCE_FINDINGS_DISPOSITION_REPORT.md`](PHASE7_6_PERFORMANCE_FINDINGS_DISPOSITION_REPORT.md) | Performance findings disposition. | **Evidence** |
| [`P7_6_HO1_TARGETED_OPTIMIZATION_VERIFICATION_REPORT.md`](P7_6_HO1_TARGETED_OPTIMIZATION_VERIFICATION_REPORT.md) | Targeted optimization verification (HO-1). | **Evidence** |
| [`PHASE7_7_FINAL_REGRESSION_REPORT.md`](PHASE7_7_FINAL_REGRESSION_REPORT.md) | Final Phase 7 regression report. | **Evidence** |

### Phase 5 and Phase 6

| Document | Contents | Label |
|---|---|---|
| [`P5_5_AUDIT_ACCEPTANCE_EVIDENCE.md`](P5_5_AUDIT_ACCEPTANCE_EVIDENCE.md) | Audit-journal acceptance evidence (intent/result, hash chain, fail-closed). | **Evidence** |
| [`P5_6_ACCEPTANCE_EVIDENCE.md`](P5_6_ACCEPTANCE_EVIDENCE.md) | User-administration acceptance evidence. | **Evidence** |
| [`P5_7_FRONTEND_AUTHENTICATION.md`](P5_7_FRONTEND_AUTHENTICATION.md) | Frontend authentication milestone record. | **Evidence** |
| [`P5_8_ROLE_AWARE_UI_SECURITY.md`](P5_8_ROLE_AWARE_UI_SECURITY.md) | Role-aware UI security milestone record. | **Evidence** |
| [`P5_9_PHASE5_FINAL_ACCEPTANCE.md`](P5_9_PHASE5_FINAL_ACCEPTANCE.md) | Phase 5 final acceptance record, including its §14 owner-action items. | **Evidence** |
| [`P6_DEPLOYMENT_ACCEPTANCE_EVIDENCE.md`](P6_DEPLOYMENT_ACCEPTANCE_EVIDENCE.md) | Phase 6 offline deployment review, B1 root cause/resolution and static validation. | **Evidence** |

---

## D. Historical and superseded documentation

These are preserved unchanged for traceability. They describe earlier plans and moments;
where they disagree with **Current** guidance above, **Current** guidance wins.

- [`PHASE4_DASHBOARD_PROPOSAL.md`](PHASE4_DASHBOARD_PROPOSAL.md) and
  [`PHASE4_IMPLEMENTATION_PLAN.md`](PHASE4_IMPLEMENTATION_PLAN.md) — original dashboard
  proposal and plan. **Historical**; the shipped dashboard is described in
  [`../frontend/README.md`](../frontend/README.md).
- [`PHASE5_IMPLEMENTATION_PLAN.md`](PHASE5_IMPLEMENTATION_PLAN.md) — Phase 5 plan.
  **Historical**; the outcome is recorded in the Phase 5 evidence documents.
- [`PHASE7_ADVANCED_LIVENESS_OPTIMIZATION_PLAN.md`](PHASE7_ADVANCED_LIVENESS_OPTIMIZATION_PLAN.md)
  and [`PHASE7_4_1_LIVENESS_VALIDATION_PLAN.md`](PHASE7_4_1_LIVENESS_VALIDATION_PLAN.md) —
  plans that precede the reports that replaced them. **Historical**.
- [`S7_MILESTONE_E_READINESS.md`](S7_MILESTONE_E_READINESS.md) — milestone readiness
  snapshot. **Historical**.
- [`PHASE7_4_10B_OWNER_DECISION_RESOLUTION_REPORT.md`](PHASE7_4_10B_OWNER_DECISION_RESOLUTION_REPORT.md)
  and
  [`PHASE7_4_10C_MIDRUN_ELIGIBILITY_FAILURE_POLICY_CLOSURE.md`](PHASE7_4_10C_MIDRUN_ELIGIBILITY_FAILURE_POLICY_CLOSURE.md)
  — decision history that led to the current policy. **Historical**.
- The **"P8.4–P8.5 status: NOT STARTED"** and earlier checkpoint-status lines inside
  [`PHASE_OWNER_ACCEPTANCE_LEDGER.md`](PHASE_OWNER_ACCEPTANCE_LEDGER.md) are historical
  statements about the moments they were written. The ledger's newest status block is the
  current record; earlier ones are not rewritten.
- The phase-status prose in [`../README.md`](../README.md) and
  [`../DEVELOPMENT_STATUS.md`](../DEVELOPMENT_STATUS.md) is dated to its checkpoint. Where
  it lags a newer acceptance, the ledger is authoritative.

---

## E. Testing and development resources

| Resource | Contents |
|---|---|
| [`../DEVELOPMENT_STATUS.md`](../DEVELOPMENT_STATUS.md) | Current done/in-progress/blocked picture and the environment requirements for running things. |
| [`../frontend/README.md`](../frontend/README.md) | Frontend install/build/dev commands, test layout and the BFF rules the UI must respect. |
| [`OPERATIONS_RUNBOOK.md`](OPERATIONS_RUNBOOK.md) | Prerequisites, `.env` setup, migration commands and post-change verification checks. |
| [`../tools/`](../tools/) | Operator scripts: `run_api.py`, `run_migrations.py`, `audit_rotate.py`, `audit_verify.py`, `enroll_employee.py`, `export_employee_metadata.py`, `import_employee_metadata.py`, `provision_negative_schema_cases.py`, `verify_schema_s8.py`. |
| [`../tests/`](../tests/) | The pytest suite (API, security, audit, migration and schema tests). Tier-2 suites skip without an owner-provisioned database. |
| [`../reports/`](../reports/) | Phase 1 evaluation artifacts, including [`../reports/phase1_evaluation.md`](../reports/phase1_evaluation.md) (empirical CV evaluation **BLOCKED** on consented labelled data). |
| [`../requirements.txt`](../requirements.txt) | Backend dependencies. |
| [`../.env.example`](../.env.example) | The environment template. Copy to `.env` and replace every `CHANGE_ME`; `.env` is git-ignored and never committed. |

---

## F. Security and operational limitations

Read these before changing authentication, authorization, deployment or biometric code.

- **Configuration and security constants** —
  [`CONFIGURATION_AND_LIMITATIONS.md`](CONFIGURATION_AND_LIMITATIONS.md) §1–§4 (variables),
  §6 (trusted origins, **CSRF status of the three state-changing user-administration
  routes**, session cookie and policy), §8 (secrets discipline).
- **Findings and unverified behaviour** — the same document's §9 register
  (**DOC-01–DOC-18**, **F-P83-01** Medium **OPEN**, **F-P83-02** Low **OPEN**,
  **F-P82-03** Informational **OPEN**) and §10 unverified-behaviour table (liveness
  calibration `INCONCLUSIVE`, latency/p99 `INCONCLUSIVE`, deployment CORS/TLS **`NOT
  VERIFIED`**, non-Admin runtime RBAC **`NOT VERIFIED`**, attendance lifecycle and biometric
  recognition **`NOT VERIFIED`**).
- **API security contract** — [`API_REFERENCE.md`](API_REFERENCE.md) §3 (authentication),
  §4 (authorization; "authorization is not CSRF protection"), §8 (Origin rules and the
  retained CSRF limitation), §10 (limitations).
- **Operational safety** — [`OPERATIONS_RUNBOOK.md`](OPERATIONS_RUNBOOK.md): backup before
  upgrade, the fresh-install `<audit>/archive/` prerequisite (**F-P83-01**), restore
  procedure and troubleshooting.
- **Acceptance and retained findings** —
  [`PHASE_OWNER_ACCEPTANCE_LEDGER.md`](PHASE_OWNER_ACCEPTANCE_LEDGER.md), including Phase 6
  **F1–F7** and every Phase 8 acceptance recorded so far.

---

## Documentation index notes

- Every link above was checked to resolve relative to `docs/`; no target is outside this
  repository.
- This index does not create missing documents. Where a subject has no document, that is
  stated in the relevant current guidance rather than filled with a placeholder.
- Adding a document: place it in the matching category, give it a label, and do not
  relabel historical material as current guidance.
