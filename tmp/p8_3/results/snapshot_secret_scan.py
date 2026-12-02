"""P8.3: scan the committed snapshot inventory for secret-like material.

Reads only the 472 files listed in ``results/snapshot_files.txt`` (the
``git archive`` of the verified commit), not the installed dependencies.
Reports file paths and pattern names only; never prints matched text.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SNAPSHOT = BASE / "snapshot"
FILES = BASE / "results" / "snapshot_files.txt"

PATTERNS = {
    "dsn_with_literal_password": re.compile(rb"postgresql://[^\s'\"@]+:[^\s'\"@]+@"),
    "private_key_block": re.compile(rb"BEGIN [A-Z ]*PRIVATE KEY"),
    "aws_access_key_id": re.compile(rb"AKIA[0-9A-Z]{16}"),
    "bearer_token_literal": re.compile(rb"Bearer\s+[A-Za-z0-9\-_.]{20,}"),
}

hits: dict[str, list[str]] = {name: [] for name in PATTERNS}
scanned = 0
for relative in FILES.read_text(encoding="utf-8").splitlines():
    path = SNAPSHOT / relative
    if not path.is_file():
        continue
    scanned += 1
    data = path.read_bytes()
    for name, pattern in PATTERNS.items():
        if pattern.search(data):
            text = data.decode("utf-8", "ignore")
            if name == "dsn_with_literal_password" and "CHANGE_ME" in text:
                continue
            hits[name].append(relative)

summary = {
    "files_scanned": scanned,
    "hits": {name: paths for name, paths in hits.items() if paths},
    "clean": all(not paths for paths in hits.values()),
}
(BASE / "results" / "snapshot_secret_scan.json").write_text(
    json.dumps(summary, indent=2, sort_keys=True), encoding="utf-8"
)
print(json.dumps(summary, indent=2))
