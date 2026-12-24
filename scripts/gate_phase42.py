#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 42 gate: the numbers a finding gives are right when applied.

Parts (all must pass):
1. Width (phase-42/01, D-199): on the seven boards every t2.impedance finding names a width, and the width put back into
   the solve gives the target within 0.4 %: 0.2 % for a step of the solver's mesh and 0.2 % for the width, which is
   rounded to 0.001 mm (half of that at w 0.1 mm).
2. Length: seeded skew faults on two boards; the detour redrawn shorter by the stated length passes t1.skew, redrawn
   0.2 mm longer than that it does not.
3. Distance (phase-42/02, D-200): on the five trial boards of gate 38 every crosstalk finding names a distance or says
   that none is enough; tests/test_crosstalk_sum.py redraws a board with the named distance.
4. Summary (phase-42/03, D-201): on the seven boards each finding is in exactly one cause, and the own findings of
   artix-dc-scm are at most 15 lines.
5. Triage: each board's run compares OK with its file (gate 40's part).
6. The tests of this phase pass, none skipped.
7. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
8. Gates 5 and 8-41 pass and are fresh (D-087).
Writes evals/phase42_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
from typing import Any

from gate_phase13 import gates
from gate_phase29 import BOARDS, _path, tier2_runs  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]
from gate_phase38 import TRIAL
from gate_phase40 import triage
from gate_phase41 import _load, _with  # pyright: ignore[reportPrivateUsage]

from skewgate.board.model import Board
from skewgate.checks.registry import SkipCheck
from skewgate.checks.t1.skew import skew
from skewgate.checks.t2.crosstalk import crosstalk
from skewgate.checks.t2.impedance import impedance, subject
from skewgate.constraints.model import Constraints
from skewgate.eval import seed
from skewgate.report.causes import causes
from skewgate.report.model import Finding
from skewgate.sim.coupled import solve_extrapolated
from skewgate.sim.microstrip import line_z0, pair_zdiff
from skewgate.sim.select import Section, impedance_sections

ROOT = Path(__file__).resolve().parent.parent
OHM_LIMIT = 0.004
SEEDED = ("hdi-fixture", "artix-dc-scm")
MAX_CAUSES = 15
TESTS = tuple(f"tests/test_{n}.py" for n in ("t3_select", "crosstalk_sum", "causes", "report_html", "review_page"))


def _ohm(s: Section, width: float) -> float:
    if s.outer is not None:
        outer = replace(s.outer, width=width)
        return line_z0(outer) if outer.gap is None else pair_zdiff(outer)
    assert s.coupled is not None
    solved = solve_extrapolated(replace(s.coupled, width=width))
    return 2 * solved.z_odd if s.kind == "diff_impedance" else solved.z0


def _widths(name: str) -> dict[str, object]:
    board, constraints = _load(name)
    try:
        found = {f.subject: f for f in impedance(board, constraints).findings}
    except SkipCheck as exc:
        return {"findings": 0, "skipped": str(exc), "pass": True}
    worst, unnamed = 0.0, [x for x, f in found.items() if f.change is None]
    for s in impedance_sections(board, constraints):
        f = found.get(subject(s))
        if f is not None and f.change is not None and s.target is not None:
            worst = max(worst, abs(_ohm(s, f.change.mm) / s.target.target.value - 1))
    ok = not unnamed and worst < OHM_LIMIT
    return {"findings": len(found), "unnamed": unnamed, "worst_pct": round(100 * worst, 3), "pass": ok}


def widths() -> dict[str, object]:
    with ProcessPoolExecutor(max_workers=4) as pool:
        boards = dict(zip(BOARDS, pool.map(_widths, BOARDS), strict=True))
    total = sum(int(str(b["findings"])) for b in boards.values())
    return {"boards": boards, "findings": total, "pass": total > 0 and all(bool(b["pass"]) for b in boards.values())}


def _skews(board: Board, constraints: Constraints) -> dict[str, Finding]:
    return {f.subject: f for f in skew(board, constraints).findings if f.rule_id == "t1.skew"}


def _detour(board: Board, constraints: Constraints, height: float, baseline: set[tuple[str, str]]) -> tuple[Board, str]:
    kept, seed.DETOUR_MM = seed.DETOUR_MM, height
    try:
        (variant,) = seed.lengthen(board, constraints, baseline, 1)
    finally:
        seed.DETOUR_MM = kept
    return variant.board, variant.expected[0][1]


def lengths() -> dict[str, object]:
    boards: dict[str, dict[str, object]] = {}
    for name in SEEDED:
        board, constraints = _load(name)
        baseline = {("t1.skew", net) for net in _skews(board, constraints)}
        faulty, net = _detour(board, constraints, seed.DETOUR_MM, baseline)
        change = _skews(faulty, constraints)[net].change
        assert change is not None
        right = seed.DETOUR_MM - (change.mm + 0.01) / 2  # the detour goes out and back; 0.01 mm for rounding
        passes = net not in _skews(_detour(board, constraints, right, baseline)[0], constraints)
        fails = net in _skews(_detour(board, constraints, right + 0.1, baseline)[0], constraints)
        ok = change.action == "shorten" and passes and fails
        boards[name] = {
            "net": net,
            "change": [change.action, change.mm],
            "passes": passes,
            "short_of_it": fails,
            "pass": ok,
        }
    return {"boards": boards, "pass": all(bool(b["pass"]) for b in boards.values())}


def _distances(name: str) -> dict[str, object]:
    board, constraints = _load(name)
    found = crosstalk(board, _with(constraints, TRIAL[name], "5 %")).findings
    named = [f.change.mm for f in found if f.change is not None and f.change.action == "move away"]
    none = sum("no distance to these aggressors" in f.message for f in found)
    row: dict[str, object] = {"findings": len(found), "named": len(named), "none_enough": none}
    return row | {"largest_mm": max(named, default=0.0), "pass": len(named) + none == len(found)}


def distances() -> dict[str, object]:
    with ProcessPoolExecutor(max_workers=4) as pool:
        boards = dict(zip(TRIAL, pool.map(_distances, TRIAL), strict=True))
    named = sum(int(str(b["named"])) for b in boards.values())
    return {"boards": boards, "named": named, "pass": named > 0 and all(bool(b["pass"]) for b in boards.values())}


def summary(runs: dict[str, dict[str, Any]]) -> dict[str, object]:
    boards: dict[str, dict[str, object]] = {}
    for name, data in runs.items():
        found = tuple(Finding.model_validate(f) for f in data["findings"])
        lines = causes(found)
        once = sorted(id(f) for c in lines for f in c.findings) == sorted(id(f) for f in found)
        own = [c for c in lines if not c.rule_id.startswith("kicad.")]
        row = {"own_findings": sum(len(c.findings) for c in own), "own_causes": len(own), "each_once": once}
        boards[name] = row | {"pass": once}
    few = int(str(boards["artix-dc-scm"]["own_causes"])) <= MAX_CAUSES
    return {"boards": boards, "pass": few and all(bool(b["pass"]) for b in boards.values())}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(_path(n).relative_to(ROOT)) for n in BOARDS if not _path(n).is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase42", "times": times()}  # first, alone on the machine
    runs = tier2_runs()
    result |= {"widths": widths(), "lengths": lengths(), "distances": distances(), "summary": summary(runs)}
    result |= {"triage": triage(runs), "phase_tests": phase_tests(), "gates": gates((5, *range(8, 42)))}
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase42_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name in ("times", "widths", "lengths", "distances", "summary", "triage", "phase_tests", "gates"):
        print(f"{name}: {result[name]}")
    print(f"gate phase42: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
