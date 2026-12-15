# P8.6 Task 06C — A1b/L2 Owner Decision Packet

**Task:** P8.6 Task 06C — A1b/L2 owner decision preparation and readiness review
**Finding under review:** R-07 (Medium) — No PostgreSQL dump/restore tooling — **OPEN**
**Date:** 2026-12-11
**Repository:** `21Oli/AI-Powered-Visual-Attendance-System`
**Branch:** `main`
**Baseline commit:** `440557be2a1a2b938bc7019ac031b43988840dd0`
**Document status:** **DECISION PREPARATION ONLY — NO DECISION, AUTHORIZATION OR ACCEPTANCE RECORDED**
**Current stage status:** **A1a/L1 implemented and technically verified with findings; owner acceptance
PENDING. A1b/L2 NOT AUTHORIZED. All later Track A stages and all Track B stages NOT AUTHORIZED.
R-07 OPEN. Encryption Option A/B unresolved.**

> This packet prepares decisions. It does not make them. No item here is approved, and nothing in
> this document authorizes A1b/L2, a database connection or a backup operation.

---

## 1. Baseline and Git state

| Item | Value |
|---|---|
| Remote `origin` | `https://github.com/21Oli/AI-Powered-Visual-Attendance-System.git` |
| Branch | `main` |
| HEAD | `440557be2a1a2b938bc7019ac031b43988840dd0` — "Refactor Task 06A documentation and tests; update owner acceptance records" |
| Expected baseline | `440557be2a1a2b938bc7019ac031b43988840dd0` — **match** |
| `git status --short` at the start | `?? docs/P8_6_TASK_06B_A1B_L2_READINESS_ASSESSMENT_REPORT.md` — the Task 06B report, uncommitted |
| Tracked modifications | none |
| Staged changes | none |
| Parent commit | `01d9c24` — Task 06A-D corrections |

The single untracked file is the Task 06B report that this task reviews. It was not modified here.

## 2. Source files inspected

All files below were read in the current working tree, not taken from an earlier handoff.

| File | Lines | Role in this packet |
|---|---|---|
| `docs/P8_6_TASK_06B_A1B_L2_READINESS_ASSESSMENT_REPORT.md` | 228 | Prior readiness assessment; prerequisite matrix and discrepancies |
| `docs/P8_6_TASK_05_POSTGRESQL_BACKUP_RESTORE_REQUIREMENTS_AND_DESIGN.md` | 2999 | Authoritative design: §5.8, §5.11, §5.12, §6, §7.3, §7.5, §11, §12, §14, §15, §16, §18 |
| `docs/P8_6_TASK_06A_F_FINAL_VERIFICATION_REPORT.md` | 195 | Technical verification evidence, measured results, seven limitations |
| `docs/P8_6_TASK_06A_C_OFFLINE_BACKUP_CLI_CORRECTIVE_REVIEW_REPORT.md` | — | Corrective review, cleanup-safety defect and its correction |
| `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` | 1108 | Authorization 2026-12-10 (line 926), premature acceptance (line 966), correction 2026-12-11 (line 1038) |
| `tools/db_backup.py` | 986 | Implemented L1 foundation; no connection, no subprocess, no artifact |
| `tests/test_db_backup_cli.py` | — | Offline synthetic tests; symlink skip helpers |
| `docker-compose.yml` | — | Existing topology: `postgres:16-bookworm`, `db-data` volume, `database-net` internal |

Measured file hashes at this baseline:

- `tools/db_backup.py` — `aa6df6dcb010538ae71a95a6402de770b74fe7f037df8f6c5d051acfa2be44ad`
- `tests/test_db_backup_cli.py` — `aaecfe1e11471749acbbfec09aba198a25230c080de78a396d549c8aac8f628e`
- `docs/P8_6_TASK_06A_F_FINAL_VERIFICATION_REPORT.md` — `bcd2d21ced728b408d74bd833d08bb01c318461f9782ffb0d07b66ce6807c9f5`

## 3. A1a/L1 acceptance review

### 3.1 What was implemented

`tools/db_backup.py` (986 lines) is the offline foundation of the backup CLI:

- argument parser with `--destination` (required), `--label`, `--dry-run`, `--json`, and
  `allow_abbrev=False`;
