#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 6 gate: both readers agree on the reference board; Altium rules and watch work.

Parts (all must pass):
1. reader equivalence on the reference board (tests/test_reader_equivalence.py, `kicad`
   marker): needs kicad-cli and `bash scripts/fetch_boards.sh`; "not run" otherwise.
2. IPC-2581 reader on the hand-written file (tests/test_ipc2581.py).
3. Altium rule golden files (tests/test_altium_rul.py).
4. watch smoke test (tests/test_watch.py).
Writes evals/phase6_gate.json; exit 0 on pass.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOARD = ROOT / "boards" / "artix-dc-scm" / "artix-dc-scm.kicad_pcb"
PARTS = {
    "ipc2581_reader": ["tests/test_ipc2581.py"],
    "altium_golden": ["tests/test_altium_rul.py"],
    "watch_smoke": ["tests/test_watch.py"],
}


def _pytest(args: list[str]) -> dict[str, object]:
    cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *args]
    res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=1800)
    last = (res.stdout.strip().splitlines() or [""])[-1]
    return {"status": "ran", "result": last, "pass": res.returncode == 0 and "skipped" not in last}


def main() -> int:
    result: dict[str, object] = {"gate": "phase6"}
    if shutil.which("kicad-cli") is None:
        result["reader_equivalence"] = {"status": "not run", "reason": "kicad-cli not found", "pass": False}
    elif not BOARD.exists():
        result["reader_equivalence"] = {"status": "not run", "reason": "board missing", "pass": False}
    else:
        result["reader_equivalence"] = _pytest(["-m", "kicad", "tests/test_reader_equivalence.py"])
    for name, args in PARTS.items():
        result[name] = _pytest(args)
    parts = [v for v in result.values() if isinstance(v, dict)]
    ok = all(bool(p["pass"]) for p in parts)  # type: ignore[index]
    result["pass"] = ok
    (ROOT / "evals" / "phase6_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, part in result.items():
        if isinstance(part, dict):
            print(f"{name}: {part['status']} ({part.get('result') or part.get('reason')})")
    print(f"gate phase6: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
