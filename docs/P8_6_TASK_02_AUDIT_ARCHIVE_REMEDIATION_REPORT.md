# P8.6 Task 02 — Audit Archive Directory Creation Remediation (F-P83-01)

**Status:** IMPLEMENTATION COMPLETE — PENDING OWNER REVIEW
**Date:** 2026-12-08
**Branch / commit:** `main` / `aa000b2794aa7ed1ce798610c6bf1c33871c9d0f` — the owner committed the Task 01 work during this task (see §8); the preflight baseline was `b3dd2cb7d33de61b2631a33f1c80a0d947a58d97`
**Scope:** F-P83-01 only. No other finding was addressed, closed or downgraded.

This is implementation work. It changes application code, tests and the documentation
that describes them. It does **not** close F-P83-01 in the acceptance ledger, does not
accept P8.5, and makes **no** production-readiness or deployment-clearance claim.

---

## 1. Finding and root cause

**F-P83-01 (Medium, OPEN).** On a fresh installation the first audit rotation fails:

```text
Audit operation: FAIL
Category: UNAVAILABLE
Detail: the audit installation is unavailable
```

Exit code `2`, nothing sealed, and the operator had to run `mkdir <audit>/archive`
before the same command would succeed.

### Root cause

The audit layout (`docs/AUDIT_JOURNAL_DESIGN.md` §9.1) defines four artifacts inside the
audit directory: `audit.jsonl`, `manifest.jsonl`, `archive/`, `.rotation.lock`. Two
components created parts of that layout, and the third — `archive/` — belonged to
neither:

- `AuditJournalWriter._initialize` (`src/audit_writer.py`) created the **audit
  directory** (`_ensure_directory(directory)`) and then opened `audit.jsonl`. It read
  `archive/` only to decide whether sealed history existed (`archive.exists()`); it never
  created it.
- `RotationOperations.rotate` (`src/audit_rotation.py`) verified history, planned the
  seal, took the lock, asserted the journal was unchanged, and then called
  `_replace_file(journal, plan.archive_path)` — a rename **into** `archive/`.

On a fresh installation `archive/` therefore did not exist, and the first filesystem
operation that needed it was the rename itself. `os.replace` raised
`FileNotFoundError`, which the surrounding `except OSError` translated into
`RotationUnavailableError(_MSG_UNAVAILABLE)` with no category — which the CLI renders as
`Category: UNAVAILABLE` (it prints `error.category or 'UNAVAILABLE'`). The journal was
left in place, so the failure was safe but permanent: nothing in the product would ever
create the directory.

### Reproduction (pre-fix behaviour, this session)

Disabling only the new initialization step reproduces the reported failure exactly, in a
synthetic installation under a temporary directory:

```text
PRE-FIX: RotationUnavailableError category = None
journal intact: True | archive dir: False
```

`category = None` is what the CLI prints as `Category: UNAVAILABLE`; the active journal
is intact and no archive directory exists. This matches the P8.3 observed output.

### Secondary reason the defect survived testing

`tests/audit_support.install_events` — the shared fixture every rotation, archive,
manifest and CLI test uses — begins with
`layout.archive_directory.mkdir(parents=True, exist_ok=True)`. Every existing test
therefore started from an installation **with** `archive/` already present, so the fresh
state was never exercised end to end. That is the gap the new suite closes.

---

## 2. Owner acceptance ledger update

Appended to `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md`, before the rules block, as a new
entry (no earlier entry edited, renumbered or removed):

- **P8.6 Task 01 — ACCEPTED**, with the three guarded user-administration routes named.
- **R-01 — CLOSED** by explicit owner approval recorded in that entry, not by a report.
- Evidence: `docs/P8_6_TASK_01_CSRF_REMEDIATION_REPORT.md` **and** its verification
  addendum, with the report's hash and the addendum's three added regressions.
- Recorded verification: focused suites 111 passed; full suite 4,449 passed, 43 skipped.
- Retained scope limitation: **offline ASGI evidence only** — no running server, real
  browser, real session cookie, proxy or deployment path; Phase 6 **F7** stays
  outstanding.
- **Production readiness remains NOT VERIFIED**; release packaging remains **FAIL**.
- Explicitly not recorded: acceptance of P8.5 (still pending), closure of F-P83-01,
  F-P83-02, F-P82-03, F-P82-01/02, DOC-01–DOC-18 or Phase 6 F1–F7.

| Ledger fact | Before this task | After the entry |
|---|---|---|
| SHA-256 | `2777502bf68d357a3010c08f1c2b96fd6f94433da7d179445dd2122b6529f1d2` | `f6f864d31a863bf6b76449a1a2baddd7f41be0a9abcd7b8b2e38e352ecf077be` |
| Lines / bytes | 711 / 45,386 | 760 / 48,776 |

