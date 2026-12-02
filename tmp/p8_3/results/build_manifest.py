"""Build ``tmp/p8_3/manifest.json``: the P8.3 artifact inventory."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[3]
BASE = PROJECT / "tmp" / "p8_3"
REPORT = PROJECT / "docs" / "P8_3_CLEAN_DEPLOYMENT_AND_RECOVERY_REPORT.md"

EXCLUDED_PREFIXES = (
    "environment/venv/",
    "snapshot/frontend/node_modules/",
    "snapshot/frontend/.next/",
)
EXCLUDED_REASONS = {
    "environment/venv/": "installed Python environment (reproducible from requirements.txt; evidenced by pip log/freeze)",
    "snapshot/frontend/node_modules/": "installed npm dependencies (reproducible from package-lock.json; evidenced by npm log)",
    "snapshot/frontend/.next/": "generated Next.js development build cache",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    files: dict[str, dict[str, object]] = {}
    excluded_files = 0
    excluded_bytes = 0

    for path in sorted(p for p in BASE.rglob("*") if p.is_file()):
        relative = str(path.relative_to(BASE)).replace("\\", "/")
        if any(relative.startswith(prefix) for prefix in EXCLUDED_PREFIXES):
            excluded_files += 1
            excluded_bytes += path.stat().st_size
            continue
        files[relative] = {"sha256": sha256(path), "bytes": path.stat().st_size}

    report_relative = str(REPORT.relative_to(PROJECT)).replace("\\", "/")
    files[report_relative] = {"sha256": sha256(REPORT), "bytes": REPORT.stat().st_size}

    manifest = {
        "checkpoint": "P8.3 — Clean Deployment and Recovery Validation",
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "baseline": {
            "branch": "main",
            "commit": "e7ffd1a7bb31cb41fb47b8950691e03991b61f47",
            "tree": "80d189c01cd302b07042875f08e4a8d12e298dff",
        },
        "included_files": len(files),
        "included_bytes": sum(entry["bytes"] for entry in files.values()),
        "excluded": {
            "prefixes": list(EXCLUDED_PREFIXES),
            "reasons": EXCLUDED_REASONS,
            "excluded_files": excluded_files,
            "excluded_bytes": excluded_bytes,
        },
        "files": files,
    }
    (BASE / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8"
    )
    print(json.dumps({k: manifest[k] for k in ("included_files", "included_bytes", "excluded")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
