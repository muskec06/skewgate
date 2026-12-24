#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 45 gate: what the checks take from the board file is sound.

Parts (all must pass):
1. Stale fills (phase-45/01): no t1.stale_fill finding on the five boards with stored fills; a via written into the file
   text of each, in the middle of a ground fill, gives exactly one finding there. On the smallest file KiCad's own DRC,
   run without refilling, reports the same via against the zone.
2. Planes in init (phase-45/02): the layers proposed for boards with committed layer roles are the committed ones.
   A net proposed on top has copper there, one left out has next to none (1 % of the board, measured by points).
3. Mask on broadside outer pairs (phase-45/03): 24 cross-sections; the mask raises Kb on each, by less than 25 %, and
   the grid with half the cells agrees within 2 %.
4. Triage: each board's run compares OK with its file (gate 40's part).
5. The tests of this phase pass, none skipped.
6. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
7. Gates 5 and 8-44 pass and are fresh (D-087).
Writes evals/phase45_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import itertools
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
from gate_phase13 import gates
from gate_phase29 import BOARDS, _path, tier2_runs  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]
from gate_phase40 import triage
from gate_phase41 import _load  # pyright: ignore[reportPrivateUsage]
from gate_phase43 import FILLED

from skewgate.board.kicad_drc import find_kicad_cli
from skewgate.board.load import load_board
from skewgate.board.model import Board
from skewgate.board.planes import Planes
from skewgate.checks.registry import CheckResult
from skewgate.checks.t1.stale_fill import stale_fill
from skewgate.constraints.init import layer_roles
from skewgate.sim.coupled import CoupledLine, solve_extrapolated

ROOT = Path(__file__).resolve().parent.parent
KICAD_BOARD = "zynq7020-som"
TESTS = tuple(f"tests/test_{n}.py" for n in ("stale_fill", "constraints_init", "coupled"))


def _middle(board: Board) -> tuple[float, float, str]:
    """A point with ground copper 0.6 mm around it on the first inner layer, and the ground net."""
    layer = board.copper_layers[1]
    net = next(z.net for z in board.zones if z.net and z.net.endswith("GND") and layer in z.layers)
    extent = board.extent()
    assert extent is not None
    x0, y0, x1, y1 = extent
    grid = np.array([(x, y) for x in np.linspace(x0, x1, 80) for y in np.linspace(y0, y1, 80)])
    turns = [(0.6 * np.cos(a), 0.6 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 12, endpoint=False)]
    planes = Planes(board, [net])
    good = np.all([planes.over(grid + np.array(d), [net], [layer]) for d in [(0.0, 0.0), *turns]], axis=0)
    centre = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
    x, y = grid[good][np.argmin(np.hypot(*(grid[good] - centre).T))]
    return round(float(x), 3), round(float(y), 3), net


def _signal(text: str, board: Board) -> tuple[str, str]:
    """A routed net without a zone, and how this file writes it in a via."""
    zones = {z.net for z in board.zones}
    net = next(s.net for s in board.segments if s.net and s.net not in zones and '"' not in s.net)
    head = text.find("\n\t(net ") if text.find("\n\t(net ") >= 0 else text.find("\n  (net ")
    if head < 0:  # KiCad 10 files name the net in place
        return net, f'(net "{net}")'
    at = text.index(f' "{net}")', head)
    return net, f"(net {text[text.rindex(' ', 0, at) + 1 : at]})"


def _drc(path: Path, x: float, y: float) -> list[str]:
    cli = find_kicad_cli()
    assert cli is not None, "kicad-cli missing"
    out = path.with_suffix(".json")
    subprocess.run(
        [str(cli), "pcb", "drc", "--format", "json", "-o", str(out), str(path)], check=True, capture_output=True
    )
    found = json.loads(out.read_text())["violations"]
    here = [
        v
        for v in found
        if any(abs(i["pos"]["x"] - x) < 0.01 and abs(i["pos"]["y"] - y) < 0.01 for i in v["items"])
        and any("zone" in i["description"].lower() for i in v["items"])
    ]
    return sorted({v["type"] for v in here})


