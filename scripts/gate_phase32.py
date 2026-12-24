#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 32 gate: coupled noise is added up along the route, in the screen and in the solve.

Parts (all must pass):
1. Model (phase-32/01 and 02, D-160, D-161): the hand-calculated tests, with the constant-gap value of
   the old closed form.
2. Trial on artix-dc-scm (50 ps, 5 %, as in docs/triage/pack-sources.md): for every aggressor of every
   DQ/DM net the screen is at or above the solve; nets over the limit are recorded.
3. Emitted rules (phase-32/03, D-162): KiCad reads the files (probe rule). A KiCad older than 10 skips
   the files with limits in ps; the skips are recorded.
4. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
5. Verdicts: every own T2 finding on the six boards has a true or undecided verdict.
6. Gates 5 and 8-31 pass and are fresh (scripts/run_gates.py, D-087).
Writes evals/phase32_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import shared_runs
from gate_phase13 import gates
from gate_phase29 import BOARDS, _path, _run, tier2_runs, verdicts  # pyright: ignore[reportPrivateUsage]

from skewgate.board import load_board
from skewgate.constraints import load_constraints
from skewgate.constraints.packs import resolve
from skewgate.constraints.schema import Group
from skewgate.sim.noise import CrosstalkPart, add_up, solve_part
from skewgate.sim.select import Section, crosstalk_candidates

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "gate32"
REFERENCE = "artix-dc-scm"
LIMIT_PCT = 5.0
T2_BUDGET_S = 300.0
MODEL_TESTS = ("tests/test_crosstalk_route.py", "tests/test_crosstalk_sum.py", "tests/test_crosstalk.py")
RULE_TESTS = ("tests/test_emit_board.py", "tests/test_kicad_dru.py")


def _pytest(*args: str) -> tuple[int, str]:
    return shared_runs.pytest_files(*args)


def model() -> dict[str, object]:
    code, last = _pytest(*MODEL_TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def _trial_sections() -> list[Section]:
    """One section per DQ/DM net: the strongest aggressor and the others summed with it."""
    board = load_board(_path(REFERENCE))
    constraints, _ = resolve(load_constraints(ROOT / "boards" / REFERENCE / "constraints.yaml"), board)
    source = {"document": "skewgate gate phase32", "revision": "1", "section": "trial values, not a board limit"}
    trial = Group.model_validate(
        {"name": "t", "nets": ["x"], "rise_time": "50 ps", "max_crosstalk": f"{LIMIT_PCT:g} %", "source": source}
    )
    new = {"rise_time": trial.rise_time, "max_crosstalk": trial.max_crosstalk}
    groups = tuple(
        g.model_copy(update=new) if re.search(r"DQ_?lane", g.name, re.I) and not g.pairs else g
        for g in constraints.spec.groups
    )
    spec = constraints.spec.model_copy(update={"groups": groups})
    first: dict[str, Section] = {}
    for s in crosstalk_candidates(board, constraints.model_copy(update={"spec": spec})):
        first.setdefault(s.net, s)
    return list(first.values())


def _noise(part: CrosstalkPart) -> tuple[float, float]:
    """(screen, solve) of one aggressor, as fractions."""
    return add_up(part.pieces, [x.bound for x in part.pieces], part.rise_ps)[0], solve_part(part).noise


def compare_all(sections: list[Section]) -> list[tuple[str, float, float, bool]]:
    """(net, screen %, solve %, screen >= solve for each aggressor) per section. The aggressors are solved
    side by side; gate 34 takes the ones solved here on the same code (D-174)."""
    parts = [p for s in sections for p in s.parts]
    with ProcessPoolExecutor(os.cpu_count()) as pool:

        def solve(new: list[CrosstalkPart]) -> list[tuple[float, float]]:
            order = sorted(range(len(new)), key=lambda i: -len(set(new[i].lines)))  # the longest first
            done = dict(zip(order, pool.map(_noise, [new[i] for i in order]), strict=True))
            return [done[i] for i in range(len(new))]

        noise = iter(shared_runs.solved("crosstalk-trial", parts, solve))
    rows: list[tuple[str, float, float, bool]] = []
    for s in sections:
        mine = [next(noise) for _ in s.parts]
        above = all(a + 1e-9 >= b for a, b in mine)
        rows.append((s.net, 100 * sum(a for a, _ in mine), 100 * sum(b for _, b in mine), above))
    return rows


def trial() -> dict[str, object]:
    sections = _trial_sections()
    rows = sorted(compare_all(sections))
    low = [net for net, _, _, above in rows if not above]
    return {
        "nets": len(rows),
        "over_limit_screen": sum(a > LIMIT_PCT for _, a, _, _ in rows),
        "over_limit_solve": sum(b > LIMIT_PCT for _, _, b, _ in rows),
        "largest_solve_pct": round(max((b for _, _, b, _ in rows), default=0.0), 1),
        "screen_below_solve": low,
        "pass": bool(rows) and not low,
    }


def emitted_rules() -> dict[str, object]:
    code, last = _pytest("-m", "kicad", *RULE_TESTS)
    version = subprocess.run(["kicad-cli", "version"], capture_output=True, text=True, check=False).stdout.strip()
    old = version.split(".")[0] in ("8", "9")
    return {"kicad_cli": version, "pytest": last, "pass": code == 0 and (old or "skipped" not in last)}


def t2_walls() -> list[float]:
    """Seconds of tier 2 on the reference board, measured once per code; the first call must be alone on the machine."""
    OUT.mkdir(parents=True, exist_ok=True)
    return shared_runs.timed("t2-reference", T2_BUDGET_S, lambda: _run(REFERENCE, 2, OUT / "t2-alone")[0])


def times() -> dict[str, object]:
    t1 = json.loads((ROOT / "evals" / "phase30_gate.json").read_text(encoding="utf-8"))["t1_wall"]
    walls = t2_walls()
    t2 = walls[-1]
    ok = bool(t1["pass"]) and t2 < T2_BUDGET_S
    row: dict[str, object] = {"t1_wall_s": t1["wall_s"], "t1_budget_s": t1["budget_s"]}
    return row | {"t2_wall_s": t2, "t2_walls_s": walls, "t2_budget_s": T2_BUDGET_S, "pass": ok}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    missing = [str(_path(n).relative_to(ROOT)) for n in BOARDS if not _path(n).is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase32", "times": times()}  # first, alone on the machine
    runs = tier2_runs()
    result |= {
        "model": model(),
        "trial": trial(),
        "emitted_rules": emitted_rules(),
        "verdicts": verdicts(runs),
        "gates": gates((5, *range(8, 32))),
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase32_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name in ("times", "model", "trial", "emitted_rules", "verdicts", "gates"):
        print(f"{name}: {result[name]}")
    print(f"gate phase32: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
