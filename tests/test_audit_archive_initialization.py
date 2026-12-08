"""F-P83-01: audit ``archive/`` initialization (P8.6 Task 02).

The failure these tests pin: the test fixture in ``tests/audit_support.py``
always created ``archive/``, so a *fresh* installation (audit directory and
active journal only) was never exercised end to end. Rotation then failed at
``os.replace`` with ``Category: UNAVAILABLE`` because the destination directory
did not exist.

Every installation here is synthetic and lives under ``tmp_path``; the real
``data/audit`` directory is never read or written, and no real audit, employee
or biometric data is involved.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

import pytest

import src.audit_rotation as rotation_module
import src.audit_writer as writer_module
import tools.audit_rotate as cli
from src.audit_archive import (
    IntegrityProblem,
    verify_active_journal,
    verify_declared_archive,
    verify_history,
)
from src.audit_layout import AuditLayout
from src.audit_rotation import RotationOperations, RotationUnavailableError
from src.audit_schema import (
    AuditAction,
    AuditOutcome,
    AuditReasonCode,
    AuditSource,
    parse_timestamp,
)
from src.audit_writer import (
    AuditJournalUnavailableError,
    AuditJournalWriter,
    WriterState,
)
from tests.audit_support import audit_id, install_events

FIXED = parse_timestamp("2026-11-20T09:00:00.000000Z")


def _clock():
    return FIXED


def _fresh_layout(root: Path, count: int = 3) -> AuditLayout:
    """A journal-only installation whose ``archive/`` directory is absent."""
    install_events(
        root, segments=[], active=("2026-11-001", count), manifest=False
    )
    layout = AuditLayout.for_directory(root / "audit")
    shutil.rmtree(layout.archive_directory)
    assert not layout.archive_directory.exists()
    assert not layout.manifest.exists()
    return layout


def _operations(root: Path) -> RotationOperations:
    return RotationOperations(
        AuditLayout.for_directory(root / "audit"), clock=_clock
    )


def _run(capsys, *args: str) -> tuple[int, str]:
    code = cli.main(list(args))
    captured = capsys.readouterr()
    return code, captured.out + captured.err


# ---------------------------------------------------------------------------
# 1-4: fresh installation, first rotation, contents, subsequent rotation
# ---------------------------------------------------------------------------


def test_first_rotation_creates_the_missing_archive_directory(
    tmp_path: Path,
) -> None:
    layout = _fresh_layout(tmp_path, 3)
    original = layout.journal.read_bytes()

    plan = _operations(tmp_path).rotate()

    assert layout.archive_directory.is_dir()
    assert plan.segment_id == "2026-11-001"
    assert plan.record_count == 3
    assert plan.first_global_sequence == 1
    assert plan.last_global_sequence == 3
    assert plan.archive_reference == "archive/audit-1-3.jsonl"

    archive = layout.archive_path(1, 3)
    assert archive.read_bytes() == original
    assert layout.journal.read_bytes() == b""
    assert layout.manifest.is_file()


def test_first_rotation_records_a_verifiable_manifest_entry(
    tmp_path: Path,
) -> None:
    layout = _fresh_layout(tmp_path, 2)
    _operations(tmp_path).rotate()

    history = verify_history(layout)
    assert len(history.manifest_entries) == 1
    entry = history.manifest_entries[0]
    assert entry.segment_file == "archive/audit-1-2.jsonl"
    assert entry.first_global_sequence == 1
    assert entry.last_global_sequence == 2
    assert entry.first_previous_hash == "0" * 64

    summary = verify_declared_archive(entry, layout)
    assert summary.segment_id == "2026-11-001"
    assert summary.record_count == 2
    # Segment sequence starts at 1 and the chain is intact.
    assert summary.first_global_sequence == 1
    assert summary.last_record_hash == entry.last_record_hash

    active = verify_active_journal(layout, history)
    assert active.exists and active.is_empty


def test_cli_rotation_succeeds_on_a_fresh_installation(
    tmp_path: Path, capsys
) -> None:
    layout = _fresh_layout(tmp_path, 2)

    code, output = _run(capsys, "--audit-dir", str(layout.directory))

    assert code == cli.EXIT_OK
    assert "Audit rotation: SEALED" in output
    assert "Archive: archive/audit-1-2.jsonl" in output
    assert "Next segment: 2026-11-002" in output
    assert layout.archive_path(1, 2).is_file()
    assert "UNAVAILABLE" not in output


def test_subsequent_rotation_uses_the_initialized_directory(
    tmp_path: Path,
) -> None:
    layout = _fresh_layout(tmp_path, 1)
    operations = _operations(tmp_path)
    first = operations.rotate()
    assert first.next_segment_id == "2026-11-002"

    writer = AuditJournalWriter(layout.journal, clock=_clock)
    event = writer.append(
        action=AuditAction.AUTH_LOGIN,
        outcome=AuditOutcome.SUCCESS,
        reason_code=AuditReasonCode.OK,
        source=AuditSource.SYSTEM,
        timestamp=FIXED,
        audit_id=audit_id(77),
    )
    assert event.sequence == 2
    assert event.segment_id == "2026-11-002"

    operations.rotate()

    history = verify_history(layout)
    assert history.sealed_segment_ids == ("2026-11-001", "2026-11-002")
    assert [segment.record_count for segment in history.segments] == [1, 1]
    assert layout.archive_path(2, 2).is_file()


# ---------------------------------------------------------------------------
# 5: chain verification of the created installation
# ---------------------------------------------------------------------------


def test_the_created_installation_verifies_and_is_not_repaired(
    tmp_path: Path,
) -> None:
    layout = _fresh_layout(tmp_path, 2)
    _operations(tmp_path).rotate()
    archive = layout.archive_path(1, 2)
    manifest_before = layout.manifest.read_bytes()
    tampered = b'{"broken":1}\n'

    # Sealing still marks the archive read-only, so a plain overwrite fails.
    with pytest.raises(PermissionError):
        archive.write_bytes(tampered)

    os.chmod(archive, 0o600)
    archive.write_bytes(tampered)

    with pytest.raises(IntegrityProblem):
        verify_history(layout)

    # No silent repair, rollback or rewrite of either file.
    assert archive.read_bytes() == tampered
    assert layout.manifest.read_bytes() == manifest_before


# ---------------------------------------------------------------------------
# 6: an existing archive directory is reused, never replaced
# ---------------------------------------------------------------------------


def test_existing_archive_directory_is_reused(tmp_path: Path) -> None:
    install_events(
        tmp_path, segments=[], active=("2026-11-001", 2), manifest=False
    )
    layout = AuditLayout.for_directory(tmp_path / "audit")
    assert layout.archive_directory.is_dir()
    before = layout.archive_directory.stat()

    _operations(tmp_path).rotate()

    after = layout.archive_directory.stat()
    assert (after.st_dev, after.st_ino) == (before.st_dev, before.st_ino)
    assert layout.archive_path(1, 2).is_file()
    assert len(verify_history(layout).sealed_segment_ids) == 1


# ---------------------------------------------------------------------------
# Read-only commands must not initialize anything
# ---------------------------------------------------------------------------


def test_status_and_dry_run_do_not_create_the_archive_directory(
    tmp_path: Path, capsys
) -> None:
    layout = _fresh_layout(tmp_path, 2)
    before = sorted(path.name for path in layout.directory.iterdir())

    code, output = _run(capsys, "--status", "--audit-dir", str(layout.directory))
    assert code == cli.EXIT_OK
    assert "Active records: 2" in output

    code, output = _run(capsys, "--dry-run", "--audit-dir", str(layout.directory))
    assert code == cli.EXIT_OK
    assert "Archive target: archive/audit-1-2.jsonl" in output

    assert not layout.archive_directory.exists()
    assert sorted(path.name for path in layout.directory.iterdir()) == before


# ---------------------------------------------------------------------------
# 7: a missing parent directory is not silently recreated
# ---------------------------------------------------------------------------


def test_missing_audit_directory_is_still_unavailable(
    tmp_path: Path, capsys
) -> None:
    target = tmp_path / "absent" / "audit"

    code, output = _run(capsys, "--audit-dir", str(target))

    assert code == cli.EXIT_UNAVAILABLE
    assert "Audit operation: FAIL" in output
    assert not target.exists()
    assert not target.parent.exists()


# ---------------------------------------------------------------------------
# 8: filesystem failure during initialization
# ---------------------------------------------------------------------------


def test_archive_directory_creation_failure_fails_closed(
    tmp_path: Path, capsys, monkeypatch: pytest.MonkeyPatch
) -> None:
    layout = _fresh_layout(tmp_path, 2)
    journal_before = layout.journal.read_bytes()

    def refuse(directory: Path) -> None:
        raise OSError("directory creation refused")

    monkeypatch.setattr(rotation_module, "_create_directory", refuse)

    code, output = _run(capsys, "--audit-dir", str(layout.directory))

    assert code == cli.EXIT_UNAVAILABLE
    assert "Category: ARCHIVE_DIRECTORY_NOT_CREATED" in output
    assert "directory creation refused" not in output

    # Nothing changed: journal intact, no archive, no manifest, no seal. The
    # rotation lock file remains, as it does after any real rotation attempt.
    assert layout.journal.read_bytes() == journal_before
    assert not layout.archive_directory.exists()
    assert not layout.manifest.exists()
    assert sorted(path.name for path in layout.directory.iterdir()) == [
        ".rotation.lock",
        "audit.jsonl",
    ]


def test_rotation_raises_unavailable_with_a_stable_category(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _fresh_layout(tmp_path, 2)

    def refuse(directory: Path) -> None:
        raise OSError("denied")

    monkeypatch.setattr(rotation_module, "_create_directory", refuse)

    with pytest.raises(RotationUnavailableError) as raised:
        _operations(tmp_path).rotate()
    assert raised.value.category == "ARCHIVE_DIRECTORY_NOT_CREATED"
    assert "denied" not in str(raised.value)


# ---------------------------------------------------------------------------
# 9: an interrupted rotation after initialization stays recoverable
# ---------------------------------------------------------------------------


def test_interrupted_rotation_after_initialization_is_recoverable(
    tmp_path: Path, capsys, monkeypatch: pytest.MonkeyPatch
) -> None:
    layout = _fresh_layout(tmp_path, 2)

    def refuse(path: Path) -> None:
        raise OSError("active creation refused")

    monkeypatch.setattr(rotation_module, "_create_empty_file", refuse)

    code, output = _run(capsys, "--audit-dir", str(layout.directory))
    assert code == cli.EXIT_RECOVERY_REQUIRED
    assert "Category: ACTIVE_NOT_CREATED" in output

    # The seal and the archive are durable; only the active journal is missing.
    assert layout.archive_directory.is_dir()
    assert layout.archive_path(1, 2).is_file()
    history = verify_history(layout)
    assert history.sealed_segment_ids == ("2026-11-001",)

    monkeypatch.undo()
    code, output = _run(
        capsys, "--create-active", "--audit-dir", str(layout.directory)
    )
    assert code == cli.EXIT_OK
    assert "Audit recovery: ACTIVE CREATED" in output

    active = verify_active_journal(layout, verify_history(layout))
    assert active.exists and active.is_empty


# ---------------------------------------------------------------------------
# Writer initialization owns the layout (the application-side fix)
# ---------------------------------------------------------------------------


def test_writer_initialization_creates_the_archive_directory(
    tmp_path: Path,
) -> None:
    layout = AuditLayout.for_directory(tmp_path / "audit")

    writer = AuditJournalWriter(layout.journal, clock=_clock)

    assert writer.state is WriterState.READY
    assert layout.directory.is_dir()
    assert layout.journal.is_file()
    assert layout.archive_directory.is_dir()
    assert list(layout.archive_directory.iterdir()) == []


def test_writer_initialization_failure_is_unavailable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    layout = AuditLayout.for_directory(tmp_path / "audit")

    def refuse(directory: Path) -> None:
        raise OSError("refused")

    monkeypatch.setattr(writer_module, "_ensure_directory", refuse)

    with pytest.raises(AuditJournalUnavailableError):
        AuditJournalWriter(layout.journal, clock=_clock)
    assert not layout.journal.exists()


def test_writer_still_refuses_an_archive_path_that_is_a_file(
    tmp_path: Path,
) -> None:
    layout = AuditLayout.for_directory(tmp_path / "audit")
    layout.directory.mkdir(parents=True)
    layout.archive_directory.write_bytes(b"not a directory")

    from src.audit_writer import AuditJournalIntegrityError

    with pytest.raises(AuditJournalIntegrityError):
        AuditJournalWriter(layout.journal, clock=_clock)
    assert not layout.journal.exists()
