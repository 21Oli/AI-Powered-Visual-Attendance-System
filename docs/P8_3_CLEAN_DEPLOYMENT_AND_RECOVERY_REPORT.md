# P8.3 — Clean Deployment and Recovery Validation Report

**Project:** AI-Powered Visual Attendance System
**Checkpoint:** P8.3 — Clean Deployment and Recovery Validation
**Execution date:** 2026-12-02
**Baseline commit:** `e7ffd1a7bb31cb41fb47b8950691e03991b61f47` (branch `main`, tree `80d189c01cd302b07042875f08e4a8d12e298dff`)
**Disposition:** **PASS WITH FINDINGS**

---

## 1. Executive summary

P8.3 was executed as a controlled validation exercise from a disposable
`git archive` snapshot of the verified commit. The application was prepared in
an isolated Python environment and an independent frontend dependency tree,
configuration behaviour was exercised against synthetic values only, synthetic
attendance and audit artifacts were created through the real persistence code,
and those artifacts were backed up, restored into an empty destination and
re-verified.

| Area | Result |
|---|---|
| A — Clean source snapshot | **PASS** — 472 committed files, 8,483,786 bytes; no `.env`, `.venv`, `.git`, `node_modules`, or biometric data |
| B — Isolated environment and dependencies | **PASS** — Python 3.14.7 venv, 30 distributions, exit 0; `npm ci` 401 packages, exit 0, lockfile content unchanged |
| C — Configuration validation | **PASS** — 17/17 cases; fail-closed defaults and sanitized refusals confirmed |
| D — Local startup and shutdown | **PASS WITH LIMITATION** — 11/11 executed checks; full serving startup **NOT TESTED** (no disposable PostgreSQL) |
| E — Synthetic persistence | **PASS WITH FINDING** — 25/25 checks; audit rotation gap recorded as **F-P83-01** |
| F — Backup | **PASS (local, synthetic only)** — 5 files, hashes recorded |
| G — Recovery and post-recovery | **PASS** — 16/16 checks, including fail-closed invalid-recovery cases |
| Frontend loopback startup/shutdown | **PASS** — HTTP 200 on `/` and `/login`, loopback-only listener, clean shutdown |

Across the executed probes there were **70 assertions (17 config + 25
synthetic + 16 recovery + 11 startup + 1 dotenv), 0 failures**. One material
deployment finding (**F-P83-01**) and one material unverified area (full
backend serving without a disposable database) prevent a clean **PASS**.

No product source, test, configuration, dependency declaration, lockfile,
environment file or Git state was modified. No database, cloud service,
camera, model or real employee/biometric data was accessed. Nothing was
committed or pushed.

---

## 2. Authorization and accepted prerequisites

The project owner authorized execution of P8.3 in the project conversation.
The mandatory prerequisite gate was verified before any artifact was created:

| Prerequisite | Evidence | Result |
|---|---|---|
| P8.1 accepted | `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md`, `### Phase 8 — accepted by the owner WITH FINDINGS (2026-12-02)` | Verified |
| P8.2 accepted | Same ledger entry, disposition `ACCEPTED — PASS WITH FINDINGS` | Verified |
| P8.1 report available | `docs/P8_1_FULL_SYSTEM_INTEGRATION_VALIDATION_REPORT.md`, SHA-256 `d541d353…6485` | Verified |
| P8.2 report available | `docs/P8_2_SECURITY_AND_RELIABILITY_ACCEPTANCE_REPORT.md`, SHA-256 `a5d197e4…4f28` | Verified |
| P8.2 corrected backend file count | Report contains **50** files (C1b–C10); the literal `**51**` does not occur | Verified |
| P8.2 Node 3 clarification | `### G.1 Clarification — subsequent-write refusal in Node 3` present | Verified |
| P8.2 execution artifacts | `tmp/p8_2/` present, 25 entries, untouched | Verified |
| `tmp/p8_3/` absent | Absent before preflight; created only after all gates passed | Verified |

Acceptance authority is the project owner; no external approver, signature or
additional authority is implied.