The earlier hash is recorded inside the new entry itself, so the append is attributable.
The P8.5 report is unchanged: SHA-256
`dbc8951581eed85c1301446a9cc4a0dba3b54da18621266a6a38d9dc23f812d1`.

---

## 3. Source-level fix

Two changes, both in initialization code paths; no verification, validation, schema,
hashing or recovery rule was relaxed.

### 3.1 The writer owns installation initialization (`src/audit_writer.py`)

`_initialize` now creates the archive directory as part of creating the installation, in
the same guarded block that already created the audit directory:

```python
        # The archive directory is part of the installation layout, so the
        # component that initializes an installation creates it (F-P83-01).
        # It is only ever created empty: an existing archive is verified below
        # and never repaired, listed-and-ignored or cleared.
        archive = directory / ARCHIVE_DIRECTORY_NAME
        try:
            if not archive.exists():
                _ensure_directory(archive)
        except OSError:
            raise AuditJournalUnavailableError(_MSG_UNAVAILABLE) from None
```

Consequences:

- a fresh installation now contains the complete documented layout after the first
  application start;
- an existing `archive/` is untouched (the following block still refuses an archive path
  that is not a directory, and still treats non-empty `archive/` as sealed history that
  refuses a new genesis journal);
- a creation failure maps to the existing `AuditJournalUnavailableError` — the writer
  does not become `READY`, and no journal is created.

### 3.2 Rotation completes a layout it has already verified (`src/audit_rotation.py`)

Two new module-level seams and one call site:

```python
def _create_directory(directory: Path) -> None:
    """Create exactly one directory level; the parent must already exist."""
    directory.mkdir(exist_ok=True)


def _ensure_archive_directory(layout: AuditLayout) -> None:
    directory = layout.archive_directory
    if os.path.lexists(directory):
        return
    _create_directory(directory)
```

and, inside `rotate()` after `_assert_plan_current(plan)` and before
`_replace_file(...)`:

```python
            try:
                _ensure_archive_directory(self._layout)
            except OSError:
                # Nothing was renamed: the active journal is still in place.
                raise RotationUnavailableError(
                    _MSG_UNAVAILABLE,
                    category="ARCHIVE_DIRECTORY_NOT_CREATED",
                ) from None
```

This second site exists because the writer fix alone does not cover every real
installation: an audit directory created by an older build, or a rotation run against a
fresh installation **before** the application has started once on this version, still has
no `archive/`. Rotation is the only other component that writes into the layout, so it
completes the layout it needs.

Ordering is the safety argument: the call is after

1. the exclusive `.rotation.lock` is held,
2. the manifest chain and every declared archive verified,
3. the active journal verified against sealed history,
4. the plan was re-checked against the journal's size/mtime/identity,
5. the writer's byte-0 lease was taken and released for the contention check.

At that point no declared archive can be missing (`ARCHIVE_MISSING` would already have
failed verification), so the only directory that can be absent is an **empty** one on an
installation that has never sealed a segment. `parents` is deliberately not used:
`Path.mkdir()` without `parents` cannot recreate a vanished audit directory, and
`_plan()` already refused if the audit directory was not a directory.

### 3.3 Invariants, and how they were preserved

| Invariant | How it is preserved |
|---|---|
| Attendance and audit JSONL stay append-only | No open/write path to any existing file was added; the only new call is `mkdir` |
| Audit schema v1 and canonical JSON unchanged | No change to `src/audit_schema.py` |
| SHA-256 chain verification unchanged | No change to `src/audit_archive.py`, `verify_chain` or anchors |
| Genesis hash and global sequence unchanged | No change to allocation: first seal still starts at sequence 1 with `GENESIS_PREVIOUS_HASH` |
| Segment sequence starts at 1 | Unchanged `summarise_segment` rule; asserted by the new tests |
| Manifest authoritative | The seal is still written after the rename and still verified before it; only the directory is created earlier |
| Existing archive/recovery behaviour compatible | `verify_history`, `register_existing`, `create_active`, retention and `--status` untouched |
| No silent repair, rollback or deletion | Only `mkdir` of a missing empty directory; an archive path that exists as a file/symlink still fails, nothing is renamed back, no file is rewritten |
| No retry after an ambiguous write or fsync | No retry logic added; failure before the rename aborts, failure after it still reports recovery required |
| Writer poisoning and failure semantics intact | `_initialize` raises the existing typed error and never reaches `READY` |
| Filesystem errors fail safely and clearly | `Category: ARCHIVE_DIRECTORY_NOT_CREATED`, exit 2, sanitized detail, no OS text |
| No permissive lock fallback | Both lock paths unchanged; the directory is created while holding the layout lock |

---

## 4. Files changed

