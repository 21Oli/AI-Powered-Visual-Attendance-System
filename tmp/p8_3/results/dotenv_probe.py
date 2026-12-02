"""P8.3 area C: unintended local .env discovery (synthetic tree only).

Builds ``tmp/p8_3/environment/dotenv_probe/{.env, app/}`` with a sentinel key.
Running from ``app/`` shows whether python-dotenv walks up into a parent
directory. The real repository ``.env`` is never read or referenced: every
path here is inside ``tmp/p8_3``.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
TREE = BASE / "environment" / "dotenv_probe"
APP = TREE / "app"
CHILD = r'''
import json, os
from dotenv import load_dotenv
loaded = load_dotenv(override=False)
print(json.dumps({"loaded": bool(loaded), "sentinel": os.environ.get("P83_DOTENV_SENTINEL")}))
'''


def main() -> int:
    TREE.mkdir(parents=True, exist_ok=True)
    APP.mkdir(parents=True, exist_ok=True)
    (TREE / ".env").write_text("P83_DOTENV_SENTINEL=loaded_from_ancestor\n", encoding="utf-8")
    # python-dotenv searches from the *calling module's* directory, so the
    # child lives inside the synthetic tree; its nearest ancestor .env is the
    # synthetic one, never the repository's.
    script = APP / "_dotenv_child.py"
    script.write_text(CHILD, encoding="utf-8")

    results = {}
    for label, disabled in (("disabled", "1"), ("default", None)):
        env = {k: v for k, v in os.environ.items() if k != "P83_DOTENV_SENTINEL"}
        if disabled is None:
            env.pop("PYTHON_DOTENV_DISABLED", None)
        else:
            env["PYTHON_DOTENV_DISABLED"] = disabled
        proc = subprocess.run(
            [str(BASE / "environment" / "venv" / "Scripts" / "python.exe"), str(script)],
            cwd=str(APP), env=env, capture_output=True, text=True, timeout=60,
        )
        results[label] = json.loads(proc.stdout.strip().splitlines()[-1])

    ok = (
        results["default"]["loaded"] is True
        and results["default"]["sentinel"] == "loaded_from_ancestor"
        and results["disabled"]["loaded"] is False
        and results["disabled"]["sentinel"] is None
    )
    (BASE / "results" / "dotenv_probe.json").write_text(
        json.dumps({"results": results, "expected": ok}, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    print(json.dumps(results, indent=2))
    print("EXPECTED_BEHAVIOUR_CONFIRMED=", ok)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