def stale(runs: dict[str, dict[str, Any]]) -> dict[str, object]:
    rows: dict[str, dict[str, object]] = {}
    for name in FILLED:
        own = [f["subject"] for f in runs[name]["findings"] if f["rule_id"] == "t1.stale_fill"]
        ran = any(c["rule_id"] == "t1.stale_fill" and c["status"] == "ok" for c in runs[name]["checks"])
        board, constraints = _load(name)
        x, y, ground = _middle(board)
        text = _path(name).read_text(encoding="utf-8")
        net, written = _signal(text, board)
        via = f'(via (at {x} {y}) (size 0.45) (drill 0.2) (layers "F.Cu" "B.Cu") {written})\n'
        end = text.rindex(")")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / _path(name).name
            path.write_text(text[:end] + via + text[end:], encoding="utf-8")
            result = stale_fill(load_board(path), constraints)
            kicad = _drc(path, x, y) if name == KICAD_BOARD else None
        assert isinstance(result, CheckResult)
        got = [(f.subject, f.layer, f.x, f.y, f.measured) for f in result.findings]
        first = (ground, board.copper_layers[1], x, y, 1.0)
        hit = first in got and all(g[2:] == first[2:] for g in got)
        rows[name] = {"as_committed": own, "seeded_net": net, "found": [f"{g[0]} {g[1]}" for g in got]}
        rows[name] |= {"kicad": kicad, "pass": ran and not own and hit and kicad != []}
    return {"boards": rows, "pass": all(bool(r["pass"]) for r in rows.values())}


def _cover(board: Board, layer: str, net: str) -> float:
    """Share of the board that the net's fills cover on the layer, by points."""
    extent = board.extent()
    assert extent is not None
    x0, y0, x1, y1 = extent
    grid = np.array([(x, y) for x in np.linspace(x0, x1, 300) for y in np.linspace(y0, y1, 300)])
    return float(np.mean(Planes(board, [net]).over(grid, [net], [layer])))


def planes_in_init() -> dict[str, object]:
    rows: dict[str, dict[str, object]] = {}
    for name in BOARDS:
        board, constraints = _load(name)
        want = {la.name: set(la.nets) for la in constraints.spec.layers if la.role in ("plane", "mixed")}
        got = {layer: set(nets) for layer, _, nets in layer_roles(board)}
        if not want:
            rows[name] = {"proposed": sorted(got), "committed": None, "pass": bool(got)}
            continue
        both = [la for la in want if la in got]
        added = {f"{la} {n}": round(_cover(board, la, n), 4) for la in both for n in sorted(got[la] - want[la])}
        left = {f"{la} {n}": round(_cover(board, la, n), 4) for la in both for n in sorted(want[la] - got[la])}
        ok = set(want) == set(got) and all(v > 0.005 for v in added.values()) and all(v < 0.015 for v in left.values())
        rows[name] = {"proposed": sorted(got), "committed": sorted(want), "added": added, "left_out": left, "pass": ok}
    return {"boards": rows, "pass": all(bool(r["pass"]) for r in rows.values())}


def broadside() -> dict[str, object]:
    rise: list[float] = []
    grid: list[float] = []
    for width, height, sep, gap in itertools.product((0.1, 0.15), (0.1, 0.2), (0.075, 0.12), (-0.1, 0.05, 0.3)):
        bare = solve_extrapolated(CoupledLine(width, gap, height, 4.2, 0.035, sep=sep)).kb
        line = CoupledLine(width, gap, height, 4.2, 0.035, sep=sep, mask=0.0254, mask_eps_r=3.5)
        masked = solve_extrapolated(line).kb
        rise.append(100 * (masked / bare - 1))
        grid.append(100 * abs(solve_extrapolated(line, 5).kb / masked - 1))
    row = {
        "sections": len(rise),
        "rise_pct": [round(min(rise), 1), round(max(rise), 1)],
        "grid_pct": round(max(grid), 2),
    }
    return {**row, "pass": min(rise) > 0 and max(rise) < 25 and max(grid) < 2}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(_path(n).relative_to(ROOT)) for n in BOARDS if not _path(n).is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase45", "times": times()}  # first, alone on the machine
    runs = tier2_runs()
    result |= {"stale": stale(runs), "planes_in_init": planes_in_init(), "broadside": broadside()}
    result |= {"triage": triage(runs), "phase_tests": phase_tests(), "gates": gates((5, *range(8, 45)))}
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase45_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name in ("times", "stale", "planes_in_init", "broadside", "triage", "phase_tests", "gates"):
        print(f"{name}: {result[name]}")
    print(f"gate phase45: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
