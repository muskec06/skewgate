#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 11 gate: solver reach is measured.

Parts (all must pass):
1. DDR4 board: the T3 budget takes at least one section of every kind that has a solver here
   (D-073); zero false findings is gate 5's part.
2. Stub resonance: L = 2.0 mm, eps_r 4.0 gives 18.737 GHz by hand; the solver within 1 % (D-074).
3. HDI fixture: kicad.drc runs (kicad-cli loads the generated file, D-075).
4. Gates 5, 8, 9 and 10 still pass (evals/phase{5,8,9,10}_gate.json; run those scripts first).
Writes evals/phase11_gate.json; exit 0 on pass.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skewgate.board import load_board  # noqa: E402
from skewgate.checks.t3.field_solve import _solvable, choose  # pyright: ignore[reportPrivateUsage]  # noqa: E402
from skewgate.constraints import load_constraints  # noqa: E402
from skewgate.constraints.packs import resolve  # noqa: E402
from skewgate.pipeline import run_pipeline  # noqa: E402
from skewgate.sim.openems import find_openems  # noqa: E402
from skewgate.sim.select import select_sections  # noqa: E402
from skewgate.sim.stub import stub_resonance_hz  # noqa: E402

DDR4 = ROOT / "boards" / "data-center-dram-tester"
HDI = ROOT / "boards" / "hdi-fixture"
HAND_HZ = 18.737e9


def budget_per_kind() -> dict[str, object]:
    board_path = DDR4 / "data-center-rdimm-ddr4-tester.kicad_pcb"
    if not board_path.is_file():
        return {"status": "not run", "reason": "run bash scripts/fetch_boards.sh", "pass": False}
    board = load_board(board_path)
    constraints, _ = resolve(load_constraints(DDR4 / "constraints.yaml"), board)
    sections = select_sections(board, constraints)
    has_openems = find_openems() is not None
    solvable = sorted({s.kind for s in sections if _solvable(s, has_openems)})
    chosen = choose(sections, constraints.spec.t3.max_sections, lambda s: _solvable(s, has_openems))
    taken = sorted({s.kind for s in chosen})
    return {
        "candidates": len(sections),
        "solvable_kinds": solvable,
        "chosen": [f"{s.kind} {s.net}" for s in chosen],
        "pass": bool(solvable) and taken == solvable,
    }


def stub_resonance() -> dict[str, object]:
    f = stub_resonance_hz(2.0, 4.0)
    err = abs(f - HAND_HZ) / HAND_HZ
    return {"hz": round(f, -6), "hand_hz": HAND_HZ, "rel_error": round(err, 5), "pass": err <= 0.01}


def kicad_drc_on_fixture() -> dict[str, object]:
    report = run_pipeline(HDI / "hdi-fixture.kicad_pcb", 1, HDI / "constraints.yaml")
    runs = [r for r in report.checks if r.rule_id == "kicad.drc"]
    status = runs[0].status if runs else "missing"
    count = sum(1 for f in report.findings if f.rule_id.startswith("kicad."))
    return {"status": status, "kicad_findings": count, "pass": status == "ok"}


def gates() -> dict[str, object]:
    out: dict[str, bool] = {}
    for g in (5, 8, 9, 10):
        path = ROOT / "evals" / f"phase{g}_gate.json"
        data: dict[str, Any] = json.loads(path.read_text()) if path.is_file() else {}
        out[f"phase{g}"] = bool(data.get("pass"))
    return {"gates": out, "pass": all(out.values())}


def main() -> int:
    result: dict[str, object] = {
        "gate": "phase11",
        "budget_per_kind": budget_per_kind(),
        "stub_resonance": stub_resonance(),
        "kicad_drc_fixture": kicad_drc_on_fixture(),
        "gates": gates(),
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase11_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for key in ("budget_per_kind", "stub_resonance", "kicad_drc_fixture", "gates"):
        print(f"{key}: {result[key]}")
    print(f"gate phase11: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