- refusal of forbidden options by name before argparse runs: `--overwrite`, `--force`, `--dsn`,
  `--target-dsn`, `--database-url`, `--user`, `--password`, `--authorization-level`,
  `--allow-non-empty`;
- read-only destination validation: empty value, NUL, `..` segment, project root, data directory,
  symlink component, `.incomplete-` staging name, missing or non-directory parent, existing
  destination;
- exclusive manifest creation with `O_WRONLY | O_CREAT | O_EXCL`, mode `0o600`, and no pathname
  deletion on failure;
- manifest object, validation and deterministic serialization;
- secret redaction helpers with documented limits;
- the ten-code exit table of design §11;
- a CLI that fails closed (exit 2) for an actual backup request, because no backup execution
  exists at L1.

### 3.2 What was tested

Offline unit tests only, with synthetic fixed values in `pytest` temporary directories: argument
and refusal tables, destination validation, exclusive manifest creation and failure retention,
manifest validation and serialization, redaction, exit-code mapping, the stage-boundary refusal,
and static assertions that the module starts no subprocess and imports no driver.

**Exact focused result, measured in this task on this host (Windows, Git Bash, `.venv`):**

```
.venv/Scripts/python.exe -m pytest tests/test_db_backup_cli.py -q
101 passed, 3 skipped in 31.65s   (exit 0, 104 cases collected)
```

The Task 06A-F report records the same counts with a 1.56 s duration; the difference is host load,
not a different result. The three skips are the symbolic-link cases. **They are not passes:** this
host refused link creation with `OSError [WinError 1314] A required privilege is not held by the
client`.

No database, connection, `pg_dump`, credential or artifact was exercised by these tests.

### 3.3 The seven documented technical limitations

From `docs/P8_6_TASK_06A_F_FINAL_VERIFICATION_REPORT.md` §7, restated by ledger entry 06A-G:

1. Real symbolic-link refusal was not exercised on this Windows host (`WinError 1314`).
2. Path-substitution tests are deterministic simulations, not real concurrent-process race tests.
3. POSIX, macOS, network filesystems and other filesystem behaviours remain unverified.
4. A failed manifest write may leave an empty or partial file; unsafe pathname deletion is
   deliberately avoided.
5. Directory-entry durability has not been established.
6. No actual `pg_dump`, PostgreSQL connection, database backup or retained artifact was tested.
7. Encryption policy and mechanism (Option A / Option B) remain unresolved.

R-07 is a **separate open finding**, not an eighth limitation. Neither this review nor an
acceptance closes it.

### 3.4 What the CLI does not implement

- No database connection, no DSN reading at run time, no `psycopg` use.
- No subprocess, so no `pg_dump`, `pg_restore` or encryption tool.
- No credential source, no password file, no `PGPASSFILE` handling.
- No artifact, no staging directory, no publication, no restore tool.
- No encryption, no retention, no scheduling.
- No authorization-level input; authorization stays a process control outside the tools
  (design §5.12.3).

### 3.5 Why technical verification is not owner acceptance

