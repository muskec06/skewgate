#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 12 gate: hardening is measured.

Parts (all must pass):
1. Via kinds: both readers give the same kinds on four_layer, artix-dc-scm and ButterStick
   (tests/test_reader_equivalence.py, kicad-cli export; D-077).
2. Crosstalk screen: the per-cell table covers 60 random interior solves
   (scripts/calibrate_crosstalk.py --check) and screen >= solved on every section of gate 5
   part 3 (evals/phase5_gate.json; D-078); ratios recorded.
3. Run times: evals/runtimes.json (scripts/runtimes.py) has the reference board's T1 (own
   checks) under 10 s and T2 under 5 min (D-079).
4. Gates 5, 8, 9, 10 and 11 still pass (evals/phase{N}_gate.json; run those scripts first).
Writes evals/phase12_gate.json; exit 0 on pass.
"""

from __future__ import annotations

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent


def _load(name: str) -> dict[str, Any]:
    path = ROOT / "evals" / name
    return json.loads(path.read_text()) if path.is_file() else {}


def _run(args: list[str]) -> tuple[int, str]:
    proc = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=7200)
    lines = (proc.stdout + proc.stderr).strip().splitlines()
    return proc.returncode, lines[-1] if lines else ""


def via_kinds() -> dict[str, object]:
    boards = ("four_layer", "artix-dc-scm", "ButterStick")  # one process each (D-174)
    base = [sys.executable, "-m", "pytest", "-q", "tests/test_reader_equivalence.py", "-k"]
    with ThreadPoolExecutor(len(boards)) as pool:
        rows = dict(zip(boards, pool.map(lambda b: _run([*base, b]), boards), strict=True))
    ok = all(code == 0 and last.startswith("1 passed") for code, last in rows.values())
    return {"pytest": {b: last for b, (_, last) in rows.items()}, "pass": ok}


def screen() -> dict[str, object]:
    code, last = _run([sys.executable, "scripts/calibrate_crosstalk.py", "--check"])
    from run_gates import wait

    wait((5,))  # beside this one (scripts/run_gates.py)
    rows = _load("phase5_gate.json").get("crosstalk_vs_solved", {}).get("sections", [])
    ratios = [r["screen_pct"] / r["solved_pct"] for r in rows if r["solved_pct"] > 0]
    return {
        "interior_check": last,
        "sections": len(rows),
        "min_ratio": round(min(ratios), 2) if ratios else None,
        "max_ratio": round(max(ratios), 2) if ratios else None,
        "pass": code == 0 and bool(rows) and all(bool(r["pass"]) for r in rows),
    }


def runtimes() -> dict[str, object]:
    data = _load("runtimes.json")
    ref = data.get("boards", {}).get("artix-dc-scm", {})
    return {"reference": ref.get("tiers_s"), "pass": bool(data.get("reference_within_budget"))}


def gates() -> dict[str, object]:
    from run_gates import wait

    wait((5, 8, 9, 10, 11))  # beside this one (scripts/run_gates.py)
    out = {f"phase{g}": bool(_load(f"phase{g}_gate.json").get("pass")) for g in (5, 8, 9, 10, 11)}
    return {"gates": out, "pass": all(out.values())}


def main() -> int:
    result: dict[str, object] = {
        "gate": "phase12",
        "via_kinds": via_kinds(),
        "screen": screen(),
        "runtimes": runtimes(),
        "gates": gates(),
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase12_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for key in ("via_kinds", "screen", "runtimes", "gates"):
        print(f"{key}: {result[key]}")
    print(f"gate phase12: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
