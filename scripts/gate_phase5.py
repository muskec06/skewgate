#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 5 gate: T3 runs within its budget on the DDR4 board and agrees with T2.

Parts (all must pass):
1. openEMS validation: the line Z0 read from a loaded microstrip solve, sqrt(min * max) of
   |Z_in| from 1 to 5 GHz, is within 5 % of the closed form (the slow test in
   tests/test_openems.py; D-057).
2. T1-T3 on boards/data-center-dram-tester: t3.field_solve ran (not skipped or failed)
   and the whole run fits the T3 budget; no false or untriaged finding against
   docs/triage/data-center-dram-tester.yaml (KiCad's own DRC results, kicad.*, are the
   board's and are not triaged here).
3. T2 crosstalk screen >= solved coupling on the top crosstalk sections (the screen is an
   upper bound). The board's constraints set no crosstalk limit, so the gate adds a
   calibration group over the DQ nets (rise time 300 ps, limit 5 %: gate values, not board
   limits), takes the 3 highest-ranked same-layer and the 3 highest-ranked broadside sections
   and solves them with the 2D coupled-line solver (D-060, D-066).
Writes evals/phase5_gate.json; exit 0 on pass. Needs `bash scripts/fetch_boards.sh`.
"""

from __future__ import annotations

import json
import math
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import cast

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skewgate.board.load import load_board  # noqa: E402
from skewgate.constraints import constraints_from_data  # noqa: E402
from skewgate.pipeline import run_pipeline  # noqa: E402
from skewgate.sim.coupled import solve_extrapolated  # noqa: E402
from skewgate.sim.noise import solve_part  # noqa: E402
from skewgate.sim.openems import Microstrip, OpenEmsError, find_openems, run  # noqa: E402
from skewgate.sim.select import crosstalk_candidates  # noqa: E402

NAME = "data-center-dram-tester"
BOARD = ROOT / "boards" / NAME / "data-center-rdimm-ddr4-tester.kicad_pcb"
CONSTRAINTS = ROOT / "boards" / NAME / "constraints.yaml"
TRIAGE = ROOT / "docs" / "triage" / f"{NAME}.yaml"
BUDGET_S = 4 * 3600.0  # "T3 hours" (CLAUDE.md); four hours on the DDR4 board
MS = Microstrip(width=3.0, length=30.0, height=1.6, eps_r=4.3)


def validate() -> dict[str, object]:
    if find_openems() is None:
        return {"status": "not run", "reason": "openEMS not found", "pass": False}
    with tempfile.TemporaryDirectory() as tmp:
        try:
            res = run(MS, 6e9, MS.z0, Path(tmp) / "w")
        except OpenEmsError as exc:
            return {"status": "failed", "reason": str(exc), "pass": False}
    band = [abs(z) for f, z in zip(res.freqs, res.z_in, strict=True) if 1e9 <= f <= 5e9]
    z0 = math.sqrt(min(band) * max(band)) if band else 0.0
    err = abs(z0 - MS.z0) / MS.z0
    return {
        "status": "ran",
        "z0": round(MS.z0, 2),
        "z0_solved": round(z0, 2),
        "rel_error": round(err, 4),
        "pass": err < 0.05,
    }


CAL_SRC = {"document": "skewgate gate phase5", "revision": "1", "section": "calibration group, not a board limit"}
CAL_GROUP = {
    "name": "XTALK_CAL",
    "nets": ["DQ[0-9]*"],
    "rise_time": "300 ps",
    "max_crosstalk": "5 pct",
    "source": CAL_SRC,
}


def crosstalk_vs_solved(n: int = 3) -> dict[str, object]:
    data = yaml.safe_load(CONSTRAINTS.read_text())
    data["groups"] = [CAL_GROUP, *data["groups"]]
    found = [s for s in crosstalk_candidates(load_board(BOARD), constraints_from_data(data)) if s.coupled]
    same = [s for s in found if s.coupled and s.coupled.sep is None][:n]
    broadside = [s for s in found if s.coupled and s.coupled.sep is not None][:n]
    rows: list[dict[str, object]] = []
    for s in same + broadside:
        assert s.coupled is not None
        res = solve_extrapolated(s.coupled)
        part = solve_part(s.parts[0])
        solved = 100 * part.noise
        rows.append(
            {
                "victim": s.net,
                "detail": s.detail,
                "layer": s.layer,
                "cross_section": f"w {s.coupled.width:.3f} gap {s.coupled.gap:.3f} h {s.coupled.height:.3f} "
                f"top {s.coupled.top} sep {s.coupled.sep} er {s.coupled.eps_r:.2f}",
                "screen_pct": round(100 * s.score, 2),
                "solved_pct": round(solved, 3),
                "kb": round(res.kb, 4),
                "cross_sections": part.solved,
                "seconds": round(res.seconds, 1),
                "pass": 100 * s.score + 1e-9 >= solved,
            }
        )
    if not rows:
        return {"status": "not available", "reason": "no same-layer crosstalk section", "pass": False}
    return {"status": "ran", "sections": rows, "pass": all(bool(r["pass"]) for r in rows)}


def main() -> int:
    if not BOARD.exists():
        print("gate phase5: board missing; run bash scripts/fetch_boards.sh")
        return 1
    with ThreadPoolExecutor(1) as pool:  # openEMS beside the board's run, whose budget is four hours
        validation = pool.submit(validate)
        start = time.perf_counter()
        report = run_pipeline(BOARD, 3, CONSTRAINTS)
        total = time.perf_counter() - start
    check = validation.result()
    tiers = {t: round(sum(c.seconds for c in report.checks if c.tier == t), 2) for t in (1, 2, 3)}
    t3 = next((c for c in report.checks if c.rule_id == "t3.field_solve"), None)
    t3_state = {"status": t3.status if t3 else "missing", "reason": t3.reason if t3 else None}
    triage = {(r["rule"], r["subject"]): r["verdict"] for r in yaml.safe_load(TRIAGE.read_text())["findings"]}
    counts: dict[str, int] = {"true": 0, "false": 0, "undecided": 0, "untriaged": 0}
    bad: list[str] = []
    for f in report.findings:
        if f.rule_id.startswith("kicad."):
            continue
        verdict = triage.get((f.rule_id, f.subject), "untriaged")
        counts[verdict] = counts.get(verdict, 0) + 1
        if verdict in ("false", "untriaged"):
            bad.append(f"{verdict}: {f.rule_id} {f.subject}")
    crosstalk = crosstalk_vs_solved()
    t3_ok = t3 is not None and t3.status == "ok" and total < BUDGET_S and not bad
    ok = bool(check["pass"]) and t3_ok and bool(crosstalk["pass"])
    result = {
        "gate": "phase5",
        "board": BOARD.name,
        "openems_validation": check,
        "t3": t3_state,
        "tier_seconds": tiers,
        "total_s": round(total, 2),
        "budget_s": BUDGET_S,
        "findings": counts,
        "triage_problems": bad,
        "crosstalk_vs_solved": crosstalk,
        "pass": ok,
    }
    (ROOT / "evals" / "phase5_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(f"openEMS validation: {check['status']} ({check.get('reason') or check.get('rel_error')})")
    print(f"T1-T3: {total:.1f} s (budget {BUDGET_S:.0f} s), per tier {tiers}; t3.field_solve {t3_state['status']}")
    print(f"findings {counts}; crosstalk vs solved: {crosstalk['status']}")
    for row in cast(list[dict[str, object]], crosstalk.get("sections", [])):
        verdict = "ok" if row["pass"] else "SCREEN BELOW SOLVE"
        print(f"  {row['victim']} ({row['detail']}): solved {row['solved_pct']} % - {verdict}")
    for item in bad[:10]:
        print(f"  {item}")
    print(f"gate phase5: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