| File | Change |
|---|---|
| `src/audit_writer.py` | `_initialize` creates the empty archive directory during installation init |
| `src/audit_rotation.py` | `_create_directory` / `_ensure_archive_directory` seams; pre-rename initialization with `ARCHIVE_DIRECTORY_NOT_CREATED` |
| `tests/test_audit_archive_initialization.py` | **New** — 14 tests covering the fresh installation end to end |
| `docs/OPERATIONS_RUNBOOK.md` | §7.4 rewritten: automatic initialization, owning components, permissions, failure mode, verification |
| `docs/CONFIGURATION_AND_LIMITATIONS.md` | §6.2 storage-directory row and §9.1 F-P83-01 row updated (still OPEN) |
| `docs/AUDIT_JOURNAL_DESIGN.md` | §9.3 documents the initialization step and why it is safe |
| `CHANGELOG.md` | New `Unreleased` P8.6 Task 02 section |
| `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` | Owner acceptance entry from Stage 0 (Task 01 accepted, R-01 closed) |
| `docs/P8_6_TASK_02_AUDIT_ARCHIVE_REMEDIATION_REPORT.md` | **New** — this report |

No file was deleted, renamed or reverted. `tests/audit_support.py` was deliberately **not**
changed: the fixture keeps creating `archive/`, and the new suite removes it explicitly so
the fresh state is reproduced rather than assumed.

---

## 5. Tests and results

```bash
.venv/Scripts/python.exe -m pytest \
  tests/test_audit_archive_initialization.py tests/test_audit_rotation.py \
  tests/test_audit_rotate_cli.py tests/test_audit_writer.py tests/test_audit_archive.py \
  tests/test_audit_verify.py tests/test_audit_verify_history.py \
  tests/test_audit_manifest.py tests/test_audit_manifest_store.py \
  tests/test_audit_service.py tests/test_audit_failure_regression.py -q
→ 514 passed, 1 skipped in 38.79s   (exit 0)
```

```bash
.venv/Scripts/python.exe -m pytest -q
→ 4463 passed, 43 skipped in 293.43s (0:04:53)   (exit 0)
```

The single skip is pre-existing (a CLI subprocess test that does not run on this host),
not introduced here.

New suite — 14 tests in `tests/test_audit_archive_initialization.py`:

| Required coverage | Test |
|---|---|
| 1. Fresh installation with no archive directory | `test_first_rotation_creates_the_missing_archive_directory`, `test_cli_rotation_succeeds_on_a_fresh_installation` |
| 2. Successful first rotation and archive creation | same, plus `test_first_rotation_records_a_verifiable_manifest_entry` |
| 3. Expected archive and manifest contents | `test_first_rotation_records_a_verifiable_manifest_entry` (file, reference, bounds, anchors, record count, summary, empty new journal) |
| 4. Subsequent rotation | `test_subsequent_rotation_uses_the_initialized_directory` |
| 5. Verification of the resulting chain | `test_first_rotation_records_a_verifiable_manifest_entry`, `test_the_created_installation_verifies_and_is_not_repaired` |
| 6. Existing archive directory behaviour | `test_existing_archive_directory_is_reused` (same device/inode: not replaced) |
| 7. Missing parent directory | `test_missing_audit_directory_is_still_unavailable` |
| 8. Permission/filesystem failure during initialization | `test_archive_directory_creation_failure_fails_closed`, `test_rotation_raises_unavailable_with_a_stable_category`, `test_writer_initialization_failure_is_unavailable` |
| 9. Interrupted/failed rotation | `test_interrupted_rotation_after_initialization_is_recoverable` (recovery required → `--create-active` → verified) |
| Read-only commands unchanged | `test_status_and_dry_run_do_not_create_the_archive_directory` |
| Writer owns initialization | `test_writer_initialization_creates_the_archive_directory`, `test_writer_still_refuses_an_archive_path_that_is_a_file` |

Tests use the real `RotationOperations`, the real `AuditJournalWriter`, the real
`tools.audit_rotate.main` and the real verifier. Only two things are injected, and both
are the failure seams being tested — `_create_directory` and `_create_empty_file` are
monkeypatched to raise `OSError`; nothing about the initialization logic itself is
mocked.

No lint or type checker is configured in this repository (`requirements.txt` only; no
`pyproject.toml`, `setup.cfg`, `tox.ini` or `.flake8`, and no ruff/mypy/flake8 in
`.venv`), so the established static check is the interpreter compile:

```bash
.venv/Scripts/python.exe -m compileall -q src/audit_writer.py src/audit_rotation.py \
  tests/test_audit_archive_initialization.py
→ exit 0
```

---

## 6. Audit integrity and recovery verification

- **Chain.** After a fresh-installation rotation the new suite re-reads the manifest,
  re-verifies the declared archive with `verify_declared_archive`, checks the segment id,
  record count, bounds, both hash anchors, `first_previous_hash == "0" * 64` and that the
  new active journal verifies empty against the seal. `test_subsequent_rotation...`
  repeats this for two segments in one month.