Verification answers "does the code match the design and do the offline tests pass?". Acceptance is
the owner's decision that the result is good enough to be the basis of later work. They are
different acts. The design says so explicitly: `§5.12.2` states "`VERIFIED — A1a/L1 — OWNER
ACCEPTANCE PENDING`", and ledger entry 06A-G states that the earlier acceptance wording does not
establish owner acceptance. A commit is not an acceptance either; commit `440557b` only records the
documentation and test changes.

### 3.6 What accepting A1a/L1 would and would not mean

**Would mean:** the owner accepts the offline L1 foundation and its seven documented limitations as
the baseline for later A1b work; the recorded status could read "accepted with findings".

**Would not mean:** authorization or readiness for A1b/L2; any database connection or backup
operation; approval of any §15 item; closure of R-07; resolution of encryption; production
readiness; release clearance; or that any `NOT TESTED` or `NOT VERIFIED` item has become a pass.

Acceptance does not remove limitation 1–7, and it does not change the fact that requirement "A1a
complete" in the Track A table is still the pending acceptance, not this verification.

## 4. §15 item 5 — credential mechanism

### 4.1 Exact current design wording

Design §15 item 5 (line ~2437):

> `5. **Credential mechanism:** approve the temporary libpq password file, or name an approved alternative.`

Design §5.8.3 governs the file. Key rules: one libpq line `host:port:dbname:user:password` with
`:` and `\` escaped; unpredictable name in the system temporary directory opened with
`O_CREAT | O_EXCL`; `0o600` on POSIX; on Windows the ACL must be set **and read back and verified
before the secret is written**, otherwise refusal (exit 2); path passed only through `PGPASSFILE`;
`--no-password` on every child; deletion in `finally`; cleanup failure reports the path and exits 9;
never printed otherwise. §5.8.5 names rejected alternatives. §5.8.3 also states the consequence for
Track A: on a host where the ACL cannot be set and verified, every backup whose DSN carries a
database password is refused at L2 and above, so **Track A cannot reach L2 on that host** until
another mechanism is approved.

### 4.2 The unresolved question

Which mechanism supplies the database password to `pg_dump` at L2, given that Windows ACL
verification is `NOT VERIFIED` in this repository? The design proposes the temporary password
file; it is not approved.

### 4.3 Alternatives the design explicitly allows or rejects

| Option | Design status |
|---|---|
| A. Temporary libpq password file via `PGPASSFILE` (§5.8.3) | Proposed, needs approval |
| B. Operator-owned pre-provisioned `.pgpass` (§5.8.5, §5.8.9 rule 8) | Acceptable only if approved before implementation and shown to meet FR-9 and FR-11 |
| C. Windows credential-store entry (§5.8.5, §5.8.6, §5.8.9 rule 8) | Acceptable only if designed, approved and tested separately; no design exists |
| Password in `argv`; long-lived inherited `PGPASSWORD`; obfuscated password; password in manifest, log or backup directory; password recovered from `parse_dsn` | **Rejected by the design** |
| `passfile=` or `service=` inside the DSN | **Refused (exit 2)** |

### 4.4 Security and reliability implications

- Option A keeps the secret out of `argv`, the environment and every printed structure; the child
  sees only a path. The secret exists on disk for one subprocess lifetime.
- Option A on Windows is only as safe as the ACL set-and-read-back step. Until that works, the
  correct behaviour is refusal, which blocks L2 on the validated host.
- A hard process kill can leave the file. The design documents this residual risk and requires the
  path to be reported; it does not remove the risk.
- Option B moves credential protection to the operator and weakens the tool's guarantee: the tool
  would have to accept a file it did not create, and §5.8.7 currently refuses a `PGPASSFILE` it did
  not create. Option B therefore needs an explicit design change, not only an approval.
- Option C has no design, no test and no dependency in this repository.

### 4.5 Operational implications

- Option A adds a temporary file per run, one cleanup step, one exit-9 path and one Windows ACL
  prerequisite on the validation host.
- Option B removes the file lifecycle but adds a manual pre-provisioning step and a standing secret
  file whose protection the tool cannot verify.
- Any option keeps the rules: no credential in `argv`, no password in logs or error messages, no
  uncontrolled inherited `PG*` variables, and no client-key material accepted under the current
  fail-closed policy.

### 4.6 Recommended option (for owner decision, not recorded)

**Option A — the temporary libpq password file of §5.8.3 — conditional on a verified Windows ACL,
with refusal when the ACL cannot be set and read back.** Technical rationale: it is the only option
with a complete design, it keeps the secret out of every observable interface, its failure mode is
refusal, and it needs no new dependency. Option B and Option C have no design and would each need a
new design and test cycle before L2 could be defined.

### 4.7 Evidence or validation needed before A1b/L2

1. A test on the validated Windows host that sets the file ACL, reads it back and refuses when it
   cannot.
2. A password-file lifecycle test: exists only during the child, `0o600` where applicable, removed
   on success, on failure and on exception.
3. A test that the file contents never appear in stdout, stderr, the manifest or an exception.
4. A test that a `PGPASSFILE` the tool did not create is refused.
5. A documented, measured statement of the residual risk after a hard kill on the validated host.

### 4.8 What the owner must explicitly approve

The mechanism (Option A, or a named alternative), its creation and permission rules, the
`PGPASSFILE`-only handoff, `--no-password`, the cleanup and exit-9 behaviour, and the refusal when
permission verification is unavailable. Approving item 5 does not approve a client key, does not
approve `sslpassword`, and does not approve the L2 run.

## 5. §15 item 17 — child-process environment allowlist

### 5.1 Exact current design wording

Design §15 item 17:

> `17. **Child-environment allowlist** (Task 05C): approve the exact variable set in §5.8.8 after it is proven sufficient on the validated host, or name the additions the owner accepts.`

Design §5.8.8 defines the set. **Passed variables (the whole allowlist):**

| Variable | Why it is needed |
|---|---|
| `PATH` | Resolve `pg_dump`/`pg_restore` and their DLLs; the executable is resolved to an absolute path before the child starts |
| `SYSTEMROOT` | Windows loader requirement |
| `WINDIR` | Windows loader requirement |
| `PGPASSFILE` | Set by the tool: the §5.8.3 file in M1, a nonexistent path in M2 |
| `PGAPPNAME` | Fixed non-secret label for server-side session identification |

**Excluded:** every other variable, in particular `PGPASSWORD`, `PGSERVICE`, `PGSERVICEFILE`,
`PGHOST`, `PGHOSTADDR`, `PGPORT`, `PGDATABASE`, `PGUSER`, `PGOPTIONS`, all `PGSSL*`,
`PGREQUIRESSL`, `PGCHANNELBINDING`, `PGGSSENCMODE`, `PGKRBSRVNAME`, `PGTARGETSESSIONATTRS`,
`PGCONNECT_TIMEOUT`, `PGCLIENTENCODING`, `PGTZ`, `PGDATESTYLE`, `PGSYSCONFDIR`, and **any other
variable whose name starts with `PG`**. No locale, timezone or client-encoding variable is passed;
the tool fixes its own decoding.

### 5.2 The unresolved question

Is this exact set sufficient for `pg_dump` on the validated host, and does the owner approve it?
The design marks it `NOT VERIFIED`.

### 5.3 How inheritance leakage is prevented

- The environment is built **from an empty base** (`{}`), not by copying the parent and deleting
  entries. A removal list would go stale; an empty base cannot leak an unknown secret.
- The identity is carried in the argument conninfo (host, port, dbname, user, `sslmode`, options),
  so no connection parameter is left for libpq to take from a variable.
- `PGPASSFILE` is always set explicitly, so libpq cannot fall back to the operator's `~/.pgpass`.
- The design does not rely on libpq's conninfo-over-environment precedence; the variables are
  absent.
- A dry-run or `--version` check can be used to prove the child starts with the minimal set.

### 5.4 Security and reliability implications

- Minimal environment removes accidental target changes and accidental credential sources; this is
  the strongest of the three decisions because it is fail-safe by construction.
- Risk of an incomplete allowlist: a missing loader or locale variable makes `pg_dump` fail on the
  validated host. That failure is visible and safe, but it blocks L2 until the set is proven.
- `PATH` remains a lookup surface. The design mitigates it by resolving the executable to an
  absolute path before the child starts, so the executable is not chosen by a parent-influenced
  search path.

### 5.5 Operational implications

- No operator environment setup is required; the tool owns the child environment.
- A failed sufficiency check shows up at the first L2 run, not before; the offline
  `pg_dump --version` test should happen first.
- On POSIX the Windows-only variables are simply absent; the set does not grow.

### 5.6 Recommended option (for owner decision, not recorded)

**Approve the §5.8.8 set exactly as written, with no additions, and make the poisoned-parent test
on the validated host a precondition of L2.** Rationale: the empty-base construction is the safest
available pattern, the set is minimal for the executable and the password handoff, and any addition
widens the surface.

### 5.7 Evidence or validation needed before A1b/L2

1. An offline test that runs `pg_dump --version` with `PATH`, `SYSTEMROOT`, `WINDIR` only, and
   shows it succeeds.
2. A poisoned-parent test: set wrong `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, `PGPASSWORD`,
   `PGSERVICE` in the parent and show the child ignores all of them.
