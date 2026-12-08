#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 7 gate: a user outside the project can install, run and read skewgate.

Parts (all must pass):
1. wheel: build, install into a clean venv, `skewgate --version`, a fixture check, packs
   from the installed package (tests/test_package.py, `package` marker);
2. HTML report golden file and escaping (tests/test_report_html.py);
3. doc commands and YAML examples (tests/test_docs.py);
4. GitHub Action entry point (tests/test_ci.py).
Writes evals/phase7_gate.json; exit 0 on pass.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PARTS = {
    "wheel_install": ["-m", "package", "tests/test_package.py"],
    "html_report": ["tests/test_report_html.py"],
    "docs": ["tests/test_docs.py"],
    "action": ["tests/test_ci.py"],
}


def _pytest(args: list[str]) -> dict[str, object]:
    cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *args]
    res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=1800)
    last = (res.stdout.strip().splitlines() or [""])[-1]
    return {"result": last, "pass": res.returncode == 0 and "skipped" not in last}


def main() -> int:
    result: dict[str, object] = {"gate": "phase7"}
    for name, args in PARTS.items():
        result[name] = _pytest(args)
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))  # type: ignore[index]
    result["pass"] = ok
    (ROOT / "evals" / "phase7_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, part in result.items():
        if isinstance(part, dict):
            print(f"{name}: {part['result']}")
    print(f"gate phase7: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