---

## 3. Repository baseline and integrity

Recorded before execution:

- Branch: `main`
- HEAD: `e7ffd1a7bb31cb41fb47b8950691e03991b61f47`
- Upstream: `origin/main` at the same commit
- Remote: `https://github.com/21Oli/AI-Powered-Visual-Attendance-System.git`
- `git status --short` before execution:
  - ` M docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md`
  - `?? docs/P8_2_SECURITY_AND_RELIABILITY_ACCEPTANCE_REPORT.md`
  - `?? tmp/p8_2/`
- Known P8.2 documentation state preserved exactly (hashes above unchanged at
  the end of P8.3).

No Git mutation was performed: no commit, push, reset, clean, checkout, branch
change, rebase or amend.

---

## 4. Clean snapshot procedure and result

**Procedure:** the committed tree was exported without consulting the working
directory, local environment files or ignored content:

```bash
git archive --format=tar HEAD | tar -x -C tmp/p8_3/snapshot
```

**Result:**

| Attribute | Value |
|---|---|
| Source | commit `e7ffd1a…`, tree `80d189c…` |
| Files | 472 |
| Bytes | 8,483,786 |
| File inventory | `tmp/p8_3/results/snapshot_files.txt` (SHA-256 `0e749295…3b27`) |
| Per-file SHA-256 | `tmp/p8_3/results/snapshot_sha256.txt` (SHA-256 `245849266…a061c`) |
| `data/` content | only `employees/.gitkeep`, `face_samples/.gitkeep`, `embeddings/.gitkeep`, `logs/.gitkeep` |
| `.env`, `.env.local` | absent |
| `.venv`, `.git`, `node_modules` | absent |
| Real biometric/employee data | absent |

**Sensitive-material scan (committed files only):** all 472 files were scanned
for private-key blocks, AWS access-key IDs, literal bearer tokens and
DSN-shaped strings. 79 DSN-shaped literals were found, all inside test modules
and phase documentation; their targets are loopback addresses,
`example.invalid`, `db`/`sentinel-host` fixtures, or private `10.0.0.x`
documentation examples. Password values were never printed. This pattern scan
cannot prove the absence of a secret encoded in an unrecognised form, but no
local environment file or real credential store entered the snapshot.

---

## 5. Isolated environment and dependency preparation

### Python

| Item | Value |
|---|---|
| Interpreter | 3.14.7 (MSC v.1944 64-bit) |
| Environment | `tmp/p8_3/environment/venv` (outside tracked source) |
| Creation | `python -m venv …` → exit 0 |
| Install | `…/python.exe -m pip install -r tmp/p8_3/snapshot/requirements.txt` → exit 0 |
| Distributions | 30 (`tmp/p8_3/results/pip_freeze.txt`, SHA-256 `2c9dc4ae…8998`) |
| Key versions | fastapi 0.162.0, uvicorn 0.54.0, psycopg 3.3.6, numpy 2.5.3, opencv 5.0.0, argon2-cffi 25.1.0, pytest 9.1.1 |
| Declaration changes | none; `requirements.txt` used verbatim |

Import verification: `src.config`, `src.attendance`, `src.attendance_store`,
`src.audit_writer`, `src.audit_schema`, `src.api_guard` and
`tools.audit_verify` all imported successfully in the isolated environment.

### Frontend

| Item | Value |
|---|---|
| Node / npm | v24.21.0 / 11.19.0 |
| Install | `npm ci --no-audit --no-fund` → exit 0 |
| Packages | 401 added |
| Duration | approximately 21 minutes (slow local filesystem/AV; Next.js also reported a slow-filesystem warning) |
| Lockfile | `frontend/package-lock.json` unchanged: normalized blob `9e644d8f94b2cfe025a40f14d63081ef0f77f1b3` equals `HEAD:frontend/package-lock.json` |
| Location | `tmp/p8_3/snapshot/frontend/node_modules` (outside the original working tree) |

No manifest, lockfile or dependency declaration was modified.

---

## 6. Configuration validation