3. An assertion that the built environment contains exactly the approved keys.
4. A record of the host, the `pg_dump` version and the DLLs loaded.

### 5.8 What the owner must explicitly approve

The exact list, the empty-base construction, the exclusion of every other `PG*` variable, the
absolute-path executable resolution, and the requirement that the set be proven sufficient before
any L2 run.

## 6. §15 item 20 — backup publication mechanism

### 6.1 Exact current design wording

Design §15 item 20:

> `20. **Backup publication mechanism** (Task 05H): approve one directory-level rename as the only publication step together with its preconditions of §7.5.2, and approve the validation that must show the platform behaviour: that the rename is atomic on the supported filesystem, that it refuses an existing destination, and that it reports an ambiguous outcome. Also confirm whether a post-publication verification step is required, and confirm that the destination must not exist rather than be empty at the start (§5.11 item 3). Windows and POSIX rename behaviour is `NOT VERIFIED` today; if the validation fails, no publication mechanism is selected.`

Design §7.5.1 defines three manifest states — **staged** (inside the run's staging directory only,
never evidence), **published** (inside the final directory after a successful rename), and
**abandoned** (left in a staging directory by a failed run, refused and reported). §7.5.2 defines
the boundary:

- One directory-level rename of the staging directory to the destination path.
- Six preconditions, all checked before the rename: both files written and verified; plaintext
  cleanup done under Option A; staging and destination on the same filesystem or volume; the
  destination path absent; the destination parent exists, is a directory and is writable; the
  staging directory contains exactly the files the manifest lists.
