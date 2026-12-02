"""P8.3 area E: synthetic attendance and audit persistence validation.

Everything is synthetic and disposable under ``tmp/p8_3/synthetic``. The real
``data/`` directory, real biometric data, PostgreSQL and the camera are never
touched.

Exercised real components (no doubles):
  * ``src.attendance_store.AttendanceEventStore`` (append-only, fsync, torn
    tail repair, corruption refusal)
  * ``src.attendance_recovery.make_journal_open_session_lookup`` (journal-backed
    latest-event read)
  * ``src.audit_writer.AuditJournalWriter`` (chain, fsync, contention/poisoning)
  * ``tools.audit_rotate`` (seal + manifest authority; real CLI)
  * ``tools.audit_verify`` (read-only chain verification; real CLI)
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SNAPSHOT = BASE / "snapshot"
ROOT = BASE / "synthetic"
DATA = ROOT / "data"
AUDIT = ROOT / "audit"
WORK = ROOT / "work"

sys.path.insert(0, str(SNAPSHOT))

from src.attendance import AttendanceEvent, EventType  # noqa: E402
from src.attendance_recovery import make_journal_open_session_lookup  # noqa: E402
from src.attendance_store import (  # noqa: E402
    AttendanceEventStore,
    CorruptAttendanceJournalError,
)
from src.audit_schema import (  # noqa: E402
    AuditAction,
    AuditOutcome,
    AuditReasonCode,
    AuditSource,
)
from tools.audit_verify import EXIT_OK, verify_journal  # noqa: E402
from src.audit_writer import (  # noqa: E402
    AuditJournalContendedError,
    AuditJournalPoisonedError,
    AuditJournalUnavailableError,
    AuditJournalWriter,
    WriterState,
)
from src.config import AppSettings  # noqa: E402

BASE_TIME = datetime(2026, 12, 2, 9, 0, 0, tzinfo=UTC)
CHECKS: list[dict[str, object]] = []


def force_rmtree(path: Path) -> None:
    """Remove a tree even when rotation marked archives read-only (Windows)."""
    def _onerror(func, target, _exc):
        try:
            os.chmod(target, 0o666)
            func(target)
        except OSError:
            raise
    shutil.rmtree(path, onerror=_onerror)


def check(name: str, passed: bool, detail: object = None) -> None:
    CHECKS.append({"check": name, "passed": bool(passed), "detail": detail})
    print(f"[{'PASS' if passed else 'FAIL'}] {name}" + (f" :: {detail}" if detail is not None else ""))


def child_env() -> dict[str, str]:
    env = {k: v for k, v in os.environ.items()}
    for key in (
        "ATTENDANCE_DATABASE_URL",
        "ATTENDANCE_TEST_DATABASE_URL",
        "ATTENDANCE_TIER2_OPT_IN",
    ):
        env.pop(key, None)
    env["PYTHON_DOTENV_DISABLED"] = "1"
    env["PYTHONPATH"] = str(SNAPSHOT)
    return env


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, *args],
        cwd=str(SNAPSHOT),
        env=child_env(),
        capture_output=True,
        text=True,
        timeout=180,
    )


def attendance_event(index: int, employee: str, kind: EventType) -> AttendanceEvent:
    return AttendanceEvent(
        event_id=f"synth-event-{index:04d}",
        employee_id=employee,
        event_type=kind,
        occurred_at=BASE_TIME + timedelta(minutes=index),
    )


def main() -> int:
    if ROOT.exists():
        force_rmtree(ROOT)
    DATA.mkdir(parents=True)
    AUDIT.mkdir(parents=True)
    WORK.mkdir(parents=True)

    settings = AppSettings(data_dir=DATA, app_env="testing")
    store = AttendanceEventStore(settings)
    journal = store.journal_path
    print(f"attendance journal: {journal}")

    # -- E1/E2: synthetic creation + append-only -------------------------
    events = [
        attendance_event(1, "SYNTH-EMP-001", EventType.CHECK_IN),
        attendance_event(2, "SYNTH-EMP-001", EventType.CHECK_OUT),
        attendance_event(3, "SYNTH-EMP-002", EventType.CHECK_IN),
    ]
    prefix = b""
    append_only = True
    for event in events:
        store.append(event)
        current = journal.read_bytes()
        if not current.startswith(prefix) or current == prefix:
            append_only = False
        prefix = current
    check("attendance append-only prefix preserved across 3 appends", append_only,
          f"bytes={len(prefix)}")
    check("attendance journal exists with 3 newline-terminated lines",
          journal.read_bytes().count(b"\n") == 3 and journal.read_bytes().endswith(b"\n"))

    load = store.load_events()
    check("attendance load returns the 3 events in append order",
          [e.event_id for e in load.events] == [e.event_id for e in events]
          and not load.incomplete_trailing_record)

    lookup = make_journal_open_session_lookup(store)
    check("journal-backed open-session lookup follows latest event",
          lookup("SYNTH-EMP-001") is False and lookup("SYNTH-EMP-002") is True
          and lookup("SYNTH-EMP-404") is False)

    # -- E5: torn tail is visible, then repaired by the next append ------
    with journal.open("ab") as handle:
        handle.write(b'{"schema_version":1,"event_id":"synth-torn"')
    torn = store.load_events()
    check("torn tail excluded and reported (incomplete_trailing_record)",
          len(torn.events) == 3 and torn.incomplete_trailing_record is True,
          f"events={len(torn.events)}")
    event4 = attendance_event(4, "SYNTH-EMP-002", EventType.CHECK_OUT)
    store.append(event4)
    repaired = store.load_events()
    lines = [ln for ln in journal.read_bytes().split(b"\n") if ln.strip()]
    check("append after torn tail repairs the fragment and keeps 4 valid records",
          len(repaired.events) == 4 and not repaired.incomplete_trailing_record
          and len(lines) == 4 and journal.read_bytes().endswith(b"\n"),
          f"events={len(repaired.events)} lines={len(lines)}")

    # -- E8: corruption detection (on a copy) ---------------------------
    corrupt_dir = WORK / "corrupt_attendance"
    shutil.copytree(DATA, corrupt_dir)
    corrupt_journal = corrupt_dir / "attendance" / "events.jsonl"
    raw_lines = corrupt_journal.read_bytes().split(b"\n")
    raw_lines[1] = raw_lines[1].replace(b'"check_out"', b'"check_sideways"')
    corrupt_journal.write_bytes(b"\n".join(raw_lines))
    corrupt_settings = AppSettings(data_dir=corrupt_dir, app_env="testing")
    try:
        AttendanceEventStore(corrupt_settings).load_events()
        corruption_refused = False
        corruption_detail = "load unexpectedly succeeded"
    except CorruptAttendanceJournalError as exc:
        corruption_refused = True
        corruption_detail = f"{type(exc).__name__} line={getattr(exc, 'line', None)}"
    check("corrupt attendance record refused with typed error", corruption_refused,
          corruption_detail)

    # -- E3/E4/E6/E7: audit chain, sequence, manifest, rotation ----------
    journal_path = AUDIT / "audit.jsonl"
    writer = AuditJournalWriter(journal_path)
    check("fresh audit writer is READY", writer.state is WriterState.READY)
    appended = 0
    for index in range(3):
        writer.append(
            action=AuditAction.AUTH_LOGIN,
            outcome=AuditOutcome.SUCCESS,
            reason_code=AuditReasonCode.OK,
            source=AuditSource.SYSTEM,
            timestamp=BASE_TIME + timedelta(seconds=index),
        )
        appended += 1
    check("3 synthetic audit records appended", appended == 3 and writer.last_sequence == 3,
          f"last_sequence={writer.last_sequence}")
    summary = verify_journal(journal_path)
    check("audit chain verifies before rotation",
          summary.record_count == 3 and summary.manifest_entries == 0,
          f"records={summary.record_count} segments={summary.segment_ids}")

    cli = run_cli("-m", "tools.audit_verify", "--journal", str(journal_path))
    check("audit_verify CLI exit 0 before rotation", cli.returncode == EXIT_OK,
          f"exit={cli.returncode}")

    rotate_dry = run_cli("-m", "tools.audit_rotate", "--journal", str(journal_path), "--dry-run")
    check("audit_rotate --dry-run verifies preconditions and changes nothing",
          rotate_dry.returncode == 0 and "DRY RUN" in rotate_dry.stdout
          and journal_path.exists())

    before_rotation = journal_path.read_bytes()
    first_attempt = run_cli("-m", "tools.audit_rotate", "--journal", str(journal_path))
    first_detail = " | ".join(first_attempt.stdout.strip().splitlines())
    check("F-P83-01 first rotation on a fresh installation fails: no archive/ "
          "directory is created by the writer or the CLI",
          first_attempt.returncode == 2 and "UNAVAILABLE" in first_attempt.stdout
          and not (AUDIT / "archive").exists(),
          {"exit": first_attempt.returncode, "detail": first_detail})
    check("failed rotation left the active journal intact and wrote no manifest",
          journal_path.read_bytes() == before_rotation
          and before_rotation.count(b"\n") == 3
          and not (AUDIT / "manifest.jsonl").exists(),
          f"bytes={len(before_rotation)}")

    # Operator workaround: the documented layout has an archive/ directory;
    # create it explicitly, then the same command seals the segment.
    (AUDIT / "archive").mkdir(parents=True, exist_ok=True)
    rotate = run_cli("-m", "tools.audit_rotate", "--journal", str(journal_path))
    sealed_ok = rotate.returncode == 0 and "SEALED" in rotate.stdout
    check("audit_rotate seals the active segment once archive/ exists (real CLI)",
          sealed_ok, rotate.stdout.strip().splitlines()[:2])
    archive_files = sorted((AUDIT / "archive").glob("audit-*.jsonl"))
    check("sealed archive exists and active journal recreated empty",
          len(archive_files) == 1 and journal_path.exists()
          and journal_path.read_bytes() == b"",
          [p.name for p in archive_files])

    after_rotate = verify_journal(journal_path)
    check("manifest authority: verification reports the sealed segment",
          after_rotate.manifest_entries == 1 and after_rotate.archived_segments == 1
          and after_rotate.record_count == 3,
          f"manifest={after_rotate.manifest_entries} archived={after_rotate.archived_segments}")

    writer2 = AuditJournalWriter(journal_path)
    check("writer adopts sealed history and continues at sequence 4",
          writer2.last_sequence == 3,
          f"last_sequence={writer2.last_sequence} segment={writer2.active_segment_id}")
    for index in (3, 4):
        writer2.append(
            action=AuditAction.AUTH_LOGOUT,
            outcome=AuditOutcome.SUCCESS,
            reason_code=AuditReasonCode.OK,
            source=AuditSource.SYSTEM,
            timestamp=BASE_TIME + timedelta(seconds=100 + index),
        )
    final_summary = verify_journal(journal_path)
    check("global sequence continuous across segments; second segment verified",
          final_summary.record_count == 5 and final_summary.last_global_sequence == 5
          and len(final_summary.segment_ids) == 2,
          f"records={final_summary.record_count} segments={final_summary.segment_ids}")
    check("segment ids follow the YYYY-MM-NNN allocation form",
          all(len(s.split("-")) == 3 and len(s.split("-")[2]) == 3
              for s in final_summary.segment_ids),
          final_summary.segment_ids)
    cli_after = run_cli("-m", "tools.audit_verify", "--journal", str(journal_path))
    check("audit_verify CLI exit 0 after rotation and continuation",
          cli_after.returncode == EXIT_OK, f"exit={cli_after.returncode}")

    # -- E9: unsafe-write refusal (unavailable path + stale writer) -----
    blocker = WORK / "not_a_directory"
    blocker.write_text("synthetic blocker", encoding="utf-8")
    try:
        AuditJournalWriter(blocker / "audit.jsonl")
        unavailable_refused = False
        unavailable_detail = "writer unexpectedly constructed"
    except AuditJournalUnavailableError as exc:
        unavailable_refused = True
        unavailable_detail = type(exc).__name__
    check("unwritable audit location refused with AuditJournalUnavailableError",
          unavailable_refused, unavailable_detail)

    stale_dir = WORK / "stale_writer"
    shutil.copytree(AUDIT, stale_dir)
    stale_path = stale_dir / "audit.jsonl"
    stale = AuditJournalWriter(stale_path)
    fresh = AuditJournalWriter(stale_path)
    fresh.append(
        action=AuditAction.AUTH_LOGIN,
        outcome=AuditOutcome.SUCCESS,
        reason_code=AuditReasonCode.OK,
        source=AuditSource.SYSTEM,
        timestamp=BASE_TIME + timedelta(seconds=500),
    )
    try:
        stale.append(
            action=AuditAction.AUTH_LOGIN,
            outcome=AuditOutcome.SUCCESS,
            reason_code=AuditReasonCode.OK,
            source=AuditSource.SYSTEM,
            timestamp=BASE_TIME + timedelta(seconds=501),
        )
        stale_refused = False
        stale_detail = "stale writer unexpectedly appended"
    except (AuditJournalContendedError, AuditJournalPoisonedError) as exc:
        stale_refused = True
        stale_detail = f"{type(exc).__name__} state={stale.state.name}"
    check("stale writer refuses to append after journal changed under it",
          stale_refused and stale.state is WriterState.POISONED, stale_detail)

    # -- fail-closed verification on damaged copies ---------------------
    missing_dir = WORK / "missing_archive"
    shutil.copytree(AUDIT, missing_dir)
    for archive in (missing_dir / "archive").glob("audit-*.jsonl"):
        archive.chmod(0o666)
        archive.unlink()
    missing = run_cli("-m", "tools.audit_verify", "--journal", str(missing_dir / "audit.jsonl"))
    check("missing declared archive fails verification (exit 1, ARCHIVE_MISSING)",
          missing.returncode == 1 and "ARCHIVE_MISSING" in missing.stdout,
          f"exit={missing.returncode}")

    tamper_dir = WORK / "tampered_chain"
    shutil.copytree(AUDIT, tamper_dir)
    tamper_archive = sorted((tamper_dir / "archive").glob("audit-*.jsonl"))[0]
    tamper_archive.chmod(0o666)
    raw_archive = tamper_archive.read_bytes()
    marker = b'"record_hash":"'
    offset = raw_archive.index(marker) + len(marker)
    original_char = raw_archive[offset:offset + 1]
    flipped = b"0" if original_char != b"0" else b"1"
    tampered = raw_archive[:offset] + flipped + raw_archive[offset + 1:]
    tamper_archive.write_bytes(tampered)
    tamper = run_cli("-m", "tools.audit_verify", "--journal", str(tamper_dir / "audit.jsonl"))
    check("tampered archived digest fails SHA-256 chain verification (exit 1)",
          tamper.returncode == 1 and ("HASH_MISMATCH" in tamper.stdout
                                      or "ARCHIVE_HASH_MISMATCH" in tamper.stdout),
          f"exit={tamper.returncode} category="
          f"{[ln for ln in tamper.stdout.splitlines() if ln.startswith('Category')]}")

    # -- record the fixture inventory -----------------------------------
    fixture = {
        "attendance_records": len(store.load_events().events),
        "audit_records": final_summary.record_count,
        "audit_segments": list(final_summary.segment_ids),
        "audit_manifest_entries": final_summary.manifest_entries,
        "audit_final_hash": final_summary.last_record_hash,
        "audit_final_manifest_hash": final_summary.final_manifest_hash,
        "finding_f_p83_01": {
            "first_rotation_exit": first_attempt.returncode,
            "first_rotation_output": first_detail,
            "workaround": "create <audit>/archive before the first rotation",
        },
        "attendance_journal": str(journal.relative_to(BASE)),
        "audit_journal": str(journal_path.relative_to(BASE)),
        "checks": CHECKS,
    }
    (BASE / "results" / "synthetic_validation.json").write_text(
        json.dumps(fixture, indent=2, sort_keys=True), encoding="utf-8"
    )
    failures = sum(1 for item in CHECKS if not item["passed"])
    print(f"\nchecks={len(CHECKS)} failures={failures}")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
