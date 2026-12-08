# P8.4.8 — Final Documentation Consistency and Release Readiness Audit

**Checkpoint:** P8.4.8 — Final documentation consistency and release readiness review
**Status:** **EXECUTION COMPLETE — PENDING OWNER ACCEPTANCE**
**Date:** 2026-12-07
**Branch:** `main`
**HEAD:** `4af1b01475018777fd9448f74bbfdddf59cbeaa6`
**Scope:** audit only. No application code, test, configuration, migration, database,
camera, biometric data or existing documentation file was modified. Nothing was staged,
committed, pushed, reset, cleaned, stashed or checked out. No service was started, no
database was contacted and no test suite was executed.

Evidence labels used in this report:

| Label | Meaning |
|---|---|
| `SOURCE-VERIFIED` | Read from the implementation in this repository during this audit. |
| `CROSS-CHECKED` | Two or more documents independently agree, and the claim was traced to source or accepted evidence. |
| `ACCEPTED EVIDENCE` | Quoted from a checkpoint report the owner has accepted. |
| `NOT VERIFIED` | Not executed, or not measurable within this checkpoint's read-only boundaries. |
| `OPEN FINDING` | A recorded, unresolved finding; not repaired, closed or downgraded here. |

This report is a documentation audit. It is **not** a software acceptance, not a
deployment validation and not a production-readiness claim.

---

## 1. Executive summary

The documentation set is substantially complete, internally coherent on the technical
subjects that matter most, and unusually explicit about its own limits. Every high-risk
technical claim this audit traced — the 15-route API inventory, the session-cookie
attributes, the four-role permission matrix, the 11-rule BFF allowlist with exactly six
`Origin`-forwarding rules, the audit-journal layout and the retained CSRF limitation —
matches the implementation. The CSRF limitation is stated correctly and repeatedly, and
no document claims the system is production-ready.

**The defects found are concentrated in project-status narration, not in technical
content.** Three status documents (`README.md`, `DEVELOPMENT_STATUS.md`, `CHANGELOG.md`)
still describe P8.4.3 as awaiting acceptance and P8.4.4–P8.4.8 as not started, while the
acceptance ledger records P8.4.1–P8.4.7 as accepted. The documentation index explicitly
declares phase-status prose "dated, not live" and names the ledger as authoritative, so
the contradiction is disclosed rather than hidden — but a reader who opens the root
README first will read stale status. The CHANGELOG additionally stops at P8.4.3 and does
not record the six documents produced by P8.4.4–P8.4.7.

Textual checks were clean: 154 relative Markdown links with **1** broken target, all
fenced code blocks balanced in all 62 Markdown files, no heading-level jumps, and a
secret scan that found no credential — only a synthetic placeholder DSN in a Phase 7
evidence report.

**Checkpoint disposition:** **PASS WITH FINDINGS** (8 new findings: 2 Medium, 4 Low,
2 Informational). No existing finding was closed, downgraded or reinterpreted.

---

## 2. Audit objective and scope

### 2.1 Objective

Determine whether the complete documentation set for the AI-Powered Visual Attendance
System is internally consistent, accurately reflects the implemented system and the
accepted evidence, provides sufficient navigation and operational guidance, and clearly
communicates the outstanding limitations — without repairing anything.

### 2.2 In scope

- All root-level documentation (`README.md`, `DEVELOPMENT_STATUS.md`, `CHANGELOG.md`,
  `CONTRIBUTING.md`, `PROJECT_PLAN.md`, `ARCHITECTURE.md`, `DB_DESIGN.md`),
  `.env.example` and `requirements.txt`.
- All documents under `docs/`, including Phase 4–8 design, implementation, validation and
  acceptance reports.
- `frontend/README.md` and the tracked Markdown under `reports/` and `tmp/`.
- Selective, read-only inspection of the implementation to test documentation claims.

### 2.3 Out of scope

- Runtime behaviour, service startup, database connectivity, migrations, cameras and
  biometric data.
- Test-suite execution of any kind.
- Repairing any finding, including the ones discovered here.
- Any Git operation.

### 2.4 Method

Three passes: (a) a full textual/structural sweep of every Markdown file; (b) a
cross-document claim-by-claim comparison for the eleven topics required by the
checkpoint; (c) a source trace for each high-risk technical claim, so that agreement
between two documents was never accepted as evidence on its own.

---

## 3. Baseline: branch, HEAD and working-tree state

| Item | Recorded value |
|---|---|
| Repository root | `C:/Users/olibe/Desktop/AI-Powered-Visual-Attendance-System` |
| Branch | `main` |
| HEAD | `4af1b01475018777fd9448f74bbfdddf59cbeaa6` |
| Ledger SHA-256 | `8f5f78fe84799ba4caec8146353cb658d8a4406c1747d64d2459e0286488ebc2` — **matches the value the checkpoint specified** |
| `docs/TROUBLESHOOTING.md` | `773b8d240fdb4827a27764b119ae5e98d37297eb604044417e787d9778881563` — **matches** |
| `CONTRIBUTING.md` | `5f22efddb775fdbc6f91d3414867c85499881e0c7e447ebd012b14e893404722` — **matches** |
| `docs/README.md` | `051bee3a1f1d8ed0df311cbb51138183dc441d4f5be433016cdc22cbb91aea27` — **matches** |

Working tree at audit start (unchanged from the state recorded after P8.4.7 acceptance):

```text
 M CHANGELOG.md
 M DEVELOPMENT_STATUS.md
 M README.md
 M docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md
 M frontend/README.md
?? CONTRIBUTING.md
?? docs/API_REFERENCE.md
?? docs/CONFIGURATION_AND_LIMITATIONS.md
?? docs/OPERATIONS_RUNBOOK.md
?? docs/P8_4_1_DOCUMENTATION_AUDIT_REPORT.md
?? docs/README.md
?? docs/TROUBLESHOOTING.md
```

Ignored content present and **not touched**: `.env`, `.venv/`, `frontend/node_modules/`,
`frontend/.next/`, `data/logs/`, `data/embeddings/`, `data/employees/`,
`data/face_samples/`, `.cloud-attachments/`, and the `frontend/*.log` build logs.

