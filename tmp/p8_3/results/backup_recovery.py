"""P8.3 areas F and G: local backup, recovery and post-recovery verification.

Operates only on the disposable synthetic fixture created by
``synthetic_persistence.py``. The copy mechanism is the operator-level one
(byte-for-byte copy of the attendance journal and the audit installation:
active journal + manifest + archive), because the repository ships no backup
command; the recovery is a copy into an empty destination. Nothing claims
production or distributed backup support.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SNAPSHOT = BASE / "snapshot"
SYNTHETIC = BASE / "synthetic"
BACKUP = BASE / "backup"
RECOVERY = BASE / "recovery"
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

sys.path.insert(0, str(SNAPSHOT))

from src.attendance import AttendanceEvent, EventType  # noqa: E402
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
from tools.audit_verify import verify_journal  # noqa: E402
from src.audit_writer import AuditJournalWriter  # noqa: E402
from src.config import AppSettings  # noqa: E402


def check(name: str, passed: bool, detail: object = None) -> None:
    CHECKS.append({"check": name, "passed": bool(passed), "detail": detail})
    print(f"[{'PASS' if passed else 'FAIL'}] {name}" + (f" :: {detail}" if detail is not None else ""))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(65536), b""):
            digest.update(block)
    return digest.hexdigest()


def inventory(root: Path) -> dict[str, dict[str, object]]:
    entries: dict[str, dict[str, object]] = {}
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        entries[str(path.relative_to(root)).replace("\\", "/")] = {
            "sha256": sha256(path),
            "bytes": path.stat().st_size,
        }
    return entries


def child_env() -> dict[str, str]:
    env = {k: v for k, v in os.environ.items()}
    for key in ("ATTENDANCE_DATABASE_URL", "ATTENDANCE_TEST_DATABASE_URL",
                "ATTENDANCE_TIER2_OPT_IN"):
        env.pop(key, None)
    env["PYTHON_DOTENV_DISABLED"] = "1"
    env["PYTHONPATH"] = str(SNAPSHOT)
    return env


def verify_cli(audit_dir: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "tools.audit_verify", "--journal",
         str(audit_dir / "audit.jsonl")],
        cwd=str(SNAPSHOT), env=child_env(), capture_output=True, text=True,
        timeout=180,
    )


def main() -> int:
    if not (SYNTHETIC / "audit" / "audit.jsonl").exists():
        print("synthetic fixture missing; run synthetic_persistence.py first", file=sys.stderr)
        return 1
    for directory in (BACKUP, RECOVERY):
        if directory.exists():
            force_rmtree(directory)
    BACKUP.mkdir(parents=True)
    RECOVERY.mkdir(parents=True)

    source_data = SYNTHETIC / "data"
    source_audit = SYNTHETIC / "audit"

    # -- F1/F2: backup with inventory and hashes ------------------------
    shutil.copytree(source_data, BACKUP / "data")
    shutil.copytree(source_audit, BACKUP / "audit")
    backup_inventory = inventory(BACKUP)
    (BASE / "results" / "backup_inventory.json").write_text(
        json.dumps(backup_inventory, indent=2, sort_keys=True), encoding="utf-8"
    )
    required = {
        "data/attendance/events.jsonl",
        "audit/audit.jsonl",
        "audit/manifest.jsonl",
    }
    has_archive = any(name.startswith("audit/archive/audit-") for name in backup_inventory)
    check("F2 backup contains attendance journal, manifest and active journal",
          required.issubset(backup_inventory) and has_archive,
          sorted(backup_inventory))

    # -- F3: journal/manifest relationship preserved --------------------
    backup_audit_summary = verify_journal(BACKUP / "audit" / "audit.jsonl")
    check("F3 backed-up audit installation still verifies (manifest relation intact)",
          backup_audit_summary.manifest_entries >= 1
          and backup_audit_summary.archived_segments >= 1,
          {"records": backup_audit_summary.record_count,
           "segments": list(backup_audit_summary.segment_ids)})

    # -- F4/F5: recovery into an empty destination, hash equality -------
    restored = RECOVERY / "restored"
    restored.mkdir(parents=True, exist_ok=True)
    check("F4 recovery destination was empty before restore",
          not any(restored.iterdir()))
    shutil.copytree(BACKUP / "data", restored / "data")
    shutil.copytree(BACKUP / "audit", restored / "audit")
    restored_inventory = inventory(restored)
    check("F5 recovered file hashes and sizes equal the backup inventory",
          restored_inventory == backup_inventory,
          {"files": len(restored_inventory)})

    # -- F6/F7: chain verification and sequence continuity --------------
    cli = verify_cli(restored / "audit")
    check("F6 audit_verify on recovered installation exits 0 (PASS)",
          cli.returncode == 0 and "PASS" in cli.stdout,
          {"exit": cli.returncode, "lines": cli.stdout.strip().splitlines()[:4]})
    restored_summary = verify_journal(restored / "audit" / "audit.jsonl")
    check("F7 recovered global sequence and record count match the source",
          restored_summary.record_count == backup_audit_summary.record_count
          and restored_summary.last_global_sequence == backup_audit_summary.last_global_sequence
          and restored_summary.last_record_hash == backup_audit_summary.last_record_hash,
          {"records": restored_summary.record_count,
           "last_sequence": restored_summary.last_global_sequence})

    # -- F8/F9: manifest consistency, append-only history intact --------
    check("F8 recovered manifest consistency (entries, seals, final hash)",
          restored_summary.manifest_entries == backup_audit_summary.manifest_entries
          and restored_summary.final_manifest_hash == backup_audit_summary.final_manifest_hash)
    archive_same = all(
        name.startswith("audit/archive/") and restored_inventory[name] == backup_inventory[name]
        for name in backup_inventory
        if name.startswith("audit/archive/")
    )
    check("F9 sealed archive bytes unchanged (append-only history not rewritten)",
          archive_same)

    # -- G1/G2/G3: post-recovery read behaviour -------------------------
    restored_settings = AppSettings(data_dir=restored / "data", app_env="testing")
    restored_store = AttendanceEventStore(restored_settings)
    restored_load = restored_store.load_events()
    check("G2 recovered attendance journal loads all records",
          len(restored_load.events) == 4 and not restored_load.incomplete_trailing_record,
          [event.event_id for event in restored_load.events])
    check("G3 recovered attendance event types/order preserved",
          [event.event_type.value for event in restored_load.events]
          == ["check_in", "check_out", "check_in", "check_out"])

    # -- G5: safe subsequent writes on the recovered state --------------
    new_event = AttendanceEvent(
        event_id="synth-event-0005",
        employee_id="SYNTH-EMP-003",
        event_type=EventType.CHECK_IN,
        occurred_at=restored_load.events[-1].occurred_at,
    )
    restored_store.append(new_event)
    after_append = restored_store.load_events()
    check("G5 subsequent attendance write succeeds and remains append-only",
          len(after_append.events) == 5
          and after_append.events[-1].event_id == "synth-event-0005")

    restored_writer = AuditJournalWriter(restored / "audit" / "audit.jsonl")
    restored_writer.append(
        action=AuditAction.AUTH_LOGIN,
        outcome=AuditOutcome.SUCCESS,
        reason_code=AuditReasonCode.OK,
        source=AuditSource.SYSTEM,
        timestamp=restored_load.events[-1].occurred_at.replace(microsecond=0),
    )
    after_audit = verify_journal(restored / "audit" / "audit.jsonl")
    check("G5 subsequent audit write continues the recovered chain",
          after_audit.record_count == restored_summary.record_count + 1
          and after_audit.last_global_sequence == restored_summary.last_global_sequence + 1)

    # -- G6: original fixture untouched by recovery ---------------------
    source_now: dict[str, dict[str, object]] = {}
    for name, meta in inventory(source_data).items():
        source_now[f"data/{name}"] = meta
    for name, meta in inventory(source_audit).items():
        source_now[f"audit/{name}"] = meta
    check("G6 original synthetic fixture bytes unchanged by backup/recovery",
          source_now == backup_inventory,
          {"files": len(source_now)})

    # -- G7: invalid recovered state fails closed -----------------------
    bad_attendance = RECOVERY / "invalid_attendance"
    shutil.copytree(BACKUP / "data", bad_attendance)
    bad_journal = bad_attendance / "attendance" / "events.jsonl"
    original_journal = bad_journal.read_bytes()
    truncated = original_journal[: len(original_journal) - 20]
    bad_journal.write_bytes(truncated)
    torn = AttendanceEventStore(
        AppSettings(data_dir=bad_attendance, app_env="testing")
    ).load_events()
    check("G7 truncated trailing fragment is reported, not silently dropped",
          len(torn.events) == 3 and torn.incomplete_trailing_record is True,
          f"events={len(torn.events)}")

    # Mid-file corruption (not a torn tail) must be refused outright.
    lines = original_journal.split(b"\n")
    lines[1] = lines[1].replace(b'"check_out"', b'"check_sideways"')
    bad_journal.write_bytes(b"\n".join(lines))
    try:
        AttendanceEventStore(
            AppSettings(data_dir=bad_attendance, app_env="testing")
        ).load_events()
        refused = False
    except CorruptAttendanceJournalError:
        refused = True
    check("G7b mid-file corruption in recovered journal is refused (fail closed)",
          refused)

    bad_audit = RECOVERY / "invalid_audit"
    shutil.copytree(BACKUP / "audit", bad_audit)
    force_rmtree(bad_audit / "archive")
    bad_cli = verify_cli(bad_audit)
    check("G7b recovered audit with missing archive fails verification (exit 1)",
          bad_cli.returncode == 1,
          {"exit": bad_cli.returncode,
           "category": [ln for ln in bad_cli.stdout.splitlines() if ln.startswith("Category")]})

    results = {
        "backup_files": len(backup_inventory),
        "backup_inventory_sha256": hashlib.sha256(
            json.dumps(backup_inventory, sort_keys=True).encode("utf-8")
        ).hexdigest(),
        "recovered_records": restored_summary.record_count,
        "checks": CHECKS,
    }
    (BASE / "results" / "recovery_validation.json").write_text(
        json.dumps(results, indent=2, sort_keys=True), encoding="utf-8"
    )
    failures = sum(1 for item in CHECKS if not item["passed"])
    print(f"\nchecks={len(CHECKS)} failures={failures}")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