- The destination does not exist as one directory per backup; there is no overwrite, merge or retry.
- Staging naming: `.incomplete-<random>`, a sibling of the destination in its parent directory
  (§5.11 item 5).

### 6.2 The unresolved question

Is a single directory rename the publication mechanism, is it validated on the supported platform,
must a post-publication verification step exist, and must the destination be absent rather than
empty?

### 6.3 What can and cannot be claimed

| Property | Claim | Status |
|---|---|---|
| Atomic visibility | A reader sees the destination absent or complete with both files | **Design requirement only.** No test evidence on NTFS or POSIX |
| Durability after crash or power loss | Not claimed; no file or parent directory is synced | **NOT VERIFIED, not claimed** |
| Cleanup of staging data | Best effort; a removal failure is reported by path with exit 9 | Documented; not measured |
| Recovery from an ambiguous publication outcome | Not solved; the tool reports exit 9 and does not retry or delete | Documented; no platform evidence |

Whether a directory rename is atomic on NTFS, whether it replaces an existing directory, and what
it does when the destination appears between the check and the rename are **`NOT VERIFIED`**. The
design does not substitute a copy-then-rename or a two-file promotion; each would need a new owner
decision.

### 6.4 Failure cases

| Case | Design behaviour | Exit |
|---|---|---|
| Destination already exists (empty, a backup, a staging dir) | Refuse before any rename; existing content unchanged | 2 |
| Staging and destination on different volumes | Refuse; no copy, no cross-volume move | 2 |
| Staging directory holds an entry the manifest does not list | Refuse; do not publish | 2 |
| Plaintext cleanup failed under Option A | Do not publish | 9 |
| Rename reports an error and the destination now exists | Report both paths, state the outcome is unverified, no retry, no deletion | 9 |
| Rename succeeds but post-publication verification mismatches (if that step is approved) | Keep the published directory, report the mismatch; owner quarantines | 9 |
| Process killed during publication | Destination either absent or complete, but durability is not established | none recorded |
| Hard kill after publication | Same; no completion claim beyond the hash check | none recorded |

### 6.5 Security and reliability implications

- A rename cannot leave a half-published backup at the destination name, which is why it is chosen
  over copying two files.
- Immutability is preserved: an existing destination is refused, so a good backup cannot be
  replaced by a later run.
- The unsolved ambiguous outcome is the main residual risk. It is handled by reporting, not by
  automatic repair. That can leave an operator with an unattributable directory that needs manual
  inspection.
- Durability is not claimed, so a power loss can lose a published backup that the tool reported as
  completed. This must be stated in operator documentation before L2 evidence is used.

### 6.6 Operational implications

- L2 publishes into a disposable destination that the run removes; no artifact is retained
  (§5.12.1).
- The validated host must have the destination and staging in the same volume.
- The validation itself is L2 work, so item 20 must be approved **before** the run that validates
  it (design §16 step 3).

### 6.7 Recommended option (for owner decision, not recorded)

**Approve the single directory rename with the six preconditions, require the platform validation
before any artifact is published, require a post-publication verification step, and confirm that
the destination must be absent rather than empty.** Rationale: the rename is the only mechanism in
the design, it gives the strongest available visibility property without a copy fallback, and the
cheap post-publication hash check converts silent corruption into exit 9. Durability stays
unclaimed.

