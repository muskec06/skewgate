#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 14 gate: the coverage additions are measured.

Parts (all must pass):
1. Inner impedance: the 2D stripline Z0 is within 2 % of Cohn's closed form on three geometries
   (worst deviation recorded; tests/test_stripline_impedance.py; D-084).
2. Multi-aggressor crosstalk: the three-trace case (each pair passes, the sum fails) in T2 and T3
   (tests/test_crosstalk_sum.py; D-085).
3. Baseline: `skewgate check --baseline` on the HDI fixture (tiers 1-3) exits 0 (D-086).
4. Gates 5 and 8-13 pass and are fresh: run by scripts/run_gates.py on the current code (D-087).
Writes evals/phase14_gate.json; exit 0 on pass.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from gate_phase13 import gates

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skewgate.sim.coupled import single_line, solve_extrapolated  # noqa: E402
from tests.test_stripline_impedance import cohn_z0  # noqa: E402

GEOMETRIES = ((0.1, 0.28, 3.9), (0.2, 0.4, 4.3), (0.3, 0.25, 4.0))  # w, b mm; eps_r


def _pytest(path: str) -> tuple[bool, str]:
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q", path], cwd=ROOT, capture_output=True, text=True)
    last = (proc.stdout.strip().splitlines() or [""])[-1]
    return proc.returncode == 0 and "failed" not in last, last


def inner_impedance() -> dict[str, object]:
    devs = []
    for w, b, er in GEOMETRIES:
        z0 = solve_extrapolated(single_line(w, b / 2, er, 0.0, b / 2)).z0
        devs.append(abs(z0 / cohn_z0(w, b, er) - 1) * 100)
    ok, last = _pytest("tests/test_stripline_impedance.py")
    worst = max(devs)
    return {"worst_dev_pct": round(worst, 3), "pytest": last, "pass": ok and worst <= 2.0}


def multi_aggressor() -> dict[str, object]:
    ok, last = _pytest("tests/test_crosstalk_sum.py")
    return {"pytest": last, "pass": ok}


def baseline() -> dict[str, object]:
    hdi = ROOT / "boards" / "hdi-fixture"
    args = ["uv", "run", "skewgate", "check", str(hdi / "hdi-fixture.kicad_pcb"), "--tier", "3"]
    args += ["--constraints", str(hdi / "constraints.yaml"), "--out", str(ROOT / "out" / "gate14-hdi")]
    args += ["--baseline", str(ROOT / "docs" / "triage" / "hdi-fixture.yaml")]
    proc = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
    lines = [ln for ln in proc.stdout.splitlines() if ln.startswith("baseline:")]
    return {"exit": proc.returncode, "lines": lines, "pass": proc.returncode == 0 and "baseline: OK" in lines}


def main() -> int:
    result: dict[str, object] = {
        "gate": "phase14",
        "inner_impedance": inner_impedance(),
        "multi_aggressor": multi_aggressor(),
        "baseline": baseline(),
        "gates": gates((5, 8, 9, 10, 11, 12, 13)),
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase14_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for key in ("inner_impedance", "multi_aggressor", "baseline", "gates"):
        print(f"{key}: {result[key]}")
    print(f"gate phase14: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