- **Tamper detection is unchanged.** Overwriting the sealed archive is refused by the
  read-only marking (the test asserts `PermissionError`), and after explicitly clearing
  the mode bit a corrupted archive makes `verify_history` raise `IntegrityProblem` while
  **both** the archive bytes and the manifest stay exactly as written — no silent repair.
- **Crash recovery is unchanged.** Failing the active-journal creation after the seal
  still reports `Category: ACTIVE_NOT_CREATED` (exit 5), leaves the archive and its seal
  durable, and `--create-active` completes the recovery into a verified empty journal.
- **Read-only commands.** `--status` and `--dry-run` on a fresh installation create
  neither the archive directory nor the lock file; the directory listing is identical
  before and after.
- **No data was read or written outside `tmp_path`.** The real `data/audit` directory was
  never touched and no attendance, employee or biometric data was involved.

---

## 7. Remaining limitations

1. **No real-installation run.** The fresh-install scenario is proven on synthetic
   installations under `tmp_path`. No real `data/audit` installation, no container and no
   production-like filesystem was used.
2. **Filesystem coverage.** Read-only marking and directory fsync are best-effort and
   platform-dependent; on this Windows host the POSIX branch of `_fsync_directory` and the
   POSIX mode bits were not exercised. Network filesystems (NFS/SMB), ACL inheritance,
   quota exhaustion and antivirus interference were not tested.
3. **Concurrency of directory creation.** Two simultaneous initializations are tolerated
   by `exist_ok=True`, but no concurrent-creation stress test was added; rotation's call
   is inside the layout lock, writer initialization is not.
4. **Failure injection is synthetic.** Permission failure is modelled by an injected
   `OSError` at the seam, not by a genuinely unwritable directory (Windows ACLs make that
   unreliable in tests).
5. **Operator visibility only.** The new failure category `ARCHIVE_DIRECTORY_NOT_CREATED`
   is documented for the CLI; no metric, alert or log line was added.
6. **No lint/type gate exists** in the repository, so no static analysis beyond
   compilation was possible.
7. **Unrelated findings remain untouched**, in particular F-P83-02 (no database-backed
   running-server validation) and the Phase 6 F1–F7 items; their disposition is unchanged.
8. **Not a production-readiness claim.** This task repairs one initialization defect and
   verifies it offline.

---

## 8. Final Git status

**Preflight (start of this task):** `main` @
`b3dd2cb7d33de61b2631a33f1c80a0d947a58d97`, with the ten Task 01 paths **staged** and the
index holding them; 0 unstaged, 0 untracked beyond that.

**During this task the owner committed that staged work** as
`aa000b2794aa7ed1ce798610c6bf1c33871c9d0f` — *"Implement CSRF protection for user
mutations with trusted origin validation"* (10 files, +1,778/−71, including the P8.5 and
P8.6 Task 01 reports). That commit was made by the owner, not by this task: no staging,
commit, push, reset, checkout, stash or clean was performed here at any point.

**Final status (HEAD `aa000b2…`, 0 staged):**

```
 M CHANGELOG.md
 M docs/AUDIT_JOURNAL_DESIGN.md
 M docs/CONFIGURATION_AND_LIMITATIONS.md
 M docs/OPERATIONS_RUNBOOK.md
 M docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md
 M src/audit_rotation.py
 M src/audit_writer.py
?? docs/P8_6_TASK_02_AUDIT_ARCHIVE_REMEDIATION_REPORT.md
?? tests/test_audit_archive_initialization.py
```

Every entry above is Task 02 work. The Task 01 files, the P8.5 report and the P8.6 Task 01
report (with its addendum) are now part of `aa000b2…` and were not modified by this task.
Ignored paths (`.venv/`, `.env`, `.pytest_cache/`, `frontend/node_modules/`, `data/logs/`,
`data/employees/`, `data/embeddings/`, `data/face_samples/`) are unchanged and were not
read or written.

---

## 9. Recommendation for F-P83-01

**Recommend closure of F-P83-01 (Medium) after owner review of this report.**

Grounds: the defect is reproduced deterministically, the cause is identified in both
components that lacked the responsibility, the fix creates only an empty directory in a
verified state, failure is fail-closed with a stable category and no state change, the
fresh-installation path is now covered end to end by 14 tests, and the whole audit suite
plus the complete backend suite pass.

F-P83-01 has **not** been closed in the ledger by this task. Its status there and in
`docs/CONFIGURATION_AND_LIMITATIONS.md` remains OPEN until the owner records the decision.

---

**P8.6 TASK 02 — IMPLEMENTATION COMPLETE — PENDING OWNER REVIEW**
