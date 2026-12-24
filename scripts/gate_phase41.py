#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 41 gate: 0.8.0 says what the mask decides and which nets are coupled most.

Parts (all must pass):
1. Release (phase-41/03): version 0.8.0 or later in pyproject, `skewgate --version` and the goldens; CHANGELOG has the
   0.8.0 entry and the current one; the wheel installs and runs.
2. Tolerance (phase-41/01, D-196): zynq7035-som with a trial mask range of 0.0127 to 0.0254 mm gives the findings of
   the run without it, each of an outer section with its range, and the range holds the measured value.
3. Ranking (phase-41/02, D-197): on the five boards of gate 38's trial with a rise time and no limit there is no
   finding; the note's list is the five largest values that the same check reports as findings against a limit near 0.
4. Triage: each board's run compares OK with its file (gate 40's part).
5. The tests of this phase pass, none skipped.
6. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
7. Gates 5 and 8-40 pass and are fresh (D-087).
Writes evals/phase41_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import gate_phase34
import shared_runs
from gate_phase13 import gates
from gate_phase29 import BOARDS, _path, tier2_runs  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]
from gate_phase38 import TRIAL
from gate_phase40 import triage

from skewgate.board import load_board
from skewgate.board.model import Board
from skewgate.checks.t2.crosstalk import LISTED, crosstalk
from skewgate.checks.t2.impedance import impedance
from skewgate.constraints import load_constraints
from skewgate.constraints.model import Constraints
from skewgate.constraints.packs import resolve
from skewgate.constraints.schema import Group, SolderMask

ROOT = Path(__file__).resolve().parent.parent
VERSION = "0.8.0"
MASKED = "zynq7035-som"
RANK_LIMIT_S = 60.0  # five boards share four cores
SOURCE = {"document": "skewgate gate phase41", "revision": "1", "section": "trial values, not a board limit"}
TESTS = tuple(f"tests/test_{n}.py" for n in ("t3_select", "crosstalk_sum", "not_checked", "mask_tolerance"))


def release() -> dict[str, object]:
    row = gate_phase34.release()
    later = tuple(int(x) for x in str(row["pyproject"]).split(".")) >= tuple(int(x) for x in VERSION.split("."))
    entry = f"## {VERSION}" in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    return row | {"entry_0_8_0": entry, "pass": bool(row["pass"]) and later and entry}


def _load(name: str) -> tuple[Board, Constraints]:
    board = load_board(_path(name))
    constraints, _ = resolve(load_constraints(ROOT / "boards" / name / "constraints.yaml"), board)
    return board, constraints


def tolerance() -> dict[str, object]:
    board, constraints = _load(MASKED)
    mask = SolderMask.model_validate({"min_thickness": "0.0127 mm", "max_thickness": "0.0254 mm", "source": SOURCE})
    ranged = constraints.model_copy(update={"spec": constraints.spec.model_copy(update={"solder_mask": mask})})
    plain, trial = impedance(board, constraints), impedance(board, ranged)
    same = [(f.subject, f.measured) for f in plain.findings] == [(f.subject, f.measured) for f in trial.findings]
    spans: dict[str, list[float]] = {}
    held = True
    for f in trial.findings:
        got = re.search(r"; ([\d.]+) to ([\d.]+) ohm over the mask's range", f.message)
        outer = not board.copper_layers or f.layer in (board.copper_layers[0], board.copper_layers[-1])
        held = held and (got is not None) == outer
        if got is not None:
            spans[f.subject] = [float(got[1]), float(got[2])]
            held = held and spans[f.subject][0] - 0.06 <= (f.measured or 0.0) <= spans[f.subject][1] + 0.06
    ok = same and held and "mask thickness 0.0127 to 0.0254 mm" in (trial.note or "")
    return {"same_findings": same, "spans_ohm": spans, "note": trial.note, "pass": ok}


def _with(constraints: Constraints, groups: str, limit: str | None) -> Constraints:
    entry = {"name": "t", "nets": ["x"], "rise_time": "50 ps", "source": SOURCE}
    trial = Group.model_validate(entry | ({"max_crosstalk": limit} if limit else {}))
    new = {"rise_time": trial.rise_time, "max_crosstalk": trial.max_crosstalk}
    changed = tuple(
        g.model_copy(update=new) if re.search(groups, g.name, re.I) and not g.pairs else g
        for g in constraints.spec.groups
    )
    return constraints.model_copy(update={"spec": constraints.spec.model_copy(update={"groups": changed})})


def _ranking(name: str) -> dict[str, object]:
    board, constraints = _load(name)
    limits = _with(constraints, TRIAL[name], None)
    free, walls = shared_runs.within(RANK_LIMIT_S, lambda: crosstalk(board, limits))
    seconds = walls[-1]
    text = (free.note or "").partition("largest solved noise: ")[2]
    listed = [(m[1], float(m[2])) for m in re.finditer(r"(?:^|, )(\S+ <- .+?) ([\d.]+) % at ", text)]
    every = crosstalk(board, _with(constraints, TRIAL[name], "0.01 %")).findings
    want = [round(f.measured or 0.0, 1) for f in every[:LISTED]]
    ok = not free.findings and len(listed) == LISTED and seconds < RANK_LIMIT_S
    ok = ok and all(abs(a - b) < 0.11 for a, b in zip([v for _, v in listed], want, strict=True))
    return {"largest": listed[:2], "findings": len(free.findings), "seconds": seconds, "walls_s": walls, "pass": ok}


@shared_runs.once("gate41-ranking")
def ranking() -> dict[str, object]:
    with ProcessPoolExecutor(max_workers=4) as pool:
        boards = dict(zip(TRIAL, pool.map(_ranking, TRIAL), strict=True))
    return {"boards": boards, "pass": all(bool(b["pass"]) for b in boards.values())}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(_path(n).relative_to(ROOT)) for n in BOARDS if not _path(n).is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase41", "times": times()}  # first, alone on the machine
    result["ranking"] = ranking()  # timed, alone as well
    result |= shared_runs.side_by_side(release=release, tolerance=tolerance, phase_tests=phase_tests)
    result |= {"triage": triage(tier2_runs()), "gates": gates((5, *range(8, 41)))}
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase41_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name in ("times", "release", "tolerance", "ranking", "triage", "phase_tests", "gates"):
        print(f"{name}: {result[name]}")
    print(f"gate phase41: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
