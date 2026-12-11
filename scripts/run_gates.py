#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Run phase gates in order and record which code each ran on (D-087).

Usage: python3 scripts/run_gates.py 5 8 9 10 11 12 13

For every gate N it runs scripts/gate_phaseN.py and stores in evals/gate_runs.json the gate's
exit code and the code hash: SHA-256 over the paths and bytes of every tracked or untracked,
not ignored file under skewgate/, rules/ and boards/. A later gate counts an earlier one only
when it passed on the current hash (gate_phase13.fresh). Exit 0 when every gate passed.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "evals" / "gate_runs.json"
CODE = ("skewgate", "rules", "boards")


def code_hash() -> str:
    files = subprocess.run(
        ["git", "ls-files", "-co", "--exclude-standard", "--", *CODE], cwd=ROOT, capture_output=True, text=True
    ).stdout.split()
    h = hashlib.sha256()
    for name in sorted(files):
        path = ROOT / name
        if path.is_file():
            h.update(name.encode() + b"\0" + path.read_bytes() + b"\0")
    return h.hexdigest()


def load_runs() -> dict[str, dict[str, object]]:
    return json.loads(RUNS.read_text()) if RUNS.is_file() else {}


def main(argv: list[str]) -> int:
    runs = load_runs()
    ok = True
    for n in argv:
        start = time.perf_counter()
        before = code_hash()
        code = subprocess.run([sys.executable, f"scripts/gate_phase{n}.py"], cwd=ROOT, capture_output=True).returncode
        seconds = round(time.perf_counter() - start, 1)
        runs[f"phase{n}"] = {"code": before, "exit": code, "seconds": seconds}
        RUNS.write_text(json.dumps(runs, indent=2, sort_keys=True) + "\n")
        print(f"gate {n}: exit {code} in {seconds} s")
        ok = ok and code == 0 and code_hash() == before
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