Executed with the isolated interpreter, one fresh subprocess per case, with
every real `ATTENDANCE_*`/`API_*`/`APP_ENV`/`DATA_DIR`/`LOG_DIR` value removed
from the child environment and `PYTHON_DOTENV_DISABLED=1` set. 17/17 cases
passed (`tmp/p8_3/results/config_probe.json`, SHA-256 `3606691c…3a64`).

| Case | Expected | Result |
|---|---|---|
| defaults | development, `127.0.0.1:8000`, no DSNs, origin `http://localhost:3000`, non-Secure cookie | PASS |
| production defaults | empty origin allowlist (fail closed), Secure cookie | PASS |
| invalid `APP_ENV` | `ConfigError` | PASS |
| invalid `DEBUG` | `ConfigError` | PASS |
| non-integer port | `ConfigError` | PASS |
| out-of-range port | `ConfigError` | PASS |
| non-loopback `API_HOST` | `ConfigError` | PASS |
| explicit non-loopback opt-in | accepted | PASS |
| invalid opt-in value | `ConfigError` | PASS |
| bare hostname | `ConfigError` | PASS |
| duplicate origins | `ConfigError` after canonicalisation | PASS |
| origin with path | `ConfigError` | PASS |
| explicitly empty production origins | accepted as fail-closed | PASS |
| whitespace-only DSNs | treated as unset | PASS |
| synthetic DSN present | resolved, never connected | PASS |
| secret marker in error path | refused; marker absent from message | PASS |
| tier-2 opt-in | no effect on application settings | PASS |

**Unintended `.env` discovery:** a synthetic tree
(`tmp/p8_3/environment/dotenv_probe/`) confirmed that python-dotenv searches
upward from the calling module's location. With `PYTHON_DOTENV_DISABLED=1` it
loads nothing (`loaded: false`, sentinel absent); without it, the nearest
ancestor `.env` is loaded (`loaded: true`, sentinel present). Every P8.3 probe
therefore ran with dotenv disabled, and no repository `.env` value influenced
configuration. Recorded as guidance finding **F-P83-05**.

**Startup error sanitation:** the runner reports `invalid configuration` for
`API_HOST`/`API_PORT` problems without echoing the rejected values, and
database refusals print only stable codes (verified in section 7).

---

## 7. Backend startup and shutdown

Executed from the snapshot with absolute `DATA_DIR`/`LOG_DIR` under
`tmp/p8_3/startup` (so no lock or log touched `data/` or the snapshot's tracked
tree). 11/11 checks passed
(`tmp/p8_3/results/startup_validation.json`, SHA-256 `5038870f…d84c`;
log `tmp/p8_3/logs/startup.log`, SHA-256 `362be91c…b1a4`).

| ID | Check | Result |
|---|---|---|
| S1 | `--print-bind` prints `bind: 127.0.0.1:8000`, exit 0 | PASS |
| S2 | `API_HOST=0.0.0.0` refused, exit 2, sanitized, value not echoed | PASS |
| S3 | `API_PORT=abc` refused, exit 2, value not echoed | PASS |
| S4 | serving with no DSNs refused, exit 4, `DATABASE_CONFIGURATION_INVALID`, no traceback | PASS |
| S5 | malformed DSN with secret marker refused, exit 4, marker absent from output | PASS |
| S6 | identical application/test targets refused, exit 4, `TEST_DATABASE_TARGET_REJECTED` | PASS |
| S7a | single-instance guard holder acquired the lock | PASS |
| S7b | second process refused by the guard, exit 3 (before the schema gate) | PASS |
| S7c | guard holder released and exited 0 | PASS |
| S8 | no listener on 8000 or 3100 afterwards | PASS |

**Not tested:** a full serving startup (`uvicorn`), the anonymous health
endpoint, protected-endpoint 401 behaviour, DB-backed request paths, and
controlled shutdown of a serving process. The G2/G8 gate requires a PostgreSQL
application database whose migration ledger matches `migrations/*.sql`. No
disposable PostgreSQL instance was available: the Docker daemon is not running
(`docker ps` → cannot connect to
`npipe:////./pipe/dockerDesktopLinuxEngine`), and the local 5432 instance
belongs to the owner and is not disposable. **No database connection was
attempted.** This is recorded as **F-P83-02** and as **NOT TESTED**, not as a
pass.