### 6.8 Evidence or validation needed before A1b/L2

1. A rename that refuses an existing destination, measured on the validation filesystem.
2. A same-volume and cross-volume comparison (device identity or volume serial), with the cross-
   volume refusal measured.
3. An ambiguous-outcome simulation: an error from the rename while the destination exists; confirm
   exit 9, both paths, no retry, no deletion.
4. A post-publication hash or read-back mismatch producing exit 9 with the directory preserved.
5. An explicit statement on the validated host of what NTFS does, not an inference from POSIX.

### 6.9 What the owner must explicitly approve

One directory rename as the only publication step; the six preconditions; the staging naming and
sibling placement; refusal of an existing destination; no copy fallback; the ambiguous-outcome
report with no retry and no deletion; and whether post-publication verification is required.
Approving item 20 does not authorize the L2 run.

## 7. PostgreSQL 18.x disposable environment plan (planning only)

### 7.1 The problem

- Design §6 proposes PostgreSQL 18.x only; cross-major is prohibited.
- `docker-compose.yml` runs `postgres:16-bookworm` with the named volume `db-data`, container
  `attendance-db`, on the internal `database-net`, and no host port. That is the application
  database, not a disposable instance.
- `pg_dump` and `psql` are not on `PATH` on this host.
- A validation on PostgreSQL 16 would not satisfy the approved version policy.

### 7.2 Isolation from the existing Compose database

| Control | Plan |
|---|---|
| Separate Compose project | A dedicated file (for example `docker-compose.l2-validate.yml`) run with `-p p8-6-l2-validate`; never the default `attendance` project |
| No reuse of compose file | The validation file defines only its own service; it does not extend the application stack |
| No shared container names | A distinct container name, for example `p8-6-l2-validate-db` |
| No shared volumes | No named volume; use a host temporary directory mounted for `PGDATA`, deleted after the run |
| No shared network | Own bridge network with `internal: true` |
| No image reuse with state | `postgres:18-bookworm` (or the exact approved 18.x tag); pulled fresh, no application data mounted |
| Existing services untouched | The `attendance-frontend`, `attendance-backend` and `attendance-db` containers are not started, stopped, rebuilt or connected to |

### 7.3 Loopback-only networking

- Publish one port bound to loopback only: `127.0.0.1:<verified-unused-port>:5432`. Never `0.0.0.0`.
- Verify the port is unused before the run (for example by attempting a loopback bind in a
  throwaway socket, no database involved).
- Keep the container network internal so the database has no outbound route.
- Do not add the validation network to the application's `database-net`.

### 7.4 Disposable database and role naming

| Item | Proposal |
|---|---|
| Database | `l2_validate_<UTC timestamp>` — synthetic objects only |
| Role | `l2_validate_role_<UTC timestamp>` — no `SUPERUSER`, no `CREATEDB`, `LOGIN` only |
| Schema content | One or two synthetic tables with fixed rows; no employee, biometric or application data |
| Prohibited names | `postgres`, `template0`, `template1`, `attendance` |
| Prohibited sources | `ATTENDANCE_DATABASE_URL` and `ATTENDANCE_TEST_DATABASE_URL` are not read by the validation run; the DSN is a separate validation-only value |

### 7.5 Temporary storage and cleanup boundaries

- `PGDATA` lives under the system temporary directory, not in the project, not in a Docker volume.
- The backup destination is a sibling directory under the system temporary directory, on the same
  volume as the staging directory (needed for §7.5.2 precondition 3).
- Cleanup order: stop the validation container, remove its network, delete `PGDATA`, delete the
  staging and destination directories, delete any password file reported by exit 9.
- A cleanup failure is reported by path; recorded evidence never claims a cleanup that did not
  happen.

### 7.6 Version verification

1. `SELECT version();` and `SHOW server_version_num;` must report 18.x before any backup runs.
2. `pg_dump --version` must report the same major version as the server.
3. A mismatch in either check stops the run; it is not a warning.
4. Evidence records both strings verbatim.

### 7.7 Required tools