Ledger status block read at baseline confirms: **P8.4.1–P8.4.7 ACCEPTED — PASS WITH
FINDINGS**, **P8.4.8 NOT STARTED**, **P8.5 NOT STARTED**. Preflight therefore passed with
no discrepancy; the audit proceeded.

---

## 4. Documents inspected

62 Markdown files were read or structurally parsed (the full inventory listed by
`git ls-files '*.md'` plus the seven untracked documents).

| Document | Lines | Bytes | Class |
|---|---|---|---|
| `README.md` | 774 | 43,446 | Current entry point |
| `DEVELOPMENT_STATUS.md` | 5,908 | 358,576 | Current status |
| `CHANGELOG.md` | 2,135 | 260,582 | Current change record |
| `CONTRIBUTING.md` | 451 | 20,817 | Current contributor guidance |
| `ARCHITECTURE.md` | 1,566 | 101,285 | Current architecture |
| `DB_DESIGN.md` | 1,307 | 81,098 | Current database design |
| `PROJECT_PLAN.md` | 239 | 13,762 | Historical intent |
| `frontend/README.md` | 667 | 39,693 | Current frontend guidance |
| `docs/README.md` | 203 | 18,372 | Authoritative index |
| `docs/API_REFERENCE.md` | 789 | 43,596 | Authoritative API contract |
| `docs/CONFIGURATION_AND_LIMITATIONS.md` | 531 | 34,396 | Authoritative configuration |
| `docs/OPERATIONS_RUNBOOK.md` | 744 | 39,898 | Authoritative operations |
| `docs/TROUBLESHOOTING.md` | 1,084 | 57,815 | Current diagnosis guide |
| `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` | 565 | 34,894 | Authoritative acceptance |
| `docs/P8_4_1_DOCUMENTATION_AUDIT_REPORT.md` | 1,259 | 71,248 | Evidence (findings register) |
| `docs/P8_1_FULL_SYSTEM_INTEGRATION_VALIDATION_REPORT.md` | 591 | 37,656 | Evidence |
| `docs/P8_2_SECURITY_AND_RELIABILITY_ACCEPTANCE_REPORT.md` | 242 | 18,338 | Evidence |
| `docs/P8_3_CLEAN_DEPLOYMENT_AND_RECOVERY_REPORT.md` | 594 | 29,920 | Evidence |
| `docs/AUDIT_JOURNAL_DESIGN.md` | 1,631 | 104,451 | Current design of record |
| `docs/PHASE6_DOCKER_DEPLOYMENT.md` | 858 | 45,250 | Current deployment design |
| Phase 7 reports (24 files) | 8,000+ | 900,000+ | Evidence / historical |
| Phase 5 evidence (5 files), Phase 4 plans (2) | 1,700+ | 110,000+ | Evidence / historical |
| `reports/phase1_evaluation.md`, `tmp/cp6b-activation/*.md` (6) | 2,600+ | 180,000+ | Evidence / scratch |

Coverage of the required documentation set is therefore **complete**; nothing on the
checkpoint's inspection list was skipped.

---

## 5. Source files inspected (read-only)

| File | Claim tested |
|---|---|
| `src/api.py` | 15 registered route decorators; `DATABASE_OUTCOME_UNKNOWN` handling at lines 197, 706–722; error envelope |
| `src/api_login.py`, `src/api_logout.py`, `src/api_me.py`, `src/api_user.py` | Route registration and whether an `origin_guard` dependency is attached |
| `src/config.py`, `src/db.py`, `src/startup_schema.py` | Configuration validation, DSN handling, startup gate ordering |
| `src/authz.py` (referenced) | Four-role permission matrix |
| `src/audit_*.py` (referenced) | Journal layout, rotation, verification categories |
| `frontend/src/lib/server/proxy.ts` | `ROUTE_RULES` — 11 rules, 6 with `forwardsOrigin`, 9 with `forwardsSessionCookie`, 2 with `forwardsSetCookie`; body policy; 4,096-byte cap; identifier rule |
| `.env.example` | Documented variables versus configuration code |
| `requirements.txt` | Declared pins versus the header's narrative |
| `frontend/package.json` (engines) | Node `>=20.9.0` |

No file was written, and no file outside the read paths was opened. No real biometric or
employee data was read.

---

## 6. Project status consistency

### 6.1 What is correct

- The acceptance ledger is internally consistent and append-only: entries for Phase 5,
  Phase 6 (accepted 2026-11-27, line 70), P8.1 (line 132), P8.2 (line 142), P8.3
  (line 165), P8.4.1 (191), P8.4.2 (206), P8.4.3 (254), P8.4.4 (319), P8.4.5 (363),
  P8.4.6 (422) and P8.4.7 (473), each with the findings retained at acceptance.
  `git diff --numstat` reports 374 insertions and **0** deletions for the ledger, so no
  historical record was rewritten. `CROSS-CHECKED`
- `docs/README.md` states the precedence rule explicitly (lines 19–27): phase-status
  prose in `README.md` and `DEVELOPMENT_STATUS.md` is dated to the checkpoint that wrote
  it, and "the newest status block in the owner acceptance ledger is the authoritative
  statement of which checkpoints are accepted". `CROSS-CHECKED`
- Every acceptance date quoted in `README.md`, `DEVELOPMENT_STATUS.md` and `docs/README.md`
  for P8.1/P8.2/P8.3 (2026-12-02) and P8.4.1/P8.4.2 (2026-12-07) matches the ledger.
  `CROSS-CHECKED`

### 6.2 What contradicts

Three documents still report the pre-P8.4.4 state as current:

| File | Line | Statement |
|---|---|---|
| `README.md` | 27–29 | "P8.4.3 … is **EXECUTION COMPLETE — PENDING OWNER ACCEPTANCE**; P8.4.4–P8.4.8 are **NOT STARTED**" |
| `DEVELOPMENT_STATUS.md` | 20 | "P8.4.3 executed and **pending owner acceptance**; P8.4.4–P8.4.8 **NOT STARTED**" |
| `DEVELOPMENT_STATUS.md` | 38–39 | P8.4.3 "**EXECUTION COMPLETE — PENDING OWNER ACCEPTANCE** … not accepted"; P8.4.4–P8.4.8 "**NOT STARTED**" |
| `CHANGELOG.md` | 23 | "P8.4.3 EXECUTION COMPLETE — PENDING OWNER ACCEPTANCE; P8.4.4–P8.4.8 NOT STARTED; P8.5 NOT STARTED" |