---

## 8. Frontend startup and shutdown

Executed from the snapshot with `BACKEND_BASE_URL=http://127.0.0.1:8000` and
`--hostname 127.0.0.1 --port 3100`:

| Check | Result |
|---|---|
| Dev server ready | Next.js 16.4.6 (Turbopack), “Ready in 7.8s” |
| `GET /` | 200 |
| `GET /login` | 200 |
| Listener | only `127.0.0.1:3100` (netstat), no external interface |
| `X-Powered-By` | absent |
| Controlled shutdown | process tree terminated; port 3100 no longer listening |
| Orphans | none; ports 3100 and 8000 free afterwards |

Evidence: `tmp/p8_3/logs/frontend_dev.log` (`943e559d…e564`),
`frontend_http.log` (`f3586a07…8ff6`), `frontend_shutdown.log`
(`62844383…a9a1c`).

**Not tested:** the BFF proxy to the backend and the resulting authentication
responses, because no backend was serving (no database). No browser walkthrough
was performed.

---

## 9. Synthetic persistence validation

Fixture root: `tmp/p8_3/synthetic/` (disposable, synthetic identifiers only:
`SYNTH-EMP-001…003`). Real components exercised: `AttendanceEventStore`,
journal-backed open-session lookup, `AuditJournalWriter`, the real
`tools.audit_rotate` and `tools.audit_verify` CLIs. 25/25 checks passed
(`tmp/p8_3/results/synthetic_validation.json`, SHA-256 `8fb90e40…4846`;
log `tmp/p8_3/logs/synthetic.log`, SHA-256 `16047517…840e`).

| Objective | Evidence | Result |
|---|---|---|
| Synthetic attendance creation | 4 events appended (`check_in`, `check_out`, `check_in`, `check_out`) | PASS |
| Append-only behaviour | each append preserved the previous bytes as a prefix | PASS |
| Torn-tail handling | fragment excluded and reported (`incomplete_trailing_record=True`), then repaired by the next append; 4 valid complete lines | PASS |
| Corruption detection | invalid event type in a copied journal → `CorruptAttendanceJournalError` | PASS |
| Audit intent/result linkage | 3 chained records via the real writer | PASS |
| Global sequence continuity | sequence 1…5 across both segments | PASS |
| Segment sequence behaviour | segments `2026-12-001` (sealed, 3 records) and `2026-12-002` (2 records), each starting at 1 | PASS |
| Manifest authority | one `segment_sealed` entry; verifier reports 1 manifest entry / 1 archived segment | PASS |
| SHA-256 chain verification | verifier PASS before rotation and after continuation | PASS |
| Corruption detection (audit) | tampered stored digest in a copied archive → `ARCHIVE_HASH_MISMATCH`, exit 1 | PASS |
| Unsafe-write refusal | unwritable location → `AuditJournalUnavailableError`; stale writer after external append → `AuditJournalContendedError`, writer `POISONED` | PASS |
| Subsequent-write refusal after an uncertain audit outcome | not re-executed in P8.3; P8.2 executed the API/service-level tests (see section 14) | NOT RE-EXECUTED |
| Missing declared archive | verification exit 1, `ARCHIVE_MISSING` | PASS |

### F-P83-01 — first rotation fails on a fresh installation

The first `python -m tools.audit_rotate --journal <audit>/audit.jsonl` on an
installation created by the audit writer **fails**, because nothing creates the
`archive/` directory:

```
Audit operation: FAIL
Category: UNAVAILABLE
Detail: the audit installation is unavailable
```

