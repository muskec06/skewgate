#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 38 gate: solved values replace bounds where they decide a finding, and nothing got less safe.

Parts (all must pass):
1. Outer-layer Z0 (phase-38/01, D-184): the own solve against openEMS (gate 5's section and gate 19's line, both
   solved in this run of the gates) and on the reference board's tier 3 without openEMS (own solver only).
2. Solved crosstalk (phase-38/02, D-185): with trial limits on five boards every victim reads at or below its
   bound, a victim without a finding is within the limit, and the check takes under CHECK_LIMIT_S per board.
3. The tests of this phase pass, none skipped.
4. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
5. Verdicts: every own T2 finding on the seven boards has a true or undecided verdict.
6. Gates 5 and 8-37 pass and are fresh (D-087).
Writes evals/phase38_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh, kicad-cli 10 and openEMS.
"""

from __future__ import annotations

import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import shared_runs
from gate_phase13 import gates
from gate_phase29 import BOARDS, _path, tier2_runs, verdicts  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]
from run_gates import wait

from skewgate.board import load_board
from skewgate.checks.t2.crosstalk import PartLines, crosstalk, crosstalk_pairs, solved_sum, sum_parts
from skewgate.constraints import load_constraints
from skewgate.constraints.model import Constraints
from skewgate.constraints.packs import resolve
from skewgate.constraints.schema import Group
from skewgate.sim.microstrip import OuterSection, line_z0

ROOT = Path(__file__).resolve().parent.parent
LIMIT_PCT = 5.0
CHECK_LIMIT_S = 60.0  # five boards share four cores here; alone the slowest takes 20 s
Z0_LIMIT = 0.04
DATA = r"DQ_?lane|LANE\d"
TRIAL = {  # board: groups that get the trial limits, longest first
    "zynq7035-som": DATA + "|ADDR",
    "butterstick": DATA,
    "artix-dc-scm": DATA,
    "data-center-dram-tester": DATA,
    "zynq7020-som": "ADDR",
}
TESTS = (
    "tests/test_microstrip.py",
    "tests/test_crosstalk_sum.py",
    "tests/test_crosstalk.py",
    "tests/test_t3_select.py",
)


def _eval(name: str) -> dict[str, object]:
    return json.loads((ROOT / "evals" / name).read_text(encoding="utf-8"))


def outer_z0() -> dict[str, object]:
    wait((5, 19))  # their results are read here; beside this one (scripts/run_gates.py)
    wide = float(_eval("phase5_gate.json")["openems_validation"]["z0_solved"])  # type: ignore[index]
    own = line_z0(OuterSection(3.0, 1.6, 4.3, 0.035))
    line = _eval("phase19_gate.json")["repeatability"]["openems"]  # type: ignore[index]
    narrow, own_narrow = float(line["z0"][0]), float(line["own_solve"])  # type: ignore[index]
    run = shared_runs.cold("no-cache", "--no-cache")
    found = [f for f in json.loads(run["findings"])["findings"] if f["rule_id"] == "t2.impedance"]
    used = sorted({str(f["method"]) for f in found})
    near = abs(wide / own - 1) < Z0_LIMIT and abs(narrow / own_narrow - 1) < Z0_LIMIT
    ok = near and bool(found) and "openems-fdtd" not in used and "2d-solver" in used
    values = {"wide": [round(wide, 2), round(own, 2)], "narrow": [round(narrow, 2), own_narrow]}
    return {"openems_and_own_ohm": values, "reference_board_methods": used, "seconds": run["seconds"], "pass": ok}


def _with_limits(constraints: Constraints, groups: str) -> Constraints:
    source = {"document": "skewgate gate phase38", "revision": "1", "section": "trial values, not a board limit"}
    trial = Group.model_validate(
        {"name": "t", "nets": ["x"], "rise_time": "50 ps", "max_crosstalk": f"{LIMIT_PCT:g} %", "source": source}
    )
    new = {"rise_time": trial.rise_time, "max_crosstalk": trial.max_crosstalk}
    changed = tuple(
        g.model_copy(update=new) if re.search(groups, g.name, re.I) and not g.pairs else g
        for g in constraints.spec.groups
    )
    return constraints.model_copy(update={"spec": constraints.spec.model_copy(update={"groups": changed})})


def _trial(name: str) -> dict[str, object]:
    board = load_board(_path(name))
    constraints, _ = resolve(load_constraints(ROOT / "boards" / name / "constraints.yaml"), board)
    constraints = _with_limits(constraints, TRIAL[name])
    result, walls = shared_runs.within(CHECK_LIMIT_S, lambda: crosstalk(board, constraints))
    seconds = walls[-1]
    flagged = {f.subject.split(" <- ")[0] for f in result.findings}
    pairs = crosstalk_pairs(board, constraints)
    lines = PartLines(board)
    above: list[str] = []  # solved over its bound
    missed: list[str] = []  # solved over the limit without a finding, or the other way round
    over = 0
    for victim, parts in sum_parts(pairs).items():
        bound = sum(c.estimate_pct for c in parts)
        solved = 100 * sum(r.noise for _, r in solved_sum([c for c in pairs if c.victim == victim], lines))
        over += bound > LIMIT_PCT
        above += [victim] if solved > bound + 1e-6 else []
        missed += [victim] if (solved > LIMIT_PCT + 1e-9) != (victim in flagged) else []
    ok = not above and not missed and len(flagged) == len(result.findings) and seconds < CHECK_LIMIT_S
    row: dict[str, object] = {"victims": len(sum_parts(pairs)), "bound_over": over, "solved_over": len(flagged)}
    return row | {
        "solved_above_bound": above,
        "wrong": missed,
        "seconds": seconds,
        "walls_s": walls,
        "pass": ok and over > 0,
    }


@shared_runs.once("gate38-crosstalk")
def solved_crosstalk() -> dict[str, object]:
    with ProcessPoolExecutor(max_workers=4) as pool:
        boards = dict(zip(TRIAL, pool.map(_trial, TRIAL), strict=True))
    return {"boards": boards, "pass": all(bool(b["pass"]) for b in boards.values())}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(_path(n).relative_to(ROOT)) for n in BOARDS if not _path(n).is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase38", "times": times()}  # first, alone on the machine
    result["solved_crosstalk"] = solved_crosstalk()  # timed, alone as well
    result |= shared_runs.side_by_side(outer_z0=outer_z0, phase_tests=phase_tests)
    result |= {
        "verdicts": verdicts(tier2_runs()),
        "gates": gates((5, *range(8, 38))),
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase38_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name in ("times", "outer_z0", "solved_crosstalk", "phase_tests", "verdicts", "gates"):
        print(f"{name}: {result[name]}")
    print(f"gate phase38: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