The ledger records P8.4.3 at line 254 as **ACCEPTED — PASS WITH FINDINGS (2026-12-07)** and
P8.4.4–P8.4.7 as accepted as well. This is finding **F-P848-01**.

Because the index discloses the convention, the audit classifies this as a **Medium**
status-narration defect rather than a misrepresentation: no technical claim is wrong, and
the stated precedence rule resolves the conflict for a reader who reads the index. It
still means the entry-point document tells a first-time reader that nearly all of Phase 8
documentation does not exist.

### 6.3 Historical entries

Superseded status blocks inside the ledger (the P8.4.5 and P8.4.6 closing blocks) are
marked superseded and were **not** rewritten. Historical phase prose in `README.md`
(Phase 1 record, Phase 6/7 narrative) remains accurate for the moments it describes and
was left alone. No historical record was reinterpreted by this audit.

---

## 7. Architecture and API consistency

### 7.1 Route inventory — consistent and source-verified

| Check | Result |
|---|---|
| Registered route decorators in `src/` | **15** (`src/api.py` ×8, `src/api_login.py` ×1, `src/api_logout.py` ×1, `src/api_me.py` ×1, `src/api_user.py` ×4) |
| `README.md` "15 routes" + 15-row route inventory | matches, grouping 1 health + 3 auth + 5 employee + 2 attendance + 4 users |
| `docs/API_REFERENCE.md` `APPROVED_ROUTES` = 15 pairs, §5.1–§5.5 | matches |
| `docs/OPERATIONS_RUNBOOK.md` §2 "serves 15 routes" | matches |
| `docs/CONFIGURATION_AND_LIMITATIONS.md` §5 "eleven method/path rules" for the BFF | matches — 11 rules in `ROUTE_RULES` |
| `frontend/README.md` "11 rules" table | matches, and the table's per-rule forwarding columns match the flags |
| `Origin`-forwarding rules | source has exactly **6** `forwardsOrigin: true`; all five documents say six |
| Session-cookie forwarding | source forwards on 9 rules (8 business + `/me` + logout is 10 including logout — see note) |

One wording imprecision worth recording (not a finding): `frontend/README.md` says the
cookie is forwarded "only on the ten rules that can carry an ambient credential: the
eight business routes plus `/api/v1/auth/me` and `/api/v1/auth/logout`". Eight business
routes include health, which explicitly does **not** forward the cookie, so the accurate
statement is nine rules (7 non-health business routes + `/me` + logout). The source is
unambiguous; the sentence is loose. `SOURCE-VERIFIED`

### 7.2 Architecture descriptions — consistent

- Backend/FastAPI, PostgreSQL-for-metadata-only, JSONL attendance journal as the sole
  authoritative attendance record: identical in `README.md`, `ARCHITECTURE.md`,
  `docs/OPERATIONS_RUNBOOK.md` §2 and `docs/CONFIGURATION_AND_LIMITATIONS.md` §3–§4.
  `CROSS-CHECKED`
- Next.js BFF with `/api/v1/backend/...` and `/api/v1/auth/[action]`, no `NEXT_PUBLIC_`
  backend origin, cookie never visible to JavaScript: identical in `frontend/README.md`,
  `docs/CONFIGURATION_AND_LIMITATIONS.md` §5, `docs/OPERATIONS_RUNBOOK.md` §2 and
  `CONTRIBUTING.md` §6. `CROSS-CHECKED`
- Audit journal/manifest/archive and the Windows byte-range instance guard: consistent in
  `docs/AUDIT_JOURNAL_DESIGN.md`, `docs/OPERATIONS_RUNBOOK.md` §7 and
  `docs/CONFIGURATION_AND_LIMITATIONS.md` §3; POSIX locking is marked `NOT VERIFIED`
  everywhere it appears. `CROSS-CHECKED`
- No statement was found that implies a capability beyond the accepted implementation —
  in particular no document claims biometric recognition, liveness, attendance lifecycle
  or deployment CORS/TLS were validated.

### 7.3 Authorization