| Tool | Use | Source |
|---|---|---|
| `pg_dump` | The backup under validation | Client binaries matching the server major (18), resolved to an absolute path |
| `psql` | Create the synthetic objects and verify the empty target and version | Same |
| `pg_isready` | Readiness check before the run | Same |
| Docker (or an equivalent disposable VM) | Host the disposable instance | Existing local installation; planning only |

Client binaries must be present on the validated host before L2, because they are currently absent.

### 7.8 How the test destination is isolated

- Outside the project tree, under the system temporary directory.
- Unique per run, with a timestamp and random suffix.
- Absent at the start (§5.11 item 3), so the publication precondition is testable.
- Never a path under `data/`, `backups/` or any project directory.
- Removed by the run's cleanup step; nothing is retained (§5.12.1).

### 7.9 How to prove existing project data and volumes remain untouched

Before the run, record:

- `docker volume ls` output and the volume names of the application project;
- container IDs and creation times of the three application containers, if they are running;
- SHA-256 of a small sample of project data files (or directory listings with sizes and mtimes);
- the application DSN environment variable is not present in the validation process.

After the run, record the same values and compare. Evidence must show:

- the same volume set, unchanged;
- the application containers not recreated;
- no change to project data files;
- no connection from the validation run to the application port or DSN;
- the validation container, network and temporary directories removed.

### 7.10 What this plan does not do

It does not start Docker, create a container, create a database or role, connect to PostgreSQL, or
create a backup artifact. It is a plan for a future, separately authorized L2 task.

## 8. §15 wording ambiguity and proposed correction

### 8.1 The two statements

Design §15 preamble (line ~2415):

> `... level L2 needs items 5, 17 and 20, plus a recorded owner authorization for the validation run, and no encryption decision; ... Stage A1b needs item 20, and stage A2 needs items 20 and 14 (Task 05L; clarified by Task 05M and Task 05N).`

Design §16 step 1:

> `... level L2 needs items 5, 17 and 20; ...`

Design §5.12 Track A table, row A1b:

> `A1a complete, plus §15 items 5, 17 and 20 (the publication mechanism must be approved before the boundary of §7.5.2 is validated), plus a recorded owner authorization for the run, a disposable loopback-only instance, and a disposable destination the run removes`

Design §18:

> `Level L2 (controlled validation on a disposable synthetic database) needs items 5, 17 and 20 and its own recorded owner authorization.`

### 8.2 Intended meaning

The complete design is unambiguous in intent: **stage A1b at level L2 needs items 5, 17 and 20,
plus its own recorded per-run authorization.** The §15 sentence "Stage A1b needs item 20" names the
item that A1b adds to the L2 level set, but item 20 is already part of that level set, so read
literally it says either too little or something contradictory. Three other sections state the
full set.

### 8.3 Proposed correction (not applied)

Replace in the §15 preamble:

> `Stage A1b needs item 20, and stage A2 needs items 20 and 14 (Task 05L; clarified by Task 05M and Task 05N).`

with:

> `Stage A1b needs items 5, 17 and 20, plus its own recorded per-run authorization (§5.12.2). Stage A2 needs every A1b prerequisite and item 14 (Task 05L; clarified by Task 05M, Task 05N and Task 06C).`

This makes §15 agree with §16 step 1, the Track A table and §18, and it does not change any
prerequisite. The design document was not modified by this task.

## 9. Consolidated owner decision register

No status below is a decision. No item is approved.