Exit code 2. The active journal was left intact (identical bytes) and no
manifest was written. After creating `<audit>/archive` explicitly, the same
command sealed the segment correctly and the verifier passed. Nothing in
`src/audit_writer.py`, `src/audit_rotation.py`, `src/audit_manifest_store.py`
or `tools/audit_rotate.py` creates that directory, and no deployment document
instructs the operator to pre-create it. The failure is sanitized but not
diagnosable from the message. **Status: OPEN** (not repaired during this
checkpoint).

---

## 10. Backup procedure and evidence

The repository ships no backup command, so the operator-level procedure was a
byte-for-byte copy of the two durable artifacts — the attendance journal and
the audit installation (active journal, manifest, sealed archive) — into
`tmp/p8_3/backup/`. This is a local, synthetic-fixture backup only.

| Item | Value |
|---|---|
| Files | 5 (`data/attendance/events.jsonl`, `audit/audit.jsonl`, `audit/manifest.jsonl`, `audit/archive/audit-1-3.jsonl`, `audit/.rotation.lock`) |
| Inventory | `tmp/p8_3/results/backup_inventory.json` (`a2079f53…f90c`) |
| Inventory digest | `9486f3ced62830cedd84e26751139150c1ce98800c4807c3f4d41a9dfcc054eb` |
| Backed-up audit verification | PASS — 5 records, 2 segments, manifest relation intact |

The `.rotation.lock` file is a zero-byte advisory lock artifact; it contains no
data and was included only for byte-completeness.

---

## 11. Recovery procedure and evidence

Recovery was a copy of the backup into an empty destination
(`tmp/p8_3/recovery/restored/`), followed by hash comparison and verification.
16/16 checks passed (`tmp/p8_3/results/recovery_validation.json`, SHA-256
`587f5feb…2c1d`; log `tmp/p8_3/logs/backup_recovery.log`, SHA-256
`c45e89bf…e2af`).

| Check | Result |
|---|---|
| Destination empty before restore | PASS |
| Recovered hashes/sizes equal the backup inventory | PASS (5 files) |
| `tools.audit_verify` on recovered installation | PASS, exit 0 |
| Record count / last global sequence / last record hash | 5 / 5 / identical to source |
| Manifest entries, seals and final manifest hash | identical to source |
| Sealed archive bytes | identical (append-only history not rewritten) |
| Truncated trailing fragment | reported (`incomplete_trailing_record=True`), 3 complete records retained |
| Mid-file corruption | refused with `CorruptAttendanceJournalError` |
| Missing recovered archive | verification exit 1, `ARCHIVE_MISSING` |

---

## 12. Post-recovery integrity validation

| Check | Result |
|---|---|
| Recovered attendance journal loads | 4 records, order and event types preserved |
| Attendance/audit linkage | both installations derive from the same fixture and verify independently |
| Sequence and manifest invariants | unchanged after recovery |
| Subsequent attendance write | succeeds; journal remains append-only (5 records) |
| Subsequent audit write | succeeds; chain continues (6 records, sequence +1) |
| Invalid recovered attendance state | fail-closed (mid-file corruption refused) |
| Invalid recovered audit state | fail-closed (exit 1) |
| Original fixture unchanged | its bytes still equal the backup inventory exactly |

Recovery was performed with the application stopped. No claim is made about
backup consistency under live writes, about atomic snapshots, or about
production or distributed storage.

---

## 13. Findings and severity classification

### F-P83-01 — Audit rotation needs an `archive/` directory that nothing creates

- **Severity:** Medium
- **Category:** Product / Deployment
- **Description:** On a fresh audit installation, the first
  `tools.audit_rotate` run fails with `Category: UNAVAILABLE` because the
  archive destination directory does not exist. The writer creates only the
  journal's parent directory; rotation performs `os.replace` into
  `<audit>/archive/` without creating it; the manifest store and CLI do not
  create it either.
- **Reproduction:** create an installation with `AuditJournalWriter`, append
  records, run `python -m tools.audit_rotate --journal <audit>/audit.jsonl` →
  exit 2, `UNAVAILABLE`; then `mkdir <audit>/archive` and rerun → `SEALED`.
- **Expected:** rotation either creates the archive directory or names the
  missing prerequisite.
