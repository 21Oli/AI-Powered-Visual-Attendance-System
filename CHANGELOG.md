# CHANGELOG.md

All notable changes to the AI-Powered Visual Attendance System.
Contains **actual implemented changes only** — future work is not listed
as done. Format based on Keep a Changelog.

## [Unreleased] — Phase 8, P8.6 Task 02: audit archive directory initialization (F-P83-01)

### Fixed

* **F-P83-01 (Medium): the first audit rotation on a fresh installation failed with `Category: UNAVAILABLE` (exit 2) because `<audit dir>/archive/` did not exist.** `os.replace` into the missing directory was the first filesystem operation that needed it, so the seal could not succeed until an operator created the directory by hand. The audit writer now creates the empty `archive/` directory when it initializes an installation, and `RotationOperations.rotate` creates it under the lock immediately before the rename if it is still absent (covering a legacy installation, or a rotation run before the application's first start on this version). Only an empty directory is created: history is verified first, no declared archive can be missing at that point, no audit file is created, repaired or deleted, and a creation failure aborts with `ARCHIVE_DIRECTORY_NOT_CREATED` (exit 2) leaving the journal untouched. `--status` and `--dry-run` still create nothing.

### Changed

* `src/audit_writer.py` — `_initialize` creates the archive directory (idempotent, empty, after the audit-directory check; an existing archive path that is not a directory is still an integrity failure).
* `src/audit_rotation.py` — new `_create_directory`/`_ensure_archive_directory` seams and a pre-rename initialization step that fails closed with the stable category `ARCHIVE_DIRECTORY_NOT_CREATED` and never recreates the audit directory's parent.
* Tests: new `tests/test_audit_archive_initialization.py` (fresh installation, first and subsequent rotation, archive/manifest contents, chain verification, existing archive directory reuse, missing parent, creation failure with no state change, interrupted rotation plus `--create-active` recovery, read-only `--status`/`--dry-run`, writer initialization and writer refusals).
* Documentation: `docs/OPERATIONS_RUNBOOK.md` §7.4, `docs/CONFIGURATION_AND_LIMITATIONS.md` §6.2/§9.1 and `docs/AUDIT_JOURNAL_DESIGN.md` §9.3 describe automatic initialization, the owning components, required permissions, the failure mode and how to verify a seal.

### Notes

* F-P83-01 is **remediated in code and covered by tests**, but remains **OPEN** in the owner acceptance ledger until the owner reviews the report and approves closure. P8.5 remains **PENDING OWNER ACCEPTANCE**.
* No database, camera, biometric, deployment or Git-history change. Not a production-readiness or deployment-clearance claim.

## [Unreleased] — Phase 8, P8.6 Task 01: CSRF protection for user administration

### Fixed

* **CSRF (security): `POST /users`, `PATCH /users/{user_id}/role` and `POST /users/{user_id}/deactivate` were cookie-authenticated state-changing routes with no trusted-Origin guard** — a hostile cross-site page could reach them with an administrator's ambient session, leaving `SameSite=Lax` as the only defence. All three now carry the existing `require_trusted_origin_for_mutations_dependency` guard: with the session cookie present, exactly one `Origin` header must canonicalise to an exact `ATTENDANCE_TRUSTED_ORIGINS` member or the request answers the sanitized `403 ORIGIN_NOT_ALLOWED` before any service work. The guard runs after the `users:manage` dependency, so `401` and `403 PERMISSION_DENIED` keep precedence; `GET /users` is unaffected; a cookie-less, separately authenticated client is still decided by authentication alone; no wildcard, no `Referer` fallback and no `Host`/`X-Forwarded-*` inference were added, and no CORS behaviour changed.

### Changed

* `src/api_user.py` — `register_user_routes` takes the validated `AppSettings` and applies the mutation Origin guard to the three state-changing routes; `src/api.py` injects the existing resolved settings (no new setting).
* Tests: `tests/test_api_user.py` gains a CSRF section (trusted/untrusted/missing/malformed/lookalike/duplicate Origin, forwarded-header and `Referer` manipulation, empty allowlist, 401 and RBAC precedence, safe-read pass-through, sanitized refusal, and no-state-change assertions for all three routes); `tests/test_api_user.py` and `tests/test_user_audit_request_id.py` harnesses now supply the trusted-origin setting and a same-origin BFF-shaped `Origin` header.
* Documentation: `README.md`, `docs/API_REFERENCE.md` (§5.5, §8.2, §8.3, error table) and `docs/CONFIGURATION_AND_LIMITATIONS.md` (§6.1, §6.2) now describe the guard on these three routes and the limitations that remain (no CSRF token; `SameSite` is per site; the BFF does not proxy these routes).

### Notes

* P8.5 remains **EXECUTION COMPLETE — PENDING OWNER ACCEPTANCE**; this task does not accept it. The P8.5 report and the owner acceptance ledger were not modified.
* No database, camera, biometric, deployment or Git-history change. Not a production-readiness or deployment-clearance claim.

## [Unreleased] — Phase 8, P8.4.4–P8.4.8: documentation set completion and final consistency audit

### Added

* `docs/OPERATIONS_RUNBOOK.md` — **P8.4.4 Operations Runbook**: prerequisites, start/stop, migration handling, audit rotation and verification, backup and restore, failure response and operational checklists for a single-host deployment. Documentation only.
* `docs/CONFIGURATION_AND_LIMITATIONS.md` — **P8.4.5 Configuration Reference and Known Limitations**: every environment variable with its source-verified default, validation and failure behaviour; the fixed session/cookie constants; trusted-origin rules; the retained CSRF limitation; and the findings register.
* `docs/API_REFERENCE.md` and `docs/README.md` — **P8.4.6 API Reference and Documentation Index**: the backend HTTP contract as implemented (15 routes, authentication, the four-role permission matrix, payloads, the error envelope, Origin rules, audit behaviour, limitations) and an A–F documentation index with Current / Evidence / Historical / Authoritative labels.
* `docs/TROUBLESHOOTING.md` and `CONTRIBUTING.md` — **P8.4.7 Troubleshooting Guide and Contributor Guidance**: symptom-first diagnosis from startup through audit and recovery, and contributor setup, verification conventions and Git workflow for Bash, PowerShell and cmd.
* `docs/P8_4_8_FINAL_DOCUMENTATION_CONSISTENCY_AUDIT_REPORT.md` — **P8.4.8 final documentation consistency and release readiness audit**: 8 new findings (2 Medium, 4 Low, 2 Informational), every existing finding preserved as OPEN, and documentation readiness kept separate from software and deployment readiness.

### Changed

* P8.4.8 correction pass (documentation only): Phase 8 status re-baselined in `README.md` and `DEVELOPMENT_STATUS.md` to P8.4.1–P8.4.7 accepted, P8.4.8 pending owner acceptance and P8.5 not started; the Phase 3 "eight endpoints" row clarified as the Phase 3 checkpoint superseded by the current 15-route surface; `CONTRIBUTING.md` and `docs/TROUBLESHOOTING.md` added to the root README's documentation navigation; the broken `DEVELOPMENT_STATUS.md` link in the P8.4.1 audit report repaired; the runbook's forward reference to the configuration reference replaced with a link and cross-references added to §4 and §14; `CHANGELOG.md` and the P8.4.8 report added to the documentation index, with `ARCHITECTURE.md` and `DB_DESIGN.md` relabelled as foundational, incomplete reference material (DOC-12 and DOC-17 remain open).

### Notes

* P8.4.4, P8.4.5, P8.4.6 and P8.4.7 are **ACCEPTED — PASS WITH FINDINGS (2026-12-07)**, recorded in `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md`.
* **P8.4.8 is EXECUTION COMPLETE — PENDING OWNER ACCEPTANCE (2026-12-07); it is not accepted. P8.5 is NOT STARTED.**
* Documentation only: no application code, test, dependency, configuration, migration or database change, and no Git operation. No finding was closed, downgraded or reinterpreted — a documentation correction, including the link repair and the status corrections above, does not repair any underlying issue.

## [Unreleased] — Phase 8, P8.4: documentation and release preparation (in progress)

### Added

* `docs/P8_4_1_DOCUMENTATION_AUDIT_REPORT.md` — P8.4.1 documentation inventory and audit across the repository: 18 findings (DOC-01–DOC-18: 1 Critical, 3 High, 9 Medium, 4 Low, 1 Informational), none repaired and none closed by the audit.
* P8.4.2 security-critical documentation corrections in `README.md` and `frontend/README.md`: corrected API authentication and 15-route inventory, session-cookie attributes, RBAC permission matrix, frontend BFF allowlist (11 rules, 6 of which forward `Origin`) and checkpoint-scoped test counts.
* P8.4.3 status re-baseline in `README.md`, `DEVELOPMENT_STATUS.md` and `CHANGELOG.md`: Phase 8 checkpoint status, open findings (F-P83-01, F-P83-02, F-P82-03), known limitations, and the obsolete "environment-coupled test failure" claim replaced with checkpoint-scoped P8.2 evidence (2,574 backend executions / 111 frontend tests).

### Changed

* The README's CSRF statement now separates the four user-administration routes: the three state-changing routes (`POST /users`, `PATCH /users/{user_id}/role`, `POST /users/{user_id}/deactivate`) do not apply the explicit trusted-Origin guard and `SameSite=Lax` is not comprehensive CSRF protection, while read-only `GET /users` is not a state-changing operation.

### Notes

* P8.4.1 and P8.4.2 are **ACCEPTED — PASS WITH FINDINGS (2026-12-07)**, recorded in `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md`.
* Documentation only: no application code, test, dependency or configuration change, and no Git operation.
* **P8.4.3 EXECUTION COMPLETE — PENDING OWNER ACCEPTANCE (2026-12-07); P8.4.4–P8.4.8 NOT STARTED; P8.5 NOT STARTED.**

## [Unreleased] — Phase 8, P8.3: clean deployment and recovery validation

### Added

* `docs/P8_3_CLEAN_DEPLOYMENT_AND_RECOVERY_REPORT.md` — disposable `git archive` snapshot (472 files), isolated Python and `npm ci` environments, 17 configuration cases, 25 synthetic persistence checks, backup/restore and 16 recovery checks, 11 local startup/shutdown checks and 1 dotenv-isolation check.

### Notes

* Execution: **70 assertions, 0 failures**. Full backend serving startup (uvicorn, health endpoint, protected 401, controlled shutdown) is **NOT TESTED** — no disposable PostgreSQL environment (F-P83-02).
* **F-P83-01** (Medium: fresh-install audit archive directory creation failure) and **F-P83-02** (Low) remain **OPEN**.
* **ACCEPTED — PASS WITH FINDINGS (2026-12-02)**.
* Validation only: no source, test, configuration or dependency change, and no deployment or recovery operation was performed on real data.

## [Unreleased] — Phase 8, P8.2: security and reliability acceptance

### Added

* `docs/P8_2_SECURITY_AND_RELIABILITY_ACCEPTANCE_REPORT.md` — owner-approved security and reliability validation against baseline commit `e7ffd1a7bb31cb41fb47b8950691e03991b61f47`: session/cookie policy, authentication and RBAC enforcement, audit fail-closed paths, login throttling, origin/CSRF rules, secret handling and a CORS probe.

### Notes

* Backend: **2,574 executions — 2,569 passed, 5 skipped, 0 failed, 0 errors** (ten synchronous chunks). Frontend: **111 tests passed** (4 files, local Vitest 5.1.0).
* CORS probe: **passed, in-process only** — no `access-control-*` header on the probed responses; deployment-level CORS remains untested.
* **F-P82-01** (Low, procedural: global interpreter on the first C1 run) corrected and closed; **F-P82-02** (Low, methodology: `vitest list` reported 76, execution ran 111 — execution authoritative); **F-P82-03** (Informational: transitive OpenCV import) remains **OPEN**.
* **ACCEPTED — PASS WITH FINDINGS (2026-12-02)**.
* These counts are P8.2 evidence for a defined scope; they are not the current size of either suite.

## [Unreleased] — Phase 8, P8.1: full-system integration validation

### Added

* `docs/P8_1_FULL_SYSTEM_INTEGRATION_VALIDATION_REPORT.md` — boundary mapping and integration validation across the vision pipeline, attendance/journal, API, authentication/RBAC, audit and frontend BFF.

### Notes

* **948 backend integration test executions** (945 passed, 3 skipped, 0 failures) over 937 unique test IDs, **641 frontend tests across 42 files**, and 5 executable workflow harness runs — all passed.
* No integration defect was found in any boundary that could be executed safely; every exercised failure path stayed fail-closed.
* **ACCEPTED — PASS WITH FINDINGS (2026-12-02)**.
* Validation only: no source, test or configuration change.

## [Unreleased] — Phase 5, P5.6: user administration and first-Admin provisioning

### Added

* `src/api_user.py` — the four Admin-only user-administration routes under `/api/v1` (`GET /users`, `POST /users`, `PATCH /users/{user_id}/role`, `POST /users/{user_id}/deactivate`), guarded by `users:manage`, with sanitized error codes and credential-free response models. Route registration takes the application's cached service getters; the production builder `build_user_service` mirrors `build_login_service`.
* `src/user_service.py` — `UserService` for list/create/change-role/deactivate/first-Admin provisioning with hashed passwords, self-change refusal, a mandatory session service (deactivation always revokes the target's sessions) and audit intent/result recording for every mutation.
* Atomic last-active-Admin protection in `src/user_repository.py`: one shared section (`_begin_admin_invariant_transaction`) pins `SET TRANSACTION ISOLATION LEVEL READ COMMITTED` and takes `pg_advisory_xact_lock` on a fixed key before the invariant check and the write. All four invariant-affecting operations use it: Admin creation (`create` with the Admin role), `provision_first_admin`, `update_role_with_admin_check` and `update_active_with_admin_check`. Ordinary Admin creation can no longer bypass the lock, and the count is read only when the target is an active Admin losing that status. The old "works at every isolation level" claim was removed: correctness is asserted for the enforced `READ COMMITTED` only (a stricter server default is overridden per transaction; a waiter under `REPEATABLE READ` would otherwise decide on a stale snapshot). Documented limits: only cooperating operations are serialised, and no database constraint enforces "at least one active Admin".
* `src/user_service.py`: a failed session revocation after an applied deactivation is recorded as `DATABASE_OUTCOME_UNKNOWN` and reported as `503 SESSION_REVOCATION_FAILED` instead of a bare 500 or a success; retrying against an already-inactive account still revokes sessions (idempotent, no second audit intent). Any untyped mutation failure is audited uncertain (`DATABASE_OUTCOME_UNKNOWN`) rather than left as an unrecorded intent, and a failed result write keeps the existing `AUDIT_RESULT_UNCERTAIN` contract. Non-Admin actors now raise `ActorNotAdminError` (`403 FORBIDDEN`) instead of the misleading `NO_ACTIVE_ADMIN`, and provisioning an existing Admin raises `AdminAlreadyExistsError` (`ADMIN_ALREADY_EXISTS`) instead of `NO_ACTIVE_ADMIN`.
* `src/user_provision.py` — operator-only CLI (`python -m src.user_provision`) with prompted username/ID, `getpass` password plus confirmation, no default credentials, no HTTP surface, identity-only output and `source=cli` auditing.
* `tests/test_api_user.py` (28 tests, including production `create_app` integration for all four routes), `tests/test_user_service.py` (38 tests), `tests/test_user_provision.py` (7 CLI tests) and `tests/test_tier2_user_concurrency.py` (7 real-PostgreSQL scenarios, currently BLOCKED).

### Changed

* `src/api.py` registers the four user routes (route inventory 11 → 15), resolves one application-scoped `UserService` through `_resolve_user_service` (fails closed with `503 AUDIT_UNAVAILABLE` when auditing is restricted) and accepts a `user_service` test seam.
* `src/user_service.py` no longer pre-checks the last-active-Admin invariant with a paginated `list()` count: that count read at most one page (default 50 users), so it could refuse a safe demotion or allow an unsafe one. The invariant is decided only inside the repository's advisory-lock-guarded `update_role_with_admin_check` / `update_active_with_admin_check`, and `LastAdminProtectionError` is translated to `LastAdminProtectedError`.
* `tests/test_api.py`, `tests/test_api_me.py` and `tests/test_api_rbac.py` reflect the 15-route inventory; the RBAC matrix still covers the seven employee/attendance routes and now also asserts the four user routes are in the protected set.

### Notes

* No migration was added. `migrations/V002__security.sql` already defines `app_user` and `user_session`; the single attempt to apply it to the disposable tier-2 database was refused by the server (the configured role has no `CREATE` on `public`), rolled back completely and left that database at version 1. The application database was not touched.
* No frontend, P5.7, P5.8 or P5.9 work; no Git operation was performed.
* **Blocked**: the real-PostgreSQL concurrency scenarios cannot run because the guarded dedicated test database (`visual_attendance_tier2_test`) is still V001 and its configured DSN authenticates as the least-privilege `attendance_tier2_runtime` role (`CREATE` on `public` denied, existing tables owned by `postgres`). An attempt through the project's `migrate()`/`PsycopgMigrationExecutor` failed with `InsufficientPrivilege` and rolled back; the database is unchanged. They are reported BLOCKED, not passed, and were not replaced by fake-only concurrency tests. The owner runbook (privileged V002 apply, ledger checksum, runtime grants, rerun) is in `docs/PHASE5_IMPLEMENTATION_PLAN.md` §10.1.
* `tests/test_user_service.py` gained the mandatory audit-path regressions (intent failure prevents the mutation, correlated success, known duplicate as not-applied, unknown database outcome as uncertain, result-write failure as `AUDIT_RESULT_UNCERTAIN`, no password/hash in any audit argument, account target for every action) and session-revocation regressions (target-only revocation, revocation failure not reported as success, retry revokes, non-Admin operations allowed with one active Admin).
* `tests/test_user_repository.py` gained lock-ordering tests: Admin creation, provisioning, demotion and deactivation all start with `SET TRANSACTION ISOLATION LEVEL READ COMMITTED` then `pg_advisory_xact_lock`; non-Admin creation issues only the insert; provisioning translates duplicate identity.
* `tests/test_tier2_user_concurrency.py` was rewritten as seven genuine PostgreSQL scenarios (two simultaneous first-Admin provisions; two Admins deactivating each other; two Admins demoting each other; concurrent Admin creation and demotion; safe non-Admin deactivation and role change with one active Admin; enforced `READ COMMITTED` against a `REPEATABLE READ` session default), each using independent connections, a `threading.Barrier` and final committed-state assertions, with synthetic-only cleanup and no schema writes. It remains **BLOCKED**: the guarded test database has no `app_user`/`user_session` schema, so each scenario skips with that exact reason instead of erroring.
* P5.6 is **implemented and awaiting independent review**; its PostgreSQL concurrency verification is **BLOCKED** and is not claimed as passed.

### Verified

* `.venv/Scripts/python.exe -m pytest -q`: **3958 passed, 40 skipped, exit 0** (332.01 s).
* `.venv/Scripts/python.exe -m pytest tests/test_user_repository.py -q`: 45 passed; `tests/test_user_service.py`: 38 passed; `tests/test_api_user.py`: 28 passed; `tests/test_user_provision.py`: 7 passed.
* `.venv/Scripts/python.exe -m pytest tests/test_audit_schema.py tests/test_audit_service.py -q`: 212 passed (vocabulary/allowlist/mutation matrix and a new account-target/correlation test for the four P5.6 actions).
* `.venv/Scripts/python.exe -m pytest tests/test_session_service.py tests/test_api_auth.py -q`: 66 passed.
* `.venv/Scripts/python.exe -m compileall -q src tests`: exit 0. No lint/type checker is configured in this project.
* `.venv/Scripts/python.exe -m src.user_provision --help`: exit 0; `import src.user_provision`: ok.
* `ATTENDANCE_TIER2_OPT_IN=1 .venv/Scripts/python.exe -m pytest tests/test_tier2_user_concurrency.py -q`: **7 skipped**, each with `BLOCKED: the verified test database has no app_user/user_session schema; ATTENDANCE_TEST_DATABASE_URL authenticates as the least-privilege runtime role, which cannot create them; …`. This is **BLOCKED**, not passed; without the opt-in the same suite skips (`7 skipped`). The project's `migrate()` run against the guarded test database failed with `InsufficientPrivilege` and committed nothing (ledger remained `[1]`).
* `git diff --check`: clean (LF→CRLF warnings only).

## [Unreleased] — Phase 5, P5.5.8.3: audit failure and recovery regression

### Added

* `tests/test_audit_failure_regression.py` — 18 offline end-to-end tests proving the combinations the unit suites cannot: intent-write failure answers `503 AUDIT_UNAVAILABLE` for all four mandatory mutations with no mutating business call and a poisoned writer for every later request; result-write failure answers `503 AUDIT_RESULT_UNCERTAIN` after exactly one business call and leaves a verifiable journal; a short write is reported by the verifier and never repaired; a corrupt manifest and a missing-active-after-seal history enter restricted mode with an unchanged installation and no internal disclosure; an unregistered archive and a missing active journal are reported with exit 5, block the API and are resolved only by `--register-existing` / `--create-active`; both rotation crash states recover with the archive byte-identical, the sealed hash chain unbroken and the next append continuing at the sealed sequence; a tampered archive is refused by registration and a torn manifest tail changes nothing.

### Notes

* Test-only: no production module, schema, manifest field, hash rule, event vocabulary, CLI contract, exit code, endpoint, database, frontend or deployment change.
* P5.5.7, P5.5.8.2 and P5.5.8.3 remain **awaiting independent review**.
* Because `flush` precedes `fsync`, an unconfirmed result may already be on disk when `AUDIT_RESULT_UNCERTAIN` is returned. That is the documented uncertain state, not a defect, and the tests assert the certificate rather than an exact line count.

### Verified

* `tests/test_audit_failure_regression.py`: 18 passed.
* Writer, service and API-audit suites: 155 passed.
* Manifest, archive and rotation suites: 282 passed, 1 skipped.
* Verifier and rotation CLI suites: 84 passed.
* Complete audit suite (14 files): 775 passed, 1 skipped.
* Full backend suite: 3866 passed, 33 skipped, exit 0 (292.95 s).
* `git diff --check`: clean. `data/audit/` was not created, read or accessed.

## [Unreleased] — Phase 5, P5.5.8.4: bounded concurrency and rotation soak

### Added

* `tests/test_audit_concurrency_soak.py` — 5 offline tests under the documented concurrency boundary (single-process, multi-thread, local filesystem only): 20 threads × 50 appends = 1,000 concurrent login records through one `AuditService`/`AuditJournalWriter`, with a thread-safe injected clock, unique deterministic `audit_id` ranges per writer instance, contiguous unique global sequences, canonical serialized lines, full hash-chain verification after the concurrent run, poison-on-ambiguous-failure behaviour with no duplicate retry, rotation exclusivity while a writer is active, and 12 rotation cycles across a month boundary (including recovery after an interrupted seal). No sleeps, no timing assertions.

### Notes

* Test-only: no production module, schema, manifest field, hash rule, event vocabulary, CLI contract, exit code, endpoint, database, frontend or deployment change.
* Concurrency model boundary is the same as documented in `docs/AUDIT_JOURNAL_DESIGN.md` §9.11: this is single-process, multi-thread, local-filesystem behaviour only — no multi-process, distributed, network-filesystem or production-load guarantee is claimed or tested.
* P5.5.8.4 is **implemented and awaiting independent review**; it exercises but does not replace P5.5.8.1/P5.5.8.3.

### Verified

* `tests/test_audit_concurrency_soak.py`: 5 passed, 0 failed, 0 skipped (47.12 s in the packaged run; the 1,000-append test ~42.51 s, the 12-cycle soak ~2.67 s).
* The 15-file audit suite including the soak: 780 passed, 1 skipped, exit 0 (93.73 s here; the 1 skip is the pre-existing platform-only archive symlink case from P5.5.7).
* `data/audit/` was not created, read or accessed.

## [Unreleased] — Phase 5, P5.5.8.5: documentation and exit-code reconciliation

### Changed

* `docs/AUDIT_JOURNAL_DESIGN.md` §9.4 — the "Corrupt manifest / missing segment" crash row now states verifier exit **5** (recovery required), matching the implemented P5.5.7 contract and §11.
* `docs/PHASE5_IMPLEMENTATION_PLAN.md` §9.2 — the P5.5.6 row now clarifies that P5.5.6's exit-code meanings (0/1/2/3/4) are unchanged, and that exit 5 belongs to P5.5.7.
* `docs/AUDIT_JOURNAL_DESIGN.md` §9.11 — the concurrency-model paragraph documents the P5.5.8.4 boundary explicitly (single-process `threading.Lock`, OS byte-0 lock rejects a second process and poisons it, rotation is exclusive, bounded soak verifies ordering/hash continuity/manifest chaining/archive preservation in one process on a local filesystem only).
* `docs/AUDIT_JOURNAL_DESIGN.md` §13 and `docs/PHASE5_IMPLEMENTATION_PLAN.md` §9.7 — sub-rows P5.5.8.2–P5.5.8.6 added to the milestone tables.
* Scope statements kept accurate: P5.5.8 is audit verification and acceptance preparation; P5.5.9 (not P5.5.5.9) is final Phase 5 acceptance.

### Notes

* Documentation-only: no production behaviour changed.
* P5.5.8.5 is **implemented and awaiting independent review**.
* Exit codes are now consistent between `tools/audit_verify.py`, `tools/audit_rotate.py`, design §11/§9.4/§9.9 and plan §9.2: 0 PASS, 1 integrity failure, 2 unavailable/changed during verification, 3 usage error, 4 internal error, 5 recovery required.

### Verified

* `git diff --check`: clean on the reconciled tree.
* Stale exit-code scan of the live design/plan/architecture documents: no remaining "0/2/3/4" or "exit 4 for recovery" statements; the only recovery-state wording is exit 5.

## [Unreleased] — Phase 5, P5.5.8.6: acceptance evidence pack

### Added

* `docs/P5_5_AUDIT_ACCEPTANCE_EVIDENCE.md` — P5.5.8 acceptance evidence pack, sections A–J: scope boundary and branch/HEAD, what is and is not being accepted (PASS / NOT TESTED / PENDING OWNER ACCEPTANCE), suite results (15-file audit suite and full backend suite with exact commands and exit codes), P5.5.1→P5.5.8.5 traceability, decisions exercised, honest limitations, guardrails checked, a pre-packaging checklist and an owner acceptance checklist that is explicitly **not** marked accepted.

### Notes

* Evidence-only: no production code, test or other documentation changed by this block.
* P5.5.8.6 is **evidence prepared, awaiting independent review and owner acceptance**; it does not constitute acceptance.
* Numbers in the pack are real and current as of the packaged run: 15-file audit suite 780 passed / 1 skipped / exit 0; full backend suite 3,871 passed / 33 skipped / exit 0.

### Verified

* `docs/P5_5_AUDIT_ACCEPTANCE_EVIDENCE.md` is present and non-empty.
* `data/audit/` was not created, read or accessed during packaging.

## [Unreleased] — Phase 5, P5.5.8.2: audit exclusion sweep harness

### Added

* `tests/test_audit_exclusion.py` — 50 offline tests: a test-only exclusion scanner (`scan`, `scan_keys`, `assert_no_leaks`) plus seven artefact sweeps — scanner positive control, active journal, manifest, sealed archive, verifier/rotation CLI stdout and stderr, captured logs and sanitized exception messages, and one complete-set sweep. The scanner takes explicit artifacts only (no repository walk, no environment read, no `.env`, no PostgreSQL, no `data/audit/`), searches every artifact raw, as decoded text, and after one and two unescape passes in both UTF-8 and UTF-16-LE so re-encoding, JSON string escaping (embedded quotes and backslashes) or `ensure_ascii=True` escaping (hexadecimal escapes) cannot hide a value, adds a key-level pass over the same bounded unescape depth, and reports artifact and category without echoing the matched value.

### Notes

* Test-only: no production module, schema, manifest field, event vocabulary, CLI contract, exit code, endpoint, database, frontend or deployment change.
* Seventeen synthetic `sentinel-*` values cover password, password hash, session token, token digest, cookie name and value, DSN, API key, secret environment value, face embedding, image path, camera frame, request body, personal data and login username, including a non-ASCII password and a quoted token that only the escape-aware views can find; no real secret or biometric value is used.
* P5.5.7 remains **awaiting independent review**; P5.5.8.2 is **implemented and awaiting review**; P5.5.8.3 has not started.
* `RotationOperations.rotate()` does not create `archive/`, so a first rotation on an installation without it fails with `RotationUnavailableError`. Recorded as an observation for owner review; no production behaviour was changed in this milestone.

### Verified

* `tests/test_audit_exclusion.py`: 50 passed.
* Focused service / API-audit / manifest-store / archive / rotation / rotation-CLI / verify-history suites: 244 passed, 1 skipped.
* Complete audit suite (13 files): 757 passed, 1 skipped.
* Full backend suite: 3848 passed, 33 skipped, exit 0 (284.39 s).
* `git diff --check`: clean. `data/audit/` was not created, read or accessed.

## [Unreleased] — Phase 5, P5.5.7: audit manifest, archive rotation, recovery and historical verification

### Added

* `src/audit_layout.py` — `AuditLayout` (journal, manifest, `archive/` and `.rotation.lock` derived from the journal's directory), plus deterministic `YYYY-MM-NNN` allocation: current UTC month at `001` for a new installation, otherwise the successor of the last sealed segment, with ordinal `999` refused.
* `src/audit_archive.py` — file-level verification of the manifest and every declared archive: strict JSONL (torn tail, empty line, UTF-8, malformed JSON), full event schema, every digest, predecessor links, global and segment-local sequences, segment identity, record count, bounds, both hash anchors, duplicate audit ids across segments, unregistered/stray archives, symlink refusal, change-during-read detection, and the active journal's boundary against sealed history. Anchor-only coverage is available only for a missing archive with a valid `archived_offsite` decision.
* `src/audit_manifest_store.py` — the only writer of `manifest.jsonl`: canonical append-only JSONL, whole-chain re-verification before every append, in-memory candidate validation before any byte is written, `flush`/`os.fsync`/size-and-identity confirmation, state advanced only after durable confirmation, permanent poisoning on ambiguity, and no truncation, rewrite or repair.
* `src/audit_locking.py` — the advisory `.rotation.lock` layout lock and the writer's byte-0 journal lease, both non-blocking and fail-closed.
* `src/audit_rotation.py` — operator rotation in the approved §9.3 order, the five documented crash states with explicit recovery, and retention recording (`archived_offsite`, seal anchors repeated exactly, nothing moved or deleted).
* `tools/audit_rotate.py` — `--status`, `--dry-run`, rotation, `--register-existing [PATH]`, `--create-active`, `--retention SEGMENT_ID`; exit codes `0`/`1`/`2`/`3`/`4`/`5` (5 = recovery required) and sanitized output.
* Tests — 190 new offline tests across `tests/test_audit_archive.py`, `tests/test_audit_manifest_store.py`, `tests/test_audit_rotation.py`, `tests/test_audit_rotate_cli.py`, `tests/test_audit_verify_history.py`, `tests/test_audit_layout.py` and `tests/test_audit_writer.py`, plus `tests/audit_support.py` for synthetic installations. Fault injection covers partial writes, flush/fsync failures, rename failure, directory-fsync and read-only failure, seal-append failure, active-creation failure, lock contention, file replacement and change-during-read.

### Changed

* `src/audit_writer.py` — verifies the manifest, every declared archive and the active journal boundary before becoming ready; refuses missing, unregistered, duplicated or broken history; derives the pending segment id from the last sealed segment for an empty post-rotation journal. Append durability, poisoning, path-identity checks and locking are unchanged.
* `tools/audit_verify.py` — manifest-aware verification with unchanged command line and unchanged meanings for exit codes 0-4; new exit code 5 for documented recovery states; PASS output now reports manifest entries, archived segments, active identity, coverage modes, anchor-only segments and segments not content-verified.
* `docs/AUDIT_JOURNAL_DESIGN.md` — header, §9.3-§9.11 (implemented rotation, crash table, coverage modes, manifest durability, allocation, retention, CLI/exit codes, recovery runbook, limitations), §11, §12 and §13.
* `docs/PHASE5_IMPLEMENTATION_PLAN.md` — header, §2, §7 and §9.
* `DEVELOPMENT_STATUS.md` (Step 70 and the P5.5 row), `ARCHITECTURE.md` (D32 accepted; new D33).

### Notes

* P5.5.7 is **implemented and awaiting independent review**; it is not marked accepted and P5.5.8 has not started.
* Nothing rotates automatically: there is no scheduler, startup hook, request path or background thread. Nothing is deleted, repaired or truncated automatically, and retention recording never moves a file.
* Archived segments are chained by the manifest and hash links, never by filename or label order.
* Manifest verification proves the manifest chain and its statements only; archive contents are proven by re-reading them, and anchor-only coverage is reported as such.
* No database table, endpoint, frontend, deployment or live-data change; no Git operation was performed by the assistant.

### Verified

* Focused suites: `tests/test_audit_archive.py` 52 passed + 1 skipped (symlinks unsupported on this platform), `tests/test_audit_manifest_store.py` 23 passed, `tests/test_audit_rotation.py` 44 passed, `tests/test_audit_rotate_cli.py` 21 passed, `tests/test_audit_verify_history.py` 25 passed, `tests/test_audit_layout.py` 14 passed, `tests/test_audit_writer.py` 76 passed.
* Complete audit suite: 707 passed, 1 skipped.
* Full backend suite: 3798 passed, 33 skipped, exit 0 (284.01 s).
* `git diff --check`: clean.
* `data/audit/` was not created, read or modified.

## [Unreleased] — Phase 5, P5.5.7.2: audit manifest schema and integrity foundation

### Added

* `src/audit_manifest.py` — the manifest record model, validation, canonical hashing, chain verification and archive-reference validation for sealed audit segments. Pure module: it performs **no filesystem access**.
  * Record: the exact `docs/AUDIT_JOURNAL_DESIGN.md` §9.2 field set — `manifest_version` (1), `manifest_sequence`, `entry_type`, `segment_id`, `disposition`, `segment_file`, `first_global_sequence`, `last_global_sequence`, `record_count`, `first_previous_hash`, `last_record_hash`, `sealed_at`, `tool`, `tool_version`, `previous_manifest_hash`, `entry_hash`. Segment-local bounds are derived (1 and `record_count`), so no field was invented.
  * Validation: unknown/missing fields, wrong types, unsupported version, unknown vocabularies, `YYYY-MM-NNN` violations, inverted bounds, a `record_count` inconsistent with the bounds or zero, invalid timestamps and hashes, oversized values, malformed `tool`/`tool_version` and the entry-type/disposition pairings are refused with typed errors that never echo values.
  * Archive references: exactly `archive/audit-<first>-<last>.jsonl` whose bounds match the entry; absolute paths, drive/UNC/scheme prefixes, backslashes, `.`/`..`, nested directories, other extensions, leading zeros and inverted ranges are refused.
  * Hashing: `sha256(canonical_json(body without entry_hash))` reusing the event schema's canonical serializer and constant-time comparison; a claimed hash never influences its own verification.
  * Chain: `verify_manifest` enforces the `"0"*64` genesis, contiguous `manifest_sequence`, per-entry digests, seal-once per `segment_id`, unique archive references, global-sequence and anchor continuity, and retention decisions that follow and match their seal. Manifest order is authoritative; segment labels are never sorted.
* `tests/test_audit_manifest.py` — 163 offline tests: schema and field-type matrix, version rejection, canonicalization and digest stability, tampered hashes and predecessor links, genesis and multi-segment chains, gaps/duplicates/reordering, retention decisions (valid, orphaned, contradicting, duplicated), archive path safety (absolute, traversal, Windows separators, bad extensions and names), output sanitization, no file creation and no real `data/audit` access.

### Changed

* `docs/AUDIT_JOURNAL_DESIGN.md` — header, §9.2 (implemented schema and chain rules), §9.5 (coverage limits) and §13 row; P5.5.6 marked accepted (committed in `87c73e5`).
* `docs/PHASE5_IMPLEMENTATION_PLAN.md` — header, §2, §7 and §9 milestone table.
* `DEVELOPMENT_STATUS.md` (Step 69 and the P5.5 row), `ARCHITECTURE.md` D32 — P5.5.7.2 recorded as implemented and awaiting review.

### Notes

* P5.5.7.2 was accepted by the owner and committed in `c2871f3`; the entries above are preserved as written at the time. P5.5.7 supersedes the "no manifest file, archive or rotation" limitation.
* Manifest verification proves the manifest chain and its statements about segments only — never that an archive or segment exists or matches the declared anchors.
* No Git operation was performed by the assistant; the changes are unstaged.

### Verified

* `tests/test_audit_manifest.py`: 163 passed, 0 failed, 0 skipped.
* Complete audit suite: 518 passed.
* Full backend suite: 3609 passed, 32 skipped, exit 0.
* `git diff --check`: clean.

## [Unreleased] — Phase 5, P5.5.6: read-only audit journal verification CLI

### Added

* `tools/audit_verify.py` — standalone, read-only verifier for the active audit journal (`python -m tools.audit_verify` or `python tools/audit_verify.py`, optional `--journal PATH`; default `PROJECT_ROOT/data/audit/audit.jsonl`, independent of the working directory and with no `.env`/credential/database access).
  * Structure: regular readable file, UTF-8, valid JSON per line, no empty lines, final newline (torn tail), full `AuditEvent` schema.
  * Integrity: genesis, predecessor links including segment boundaries, canonical SHA-256 digests via the schema's constant-time verifier, global and segment-local sequences from 1 and contiguous, non-repeating `YYYY-MM-NNN` ids in journal order, fixed UTC timestamps non-decreasing within each segment, duplicate `audit_id`.
  * Reporting: PASS summary (record count, first/last sequence, segment count and first/last ids, first/last timestamp, final hash; an empty journal is a valid empty chain) or a FAIL report with a stable category, line, fixed sanitized explanation and the stop-writes next step.
  * Exit codes: `0` pass, `1` integrity/corruption/schema, `2` missing/not-regular/unreadable/changed during verification, `3` usage, `4` unexpected internal error.
  * Read-only: only `os.stat` and a binary read-only open; no creation, append, truncation, repair, rewrite, hash save, permission change, deletion, manifest/archive or writer construction. A detected change during the read refuses PASS.
* `tests/test_audit_verify.py` — 38 offline tests: empty/single/multi-record and multi-segment journals, same-month ordinals, non-lexical segment labels, timestamp month differing from allocation month, malformed JSON/UTF-8/empty line/torn tail/schema/digest/link/genesis/sequence/segment/duplicate/timestamp failures, missing/directory/unreadable journals, invalid arguments, exit codes, sanitized output, no creation and byte/metadata-unchanged proofs, the change-during-read seam, and both entry points.

### Changed

* `docs/AUDIT_JOURNAL_DESIGN.md` — header, §11 rewritten to the implemented active-journal-only interface and exit codes (the earlier broader CLI sketch is superseded; P5.5.7 will add manifest/archive checks with distinct codes), §13 row and §12 CLI test row.
* `docs/PHASE5_IMPLEMENTATION_PLAN.md`, `DEVELOPMENT_STATUS.md` (Step 68), `ARCHITECTURE.md` D31 — P5.5.6 recorded as implemented and awaiting review.

### Notes

* P5.5.6 is **not accepted**: no Git operation was performed and the changes are unstaged.
* Manifest, archive, rotation, retention, repair, `--json` and an audit read API are not implemented; no live database, camera, biometric or deployment validation is claimed.
* Concurrency is change detection only: no lock is taken and no transactional snapshot or multi-process coordination is claimed.

### Verified

* `tests/test_audit_verify.py`: 38 passed, 0 failed, 0 skipped.
* Complete audit suite: 355 passed.
* Full backend suite: 3446 passed, 32 skipped, exit 0.
* `git diff --check`: clean.

## [Unreleased] — Phase 5, P5.5.5: audit route integration and restricted mode

### Added

* `src/api_audit.py` — `AuditSubsystem`, the application-scoped audit holder: one lazily built `AuditJournalWriter` + one `AuditService`, a sanitized permanent `restricted` state on any initialization/verification failure (error class only, no path or OS text), and a best-effort wrapper that never alters a response.
* `src/api.py` — audit integration for the four audited mutations and central HTTP mapping: durable intent before the business call, correlated result afterwards (applied / confirmed not applied / unknown), `503 AUDIT_UNAVAILABLE` when the intent cannot be written (business call never runs), `503 AUDIT_RESULT_UNCERTAIN` when an applied/unknown result cannot be recorded (no retry, no compensating write), and the existing business response preserved when a confirmed-not-applied result write fails. Denials emit one best-effort `authz.denied` from the centralized `PermissionDenied` handler using the matched route template and uppercase method.
* `src/api_login.py`, `src/api_logout.py`, `src/authz.py` — best-effort login/logout/denial events (no username, password, token or cookie in any record), plus the validated principal published on the request for the centralized denial handler.
* `tests/test_api_audit.py` — 40 offline tests: request-ID generation/ignoring, intent-before-business ordering, correlated success/error/uncertain results, applied/not-applied result failures, checkout mappings, restricted mode for every mutation (including corrupt/contended startup), reads/health availability, login/logout/denial events and their failure isolation, exact audit envelopes, and a scan for forbidden material.

### Changed

* `docs/AUDIT_JOURNAL_DESIGN.md` — status header, §13 P5.5.5 row and new §19 record the subsystem, restricted mode, mutation ordering, best-effort events, HTTP mapping and limitations.
* `docs/PHASE5_IMPLEMENTATION_PLAN.md`, `DEVELOPMENT_STATUS.md` (Step 67), `ARCHITECTURE.md` D30 — P5.5.5 recorded as implemented and awaiting review.

### Notes

* No manifest, archive, rotation, retention tooling, verifier CLI, audit read API, user administration, database table/migration, attendance-storage change or frontend change was added.
* P5.5.5 is **not accepted**: no Git operation was performed and the changes are unstaged.
* Known limitations: audit initialization is lazy (restricted mode is first logged on the first audited operation), the subsystem is process-local, `ACCOUNT_INACTIVE` is not emitted because the login API deliberately cannot distinguish it, and denial auditing requires a matched route template.

### Verified

* `tests/test_api_audit.py`: 38 passed, 0 failed, 0 skipped.
* Full backend suite: 3408 passed, 32 skipped, exit 0.
* `git diff --check`: clean. No linter or type checker is configured.

## [Unreleased] — Phase 5, P5.5.4: audit service layer

### Added

* `src/audit_service.py` — `AuditService`, the single policy-checked entry point between application decisions and `AuditJournalWriter`: `AuditActor` (only `user_id` + `role`, projected from the validated principal) and server-generated UUIDv4 request IDs bound through `AuditContext`; the approved §16.7 action/outcome/reason matrix, actor/target rules and metadata allowlist enforced before any append; `begin_mutation` → `MutationIntent`, `record_result`/`record_applied`/`record_not_applied`/`record_unknown`, `record_login`/`record_logout`/`record_denied`, and the `record_best_effort` wrapper with sanitized warning logs. Intent/result correlation, the three distinct outcomes, `AuditUnavailableError` (`AUDIT_UNAVAILABLE`) and `AuditResultUncertainError` (`AUDIT_RESULT_UNCERTAIN`) preserve the approved fail-closed semantics; no record path, OS text, username, token or biometric value can be recorded or logged.
* `tests/test_audit_service.py` — 40 offline tests: context/actor projection and request-ID validation, exhaustive mutation (320), login (80) and logout (80) combination matrices, applied/not-applied/unknown results, correlation and single-use intents, metadata allowlist/types/bounds, login-failure username omission, denied metadata, writer-unavailable/poisoned/ambiguous-write mapping, sanitized errors/logs and a full `verify_chain`.

### Changed

* `docs/AUDIT_JOURNAL_DESIGN.md` — status header, §13 P5.5.4 row and new §18 record the service, its policy, intent/result and uncertainty semantics, logging and limitations.
* `docs/PHASE5_IMPLEMENTATION_PLAN.md`, `DEVELOPMENT_STATUS.md` (Step 66), `ARCHITECTURE.md` D29 — P5.5.4 recorded as implemented and awaiting review.

### Notes

* No HTTP route, request parsing, database access, business mutation, manifest, archive, rotation, verifier CLI, restricted mode or frontend change was added; the service is not wired into any route.
* P5.5.4 is **not accepted**: no Git operation was performed and the changes are unstaged.
* Known limitations: the issued-intent registry is process-local in-memory, `endpoint` templates are trusted from the caller, and writer failures are surfaced only through typed service errors and sanitized logs until P5.5.5 maps them to HTTP.

### Verified

* `tests/test_audit_service.py`: 40 passed, 0 failed, 0 skipped.
* Audit schema + writer + service regression: 277 passed.
* Full backend suite: 3368 passed, 32 skipped, exit 0 (357.29 s).
* `git diff --check`: clean. No linter or type checker is configured.

## [Unreleased] — Phase 5, P5.5.3: durable audit journal writer

### Added

* `src/audit_writer.py` — `AuditJournalWriter`, a route- and service-independent durable writer for `data/audit/audit.jsonl`: initialization only when no manifest/archive history exists, full startup verification (UTF-8/JSON/schema, `verify_chain`, duplicate audit ids, non-decreasing timestamps), append via canonical JSON + one newline + flush + `os.fsync`, state advanced only after durability, a module-level process lock plus a non-blocking OS advisory lock, and permanent poisoning on any ambiguous write/flush/fsync/short-write/size-or-inode change. Typed sanitized errors (`Unavailable`, `Corrupt`, `Integrity`, `Poisoned`, `Contended`); no repair, truncation, retry or rollback.
* `tests/test_audit_writer.py` — 66 focused tests covering initialization, startup verification, append/canonical output, durability-state ordering, injected failures and poisoning (OS and unexpected non-OS exceptions), journal replacement, lock contention/release, and thread/two-writer concurrency.

### Changed

* `.gitignore` — excludes the runtime audit journal (`data/audit/**`), consistent with the attendance journal.
* `docs/AUDIT_JOURNAL_DESIGN.md` — status and new §17 record the implemented writer, its API, initialization/verification, append and durability boundary, locking model, poisoning/recovery, failure table, segment/timestamp rules, tests and limitations; §7 and §13 point at the implementation.
* `docs/PHASE5_IMPLEMENTATION_PLAN.md`, `DEVELOPMENT_STATUS.md` (Step 65), `ARCHITECTURE.md` D28 — P5.5.3 recorded as implemented and awaiting review.
* **Review corrections (round 1)** — every unexpected write/flush/`fsync` exception now poisons the writer (not only `OSError`), pre-write failures stay sanitized and non-poisoning, and the journal path must still name the opened file before writing and after `fsync` (device/inode, size fallback); nine regression tests added.

### Notes

* No manifest, archive, rotation, retention tooling, verifier CLI, HTTP route, restricted-mode wiring, database change or migration was added. The writer is not yet called by any route.
* P5.5.3 is **not accepted**: no Git operation was performed and the changes are unstaged.

### Verified

* `tests/test_audit_writer.py`: 66 passed, 0 failed, 0 skipped.
* `tests/test_audit_schema.py`: 172 passed.
* Full backend suite: 3329 passed, 32 skipped, exit 0 (276.18 s) — baseline 3263 + 66 new tests.
* `git diff --check`: clean. No linter or type checker is configured.

## [Unreleased] — Phase 5, P5.5.2 correction: `YYYY-MM-NNN` segment identity

### Changed

* `src/audit_schema.py` — `segment_id` is now `YYYY-MM-NNN` (allocation month plus a `001`–`999` ordinal; `000` and four-digit ordinals rejected, month-only ids rejected). `verify_chain` no longer compares segment labels lexically; it still rejects a repeated segment id and still requires predecessor-hash linkage, global sequence continuity, segment-local restart at 1 and `segment_sequence == 1` at each boundary. Order comes from the hash chain and sequences; manifest seal order arrives in P5.5.7.
* `tests/test_audit_schema.py` — fixtures moved to the new format; the known-answer digest was recomputed; the ascending-lexical test was replaced. New coverage: same-month multi-segment chains and their boundary links, repeated ids with otherwise valid hashes/sequences, ordinal `000`/`1000`/`999`, month-only ids, non-lexical label order, and a timestamp month differing from the allocation month. 172 tests total.
* `docs/AUDIT_JOURNAL_DESIGN.md` — §2/§4/§15 record the approved format and the removal of label ordering; §16 is now the applied correction record with the test list; §9.3/§9.4 state how a fresh ordinal is allocated on rotation and recovery.
* `docs/PHASE5_IMPLEMENTATION_PLAN.md`, `DEVELOPMENT_STATUS.md` (Step 64 follow-up), `ARCHITECTURE.md` D27 — describe the applied correction.

### Notes

* No writer, journal file, manifest, rotation, CLI, route integration or database change was added. The schema still performs no I/O.
* P5.5.2 remains **awaiting review** (not accepted); P5.5.3 has not started.

### Verified

* `tests/test_audit_schema.py`: 172 passed, 0 failed, 0 skipped.
* Relevant existing JSONL/serialization suites: 175 passed.
* Full backend suite (`python -m pytest -q`, project venv): 3263 passed, 32 skipped, exit 0 — +13 from this correction, no regressions.
* `git diff --check`: clean. No linter or type checker is configured.

## [Unreleased] — Phase 5, P5.5.2 clarification: segment identity (documentation only)

### Changed

* `docs/AUDIT_JOURNAL_DESIGN.md` — new §16 records the review finding that `segment_id = YYYY-MM` (plus the no-repeat and lexicographic-order chain rules) cannot represent two rotations in one calendar month and would fail closed under P5.5.3; it recommends a unique `YYYY-MM-NNN` allocation identifier, states that segment order must come from global/segment sequences, predecessor links and the manifest rather than label comparison, forbids any timestamp-to-segment month equality rule, and specifies the full P5.5.4 action/outcome/reason enforcement matrix and the tests to add. §2/§4 and the status header point at the pending decision.
* `docs/PHASE5_IMPLEMENTATION_PLAN.md` (status, §2, §9.2, §9.7), `DEVELOPMENT_STATUS.md` (Step 64 follow-up) — record the open decision without marking P5.5.2 accepted.

### Notes

* Documentation only: no change to `src/audit_schema.py`, `tests/test_audit_schema.py`, the writer, manifest, rotation or any route.
* At the time of that review the correction was pending owner approval; it has since been approved and applied (entry above). P5.5.3 had not started.

`src/audit_schema.py`, `tests/test_audit_schema.py` and design §16 were subsequently updated in the `YYYY-MM-NNN` correction entry at the top of this file.

### Verified

* `tests/test_audit_schema.py`: 159 passed, 0 failed, 0 skipped (code unchanged).
* `git diff --check`: clean.

## [Unreleased] — Phase 5, P5.5.2: audit event schema and hash-chain primitives

### Added

* `src/audit_schema.py` — pure P5.5.2 primitives: closed action/outcome/reason-code/source/target-type vocabularies; a frozen, fully validated `AuditEvent` with the approved nullable-pair and identifier rules (including login failures using `target_type="account"` and `target_id=null`); the metadata allowlist with scalar-only, 16-key and 1 KiB bounds; the 8 KiB record bound; a single canonical JSON serializer; SHA-256 record hashing over the canonical body excluding `record_hash` with constant-time comparison; and `verify_chain` for genesis, predecessor links, global and segment-local sequences and segment ordering. No I/O.
* `tests/test_audit_schema.py` — 159 focused tests: vocabularies, schema/nullability/metadata rules, timestamp normalization, canonicalization, a fixed known-answer digest, tamper detection and every chain-rule failure mode.

### Changed

* `docs/AUDIT_JOURNAL_DESIGN.md` — status now records the approved P5.5.1 design and the P5.5.2 implementation; §14 replaces the open questions with the seven owner decisions (no usernames on login failures, restricted-mode startup, `authz.denied` route-template metadata, ≥365-day archive-only retention, missing declared segments block writes, approved audit error codes, and an explicit unknown-outcome message); new §15 documents the implementation notes.
* `docs/PHASE5_IMPLEMENTATION_PLAN.md`, `DEVELOPMENT_STATUS.md` (Step 64), `ARCHITECTURE.md` D27 — P5.5.2 recorded as implemented and awaiting review; P5.5.3 and later remain not started.

### Notes

* No filesystem write, writer, journal file, manifest, rotation, verifier CLI, route integration or restricted-mode wiring was added. No database schema, migration, dependency or configuration changed.
* P5.5.2 is **not accepted**: no Git operation was performed and the changes are unstaged.

### Verified

* `tests/test_audit_schema.py`: 159 passed, 0 failed, 0 skipped.
* Relevant existing JSONL/serialization suites (`test_attendance_store`, `test_attendance_persistence`, `test_schema_contract`, `test_attendance_report_cli`): 175 passed.
* Full backend suite (`python -m pytest -q`, project venv): 3250 passed, 32 skipped, exit 0 — +159 from the new tests, no regressions. No linter or type checker is configured in this repository.

## [Unreleased] — Phase 5, P5.5.1: audit journal design (documentation only)

### Added

* `docs/AUDIT_JOURNAL_DESIGN.md` — the authoritative P5.5.1 decision record: confirmed architecture, exact event schema and closed vocabularies, canonical JSON/SHA-256 rules, global `sequence` versus segment-local `segment_sequence`, genesis and cross-segment linkage, writer-trust and poisoning rules, crash/corruption behaviour, the intent/result mutation protocol with confirmed-applied/confirmed-not-applied/unknown outcomes, the HTTP contract (`AUDIT_UNAVAILABLE`, `AUDIT_RESULT_UNCERTAIN`), best-effort event policy, restricted-mode startup, archive-only ≥365-day retention with operator rotation and a separate manifest, the read-only verifier contract, the test matrix and P5.5.2–P5.5.8 exit criteria.

### Changed

* `docs/PHASE5_IMPLEMENTATION_PLAN.md` §9 — summary corrected to match the design record (full-chain verification before writing, no trusted tail/checkpoints, writer poisoning, three-way mutation outcomes, intent/result HTTP codes, no username retention on login failures, scalar metadata allowlist, bounded records, distinct manifest schema, no `audit.verify`/`audit.rotate`/`next_segment`, exit codes 0/2/3/4) and a P5.5 sub-milestone table added; P5.4.10 is now recorded as accepted in `b0583df`.
* `DEVELOPMENT_STATUS.md` — new Step 63 for the P5.5.1 design (planning only), with the milestone table showing P5.5.1 design complete and awaiting owner review; P5.4.10 marked accepted/committed.
* `ARCHITECTURE.md` — new decision record D27 describing the audit journal design.

### Notes

* Documentation only: no source, test, schema, migration, dependency or configuration change, and no Git operation.
* No P5.5 implementation exists. Startup verification, writer poisoning, rotation and the verifier CLI are design requirements, not implemented behaviour. Phase 5 is not complete.

### Verified

* Cross-document review of schema, vocabulary, failure/crash states, manifest separation and the mutation/HTTP contract. No test suite was run because no code changed.

## [Unreleased] — Phase 5 milestone reconciliation (documentation only)

### Changed

* `docs/PHASE5_IMPLEMENTATION_PLAN.md` — reconciled the Phase 5 top-level milestones into one consistent roadmap (P5.1 decisions, P5.2 identity/persistence, P5.3 authentication primitives, P5.4 authentication API, P5.5 audit, P5.6 user administration, P5.7 frontend authentication, P5.8 role-aware UI/hardening, P5.9 final review). The older §2 description (P5.4 = session service, P5.5 = login/logout, P5.6 = RBAC, P5.7 = frontend/acceptance) is superseded, while the P5.4.1–P5.4.10 history in §8 and every earlier implementation record remain intact. Added the P5.5 audit-journal scope, approved failure policy, boundaries, test plan and acceptance criteria, plus the P5.6–P5.9 boundaries. No P5.4.11 is created.
* `DEVELOPMENT_STATUS.md` — added the reconciled milestone status table, marked P5.4.10 as implemented but **awaiting owner review** (not accepted, still uncommitted), identified P5.5 as the next implementation milestone, and kept Phase 5 explicitly incomplete. Step 62 now carries the same review status.

### Notes

* Documentation only: no application source, test, schema, dependency or configuration change, and no Git operation.
* P5.5 (audit journal) is **not implemented**; the section added to the implementation plan is planning text only. P5.6–P5.9 remain future work and Phase 5 is not complete.

## [Unreleased] — Phase 5, P5.4.10: backend RBAC and business route protection

### Added

* `src/authz.py` — the single authorization policy: `Permission` (exactly `employees:read`, `employees:create`, `employees:update`, `employees:deactivate`, `attendance:read`, `attendance:checkout`, `audit:read`, `users:manage`), the immutable `ROLE_PERMISSIONS` table (`MappingProxyType` of `frozenset`s) for the four approved roles, a pure `has_permission`/`enforce_permission` decision, and `permission_dependency(permission, get_principal)` — a FastAPI dependency factory that wraps the existing P5.4.4 session dependency and returns the validated `AuthenticatedPrincipal`. No inheritance, no wildcard, no default grant; unknown/non-`Role` roles, unknown permissions and `is_active=False` principals are denied.
* `src/api.py` — every business route (`POST/GET /employees`, `GET/PATCH /employees/{id}`, `POST /employees/{id}/deactivate`, `GET /attendance`, `POST /attendance/{id}/checkout`) now carries one `guard(<permission>)` dependency built from a single identity resolver; `GET /health` stays anonymous and login/logout/me keep their own contracts. New sanitized handler `handle_permission_denied` → `403 PERMISSION_DENIED` with the existing `X-Request-ID`. `create_app` gained the `principal_resolver` offline-test seam (identity source only; the permission checks still run).
* `tests/test_authz.py` (80) and `tests/test_api_rbac.py` (49) — the complete role × permission matrix with negative cases, unknown roles/permissions, immutability, dependency construction refusals, per-endpoint anonymous/authorized/denied integration, inactive principals, session outcomes (invalid/revoked/expired/inactive → 401, storage failure → 503, unexpected → sanitized 500), body/query/header elevation attempts, and the health/auth-route regressions.

### Changed

* Business responses for an anonymous caller are now the existing generic `401 AUTHENTICATION_REQUIRED` **before** any business call (previously the unauthenticated routes reached their services). `tests/test_api.py::test_unconfigured_database_is_reported_as_unavailable_not_success` asserts the new ordering while the 503 mapping stays covered by the existing handler contracts and the new RBAC suite.
* `tests/test_api_endpoints.py` injects a test Admin principal through the documented seam so the Phase 3 business-logic assertions keep exercising the authorized path unchanged.

### Notes

* Authorization uses only the validated server-side session principal; request bodies, query parameters and arbitrary headers cannot supply a role, permission or identity.
* No audit logging, no user-management API, no first-Admin provisioning, no frontend authentication or route guards, and no session/cookie/hash/throttle change. `audit:read` and `users:manage` are defined policy only — no endpoint consumes them in this milestone.

### Verified

* Focused: `tests/test_authz.py` + `tests/test_api_rbac.py` → **129 passed**, exit 0, no skips.
* Full backend suite: **3091 passed, 32 skipped** (pre-existing opt-in PostgreSQL tier), exit 0.
* `git diff --check` clean. Offline only: no PostgreSQL, browser, camera, deployment or multi-process validation.

## [Unreleased] — Phase 5, P5.4.9: login rate limiting

### Added

* `src/login_throttle.py` — process-local **fixed-window** login throttle. Five failed attempts per normalized username per 15-minute window (the approved `LOGIN_THROTTLE` values) are processed normally; from the fifth failure on the key is blocked. Keys come from `throttle_key_for`, which delegates to `src.user.username_key_for` (one normalization policy), and a value that cannot form a key (e.g. `"ab"`) shares one isolated bucket that can never block a real account. A successful sign-in deletes the key, an expired window starts clean, there is no permanent lockout, and `retry_after` returns whole seconds for `Retry-After`.
* `src/login_throttle.py` — concurrency and memory safety: time comes from `time.monotonic` via an injectable zero-argument clock (tests inject a fake, nothing sleeps); a `threading.Lock` guards check/record/reset, and `begin_attempt` *reserves* a slot before verification so `failures + in_flight` can never exceed five; expired entries are purged on every mutation and the tracked keys are capped, evicting the oldest windows first.
* `src/api_login.py` — `LoginService` takes the application's `LoginThrottle` (a private policy-limited instance if omitted), consults it **before** any lookup or Argon2id verification, counts only `AuthenticationRequired`, aborts its reservation for database/internal failures (so an outage is never a 429 and consumes no attempt), and resets the key after a successful issuance. Dummy-hash verification, rehash ordering and session issuance are unchanged.
* `src/api.py` — `429 LOGIN_RATE_LIMITED` handler with the fixed message `"Too many failed sign-in attempts. Try again later."` and a whole-second `Retry-After`; `_resolve_login_service` builds exactly one throttle per application and injects it into the single cached login service (`create_app` gains a `login_throttle` test seam). Trusted-Origin rejection still runs first, and logging stays request-ID only.
* `tests/test_login_throttle.py` (45) and 17 new `tests/test_api_login.py` tests — allowed/recorded/blocked flow, countdown, window expiry and exact boundaries, reset, per-username isolation, normalization parity with `username_key_for`, invalid-username bucket, 20-thread concurrency, reservation lifecycle and abortion, purge and key cap, configuration/clock validation, plus HTTP integration: 429 on the sixth attempt, no verification and no session while blocked, reset after success, unknown usernames, database failures not counted, `Retry-After` present and counting down, Origin still 403, request ID preserved, and no username/credential leakage in body or log.

### Fixed

* `src/login_throttle.py` — reservation finalisation is now bound to the window that issued it. `begin_attempt` returns a `Reservation` handle (key + entry generation), `LoginService` passes that handle back, and `abort_attempt`/`record_failure`/`record_success` accept it. A stale handle — from a window that expired, a key evicted by the cap, or a key reset by a concurrent successful sign-in — can no longer decrement a newer entry's `in_flight`, so finalising an old attempt cannot release another request's reservation. Releasing an aborted reservation still decrements `in_flight`, preserves the failures already counted, and removes an entry left with no failures and no reservations; a stale *failure* is still counted in the current window without touching its live reservations. Covered by new unit tests (single abort, four failures + abort, 250 repeated aborts, independent simultaneous aborts, one request not releasing another's slot, stale handle vs. a new window, stale failure, cap eviction, abort after reset) and an integration test where 25 database failures never produce a 429.

### Notes

* Counters are **process-local**: multiple application processes have independent counters. Distributed rate limiting (Redis or shared storage), IP throttling, CAPTCHA, MFA, account lockout and any database table or migration remain unimplemented, and no session/cookie/hash/role policy changed.
* Verified offline only: no live PostgreSQL, browser, camera, deployment or multi-process validation was performed.

### Verified

* Focused: `tests/test_login_throttle.py` + `tests/test_api_login.py` → **125 passed**, exit 0.
* Full backend suite: **2962 passed, 32 skipped** (pre-existing opt-in PostgreSQL tier), exit 0.
* No Python linter/type checker is configured in this repository; `git diff --check` clean.

## [Unreleased] — Phase 5, P5.4.8: authentication BFF proxy integration

### Added

* `frontend/src/lib/server/handler.ts` — one proxy transport shared by both entry points: explicit header allowlist (`accept`, optional `content-type`, `origin` for login/logout, `va_session` only for `/me` and logout), upstream status/body preservation, `Set-Cookie` playback via `Headers.getSetCookie()` for login/logout only, and a bodyless 204 path for logout.
* `frontend/src/app/api/v1/auth/[action]/route.ts` — same-origin authentication boundary at `/api/v1/auth/{login,me,logout}`. The `/api/v1` path is required because the session cookie is issued with `Path=/api/v1`; a `/api/backend` URL would never receive it.
* `frontend/src/lib/server/proxy.ts` — allowlist gains exactly `GET /api/v1/auth/me` and `POST /api/v1/auth/logout` (login already existed), plus `extractSessionCookie` (single well-formed `va_session` value, everything else dropped) and `upstreamSetCookieHeaders` (multi-value safe, never comma-joined).
* `frontend/src/lib/api/auth.ts` — typed `login`, `fetchCurrentUser` and `logout` over the existing transport, with `credentials: "same-origin"` and no token handling in JavaScript.
* `frontend/src/lib/api/types.ts` — `AuthUser` (`user_id`, `username`, `role`, `is_active`), `UserRole`, `parseAuthUser` and `parseLoginResponse`; an unrecognized role or extra shape is rejected as malformed rather than coerced.
* `frontend/src/lib/api/client.ts` — auth paths, a `direct` option for the `/api/v1` boundary, a shared error mapper and `requestVoid` so a 204 is never JSON-parsed.
* `frontend/tests/auth-bff.test.ts` (8) and `frontend/tests/auth-api.test.ts` (16) — BFF routing/method/allowlist behaviour, cookie forwarding and playback, 204 handling, error preservation, and the typed client's login/me/logout contracts.

### Changed

* `frontend/tests/proxy.test.ts` — the previous "drops the backend Set-Cookie" assertion is replaced by the milestone's contract: login and logout preserve `va_session` with `Path=/api/v1`, `HttpOnly`, `SameSite=Lax`, `Max-Age` and no `Domain`. New suites cover `/me` forwarding only the session cookie and logout's bodyless 204, 403/503 preservation and network failure.
* `frontend/src/app/api/backend/[...path]/route.ts` — now a thin adapter over the shared handler; its allowlist, query rules, identifier validation and error contract are unchanged.
* Business routes still receive no `Set-Cookie`, no `Origin` and no cookies: only the two session routes opt in.

### Verified

* Frontend suite: **33 files, 502 tests passed**, exit 0; `npm run typecheck` exit 0; `npm run lint` exit 0; `npm run build` exit 0 (`/api/v1/auth/[action]` server-rendered).
* `git diff --check` clean. Backend untouched, so the backend suite was not re-run.

### Notes

* No login page, logout control, auth context, protected-route middleware, RBAC UI or user management. Browser session cookies are now created and cleared through the proxy, but no UI exercises them yet.
* The cookie is applied by the browser from `Set-Cookie`; the frontend never reads it, so it cannot leak into JavaScript state or storage.
* Verified with mocked upstream responses only: no live backend, browser, PostgreSQL, TLS or deployment validation.

## [Unreleased] — Phase 5, P5.4.7: current-user (`/me`) API

### Added

* `src/api_me.py` — `GET /api/v1/auth/me`: `MeResponse` (exactly `user_id`, `username`, `role`, `is_active`, `extra="forbid"`) serialized with `model_dump(mode="json")` and returned with `Cache-Control: no-store`. Authentication reuses `make_session_dependency` and `AuthenticatedPrincipal`, so the existing `SessionService.validate_session` is the only validator and no token is read, digested or logged here. `current_principal_dependency` resolves the service lazily on first request; `register_me_route` registers the route exactly once.
* `tests/test_api_me.py` (33 tests) — the four-field contract and role serialization, request ID and `no-store`, no cookie set or cleared, client-supplied identity in query/headers ignored, the full 401 matrix (missing, empty, malformed, unknown, revoked, idle- and absolute-expired, inactive, vanished) proven byte-identical, credential/session leakage checks, sanitized 503 for storage failures and 500 for an unexpected service fault, single registration, `GET`-only method behaviour, anonymous `/health`, and unchanged Origin requirements on login/logout.

### Changed

* `src/api.py` — registers the current-user route and extends the approved inventory from ten to eleven routes (`GET /auth/me`). No business route is protected and no middleware, CORS or caching layer was added.

### Verified

* Focused (`/me` + API + login + logout + auth + cookie suites): **204 passed**.
* Full backend suite: **2900 passed, 32 skipped**, exit 0 (the 32 skips are the pre-existing opt-in PostgreSQL tier).
* `git diff --check` clean. No frontend file changed, so the frontend suite, typecheck, lint and build were not re-run.

### Notes

* Read-only `GET` with no Origin/CSRF requirement; the login/logout trusted-Origin policy is unchanged and no frontend proxy allowlist entry was added.
* No RBAC enforcement, business-route protection, session refresh/sliding changes, session- or user-management endpoints, frontend `/me` integration, throttling or audit logging.
* Verified offline only: no live PostgreSQL, browser, TLS or deployment validation.

## [Unreleased] — Phase 5, P5.4.6: logout API

### Added

* `src/api_logout.py` — `POST /api/v1/auth/logout`: `perform_logout` reads the raw token only from the `va_session` cookie, revokes exactly that session through the existing `SessionService.revoke_session` (`revoke_all_for_user` is never called), and returns `204 No Content` with the approved deletion cookie from `clear_session_cookie` (name/path/HttpOnly/SameSite/Secure policy unchanged, no `Domain`, `Max-Age=0`, epoch `Expires`). `register_logout_route` reuses `require_trusted_origin_dependency`, so the route registered exactly once is guarded by the same exact-Origin rule as login.
* `tests/test_api_logout.py` (38 tests) — valid-session revocation of the presented session only, cookie attributes (name, path, HttpOnly, Lax, Secure policy, no Domain, epoch expiry), no-body 204, idempotent success for absent/empty/malformed/unknown/already-revoked/expired sessions, repeated logout, the full Origin reject matrix with no revocation and no cookie on 403, sanitized 503 and 500 with the cookie retained, query/body tokens ignored, registration count, request-ID correlation and logging hygiene.

### Changed

* `src/api.py` — registers the logout route and extends the approved inventory from nine to ten routes (`POST /auth/logout`); a `session_service` offline-test seam and a lazy `_resolve_session_service` (existing `build_session_service`) were added. No business route is protected and no authentication middleware was added.

### Verified

* Focused (`tests/test_api_logout.py` + `tests/test_api.py` + login/auth/cookie suites): **170 passed**.
* Full backend suite: **2866 passed, 32 skipped**, exit 0 (the 32 skips are the pre-existing opt-in PostgreSQL tier).
* `git diff --check` clean. No frontend file changed, so the frontend suite, typecheck, lint and build were not re-run.

### Notes

* A database or unexpected failure during revocation returns the sanitized 503/500 **without** the deletion cookie: the server cannot confirm revocation, so the client keeps its cookie and may retry rather than being told it is signed out.
* No `/me`, RBAC, business-route protection, throttling, audit logging, frontend login/logout UI or BFF cookie integration. The proxy still drops `Set-Cookie`, so browser session handling remains API-level only.
* Verified offline only: no live PostgreSQL, browser, TLS or deployment validation.

## [Unreleased] — Phase 5, P5.4.5: login API, password rehash and trusted-origin validation

### Added

* `src/api_login.py` — `POST /api/v1/auth/login`: `LoginService` (lookup → one real Argon2id verification → refusal/rehash/issuance), `LoginRequest` (`extra="forbid"`, 1-64 char username, 1-1024 char password), `LoginResponse`/`LoginUser` (identity only), `LoginResult` (token excluded from `repr`), `DUMMY_PASSWORD_HASH` (one precomputed Argon2id hash of a discarded random value), `OriginNotAllowed`, the Origin guard and `build_login_service` (availability check before importing the repository/psycopg, no connection at construction).
* `src/origin.py` — strict RFC 6454 origin parser (`normalize_origin`) and exact allowlist matching (`origin_is_allowed`): `http`/`https` only, no userinfo, no path/query/fragment, valid host/port, canonical lowercasing, default port dropped; empty allowlist matches nothing.
* `src/config.py` — `TRUSTED_ORIGINS` (immutable per-environment defaults: development `http://localhost:3000`; testing/staging/production empty), the `ATTENDANCE_TRUSTED_ORIGINS` environment variable (comma-separated exact origins, parsed once by `load_settings`), and the single validated setting `AppSettings.login_trusted_origins` (canonicalised, duplicate-rejecting, malformed-rejecting; `None` selects the per-environment default and is resolved at construction). No wildcard and no switch that disables Origin validation.
* `src/user_repository.py` — `update_password_hash(user_id, password_hash)`: parameterised `UPDATE app_user SET password_hash = %s, updated_at = %s WHERE user_id = %s RETURNING user_id`, application-clock `updated_at`, `UserNotFound` for a missing row, driver errors propagated unchanged.
* `src/api.py` — registers the login route and the `handle_origin_not_allowed` handler (403 `ORIGIN_NOT_ALLOWED`), adds the `login_service` offline-test seam, and extends the approved inventory from eight to nine routes.
* `tests/test_api_login.py` (63 tests) and `tests/test_origin.py` (62 cases) — success, exact response body, cookie policy, lifetimes, indistinguishable 401s, dummy-hash parametrisation and reuse, rehash behaviour and failure, session failure, Origin accept/reject matrix (including trailing `?`/`#` and IPv6 zone identifiers), forwarded-header bypass, fail-closed staging/production, configured deployment origins, validation, request IDs, logging hygiene, and `build_login_service` failing closed on a missing/blank DSN without opening a connection or building a duplicate repository.
* `tests/test_user_repository.py` (+5 tests), `tests/test_config.py` (+19 cases) — the new repository method and the trusted-origin configuration, including `ATTENDANCE_TRUSTED_ORIGINS` load-time validation and the blank/unset fail-closed behaviour.
* `frontend/src/lib/server/proxy.ts`, `frontend/src/app/api/backend/[...path]/route.ts` — the allowlist gains exactly `POST /api/v1/auth/login`, which forwards the browser's `Origin` unchanged and carries a JSON body; no other route forwards `Origin`, and no other client header is passed through. `frontend/tests/proxy.test.ts` (+6 tests) pins that behaviour and documents that `Set-Cookie` is dropped.

### Changed

* Login is the first authenticated surface, but **no business route is protected** and no authentication middleware was added; the eight Phase 3 endpoints and the anonymous `/health` are unchanged.
* Corrective pass on the milestone: staging/production can now be given their exact origins through `ATTENDANCE_TRUSTED_ORIGINS` (previously there was no deployment path at all), the allowlist setting is one name (`login_trusted_origins`) across configuration, the guard, tests and docs, and an unknown `app_env` is refused at construction with `ConfigError` rather than a bare `KeyError`.
* `build_login_service` now constructs **one** user repository shared by the credential lookup and the session service instead of building a second one through `build_session_service`; the DSN check still happens before any repository or driver import.
* `src/origin.py` refuses a trailing `?`/`#` (which parsed as an empty query/fragment) and IPv6 zone identifiers; the login guard canonicalises configured entries directly, so an invalid entry raises instead of being silently dropped.

### Verified

* Focused: `tests/test_api_login.py` + `tests/test_origin.py` → **125 passed**; `tests/test_user_repository.py` + `tests/test_config.py` → **191 passed**; `tests/test_api.py` inventory passing.
* Full backend suite: **2827 passed, 32 skipped**, exit 0 (the 32 skips are the pre-existing opt-in PostgreSQL tier).
* Frontend: `npm test` → **31 files, 463 tests passed**, exit 0; `npm run typecheck` → exit 0; `npm run lint` → exit 0; `npm run build` → exit 0.

### Notes

* The same-origin proxy still rebuilds responses without `Set-Cookie`, so a browser cannot yet hold the session cookie: login is API-level only until the later BFF cookie milestone. No login page was added.
* No logout, `/me`, login throttling, RBAC, audit logging, first-admin provisioning, session renewal or business-route protection.
* Staging and production login fails closed by default; deployments must supply their exact dashboard origins through `ATTENDANCE_TRUSTED_ORIGINS` (no URL is invented, and an unset or blank value leaves login unavailable).
* Verified offline only: no live PostgreSQL, browser, TLS or deployment validation.

## [Unreleased] — Phase 5, P5.4.4.1: principal hardening and auth edge-case tests

### Changed

* `src/api_auth.py` — `AuthenticatedPrincipal` is now a minimal immutable principal with exactly four fields (`user_id`, `username`, `role`, `is_active`), projected from the validated session by `AuthenticatedPrincipal.from_session(...)`. It no longer retains the `User` or `UserSession` objects at all, so `password_hash`, `session_token_hash`, raw tokens and other session internals cannot reach `repr()`, `fastapi.encoders.jsonable_encoder()` or a future response body even if the principal is returned or logged. Dependency behaviour is unchanged: `va_session` cookie only, `SessionService.validate_session`, one sanitized 401 for every `AuthenticationError`, `DatabaseUnavailableError` still 503.
* `tests/test_api_auth.py` — the frozen-principal test now asserts `dataclasses.FrozenInstanceError` specifically (instead of the broad `Exception`), checks the four-field shape and asserts no `user`/`session` attribute remains.

### Added

* `tests/test_api_auth.py` — credential-free serialization test: `repr(principal)` and `jsonable_encoder(principal)` contain neither the password hash, the token digest nor the raw token, and encode exactly the four identity fields.
* `tests/test_api_auth.py` — empty `va_session=` cookie returns the standard sanitized 401 with no `Set-Cookie`.
* `tests/test_api_auth.py` — missing, malformed, unknown and revoked sessions all return 401 and never emit `Set-Cookie`.
* `tests/test_api_auth.py` — a non-authentication service fault (`ClockError` from a naive clock, raised by the real `SessionService`) stays a sanitized 500 `INTERNAL_ERROR` with `X-Request-ID`, no `Set-Cookie` and no token, digest, password hash or exception detail in the body.
* `ARCHITECTURE.md` — D25 records the credential-free principal and why the objects are dropped rather than masked; `docs/PHASE5_IMPLEMENTATION_PLAN.md` §8, `DEVELOPMENT_STATUS.md` — record P5.4.4.1.

### Verified

* Focused: `tests/test_api_auth.py` + `tests/test_api_cookies.py` → **43 passed**.
* Full backend suite: **2678 passed, 32 skipped**, exit 0.
* `git diff --check` clean; no dependency, schema, migration, frontend, cookie-policy or P5.3 primitive change; no route protected; P5.4.5 not started.

### Notes

* Still no login, logout, `/me`, RBAC, permission checks, CSRF/Origin validation, throttling, audit logging or first-admin provisioning; no route uses the dependency and `/health` remains anonymous.
* Verified offline only: no live PostgreSQL, browser, TLS or deployment validation.

## [Unreleased] — Phase 5, P5.4.4: session cookie and authentication dependency

### Added

* `src/api_cookies.py` — the only cookie writer: `set_session_cookie(response, token=..., settings=...)` and `clear_session_cookie(response, settings=...)`, both taking every attribute from `SESSION_COOKIE` / `AppSettings.session_cookie_secure` (`va_session`, path `/api/v1`, `HttpOnly`, `SameSite=Lax`, `Max-Age=43200`, no `Domain`, `Secure` in staging/production only). Deletion repeats the matching attributes with an empty value, `Max-Age=0` and an epoch `Expires`. A malformed token is refused (`SessionTokenError`); neither helper touches a body or a log.
* `src/api_auth.py` — `AuthenticatedPrincipal` (frozen `User` + server-side session row), `AuthenticationRequired`, `make_session_dependency(service)` (reads only the `va_session` cookie, delegates to `SessionService.validate_session`, ignores query/body/header/user-id/role input, issues and refreshes nothing) and `build_session_service(settings)` (lazy, availability-checked before the repository/psycopg imports, no connection at construction).
* `src/api.py` — `handle_authentication_required` renders one sanitized `401 AUTHENTICATION_REQUIRED` envelope with the `X-Request-ID` header and logs the request ID only; the handler is registered in `create_app`. No route uses the dependency.
* `tests/test_api_cookies.py` — 18 tests reading the real `Set-Cookie` header: name, path, `HttpOnly`, `SameSite=Lax`, `Max-Age=43200` (and equality with the 12-hour cap), `Secure` absent in development/testing and present in staging/production, no `Domain`, no unapproved attributes, deletion expiry and attribute matching, no token in a response body, malformed-token refusal and no logger in the module.
* `tests/test_api_auth.py` — 21 tests through `create_app()` with a real `SessionService` over in-memory repositories: missing cookie, valid identity, unknown/malformed/expired/absolute-expired/revoked/inactive/deleted refusals, repository failure staying `503 DATABASE_UNAVAILABLE` (and never becoming 401), client-supplied user IDs/roles ignored, query/header tokens rejected, no token/digest/password hash in responses or logs, request IDs on 200/401/503, six-request concurrency isolation, principal immutability, dependency validation, handler wiring and lazy composition.
* `ARCHITECTURE.md` — decision D25 records the cookie attributes, deletion semantics, dependency flow, failure mapping and what remains unimplemented.

### Changed

* `src/api.py` module docstring — the "no authentication" rule now states that P5.4.4 adds cookie utilities and a dependency but **no route uses them**, so the served inventory stays the approved eight endpoints.
* `docs/PHASE5_IMPLEMENTATION_PLAN.md` §8, `DEVELOPMENT_STATUS.md` — record P5.4.4 completion and the remaining P5.4.5+ scope.

### Verified

* Focused: `tests/test_api_cookies.py` + `tests/test_api_auth.py` → **40 passed**.
* Related: cookie/auth/session/token/user-session/API/request-context/config suites → **292 passed**.
* Full backend suite: **2674 passed, 32 skipped**, exit 0 (`git diff --check` clean).
* No database, migration, secret, camera, biometric, frontend or P5.3 primitive change; the P5.2/P5.3 repositories and `SessionService` are used as they are.

### Notes

* No `/auth/login`, `/auth/logout`, `/auth/me`, login throttle, CSRF, origin validation, RBAC, permission check, audit log, first-admin provisioning or route protection exists yet; the eight business endpoints remain unauthenticated.
* Nothing was verified against a live PostgreSQL instance, a browser or a TLS deployment: exceptions, expiry and storage failures are exercised offline.
* Cookies are `Secure` in staging/production while the local API serves plain HTTP by design; real cross-site behaviour, proxy forwarding and TLS remain untested.

## [Unreleased] — Phase 5, P5.4.3: request ID and correlation

### Added

* `src/api_request_context.py` — server-generated request IDs: `new_request_id()` (canonical UUIDv4 from `uuid.uuid4()`), `RequestIDMiddleware` (pure ASGI, ID created before routing, published in `scope["state"]` and a `ContextVar`, reset in `finally`), `current_request_id()`, `request_id_for(request)` and the `X-Request-ID` header constant.
* `src/api.py` — registers the middleware once in `create_app`; refusal and unexpected-error log lines now carry `request_id`; `handle_unexpected_error` attaches `X-Request-ID` itself because Starlette renders the catch-all 500 above user middleware.
* `tests/test_request_context.py` — 20 offline ASGI tests covering generation, uniqueness, UUID format, ignored caller-supplied IDs, header presence on success and on handled/unhandled errors, handler/context-variable access (async and sync), spoofed response headers, concurrency isolation, non-HTTP scopes, wiring, log correlation and sanitization.
* `ARCHITECTURE.md` — decision D24 records generation, access, header population, why inbound IDs are not trusted and the known limitations.

### Changed

* `tests/test_api.py` — the pre-existing `test_no_cors_middleware_installed` assertion is now `test_only_the_request_id_middleware_is_installed`: exactly one middleware (request IDs), still no CORS, authentication or authorization middleware. No assertion was weakened; the expectation was updated for the P5.4.3 requirement.
* `docs/PHASE5_IMPLEMENTATION_PLAN.md` §8, `DEVELOPMENT_STATUS.md` — record P5.4.3 completion.

### Verified

* Focused: `tests/test_request_context.py` + `tests/test_api.py` → **44 passed**.
* Full backend suite: **2638 passed, 32 skipped**, exit 0. No database, secret, camera or biometric access; no frontend, schema or P5.3 primitive change.

### Notes

* Request bodies, headers, cookies, credentials, tokens, hashes and employee/biometric data are never logged; correlation uses the request ID only.
* IDs are per-process evidence, not distributed tracing, are not persisted and are not a structured log field yet.
* No authentication, cookie, throttling, CSRF or RBAC behaviour was added.

## [Unreleased] — Phase 5, P5.4.2: authentication configuration

### Added

* `src/config.py` — `SessionCookieConfig` / `SESSION_COOKIE` (name `va_session`, path `/api/v1`, `HttpOnly` enforced as an invariant, `SameSite=Lax`, host-only/`domain=None`, `max_age_seconds=43_200`) with validated RFC 6265 name/path/domain syntax, rejection of the `__Host-`/`__Secure-` prefixes and of `SameSite=None` (both require `Secure` everywhere), and a `secure_for(app_env)` resolver that raises on an unknown environment instead of downgrading.
* `src/config.py` — `SECURE_COOKIE_ENVIRONMENTS` (`staging`, `production`) as a constant, not a switch; `AppSettings.session_cookie_secure` derives the cookie's `Secure` flag from it.
* `src/config.py` — `LoginThrottleConfig` / `LOGIN_THROTTLE` (5 failed attempts per 15-minute window keyed by normalized username) with plain-int/timedelta validation and sanity ceilings. Bounds only; no limiter.
* A per-instance invariant in `SessionCookieConfig.__post_init__` tying `max_age_seconds` to the absolute session lifetime (43,200 s = 12 hours), so no construction path — including direct construction — can produce a cookie lifetime that disagrees with the server-side cap.
* `tests/test_config.py` — 20 new test functions (75 collected cases, mostly parameterized) covering the session/cookie values, the four environment mappings, invalid environments, invalid cookie attributes, throttle bounds, frozenness and the absence of client-controlled switches.

### Corrected during P5.4.2 review

* Cookie `Domain`: every non-null value is now refused, including syntactically valid hostnames. The cookie is host-only by policy and has no override mechanism.
* `SameSite`: only `Lax` is accepted. `Strict`, `None` and every other value are refused; there is no configurable override.
* Cookie lifetime: the equality with the 12-hour absolute session lifetime is enforced in `__post_init__` for **every** constructed `SessionCookieConfig`, replacing the import-time check that protected only the module-level singleton. Frozen-dataclass behaviour is unchanged.

### Changed

* `docs/PHASE5_IMPLEMENTATION_PLAN.md` — new §8 records the P5.4 milestone breakdown with P5.4.2 complete.
* `DEVELOPMENT_STATUS.md` — Step 53 records the P5.4.2 configuration.

### Verified

* Focused: `tests/test_config.py` → **123 passed**.
* Full backend suite: **2581 passed, 32 skipped**, exit 0. No endpoints, middleware, cookie utilities, limiter, CSRF code, migrations or frontend files were added or changed.

### Notes

* Configuration only. No `/auth/*` route, no authentication dependency, no request-ID middleware, no cookie writer, no throttling logic and no CSRF validation exists yet (P5.4.3 onward).
* No `X-Forwarded-For` trust setting, request-ID trust setting, CSRF disable switch or permanent-lockout setting exists by design; a test asserts none of those names can appear in the configuration surface.

## [Unreleased] — Phase 5, P5.3: authentication primitives

### Added

* `argon2-cffi==25.1.0` — the one approved authentication dependency (Argon2id, Python 3.14 / Windows x64 wheels verified). Transitive `argon2-cffi-bindings` and `cffi` are resolved by pip and are not pinned separately.
* `src/config.py` — `PasswordHashingConfig` / `PASSWORD_HASHING` (Argon2id, memory 19,456 KiB, time 2, parallelism 1, salt 16 B, hash 32 B, minimum password 8 characters, defensive maximum 1,024) and `SessionPolicyConfig` / `SESSION_POLICY` (8-hour idle timeout, 12-hour absolute lifetime, 256-bit token entropy), both frozen and validated.
* `src/password.py` — `PasswordService.hash_password` / `verify_password` / `needs_rehash` with `PasswordPolicyError` and `InvalidPasswordHash`. Passwords are never trimmed or normalised; verification returns `False` only for a genuine mismatch and fails closed on malformed, non-Argon2id, wrong-version or over-budget stored hashes; the returned encoding is re-validated.
* `src/session_token.py` — `generate_session_token` (256 bits from `secrets`, 43 base64url characters), `session_token_digest` (lowercase SHA-256 hex for `CHAR(64)`), `is_valid_session_token` (strict 43-character/32-byte structural check) and `SessionTokenError`.
* `src/session_service.py` — `SessionService.issue_session` / `validate_session` / `revoke_session` / `revoke_all_for_user` with `IssuedSession`, `AuthenticatedSession` and typed `AuthenticationError` subtypes (`InvalidSessionToken`, `SessionExpired`, `SessionRevoked`, `UserInactive`, `UserUnknown`), plus `SessionIssueError` and `ClockError`. Activity slides the idle deadline but is clamped to `absolute_expires_at`; inactive and missing accounts are refused.
* `src/clock.py` — `utc_now` and the `Clock` callable seam so tests inject deterministic time.
* Offline suites `tests/test_password.py`, `tests/test_session_token.py`, `tests/test_session_service.py` — 90 tests using the real hasher and in-memory repository doubles with a mutable injected clock.

### Changed

* `requirements.txt` — adds the pinned `argon2-cffi==25.1.0` with its rationale; no other pin changed.
* `docs/PHASE5_IMPLEMENTATION_PLAN.md` — P5.3 marked completed with its delivered scope, decisions and verification status; next step is P5.4.
* `DEVELOPMENT_STATUS.md` — Step 52 records the P5.3 implementation.

### Verified

* Focused suites: **90 passed** (`tests/test_password.py`, `tests/test_session_token.py`, `tests/test_session_service.py`).
* Full offline suite: **2540 passed, 32 skipped**, exit 0. No live database, `.env`, secret, camera or biometric data was accessed.

### Notes

* Primitives only: there is no login/logout/me endpoint, no cookie, CSRF, throttling, RBAC, audit logging, user administration or frontend authentication, and no migration was executed.
* `validate_session` slides `expires_at` and records `last_seen_at`; it does not revoke expired rows (a sweep is later work).
* Argon2id cost was not benchmarked on target hardware; the approved parameters are OWASP's 19 MiB profile, not a measured latency budget.

## [Unreleased] — Phase 5, P5.2: identity data model and persistence

### Added

* `migrations/V002__security.sql` — `app_user` (identity, role `CHECK` in `Admin`/`HR Manager`/`Operator`/`Auditor`, active flag, application-authored timestamps) and `user_session` (`CHAR(64)` hashed-token primary key, `user_id` foreign key, sliding and absolute expiry, `revoked_at`, `last_seen_at`), with justified indexes on `user_session.user_id` and `user_session.expires_at` and no database timestamp defaults.
* `src/user.py` — `Role`, `User`, `normalize_username`, `username_key_for`, `UserValidationError` (NFKC normalisation, whitespace collapsing, case-insensitive key, 3–64 characters, control characters rejected, `password_hash` hidden from `repr`).
* `src/user_session.py` — `UserSession`, `is_valid_session_token_hash`, `SessionValidationError`.
* `src/user_repository.py`, `src/session_repository.py` — parameterised create/find/list/update and insert/find/touch/revoke/revoke-all operations with explicit error types; no hashing, issuance, auth dependency or endpoint code.
* `src/db_security_repository.py` — `open_user_repository` / `open_session_repository` with one connection per operation, commit on success and rollback on failure.
* `src/config.py` — `UserPaginationConfig` and `USER_PAGINATION` (default 50, maximum 100) so account listing is bounded.
* `docs/PHASE5_IMPLEMENTATION_PLAN.md` — Phase 5 milestones, approved decisions, P5.2 scope and open limitations.
* Offline test suites: `tests/test_user.py`, `tests/test_user_session.py`, `tests/test_user_repository.py`, `tests/test_session_repository.py`, `tests/test_db_security_repository.py`, `tests/test_migration_v002.py`, plus the shared fake in `tests/security_support.py`.

### Changed

* `src/schema_contract.py` — declares `app_user` and `user_session`, `CONTRACT_MIGRATION_VERSION = 2`, four required tables and the new migration-set digest (V001 is unchanged).
* `tests/test_schema_contract.py`, `tests/test_physical_schema.py`, `tests/test_api_physical_gate.py`, `tests/test_startup_schema.py`, `tests/test_db_migrate_executor.py`, `tests/test_db_migrate_executor_catalog.py`, `tests/test_run_migrations_cli.py`, `tests/test_negative_schema_scenarios.py`, `tests/test_provision_negative_schema_cases.py` — moved from a one-migration to a two-migration world (four contracted tables, pending `2`, applied `[1, 2]`).
* `tools/negative_schema_scenarios.py`, `tools/provision_negative_schema_cases.py` — security tables merged into the declared state, two-version applied history and shipped-checksum mappings.
* `DB_DESIGN.md` — new §12 documents the V002 identity schema and its constraints.

### Verified

* Full offline suite: **2450 passed, 32 skipped**, exit 0 (`.venv/Scripts/python.exe -m pytest tests/ -q`). No live database, `.env`, secret or dependency was used.

### Notes

* P5.2 stops at the data model. There is no password hashing, session issuance, login endpoint, authentication dependency or RBAC; P5.3 was not started.
* `V002__security.sql` has not been applied to PostgreSQL and the repositories have not been exercised against a live database — both remain unverified until a separately authorized run.
* The schema contract can express tables, columns and primary keys only; unique constraints, the foreign key, the role `CHECK` and indexes are asserted against the migration text in `tests/test_migration_v002.py`.

## [Unreleased] — Phase 4, P4.9: final regression and acceptance

### Verified

* `npx vitest run` exit 0 — **457 passed / 457**, 31 suites (49.66 s); `npm run lint` exit 0 — 0 problems; `npx tsc --noEmit` exit 0; `npm run build` exit 0 (static `/`, `/_not-found`, `/employees`; dynamic `/attendance`, `/overview`, `/system-status`, `/api/backend/[...path]`); `npm ls --depth=0` exit 0 — the same 15 pinned packages. All run in this milestone on `4629412` with a clean working tree.

### Changed

* `docs/PHASE4_IMPLEMENTATION_PLAN.md` — P4.9 milestone row marked completed, a new §10 records the final regression evidence and acceptance decision, and the earlier phase-status wording now points at it.
* `docs/PHASE4_DASHBOARD_PROPOSAL.md`, `frontend/README.md`, `DEVELOPMENT_STATUS.md` — record the acceptance decision, the verified results and the remaining deferred work.

### Notes

* **Phase 4 decision: `PHASE 4 ACCEPTED` for the documented dashboard scope** — four functional screens, exactly the eight approved API pairs, unchanged proxy controls, development-only fixtures, append-order attendance with the shared session fold, and a bodyless, single-flight, success-only-after-201 operator check-out.
* This is not a production-readiness claim. No authentication/RBAC, a loopback-only backend, no multi-process JSONL locking, no residual-session reconciliation, client-side attendance filtering/paging and manual `PERSISTENCE_UNCONFIRMED` verification remain, and live PostgreSQL/migrations, real-camera/biometric accuracy, real-browser and deployment validation were not performed.
* The review changed documentation only; no application code, test, dependency, backend, database or Git state was touched.

## [Unreleased] — Phase 4, P4.8: documentation-only closure

### Changed

* `docs/PHASE4_IMPLEMENTATION_PLAN.md` — the P4.8 milestone row now records completion by prior implementation, and a new §9 documents the closure: the eight approved routes, the four write workflows and the proxy security controls were already delivered in P4.4–P4.7.
* `docs/PHASE4_DASHBOARD_PROPOSAL.md`, `frontend/README.md`, `DEVELOPMENT_STATUS.md` — status and roadmap wording now record P4.8 as closed without new code.

### Notes

* **P4.8 status: COMPLETED — REQUIREMENTS SATISFIED BY P4.5–P4.7.** No new P4.8 implementation, test, dependency, proxy or API-contract change was required or made; the milestone changed documentation only.
* Phase 4 remains incomplete: P4.9 (final verification, documentation and acceptance review) is not started. All previously recorded limitations stand, including no authentication/RBAC, a loopback-only backend, manual `PERSISTENCE_UNCONFIRMED` verification, and no live PostgreSQL, real-camera/biometric, real-browser or deployment validation.

## [Unreleased] — Phase 4, P4.7: System Status screen

### Added

* `frontend/src/lib/api/health.ts` — typed `fetchHealth` over the existing `requestJson`/`API_PATHS.health`/`parseHealth`, accepting only `{ "status": "ok" }`, with a documented 8-second `AbortSignal.timeout` combined with the caller's signal and a distinct `HEALTH_TIMEOUT` failure that never mislabels an unmount as a timeout.
* `frontend/src/components/system-status/SystemStatusView.tsx` + CSS Module — loading, healthy (only after a validated response), unreachable, timeout, unexpected-response and server-error states, UTC last-attempt/last-success times, one guarded manual refresh, fixture-mode disclosure without a fabricated status, and an explicit scope panel naming what is not verified.

### Changed

* `frontend/src/app/(dashboard)/system-status/page.tsx`: the placeholder became the functional dynamic health screen, with fixture mode resolved on the server.
* `frontend/tests/routes.test.tsx`: System Status is no longer a placeholder; the route test now expects the health screen and the fetch mock answers `/health`.
* `frontend/README.md`, `docs/PHASE4_IMPLEMENTATION_PLAN.md`, `docs/PHASE4_DASHBOARD_PROPOSAL.md`, `DEVELOPMENT_STATUS.md`: document the health contract, the screen's states and the limits of a liveness check.

### Verified

* `npx vitest run` exit 0 — **457 passed / 457**, 31 suites; `npm run lint` exit 0; `npx tsc --noEmit` exit 0; `npm run build` exit 0 (dynamic `/system-status`); `npm ls --depth=0` exit 0 — the same 15 pinned packages.

### Notes

* The health endpoint is a liveness probe: it does not check PostgreSQL, schema or migrations, cameras, recognition, enrolment, authentication or deployment, and the page states that rather than inventing indicators. `GET /api/v1/employees` remains the honest database probe.
* No polling, automatic retry, reconciliation, backend change, proxy change or dependency was added; fixture mode never fabricates a healthy backend result.
* Live backend, real-browser and deployment validation remain unperformed.

## [Unreleased] — Phase 4, P4.6.6: final review and documentation corrections

### Changed

* `frontend/src/lib/fixtures/overview-fixtures.ts`, `frontend/next.config.ts` — corrected two stale doc comments only (the fixture journal is 25 events and FIX-003 is closed; the proxy arrived in P4.4, not P4.8). No code, contract or behaviour change.
* `frontend/README.md`, `docs/PHASE4_IMPLEMENTATION_PLAN.md`, `docs/PHASE4_DASHBOARD_PROPOSAL.md` — corrected statements that still described the dashboard as checkout-free or fixture mode as Overview-only, refreshed the milestone statuses and test counts, and added the P4.6.6 review section with its measured results.

### Verified

* `npx vitest run` exit 0 — **440 passed / 439**, 29 suites; `npm run lint` exit 0; `npx tsc --noEmit` exit 0; `npm run build` exit 0 (static `/`, `/_not-found`, `/employees`, `/system-status`; dynamic `/attendance`, `/overview`, `/api/backend/[...path]`); `npm ls --depth=0` exit 0 — the same 15 pinned packages.

### Notes

* Review-only milestone: no feature, proxy rule, API contract, backend/database file or dependency changed.
* Phase 4 decision: `PHASE 4 INCOMPLETE — BLOCKERS REMAIN`. P4.1–P4.6.5 are implemented and pass automated verification, but the System Status screen (P4.7) is still a placeholder and P4.8–P4.9 are not started. Live backend, real-browser and deployment validation remain unperformed.

## [Unreleased] — Phase 4, P4.6.5: operator check-out workflow

### Added

* `frontend/src/lib/attendance/checkout.ts` — the eligibility matrix (fixture mode, directory loading/unavailable, unresolved id, proxy-unsupported id, inactive employee, indeterminate or closed session, request already pending) with one explanation per refusal, plus operator-facing copy for every classified check-out failure and the informational cooldown default.
* `frontend/src/components/attendance/AttendanceCheckout.tsx` + CSS Module — one panel listing employees with journal events, their derived session state, a `Check out` action only when every rule holds, explicit reasons otherwise, a `role="status"` pending line, success/error messages and an explicit `Refresh journal` step for uncertain outcomes.

### Changed

* `frontend/src/components/attendance/AttendanceView.tsx`: renders the check-out panel for the loaded journal and passes the derived session states and a reload callback; the journal itself is still never edited and no optimistic event is inserted.
* `frontend/tests/attendance-page.test.tsx`: the unknown-employee assertions are now scoped to the journal table, because the check-out panel also renders names and ids.
* `frontend/README.md`, `docs/PHASE4_IMPLEMENTATION_PLAN.md`, `docs/PHASE4_DASHBOARD_PROPOSAL.md`, `DEVELOPMENT_STATUS.md`: document the operator check-out and its safety behaviour.

### Notes

* A check-out is confirmed in the shared dialog and sent exactly once through the existing `checkoutEmployee` client: no body, no `Content-Type`, no retry, no abort signal (cancelling a write mid-flight would invent exactly the uncertainty the UI must not create).
* Success is shown only after the service returns a validated check-out event and the journal reloads; the session closes only because the refreshed journal says so.
* `503 PERSISTENCE_UNCONFIRMED` is presented as uncertain: the event may or may not be recorded, it is never retried or described as success or definite failure, and the operator is asked to refresh the journal and verify the latest event first.
* Fixture mode offers no check-out action at all and never mutates a fixture record; no backend, proxy, database or dependency change was made.

## [Unreleased] — Phase 4, P4.6.4: read-only Attendance journal

### Added

* `frontend/src/lib/attendance/format.ts` — `YYYY-MM-DD HH:MM:SS UTC` timestamps, `Unavailable` for an unreadable one (never `Invalid Date`), explicit `Unknown type (…)` labels, session-state labels and UTC-day option labels.
* `frontend/src/lib/attendance/summary.ts` — journal counts (checks in/out, undated, unclassified, employees with events, open/closed sessions) and the distinct UTC days present, both computed from the shared fold.
* `frontend/src/components/attendance/` — `AttendanceView` (concurrent journal + full-directory load, abortable and request-tagged, fixture banner, torn-journal warning, two independent error panels with Retry, empty/no-match states), `AttendanceTable` (append order, resolved names with ids, UTC timestamps, current session state, stacked cards below 720 px), `AttendanceFilters` (four labelled selects, live count, reset) and `AttendancePagination` (client-side, 10/20/50/100), each with a CSS Module.
* `frontend/src/app/(dashboard)/attendance/page.tsx`: the placeholder became the read-only journal (`metadata.title = "Attendance"`, `dynamic = "force-dynamic"`).
* Tests: `attendance-page.test.tsx` (25), `attendance-table.test.tsx` (9) and `attendance-display.test.ts` (12) — 46 new tests.
* Earlier P4.6 commits (`0a8fd55`, `c0e5e77`) had already added `attendance/journal.ts`, `attendance/filters.ts`, `attendance/pagination.ts`, `classifyCheckoutError` and `checkoutEmployee`; this entry records the UI built on the first three.

### Changed

* `frontend/src/lib/fixtures/overview-fixtures.ts`: the attendance fixture grew to 25 deterministic events over three UTC days for `FIX-001`…`FIX-006`, covering both event types, open and closed sessions, an inactive employee with a historical open session, one undated record, and a record at the fixture clock instant so two clocks never produce identical data. `fixtureEmployees`, `FIXTURE_LABEL` and `isFixtureModeEnabled` are unchanged.
* `frontend/tests/routes.test.tsx`: Attendance is no longer asserted as a placeholder; the route test now expects the functional journal.
* `frontend/README.md`, `docs/PHASE4_IMPLEMENTATION_PLAN.md`, `docs/PHASE4_DASHBOARD_PROPOSAL.md`, `DEVELOPMENT_STATUS.md`: document the read-only journal, its client-side filters and paging, the fixture behaviour and the remaining limitations.

### Notes

* The page is read-only: it renders no checkout control, imports no mutation and issues no POST/PATCH/PUT/DELETE. `checkoutEmployee` and its error classifier remain unused by the UI.
* The whole journal is downloaded once and filtered/paged in the browser because the API has no attendance query parameters; a large journal will eventually need a backend-side limit.
* The session filter has no `unknown` option (the shared filter contract has none), so stateless events appear only under `All statuses` while the table labels them `Unknown`.
* No live backend or browser verification: the FastAPI startup gate needs PostgreSQL, so all evidence is from mocked responses and development fixtures.

## [Unreleased] — Phase 4, P4.5: Employees management

### Added

* `frontend/src/lib/employees/validation.ts` — employee form rules. The identifier rule **delegates to the proxy's own `isSafeEmployeeId`** instead of copying it, so the form accepts exactly what the proxy can address and the two cannot drift. Ids are never trimmed, case-folded or otherwise normalised, and values such as `0007`, `emp-0001` and `EMP_1.2` remain valid.
* `frontend/src/lib/employees/format.ts` — UTC `YYYY-MM-DD` creation dates, the explicit `Not recorded` placeholder for a nullable `created_at`, `Unavailable` for an unreadable timestamp (never `Invalid Date`), and status labels.
* `frontend/src/lib/employees/errors.ts` — API failure → form-field mapping: `EMPLOYEE_EXISTS` to the id field, `body.`-prefixed pydantic locations stripped before matching, unmappable field errors preserved as a general message, and proxy refusals (`PROXY_REQUEST_INVALID`, 413) never presented as backend field validation.
* `frontend/src/lib/api/employees.ts` — `createEmployee` (POST, three contracted fields, `is_active: true`, no `created_at`), `fetchEmployeeById`, `renameEmployee` (PATCH with `full_name` only) and `deactivateEmployee` (POST, no body), all through `requestJson`, `API_PATHS` and the existing `ApiError`.
* `frontend/src/components/ui/{TextField,ConfirmDialog,StatusMessage}` — the primitives P4.5 actually needed: a labelled input with hint/`aria-describedby`/`aria-invalid` error, a `role="dialog"` confirmation with focus to Cancel, Tab trap, Escape and focus restoration, and a status/alert region that only reports success after the API resolves.
* `frontend/src/components/employees/` — `EmployeesView` (keyset paging with a cursor history, abortable and request-tagged fetches), `EmployeeTable` (a semantic table restyled into stacked cards below 720 px), `PaginationControls`, `CreateEmployeeForm` and `EmployeeDetail` (detail read plus rename and a deactivate hand-off), each with a CSS Module.
* Tests: `employee-id.test.ts`, `employees-errors.test.ts`, `employees-api.test.ts`, `employees-directory.test.tsx`, `employees-create.test.tsx`, `employees-rename.test.tsx` and `employees-deactivate.test.tsx` — 65 new tests.

### Changed

* `frontend/src/app/(dashboard)/employees/page.tsx`: the placeholder became the functional directory (`metadata.title = "Employees"`).
* `frontend/src/components/ui/Button.tsx`: accepts a `ref` (React 19 ref-as-prop) so the dialog can move focus to Cancel. No visual or behavioural change otherwise.
* `frontend/tests/routes.test.tsx`: the Employees placeholder assertions were replaced with a check that the route renders the directory; Attendance and System Status remain placeholders.
* `frontend/README.md`, `docs/PHASE4_IMPLEMENTATION_PLAN.md`, `docs/PHASE4_DASHBOARD_PROPOSAL.md`, `DEVELOPMENT_STATUS.md`: document P4.5, the employee-ID compatibility policy, keyset pagination limits and the irreversible deactivation.

### Notes

* Deactivation is guarded by a confirmation dialog that names the employee and states that the API has no reactivation endpoint. Success is displayed only after the response returns; the backend operation stays idempotent.
* Existing employee records whose identifiers violate the proxy policy are listed with detail/rename/deactivate disabled and an explanation. They are not hidden, no proxy rule was relaxed and no operation is claimed to have succeeded.
* Pagination never derives a total from `count` (the page length), offers no search or sorting (the API supports neither), and treats a full final page followed by an empty page as normal.
* No employee fixtures were added: the development fixture gate still covers the Overview only, so live employee failures stay distinguishable from an empty directory.
* No dependency was added, upgraded or removed (15 packages, `npm ls --depth=0` exit 0). No Python, proxy-policy, database, secret, camera or biometric change, and no Git operation. P4.6 and later were not started.

## [Unreleased] — Phase 4, P4.4: typed API client, secure proxy, fixtures and Overview

### Added

* `frontend/src/lib/api/` — the typed contract layer: `types.ts` (interfaces plus `parse*` runtime validators for employees, employee pages, attendance, health and the error envelope, including the nullable `created_at`, the page-length `count` and the top-level `fields` array), `errors.ts` (`ApiError` distinguishing `network`, `http`, `malformed` and `unknown`), `client.ts` (one same-origin URL builder, envelope parsing, abort support), `employees.ts` (keyset paging that follows `next_after`, asks for 100 per page and refuses a repeated cursor or an over-long walk) and `attendance.ts` (the whole journal, with no invented pagination).
* `frontend/src/app/api/backend/[...path]/route.ts` plus `frontend/src/lib/server/proxy.ts` — the same-origin proxy: an allowlist of exactly the eight published method/path pairs, identifier validation and single re-encoding, `after`/`limit` as the only accepted query, bodies only for the two write routes (≤4 KiB) and never for checkout, `redirect: "manual"` so a redirect becomes a sanitized `502`, validated bare-origin `BACKEND_BASE_URL`, and sanitized `502`/`504`/`500` failures that expose neither the origin nor a stack trace. No CORS is added and responses are `no-store`.
* `frontend/src/lib/fixtures/overview-fixtures.ts` and `frontend/src/lib/api/data-source.ts` — development-only synthetic data (six employees, a journal with open and closed sessions and an incomplete trailer) that matches the contract exactly, enabled only by `NODE_ENV=development` plus `DASHBOARD_DATA_MODE=fixtures`, resolved on the server so production builds and browsers cannot enable it.
* `frontend/src/lib/dashboard/overview.ts` — pure metric calculations: totals across all pages, active count, UTC-day event count, latest-event session folding with deterministic tie-breaking, and exclusion/counting of undated and unclassified events.
* `frontend/src/components/dashboard/{OverviewDashboard,MetricCard}` — the functional Overview: four derived figures, a persistent `FIXTURE DATA — DEVELOPMENT ONLY` banner, a journal-integrity warning, loading/empty/error/partial states, keyboard-operable Retry and Refresh, and no fabricated rate, trend, score or chart.
* Tests: `proxy.test.ts`, `api-client.test.ts`, `fixtures.test.ts`, `overview-metrics.test.ts` and `overview.test.tsx` — 99 new tests covering the allowlist and its refusals, redirect and timeout handling, envelope mapping, fixture gating and production refusal, pagination guards, UTC boundaries, session folding and every Overview state.

### Changed

* `frontend/src/app/(dashboard)/overview/page.tsx`: the placeholder became the functional dashboard. The page is `force-dynamic` and resolves the data-source kind on the server, so fixture mode can never be enabled by the client.
* `frontend/tests/routes.test.tsx`: the Overview placeholder assertions were replaced by checks that the route renders the functional dashboard, with fixture mode off by default. The Employees, Attendance and System Status placeholder checks are unchanged.
* `frontend/README.md`, `docs/PHASE4_IMPLEMENTATION_PLAN.md`, `docs/PHASE4_DASHBOARD_PROPOSAL.md`, `DEVELOPMENT_STATUS.md`: document the API layer, proxy policy, fixture gating, metric definitions and the P4.4 results.

### Notes

* Contract facts were read from the backend source, not assumed: event types are lowercase `check_in`/`check_out`, timestamps are UTC ISO-8601, `created_at` is nullable, the employee-list `count` is the page length, and attendance has no pagination.
* No dependency was added, upgraded or removed (15 packages, `npm ls --depth=0` exit 0). Verified: lint exit 0 (0 problems), typecheck exit 0, **184 tests passed / 184 in 12 suites** (from 85), and `next build` exit 0 with dynamic `/overview` and `/api/backend/[...path]`.
* Nothing was verified against a live backend: the FastAPI G2+G8 startup gate requires PostgreSQL, so all evidence comes from mocked responses and development fixtures. No browser was driven.
* No backend, database, secret, camera or biometric access, and no Git operation. P4.5 and later were not started.

## [Unreleased] — Phase 4, P4.3: application shell and navigation

### Added

* `frontend/src/app/(dashboard)/` — the dashboard route group with one shared layout: `/overview`, `/employees`, `/attendance` and `/system-status`, each rendering a clearly labelled structural placeholder, plus `src/app/not-found.tsx` for unmatched paths.
* `frontend/src/components/layout/` — `AppShell` (skip link, sidebar, header, drawer, `<main id="main-content">`), `Sidebar` (persistent desktop navigation with `aria-current="page"`), `Header` (menu trigger with `aria-expanded`/`aria-controls`, current-area label, theme toggle), `MobileNavigation` (modal drawer with scrim, close button, Escape and close-on-navigation) and `PagePlaceholder`, each with a CSS Module.
* `frontend/src/components/icons/NavIcon.tsx` — four inline SVG icons drawn with `currentColor` strokes, replacing the need for an icon package.
* `frontend/src/lib/navigation.ts` — the single source of truth for navigation: `NAV_ITEMS`, `DEFAULT_ROUTE`, `isActivePath` (exact or nested path, never a bare prefix) and `findNavItem`.
* `frontend/tests/` — four new suites: `navigation.test.ts`, `app-shell.test.tsx`, `mobile-navigation.test.tsx` and `routes.test.tsx`, covering landmarks, all four links and their hrefs, active state, skip link, the root redirect, every placeholder route, `aria-expanded`/`aria-controls`, focus movement, Escape, scrim dismissal and a full keyboard path.

### Changed

* `frontend/src/app/page.tsx`: the landing placeholder is replaced by a redirect to `DEFAULT_ROUTE` (`/overview`), so the root is never a shell without a selected area.
* `frontend/src/app/layout.tsx`: reduced to document structure — `<html>`, the pre-paint theme bootstrap and `<body>` — with a metadata title template; the header and `<main>` moved into the shell, and page metadata now supplies the area name.
* `frontend/README.md`, `docs/PHASE4_IMPLEMENTATION_PLAN.md`, `DEVELOPMENT_STATUS.md`: document the routes, the shell, the accessibility behaviour and the P4.3 verification results.

### Removed

* `frontend/src/app/layout.module.css`, `frontend/src/app/page.module.css` and `frontend/tests/home-page.test.tsx` — superseded by the application shell and the routes it hosts. The P4.2 theme and design-token suites are untouched.

### Notes

* No dependency was added, upgraded or removed (15 packages, `npm ls --depth=0` exit 0). Verified: lint exit 0 (0 problems), typecheck exit 0, **85 tests passed / 85 in 7 suites** (up from 56), and `next build` exit 0 with six static routes.
* Two failures were fixed in implementation rather than by weakening checks: `jest-dom`-only matchers (not in the approved stack) were replaced with plain DOM assertions, and a keyboard test now asserts the real tab order instead of assuming jsdom applies media queries.
* No backend, database, secret, camera or biometric access, and no Git operation. No dashboard data, proxy or authentication was implemented.

## [Unreleased] — Phase 4, P4.2: frontend scaffold and design system

### Added

* `frontend/` — the approved Next.js 16 App Router scaffold: `package.json` with every dependency pinned exactly (`next 16.4.6`, `react`/`react-dom 19.3.1`, `typescript 5.9.3`, `@types/node 24.19.2`, `@types/react`/`@types/react-dom 19.3.0`, `eslint 10.14.0`, `eslint-config-next 16.4.6`, `vitest 5.1.0`, `vite 8.3.8`, `jsdom 31.0.0`, `@testing-library/react 16.3.3`, `@testing-library/dom 10.4.2`, `@testing-library/user-event 14.6.9`), a committed `package-lock.json`, `tsconfig.json` (strict), `next.config.ts`, `eslint.config.mjs`, `vitest.config.mts` and `README.md`.
* `frontend/src/app/globals.css`: the design system as CSS custom properties — dark graphite + teal, a light theme that overrides every colour token, spacing, typography, radii, shadows, focus and transition tokens, a global `:focus-visible` ring and reduced-motion support. Every colour token is declared in both theme blocks.
* `frontend/src/lib/theme.ts`: framework-free theme primitives (`isTheme`, `parseThemePreference`, `resolveTheme`, `otherTheme`, `applyTheme`, `readStoredPreference`, `writeStoredPreference`, `systemPrefersDark`) plus `THEME_INIT_SCRIPT`, the pre-paint bootstrap that applies the stored or system theme before first paint so there is no flash.
* `frontend/src/lib/themeStore.ts` and `frontend/src/hooks/useTheme.ts`: the applied theme lives on `<html>` behind an external store read with `useSyncExternalStore` and a `null` server snapshot — no hydration mismatch, no effect-driven `setState`, OS changes followed only while the preference is `system`.
* `frontend/src/app/{layout,page,loading,error}.tsx` with their CSS Modules: a root layout carrying the theme bootstrap and a slim brand header, a landing placeholder that claims no dashboard functionality, a `loading.tsx` status region, and a sanitized `error.tsx` boundary that renders only Next's opaque digest.
* `frontend/src/components/ui/{Button,ThemeToggle}.tsx`: the design-system primitives — a four-variant, two-size button and an accessible, keyboard-operable theme toggle whose pre-mount label is stable.
* `frontend/tests/` — 56 tests over four suites (`theme.test.ts` 10, `theme-toggle.test.tsx` 6, `home-page.test.tsx` 2, `design-tokens.test.ts` 38) covering resolution precedence, persistence, keyboard operation, SSR safety and dual-theme token coverage.
* `docs/PHASE4_IMPLEMENTATION_PLAN.md`: the milestone roadmap (P4.1–P4.9) with the approved dependency set, delivered structure, token inventory, theme architecture, verification results and remaining constraints.

### Changed

* `docs/PHASE4_DASHBOARD_PROPOSAL.md`: rewritten from "proposal only, nothing installed" to the approved direction actually implemented — Next 16.4.6 / React 19.3.1 / TypeScript 5.9.3 / ESLint 10 flat config / Vitest + jsdom + Testing Library, the `frontend/` + `src/app/` layout, the verified Node 24.21.0 runtime, and the verified API contract facts (keyset employee paging, no attendance pagination, no employee name in events, bodiless checkout).
* `DEVELOPMENT_STATUS.md`: added Step 41 recording the P4.2 scaffold, exact versions, theme architecture, measured checks and what remains unbuilt.

### Fixed

* `frontend/src/hooks/useTheme.ts`: the initial implementation set state inside an effect, which the `react-hooks/set-state-in-effect` rule rejects; it was replaced with the external-store pattern rather than suppressing the rule.

### Notes

* `vite` was pinned to **8.3.8**, the version satisfying Vitest 5's required peer range (`^6.4 || ^7 || ^8`) on Node 24. `@eslint/eslintrc` was **not** needed: `eslint-config-next` 16 exports a flat config array directly.
* Verified: `npm ci`, `npm ls --depth=0`, `npm run lint`, `npm run typecheck`, `npm run test` (56/56) and `npm run build` all exit 0. No backend, database, biometric access or Git operation occurred; no dashboard screen, navigation or proxy was built.

## [Unreleased] — Phase 3, Step 40: eight implemented endpoints and S8 offline verification

### Added

* `src/attendance.py` (**additive** operator-authorized check-out): `AuthorizationSource` (`BIOMETRIC_VERIFICATION` / `OPERATOR_AUTHORIZATION`) and `OperatorAuthorization`, a frozen object that *cannot* be constructed as a biometric claim — passing the biometric source or a blank operator raises `AttendanceInputError`, and it carries no status, streak or window, so it is not a `TemporalVerificationResult` in disguise. `AttendanceEngine.operator_checkout()` is the approved additive engine path: it requires that authorization (a missing/`None`/wrong-typed one yields `AUTHORIZATION_REQUIRED` with no event and no state change), then applies **the same policy code** as the camera path — the shared `_refuse_inactive` gate, the open-session adjudication (in-memory marker → `open_session_lookup` hook → honest rejection) and the independent `check_out_cooldown_seconds` window. `AttendanceDecision` gained `reason_code` (stable `REASON_*` values) and `authorization`, populated only on the operator path so every pre-existing biometric decision keeps its exact shape. `update()` is untouched: it still requires a `VERIFIED` temporal result, and no temporal evidence is constructed anywhere.
* `src/api_service.py`: the composition layer the routes must not contain. `EmployeeQueryService` wraps the approved `EmployeeRepository` contract (validated structurally, so a fake can be injected offline while a wrong collaborator is still refused) and adds only the API-shaped questions — "duplicate → 409", "missing → 404", the keyset page envelope with `next_after`, and `EMPLOYEE_INVALID` for a non-positive page size. `AttendanceQueryService` reads through `AttendanceEventStore.load_events`, so the store's validation, torn-tail reporting and typed corruption errors apply unchanged; a corrupt journal is never repaired, rewritten, or presented as an empty history. `AttendanceQueryService.checkout` delegates the whole decision to `AttendanceEngine.operator_checkout`: it resolves the employee (404 stays its own concern), loads the journal once through the validated `load_events`, folds it, replays the open-session marker and the last check-out instant into a per-request engine instance through the engine's own `restore_open_session`/`restore_check_out_anchor` methods (so the cooldown is honoured without a second copy of the rule), supplies the explicit `OperatorAuthorization`, and appends only after the engine accepted. `CHECKOUT_COOLDOWN` joins the business-refusal codes; an unexpected decision status raises rather than being reported as a refusal or a success. `build_default_services` refuses with the connection layer's availability error **before** importing the repository, so the request path also keeps the API's offline import hygiene.
* `src/s8/verification.py`: the **S8** implementation of `S8-CONTRACT 1.2` — authorization gate, positive application-target proof (an explicit target may only restate the configured identity), test-target collision refusal, one connection, read-only established before any SQL verification read (`read_only` request and read-back → one `BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY` → `transaction_read_only`/`transaction_isolation` confirmed), then identity, server version (integer GUC, PG12 floor), the S2 catalog and catalog-derived ledger evidence, all captured on that one transaction; ROLLBACK and close happen **before** evaluation, which uses the existing G2 and S3 authorities plus the pinned digest and contract version. Catalog presence distinguishes absent / ordinary table / wrong kind, `to_regclass` only corroborates, and disagreement is `BLOCKED — DATABASE UNAVAILABLE`, never a definite failure. The seven approved outcomes are preserved verbatim, with additive reason categories; the concurrency limitation is always in the report; no advisory lock, no `verify_schema_locked`, no write of any kind, no retry.
* `tools/verify_schema_s8.py`: operator CLI. Without `--authorize-live-verification` it refuses with `BLOCKED — AUTHORIZATION REQUIRED` and exit `2` **before** settings are read, so an unauthorized run cannot even parse a DSN. Exit codes `0/2/3/4/5/6/7` map one-to-one onto the seven outcomes; `--report` refuses to overwrite an existing file; nothing is written implicitly.
* `tests/test_s8_verification.py`: 40 offline tests over synthetic connections — authorization, every target-identity refusal, one-attempt accounting, read-only ordering between `BEGIN` and the first catalog read, version floor, every ledger classification including wrong relation kinds and both directions of catalog/`to_regclass` disagreement, empty shipped and empty applied collections, test-marker precedence, pinned digest/version, the cleanup precedence matrix, `BaseException` cleanup, report redaction and the absence of advisory-lock or writing statements.
* `src/api_service.py` (concurrency): check-out runs its critical section (journal load → engine decision → durable append) under one module-level `threading.Lock`, closing the reachable in-process race between two overlapping requests; the second request re-reads the journal after the first append and is refused with `NO_OPEN_SESSION`/`CHECKOUT_COOLDOWN`, appending nothing.
* `tests/test_operator_checkout.py`: 29 offline tests for the corrected checkout architecture — authorized operator check-out (event type, authority marker), missing/`None`/wrong-typed/blank-operator authorization, an authorization that tries to claim biometric verification, unknown employee, inactive employee, no open session (with and without the hook), the check-out cooldown including its exact boundary, duplicate check-out, persistence failure (one attempt, no retry, nothing journaled), the service passing the explicit authorization to the engine, the unchanged biometric check-in decision shape, "operator_checkout takes no temporal verification input", "the service never constructs temporal evidence", and "the route contains no check-out business rules" — plus a deterministic two-thread concurrency test (a gated journal load holds the first request inside the critical section while the second is already running; the second must not issue its load, and exactly one `CHECK_OUT` reaches the journal).
* `tests/test_api_endpoints.py`: 24 offline tests — real `uvicorn` on an ephemeral loopback port, an in-memory repository double that raises the **real** typed repository errors, and the **real** `AttendanceEventStore` over a `tmp_path` journal, covering create/duplicate/invalid, keyset pagination, `PATCH` scope, deactivate, empty and corrupt journals, and every checkout outcome (404, 409 inactive, 409 no open session, 201 after check-in, 422 for a fabricated body).
* `docs/S8_CONTRACT_V1_2.md`: the corrected contract (revision 3) with the mandatory corrections C1–C6, including the resolved contradictions in read-only ordering, ledger relation kinds and target designation, the D-1…D-7 evidence table, the cleanup precedence matrix, the mandatory test matrix and an explicit acceptance review that records the three remaining decisions rather than inventing rules.
* `docs/PHASE4_DASHBOARD_PROPOSAL.md`: the Phase 4 scaffold proposal — Next.js App Router, TypeScript, CSS Modules, CSS custom properties, a typed API client behind a same-origin Route Handler proxy (so FastAPI keeps CORS disabled), the four screens with their real data sources, the exact pinned dependency list, and the explicit statement that **nothing is installed or created**.

### Changed

* `src/api.py`: all eight approved endpoints are implemented (none answers `501` any more). Requests are validated by `extra: forbid` models (`EmployeeCreateRequest`, `EmployeeUpdateRequest`, `CheckoutRequest`), so a client cannot supply `created_at`, an `is_active` on update, or a fabricated checkout event id; failures map to distinct sanitized codes (`EMPLOYEE_EXISTS`, `EMPLOYEE_NOT_FOUND`, `EMPLOYEE_INVALID`, `CHECKOUT_REJECTED` with `EMPLOYEE_INACTIVE`/`NO_OPEN_SESSION`, `ATTENDANCE_UNAVAILABLE`, `PERSISTENCE_UNCONFIRMED`, `PERSISTENCE_REJECTED`). `NOT_IMPLEMENTED_CODE` and the deferred-route docstrings are gone; the approved inventory, the loopback/`--print-bind` contract, the Windows single-process guard and the no-CORS/no-auth boundary are unchanged.
* `src/api.py`: no logic change was needed for the corrected checkout — the route already delegated to the service and already mapped any `CheckoutRejected` to `409 CHECKOUT_REJECTED` with a stable `reason`, so the engine's new `CHECKOUT_COOLDOWN` reason flows through the approved envelope unchanged (`201` only after the durable append). A test now asserts that the route body contains no check-out business rule.
* `tests/test_api.py`: the seven parametrized `501 NOT_IMPLEMENTED` assertions and `test_deferred_endpoint_rejects_arbitrary_body` were replaced by `test_endpoints_are_implemented_and_never_report_not_implemented` (never `501`, only documented codes on failure) and `test_unconfigured_database_is_reported_as_unavailable_not_success` (honest sanitized `503 DATABASE_UNAVAILABLE`), driven by a small unavailable-service double so the accepted `forbid_real_database` tripwire keeps holding. No other assertion in the file was changed or weakened.
* `README.md`: the API section now describes the implemented eight endpoints, the service-layer boundary, the pagination and error-code contracts, the checkout semantics and the unchanged security limitations, instead of "only health is implemented".

### Verified

* Focused: `tests/test_operator_checkout.py` → **29 passed**, `tests/test_attendance_engine.py` → **98 passed** (unchanged, the regression guard for the biometric path), `tests/test_api_endpoints.py` → **24 passed**, `tests/test_api.py` → **24 passed** (combined **175 passed**, exit 0). S8 remains **40 passed**. All offline: no connection, no driver in the API request path, no SQL executed, no camera.
* Full offline suite: `pytest -q` → **2325 passed, 32 skipped in 201.35s** (exit 0), +92 over the Step 39 baseline of 2233; the 32 skips are the unchanged opt-in Tier-2 and platform-specific items.

### Not claimed

* **No live database verification.** No PostgreSQL server was contacted, no migration was applied, no schema, permission, ledger or digest was read from a real database; S8's statements have never run against a server, and PostgreSQL 12+ remains an unverified live prerequisite. S7 live provisioning and S8 live verification stay **NOT VERIFIED — REQUIRES SEPARATE AUTHORIZATION**.
* **The checkout deviation is resolved.** `POST /attendance/{employee_id}/checkout` now runs through the approved additive engine path — `AttendanceEngine.operator_checkout` with an explicit `OperatorAuthorization` — instead of appending directly from the API service. No `TemporalVerificationResult` is constructed, mocked or inferred, operator authorization is represented separately from biometric verification and cannot be constructed as the latter, and the `check_out_cooldown_seconds` window applies again because the engine, not the service, owns that rule. The journal read, the policy decision and the append now run inside one module-level `threading.Lock` (`_CHECKOUT_CRITICAL_SECTION` in `src/api_service.py`): Starlette executes synchronous endpoints in a thread pool, so two overlapping check-out requests could otherwise both observe the same open session and both append a `CHECK_OUT`. The scope is stated honestly as **process-local** (the API is a single process by contract), the store keeps its unchanged cross-process no-exactly-once disclaimer, journal format, validation and fsync durability, and residual open sessions still require manual reconciliation (no automatic reconciliation anywhere).
* **Phase 4 is a proposal only.** No dependency was installed, no `package.json`, lockfile or frontend file was created; the Node/npm runtime was not inspected.

## [Unreleased] — Phase 3, Step 39: G8 S1–S5 contract, catalog probe, evaluator, executor integration and startup gate

### Added

* `src/schema_contract.py`: the immutable declarative contract for **G8** (physical schema compatibility verification, the gap G2 deliberately leaves open). It declares `employee` and `schema_version` with canonical `format_type` spellings (`text`, `boolean`, `integer`, `timestamp with time zone`), nullability, default semantics (`is_active` → `true`, `created_at` → **no** default per approved D2), primary keys, and no required secondary index (the primary-key index already serves the repository's keyset query). It also defines the prohibited-object policy — token-bounded, case-insensitive attendance/embedding/biometric/face/enrollment name patterns plus the exact `_phase3_test_guard` marker, while unrelated tables in `public` stay allowed — and `migration_set_digest()`, a pure SHA-256 over caller-supplied `(version, checksum)` pairs.
* `tests/test_schema_contract.py`: 60 offline tests pinning the contract's structure and immutability, the exact migration-derived expectations, the hard-coded `CONTRACT_MIGRATION_VERSION`/`MIGRATION_SET_DIGEST` (with modified, added, removed and swapped-content migration sets detected), the prohibited-name rules including token-boundary false positives, and the module's no-I/O/no-driver/no-SQL guarantees.
* `src/db_schema_catalog.py`: the **S2** read-only catalog probe — four fixed, schema-qualified `pg_catalog` SELECTs (relations of every relevant kind, real-table columns, table constraints, table indexes) mapped to frozen `RelationFact`/`ColumnFact`/`ConstraintFact`/`IndexFact` records in a deterministically ordered `CatalogSnapshot`. It takes an existing connection and never opens, closes, commits, rolls back or locks, so it executes inside G2's `REPEATABLE READ READ ONLY` snapshot; it reads `format_type`, `attnotnull`, `pg_get_expr` (NULL = no default), `attgenerated`/`attidentity`, constraint columns via `WITH ORDINALITY` and index columns positionally over `indnatts`/`indkey`, and never parses SQL or touches `information_schema` (which is privilege-filtered and would under-report columns for a least-privilege role). It carries no policy, defines no diagnostic code, imports no test support, and raises one fixed-message `CatalogProbeError` with the driver cause preserved, so a failed read can never pass as a smaller valid schema.
* `tests/test_db_schema_catalog.py`: 40 offline tests covering statement safety (SELECT-only, `pg_catalog`-only, no parameters or interpolation, no lifecycle calls), fact mapping (kinds, canonical types, nullability, missing-versus-present default, generated/identity, ordered primary-key and index columns), determinism under shuffled row order, immutability, failure propagation without partial results, sanitized messages, empty catalogs and import hygiene.
* `src/physical_schema.py`: the **S3** pure evaluator. It compares a `CatalogSnapshot` with the S1 contract and returns a frozen `SchemaEvaluation` — a `CompatibilityStatus` (`COMPATIBLE` / `INCOMPATIBLE` / `INDETERMINATE`) and a totally ordered tuple of frozen `Finding`s — with no connection, SQL, filesystem or environment access, no logging and no mutable state. Incompatibility is returned data, never an exception; only an unusable call (non-snapshot value, or an empty, duplicated or self-contradictory contract) raises `PhysicalSchemaInputError`. It enforces table presence and relation kind, column presence/type/nullability/default/generation/identity, ordered primary keys, and the S1 prohibited-name policy applied through `prohibition_for` to every relation kind — with the exact `_phase3_test_guard` marker classified separately as `test_marker`. Missing or contradictory metadata is `SCHEMA_METADATA_INCOMPLETE` (indeterminate), never a match; unrelated public tables, views, indexes, sequences and extra constraints produce no finding. Types are compared against canonical `format_type` spellings only (aliases refused), a required default must normalize to exactly `true`, and generated/identity columns are reported as such instead of as defaults. Findings never echo default expressions, constraint/index definitions, SQL, DSNs or driver text.
* `tests/test_physical_schema.py`: 129 offline tests over hand-built immutable snapshots — positive cases (correct schema, reordered columns, unrelated objects, extra constraints/indexes, normalized `true`), missing tables and every non-table kind, partitioned tables (`INDETERMINATE`), empty/duplicate/incomplete metadata, missing and unexpected columns, type/nullability/default/generation/identity mismatches, ordered primary keys via a two-column contract, every S1 prohibited pattern with marker near-misses and substring false positives, shuffled-input determinism, precedence ordering, verdict semantics, input validation, argument immutability and import hygiene.
* `src/db_migrate_executor.py`: the **S4** executor integration. `verify_schema_locked()` gained keyword-only `catalog_probe` (default `None`) and `physical_evaluator` (default `evaluate_physical_schema`), plus a frozen `LockedSchemaVerification(migration, physical)` result. With no probe the method is unchanged G2 behaviour returning the bare `MigrationSnapshot`; with one it runs one connection, one nonblocking advisory-lock attempt, one `REPEATABLE READ READ ONLY` transaction, the G2 reads, `evaluate(snapshot)`, the catalog probe on that same connection inside that same transaction, the pure S3 evaluation, `ROLLBACK`, the confirmed unlock and the close. The catalog is never probed unless G2 accepts the history, so no G2 refusal can be masked; a catalog read failure becomes a fixed-message `MigrationDriverError` with the cause preserved, as does a failed `ROLLBACK`. The six-method ABC, `read_snapshot()`'s ownership contract, G2's codes and the startup path are untouched. The G2 snapshot reads were split into one shared statement helper, issued in the identical order.
* `tests/test_db_migrate_executor_catalog.py`: 34 offline tests using the real S2 probe and real S3 evaluator against recording fake connections — default lifecycle/return type, combined order, same-snapshot/same-connection/lock-held guarantees, one connection/lock/transaction, G2 precedence (also through the real `evaluate_migration_state`), all three S3 outcomes including partitioned-indeterminate and `test_marker`, catalog/evaluator failures, the rollback/unlock/close cleanup matrix, primary-failure preservation, no writing statements, ABC/signature stability, and source assertions that startup does not activate the gate. (S5 later activated that gate, so those source assertions are replaced by S5's own lifecycle tests.)
* `tests/test_api_physical_gate.py`: 22 offline **S5** tests — the full startup decision matrix (only `COMPATIBLE` allows Uvicorn; `INCOMPATIBLE`, `INDETERMINATE`, catalog unreadable, evaluator failure, unexpected result and cleanup failure all refuse), G2 precedence with no catalog statement after a history refusal, the real S2 probe and real S3 evaluator driven through the real gateway (findings survive the diagnostic boundary, partitioned tables stay `INDETERMINATE` and refuse, prohibited non-table relations stay prohibited, unrelated public objects stay allowed), the one-connection/one-lock/one-read-only-transaction/one-migration-snapshot/one-catalog-snapshot lifecycle with the lock held through evaluation and rollback before unlock before close, guard release on refusal, runner exit code `4` with sanitized findings, `--print-bind` staying database-independent, and import/`create_app()` hygiene.

### Changed

* `src/startup_schema.py`: the gate now enforces **G8 (S5)**. `verify_startup_schema()` supplies the production probe and evaluator to the existing S4 operation (`catalog_probe=read_public_catalog`, `physical_evaluator=evaluate_physical_schema`) and permits startup only when the returned `LockedSchemaVerification` reports `COMPATIBLE`. Two gate-level codes join the existing 13 (`SCHEMA_INCOMPATIBLE`, `SCHEMA_INDETERMINATE`), `SCHEMA_CATALOG_UNREADABLE` is reused from the reserved S3 vocabulary, and `SCHEMA_VERIFICATION_FAILED` covers an unexpected result or evaluator failure. `StartupSchemaError` gained a keyword-only `findings` tuple plus `finding_codes`, carrying the S3 findings unchanged while `str(error)` stays `"<CODE>: <message>"`. A bare `MigrationSnapshot`, an empty findings tuple, an unknown status and an exception are never treated as compatibility; the physical refusal is raised only after the S4 operation has rolled back, unlocked and closed, so cleanup failures keep `MIGRATION_LOCK_RELEASE_FAILED` and G2 history refusals keep their codes and precedence. Catalog unreadability is recognised through the preserved `CatalogProbeError` cause, never as an empty snapshot or an ordinary mismatch, and S4 needed no change.
* `src/api.py`: docstrings only — `run_server()`'s verifier is described as the G2+G8 gate, and `_default_startup_verifier` is documented as the production combined verification. No behaviour, signature or import change.
* `tools/run_api.py`: after the existing sanitized refusal line, a refusal may print at most eight `run-api: schema finding: <CODE> <schema.object[.column]>` lines (stable codes and identifiers only). Exit code stays `4`; `--print-bind` still returns before any verification.
* `tests/test_startup_schema.py`: the shared fake handler now answers the four S2 catalog statements with healthy rows, because the gate also verifies the physical schema. No existing assertion was changed, weakened or removed.
* `tests/test_db_migrate_executor_catalog.py`: one S4 test asserted that startup did **not** yet activate physical verification — the state S5 deliberately reverses. It now pins the active wiring instead (the gate supplies the production probe and evaluator to this combined operation, requires a `LockedSchemaVerification`, and permits startup only on the positive `evaluation.compatible` path), while `src/api.py` and `tools/run_api.py` stay thin. No other S1–S4 assertion changed.
* `DB_DESIGN.md`: new §3.9 records G8 and its owner-approved architecture (one connection and one snapshot shared with G2, explicit contract rather than SQL parsing, unrelated objects allowed, prohibited patterns plus exact marker, fail-closed startup, G2's exit `4`), plus the digest re-pin procedure, the S2 probe contract (`pg_catalog` rationale, determinism, failure behaviour, excluded catalog classes, PostgreSQL 12+ prerequisite), the S3 evaluator contract (three outcome states, the final diagnostic codes, precedence, conservative type/default comparison, deliberate exclusions), the S4 combined single-connection lifecycle with its G2-precedence and same-snapshot guarantees, both final owner decisions (partitioned tables stay indeterminate; prohibited names cover every relation type) and the pending S6–S8 stages; §3.8's out-of-scope note now points at it. The §3.7 `G3` entry (migration-file hardening) is unchanged — G8 is a distinct label.
* `DEVELOPMENT_STATUS.md`: Step 39 record for S1–S5.

### Verified

* Focused: `tests/test_api_physical_gate.py` → **22 passed**; `tests/test_schema_contract.py` → **60 passed**, `tests/test_db_schema_catalog.py` → **40 passed**, `tests/test_physical_schema.py` → **129 passed** and `tests/test_db_migrate_executor_catalog.py` → **34 passed**; the existing G2 suites (`test_startup_schema`, `test_api_startup_gate`, `test_db_migrate_executor`, `test_db_migrate`) → **161 passed** and the G2 API/guard slice (`test_api_guard` + `test_api`) → **38 passed** (all exit 0); fully offline (no connection, no driver import, no SQL executed).
* Full offline suite: `pytest -q` → **1989 passed, 32 skipped in 223.68s** (exit 0), +22 over the S4 baseline of 1967; the 32 skips are 28 unchanged opt-in Tier-2 items and 4 platform-specific items (`test_employee_export.py`: 1 POSIX permission-bit test, 3 symlink-creation tests).

### Not claimed

* **No live database verification.** G8 is now enforced at startup, but only offline against fakes: the probe's SQL has never been executed against a PostgreSQL server, and it reads `attgenerated`/`attidentity`, so PostgreSQL 12+ remains an unverified prerequisite. S6 (audit/documentation completion), S7 (owner-run negative database provisioning) and S8 (separately authorized live read-only verification) remain pending. No database was contacted, no DDL/DML or migration ran, and no dependency, configuration or migration-file change was made. Partitioned tables stay `INDETERMINATE` and refuse startup by final owner decision; prohibited names cover every relation type by final owner decision.

## [Unreleased] — Phase 3, Step 38: G2 startup schema compatibility gate

### Added

* `src/db_migrate_executor.py::verify_schema_locked()`: the additive one-connection operation G2 needs, because `acquire_advisory_lock()` and `read_snapshot()` each own a different connection and the snapshot closes its own. It opens exactly one connection and runs the approved order — `pg_try_advisory_lock` (nonblocking, never retried; `False` is a typed `MigrationContentionError`), the existing `REPEATABLE READ READ ONLY` snapshot **on that connection** (now including the existing ledger-shape query, so a malformed ledger is a typed `MigrationIntegrityError` rather than a driver failure), the caller's evaluation while the lock is still held, `pg_advisory_unlock` whose boolean **must** be `True`, then close. Unconfirmed release, an unlock error, or a close failure is a `MigrationCleanupError`; a refusal already in flight is never masked (G7 scope: `Exception`). The six-method ABC, `read_snapshot()`'s ownership contract, and the migration CLI are unchanged; the snapshot SQL is shared through one private helper instead of being duplicated.
* `src/startup_schema.py`: the G2 gate. `resolve_startup_targets()` requires both `ATTENDANCE_DATABASE_URL` and `ATTENDANCE_TEST_DATABASE_URL`, normalizes both through the existing `src/db_target.py` (so `localhost`/`127.0.0.1`/`::1` are one server), refuses ambiguous or identical targets, and returns the application DSN as the only value ever passed to an opener — the test DSN is compared and nothing else. `evaluate_migration_state()` delegates every existing judgement to `read_state()`/`_reconcile()` and adds only the G2 rules the loader deliberately treats as benign: a non-empty shipped set, a present ledger, a set beginning at V001, and no pending versions. `verify_startup_schema()` maps failures to the 13 approved codes and raises the typed `StartupSchemaError` with a fixed sanitized message (no DSN, credential, SQL text, driver text, path, or traceback).
* `src/api.py::run_server(..., startup_verifier=None)`: the G2 hook runs **after** the single-process guard is acquired and **before** Uvicorn is imported, so a refusal releases the guard and never constructs a server. The default is the real verifier; the keyword is the approved test seam, and there is deliberately no environment-variable bypass or warning-only mode. `create_app()` and importing the module remain database-side-effect-free.
* `tools/run_api.py`: a G2 refusal prints one sanitized `run-api: <CODE>: <message>` line to stderr and exits **4**, distinct from `2` (configuration) and `3` (guard). `--print-bind` still skips the gate and never connects.
* `tests/test_startup_schema.py`, `tests/test_api_startup_gate.py`: 69 new offline tests — the full policy table (allow plus every refusal code), target safety (both DSNs mandatory, malformed/ambiguous refused, equal identities rejected, the test DSN never reaching an opener), a recording factory plus `src.db._connect` tripwire proving every invalid-target category refuses **before** executor construction and before any connect, executor-construction failures inside the sanitized diagnostic path (ordinary exception → `SCHEMA_VERIFICATION_FAILED` with the fixed message and no DSN/secret/traceback, a specific `StartupSchemaError` still propagating unchanged), the one-connection lifecycle order with a recording fake connection, no snapshot after a refused lock, no retry, the cleanup matrix, guard → verification → Uvicorn ordering, guard release on refusal, no production bypass, and the runner's `0`/`3`/`4` codes with sanitized stderr.

### Changed

* `tests/test_api_guard.py`: the two real-server cases inject the approved no-op verifier (they own guard lifetime, not schema compatibility) so the API suite stays database-free; `tests/test_api.py`'s autouse tripwire now checks that psycopg is not imported **by the API test that is running**, because the G2 target check legitimately uses psycopg's DSN parser without connecting — the fresh-subprocess import test still proves `import src.api` alone pulls no driver.
* Documentation: `DB_DESIGN.md` §3.2/§3.3 (startup no longer described as running migrations), §3.7 (G2 gap retired), new §3.8 (gate contract, one-connection lifecycle, codes, out-of-scope physical drift), §6 row 1.5b-7, new §11.8 (verification scope); `README.md` (exit `4`, read-only startup verification, apply-before-serve); `.env.example` (both DSNs required for startup, test DSN comparison-only).

### Verified

* Focused: `tests/test_api.py tests/test_startup_schema.py tests/test_api_startup_gate.py tests/test_api_guard.py` → **107 passed** (exit 0), including the real-subprocess guard/lifetime cases.
* Full offline suite: `pytest -q` → **1705 passed, 32 skipped** (`1705 passed, 32 skipped in 219.93s`, exit 0). The 32 skips are the same pre-existing opt-in Tier-2 modules; no previously passing test started skipping and no new skip was introduced.

### Not claimed

* **No application-database verification was performed.** `ATTENDANCE_DATABASE_URL` was never connected to, no migration ran, no DDL/DML was executed, and no Git, dependency, or configuration-file change was made. The gate is offline-contract-verified only; the separately authorized read-only live check remains outstanding.

## [Unreleased] — Phase 3, Step 1.5b-6: real migration executor and migration CLI

### Added

* `src/db_migrate_executor.py`: the real psycopg-backed `PsycopgMigrationExecutor`. It requires an explicit, non-blank DSN (there is deliberately no fallback to `ATTENDANCE_DATABASE_URL`, which is how a mis-targeted run would reach the wrong database), opens nothing at construction, and owns one dedicated session connection for a nonblocking `pg_try_advisory_lock` held across the whole run — a refused acquisition closes the connection and holds nothing, and release is idempotent and raises only after closing. The ledger is created only when `to_regclass` reports it absent; an existing ledger's documented column structure is validated from `information_schema.columns` and any divergence is a typed `MigrationIntegrityError`, never a repair. Each migration's SQL is executed verbatim and parameterless (so psycopg's simple-query path runs the file's statements inside the executor's transaction), then its ledger row is inserted, then one commit — any failure rolls the whole transaction back. `read_snapshot()` is the one method the ABC does not carry: a single `BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY` transaction reads tables, ledger presence and ledger rows from one MVCC snapshot, then rolls back and closes, so `status` never sees a table list and version list from different points in time. Availability and DSN errors propagate unchanged; unexpected driver failures become fixed-message `MigrationDriverError`s with `__cause__` preserved, and cleanup never masks a primary exception it handled (G7: scoped to ordinary `Exception`s).
* `src/db_target.py`: `normalized_target_identity()` and `same_target()`. Identity is dbname/host/normalized-port with textual local aliases collapsed and credentials excluded; `hostaddr`, `service`, a missing host, a missing database name, or a non-numeric port yield **no** identity, so ambiguity can never masquerade as proof that two targets differ.
* `src/db_migrate.py`: `MigrationSnapshot`, `MigrationState` and the pure `read_state(snapshot, migrations_dir=None)`, appended without changing `migrate()`, `_reconcile()`, checksum or script validation, `ADVISORY_LOCK_KEY`, V001, the six-method ABC, or `FakeExecutor`. `read_state()` reuses `load_migrations()` and `_reconcile()` for every judgement (checksum drift, duplicate rows, gaps, applied-but-missing scripts, `employee` without a ledger) and refuses a snapshot that claims ledger rows without a ledger.
* `tools/run_migrations.py`: `status`, `status --json` and `apply`. The target is the configured application DSN only; it refuses a target whose normalized identity equals the configured test DSN and fails closed when a configured test DSN cannot be normalized — there is no `--allow-test-target` escape. `status` uses only `read_snapshot()` and `read_state()` (no lock, no ledger creation, no writes). Exit codes: `0` success, `1` unexpected internal error, `2` configuration/target refusal, `3` lock contention, `4` database unavailable/driver failure, `5` migration refused or failed, `6` run completed but lock cleanup failed. Output names the target as `dbname=… host=… port=…` and never prints a DSN, user, password, or driver text.
* `tests/test_db_target.py`, `tests/test_db_migrate_executor.py`, `tests/test_run_migrations_cli.py`: 82 fake-driven Tier-1 tests covering identity normalization, statement text and bound parameters, presence-before-CREATE ordering, four divergent ledger shapes, rollback on failed script and failed ledger insert, the close/rollback non-masking matrix, lock lifecycle, the single read-only snapshot, `read_state()`'s delegation, every exit code, credentials-free output, and import hygiene.
* `tests/tier2_support.py`, `tests/test_tier2_migration_executor.py`: the opt-in live harness. It binds every executor to the guard-verified test DSN (`bind_target_to_dsn`, with explicit refusals for an unverified target, a blank DSN and a different database), fingerprints the catalog read-only, and asserts inventory equality before and after each scenario.

### Verified

* Full offline suite: **1629 passed, 31 skipped** (`1629 passed, 31 skipped in 225.87s`, exit 0), the 31 skips being the two opt-in Tier-2 modules (17 pre-existing + 14 new).
* Live Tier-2, read/lock only: `ATTENDANCE_TIER2_OPT_IN=1 ./.venv/Scripts/python.exe -m pytest tests/test_tier2_migration_executor.py -m tier2 -v` → **14 passed, 0 failed, 0 skipped** against `visual_attendance_tier2_test` (`localhost:5432`), with the unmodified guard reporting `READY`. Observed: one consistent snapshot whose ledger rows equal the catalog baseline, `ensure_ledger()` as a no-op under a role without `CREATE`, `migrate()` as a no-op on a fully applied target, advisory-lock contention and release, a deliberately failing migration that committed nothing and left no `version = 999` row, and unchanged catalog inventory (relations, columns, constraints, indexes, ledger rows, employee count, guard rows). `ATTENDANCE_DATABASE_URL` was never connected to.

### Not claimed

* No committed migration, no DDL/DML, no employee/ledger/guard-row change, and no cleanup delete occurred. `apply` against a live schema and `ensure_ledger()`'s CREATE path remain fake-verified only. G2 (no startup enforcement), G3 (migration files are validated, not hardened) and G7's scope are documented in DB_DESIGN.md §3.7.

## [Unreleased] — Phase 3, Step 1.5c-3b: live Tier-2 PostgreSQL verification executed

### Verified

* `tests/test_tier2_employee_repository.py` ran for the first time against a real PostgreSQL instance: the owner-provisioned, dedicated `visual_attendance_tier2_test` database, reached only through `ATTENDANCE_TEST_DATABASE_URL` as the least-privilege role `attendance_tier2_runtime`. `ATTENDANCE_DATABASE_URL` was never connected to and reached only the guard's distinctness proof. Command: `ATTENDANCE_TIER2_OPT_IN=1 ./.venv/Scripts/python.exe -m pytest tests/test_tier2_employee_repository.py -m tier2 -v` — **13 passed, 0 failed, 0 skipped, 0 errors** in 12.02s. This is live verification and does not replace or expand the offline suite's results.
* The unmodified `src/test_database_guard.py` preflight reported `READY`: declared and connected identity matched the dedicated test target and differed from the application's, server-side read-only was enforced before any verification query, `_phase3_test_guard` held exactly one row with the approved literal and a timezone-aware `created_at`, and its claimed `schema_version` (1) matched the migration ledger's recorded version (1).
* Live scope actually exercised, because nothing skipped: real connection open/close, PostgreSQL refusing a write in a read-only transaction, dry-run classification, `--apply` creating the synthetic employee, identical repeat, each differing field (`full_name`, `is_active`, `created_at`) as a never-updated conflict, duplicate create → `EmployeeAlreadyExists`, create race → conflict, failed transaction leaving no state with a reusable connection, typed not-found on update without writing, and the spy proving the importer never updates or deactivates.
* Guarded cleanup left **zero** synthetic rows: the harness's teardown asserts that and would have failed the run otherwise, and a post-run read-only count showed `public.employee` at 0 rows total with 0 rows in the harness's `T2-` namespace. The harness's per-run `deleted`/`absent` counters are exposed only through `report.left`, so **separate deleted/absent counts were not observed and are not claimed**.

### Changed

* No production code, test, schema, migration, dependency, or configuration file changed in this verification step: the committed harness, guard, and repository wiring ran unmodified, and the opt-in switch was set inline for the single invocation rather than persisted to `.env` (where the key is absent, so it can no longer be inherited from the file).

### Not claimed

* No production-readiness claim, and no real-camera, real-employee, photo, embedding, or attendance-record validation: only the disposable test database and its synthetic namespace were touched. The ledger and marker rows remain at one each, and the earlier exposure of the test role's password in a pytest assertion still stands as a rotation recommendation.

## [Unreleased] — Phase 3, Step 1.5c-3b-prep: Tier-2 verification harness prepared

### Added

* `tests/test_tier2_employee_repository.py`: the opt-in Tier-2 PostgreSQL verification harness. It cannot run in the ordinary offline suite — without the exact `ATTENDANCE_TIER2_OPT_IN=1` per-shell setting every item skips itself at collection with a reason naming the switch (proven in a fresh subprocess), and a missing prerequisite is reported as a skip with a typed reason, never as a pass. With the opt-in on, it refuses to start unless both `ATTENDANCE_TEST_DATABASE_URL` and `ATTENDANCE_DATABASE_URL` are configured, then runs the unmodified `src/test_database_guard.py` ordered positive verification and skips with the guard's typed reason on any blocked outcome — no guard check is weakened, bypassed, or re-implemented. Every repository is built with an explicit `dsn=` (the application DSN reaches only the guard's distinctness proof, never the repository); prepared scenarios cover connection open/close, server-side read-only write refusal (`sqlstate == "25006"`), dry-run classification, apply creating the synthetic employee, identical repeats, each differing field as a never-updated conflict, duplicate creates as `EmployeeAlreadyExists`, create races reported as conflicts, rollback/connection cleanup, and a spy proving the importer never updates, deactivates, or enumerates. Synthetic rows live in a per-run `T2-<8-hex>-<slot>` namespace with a fixture tracking intent, and the harness's only write is guarded cleanup: `require_destructive_action` against an explicit one-entry manifest before connecting, only harness-shaped IDs, deletion restricted to rows whose stored `(full_name, is_active, created_at)` equals exactly what the run wrote, one bound-parameter `DELETE … = ANY(%s)` (no `LIKE`, no DDL), `deleted`/`absent`/`left` accounting, and closing the connection on every path. Rows whose ownership cannot be positively established are left untouched.
* `tests/test_tier2_harness_control.py`: 25 fake-driven offline harness-control tests — opt-in semantics, pre-flight ordering (no opener run on a missing input), skip-with-typed-reason, repositories built only with the explicit guarded test DSN, refused direct `VerifiedTestTarget` construction (genuine targets produced through the real guard over an injected connection with a stdlib DSN parser, keeping the shared process psycopg-free), cleanup manifest/ownership/shape gating with exact-match-only deletion (sibling prefix IDs never eligible and connection closed on success and failure), and an AST scan proving every string literal in the harness is free of `INSERT`, `UPDATE`, `CREATE`, `DROP`, `ALTER`, and `TRUNCATE`.

### Changed

* `pytest.ini`: registered the `tier2` marker so the opt-in skips are explicit configuration rather than unknown-mark warnings.
* `.env.example`: documented `ATTENDANCE_TIER2_OPT_IN=1` next to the test DSN.

### Security notes

* No PostgreSQL connection, DSN value read, SQL execution, migration, marker write, or Tier-2 scenario occurred in this step: the harness is **prepared, not executed**, and every test runs offline against fakes or a skipped subprocess. The database, its `_phase3_test_guard` marker row, and its migration ledger remain owner-provisioning work; no variable in this step may ever point at a shared or production database.
* **Not verified, and not claimed:** server-side read-only refusal, real connection lifecycle, marker evidence, a live import, and guarded cleanup against real rows.

## [Unreleased] — Phase 3, Step 1.5c-3a: PostgreSQL employee-repository wiring

### Added

* `src/db_employee_repository.py`: the production wiring that binds the approved `EmployeeRepository` to the lazy connection layer (`src.db.open_connection`). It contains **no SQL** and no second persistence implementation — statement ownership and the typed error taxonomy stay in the repository. `open_employee_repository(dsn=None, *, read_only=False, connection_opener=None)` opens nothing at construction; the first repository call does. `src.db` (and psycopg) is imported lazily inside the default opener, so importing the module loads no driver and reads no DSN. Each operation gets a fresh connection whose complete lifecycle the scope owns: open, optional read-only enforcement (requested **and read back** before any statement, refused fail-closed if unavailable), the repository's single `execute`, `commit()` on success, `rollback()` plus unchanged re-raise on failure, and `close()` on every path. Cleanup never masks a real failure: a rollback error is swallowed while an exception is propagating, a close error is attached as a note to that exception, and a close error with nothing else in flight is raised. `connection_opener` is a documented offline-test seam only.
* `tests/test_db_employee_repository.py`: 38 offline tests driving the real repository SQL through an in-memory psycopg-3-shaped fake server (rows, `sqlstate`-carrying violations, settable/readable `read_only`, observable commit/rollback/close) — construction opens nothing, statement text and bound parameters are the approved ones, `23505` becomes `EmployeeAlreadyExists` while `23502` and sqlstate-less errors do not, read-only is requested before the first statement, writable use never requests it, every failure path rolls back and closes (including rollback- and close-failure masking, note attached rather than replacing), availability errors propagate as the same object, the DSN reaches the opener verbatim while `None` stays the connection layer's resolution, a non-boolean `read_only` is refused, the module defines no SQL and has no module-level driver import, a fresh-process check proves importing it loads neither `src.db` nor psycopg, and the importer is exercised end-to-end over the wiring (dry run reads and never inserts, `--apply` inserts only missing rows with the artifact's `created_at`, conflicts and create races never write, an unavailable database stops the run with only the exception type in the report).

### Changed

* `tools/import_employee_metadata.py`: repository-backed modes now build the production wiring lazily (`_default_repository_factory(apply=...)` → `open_employee_repository(read_only=not apply)`). The default dry run therefore classifies against PostgreSQL over a **server-enforced read-only** connection, and `--apply` is the only mode that gets a read-write connection (approved creates only). `--validate-only` still never imports the wiring and needs no DSN, driver, or connectivity. The Step 1.5c-2 refusal of both repository-backed modes is superseded; a direct runner call with no repository at all still refuses (exit 2) before any database access. Help text, mode text and the `--apply` description were updated to match.
* `tests/test_employee_import.py`: 96 → 102 tests. Six new tests cover wiring selection (`--validate-only` never builds it; dry run requests read-only; `--apply` requests read-write; an injected factory wins; the mode→read-only mapping is exact; importing the CLI loads neither the wiring nor psycopg). Two obsolete "missing wiring" tests were renamed and rescoped to the runner's defensive no-repository refusal — replaced because the CLI now always supplies the wiring, not weakened.

### Security notes

* No PostgreSQL connection, DSN read, SQL, migration, DDL, or Tier-2 verification occurred in this step or its tests: every path runs against fakes and temporary directories. Read-only mode is requested and positively verified **before** the first statement; a connection that cannot be set or does not report read-only is refused rather than queried. Errors and reports expose only exception **type names** and employee IDs — never DSNs, credentials, driver text, or names.
* **Not verified, and not claimed:** PostgreSQL's server-side refusal of a write in a read-only transaction, real psycopg lifecycle behaviour, live DSN resolution, and the real import. The wiring is offline-tested only; the Tier-2 run against the owner-provisioned dedicated test database remains a separate authorization.

## [Unreleased] — Phase 3, Step 1.5c-2: offline employee-metadata importer

### Added

* `src/employee_import.py`: importer for the Step 1.5c-1 JSONL artifact, with no database access of its own. Strict validation of the exact five-key contract (JSON object, all five keys and no others, integer `schema_version` 1, employee ID/name validated through the `Employee` model with normalization-changing values **rejected**, real bool `is_active`, timezone-aware ISO-8601 `created_at` preserved as supplied — never import time); typed rejections carrying line number and readable ID only; duplicate IDs reject every occurrence; records processed in `employee_id` order. Reconciliation is restricted to a two-method repository protocol (`get`, `create`): create when absent, skip when identical (all four stored fields match), report a conflict listing the differing field **names** and never update, treat `EmployeeAlreadyExists` during create as a conflict with no retry, and stop safely on any other repository error while recording only the exception's type name. No name-update or deactivation path exists, so a conflict can never become a write and `created_at` can never be modified. Modes: `validate-only` (no repository), `dry-run` (classify, write nothing), `apply` (creates only). Reports are JSON containing counts, employee IDs, differing field names, line numbers and reason codes only — no names, timestamps, record contents, DSNs, or driver text.
* `tools/import_employee_metadata.py`: operator CLI (`--input`, `--validate-only`, `--apply`, `--report`, `--overwrite-report`) with exit codes `0` clean, `1` rejections/conflicts/stopped run/report failure, `2` CLI or configuration refusal. The psycopg-backed runtime wiring belongs to Step 1.5c-3, so both repository-backed modes are refused (exit 2, before any database access) until that wiring exists; `--validate-only` remains available. Reports are written atomically to a temporary file, fsynced, permission-restricted where supported, and never replace an existing report without explicit overwrite (refused before any work starts).
* `tests/test_employee_import.py`: 96 offline tests using an in-memory repository fake and synthetic JSONL — dry run mutates nothing, apply creates with the supplied timestamp, identical rows skip, each differing field is a conflict with no mutation, create races become conflicts without retry, invalid records reject while valid ones continue, duplicates reject every occurrence, unsupported versions/missing or extra keys/malformed or non-UTF-8 input/normalization changes all reject with typed codes, repository errors stop safely, reports and CLI output leak no names or timestamps, report refusal/overwrite/atomic-failure behavior, every exit code, and a behavioral proof that `update_full_name`, `deactivate`, and `list` are never called.

### Security notes

* No PostgreSQL connection, DSN access, SQL, migration, or Tier-2 verification occurred in this step or its tests; the repository is injected and every apply path is exercised against an in-memory fake only. The real import remains Step 1.5c-3, which additionally requires the owner-provisioned dedicated test database, its marker, and the runtime wiring.
* The importer reads only the export artifact: no enrollment manifest, face sample, embedding, attendance journal, camera, or real employee data is accessed. Conflicts are reported by employee ID and differing field names only; record contents (including names and timestamps) never appear in console output or reports.

## [Unreleased] — Phase 3, Step 1.5c-1: employee-metadata export from enrollment manifests

### Added

* `src/employee_export.py`: the read-only export half of the deferred employee-metadata importer. Scans the Step 07 enrollment manifests (`<DATA_DIR>/employees/<encoded-id>/employee.json`, `format_version: 1`) and emits one versioned JSONL record per employee — exactly five keys (`schema_version` 1, `employee_id`, `full_name`, `is_active`, `created_at`). The employee ID is taken from **inside** the manifest and only checked against the writer's own encoding (`safe_dir_name`); ID and name normalization come from the `Employee` model and any value the model would change is **rejected, never normalized**; `is_active` must be a real bool; `created_at` must be tz-aware ISO-8601 and is preserved **verbatim** (never replaced with export time). Every invalid input produces a typed, name-free `ExportRejection` (17 codes covering malformed/unsupported/incomplete/inconsistent manifests, directory mismatch, normalization changes, duplicate IDs). Only `employee.json` files that are direct children of the manifest root are opened; symlinked entries, symlinked manifests, and a symlinked root are refused, and the `samples` array, `sample_count`, face-sample PNGs, embeddings, and the attendance journal are never read or exported. Output is written to a temporary file, fsynced, permission-restricted to owner-only where supported, and atomically replaced; an existing artifact is refused unless overwrite is explicit; fail-closed by default (any rejection → no artifact) with an explicit partial opt-in; an empty manifest root writes an empty artifact while a non-empty root with no valid record writes nothing.
* `tools/export_employee_metadata.py`: operator CLI over the same path (`0` success, `1` fail-closed/partial/write failure, `2` existing-artifact refusal). Its report carries counts, the artifact path, directory names, and reason codes only — never an employee name.
* `tests/test_employee_export.py`: 94 offline tests (fakes, synthetic manifests, temporary roots) covering the exact five-key schema, verbatim timestamps (`+00:00` and `Z`), non-ASCII names, deterministic ordering, every rejection code, symlink refusal (real symlinks where the platform allows, branch-simulated on Windows), overwrite protection, atomic-write failure, POSIX owner-only permissions, fail-closed/partial/empty-root behavior, source-manifest immutability, sample/embedding non-touch, and the CLI's exit codes and name-free output.

### Changed

* `src/config.py`: new derived `AppSettings.exports_dir` (`<DATA_DIR>/exports`), deliberately **not** created by `ensure_directories` — the export root holds personal data and exists only after an explicit export.
* `.gitignore`: `data/exports/**` is ignored (the artifact contains employee names).

### Security notes

* The export artifact is personal data (employee names). It is git-ignored, owner-permission-restricted where the platform supports it, and must be disposed of when no longer needed; the CLI never prints its contents.
* No PostgreSQL connection, DSN access, database operation, camera access, or biometric/runtime-data access occurred in this step or its tests; every manifest in the tests is synthetic and confined to a temporary data root. The importer itself, the real import, and all API endpoint work remain later authorized steps.
* Employee metadata only: no biometric, embedding, image-path, or attendance-event data enters the export, and PostgreSQL continues to store employee metadata only.

## [Unreleased] — Phase 3, Step 1.5b: employee-metadata persistence foundation (offline)

### Added

* `src/db_migrate.py`: the schema-migration runner core per the approved OQ-1..4 contract — deterministic `V<N>__<name>.sql` discovery with checksum (SHA-256) loading, a fixed documented advisory-lock key acquired via the executor before any state check (fail-fast typed refusal, never inference, never waiting; session-scoped per the owner's H-3 decision below), one ledger row per applied migration (`schema_version(version, checksum, applied_at)`; the runner materializes its own ledger, migrations never do), checksum re-verification of already-applied migrations (a modified applied script is refused, never silently skipped), gap/missing-script/ledger-integrity detection (including the "employee table without a ledger row" refusal), per-migration-one-transaction application through an injected executor contract, and a fully typed sanitized error family (no paths, no SQL text, no driver text; causes preserved for trusted-only diagnostics).
* `migrations/V001__employee.sql`: the approved employee-metadata table verbatim (`employee_id TEXT PRIMARY KEY`, `full_name TEXT NOT NULL`, `is_active BOOLEAN NOT NULL DEFAULT TRUE`, `created_at TIMESTAMPTZ NOT NULL` with **no database default** — application-authored). No biometric/embedding/attendance-event tables ever enter PostgreSQL. Static SQL only; `CREATE DATABASE`/`CREATE INDEX CONCURRENTLY` are prohibited by the runner (non-transactional statements would break commit atomicity).
* `src/employee_repository.py`: the approved metadata-only repository — `create` (duplicates detected explicitly as typed `EmployeeAlreadyExists`, mapped to the reserved API 409 path), `get` (`None` for the caller's 404), `list` (keyset-only `employee_id > after` pages; default 20, hard clamp 100 via new frozen `PaginationConfig` constants in `src/config.py`; no cross-request snapshot claim), `update_full_name` (validation through the existing model before any DB call; `employee_id`, `is_active`, `created_at` untouched — the read-back row is returned), and `deactivate` (persisting status only; inactivity enforcement stays downstream). Database-availability errors propagate untouched; the injected connection source is never used at import/construction time.
* `src/test_database_guard.py`: the Tier-2 positive-verification guard per the approved OQ-5 contract — fixed marker table `_phase3_test_guard` with the fixed literal `VISUAL_ATTENDANCE_PHASE3_TEST_ONLY`, both DSNs required, normalized identity comparison (host alias / user differences can neither fake distinctness nor enable it), connection identity read from the connection object itself, read-only discipline until every ordered check passes, the marker's schema claim cross-checked against the applied migration ledger, a destructive-action manifest gate, and a typed `GuardBlocked` fail-closed result for every missing/ambiguous/inconsistent condition. The DSN parser is injectable so offline tests keep the shared pytest process driver-free (no psycopg import); the default parser uses `src.db` (proven in fresh subprocesses).
### Fixed (independent-audit follow-up)

* `src/employee_repository.py`: duplicate employees are now classified from **psycopg 3's SQLSTATE** (`sqlstate == 23505`) instead of psycopg2's `pgcode`, an attribute psycopg 3 does not have. Before this fix the typed `EmployeeAlreadyExists` / API-409 path could never trigger against the pinned driver, and the test fake masked it by manufacturing `pgcode`. Non-`23505` SQLSTATEs and exceptions without a SQLSTATE propagate untouched.
* `src/db_migrate.py`: the prohibited-statement scan now also refuses `CREATE UNIQUE INDEX CONCURRENTLY` (previously only the bare form) and matches on comment-stripped, whitespace-collapsed text, so case, newlines, tabs, and `/* … */` comments cannot split the keyword sequence. Migration checksums became line-ending independent: the digest is SHA-256 over canonical text (BOM dropped, CRLF/lone-CR normalized to LF), so a CRLF checkout (`core.autocrlf=true` here) can no longer look like a modified migration.
* `src/test_database_guard.py`: identity comparison now fails closed on ambiguity (`hostaddr`, `service`, missing host, missing database name → `IDENTITY_AMBIGUOUS`), compares the driver-reported connected host/port against the declared target (`CONNECTED_TARGET_MISMATCH`), treats an omitted port as libpq's 5432, **enforces** read-only on the connection before the first query (`READ_ONLY_UNAVAILABLE` otherwise), always closes the connection without committing, distinguishes marker-absent / marker-read-failure / multiple-rows, and refuses direct construction of `VerifiedTestTarget` plus malformed manifests (`MANIFEST_INVALID`). This is documented as a mistake-guard library contract, not a security boundary.
### Tests

* 126 offline tests across the three new suites: `tests/test_db_migrate.py` (53), `tests/test_employee_repository.py` (25), `tests/test_test_database_guard.py` (48) — all fakes, temporary directories, and synthetic identities; fresh-process import-hygiene coverage for each new module. The audit-follow-up cases (psycopg-3 error shape, every prohibited-DDL bypass, ambiguous identities, read-only ordering, connection closing, LF/CRLF checksum stability, forged targets) are included in those counts.
### Changed (owner decision — audit finding H-3)

* **OQ-1 lock mechanism replaced: Option B implemented.** The owner approved superseding the original transaction-scoped `pg_try_advisory_xact_lock` — which the audit showed is released before the per-migration transactions it is meant to protect — with a **session-scoped, nonblocking `pg_try_advisory_lock` held on a dedicated connection for the entire run**. `src/db_migrate.py` now acquires it before any state check (ledger creation included), holds it across every per-migration COMMIT, and releases it from one `finally` path covering success, typed failures, unexpected exceptions and a failed acquisition; the executor contract gained `release_advisory_lock()` (release + close, idempotent and no-op safe) and a documented ownership split (executor owns the dedicated connection, runner owns its lifecycle). A release failure is reported without masking the original error — a note when something else is propagating, a typed `MigrationCleanupError` when nothing else failed. **Per-migration transaction and ledger semantics are unchanged**; Option A (one outer transaction) was rejected because it would collapse them. 13 new offline lifecycle tests (`tests/test_db_migrate.py` 40 → 53).
### Security notes

* PostgreSQL stores employee **metadata only**; the JSONL journal remains the sole authoritative attendance journal; no journal access, camera, enrollment-artifact access, or real employee/biometric data occurs in this step or its tests.
* No PostgreSQL server was connected to in this step: all database behavior is the offline-tested contract; the real psycopg-backed executor, the no-serve-during-migration wiring, and Tier-2 integration verification remain later authorized steps (owner must also provision the dedicated test database and establish the marker). The blank-DSN refusal and Gate 1.2 redaction discipline are unchanged and reused.
## [Unreleased] — Phase 3, Step 1.4: Windows single-process startup guard

### Added

* `src/api_guard.py`: Windows-only startup guard — an OS-enforced exclusive `msvcrt.locking` byte-range lock on one byte at offset 0 of `DATA_DIR/api_guard.lock` (path derived from validated `AppSettings.data_dir`). Opened `a+b`; the initial byte is written only when the file is empty, so repeated startups never grow the file. The handle is held for the guarded server's entire lifetime; orderly shutdown releases it, and abnormal process termination is covered by the OS releasing the byte range with the process (a stale guard file never blocks a later startup). Contention/acquisition failures raise the typed `StartupGuardError`; non-Windows platforms raise `StartupGuardUnavailableError` deterministically (no POSIX fallback). Exception messages are fixed sanitized constants.
* `run_server` guard lifecycle: acquisition happens before any request can be served and before Uvicorn is imported (minimal edit in `src/api.py`, disclosed because that file owns `run_server`); the release is the context-manager exit on orderly shutdown. Direct library callers of `run_server` get the same protection; `--print-bind` and app construction never acquire the guard.
* `tools/run_api.py`: guard failures surface as the documented exit code 3 (distinct from configuration exit code 2) with a single sanitized one-line diagnostic — no traceback, no paths.
* `tests/test_api_guard.py`: 14 hardware-free tests using per-test temporary `DATA_DIR` values and real subprocesses — contention across processes, denial while serving, acquisition after orderly release and after abrupt termination, stale-file tolerance, idempotent lock bytes, Uvicorn-never-starts proof, sanitized exit 3, `--print-bind` guard-freedom, and a real graceful-Uvicorn-shutdown release; children are always killed and reaped in `finally`.

### Security notes

* The guard is a **local single-process development safeguard**, not authentication and not a production security boundary; it prevents two API processes serving concurrently on one machine and nothing more.
* Non-Windows platforms fail explicitly rather than silently substituting a weaker Python-level lock; POSIX locking support remains out of scope for Phase 3.
* No database connection, schema change, migration, journal access, camera, or biometric/real-runtime-data access occurs in this step (test-enforced hygiene).

## [Unreleased] — Phase 3, Step 1.3: Loopback-only API foundation

### Added

* `src/api.py`: FastAPI application foundation serving exactly the approved eight `/api/v1` endpoints; only `GET /api/v1/health` is implemented, while the seven non-health approved routes exist at their approved methods and answer a typed `501 NOT_IMPLEMENTED` envelope (no business decision, no database reach, no attendance claim) until their authorized later step. Documentation URLs (`/docs`, `/redoc`, `/openapi.json`) are disabled so the served inventory is exactly the approved eight. No CORS or authentication middleware is installed.
* One stable client-facing error envelope (`{"error": {"code", "message"}}`) with machine-readable codes separate from human messages: `HTTP_ERROR` (registered against Starlette's base `HTTPException`, so framework 404/405 responses use the same sanitized envelope), `REQUEST_INVALID`, `INTERNAL_ERROR` (500 logging trusted diagnostics server-side only), plus `CONFIG_INVALID` / `DATABASE_UNAVAILABLE` / `DATABASE_CONFIG_INVALID` handlers reserved for the database-backed step; raw exceptions, tracebacks, DSNs/credentials, and internal paths never reach responses.
* `tools/run_api.py`: settings-driven single-process development server entry point; binding uses the already-validated `AppSettings.api_host`/`api_port` (never duplicated or bypassed). Non-loopback/invalid `API_HOST`/`API_PORT` fails fast with exit code 2, a sanitized one-line diagnostic, no traceback, and no server start; `--print-bind` prints the validated bind without serving.
* `tests/test_api.py`: offline, hardware-free verification — fresh-subprocess import hygiene (no psycopg/CV/attendance/camera/uvicorn imports and no connection on import or app construction), exact-eight route inventory, ephemeral-loopback real-uvicorn tests over stdlib HTTP with a DB-connection tripwire, sanitized 500 with a credential-bearing synthetic exception, typed-code handler contracts, and runner CLI behavior.

### Security notes

* The API binds loopback-only by validated configuration; loopback binding is a development safety measure, not a production security boundary. There is no authentication and no CORS in this step; any network exposure requires an approved auth/RBAC design in a later phase.
* Nothing in this step connects to PostgreSQL, changes the schema, runs migrations, touches the attendance journal, or accesses camera/biometric data. Importing or starting the API performs no side effects (test-enforced).

## [Unreleased] — Phase 2, P2-6: Check-out event support, journal-backed session recovery, checkout-aware reporting

### Added

* `EventType.CHECK_OUT` (serialized value `check_out`) in the unchanged five-key journal envelope at the unchanged schema version 1; accepted check-outs are persistable through the existing store like check-ins.
* `AttendanceConfig.check_out_cooldown_seconds = 300.0` (validated like the existing cooldowns; `check_in_cooldown_seconds` untouched). The value is an engineering default, not a calibrated organizational policy.
* `src/attendance.py` `AttendanceEngine`: three independently capacity-bounded maps (check-in anchors, check-out anchors, open-session markers), open-session decisions (accepted checkout closes the session and starts the independent checkout cooldown without clearing the check-in anchor; checkout without a known open session is rejected eventless and stateless), and the additive `open_session_lookup` constructor hook for durable adjudication of in-memory misses (strict Boolean contract; typed error on non-Boolean; exceptions propagate; never a silent `False`; never cached). No automatic checkout trigger exists.
* `src/attendance_recovery.py`: pure `fold_latest_events(events)` (per-employee max of `(occurred_at, journal_position)`; equal timestamps by later journal position; UTC datetime comparison; deterministic), shared by `recover_session_state` (open-session/check-out-anchor recovery off the folded latest event), the pre-existing check-in anchor recovery (unchanged contract), and `make_journal_open_session_lookup(store)` (fresh validated `load_events()` per invocation; corruption/I-O errors propagate, never coerced to `False`). Additive engine restoration APIs `restore_open_session` / `restore_check_out_anchor` follow the established P2-3 restoration contract.
* `src/integration_demo.py` durable paths: `recover_attendance_startup_state` performs **one** validated journal snapshot feeding both the P2-3 check-in-anchor replay and the P2-6 open-session/check-out-anchor replay, before any attendance processing, detector load, or camera open; the durable engine's session hook is the journal-backed lookup. Corrupt/unreadable journals stop durable startup before any hardware is touched; default non-durable behavior is unchanged and `--durable` remains opt-in.
* `tools/attendance_report.py --summary`: `CHECK_INS` counts `check_in` events only (pre-P2-6 journals keep the prior output byte-identically) and an additive `CHECK_OUTS` table counts `check_out` events only when the selection contains at least one checkout; count-oriented only (no duration/payroll inference).
* Documentation: README journal-compatibility/upgrade-rollback section, ARCHITECTURE D23, DEVELOPMENT_STATUS Step 26.

### Notes

* **Rollback compatibility risk (verified from source):** releases through the P2-5 checkpoint (commit `38984f6`) map the unknown `check_out` event type to `CorruptAttendanceJournalError` during `load_events()` — a whole-journal fail-closed rejection, not a per-record skip. A journal that already contains checkout events becomes entirely unreadable by such releases; the recommended practice is a verified journal backup before upgrading and a backup restore (never hand-edited journal lines) for rollback. The store's unknown-event-type and torn-tail handling is otherwise unchanged.
* Ordinary verified attendance continues to produce only `check_in` events; a checkout only occurs through an explicit checkout decision request reaching the engine. Test verdicts (2026-10-27 session, hardware-free, synthetic data): recovery 56, core battery 258, integration/durable/report 104, integration-demo CLI 49, report CLI 40 — all passed, exit 0 each; `git diff --check` exit 0. No camera, no real biometric/attendance data, no Git mutations.

## [0.24.0] — 2026-10-24 — Phase 2, P2-5: Opt-in durable composition wired into live and smoke modes (owner-approved wiring milestone)

### Added

* `tools/run_integration_demo.py`: one opt-in `--durable` flag shared by `--smoke` and `--live` (default **off**; default-off invocations keep the exact pre-P2-5 behavior and output). Smoke mode propagates the flag into `run_smoke` and, when enabled, prints a clearly-labeled durable summary (cooldown anchors recovered, the four persistence-outcome counts, and a note that the run's journal lives in the temporary directory removed on exit). A durable smoke run stopped by a journal-load or recovery error exits `1` with a clear `durable smoke mode stopped before any event processing` message — fail closed, never silently degraded. Live mode passes the flag through `LiveModeConfig.durable`; a journal-load or recovery failure is reported through the existing live-failure path (nonzero exit) because it is raised before the camera ever opens.
* `src/integration_demo.py` — `run_smoke`: new keyword-only `durable=False` and `wall_clock=None`. When durable, the real Step 13 engine is composed with the P2-1 `AttendanceEventStore` via the unchanged P2-2 `DurableAttendanceService`, and the P2-3 `recover_cooldown_anchors` replay runs **before any frame is processed** (a journal-load or recovery error propagates — durable mode stops before processing events, never silently downgraded). The documented four outcome states are reported verbatim (nothing redefined); created events are appended exactly when the engine creates them (per-record fsync, uncertainty never retried); the synthetic but real-shaped fixture behavior is unchanged. `SmokeRunResult` gains additive default fields `durable_outcomes` (per-frame persistence statuses in frame order; empty when flag-off) and `durable_recovered_anchors`; the no-event honesty path (no fabricated events) is unchanged and now reachable in durable runs too. The smoke journal is scoped to the run's temporary `AppSettings` — the smoke temporary directory is removed with it on exit.
* `src/integration_demo.py` — `run_live`: `LiveModeConfig` gains an additive `durable=False` attribute (default path untouched: no store constructed, no journal directory read or written, recovery never called). With the flag on, the durable engine/store/recovery/service composition runs **before** any hardware acquisition — recovery completion precedes the detector load and camera open, and journal-load or recovery errors stop the run before anything is opened (fail closed). Verified frames carry the same `VERIFIED …` line as before and additionally print one `durable:` line for `PERSISTED` / `PERSISTENCE_REJECTED` / `PERSISTENCE_UNCONFIRMED` outcomes (`NO_EVENT` stays silent, matching the unknown-face reporting convention); uncertain appends are never retried; unknown-face handling, recognition thresholds, temporal policy, and event contracts are exactly as before. `run_live` gained a keyword-only `wall_clock` injectable (default `datetime.now(UTC)`) solely for the durable branch's engine timestamps and recovery age computation.
* `tests/test_durable_live_mode.py` (16 tests) plus 13 new tests in `tests/test_run_integration_demo_cli.py`: flag parsing/default-off/position-independence and exact propagation into `run_smoke` (both flag states) and `LiveModeConfig` (with the other live options provably untouched); durable smoke happy path (exact one-event persistence, `("no_event","no_event","persisted","no_event","no_event")` outcome sequence, wall-clock timestamp agreement, durable detail segments, five-key journal privacy envelope); restart simulation (journal carried to a fresh run → recovery restores the anchor → frame-3 suppression, nothing re-appended); cooldown boundary (journaled age 299 s suppressed; exact 300 s expired → fresh event persisted); persistence rejected/uncommitted surfacing with exactly one append attempt (never retried) and a provably unchanged/empty journal; corrupt journal and unsupported schema version stopping durable smoke typed-ly before processing; flag-off smoke never creating the journal directory and never calling recovery (probe-tested); durable live fail-closed ordering proven with recording camera/detector doubles (corrupt journal → error before any hardware load), durable live clean run printing the recovery summary and writing nothing, and flag-off live leaving the journal untouched; durable smoke CLI failure exit 1 with the typed error surfaced.

### Notes

* **Default-off byte discipline (tested):** without `--durable` no journal directory/file is created anywhere, `recover_cooldown_anchors` is never invoked, and smoke/CLI output is exactly the pre-P2-5 output; the durable summary and `durable:` details appear only in flag-on runs. Durable smoke journals inside its temporary directory (removed with it); durable live journals to the configured `data/attendance/events.jsonl` (UTC timestamps only, unchanged schema). Failure handling: recovery/journal-load errors fail closed in both modes (smoke CLI exit 1 with typed message; live raises through the existing failure path before the camera opens); uncertain appends are reported and never automatically retried (the P2-2 contract).
* Phase 2 wiring honesty: P2-1 (store), P2-2 (composition), P2-3 (recovery), and P2-4 (report CLI) existed unchanged and were wired by P2-5 into opt-in live/smoke paths only — the report CLI is not part of any run loop (it remains an on-demand operator tool). No thresholds changed; no unknown-face biometrics are stored (the unknown-face path is untouched); no frames, crops, embeddings, or similarity scores are logged; no check-out/shift/lateness/daily-dedup business rules were added (separate milestone, sequence unchanged). **Real-camera durable behavior is not verified**: the owner may separately run `--live --durable` and record the outcome — no such evidence exists yet. Empirical CV accuracy evaluation remains BLOCKED pending the required consented labeled dataset and evaluation procedure. Focused suites 65 passed (13 new CLI + 16 new durable-mode + previous CLI tests) and related suites 260 passed; full suite 994 passed (965 prior + 29 new), exit 0 each (`pipefail`-captured); camera not opened during any automated test; no real biometric/enrollment/attendance data accessed; nothing staged or committed (Git state untouched).

## [0.23.0] — 2026-10-24 — Phase 2, P2-4: Read-only attendance report CLI (operator inspection only, no live wiring)

### Added

* `tools/attendance_report.py`: a read-only operator CLI over the unchanged P2-1 journal (`<DATA_DIR>/attendance/events.jsonl`). Lists events in deterministic chronological order by default (`occurred_at`, ties resolved by original journal position — the project's documented tie-break) with `--journal-order` as the explicit append-order alternative; verbatim repeatable `--employee` ID filtering (IDs are never normalized); UTC date filtering as half-open intervals (`--since` inclusive at that date's midnight; `--until` inclusive over its whole day via a next-midnight exclusive bound — fractional seconds fully covered; `--day` = both together, mutually exclusive with the pair); `--summary` per-employee × per-day counts (day order, then verbatim employee ID). Duplicate `event_id` records are displayed as-is, never de-duplicated or warned about (the store's documented limitation is reported, not hidden). Output carries exactly the four schema fields (UTC timestamp, event type, employee ID verbatim, event ID verbatim) — no scores, names, or biometric content.
* Deliberate exit contract, argparse's default error exit overridden: `0` success (including an empty journal and an incomplete trailing record — the torn tail is surfaced as a stderr warning while valid preceding rows print, per the loader's exclude-the-fragment semantics, never repaired); `2` corrupt journal / unsupported schema version / unreadable data — the store's typed error goes to stderr and NO event rows are printed (a failed load is never presented as an empty report); `3` invalid arguments or dates — checked before any journal access; `--help` follows the untouched default argparse path (prints help, 0).
* Import/execution hygiene (asserted by tests): importing the tool module loads no `src` modules at all (the store imports are deferred into `main()`, because the store's module graph transitively includes recognition-layer types); executing a full report imports the P2-1 store but never constructs a camera, detector, or recognizer model (proven by turning `cv2.VideoCapture` / `cv2.FaceDetectorYN` / `cv2.FaceRecognizerSF` / `onnxruntime.InferenceSession` into hard failures in a test); importing creates no data-directory tree.
* `tests/test_attendance_report_cli.py` (38 tests): empty/missing/zero-byte journals exit 0; single and multi-event listings; chronological default with a journal-position tie-break; `--journal-order` distinct ordering; verbatim/repeatable employee filtering with no-match handling; half-open date boundaries including fractional seconds at 23:59:59.999999Z and the next-midnight exclusive edge; deterministic `--summary` (row order and counts asserted, filter-respecting); torn-tail warning with rows; corrupt mid-file and unsupported-schema → exit 2 with no rows and byte-identical journal; invalid dates/`--day` conflicts/empty interval → exit 3 with untouched journal bytes; `--help` → 0; journal bytes byte-identical after every success-path invocation; subprocess import hygiene (no `cv2`/camera/biometric modules in `sys.modules`, no data-dir creation); in-process no-initialization guard.

### Notes

* Explicit limitations: UTC-only date display and filtering (site-local timezone support deliberately deferred — the journal stores UTC only); duplicate `event_id` lines print as-is by design. The CLI is **not wired into the live attendance workflow** (no caller; the live demo remains unconnected to persistence, unchanged); it never appends, truncates, repairs, rewrites, or locks the journal. Journal schema, store behavior, recovery API, and the P2-2 four-state outcome contract are unchanged. No new dependencies (stdlib `argparse`/`datetime` only); no files under `src/`, `requirements.txt`, or `pytest.ini` touched. Focused CLI suite 38 passed and full suite 965 passed (929 prior + 36 new), exit 0 each under `pipefail`; camera not opened; no real biometric/enrollment/attendance data accessed; nothing staged or committed.

## [0.22.0] — 2026-10-23 — Phase 2, P2-3: Restart recovery of attendance cooldown anchors (read-only replay, no live wiring)

### Added

* `src/attendance_recovery.py`: `recover_cooldown_anchors(engine, store, *, wall_now)` — deterministic, read-only restart recovery. Loads the journal in full through the unchanged P2-1 `load_events()` **before** any engine mutation (a failed load can never leave a partially recovered engine; `CorruptAttendanceJournalError` / `UnsupportedJournalSchemaVersionError` propagate unchanged — a failed load is never treated as an empty journal), selects per employee the latest persisted `CHECK_IN` by UTC `occurred_at` (ties by journal position; deterministic under out-of-order records and the store's documented duplicate-`event_id` retry limitation), and restores each unexpired anchor via the engine's new additive API. Nothing is appended, rewritten, or created; no attendance event is emitted; the torn-tail `incomplete_trailing_record` flag is passed through on the frozen `CooldownRecoveryReport` (restored IDs, expired/clamped counts, records scanned). Log lines carry counts only — never employee IDs, never biometric content.
* `src/attendance.py` (additive only): `AttendanceEngine.restore_suppression_anchor(employee_id, *, elapsed_seconds)` — places one anchor at `monotonic_now - elapsed_seconds` in the current run's monotonic domain; returns `False` when the age is already at or beyond the configured cooldown (expired — nothing stored). The engine remains the single cooldown authority (its own `check_in_cooldown_seconds` decides expiry; LRU bounded-state policy identical to `update()`); a wall timestamp is never stored as or compared as a monotonic value. Existing engine behavior is untouched (the monotonic read/validation was factored into `_monotonic_now()` verbatim).
* `tests/test_attendance_recovery.py` (28 tests) and a new `TestRestoreSuppressionAnchor` class in `tests/test_attendance_engine.py` (16 tests): empty/missing journal recovery with zero side effects, one-event restore with exact remaining-cooldown boundary, per-employee independence, latest-event selection, real-chain replay (engine + store + `DurableAttendanceService` over a temp journal — suppressed frames and non-verified results never become replayable events), expiry at/after the exact boundary, out-of-order and duplicate-ID determinism, torn-tail exclusion with flag pass-through, corrupt/unsupported-schema all-or-nothing failure (no false success, no partial state), journal bytes byte-identical after replay, the explicit clock-skew policy (backward → clamp to full cooldown; forward → expired worst case one extra event), wall↔monotonic mapping, and replay-then-process matching pre-restart behavior.

### Notes

* Clock-skew policy (explicit, conservative, documented in D20 and the module): wall clock moved backward across a restart → negative age clamped to zero (suppress for the full cooldown — worst case one *delayed* legitimate check-in, never a duplicate); wall clock moved forward → expired anchors are simply not restored (worst case one additional check-in, the engine's documented bounded-state worst case). Honest limit: cross-run cooldown precision is bounded by wall-clock reliability between runs; within a run, suppression remains monotonic-exact. Recovery is not wired into live mode (no caller); the P2-2 four-state outcome contract and the README live-mode statement are unchanged. No engine decision semantics, journal schema, threshold, or dependency changed. Focused suite 96 passed (28 recovery + 16 new engine tests plus the two modules' existing tests; engine/store/persistence re-runs green), relevant suites 212 passed, full suite 929 passed (exit 0 each).

## [0.21.0] — 2026-10-23 — Phase 2, P2-2: Durable attendance composition (engine + store, no live wiring)

### Added

* `src/attendance_persistence.py`: `DurableAttendanceService` — composes the unchanged Step 13 `AttendanceEngine` (decision authority) with the unchanged P2-1 `AttendanceEventStore` (persistence authority). `process(result)` feeds the temporal result to the engine unmodified; a decision without an event appends nothing; a created event is appended exactly once. A frozen `DurableAttendanceOutcome` reports exactly four explicit states: `NO_EVENT` (verbatim decision carried), `PERSISTED` (append/fsync confirmed), `PERSISTENCE_REJECTED` (the store raised `AttendanceStoreInputError` before any write — a confirmed failure: journal provably unchanged, record definitively absent), and `PERSISTENCE_UNCONFIRMED` (any other store error — an uncertain outcome; the original exception object is preserved unmodified with the exact event and a short reason — never presented as a durable check-in, and **never automatically retried**, since the journal may already contain the record and a retry could duplicate it). Other store exceptions and engine `AttendanceInputError`s propagate unchanged. Collaborators are structurally validated (callable `update`/`append`), so injected doubles work; construction performs no filesystem work; log lines carry statuses only, never employee IDs.
* `tests/test_attendance_persistence.py`: 19 deterministic, hardware-free tests — the three-outcome matrix (no-event ×3 statuses with zero appends and verbatim decision carriage; persisted exactly-once same-object append; unconfirmed with identity-preserved exception), no automatic retry across repeated failures, store input-error family mapping, non-store programming errors propagating unlabeled, engine exception propagation with zero appends, frozen outcome, construction validation and no-side-effects, and real-engine integration with injected clocks (VERIFIED → one exact event; same-instant suppression → no append; exact 300 s cooldown boundary → second event).

### Notes

* No attendance decision, store contract, schema, threshold, or dependency changed; the live demo, smoke mode, and CLI tools are untouched — the service has no caller yet and wiring it into live mode is explicitly future work. Engine cooldown anchors remain engine-instance-lifetime; restart recovery is future work. Focused suite 19 passed, relevant suites 166 passed, full suite 883 passed (exit 0 each).

## [0.20.0] — 2026-10-22 — Phase 2, P2-1: Durable attendance event store (storage only)

### Added

* `src/attendance_store.py`: `AttendanceEventStore` — an append-only JSON Lines journal persisting existing, already-validated `AttendanceEvent` values at `<DATA_DIR>/attendance/events.jsonl` (path derived from `AppSettings` like every other storage root). On-disk record schema is exactly five keys (`schema_version: 1`, `event_id`, `employee_id`, `event_type`, `occurred_at` in UTC ISO-8601); the same five-key envelope is enforced on load, so records carrying extra keys — biometric, diagnostic, or future — are typed errors, never silently reinterpreted. No face images, crops, embeddings, similarity scores, or unknown-person data pass through this module.
* Torn-tail recovery contract: after an interrupted append, loading excludes an incomplete trailing fragment and reports it (`incomplete_trailing_record=True`) instead of hiding it; corruption anywhere else raises `CorruptAttendanceJournalError` with the exact journal line number and is never silently skipped. Appending over a torn tail repairs it first — a trailing fragment that is a fully valid record is salvaged by appending the missing newline (the record is preserved); otherwise the complete-line prefix is republished via the staged-temp-file → fsync → atomic `os.replace` pattern (the Step 09 precedent), the store's only rewrite path. A failed repair raises and leaves the journal byte-unchanged.
* Append durability policy: normal appends never rewrite the journal — `open("a")` + `flush()` + `os.fsync()` per record; a record counts as persisted only after fsync returns, and every directory/write/flush/fsync failure raises `AttendanceStorePersistenceError` with the caller told to treat the event as unconfirmed (documented, and pinned by a test, that a record may still physically be present after an fsync failure — appends cannot be retracted).
* `src/config.py`: additive derived path `AppSettings.attendance_dir` (`data_dir / "attendance"`) mirroring `embeddings_dir`; no existing configuration, validation, or behavior changed.
* `tests/test_attendance_store.py`: 47 deterministic, hardware-free tests (append/loading/order/per-type round-trips, verbatim IDs and timestamps, load-is-read-only, no-construction side effects, privacy envelope, full load-validation matrix with line numbers, unsupported schema versions, torn-tail salvage/truncate/failed-repair semantics, typed error hierarchy).

### Notes

* Storage only in this step: the store is not wired into the live demo or the attendance engine yet (next phase step), and no existing attendance behavior changed — the full suite passes unchanged (858 tests = 811 prior + 47 new). Honest limits recorded: no cross-process file locking or `event_id` dedup (retry/once-policy belongs to the composition layer), fsync covers the file — not the directory entry — and there is no query/audit API yet; empirical CV evaluation remains separately blocked and untouched.
* Post-audit fix (same day): an ID carrying a lone Unicode surrogate passes event construction but cannot be UTF-8 encoded — `append()` now raises the documented typed `AttendanceStoreInputError` (cause preserved, journal verified byte-identical, no partial data) instead of an unwrapped `UnicodeEncodeError`; four new boundary tests pin surrogate rejection, zero-byte-journal loading, directory-at-journal-path behavior in both directions, and load of a complete valid trailing fragment missing only its newline (full suite now 864 tests).

## [0.19.0] — 2026-10-22 — Phase 1, Step 20: Unknown-face handling wired into live mode (report-only, real handler)

### Added

* `src/integration_demo.py` (`run_live`): the live pipeline now integrates the existing `UnknownFaceHandler` (Step 12) through its authoritative `observe_temporal` contract — the same pattern smoke mode already uses. The real handler is constructed once per live session (default frozen `UnknownFaceConfig` with the bounded 30 s non-refreshing cooldown and `max_sessions` LRU cap; in-memory only, no persistence). On every full-chain frame (single face, quality-accepted, recognizer available) the frame's temporal verification result is fed to the handler, and live console output gains deterministic report-only lines: `unknown-face outcome observed (…)` for the first unresolved observation of an episode, `suppressed (…; suppressed_frames=N)` for repeats inside the cooldown, and `episode_ended (suppressed_frames=N)` when a temporally verified identity resolves the episode. `NO_ACTION` (nothing unknown, or a verified identity with no active episode) stays silent. Frames without detection/quality rejection never fabricate temporal evidence (the live loop never ran the recognizer on them before and still does not); single MATCHED frames remain non-verified per the Step 11 streak contract; recognition, temporal verification, attendance decisions, duplicate suppression, and camera cleanup are unchanged.
* `run_live` gained a keyword-only `monotonic` injectable clock (same default-resolution convention as `run_smoke`; default `time.monotonic`) solely so the episode-cooldown boundaries stay deterministic in hardware-free tests.
* `tests/test_integration_demo.py`: 9 focused hardware-free tests — pure `unknown-face outcome` formatting (observed/suppressed/episode-ended, count appendix, no-appendix cases); the report helper against the real `UnknownFaceHandler` with a deterministic clock (first unresolved observation reported once, repeats suppressed with the running count, a verified identity resolving the episode with EPISODE_ENDED and without leaking the employee ID into the unknown-face line, and NO_ACTION silence); and a full live-loop wiring test with injected camera/detector/assessor/embedder/recognizer/verifier/attendance doubles asserting the exact OBSERVED → SUPPRESSED → SUPPRESSED → EPISODE_ENDED → fresh OBSERVED console sequence, exactly one attendance decision (verified frame only), and clean camera release.

### Notes

* Report-only: the unknown-face lines print statuses and suppressed-frame counts only — never crops, embeddings, identities, or other quality metrics, and nothing is written to files or logs by this wiring. The live demo's attendance semantics are untouched: an unresolved observation can never authorize an event.

## [0.18.0] — 2026-10-20 — Phase 1, Step 18: Operator deletion CLI (preview → two-stage confirmation → derived-path scoped removal → verified absence)

### Added

* `tools/delete_enrollment.py`: operator CLI removing exactly one employee's enrollment artifacts (stored embedding `.npz` + `.meta.json`, the `employees_dir` manifest directory published by Step 07, and the `face_samples` directory). No deletion API exists in the existing services, so removal is strictly *derived-path* file/directory deletion built on the public validation APIs: the ID is validated through `src.enrollment.safe_dir_name` (exact Employee rules; traversal/`..`/dot-forms rejected before any filesystem work), every removed path is derived from the configured `AppSettings` roots only, and defensive containment checks re-verify each derived parent against the resolved root. Preview (plain run) prints present/missing status per artifact group with zero changes (exit 0); `--execute` without `--confirm-delete` is refused (exit 2, nothing runs); both separate flags together trigger deletion and never bypass ID validation or the target-existence check (a nonexistent enrollment is refused, exit 1). Removal order mirrors enrollment's publish order in reverse (embedding record → manifest → samples), so a mid-deletion crash can only leave the publish-safe orphaned-samples state, never a declared enrollment without images. Failures report exactly what was removed and what remains (exit 1, never fabricated success); success requires the ID to be provably absent through the real `EmbeddingStorageService.list_employee_ids()` plus direct artifact-existence checks. File contents (crops/vectors) are never read, printed, or logged. Exit codes: 0 success, 1 typed failure, 2 confirmation/argparse refusal.
* `tests/test_delete_enrollment.py`: 10 focused categories (all tmp-dir + injected double): invalid/malicious ID rejection before any filesystem work; nonexistent enrollment refusal with zero changes; preview makes no changes; missing individual artifacts tolerated; `--execute` without `--confirm-delete` refused; successful deletion of all artifact groups; deletion/storage failure with partial-failure reporting; final candidate-verification failure (ID still listed → no success); isolation (another employee's files and shared model files untouched); success only when the target is no longer discoverable.

### Notes

* Deletion is irreversible: recovery is possible only by re-enrolling a re-consenting participant (documented in README). The live demo remains never-enrolling and never-deleting; both operations stay operator-driven. No thresholds, model files, dimensions, or service contracts were changed.

## [0.17.0] — 2026-10-20 — Phase 1, Step 17: Operator enrollment CLI (consent-gated enroll → bridge → candidate verification)

### Added

* `tools/enroll_employee.py`: operator CLI connecting the existing Step 07 `EnrollmentService.enroll` to the existing Step 16 `embed_published_samples` bridge — one command makes a consenting employee a recognition candidate. Composition only: no new recognition math, thresholds, persistence, camera, or model behavior. Flow: mandatory `--confirm-consent` gate (without it the tool does literally nothing — no prerequisite probe, no camera, no validation — and exits 2) → prerequisite probing for the operator-supplied `models/yunet.onnx` / `models/sface.onnx` (clear abort before any capture) → the existing bounded enrollment session (its own duplicate refusal and typed errors surface unchanged) → the bridge for exactly one embedding under `replace=False` → final proof that the ID is discoverable via `storage.list_employee_ids()` (the live recognizer's candidate path) before printing success. Failure reporting is honest and never fabricates success: duplicate enrollment/existing embedding → refused, nothing changed; embedding failure after a completed capture → the published enrollment stays on disk (legitimate Step 07 data) and the recovery path is printed. No crops, vectors, or embeddings are ever printed or logged. Exit codes: 0 success, 1 typed failure, 2 argparse/consent refusal.
* `tests/test_enroll_employee_cli.py`: 8 focused CLI categories (all mocked, hardware-free, biometric-free): consent declined does nothing; consent accepted runs enroll → bridge in order; real-validation ID/name rejection with the camera factory never touched; duplicate enrollment and duplicate existing embedding refusal (nothing overwritten); capture/enrollment failure (no embedding work); embedding generation/storage failure; final candidate-verification failure (no success message); success only when the ID appears in `list_employee_ids()`. Extended 2026-10-21 with the frame-size categories (parser surface, camera-config composition, flow/main wiring), still hardware-free.
* Opt-in live-demo sharpness diagnostic (2026-10-21): `tools/run_integration_demo.py --live --report-quality-metrics` — an explicit, disabled-by-default console-only flag under which frames the per-face gate rejects **specifically for blur** additionally print the already-measured sharpness value and the configured threshold, e.g. `[frame   12] rejected by quality: blur (sharpness=18.3, threshold=50.0)`. The metric is never recomputed, never saved to files, and never appended to `data/logs`; with the flag absent the output is byte-identical to the pre-diagnostic format. Motivated by the measured blur-rejection pattern on the development camera whose actual numeric values were computed but never surfaced; the values enable evidence-based Phase-2 threshold-calibration discussion and never auto-tune anything. Implementation: config flag on `LiveModeConfig`, a pure `_format_quality_rejection` formatter (plain line when the sharpness metric is unmeasured — never an invented value), CLI wiring that injects the keyword only when the operator passes the flag.
* Failure-output diagnostic tally on `tools/enroll_employee.py` (2026-10-21): the enrollment-failure line now appends a deterministic `rejections by reason` summary — counts of the already-recorded `EnrollmentResult.rejections` by their stable `FaceQualityReason` value, reasons lexicographically sorted (e.g. `rejections by reason: blur=1, no_faces=2, too_small=1`); omitted entirely when the session recorded no rejections. Diagnostic-only: prints reason names and counts, never frame indices, crops, quality metrics, or any biometric data; capture logic, acceptance thresholds, camera configuration, persistence, and success behavior are all unchanged. Motivated by the measured 60-attempt/0-sample failure whose specific rejection split was recorded in the result but hidden from the operator output.
* `--frame-size WIDTHxHEIGHT` on `tools/enroll_employee.py` (2026-10-21): optional camera frame-size override for the enrollment capture session — the same validated parser as `tools/run_integration_demo.py --frame-size`, reused rather than duplicated. Motivated by a measured failure on the development machine: the index-0 camera reports 640×480 while the configured default is 1280×720, so under the default the capture session aborted in `CameraService.open()` before any frame ("frames attempted: 0"; nothing published). The override changes only the *requested* frame size; the device index, all camera validation (`CameraOpenError` when the device cannot apply the requested size), and the configured default resolution remain unchanged.

### Notes

* The live demo (`tools/run_integration_demo.py --live`) remains never-enrolling; enrollment stays operator-driven and consent-gated. Real-camera recognition accuracy is still not claimed: automated tests exercise wiring with injected doubles only, and a live consented participant run remains the sole proof of real recognition.

## [0.16.0] — 2026-10-19 — Phase 1: Enrollment-to-recognition bridge (sample PNGs → one stored embedding per employee)

### Added

* `src/enrollment_bridge.py`: `embed_published_samples(employee_id, *, embedder, storage, settings)` — connects Step 07 enrollment to Step 10 recognition without duplicating any service: requires the published Step 07 `employee.json` eligibility marker (schema version 1, exact ID match, bool `is_active`), decodes every published face-sample PNG fail-closed (one unreadable sample aborts before any write), embeds each via the existing `FaceEmbedder` (typed errors surface unchanged), aggregates as the cosine centroid (per-sample L2 normalization then unit mean — verified compatible with the raw-feature cosine decision metric and the storage norm contract), and persists exactly one embedding via `EmbeddingStorageService.save(..., replace=False)` (duplicate records abort before any embedding work; no force-replacement path). Success re-proves recognition-side consistency through `storage.load` and `storage.list_employee_ids()`. No vectors/crops are ever logged or returned; the result carries facts only (ID, dimension, sample count).
* `tests/test_enrollment_bridge.py`: 16 focused tests (all synthetic non-biometric inputs, faked embedders, tmp dirs): successful bridge + candidate discovery through the real `FaceRecognitionService` (MATCHED) and `list_employee_ids`; exact cosine-centroid aggregation; missing/contradictory/incompatible manifests; zero samples and unreadable samples (fail-closed); ID-form rejection; non-storage instance rejection; embedder/dimension/zero-norm/canceling-sample failures persisting nothing; duplicate protection both via pre-existing records and second bridge runs; storage persistence failure.

### Notes

* No thresholds, model files, embedding dimensions, storage contracts, or existing services were changed. End-to-end *live* recognition after an enrollment still requires an authorized operator enrollment with a consenting human participant (real camera, real models); unit tests use synthetic vectors only and do not claim real-model recognition accuracy.

## [0.15.0] — 2026-10-14 — Phase 1, Step 15: Integration demo (integration & smoke green; live-camera real-world results not obtained; empirical CV evaluation still blocked)

### Added

* `src/integration_demo.py`: the Phase 1 integration orchestrator —
  composes the existing approved components (Steps 04–13) end to end
  (capture → detect → quality → embed → recognize → temporal verify →
  unknown-face handling → attendance event) with **no** new pipeline
  math or thresholds. Two explicitly separated modes: `run_smoke`
  (deterministic, hardware-free, temp-dir-only fixtures; real
  downstream engines; honest no-event outcomes) and `run_live`
  (explicitly opt-in real-camera run with prerequisite probing, a
  clearly-labeled partial demo while `models/sface.onnx` is absent,
  and guaranteed resource release on every exit path).
* `tools/run_integration_demo.py`: CLI entry point (`--smoke` default;
  `--live` opt-in with `--camera-index`, `--no-window`,
  `--max-frames`; optional `--frame-size WIDTHxHEIGHT` camera-frame
  override for `--live`, validated as two positive integer dimensions
  with a clear CLI error otherwise). Verified via `--help` and a
  `--smoke` run.
* `tests/test_integration_demo.py`: 20 focused tests covering the
  single-event happy path (exact ID `"007"`), per-stage checkpoint
  coverage, boundary-injection integrity, no-event guarantees for
  quality-rejected/no-face/unknown-evidence runs, real-data safety
  (repository `data/` untouched before/after), typed input errors,
  and the live mode's abort/prerequisite/headless paths.

### Notes

* Only a real, temporally `VERIFIED` identity reaches the real
  attendance engine; the integration layer never fabricates events
  or recognition results. Real camera/SFace inference was not
  exercised at Step 15 recording time (`sface.onnx` was then absent);
  empirical CV evaluation remains blocked exactly as recorded for
  Step 14.

## [0.14.0] — 2026-10-13 — Phase 1, Step 14: Testing & evaluation (software regression green; empirical CV evaluation blocked)

### Added

* `notebooks/09_phase1_evaluation.ipynb`: reproducible, privacy-safe
  Phase 1 evaluation notebook — environment & artifact availability
  (yuNet `yunet.onnx` PRESENT, `sface.onnx` MISSING; nothing is ever
  downloaded), safe regression-suite instructions with an opt-in
  runner cell, software-level detection contract checks + documented
  IoU helper + explicitly opt-in local YuNet smoke check on a
  synthetic frame, synthetic-quality threshold rows and face-count
  policy, synthetic-identity recognition decision rows,
  temporal/unknown-face/attendance behavior rows with injected fake
  clocks (no sleeps), machine-dependent software-overhead timing and
  an explicit limitations/spoof-boundary subsection. No camera is
  opened, nothing enrolled, the production `data/` store untouched,
  biometric files never read.
* `reports/phase1_evaluation.md`: evidence-based evaluation report;
  every value labeled MEASURED / TEST COVERAGE / NOT RUN / BLOCKED /
  NOT MEASURED with reasons — regression results, artifact table,
  detection (precision/recall NOT RUN — no annotated dataset),
  synthetic quality rows, recognition decisions with FAR/FRR NOT
  MEASURED (missing embedding model), behavior rows for temporal/
  unknown-face/attendance incl. exact cooldown boundaries, the
  documented-but-unexecuted spoof scenario plan (no resistance
  claim), risks, and reproduction instructions.

### Notes

* Step 14 status is **not** claimed fully passed: software regression
  (654 tests) is green; empirical CV evaluation (accuracy, FAR/FRR,
  real-lighting quality, spoof resistance, camera latency) remains
  blocked on the missing `sface.onnx` artifact and consented labeled
  data. No model, dataset, or biometric files were added.

## [0.13.0] — 2026-10-13 — Phase 1, Step 13: Attendance event engine

### Added

* `src/attendance.py`: `AttendanceEngine` — deterministic,
  independently testable attendance-event engine strictly on the
  approved Step 11 trust boundary: only a structurally valid
  `VERIFIED` temporal result can authorize a check-in; raw
  recognition results (including `MATCHED`) are rejected input;
  `COLLECTING`/`INTERRUPTED` yield `NOT_VERIFIED`; malformed inputs
  and invalid clock outputs fail safely with typed
  `AttendanceInputError` (no event, no state change, no fabricated
  success). Optional injectable `active_lookup` (the Step 10 hook
  pattern; no new manifest/storage reads) yields
  `INACTIVE_EMPLOYEE` for inactive verified employees and is never
  invented when absent.
* Structured event & decision: frozen `AttendanceEvent(event_id,
  employee_id, event_type, occurred_at)` — `EventType.CHECK_IN` only
  (no check-out/shift/lateness/payroll logic in this step);
  timezone-aware `occurred_at` normalized to UTC (naive rejected);
  documented `uuid.uuid4().hex` event-ID default with validated
  injectable factory; no biometric data carried. Frozen
  `AttendanceDecision(status, event, reason)` with
  `{EVENT_CREATED, NOT_VERIFIED, INACTIVE_EMPLOYEE, SUPPRESSED}`
  — `event` is non-`None` only on `EVENT_CREATED`.
* Duplicate suppression (in-memory, bounded, non-refreshing): one
  `CHECK_IN` per employee per `check_in_cooldown_seconds=300.0`
  (initial engineering value, not a calibrated policy); exact
  boundary (`elapsed < cooldown` suppressed, `== cooldown` new
  event); anchors on an injectable monotonic clock — never refreshed
  by repeated frames; per-employee independence; LRU-bounded at
  `max_tracked_employees=64`. **Documented restart limitation:**
  anchors live for the engine instance only — this is not durable,
  cross-process exactly-once protection.
* Explicit clock separation: `clock_wall` (timezone-aware UTC
  datetimes, naive rejected) for event timestamps vs
  `monotonic_clock` (finite values, invalid outputs rejected) for
  suppression — backward wall-clock movement cannot bypass duplicate
  protection or expire anchors. No sleeps in tests (injected fake
  clocks).
* `tests/test_attendance_engine.py`: 52 deterministic,
  hardware-free tests covering the 30-item Step 13 checklist (trust
  boundary, event schema, suppression boundaries and expiry, config
  validation, clock failures and backward time, reset semantics,
  instance isolation, factory-failure atomicity, bounded LRU state,
  and side-effect-free import/construction).

### Notes

* The engine is not connected to the camera loop; no orchestration,
  dashboard, database/CSV persistence, or audit trail was added.
  Identity/recognition/attendance responsibilities remain separate.
  Step 14 (testing & evaluation) and Step 15 (integration demo) were
  not started.

## [0.12.0] — 2026-10-13 — Phase 1, Step 12: Unknown-face handling

### Added

* `src/unknown_face_handler.py`: `UnknownFaceHandler` — conservative,
  deterministic, in-memory unknown-face handling strictly on top of
  the approved Step 10 recognition and Step 11 temporal-verification
  contracts. Two documented entry points: `observe_temporal()` is the
  authoritative trust boundary (only a `VERIFIED` temporal result
  resolves an unresolved episode as a known, temporally verified
  presence; outcomes never carry an identity), `observe_recognition()`
  is observability-only (a raw `MATCHED` is classified
  `MATCH_UNVERIFIED` — never an identity). Frozen
  `UnknownFaceOutcome(status, observation, suppressed_frames, reason)`
  with `UnknownFaceStatus.{NO_ACTION, OBSERVED, SUPPRESSED,
  EPISODE_ENDED}` and one-to-one `UnresolvedObservation` values; no
  employee IDs, scores, frames, crops, or names ever carried.
* Deterministic episode/cooldown policy: first unresolved observation
  opens one `OBSERVED` alert per caller-managed session; repeats
  within `episode_cooldown_seconds` are `SUPPRESSED` (counted); the
  cooldown is non-refreshing and the episode expires exactly at
  alert + cooldown (injectable monotonic clock — no sleeps in
  tests); a VERIFIED identity ends an active episode
  (`EPISODE_ENDED`); `reset(session_key=None)` ends one or all
  episodes explicitly.
* Bounded state: at most `max_sessions` episode records (LRU
  eviction), no unbounded histories; the project has no stable
  face-track identifier, so suppression is a documented
  unresolved-session policy, not evidence that repeated frames show
  one unknown person (no tracker added; no cross-person merging).
* `src/config.py`: frozen `UnknownFaceConfig` + `UNKNOWN_FACE` —
  `episode_cooldown_seconds=30.0`, `max_sessions=8`,
  `max_session_key_length=128`, all **initial engineering defaults**
  pending Phase 2 calibration; strict validation (bools rejected for
  numeric fields, NaN/inf/non-positive cooldowns rejected).
* `tests/test_unknown_face_handler.py`: 56 deterministic, hardware-
  free tests (synthetic results, injected fake clock) covering the
  verified/unverified boundary for every status, identity-free
  classification, cooldown boundaries and non-refreshing expiry,
  reset/EPISODE_ENDED semantics, bounded state and LRU eviction,
  session isolation and key validation, fail-safe malformed inputs,
  frozen types, and side-effect-free import/construction.

### Notes

* Unknown-face handling does **not** record attendance, generate
  events, persist any data (images/embeddings/audit trails), or add
  tracking/notifications/network. Real-camera integration and
  operational calibration remain future work.

## [0.11.0] — 2026-10-13 — Phase 1, Step 11: Temporal / multi-frame verification

### Added

* `src/temporal_verification.py`: `TemporalVerifier` — deterministic
  multi-frame temporal verification **on top of** the Step 10 result
  contract (consumes `RecognitionResult` values one at a time; no
  duplication of cosine similarity, thresholds, storage, or manifest
  logic). Evidence policy: only consecutive `MATCHED` frames for the
  **same** employee ID accumulate positive evidence; `UNKNOWN`,
  `AMBIGUOUS`, and `NO_CANDIDATES` never contribute and **break** the
  streak (`INTERRUPTED`, no identity reported); a matched frame for a
  different ID starts a fresh candidate streak (cross-ID evidence is
  never combined). Verification: `VERIFIED(employee_id)` exactly when
  the uninterrupted same-ID streak reaches `min_consistent_frames`
  (frozen `TemporalVerificationResult` with
  `COLLECTING`/`VERIFIED`/`INTERRUPTED` statuses, bounded
  `streak_frames`/`window_frames_used` counters, short reason).
  `reset()` clears all evidence (instance-scoped); one instance per
  tracked face/session — no shared state. Bounded retention only
  (deque capped at `window_frames`); no frames, crops, embeddings,
  scores, or names retained; employee IDs preserved verbatim
  (`"007"`, `"EMP-0042"`). Repeated post-verification frames are
  idempotent state reporting, not recurring verification events.
* `src/config.py`: frozen `TemporalVerificationConfig` +
  `TEMPORAL_VERIFICATION` — `min_consistent_frames=3`,
  `window_frames=10`, both **initial engineering defaults** pending
  Phase 2 real-camera calibration; strict validation (plain ints,
  bools/floats rejected; `window_frames >= min_consistent_frames`).
* `tests/test_temporal_verification.py`: 51 deterministic,
  hardware-free tests covering the temporal checklist (initial state,
  threshold, cross-ID isolation, ID preservation, per-status
  non-evidence, interruption, window bounds, reset & isolation,
  config validation, malformed `MATCHED` refusal, boundaries,
  bounded state, frozen results, and a side-effect-free
  import/construction subprocess check).

### Notes

* Temporal verification is **not** an attendance event; recording
  arrives in Step 13. Deterministic logic only — no real-camera or
  real-recognition-pipeline accuracy validation was performed.

## [0.10.0] — 2026-10-12 — Phase 1, Step 10: Face recognition

### Added

* `src/face_recognition.py`: `FaceRecognitionService` — one reusable,
  injectable recognition decision (crop → Step 08 embedder → Step 09
  storage candidates → deterministic cosine ranking → typed result).
  Decision only — no temporal verification (Step 11), no liveness, no
  unknown-face capture, no attendance events, no camera/writes/
  network. Recognition is a similarity-based decision, never proof of
  identity.
* Similarity & decision: pure cosine `a·b / (‖a‖‖b‖)` in [-1, 1]
  (`cosine_similarity`, unit-testable; validated 1-D/non-empty/
  finite/equal-dimension/non-zero-norm inputs; nothing mutated).
  Deterministic rank by `(-score, employee_id)`; statuses `MATCHED`/
  `UNKNOWN`/`AMBIGUOUS`/`NO_CANDIDATES` in frozen `RecognitionResult`
  (best/runner-up/margin scores + short reason; identity assigned
  only on unambiguous MATCHED). `best == threshold` ⇒ MATCHED;
  `margin == min_margin` ⇒ MATCHED; identical top scores ⇒ AMBIGUOUS
  (ties never resolve into identity). Single candidates decided on
  threshold alone.
* `src/config.py`: frozen `RecognitionConfig` + `RECOGNITION`
  — `min_similarity=0.36` (raw-cosine scale) and `min_margin=None`,
  both **explicitly provisional** until empirical calibration; range
  validation in `__post_init__`. The literature 0.6 threshold
  (normalized features) is deliberately not reused, because Step 08
  stores raw crop-only embeddings; `FaceProcessingConfig` unchanged.
* Employee eligibility via existing authorities only: the Step 07
  published enrollment manifest gates candidacy (no second source of
  truth); active status trusted from the manifest (or overridden by
  an injectable `active_lookup`); untrusted manifests are validated —
  unreadable/malformed/schema-mismatched/identity-contradicting ones
  raise the new typed `ManifestIntegrityError` (fail-closed default,
  documented `"skip"` escape hatch). Inactive employees are excluded
  from decisions but their records are never deleted. Stored IDs
  (`007`, `EMP-0042`) are preserved exactly.
* `src/enrollment.py`: backward-compatible public `safe_dir_name()`
  wrapper so the recognizer reuses the writer's exact encoded-name
  scheme (no duplication, no behavior change).
* Corruption & failure honesty: corrupt records surfaced via explicit
  candidates raise their typed Step 09 errors; a vanished record
  raises `RecognitionStorageError`; embedder failures raise
  `RecognitionModelError`; invalid inputs/config raise
  `RecognitionInputError`. Results/logs never contain crops or full
  vectors (privacy by contract, tested).
* `tests/test_face_recognition.py`: 74 deterministic tests on fake
  embedders + temp-dir real storage (no real SFace artifact, no
  camera, no network, no real biometrics) covering: matches, explicit
  subsets, unknown, exact threshold/margin boundaries, ambiguity,
  ties, candidate-set edges, vector validation matrix (NaN/inf/zero-
  norm/empty/dimension mismatch), corrupt-record propagation,
  embedder/storage failures, config validation, ID preservation,
  active/inactive + manifest integrity, model-compatibility honesty,
  immutability, privacy, import/construction/foreign-CWD/subprocess
  hygiene.

### Verified

* Focused recognition tests: 74 passed.
* `python -m pytest` → **495 passed** (421 prior + 74 new) from the
  project root and an external working directory; stable across
  repeated runs.
* `git diff --check` → clean; no biometric artifacts in the repo.

### Known limitations

* **Real SFace inference remains unverified** (artifact absent,
  never downloaded; Steps 08/09 status carried forward) — all
  recognition tests are fake-backed with real validation rigor, and
  no recognition accuracy claim is made.
* Model identity is not machine-enforced (no identifier exists in
  Step 09 sidecars and none was invented): all candidates in one
  deployment must come from one known, consistent embedding-model
  generation (documented operational remedy; no format change).
* Thresholds/margin are provisional starting points on the raw
  cosine scale; Phase 2 calibration required before production use.
* Not included per plan: temporal verification (Step 11), liveness,
  unknown-face capture, attendance events, camera loop.

## [0.9.0] — 2026-10-12 — Phase 1, Step 09: Embedding storage

### Added

* `src/embedding_storage.py`: `EmbeddingStorageService` — saves,
  loads, lists, and validates stored face embeddings under the
  existing configured `data/embeddings/` directory. Storage only: no
  matching (Step 10), no recognition, no attendance, no enrollment
  changes; storage proves nothing about identity.
* Storage format (one choice, documented): per employee one NumPy
  `.npz` array file (`np.savez` write / `np.load(allow_pickle=False)`
  read — no pickle, no object arrays) plus a JSON metadata sidecar
  (schema `format_version: 1`: exact employee ID, declared dimension,
  `float32` dtype marker, timezone-aware UTC `stored_at`). Record
  name stems reuse Step 07's traversal-proof percent-encoding; IDs
  (`007`, `EMP-0042`) survive byte-exactly and must satisfy the
  `Employee` model rules. No database, no new dependency.
* Contracts: `save(employee_id, embedding, *, replace=False)` accepts
  a Step 08 `FaceEmbedding` or a raw 1-D float array (normalized to
  the float32 on-disk contract); `load()` re-validates everything on
  every call treating stored files as untrusted input;
  `exists()` counts only complete record pairs;
  `list_employee_ids()` skips corrupt sidecars instead of crashing.
  The constructor's `expected_dimension` (default `0` = any positive
  dimension) is enforced on both save and load, making cross-model
  dimension compatibility explicit (`EmbeddingRecordFormatError`).
* Safety: save validates the vector (1-D, non-empty, floating, finite,
  non-zero norm) and the ID **before any write**; a record is never
  overwritten without the explicit `replace=True` flag (files staged,
  flushed, fsync-ed; hard-link publication fails loudly on a
  concurrent winner; publication order array-then-sidecar so a crash
  can leave an unpublished array but never a metadata-declared record
  without its validated sidecar); failed attempts clean only their
  own staged/unpublished artifacts. Typed errors:
  `EmbeddingStorageInputError` (ValueError),
  `DuplicateEmbeddingRecordError`, `EmbeddingRecordNotFoundError`,
  `CorruptEmbeddingRecordError`, `EmbeddingRecordFormatError`,
  `EmbeddingPersistenceError`. Returned records are frozen with
  write-protected vectors. Import/construction perform no filesystem
  work (directories created only when a real save needs them).
* `tests/test_embedding_storage.py`: 79 deterministic tests on
  synthetic vectors in temporary directories (no real biometrics, no
  network): round trips, exact-ID preservation, vector validation
  (NaN/±inf/zero-norm/shape/dtype), duplicate refusal + explicit
  replace, corruption matrix (garbage files, invalid JSON, object
  arrays, smuggled pickle bytes that must never execute, on-disk
  NaN, dtype/shape/dimension/ID mismatches, naive timestamps,
  unknown dtype markers, incompatible schema versions), traversal
  and malicious-ID rejection before any write, write-failure cleanup
  with unrelated data untouched, hygiene (import/construction/
  foreign-CWD/fresh-subprocess/no-device-no-network), and output
  isolation.

### Verified

* Focused embedding-storage tests: 79 passed.
* `python -m pytest` → **421 passed** (342 prior + 79 new) from the
  project root and an external working directory; stable across
  repeated runs.
* `git diff --check` → clean.
* No biometric artifacts in the repository (tests use temp dirs).

### Known limitations

* Storage does not consult enrollment manifests (deliberate — no
  second identity source-of-truth); recognizing only enrolled
  employees is Step 10's gating decision.
* Crash between the two file publications leaves an orphan array
  (never a declared record without metadata); orphans are skipped by
  `exists()`/`list_employee_ids()` but not garbage-collected.
* Model identity/version is not recorded (SFace exposes no version
  API); dimension compatibility is the explicit contract instead.
* Not included per plan: matching/recognition (Step 10), temporal
  verification, unknown-face handling, attendance logic.

## [0.8.0] — 2026-10-11 — Phase 1, Step 08: Face embedding generation

### Added

* `src/face_embedding.py`: `FaceEmbedder` — converts one BGR uint8
  face crop (the exact format Step 07 persists) into a validated
  float32 1-D embedding. Explicit `load()`/`is_loaded`/`embed()`
  lifecycle; import and construction are side-effect-free;
  `backend_factory` injectable (tests use fakes; the real default is
  `cv2.FaceRecognizerSF`, bundled in the pinned opencv-python wheel —
  no new dependency, no `onnxruntime`). Typed errors:
  `FaceEmbeddingInputError` (ValueError) / `FaceEmbeddingModelError`
  (RuntimeError) / `FaceEmbeddingOutputError` (RuntimeError).
  Validated frozen `FaceEmbedding` result: write-protected vector,
  dimension, pre-normalization L2 norm, explicit dtype marker.
* Output contract: 1-D, finite, dimension validated against the
  configured `expected_dimension` (0 = accept any non-empty),
  zero-norm rejected (never divided), L2 normalization only when
  `normalize_output=True` (contract-driven, not convention).
* `tests/test_face_embedding.py`: 33 deterministic tests on
  injected fakes — input contract, lifecycle, generation/output
  validation (NaN/inf/zero-norm/shape), output isolation,
  hygiene (import/construction/foreign-CWD/fresh-subprocess), and
  Step 07 PNG-crop format roundtrip compatibility.

### Model approach

* **SFace** (OpenCV Zoo `face_recognition_sface_2021dec.onnx`) chosen
  over insightface buffalo: buffalo's ArcFace path requires five
  landmarks that Step 07 crops do not carry; SFace's documented
  crop→112×112 preprocessing works on plain crops; Apache-2.0 (vs
  research-only buffalo); bundled DNN loader in the pinned wheel.
* The SFace artifact is **operator-supplied** at `models/sface.onnx`
  and **never downloaded**; until provided, `load()` raises
  `FaceEmbeddingModelError`. **Real-model inference is pending**
  (no artifact in this repository; unit tests are explicitly
  fake-backed).

### Verified

* Focused embedding tests: 33 passed.
* `python -m pytest` → **342 passed** (309 prior + 33 new) from the
  project root and an external working directory; stable across
  repeated runs.
* `git diff --check` → clean.

### Known limitations

* Crop-only (no landmark alignment) SFace accuracy is unmeasured;
  Phase 2 evaluation on real footage required before any accuracy
  claim.
* Not included per plan: embedding persistence (Step 09),
  matching/recognition (Step 10), liveness, attendance logic.

## [0.7.0] — 2026-10-11 — Phase 1, Step 07: Multi-image face enrollment

### Added

* `src/enrollment.py`: `EnrollmentService` — one controlled, bounded
  capture session per employee: identity validation via the existing
  `Employee` model (IDs preserved exactly, `007`/`EMP-0042`),
  duplicate-refusal before any capture, camera/detector/assessor
  orchestration through the existing Step 04–06 services, per-sample
  accept/reject with explicit typed reasons, and staged persistence.
  Typed errors: `EnrollmentInputError`, `DuplicateEnrollmentError`,
  `EnrollmentPersistenceError`. Results: frozen `EnrollmentResult` with
  COMPLETED/CANCELLED/FAILED status, accepted `SampleRecord`s,
  per-frame `SampleRejection`s (reason + measured quality), attempt
  count and duplicate-skip count. Camera released on every exit path;
  cancellation and failure never persist; persistence failures clean
  up only current-attempt artifacts. Camera, detector, assessor,
  config, and settings are injectable (hardware-free tests).
* `src/config.py`: `EnrollmentConfig.max_capture_attempts=60` — the
  bound preventing endless capture loops when frames keep failing;
  validated `>= min_samples`.
* Storage layout (both roots already git-ignored):
  `<data>/employees/<encoded-id>/employee.json` (schema version 1;
  full Employee serialization incl. `is_active`, sample count,
  per-sample file/UTC time/quality metrics) and
  `<data>/face_samples/<encoded-id>/sample_001.png`. `<encoded-id>` is
  a deterministic percent-encoding of the exact ID (dots encoded),
  making path traversal structurally impossible. Existing enrollments
  are never overwritten; samples stage in `.staging-` dirs, are
  verified by re-decoding, and publish samples-first,
  manifest-last.
* `tests/test_enrollment.py`: 38 deterministic tests with fakes and
  synthetic frames — validation, duplicate refusal, capture flow,
  cancellation, camera lifecycle/errors, service exceptions, attempt
  budget, byte-duplicate skipping, persistence layout/content,
  path-safety encoding, failure cleanup, and import hygiene.

### Verified

* Focused enrollment tests: 38 passed.
* `python -m pytest` → **309 passed** (271 prior + 38 new) from the
  project root and an external working directory; stable across
  repeated runs.
* Fresh-interpreter/foreign-CWD hygiene: import and service
  construction create no directories and touch no camera/model/files.
* `git diff --check` → clean.

### Known limitations

* Near-duplicate biometric similarity is out of scope (needs
  embeddings, Step 08); only exact byte-duplicate suppression exists.
* Multi-file persistence is best-effort atomic, not transactional: a
  crash between sample and manifest publication can leave orphan
  sample files — never a declared enrollment without images.
* Capture/sampling thresholds are initial defaults; Phase 2
  calibration pending.

### Not included (per plan — later steps)

* Embeddings (Step 08), recognition (Step 10), liveness, attendance
  logic, CLI/GUI enrollment UX.

## [0.6.0] — 2026-10-10 — Phase 1, Step 06: Face quality assessment

### Added

* `src/quality.py`: `FaceQualityAssessor` — deterministic per-face
  image-quality gating plus the frame face-count policy.
  * `assess_face(frame, detection)`: measured metrics (usable box size,
    Laplacian-variance sharpness, grayscale mean brightness) plus an
    optional landmark orientation proxy, returning a frozen `FaceQuality`
    with an explicit `FaceQualityDecision` (ACCEPT/REJECT) and a stable,
    machine-readable `FaceQualityReason` for the first-failed check
    (stable order: out_of_frame → too_small → no_landmarks/pose → blur
    → too_dark → too_bright). Rejections still carry the measured
    metrics; unusable inputs (fully-out-of-frame box) reject with all
    metrics `None` — nothing is invented.
  * `assess_frame_faces(detections)`: face-count policy kept separate
    from image quality — `no_faces` / `multiple_faces` / `None`. Even a
    policy-rejected multi-face frame leaves every face individually
    assessable for future multi-face use.
  * Errors mirror Step 05 conventions: `FaceQualityInputError`
    (a `ValueError`) for contract-violating inputs; typed reasons for
    valid inputs that fail quality gates. Frames and detections are
    never mutated; no camera/model/file/network surface.
* `src/config.py`: new frozen `QualityConfig` + project-wide `QUALITY`
  instance (Step 02 convention: tune thresholds in one place).
  Defaults are initial calibration starting points, not proven
  biometric cutoffs: `min_face_size_px=80`, `min_sharpness=50.0`,
  brightness window `[40, 220]`, `pose_yaw_tolerance=0.15`,
  `pose_pitch_tolerance=0.35`, `pose_policy="optional"|"required"`,
  `require_single_face=True`. Fail-fast `ValueError` validation.
* `src/face_detection.py` (backward-compatible): `FaceDetection` gains
  an optional `landmarks` field — five `(x, y)` points in canonical
  YuNet order, populated only from real 15-column backend rows, `None`
  otherwise; non-finite landmark values drop the landmarks, keep the
  box. Legacy code constructing `FaceDetection` without landmarks is
  unaffected.
* `tests/test_quality.py`: 56 deterministic tests with synthetic
  images (private-seeded RNG so expected metric values are
  order-independent) and real `cv2` metric computation; plus 4
  landmark regression tests in `tests/test_face_detection.py`.

### Verified

* Focused quality tests: 56 passed. Face-detection tests: 46 passed.
* `python -m pytest` → 271 passed (215 prior + 56 new) from the project
  root and an external working directory; stable across repeated runs.
* Fresh-process import hygiene: no camera, no model init, no state at
  import or assessor construction; no unrelated ML stack loaded.
* `git diff --check` → clean.

### Known limitations

* The orientation check is a geometric landmark proxy — **not** 3D
  pose estimation; cannot distinguish head rotation from facial-shape
  variation. Without landmarks (`pose_policy="optional"`) the check is
  skipped and the pose metrics stay `None`.
* Thresholds are initial, testable defaults; calibration on real
  enrollment footage is deferred to Phase 2 evaluation.

### Not included (per plan — later steps)

* Enrollment itself (Step 07), embeddings (Step 08), recognition,
  temporal verification, attendance logic, liveness, multi-frame
  quality decisioning.

## [0.2.0] — 2026-09-23 — Phase 1, Step 02: Configuration & constants

### Added

* `src/config.py`: centralized configuration and constants.
  * Frozen application constants: `APP_NAME`, `PROJECT_ROOT`
    (cwd-independent, derived from `__file__`), `CAMERA`,
    `FACE_PROCESSING`, `ENROLLMENT` (validated frozen dataclasses —
    the single place to tune thresholds in later steps).
  * Environment-specific `AppSettings` via `load_settings()`:
    `APP_ENV` (development/testing/staging/production), `DEBUG` (strict
    boolean), `DATA_DIR`, `LOG_DIR` (relative values anchored to the
    project root) plus derived paths (`employees_dir`,
    `face_samples_dir`, `embeddings_dir`, `models_dir`, `reports_dir`).
  * `ConfigError(ValueError)` fail-fast handling for invalid environment
    values; invalid constants raise `ValueError` at import.
  * `ensure_directories(settings)` for explicit directory creation —
    importing the module performs no side effects.
* `.env.example`: added `APP_ENV` and `DEBUG`; documented the
  environment-vs-constants split (camera/face/enrollment constants stay
  in `src/config.py`).
* `tests/test_config.py`: 18 tests mapped to the six Step 02
  requirements (import surface, path resolution incl. foreign-cwd
  subprocess, value availability and frozen-ness, env overrides,
  invalid-value handling, import side-effect freedom).

### Verified

* `python -m pytest` → 38 passed (17 Step 01 + 18 Step 02), from both
  the project root and an external cwd.
* Fresh-interpreter check: importing `src.config` imports no CV/ML stack
  and creates no directories.

### Not included (per plan — later steps)

* Camera service, detection, quality, enrollment logic, embeddings,
  recognition, temporal verification, attendance logic.

## [0.3.0] — 2026-10-09 — Phase 1, Step 03: Employee data model

### Added

* `src/employee.py`: the identity-layer `Employee` model.
  * `Employee` — frozen, slotted dataclass with `employee_id`,
    `full_name`, `is_active`, `created_at` and `to_dict()` explicit
    serialization (dictionary only — not persistence).
  * Validation: `EmployeeValidationError(ValueError)` with actionable,
    field-specific messages; no silent coercion of invalid input.
  * Normalization: `employee_id` trimmed only (entries like `"007"` and
    `"EMP-0042"` preserved exactly); `full_name` trimmed plus internal
    whitespace collapsed, case preserved; `is_active` must be a real
    `bool`; `created_at` defaults to UTC now and must be timezone-aware.
  * Identity boundaries honored: no face data, embeddings, camera
    frames, recognition confidence, or attendance state in the model;
    no CV/ML/database dependencies (ARCHITECTURE.md D6).
* `tests/test_employee.py`: 38 tests mapped to the nine Step 03
  requirements (creation, field validation, whitespace rejection,
  boolean strictness, normalization, ID preservation, timestamps,
  serialization, import hygiene).

### Verified

* `python -m pytest` → 71 passed (35 Step 02 + 36 Step 03) from the
  project root.
* External-cwd run → 71 passed.
* Fresh-interpreter check: importing `src.employee` imports no CV/ML
  stack and performs no side effects.

### Not included (per plan — later steps)

* Employee persistence/repository and `employee_id` uniqueness
  enforcement (storage steps + Phase 3).
* Camera service, detection, quality, enrollment logic, embeddings,
  recognition, temporal verification, attendance logic.

## [0.4.0] — 2026-10-09 — Phase 1, Step 04: Live camera service

### Added

* `src/camera.py`: `CameraService` — the frame source for downstream
  face detection.
  * `open()` raises `CameraOpenError` if the device cannot be opened or
    configured framing cannot be applied; `read_frame()` returns
    `(True, frame)` only for verified non-empty device frames and
    `(False, None)` on failure; `release()` is idempotent and never
    raises; `is_open` reflects actual device state.
  * Context-manager support: `__enter__` performs the open,
    `__exit__` always releases the capture — even if the `with` block
    raises — and never masks the in-flight exception.
  * `CameraStateError` for invalid lifecycle misuse (reading/opening
    in the wrong state); `CameraError` is the common base.
  * Configuration comes solely from `src.config.CAMERA` (index,
    frame dimensions); logging reuses the Step 01 `get_logger`
    contract.
* `tests/test_camera.py`: 30 hardware-independent tests with
  deterministic `cv2.VideoCapture` fakes covering: success/failure of
  open and read, capture release and idempotent release, context-manager
  cleanup on normal and exceptional exit, no handle leak on failed
  open, no fabricated/stale frames, configured index/framing honored,
  custom `CameraConfig` injection, lifecycle-state semantics, and
  import hygiene (no `VideoCapture` instantiation at import).

### Verified

* Focused camera tests: 30 passed.
* `python -m pytest` → 101 passed (71 prior + 30 new), from both the
  project root and an external working directory.
* Fresh-interpreter checks: importing `src.camera` instantiates no
  `cv2.VideoCapture` and imports no ML stack.

### Not included (per plan — later steps)

* Face detection, quality assessment, enrollment, embeddings,
  recognition, attendance logic; camera reconnection/background
  streaming/multi-camera management by design.

## [0.5.0] — 2026-10-09 — Phase 1, Step 05: Face detection

### Added

* `src/face_detection.py`: `FaceDetector` — locating faces in
  caller-supplied frames (no identification, no camera ownership).
  * Backend: `cv2.FaceDetectorYN` (YuNet ONNX) from the already-pinned
    opencv-python dependency — **no new dependency added**. Verified
    empirically that opencv-python 5.0.0.93 ships no cascade files and
    no YuNet model; the ONNX model is operator-supplied
    (`models/yunet.onnx`, never auto-downloaded, never auto-created).
  * `FaceDetector.load()` is explicit and idempotent;
    `FaceDetectionInputError` (a `ValueError`) covers invalid frames
    (None/empty/wrong-dim/channels/dtype/zero-size); frames are never
    mutated; `FaceDetectorLoadError` covers missing/corrupt models;
    `FaceDetectorError` covers backend failures — failures are never
    misreported as "no faces".
  * `FaceDetection` frozen result: `x, y, width, height` pixel box plus
    backend-supplied `confidence` (None when absent, never invented),
    clamped to frame bounds, fully-outside boxes dropped.
  * Detection threshold comes from `FACE_PROCESSING.detection_confidence`
    (Step 02); nothing hardcoded.
* `tests/test_face_detection.py`: 42 deterministic tests (typed stub
  backend for correctness paths, real-backend failure integration for
  missing/corrupt models, fresh-process import hygiene — no camera, no
  model load, no network, no filesystem writes at import).

### Verified

* Focused face-detection tests: 42 passed.
* `python -m pytest` → 143 passed (101 prior + 42 new), from both the
  project root and an external working directory.

### Not included (per plan — later steps)

* Face quality assessment, enrollment, embeddings, recognition,
  temporal verification, attendance logic. The YuNet model file itself
  must be supplied by the operator before real-world detection runs.

## [0.1.0] — 2026-09-23 — Phase 1, Step 01: Project structure & environment

### Added

* Git foundation: `.gitignore` covering virtual environments, `.env`
  secrets, biometric data (`data/employees/`, `data/face_samples/`,
  `data/embeddings/`), runtime logs, and model weights.
* Python 3.14 virtual environment; `requirements.txt` with pinned
  foundation packages: `numpy 2.5.3`, `opencv-python 5.0.0.93`,
  `python-dotenv 1.2.3`, `pytest 9.1.1`. All wheels install successfully
  on Python 3.14 (Windows x64).
* Project directory skeleton: `src/`, `notebooks/`, `data/{employees,
  face_samples,embeddings,logs}/`, `models/`, `tests/`, `reports/`,
  `docs/` (placeholders via `.gitkeep`).
* `src/logging_setup.py`: `get_logger(name)` providing an idempotent
  console + rotating-file logging setup (`data/logs/app.log`, 5 MB × 5),
  configured via `LOG_LEVEL` / `LOG_DIR`.
* `.env.example` documenting the environment keys actually consumed by
  the implemented code.
* `tests/test_environment.py`: 17 verification tests (venv detection,
  Python version, package imports, logging behavior, directory skeleton).
* `pytest.ini` with `pythonpath = .` for invocation-independent imports.
* Project documentation: `README.md`, `PROJECT_PLAN.md`,
  `ARCHITECTURE.md` (incl. decisions D1–D4), `DEVELOPMENT_STATUS.md`.

### Verified

* `pytest tests/ -v` → 17 passed (Python 3.14.7, venv interpreter).
* Bare `pytest` and external-cwd invocation → 17 passed.
* `git check-ignore` confirms generated/biometric paths are excluded.

### Not included (per plan — later steps)

* Camera capture, face detection, quality, enrollment, embeddings,
  recognition, temporal verification, attendance logic.
* Phases 2–7 (business rules, PostgreSQL/FastAPI, dashboard, RBAC,
  Docker, advanced liveness).