| # | Decision | Source | Status | What the owner must decide |
|---|---|---|---|---|
| D-1 | Accept or decline the A1a/L1 implementation with its seven documented limitations | Design status; §5.12.2; ledger 06A-G | **PENDING OWNER DECISION** | Accept with findings, accept with conditions, or decline |
| D-2 | §15 item 5 — credential mechanism | §15 item 5; §5.8.3, §5.8.5 | **PENDING OWNER DECISION** | Approve the temporary password file (recommended, conditional on verified Windows ACL), or name an alternative |
| D-3 | §15 item 17 — child-environment allowlist | §15 item 17; §5.8.8 | **PENDING OWNER DECISION** | Approve the exact five-variable set, or name accepted additions |
| D-4 | §15 item 20 — publication mechanism | §15 item 20; §7.5.1–§7.5.3 | **PENDING OWNER DECISION** | Approve one directory rename with its six preconditions and the platform validation; decide on post-publication verification; confirm destination-absent |
| D-5 | PostgreSQL 18.x disposable environment plan | §6 version policy; `docker-compose.yml`; Task 06B §6 | **PENDING OWNER DECISION** | Approve the plan of §7, or amend it |
| D-6 | Per-run authorization for A1b/L2 | §5.12.1; §15 item 19; Track A row A1b | **NOT AUTHORIZED** | Record the run authorization, or record that no stage is authorized |
| D-7 | Platform rename behaviour (atomicity, existing destination, ambiguous outcome) | §7.5.2 "Platform status"; §15 item 20 | **NOT VERIFIED** | Approve the validation that will produce the evidence |
| D-8 | Windows ACL set-and-read-back for the password file | §5.8.3; §14 | **NOT VERIFIED** | Approve the mechanism that will be validated, or an alternative |
| D-9 | Child-environment sufficiency for `pg_dump` on the validated host | §5.8.8; §14 | **NOT VERIFIED** | Approve the set and require the sufficiency test |
| D-10 | Encryption Option A / Option B | §15 items 1, 2; §6 register | **PENDING OWNER DECISION** | Not an L2 prerequisite; needed for L3 and later |
| D-11 | R-07 closure | §1; P8.5 §12; ledger | **PENDING OWNER DECISION** | Remains OPEN; neither acceptance nor L2 closes it |
| D-12 | §15 wording ambiguity (A1b prerequisites) | §15 preamble vs §16 step 1, Track A table, §18 | **PENDING OWNER DECISION** | Approve the proposed correction of §8.3 |
| D-13 | Retention counts, scheduling, offsite storage, versions, role/grant export | §15 items 7–11 | **PENDING OWNER DECISION** | L4 and later; not L2 |
| D-14 | Track B prerequisites (allowlist, target source, isolation, client keys) | §15 items 3, 4, 12, 13, 15, 16, 18 | **PENDING OWNER DECISION** | Not applicable to A1b/L2 |
| D-15 | Retention-time immutability confirmation | §15 item 14 | **NOT APPLICABLE** | Stage A2 and above; an L2 artifact is immutable while published (§5.11 rule 9) |
| D-16 | Track B restore authorization | §5.12.2; §15 item 19 | **NOT AUTHORIZED** | Independent of A1b/L2 |

## 10. Exact prerequisites still required before A1b/L2

In order. Each is an owner decision or an evidence item, and none is satisfied today.

1. **D-1** — the owner records acceptance or rejection of A1a/L1. Acceptance alone does not
   authorize A1b.
2. **D-2** — the owner approves the credential mechanism (item 5), or names an alternative and
   accepts that a new design and test cycle is needed.
3. **D-3** — the owner approves the child-environment allowlist (item 17).
4. **D-4** — the owner approves the publication mechanism (item 20), including the
   destination-absent rule and the post-publication verification question.
5. **D-7 / D-8 / D-9** — the three `NOT VERIFIED` items gain measured evidence on the validated
   host: rename behaviour, Windows ACL set-and-read-back, and child-environment sufficiency.
6. **D-5** — the owner approves the PostgreSQL 18.x disposable environment plan, and the host has
   matching client binaries, a disposable loopback-only 18.x instance and a disposable
   destination on the same volume.
7. **D-6** — the owner records a per-run authorization naming stage A1b, level L2, the disposable
   instance and the disposable destination.
8. **D-12** — if the owner wants the design wording corrected, that correction is recorded as a
   documentation change before or with the authorization. It changes no prerequisite.
9. The L2 implementation of the dump, credential handoff, child process and publication stages is
   written and reviewed; none exists today, and writing it is not authorized.

A separate L2 implementation task is needed after items 1–7. That task is not authorized and is
not proposed here as ready.

## 11. No authorization or acceptance recorded

- No owner acceptance of A1a/L1 is recorded by this task.
- No authorization for stage A1b or level L2 is recorded by this task.
- No §15 item is approved, closed or resolved.
- No design decision was changed, and the design document was not modified.
- R-07 stays **OPEN**; encryption Option A/B stays **unresolved**.
- No database operation, connection, container, role, migration, backup, restore or artifact was
  created.
- `tools/db_backup.py`, every test, the design, the ledger and every historical report are
  unchanged.
- Nothing was staged, committed, amended, reset or pushed.

The only write of this task is this file.