- **Actual:** sanitized generic `UNAVAILABLE`, no directory created.
- **Impact:** audit segments cannot be sealed on a fresh deployment by the
  documented procedure; an operator may leave the journal unrotated. No data
  was lost or corrupted in the observed failure (journal unchanged, no
  manifest written).
- **Type:** product defect (deployment/operability), not an environmental
  limitation.
- **Recommended disposition:** create the archive directory during
  initialization or emit a specific diagnostic and document the prerequisite.
  Not repaired in P8.3.
- **Status:** **OPEN**

### F-P83-02 — No disposable PostgreSQL, so backend serving is untested

- **Severity:** Low
- **Category:** Environment / Evidence
- **Description:** The G2/G8 startup gate requires a PostgreSQL database with a
  matching migration ledger. The Docker daemon is not running and the local
  5432 instance is owner-owned and not disposable, so full serving startup,
  health endpoint, 401 behaviour and serving-process shutdown were not
  executed.
- **Impact:** no evidence in P8.3 for the positive startup path or live HTTP
  behaviour; refusal paths are fully evidenced.
- **Type:** environmental limitation.
- **Recommended disposition:** repeat area D on a disposable PostgreSQL
  instance (container or owner-provisioned isolated database).
- **Status:** **OPEN**

### F-P83-03 — Slow dependency installation on this host

- **Severity:** Informational
- **Category:** Environment
- **Description:** `npm ci` needed approximately 21 minutes; Next.js warned
  about a slow filesystem. `pip install` was also delayed at start.
- **Impact:** developer/CI duration only; no correctness effect.
- **Status:** **OPEN** (informational)

### F-P83-04 — CRLF materialisation of `package-lock.json` in the snapshot

- **Severity:** Informational
- **Category:** Evidence
- **Description:** The extracted snapshot file is 268,628 bytes on disk versus
  the 261,028-byte blob, while its normalized blob hash equals
  `HEAD:frontend/package-lock.json`. `npm ci` did not alter lockfile content.
- **Impact:** none; recorded so the size difference is not mistaken for a
  modification.
- **Status:** **CLOSED** (verified benign)

### F-P83-05 — `.env` discovery walks up from the module location

- **Severity:** Informational
- **Category:** Deployment / Security
- **Description:** python-dotenv searches upward from the calling module's
  directory. An installation placed beneath a directory that contains an
  unrelated `.env` will load it unless `PYTHON_DOTENV_DISABLED=1` is set.
  Verified with a synthetic tree; the real repository `.env` was not read or
  printed.
- **Impact:** an unintended local environment file could supply configuration
  in a development layout. Production packaging should isolate the install
  directory or disable dotenv explicitly.
- **Status:** **OPEN** (guidance)

No finding was repaired during P8.3, and no inherited finding was closed unless
this checkpoint actually validated its closure (none was).

---

## 14. Inherited limitations carried forward

Retained from P7, P8.1 and P8.2; none was closed by P8.3:

- PostgreSQL cancellation and worker-availability behaviour; Tier-2 PostgreSQL
  verification not executed (requires opt-in, DSNs and an owner-provisioned
  marker/ledger).
- Corrupt-record availability limitations: a corrupt journal fails closed and
  the affected data is unavailable until operator action.
- Liveness calibration remains **INCONCLUSIVE**, and the liveness configuration
  is not operationally wired; no camera or live inference was used.
- Cross-session performance variance; end-to-end latency remains
  **INCONCLUSIVE**; camera and p99 performance were not measured.
- Login rate limiting is process-local.
- Deployment-level CORS/TLS/reverse-proxy behaviour was not tested in P8.3; the
  P8.2 CORS probe was in-process only.
- Audit verification anchor-only coverage for offsite retention; no repair
  mode; no distributed or network-filesystem guarantees.
- Single-instance startup guard is Windows-specific for the exercised path;
  the POSIX path exists but was not executed.
- File locking is advisory/non-blocking; no cross-process exactly-once append
  guarantee and no duplicate-`event_id` deduplication in the attendance store.
