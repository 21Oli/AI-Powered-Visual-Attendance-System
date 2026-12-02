"""Classify the snapshot's DSN-like matches without revealing credential text.

Prints, per match: relative path, username, masked password (length and
whether it is a known placeholder word), host and database name. The password
value itself is never printed.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SNAPSHOT = BASE / "snapshot"
PATTERN = re.compile(rb"postgresql://([^\s'\"@:/]+):([^\s'\"@]+)@([^\s'\"),]+)")
PLACEHOLDERS = {
    "password", "pass", "pw", "secret", "test", "dummy", "example",
    "change_me", "changeme", "hunter2", "fake", "synthetic", "x",
}

rows = []
for relative in (BASE / "results" / "snapshot_files.txt").read_text(encoding="utf-8").splitlines():
    path = SNAPSHOT / relative
    if not path.is_file() or relative.startswith("frontend/node_modules"):
        continue
    data = path.read_bytes()
    for match in PATTERN.finditer(data):
        user = match.group(1).decode("utf-8", "replace")
        password = match.group(2).decode("utf-8", "replace")
        target = match.group(3).decode("utf-8", "replace")
        rows.append({
            "path": relative,
            "user": user,
            "password_length": len(password),
            "password_is_placeholder_word": password.lower() in PLACEHOLDERS,
            "password_has_template_marker": "CHANGE_ME" in password or "<" in password or "{" in password,
            "target": target,
        })

summary = {
    "matches": len(rows),
    "all_placeholder_like": all(
        row["password_is_placeholder_word"] or row["password_has_template_marker"]
        for row in rows
    ),
    "targets": sorted({row["target"] for row in rows}),
    "rows": rows,
}
(BASE / "results" / "dsn_hit_triage.json").write_text(
    json.dumps(summary, indent=2, sort_keys=True), encoding="utf-8"
)
print(json.dumps({k: summary[k] for k in ("matches", "all_placeholder_like", "targets")}, indent=2))
for row in rows:
    if not (row["password_is_placeholder_word"] or row["password_has_template_marker"]):
        print("UNCLASSIFIED", row["path"], "user=", row["user"],
              "pw_len=", row["password_length"], "target=", row["target"])
