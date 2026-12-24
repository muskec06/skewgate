#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 9 gate: accuracy work is measured.

Parts (all must pass):
1. Crosstalk calibration: evals/crosstalk_calibration.json holds >= 200 solved sections and
   KB_MAX stays >= 1.1 x their largest Kb (1 + (S/H)^2) (D-064).
2. Screen vs solve on the DDR4 board: every section of gate 5 part 3 (same-layer and
   broadside) has screen >= solved; the largest screen/solve ratio is recorded.
3. Gates 5 and 8 still pass (evals/phase{5,8}_gate.json; run those scripts first).
4. HDI board: deferred by D-067 (no open, redistributable KiCad HDI board with DDR found);
   recorded, not failed.
Writes evals/phase9_gate.json; exit 0 on pass.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skewgate.sim.noise import KB_MAX  # noqa: E402


def _load(name: str) -> dict[str, Any]:
    path = ROOT / "evals" / name
    return json.loads(path.read_text()) if path.is_file() else {}


def calibration() -> dict[str, object]:
    data = _load("crosstalk_calibration.json")
    worst = max(data.get("max_c", {"none": 1e9}).values())
    ok = data.get("points", 0) >= 200 and worst * 1.1 <= KB_MAX
    return {"points": data.get("points", 0), "max_c": worst, "kb_max": KB_MAX, "pass": ok}


def screen_vs_solve() -> dict[str, object]:
    rows = _load("phase5_gate.json").get("crosstalk_vs_solved", {}).get("sections", [])
    if not rows:
        return {"status": "not available", "pass": False}
    ratios = [r["screen_pct"] / r["solved_pct"] for r in rows if r["solved_pct"] > 0]
    return {
        "sections": len(rows),
        "max_ratio": round(max(ratios), 2) if ratios else None,
        "min_ratio": round(min(ratios), 2) if ratios else None,
        "pass": all(bool(r["pass"]) for r in rows),
    }


def gates() -> dict[str, object]:
    out = {f"phase{g}": bool(_load(f"phase{g}_gate.json").get("pass")) for g in (5, 8)}
    return {"gates": out, "pass": all(out.values())}


def main() -> int:
    from run_gates import wait

    wait((5, 8))  # beside this one (scripts/run_gates.py)
    result: dict[str, object] = {
        "gate": "phase9",
        "calibration": calibration(),
        "screen_vs_solve": screen_vs_solve(),
        "gates": gates(),
        "hdi_board": {"status": "deferred (D-067)", "pass": True},
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase9_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for key in ("calibration", "screen_vs_solve", "gates", "hdi_board"):
        print(f"{key}: {result[key]}")
    print(f"gate phase9: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