- `tests/test_api_guard.py` real-Uvicorn behaviour was excluded in P8.2 and not
  re-run here.
- F-P82-03 (transitive `cv2` import) remains **OPEN**.

---

## 15. Explicit exclusions and NOT TESTED areas

| Area | Status | Reason |
|---|---|---|
| Full backend serving startup (uvicorn), health endpoint, protected 401, controlled server shutdown | **NOT TESTED** | no disposable PostgreSQL (F-P83-02) |
| Positive G2/G8 schema verification and migrations against a real database | **NOT TESTED** | same |
| BFF proxy and authenticated frontend flows | **NOT TESTED** | backend not serving |
| CORS/TLS/reverse proxy at a real deployment boundary | **NOT TESTED** | out of scope without infrastructure |
| Camera, face detection/embedding/recognition, liveness/spoofing | **NOT TESTED / EXCLUDED** | safety rules; no camera or models |
| Real employee, biometric, attendance or `data/` content | **NOT ACCESSED** | safety rules |
| Tier-2 PostgreSQL suites | **NOT TESTED** | opt-in, dedicated DSNs required |
| Backup under live writes, atomic snapshots, offsite/remote backup | **NOT TESTED** | no supported mechanism; copy used |
| POSIX file-locking and guard path | **NOT TESTED** | Windows host |
| Production readiness / production recovery readiness | **NOT CLAIMED** | synthetic local evidence only |

---

## 16. Artifact inventory and hashes

Root: `tmp/p8_3/`. Full machine-readable inventory (all files, SHA-256 and
size, with exclusions noted) is `tmp/p8_3/manifest.json`.