The four-role matrix in `README.md` ("Roles and permissions") is character-for-character
equivalent to `docs/API_REFERENCE.md` §4.3, `frontend/README.md` ("Role-aware
navigation") and `src/authz.py` as quoted by the P8.2 evidence. `audit:read` is
consistently described as granted but consumed by no route. Non-Admin runtime RBAC is
`NOT VERIFIED` in all four places, matching Phase 6 F6.

### 7.4 CSRF limitation

The limitation is stated in five independent places, all correctly scoped to the **three
state-changing** user-administration routes with `GET /users` excluded:
`README.md` ("Trusted origin (CSRF)"), `docs/API_REFERENCE.md` §4.6 and §8.3,
`docs/CONFIGURATION_AND_LIMITATIONS.md` §6.2, `CONTRIBUTING.md` §12 and
`docs/TROUBLESHOOTING.md` §8.4. None says the routes are protected; all say `SameSite=Lax`
is not comprehensive and that the BFF allowlist does not prevent a direct backend call.
**No downgrade or overstatement was found.** Source confirms the three routes carry no
`origin_guard` dependency. `SOURCE-VERIFIED`

---

## 8. Configuration consistency

| Claim | Source of claim | Traced to | Result |
|---|---|---|---|
| `APP_ENV` ∈ {development, testing, staging, production}, invalid raises `ConfigError` | CONFIG §2.1, RUNBOOK §4.1, CONTRIBUTING §5 | `src/config.py` | consistent |
| `API_HOST` loopback-only without `ATTENDANCE_ALLOW_NON_LOOPBACK_BIND` | CONFIG §3, RUNBOOK §4.1, README | `src/config.py` | consistent |
| Both DSNs required to serve; identical DSNs refused | CONFIG §4, RUNBOOK §4.3, README (G2) | `src/startup_schema.py` | consistent |
| `LOG_LEVEL` silently falls back to `INFO` | CONFIG §1.5 | `src/logging_setup.py` | documented exception, consistent |
| `BACKEND_BASE_URL` server-only absolute origin, `503` when invalid | CONFIG §5, frontend README, CONTRIBUTING §6 | `frontend/src/lib/server/proxy.ts` | consistent |
| `DASHBOARD_DATA_MODE=fixtures` requires `NODE_ENV=development` | CONFIG §5, frontend README, CONTRIBUTING §6 | `frontend/src/lib/data-source.ts` | consistent |
| `ATTENDANCE_TRUSTED_ORIGINS` empty ⇒ fail closed | CONFIG §6.1, RUNBOOK §4.3, `.env.example` comment | `src/config.py` | consistent |

**Divergences from `.env.example` (corroborates open DOC-08, not a new finding):**

- `ATTENDANCE_TIER2_CLEANUP_DATABASE_URL` is documented in
  `docs/CONFIGURATION_AND_LIMITATIONS.md` §2.2 and §11.3 but appears nowhere in
  `.env.example`.
- `ATTENDANCE_NEGATIVE_SCHEMA_DSN` (CONFIG §2.2, developer tool only) likewise does not
  appear in `.env.example`.
- `ATTENDANCE_TRUSTED_ORIGINS` exists only as a commented example, so a Compose operator
  who follows the template literally gets a fail-closed instance whose cause is documented
  only in dedicated docs.
- `requirements.txt` still introduces `mediapipe`, `insightface` and `onnxruntime` in its
  header narrative, none of which it pins; the actual detection/embedding path uses
  `opencv-python`. This is the still-open DOC-06 and was confirmed, not repaired.

All four are accurate documentation of behaviour; the defect is template completeness,
which is exactly what DOC-08 records.

---

## 9. Operational and security consistency

### 9.1 Operations

| Topic | RUNBOOK | TROUBLESHOOTING | Result |
|---|---|---|---|
| Start order (migrations → schema gate → bind) | §5.2 | §5.1, §5.8 | consistent; both mark serving startup `NOT VERIFIED` |
| `run_api.py` exit codes 0/2/3/4 | §5.2 | §5.1 | consistent |
| Migration exit codes 0–6 | §6.4 | §6.6 | consistent, including exit 6 = unconfirmed |
| Forward-only migrations, no rollback | §6.5 | §12.2 | consistent; both point to backup restore |
| Audit rotation is operator-only, app stopped | §7.3 | §11.7 | consistent |
| **F-P83-01 archive prerequisite** | §7.4 + checklist §13.1 | §11.6 (4-step sequence, POSIX + PowerShell) | consistent; both retain F-P83-01 **OPEN** |
| Crash states and the two supported recovery commands | §7.5 | §11.5 | consistent |
| Backup is a stopped-application byte copy; **no backup tool ships** | §8 | §12.1 | consistent; database dump marked `NOT VERIFIED` |
| `AUDIT_UNAVAILABLE` vs `AUDIT_RESULT_UNCERTAIN` vs `DATABASE_OUTCOME_UNKNOWN` | §7.7, §10 | §11.1–§11.3 | consistent; `.0`→ source at `src/api.py` 197/706–722 |

Both documents are explicit that full backend serving startup (F-P83-02), database
migration application and production backup/restore were never executed. **No document
implies these are resolved.** `CROSS-CHECKED`

### 9.2 Security and privacy

Consistent across `README.md`, `docs/API_REFERENCE.md` §3/§8, `docs/CONFIGURATION_AND_LIMITATIONS.md`
§6, `CONTRIBUTING.md` §7/§12, `docs/OPERATIONS_RUNBOOK.md` §11 and `docs/TROUBLESHOOTING.md` §7–§8:

- session cookie `va_session`, `HttpOnly`, `SameSite=Lax`, `Path=/api/v1`, `Max-Age`
  43,200, no `Domain`, `Secure` only in staging/production;
- 8 h idle / 12 h absolute, non-extendable;
- 5 failures / 15 minutes, **process-local**;
- sanitized diagnostics, no DSN/credential/record content in logs or responses;
- biometric directories git-ignored and never attached to reports;
- no CORS middleware; deployment CORS/TLS/reverse-proxy `NOT VERIFIED`.

One inconsistency of emphasis, not substance: `frontend/README.md` correctly states the
client-side guard "is not the security boundary", and `docs/API_REFERENCE.md` §4.6
likewise separates authorization from CSRF. No document anywhere describes the dashboard
guard as an authorization control.

---

## 10. Testing evidence consistency

Every quoted count was traced to the accepted report it cites.

| Claim | Quoted in | Accepted source | Result |
|---|---|---|---|
| P8.1: 948 backend executions (945 passed, 3 skipped) | README, DEVELOPMENT_STATUS §Phase 8 table, docs/README §C | P8.1 report lines 24, 201 | match |
| P8.1: 641 frontend tests across 42 files, 5 harness runs | same | P8.1 lines 27–28, 198 | match |
| P8.2: 2,574 executions, 2,569 passed, 5 skipped, 0 failed/errored | README, DEVELOPMENT_STATUS, docs/README, frontend README | P8.2 lines 18, 74, 76 | match |
| P8.2: 111 frontend tests in four files | same | P8.2 lines 19, 98 | match |
| P8.3: 70 assertions (17 + 25 + 16 + 11 + 1) | docs/README, DEVELOPMENT_STATUS | P8.3 line 32 | match |
| F-P82-02: `vitest list` 76 vs execution 111 | CONFIG §9.1, P8.2 | P8.2 line 100 | match, correctly retained |

All documents frame these as **checkpoint evidence, not current suite totals**
(`docs/README.md` §C preamble, `CONTRIBUTING.md` §8, `frontend/README.md` "Test evidence").
No inconclusive result is presented as a pass: liveness calibration is `INCONCLUSIVE`,
latency/p99 `INCONCLUSIVE`/`NOT MEASURED`, deployment CORS/TLS `NOT VERIFIED`, non-Admin
RBAC `NOT VERIFIED`, attendance lifecycle and biometric recognition `NOT VERIFIED`, and
P8.3's serving startup `NOT TESTED`. `CROSS-CHECKED`

---

## 11. Contributor guidance review

`CONTRIBUTING.md` was checked against `README.md` §Setup and `frontend/README.md`:

- Three shell variants are present and distinct — Bash, PowerShell, cmd — each with a
  working virtual-environment activation path (`source`, `Activate.ps1`,
  `activate.bat`). Windows execution-policy and Microsoft-Store-`python` notes are given
  with `py -3` fallbacks. `CROSS-CHECKED`
- Python 3.14 and Node `>=20.9.0` agree with `requirements.txt`, `frontend/package.json`
  `engines` and the runbook §3.1 table. `CROSS-CHECKED`
- Test, lint, typecheck and build commands match the scripts declared in
  `frontend/package.json` (`test`, `test:watch`, `lint`, `typecheck`, `build`, `dev`,
  `start`). `CROSS-CHECKED`
- Backend commands correctly require the repository root, explaining the `load_dotenv`
  upward search and import-time `SETTINGS`.
- The prohibited-actions list, owner-controlled Git workflow and "never self-accept a
  checkpoint" rule match `README.md` §Git policy and the ledger's own rules.

The one contributor-facing gap is reachability, not content: the root README does not
link `CONTRIBUTING.md` or `docs/TROUBLESHOOTING.md` (F-P848-03).

---

## 12. Internal link and Markdown structure results

| Check | Scope | Result |
|---|---|---|
| Relative `.md` link resolution | 62 files, **154** distinct relative targets | **153 resolve — 1 broken** |
| Broken target | `docs/P8_4_1_DOCUMENTATION_AUDIT_REPORT.md:635` → `DEVELOPMENT_STATUS.md` | resolves to `docs/DEVELOPMENT_STATUS.md`, which does not exist; should be `../DEVELOPMENT_STATUS.md` → **F-P848-04** |
| Link targets outside the repository | all 154 | none |
| Fenced code-block balance | 62 files | all even — no unbalanced fence |
| Heading-level jumps | 62 files | none |
| Index coverage | `docs/*.md` (54 files at audit time; 55 once this report exists) | every file is referenced by `docs/README.md` |
| Index coverage, root documents | 7 root `.md` (6 tracked + `CONTRIBUTING.md`) | **`CHANGELOG.md` is not referenced** → **F-P848-06** |
| Root README navigation | `## Documentation` | links 5 of the 7 current guidance documents; missing `docs/TROUBLESHOOTING.md` and `CONTRIBUTING.md` → **F-P848-03** |
| Duplicate/contradictory section titles | 62 files | none found |
| Stale dates | status lines only | `2026-12-07` used consistently; no 2025 or earlier stray date in current guidance |
| Terminology | "BFF", "trusted-Origin guard", "attendance journal", "audit journal", "lifeness" | consistent spelling and casing throughout |

**Markdown rendering and visual layout are NOT VERIFIED.** No renderer was executed; the
checks above are textual. Passing them does not establish that any document displays
correctly, that tables are legible, or that anchors resolve in a rendered viewer.

---

## 13. Secret scan result

Patterns scanned across all 62 Markdown files: connection strings containing embedded
credentials, PEM private keys, AWS-style access keys, `sk-` API keys, and GitHub tokens.

**Result: no credential found in any document.**

- The only match is `docs/PHASE7_4_15_OPEN_FINDINGS_DISPOSITION_REPORT.md:285`, which
  contains the literal test fixture `postgresql://u:p@localhost:5432/attendance` — a
  synthetic placeholder used to demonstrate a refusal, not a real DSN.
- `.env.example` contains only `CHANGE_ME` placeholders, as intended.
- Every DSN in the current guidance documents uses `<user>`/`<password>` style
  placeholders. No session token, password hash, employee identifier, biometric datum or
  production value appears in any document reviewed.
- `.env` itself is git-ignored and was **not** read.

---

## 14. New findings

Severity scale as used in `docs/P8_4_1_DOCUMENTATION_AUDIT_REPORT.md`:
Critical / High / Medium / Low / Informational.

### F-P848-01 — **Medium** — Status prose in three documents contradicts the accepted ledger

- **Location:** `README.md` lines 25–29; `DEVELOPMENT_STATUS.md` lines 20 and 36–40;
  `CHANGELOG.md` lines 21–23.
- **Conflicting statements:** P8.4.3 is described as "EXECUTION COMPLETE — PENDING OWNER
  ACCEPTANCE" and P8.4.4–P8.4.8 as "NOT STARTED".
- **Evidence:** `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` line 254 records P8.4.3 as
  ACCEPTED (2026-12-07), lines 319/363/422/473 record P8.4.4–P8.4.7 as accepted, and the
  closing status block records P8.4.1–P8.4.7 accepted with only P8.4.8 and P8.5 not
  started. Ledger SHA-256 `8f5f78fe…` verified at preflight.
- **Why it matters:** the root README is the entry point. A reviewer or a packaging step
  reading it concludes that six of the nine Phase 8 documents do not exist, and that an
  accepted checkpoint is still awaiting a decision.
- **Mitigation already in place:** `docs/README.md` lines 19–27 declare status prose
  "dated, not live" and make the ledger authoritative, so the conflict is disclosed.
- **Recommended correction:** one owner-authorized status re-baseline of the three files
  after P8.4.8 acceptance — update the Phase 8 paragraph, the Phase 8 status table rows
  and the CHANGELOG notes; do not rewrite historically dated entries.
- **Status:** newly discovered as a state (the underlying prose convention is deliberate).

### F-P848-02 — **Medium** — CHANGELOG does not record the P8.4.4–P8.4.7 deliverables

- **Location:** `CHANGELOG.md` lines 7–23 (newest `[Unreleased]` entry).
- **Conflicting statement:** the file's header states it contains "**actual implemented
  changes only**" and "All notable changes", yet the newest entry lists only
  `docs/P8_4_1_DOCUMENTATION_AUDIT_REPORT.md`, the P8.4.2 corrections and the P8.4.3
  re-baseline.
- **Evidence:** `docs/OPERATIONS_RUNBOOK.md` (744 lines), `docs/CONFIGURATION_AND_LIMITATIONS.md`
  (531), `docs/API_REFERENCE.md` (789), `docs/TROUBLESHOOTING.md` (1,084), `CONTRIBUTING.md`
  (451) and `docs/README.md` (203) all exist in the working tree and are recorded as
  accepted in the ledger, but none is listed in the changelog.
- **Why it matters:** the changelog is the ordinary artefact a release note is generated
  from; a missing entry means six shippable documents are invisible to release packaging.
- **Recommended correction:** add the P8.4.4–P8.4.7 entries (one line each: path, scope,
  "documentation only") in the same authorized pass as F-P848-01.
- **Status:** newly discovered.

### F-P848-03 — **Low** — Root README's documentation navigation omits two current guidance documents

- **Location:** `README.md`, `## Documentation` section (immediately before `## Git policy`).
- **Conflicting statement:** the section presents itself as the project's documentation
  pointers but lists only `docs/README.md`, `docs/API_REFERENCE.md`,
  `docs/OPERATIONS_RUNBOOK.md`, `docs/CONFIGURATION_AND_LIMITATIONS.md` and the ledger.
- **Evidence:** `grep -nE 'CONTRIBUTING|TROUBLESHOOTING' README.md` returns **no match**,
  while `docs/TROUBLESHOOTING.md` and `CONTRIBUTING.md` are both labelled **Current** in
  `docs/README.md` lines 34 and 41.
- **Why it matters:** the two P8.4.7 deliverables — the troubleshooting guide and the
  contributor guide — are unreachable from the document most readers open first.
- **Recommended correction:** add the two links to the `## Documentation` list.
- **Status:** newly discovered.

### F-P848-04 — **Low** — Broken relative link in an accepted evidence document

- **Location:** `docs/P8_4_1_DOCUMENTATION_AUDIT_REPORT.md:635` — the link target is
  written as `DEVELOPMENT_STATUS.md` (as a relative path, not as `../DEVELOPMENT_STATUS.md`).
  The string is quoted here in code form deliberately: it is evidence of a broken target,
  not a pointer this report follows.
- **Evidence:** from `docs/`, the target resolves to `docs/DEVELOPMENT_STATUS.md`, which
  does not exist; the file is at the repository root. This is the single unresolved target
  of 154 checked. All other cross-document links in that report and in the ten documents
  created during P8.4 resolve.
- **Why it matters:** an accepted evidence document contains a dead pointer to the status
  record it cites.
- **Recommended correction:** change to `../DEVELOPMENT_STATUS.md` in a separately
  authorized documentation pass; do not edit the report as part of this audit.
- **Status:** newly discovered.

### F-P848-05 — **Low** — Runbook retains a forward reference to a document that now exists

- **Location:** `docs/OPERATIONS_RUNBOOK.md:168` — "The comprehensive configuration
  reference is planned separately (P8.4.5)"; and `## 14. Related documentation`
  (line 735 onwards).
- **Conflicting statement:** the reference is written as future work, but
  `docs/CONFIGURATION_AND_LIMITATIONS.md` exists and is authoritative; §14 does not link it
  or `docs/TROUBLESHOOTING.md`.
- **Why it matters:** an operator following the runbook is not routed to the authoritative
  configuration reference or the diagnosis guide from the operational document itself.
- **Recommended correction:** replace the forward reference with a link, and add both
  documents to §14.
- **Status:** newly discovered (created by the P8.4.5/P8.4.7 sequencing, not by an error in
  the runbook's content).

### F-P848-06 — **Low** — Documentation index omits `CHANGELOG.md`

- **Location:** `docs/README.md` — the "starting point for every document" claim at lines
  3–5, and §A–§F.
- **Evidence:** every one of the 54 files under `docs/` at audit time is referenced by the
  index, and all other root documents (`README.md`, `CONTRIBUTING.md`, `ARCHITECTURE.md`, `DB_DESIGN.md`,
  `DEVELOPMENT_STATUS.md`, `PROJECT_PLAN.md`, `frontend/README.md`, `.env.example`,
  `requirements.txt`) are indexed. `CHANGELOG.md` is the only one that is not.
- **Why it matters:** a documented "every document" index that misses one root document
  weakens the navigation guarantee it makes.
- **Recommended correction:** add a row in §A or §E for `CHANGELOG.md` labelled **Current**
  (change record).
- **Status:** newly discovered.

### F-P848-07 — **Informational** — Phase table endpoint count is unlabeled legacy scope

- **Location:** `DEVELOPMENT_STATUS.md` line 18 — Phase 3 row: "Complete — eight endpoints
  (Step 40)".
- **Conflicting statement:** `README.md` and `docs/API_REFERENCE.md` document **15** routes.
- **Evidence:** the eight is correct for Phase 3's scope; Phase 5 added three
  authentication and four user-administration routes. The table row does not say so.
- **Why it matters:** a reader comparing counts sees 8 versus 15 without an explanation.
  It understates rather than overstates the surface, so the security consequence is nil.
- **Recommended correction:** append "(Phase 5 added 7 more; 15 total)" when the status
  re-baseline of F-P848-01 is authorized.
- **Status:** previously implicit in DOC-02/DOC-03 territory; recorded separately here
  because the counts now coexist in one document.

### F-P848-08 — **Informational** — Two documents labelled "Current" have content lagging their labels

- **Location:** `docs/README.md` line 35 (`ARCHITECTURE.md` — **Current**) and line 36
  (`DB_DESIGN.md` — **Current**).
- **Evidence:** `ARCHITECTURE.md`'s decision log ends at **D34** (Phase 5, P5.6) with no
  Phase 6/7/8 decision; `DB_DESIGN.md`'s title still reads "Phase 3 employee-metadata
  database design (Step 1.5a)" although §12 documents `app_user`/`user_session` from V002.
- **Why it matters:** this is the same underlying gap as the still-open **DOC-12** and
  **DOC-17**; recording it here keeps the index labels honest rather than implying the
  content was refreshed.
- **Recommended correction:** none in this checkpoint. The finding follows DOC-12/DOC-17 to
  a separately authorized disposition.
- **Status:** known (DOC-12, DOC-17) — recorded as continuing evidence, **not** as a new
  defect and **not** as any finding's closure.

---

## 15. Previously known findings — reconciliation

No finding below was closed, downgraded, merged, reworded or reinterpreted by this audit.

| Finding | Recorded severity / status | What this audit observed | Effect |
|---|---|---|---|
| **DOC-01** | Critical — OPEN | `README.md` now states the API is authenticated and documents the cookie; the original defect (README claiming no authentication) is **not present** in the current text | remains **OPEN** (closure requires an owner decision, not an audit observation) |
| **DOC-02** | High — OPEN | Status documents do reach Phase 8, but stop at P8.4.3 (F-P848-01) | remains **OPEN**; partially addressed, still inaccurate |
| **DOC-03** | High — OPEN | 15-route inventory present in `README.md`, `docs/API_REFERENCE.md`, runbook §2; the 8-route statement survives only as the Phase 3 table row (F-P848-07) | remains **OPEN** |
| **DOC-04** | High — OPEN | `frontend/README.md` describes the Phase 5-authenticated dashboard, not the pre-Phase-5 state | remains **OPEN** |
| **DOC-05** | Medium — OPEN | `frontend/README.md` quotes one coherent checkpoint-scoped set (2,574 / 111) with explicit "not a current total" framing | remains **OPEN** |
| **DOC-06** | Medium — OPEN | `requirements.txt` still narrates `mediapipe`, `insightface`, `onnxruntime`, none pinned | remains **OPEN** — confirmed present |
| **DOC-07** | Medium — OPEN | Root README still documents backend setup only; dashboard setup is reached through `docs/README.md` and `frontend/README.md`, not from the root | remains **OPEN** |
| **DOC-08** | Medium — OPEN | `docs/CONFIGURATION_AND_LIMITATIONS.md` is now authoritative, but `.env.example` still omits `ATTENDANCE_TIER2_CLEANUP_DATABASE_URL` and `ATTENDANCE_NEGATIVE_SCHEMA_DSN` and keeps `ATTENDANCE_TRUSTED_ORIGINS` commented | remains **OPEN** |
| **DOC-09** | Medium — OPEN | Audit operations fully documented in runbook §7 and troubleshooting §11, including F-P83-01 | remains **OPEN** |
| **DOC-10** | Medium — OPEN | Backup/restore documented in runbook §8–§9, including the absence of database tooling | remains **OPEN** |
| **DOC-11** | Medium — OPEN | `V002` application documented in `DB_DESIGN.md` §12 and runbook §6.4 | remains **OPEN** |
| **DOC-12** | Medium — OPEN | `ARCHITECTURE.md` decision log still ends at D34 | remains **OPEN** — confirmed (F-P848-08) |
| **DOC-13** | Medium — OPEN | `CONTRIBUTING.md` now exists; **no `LICENSE`** and **no `SECURITY.md`** | remains **OPEN** — partially addressed |
| **DOC-14** | Low — OPEN | `README.md` quotes P8.2 checkpoint evidence correctly and labels it checkpoint-scoped | remains **OPEN** |
| **DOC-15** | Low — OPEN | `docs/README.md` §C links every P8.1–P8.4.1 evidence report | remains **OPEN** |
| **DOC-16** | Low — OPEN | `docs/README.md` exists with an A–F classification and labels; `CHANGELOG.md` unindexed (F-P848-06) | remains **OPEN** |
| **DOC-17** | Low — OPEN | `DB_DESIGN.md` title still scopes it to Phase 3 Step 1.5a | remains **OPEN** — confirmed (F-P848-08) |
| **DOC-18** | Informational — OPEN | ignored `frontend/p6_*.log` build logs and other ignored artefacts still sit in the working tree | remains **OPEN** |
| **F-P83-01** | Medium — OPEN | Documented in runbook §7.4/§10/§13.1, troubleshooting §11.6, CONFIG §8/§9.1; `mkdir archive/` required; behaviour unchanged in source | remains **OPEN** (Medium) |
| **F-P83-02** | Low — OPEN | Serving startup marked `NOT VERIFIED` in runbook §1.4/§5.2/§5.4, CONFIG §3, docs/README §F, P8.3 report | remains **OPEN** (Low) |
| **F-P82-03** | Informational — OPEN | Transitive OpenCV import documented in troubleshooting §4.2 and CONFIG §9.1 | remains **OPEN** (Informational) |
| **F-P82-01** | Low — corrected, closed | Not contradicted by any document | unchanged |
| **F-P82-02** | Low — retained | `vitest list` 76 vs 111 recorded in P8.2 and CONFIG §9.1 | unchanged |
| **Phase 6 F1–F7** | retained | All seven appear in CONFIG §9.1 and runbook §12 with the original wording | unchanged |
| Liveness / latency / deployment CORS-TLS / recovery limitations | retained | `INCONCLUSIVE` / `NOT VERIFIED` everywhere they are mentioned | unchanged |

**Note on apparent progress:** several DOC findings now have documentation that addresses
their subject. That is an observation about text, not proof that a documentation defect is
resolved, and a documentation correction can never prove an underlying software or
operational issue is fixed. Every disposition above therefore stays exactly as recorded;
closing any of them requires a separate owner-authorized disposition review.

---

## 16. Release-readiness assessment

Kept deliberately separate: **documentation readiness is not software readiness, and
neither is deployment readiness.**

| # | Dimension | Assessment | Basis |
|---|---|---|---|
| 1 | Documentation completeness | **PASS WITH FINDINGS** | Every required subject has a document: API contract, configuration, operations, troubleshooting, contribution, architecture, database. Gaps: no `LICENSE`, no `SECURITY.md` (DOC-13). |
| 2 | Documentation consistency | **PASS WITH FINDINGS** | Technical content agrees with source on every high-risk claim; 154-link sweep found 1 broken link; the status contradiction (F-P848-01) and changelog gap (F-P848-02) are documentation-narration defects. |
| 3 | Operational guidance completeness | **PASS WITH FINDINGS** | Start/stop, migrations, audit rotation, backup, restore, failure response, checklists all present and cross-consistent. F-P83-01 and F-P83-02 are documented as open, and no database backup/restore tooling is claimed. |
| 4 | Security limitation transparency | **PASS** | The CSRF limitation appears in five documents, correctly scoped, never downgraded. Non-Admin RBAC, deployment CORS/TLS, biometrics and liveness are marked unverified wherever they appear. |
| 5 | Contributor onboarding | **PASS WITH FINDINGS** | `CONTRIBUTING.md` covers Bash/PowerShell/cmd, versions, setup, tests, evidence expectations and the owner-controlled Git workflow; the root README does not route readers to it (F-P848-03). |
| 6 | Release packaging readiness | **FAIL** | Two open findings block it as documentation: **DOC-13** (no `LICENSE`, no `SECURITY.md`) and **DOC-18** (ignored build logs in the working tree). Add F-P848-02: the changelog omits six current documents, so generated release notes would be incomplete. This is a documentation-packaging failure only — it says nothing about software or deployment readiness. |
| 7 | **Overall documentation release readiness** | **PASS WITH FINDINGS** | The set is accurate, honest about its limits and navigable, but not yet packageable as a release until dimensions 2 and 6 are corrected. |

### Software and deployment readiness — explicitly not claimed

- **Software readiness: NOT VERIFIED.** Attendance check-in/checkout lifecycle untested,
  biometric recognition unverified, non-Admin runtime RBAC untested, liveness uncalibrated
  and disabled by default, full serving startup never completed (F-P83-02).
- **Deployment readiness: NOT VERIFIED.** No production deployment has been performed;
  deployment CORS, TLS and reverse-proxy behaviour are unvalidated; Phase 6 acceptance
  covers deployment scope only.
- **Production readiness: not established by any checkpoint in this repository's history.**
  Comprehensive documentation does not change that, and this report makes no such claim.

---

## 17. Limitations of this audit

1. **No rendering was performed.** Markdown rendering, table legibility, anchor behaviour
   and visual layout are `NOT VERIFIED`. All structural conclusions are textual.
2. **No runtime verification.** No server was started, no database contacted, no test
   executed. Every statement about behaviour rests on source reading and on accepted
   checkpoint evidence, not on a new observation.
3. **Source inspection was selective.** `src/config.py`, `src/api.py`, the route modules,
   `src/authz.py`, `src/db.py`, `src/startup_schema.py`, `frontend/src/lib/server/proxy.ts`,
   `.env.example` and `requirements.txt` were traced directly. Other modules were accepted
   through the documentation that cites them; the permission matrix, audit internals and
   CV pipeline were cross-checked against their accepted reports rather than re-derived.
4. **Test counts were not re-measured.** All figures are quoted from accepted reports. None
   was produced or confirmed by execution during this checkpoint.
5. **Two large evidence sets were sampled, not exhaustively read.** The 24 Phase 7 reports
   and the six `tmp/cp6b-activation` scratch reports were parsed structurally (headings,
   links, fences, status lines, quoted counts) rather than read line by line. They are
   historical/evidence material and were not audited for content accuracy beyond
   consistency with the ledger.
6. **`.env` was not read**, by design; secret-scan conclusions cover only documentation and
   `.env.example`.
7. **Link checking covers `.md` targets only.** Image paths, anchors within a page and
   non-Markdown relative targets were not resolved.
8. **No finding was tested for repair.** Observations that a documented defect no longer
   appears in text are recorded as observations only (see §15).

---

## 18. Recommended follow-up actions

Ordered, all requiring explicit owner authorization. None is performed here.

1. **Record P8.4.8 acceptance** in `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` once the owner
   decides, appending a new entry and a superseding status block. *(Never self-accepted.)*
2. **Status re-baseline pass** (addresses F-P848-01, F-P848-02, F-P848-07): update the
   Phase 8 paragraph and status table in `README.md` and `DEVELOPMENT_STATUS.md`, add the
   P8.4.4–P8.4.7 document entries to `CHANGELOG.md`, and record the 8 → 15 endpoint change
   in the Phase 3 row. Preserve all dated historical statements.
3. **Navigation pass** (F-P848-03, F-P848-05, F-P848-06): add `CONTRIBUTING.md` and
   `docs/TROUBLESHOOTING.md` to the root README's `## Documentation` section; replace the
   runbook's forward reference and extend §14; add `CHANGELOG.md` to `docs/README.md`.
4. **Link repair** (F-P848-04): correct the single relative link in the P8.4.1 evidence
   report, or record an explicit decision to leave historical evidence untouched.
5. **Index the new report:** add `docs/P8_4_8_FINAL_DOCUMENTATION_CONSISTENCY_AUDIT_REPORT.md`
   to `docs/README.md` §C once accepted.
6. **Release packaging prerequisites** — separately authorized: add a `LICENSE`, add a
   `SECURITY.md` disclosure path (DOC-13), and remove the ignored `p6_*.log` artefacts from
   the working tree before any archive is produced (DOC-18).
7. **Disposition review for DOC findings:** an owner-authorized pass may decide whether any
   of DOC-01–DOC-18 is now closed. This audit deliberately does not.
8. **Close the evidence gap behind F-P83-02:** provisioning a disposable PostgreSQL
   environment remains the only route to validating serving startup, and it is the largest
   single unverified area behind the release-readiness assessments above.

---

## 19. Final P8.4.8 checkpoint disposition

| Item | Result |
|---|---|
| Objective | Determine documentation consistency, accuracy, navigation sufficiency and limitation transparency — **completed** |
| New findings | 8 — **2 Medium** (F-P848-01, F-P848-02), **4 Low** (F-P848-03, F-P848-04, F-P848-05, F-P848-06), **2 Informational** (F-P848-07, F-P848-08) |
| Existing findings | All preserved: DOC-01–DOC-18 **OPEN**, F-P83-01 Medium **OPEN**, F-P83-02 Low **OPEN**, F-P82-03 Informational **OPEN**, F-P82-01 closed and F-P82-02 retained, Phase 6 F1–F7 unchanged. 0 closed, 0 downgraded, 0 reinterpreted. |
| Link check | 154 relative targets, 153 resolve, 1 broken (F-P848-04) |
| Fence / heading check | 62 files, all fences balanced, no heading-level jumps |
| Secret scan | clear — one synthetic placeholder DSN, no credential |
| Rendering | **NOT VERIFIED** — no renderer executed |
| Files written by this checkpoint | `docs/P8_4_8_FINAL_DOCUMENTATION_CONSISTENCY_AUDIT_REPORT.md` — **only** |
| Existing files modified | **none** |
| Git operations | **none** |

**P8.4.8 — EXECUTION COMPLETE — PENDING OWNER ACCEPTANCE.**

This checkpoint does not self-accept, does not record an owner acceptance, and does not
begin P8.5. Awaiting explicit owner review.
