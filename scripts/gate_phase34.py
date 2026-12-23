#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 34 gate: 0.5.0 is what the documents describe.

Parts (all must pass):
1. Release (phase-34/03): version 0.5.0 or later in pyproject, `skewgate --version` and the goldens;
   CHANGELOG has the 0.5.0 entry and the current one; the wheel installs and runs.
2. Documents: the commands of the user documents exist, those of docs/quickstart.md and docs/review.md run
   with their stated exit codes, and the excerpts of docs/review.md are current.
3. Rules (phase-34/01, D-169): the tests of missing package data and of the net class run, those with
   KiCad 10 too, none skipped.
4. Crosstalk trial (phase-34/02, D-170; 50 ps, 5 %, as in docs/triage/pack-sources.md) on artix-dc-scm and
   butterstick (three pads per DQ net): most pairs are placed in time, and the screen is at or above the
   solve for every aggressor of every DQ/DM net. The numbers are recorded.
5. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
6. Verdicts: every own T2 finding on the six boards has a true or undecided verdict.
7. Gates 5 and 8-33 pass and are fresh (scripts/run_gates.py, D-087).
Writes evals/phase34_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import json
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import gate_phase19
from gate_phase13 import gates
from gate_phase29 import BOARDS, _path, _run, verdicts  # pyright: ignore[reportPrivateUsage]
from gate_phase31 import documents
from gate_phase32 import _compare, _pytest, times  # pyright: ignore[reportPrivateUsage]

from skewgate.board import load_board
from skewgate.constraints import load_constraints
from skewgate.constraints.packs import resolve
from skewgate.constraints.schema import Group
from skewgate.sim.select import Section, crosstalk_candidates

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "gate34"
VERSION = "0.5.0"
LIMIT_PCT = 5.0
TRIAL = ("artix-dc-scm", "butterstick")
MIN_PLACED = 0.8  # share of the summed aggressors whose pieces all have an arrival time
RULE_TESTS = ("tests/test_net_class.py", "tests/test_kicad_skew.py", "tests/test_kicad_pro.py")


def release() -> dict[str, object]:
    """Gate 19's release part (current version everywhere, wheel), for 0.5.0 or later."""
    result = gate_phase19.release()
    later = tuple(int(x) for x in str(result["pyproject"]).split(".")) >= (0, 5, 0)
    entry = f"## {VERSION}" in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    return result | {"entry_0_5_0": entry, "pass": bool(result["pass"]) and later and entry}


def rule_tests() -> dict[str, object]:
    code, last = _pytest(*RULE_TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def _sections(name: str) -> list[Section]:
    """One section per DQ/DM net: the strongest aggressor and the others summed with it."""
    board = load_board(_path(name))
    constraints, _ = resolve(load_constraints(ROOT / "boards" / name / "constraints.yaml"), board)
    source = {"document": "skewgate gate phase34", "revision": "1", "section": "trial values, not a board limit"}
    trial = Group.model_validate(
        {"name": "t", "nets": ["x"], "rise_time": "50 ps", "max_crosstalk": f"{LIMIT_PCT:g} %", "source": source}
    )
    new = {"rise_time": trial.rise_time, "max_crosstalk": trial.max_crosstalk}
    groups = tuple(
        g.model_copy(update=new) if re.search(r"DQ_?lane|LANE\d", g.name, re.I) and not g.pairs else g
        for g in constraints.spec.groups
    )
    spec = constraints.spec.model_copy(update={"groups": groups})
    first: dict[str, Section] = {}
    for s in crosstalk_candidates(board, constraints.model_copy(update={"spec": spec})):
        first.setdefault(s.net, s)
    return list(first.values())


def _median(values: list[float]) -> float:
    return round(sorted(values)[len(values) // 2], 1)


def trial() -> dict[str, object]:
    boards: dict[str, dict[str, object]] = {}
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        sections = dict(zip(TRIAL, pool.map(_sections, TRIAL), strict=True))
        rows = {n: pool.map(_compare, found) for n, found in sections.items()}
        for name, result in rows.items():
            done = sorted(result)
            parts = [p for s in sections[name] for p in s.parts]
            placed = sum(all(x.arrival is not None for x in p.pieces) for p in parts)
            low = [net for net, _, _, above in done if not above]
            boards[name] = {
                "nets": len(done),
                "aggressors_placed": f"{placed} of {len(parts)}",
                "median_screen_pct": _median([a for _, a, _, _ in done]),
                "median_solve_pct": _median([b for _, _, b, _ in done]),
                "largest_solve_pct": round(max(b for _, _, b, _ in done), 1),
                "over_limit_solve": sum(b > LIMIT_PCT for _, _, b, _ in done),
                "screen_below_solve": low,
                "pass": bool(done) and not low and placed >= MIN_PLACED * len(parts),
            }
    return {"boards": boards, "pass": all(bool(b["pass"]) for b in boards.values())}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    missing = [str(_path(n).relative_to(ROOT)) for n in BOARDS if not _path(n).is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase34", "times": times()}  # first, alone on the machine
    with ThreadPoolExecutor(3) as pool:
        futures = {n: pool.submit(_run, n, 2, OUT / f"t2-{n}") for n in BOARDS}
    runs = {n: f.result()[1] for n, f in futures.items()}
    result |= {
        "release": release(),
        "documents": documents(),
        "rule_tests": rule_tests(),
        "trial": trial(),
        "verdicts": verdicts(runs),
        "gates": gates((5, *range(8, 34))),
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase34_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name in ("times", "release", "documents", "rule_tests", "trial", "verdicts", "gates"):
        print(f"{name}: {result[name]}")
    print(f"gate phase34: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