| Artifact | SHA-256 |
|---|---|
| `results/snapshot_files.txt` | `0e749295bac02d5419efac31c58b999641b8ef28cf301076e299a9512b82fb27` |
| `results/snapshot_sha256.txt` | `245849266e4105bdd9aa737fb172761575a034eb25454f4628a729b1d54f061c` |
| `results/snapshot_secret_scan.json` | generated with the scan |
| `results/dsn_hit_triage.json` | generated with the triage |
| `results/environment.json` | `7212c2c807b8a3634685e17aac372ef1b3f633fd5c1cfa50d350118551d1aae0` |
| `results/pip_freeze.txt` | `2c9dc4aee2495e7cae1a0f30de6df0bfffd459f84fe2cd1b35861902fd748998` |
| `results/config_probe.json` | `3606691c7b3f816696af5254cfdce20d80933457e7328709560f132eeb0f3a64` |
| `results/dotenv_probe.json` | `f23228aeee5709d07342876e2e2aa33f4c88bb4c2e588025183bafe82231a9ef` |
| `results/startup_validation.json` | `5038870fd77437c8dc5cdbe0440f64277e48cef42b6aaf8736649f65a448d84c` |
| `results/synthetic_validation.json` | `8fb90e407737e02dce8dd8898d03cbd295c9ccafb64a931b590d67092e964846` |
| `results/backup_inventory.json` | `a2079f5318b8128e5e11f0dc53265fb49289b06ba5f5dcb213fe1f4948cbf90c` |
| `results/recovery_validation.json` | `587f5febd81ff32abc0d668e74d4e7cc708ef0aa0b5863793170615db3282c1d` |
| `logs/pip_install.log` | `56b8c24d9da59b4d0d5ffbe4afeeceb8cec7d10957d412b4ee463f7895d83f44` |
| `logs/npm_ci.log` | `e8a02687843408f9cae657ff6906a7abb977032dd0906e0568f3598c0ddbd662` |
| `logs/startup.log` | `362be91caf5d5164cfe981e3256683f255127a7892e61159655154d7862bb1a4` |
| `logs/synthetic.log` | `16047517a3e0ec27aa41c5743a19ee39bcb8eda7f8fa1247b2ea396b59a4840e` |
| `logs/backup_recovery.log` | `c45e89bf983772a1db0b25a0b89504a24cb5139913bfe1dd822466156b11e2af` |
| `logs/frontend_dev.log` | `943e559d8e7e8cae96f57ff8bcd97d8ff23bae6f610204a1f48af44fb16ea564` |
| `logs/frontend_http.log` | `f3586a07c8d01cde7aa00d1f8f48b37caa6e06bd069cbec8839fa0caf9ea8ff6` |
| `logs/frontend_shutdown.log` | `628443834c2f3145d136e87375b899731b542f28d4c453937aa9cbd8c91a9a1c` |
| `logs/venv_create.log` | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` (empty; `venv` prints nothing) |

Excluded from the manifest walk: `environment/venv/` (installed interpreter
environment), `snapshot/frontend/node_modules/` and `snapshot/frontend/.next/`
(generated dependencies/build cache). Their creation is evidenced by the
install logs and `environment.json`; they contain no project secrets and were
not uploaded anywhere.

Directory layout: `snapshot/`, `environment/`, `startup/`, `synthetic/`,
`backup/`, `recovery/`, `logs/`, `results/`, `manifest.json`.

---

## 17. Final repository integrity verification

Verified after all validation activity:

| Check | Result |
|---|---|
| Branch | `main` (unchanged) |
| HEAD | `e7ffd1a7bb31cb41fb47b8950691e03991b61f47` (unchanged) |
| Upstream | `origin/main` same commit (unchanged) |
| Tracked modifications | only `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` (pre-existing, +40 lines, 0 deletions) |
| Application source/tests/config/dependencies/lockfiles/env files | unchanged (`git diff --name-only` lists only the ledger) |
| P8.1 report | unchanged (`d541d353…6485`) |
| P8.2 report | unchanged (`a5d197e4…4f28`) |
| P8.2 artifacts | `tmp/p8_2/` present, 25 entries, untouched |
| `data/` | not read, not modified |
| Real biometric data | not accessed or copied |
| External/production services | none contacted; no database connection made |
| Temporary processes | frontend dev server terminated; guard holder exited |
| Listeners | none on 8000 or 3100 |
| Background jobs | none remaining |
| P8.3 artifacts | all under `tmp/p8_3/`, accounted for |
| Git mutation | none (no commit, push, reset, clean or checkout) |

New untracked additions from this checkpoint: `docs/P8_3_CLEAN_DEPLOYMENT_AND_RECOVERY_REPORT.md`
and `tmp/p8_3/`. They are evidence and were not deleted.

---

## 18. Overall P8.3 disposition

**PASS WITH FINDINGS.**

The authorized scope was sufficiently validated: a clean snapshot was created
and proven free of local state and real data; isolated backend and frontend
environments were prepared without changing declarations; configuration fails
closed and redacts secrets; loopback binding and startup refusals behave as
documented; synthetic attendance and audit persistence preserves append-only,
sequence and SHA-256 chain invariants; backup and recovery into an empty
destination are byte-exact and verify; and invalid recovered state fails
closed. Frontend startup and shutdown were exercised on loopback.

It is not a clean PASS because:

1. **F-P83-01 (Medium)** — audit rotation cannot seal a fresh installation
   until an operator manually creates `<audit>/archive`, and the failure is
   reported only as `UNAVAILABLE`.
2. Full backend serving startup, the health endpoint, protected-endpoint
   authentication and serving-process shutdown were **NOT TESTED** for lack of
   a disposable PostgreSQL instance (**F-P83-02**).

No production readiness, production recovery readiness, real-camera readiness
or distributed reliability is claimed.

---

## Final status

- **P8.1 — ACCEPTED: PASS WITH FINDINGS**
- **P8.2 — ACCEPTED: PASS WITH FINDINGS**
- **P8.3 — PASS WITH FINDINGS** (executed 2026-12-02; F-P83-01 Medium OPEN,
  F-P83-02 Low OPEN, F-P83-03/05 Informational OPEN, F-P83-04 CLOSED)
- **P8.4 — NOT STARTED**
- **P8.5 — NOT STARTED**

Checkpoint boundary respected: no P8.4 or P8.5 work began, no finding was
repaired, no roadmap change was made, and nothing was committed or pushed.
