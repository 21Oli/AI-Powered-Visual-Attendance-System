# P8.6 Task 06A-C — Corrective Review and Hardening of the Offline Backup CLI Foundation

**Task:** P8.6 Task 06A-C (corrective addendum to Task 06A)

**Baseline commit:** `4aec212f21ebb50e7db9f5ed0e20243e0289e0a4`

**Repository:** `21Oli/AI-Powered-Visual-Attendance-System` — branch `main`

**Date of this report:** 2026-12-10

**Status:** CORRECTIONS IMPLEMENTED AND TESTED OFFLINE — **implementation acceptance still
pending owner review**

**Scope:** stage A1a at level L1 only (`tools/db_backup.py`). No other stage, no Track B stage,
no restore, no encryption decision.

---

## 1. Task06A implementation report

Task 06A left no standalone implementation report in the repository. Its record is the owner
ledger entry of 2026-12-10 (`docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md`, "Task 06A — owner
authorization for Track A stage A1a at level L1") and the committed source and test files. This
document is therefore the narrowly scoped corrective addendum, as the task allowed. No
historical report is rewritten and no ledger entry is added.

## 2. The defects corrected

| ID | Defect | Location in the baseline |
|---|---|---|
| A | `save_manifest()` checked `path.exists()` and then called `path.write_text()`. A false result does not cover a dangling symbolic link, `write_text()` may follow a link, and a path created between the check and the open was overwritten. | `save_manifest` |
| B | `format` and `encryption_policy` were tested for set membership before their type was checked. A JSON array or object raised `TypeError` instead of `ManifestValidationError`. | `BackupManifest.__post_init__`, `_validate_encryption_record` |
| C | The redactor handled only unquoted `password=` and `sslpassword=` values, and its docstring did not state the limit of the contract. | `redact_text`, `_SECRET_PAIR` |

## 3. Correction A — exclusive manifest creation

`save_manifest()` now does four things in this order:

1. Produces the JSON text with `manifest.to_json()` **before** any file is created, so a
   serialization error leaves no file behind.
2. Refuses a symbolic link (`os.path.islink`, which does not follow the link), then an existing
   directory (`os.path.isdir`), then any other existing path (`os.path.lexists`). A dangling
   link is caught by the first test.
3. Creates the file with `os.open(..., O_WRONLY | O_CREAT | O_EXCL | O_BINARY, 0o600)` through
   the small helper `_exclusive_open()`. The exclusive flag makes the creation itself the check,
   so a path that appears after step 2 raises `FileExistsError` and becomes
   `DestinationError(... "appeared" ...)`; nothing is opened, truncated or replaced.
4. Writes the encoded bytes, flushes and calls `os.fsync()`. **Amended by §15 (Task 06A-D):** a
   write failure leaves the file this call created in place and raises `DestinationError` with
   the error type only. The version described here at Task 06A-C removed that file by pathname
   through `_discard_own_partial`; §15 records why that was unsafe and what replaced it.

The serialization contract is unchanged: sorted keys, two-space indent, a trailing newline and
UTF-8 bytes written without newline translation. The exception contract is unchanged: every
refusal is a `DestinationError`, as before.

`_exclusive_open()` exists so a test can interpose a path deterministically between the
preliminary checks and the creation.

**Limit stated, not hidden.** The exclusive creation is race-free creation of this one file. It
is not a general filesystem security guarantee: a directory entry created by another account
inside a parent directory this account does not control is outside what the function can prove.
The docstring says so.

## 4. Correction B — strict manifest type validation

- `format`: `isinstance(value, str)` is now checked before the membership test, so a list, a
  dictionary, `None`, an integer or a boolean raises `ManifestValidationError`.
- `encryption_policy`: the same type test now runs before the `'A'`/`'B'` membership test. `None`
  still means "no policy recorded" and stays valid; the record coherence rules of §7.3 are
  unchanged.
- The other manifest fields were inspected for the same class of defect. `server_version`,
  `client_version`, `database`, `host`, `label`, `created_at`, `schema_version`, `port`,
  `artifacts` and the three artifact fields already test the type before they use the value, and
  booleans are already refused where an integer is required. No further defect was found, so no
  other field was changed.

No allowed value was removed, no encryption policy was inferred, no default was added, and the
unresolved encryption decision (§15 items 1 and 2) is untouched.

## 5. Correction C — defined and tested redaction contract

`redact_text()` now handles exactly three shapes, and its docstring lists only these:

| Shape | Example | Result |
|---|---|---|
| URI user information | `postgresql://user:secret@host` | `postgresql://***@host` |
| `password=` pair, unquoted | `password=secret` | `password=***` |
| `password=` pair, single- or double-quoted (spaces allowed) | `password='two words'` | `password=***` |
| `sslpassword=` pair, in the same three value forms | `sslpassword="two words"` | `sslpassword=***` |

The two labels are the libpq conninfo fields the design names in §7.2, so no label was invented.
The key is matched case-insensitively and its original spelling is kept in the output. The
masking of an unquoted value still ends at whitespace or `;`.

**Limits recorded in the docstring and in a test:** the helper is a display guard, not a secret
scanner. It does not detect an unlabelled token, an API key, a value carried by an environment
variable such as `PGPASSWORD`, or any other credential shape, and no claim is made that it
does. `sanitize_exception()` is unchanged and still removes each supplied secret before the
generic redaction runs.

## 6. Exit-code contract

§11 was read and compared with the implementation. All ten codes keep their documented meanings,
`EXIT_CODES` holds exactly ten entries, and the A1a/L1 entry point still fails closed with exit 2
when a real backup is requested: it contacts no database, starts no subprocess and creates no
artifact. **No inconsistency with §11 was found, so no exit-code behaviour and no code value was
changed.**

## 7. Regression tests added

`tests/test_db_backup_cli.py` gained 21 cases (77 collected before this task, 98 now); 19 of
them pass on this host and 2 of them skip because a symbolic link cannot be created here:

| Area | Cases |
|---|---|
| Exclusive creation | new manifest created with the exact serialized bytes and no CRLF; no temporary file left; existing regular file refused and unchanged; existing empty file refused and still empty; existing directory refused; dangling symlink refused without writing through it; symlink to an existing file leaves the target unchanged; a path that appears after the check is refused; the creation passes `O_CREAT | O_EXCL` |
| Type validation | `format` valid, invalid string, list, dictionary, `None`, integer, boolean; `encryption_policy` valid `A`/`B`, invalid string, list, dictionary, integer, boolean; malformed values arriving through `from_dict` raise `ManifestValidationError`; an absent policy stays valid |
| Redaction | quoted value with spaces (both quote styles); quoted value with `;` and `=` inside; the three supported spellings; a URI without user information is unchanged; ordinary text is unchanged; the unlabelled-token limitation is stated by a test; the supplied synthetic secret stays hidden |

`test_symlink_refusal_branch_without_a_real_link` covers the refusal branch on a host that cannot
create a link. It is not evidence about real link behaviour.

## 8. Verification (measured on this host)

Environment: Windows (`os.name == "nt"`), Git Bash, CPython 3.14.7 in the project virtual
environment `.venv`. No Linux, macOS, POSIX or production filesystem behaviour was tested.

| Step | Command | Result |
|---|---|---|
| Compile | `.venv/Scripts/python.exe -m py_compile tools/db_backup.py tests/test_db_backup_cli.py` | exit 0 |
| Focused tests | `.venv/Scripts/python.exe -m pytest tests/test_db_backup_cli.py -q` | **95 passed, 3 skipped**, exit 0, 1.39 s |
| Full suite | `.venv/Scripts/python.exe -m pytest -q` | **4558 passed, 46 skipped**, exit 0, 253.53 s |

The three skipped cases are the three symbolic-link cases in the focused file. This host refuses
symlink creation with `OSError [WinError 1314] A required privilege is not held by the client`.
**They did not run and are not counted as passed.** The symlink refusals themselves are
therefore unverified on this host.

Full-suite arithmetic: the committed baseline was 4539 passed and 44 skipped; this task adds 19
passing cases and 2 skipped symlink cases, which gives 4558 and 46.

## 9. Static safety inspection

- Forbidden-token scan over `tools/db_backup.py` (`pg_dump`, `pg_restore`, `psql`, `psycopg`,
  `subprocess`, `Popen`, `socket`, `connect(`, `ATTENDANCE_DATABASE_URL`,
  `ATTENDANCE_TEST_DATABASE_URL`, `.env`, `load_dotenv`): every match is prose inside a
  docstring or an operator message. No executable statement uses one.
- Imports: `argparse`, `hashlib`, `json`, `os`, `re`, `sys`, `dataclasses`, `datetime`,
  `pathlib`, `typing`. No database driver, no subprocess module, no network module.
- Import side effects: the test `test_import_has_no_side_effects` imports the module in a fresh
  interpreter and prints `IMPORT_OK A1a L1`; it passed.
- No `backups/` directory, no `.incomplete-*` directory and no new `manifest.json` exists in the
  project tree after the run. `tools/db_restore.py` does not exist.
- No restore code, no encryption code or mechanism selection, no ACL or permission-policy code.
- The CLI still refuses a real backup at A1a/L1 with exit 2 and a message that names the stage
  boundary; that refusal is a stage boundary, not an authorization verdict.

## 10. Safety confirmations

- No database connection was made; no PostgreSQL server was contacted.
- No `pg_dump`, `pg_restore`, `psql` or other subprocess was started.
- No real credential, DSN, `.env` value, employee record, attendance record or audit record was
  read. All test values are synthetic.
- No real backup artifact and no real manifest was created. Every file write in the tests happens
  in a `pytest` temporary directory the test owns.
- No restore functionality and no `tools/db_restore.py`.
- No encryption mechanism was implemented or selected. **R-07 remains OPEN.**
- No owner decision was changed, no finding was closed, and no implementation acceptance is
  recorded. Task 06A and this addendum stay pending owner review.
- The implementation remains **A1a / L1 only**: offline, synthetic-only, no retained artifact.

## 11. Git state

- Working tree at the end of this task: `tools/db_backup.py` and `tests/test_db_backup_cli.py`
  modified, plus this new report file. Nothing else changed.
- Staging area: empty. No commit, no push, no amend, no reset, no rebase, no history change.
- The owner handles every push.

## 12. Proposed design wording — not applied

The design contains no statement about how the manifest file is created, so no statement in it is
false after this correction. No design edit is needed. If the owner wants the behaviour recorded
in the design, the exact proposed addition to §7.3, after the "A record is not proof" bullet, is:

> - **Exclusive creation.** The manifest file is created exclusively: an existing file, directory
>   or symbolic link is refused, and a path that appears after the check is refused rather than
>   opened. Nothing is truncated, followed or replaced.

This wording is a factual description of the implemented behaviour. It is not applied here,
because no authorization or status statement in the design needs to change for it.

## 13. Remaining limitations

1. **Symbolic-link refusals are unverified on this host.** The three symlink cases skip because
   the account cannot create a link (`WinError 1314`). They must be run on a host that can, or
   with the privilege granted, before a platform claim is made.
2. **No POSIX verification.** Exclusive creation is expected to behave the same on POSIX, but it
   was not run there.
3. **One file, not a directory.** The exclusive creation covers the manifest file only. The
   publication of a whole backup directory stays a later stage (§7.5.2).
4. **Redaction is not secret detection.** Unlabelled values, API keys, environment-variable
   values and arbitrary credential strings are not detected.
5. **No directory-fsync claim.** The file is flushed and `fsync`ed; durability of the directory
   entry after a crash is not claimed or tested.
6. **Manifest write failures** are mapped to `DestinationError` with the error type only, and the
   incomplete file is **not** removed (§15). The failure is injected with a monkeypatched
   `os.fsync` or `os.fdopen`; no real disk-full or permission failure is forced. After a real
   failure a partial manifest can remain at the destination, and an operator must inspect it
   before doing anything with it.
7. **R-07 stays OPEN**, encryption Option A/B stays unresolved, and A1a/L1 remains the only
   authorized stage. All later Track A stages and all Track B stages remain unauthorized.
8. **No portable identity-safe deletion was found** for the failure path, so no deletion is done
   (§15.2, §15.3). A real concurrent replacement was not exercised; the race is simulated.

## 14. Task06A-C status

(Corrected after Task 06A-D; the current status is in §15.9. The implementation was verified in
Task 06A-F, and owner acceptance is still pending after the Task 06A-G correction — see
`docs/P8_6_TASK_06A_F_FINAL_VERIFICATION_REPORT.md`.)


**PASS WITH FINDINGS — READY FOR OWNER REVIEW**

The findings are the limitations in §13, of which item 1 (unrun symlink cases) and item 2 (no
POSIX run) are the ones the owner must weigh. This report does not accept the implementation.

---

## 15. Task06A-D — final cleanup-safety correction (2026-12-10)

**Corrects:** commit `713db3c0a86627faa9156069a0615fd79d7d3c3f` (Task 06A-C).

**Scope:** stage A1a / level L1 only, offline, synthetic-only. No database, no subprocess, no
credential, no real artifact, no restore, no encryption decision, no later stage.

### 15.1 The defect

Task 06A-C cleaned up after a failed write with:

```python
def _discard_own_partial(target: Path) -> None:
    try:
        os.unlink(target)
    except OSError:
        pass
```

`os.unlink(target)` acts on a **pathname**, not on the file this call created. The order of
possible events is:

1. This call creates the manifest exclusively.
2. The call writes, flushes or calls `os.fsync()`, and one of them fails.
3. Another actor removes or renames the created file.
4. Another actor creates a different file at the same pathname.
5. Cleanup unlinks the pathname and destroys the other actor's file.

The fact that this call created a file at that name earlier proves nothing about what the name
refers to at cleanup time. The quiet `except OSError: pass` also hid every cleanup failure.

### 15.2 Why pathname-only deletion is unsafe — and what was rejected

- **Creation does not confer ownership of the name.** `O_EXCL` proves the name was free at
  creation. It does not make the name refer to this file later.
- **`stat()`/`lstat()` then `unlink()` was rejected.** That is the same check-then-act shape one
  step further along: the actor can replace the file between the check and the unlink. It looks
  like an ownership test but is not one.
- **No handle-based delete exists in the API used here.** `os.unlink`, `os.remove` and
  `Path.unlink` all take a path. This module imports `os`, `pathlib` and the rest of the standard
  library only, and no call in it deletes "this file object", so no portable identity-safe delete
  could be demonstrated.
- **A platform-specific delete was rejected.** A Windows-only or POSIX-only mechanism would have
  to be justified and tested on the platform it claims. Only Windows was available here (§15.6).

### 15.3 The chosen strategy: keep the file, never delete by pathname

`_discard_own_partial()` is **removed**. On a write, flush or `fsync` failure the code now:

1. lets the `with handle:` block close the descriptor (the descriptor-to-stream failure step
   attempts `os.close(descriptor)` and catches `OSError`, so this is a best-effort close and
   closure is not guaranteed if that close call itself fails);
2. deletes nothing;
3. raises `DestinationError` naming only the exception type and stating that a partial manifest
   may remain and is **not** removed, because deleting by pathname could delete a different file
   that another process placed there.

The same rule holds in the descriptor-to-stream path, whose message says that an empty or partial
manifest file may remain. The priority is explicit: protecting another process's file is more
important than removing this call's incomplete file.

### 15.4 Can a partial manifest remain? Yes — and the error says so

After a failed write, the incomplete file stays at the destination path. Nothing in the tool
removes it. Its final state is uncertain, so the error states a partial manifest may remain. No
message claims that cleanup succeeded, and no message claims an unconfirmed publication outcome:
this operation writes one synthetic manifest file, and it is not backup-directory publication.
The public exception contract is unchanged (`DestinationError`), no filesystem path is copied into
a message, and no exit code was added or changed: the §11 table still has exactly ten codes.

### 15.5 Regression tests added (6 new cases)

| Case | What it proves |
|---|---|
| `test_write_failure_leaves_the_partial_file_and_says_so` | After a failed `fsync` the file is still there, the message names `OSError`, says "may remain" and "is not removed", never says "was removed", and contains no filesystem path |
| `test_write_failure_does_not_unlink_any_pathname` | With `os.unlink` replaced by a trap, the failure path still completes as `DestinationError` and the trap is never called |
| `test_a_replacement_file_at_the_path_survives_a_write_failure` | The write/flush/`fsync` race: the created file is removed and replaced, the write then fails through a sink that is not the manifest name, and the replacement is byte-identical afterwards |
| `test_a_replacement_file_at_the_path_survives_a_fdopen_failure` | The descriptor-to-stream race: the failure step closes the file, an actor removes it and writes a different file at the same pathname, and the replacement survives unchanged |
| `test_fdopen_failure_keeps_the_file_and_does_not_delete_it` | The plain descriptor-to-stream failure keeps the created file (empty here) and reports that a file may remain |
| `test_no_pathname_cleanup_remains_in_the_module` | The executable source contains `_discard_own_partial`, `unlink` and `.remove(` nowhere |

All six are deterministic. They use `monkeypatch` and test-owned temporary directories, with no
sleep, no timing window, no second process and no real artifact.

**One measured platform fact shaped these tests.** On this host Windows refuses to remove or rename
a file that this process still holds open, and also refuses to rename a directory that contains
one: `PermissionError [WinError 5] Access is denied`, reproduced by a separate probe outside the
project. An actor therefore cannot act while the handle is open. The two race tests act at the two
points where this implementation has already closed its own descriptor, which is the only point
where the substitution is possible here. The race is **simulated**, not observed between real
processes; that remains unverified (§15.7).

### 15.6 Verification (measured on this host)

Environment: Windows (`os.name == "nt"`), Git Bash, CPython 3.14.7 in `.venv`.

| Step | Command | Result |
|---|---|---|
| Compile | `.venv/Scripts/python.exe -m py_compile tools/db_backup.py tests/test_db_backup_cli.py` | exit 0 |
| Focused tests | `.venv/Scripts/python.exe -m pytest tests/test_db_backup_cli.py -q` | **101 passed, 3 skipped**, exit 0, 25.10 s |
| Full suite | `.venv/Scripts/python.exe -m pytest -q` | see §15.6a |

Counts are read from the test output, not inferred. The focused file now collects 104 cases (98
before this correction, plus these 6). The 3 skips are the unchanged symbolic-link cases: this
account cannot create a link (`WinError 1314`). They did not run and are not counted as passed.

### 15.6a Full-suite result

`.venv/Scripts/python.exe -m pytest -q` — **4564 passed, 46 skipped**, exit 0, 541.16 s
(9 min 01 s). The Task 06A-C full run was 4558 passed and 46 skipped; this correction adds exactly
the 6 new passing cases and no skip. The run was slower than the 253.53 s recorded at Task 06A-C
on the same host; the reason was not investigated and no speed claim is made either way.

### 15.7 Platforms tested and guarantees that stay unverified

- Tested: Windows only, one filesystem (the default volume under `%TEMP%`).
- Not tested: POSIX, macOS, network filesystems, other Windows volumes or filesystem types.
- Unverified: that a real second process replacing the path at the exact moment between creation
  and failure behaves as simulated; that no partial file is left on every filesystem; whether
  POSIX behaves the same; directory-entry durability after a crash.
- Unverified on this host: every symbolic-link refusal (the 3 skipped cases).

### 15.8 Statements in this document that were corrected

- §3 step 4 said a write failure removes the file and named `_discard_own_partial`. It now records
  the corrected behaviour and points to this section.
- §13 item 6 said only that failures map to `DestinationError`. It now also records that the file
  is kept and that a partial manifest can remain. Item 8 was added for the unverified race.
- The Task 06A-C error text "the incomplete file was removed" was false in the race case and is
  replaced. No historical fact, count or finding was rewritten, and §14 keeps its Task 06A-C
  heading and status.

### 15.9 Task06A-D status

**CORRECTIONS IMPLEMENTED AND TESTED OFFLINE — PASS WITH FINDINGS — READY FOR OWNER REVIEW**
(That was the status at Task 06A-D. **Task 06A-F** then verified the implementation against the
A1a/L1 scope on 2026-12-10 and recorded those findings. **Owner acceptance is pending:** the
Task 06A-G correction of 2026-12-11 records that the earlier acceptance wording does not
establish owner acceptance. See `docs/PHASE_OWNER_ACCEPTANCE_LEDGER.md` and
`docs/P8_6_TASK_06A_F_FINAL_VERIFICATION_REPORT.md`.)

The findings are §15.7 plus the §13 limitations. No implementation acceptance is recorded, no
finding is closed in the owner-acceptance ledger, **R-07 stays OPEN**, and A1a/L1 remains the only
authorized stage. No Git staging, commit or push was made.
