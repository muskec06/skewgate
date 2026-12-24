#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 43 gate: the plane checks see the copper that is in the board file.

Parts (all must pass):
1. Point test (phase-43/01, D-203): on the five boards with stored fills `Planes.over` agrees at 20,000 random points
   per plane layer with a second method: contours read from the raw text by a regular expression, a vertical ray in
   plain Python over a grid of edges.
2. Gaps (phase-43/02, D-204): at the place of every t2.reference_plane finding the raw contours hold no copper of the
   reference nets on either adjacent layer.
3. Seeded: a 1 mm slot cut into the fills under a net that has no gap is found, two nets on two boards.
4. Open nets (phase-43/03): nets with more than one island against KiCad's own unconnected items; each difference is one
   that docs/triage explains.
5. Triage: each board's run compares OK with its file (gate 40's part).
6. The tests of this phase pass, none skipped.
7. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
8. Gates 5 and 8-42 pass and are fresh (D-087).
Writes evals/phase43_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
from gate_phase13 import gates
from gate_phase29 import BOARDS, _path, tier2_runs  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]
from gate_phase40 import triage
from gate_phase41 import _load  # pyright: ignore[reportPrivateUsage]

from skewgate.board.planes import Planes
from skewgate.checks.t2.reference import reference_plane
from skewgate.eval.seed import plane_gap

ROOT = Path(__file__).resolve().parent.parent
FILLED = ("artix-dc-scm", "butterstick", "data-center-dram-tester", "zynq7020-som", "zynq7035-som")
SEEDED = ("butterstick", "zynq7020-som")
POINTS = 20_000
EXPLAINED = {("zynq7035-som", "+1V5_DDR_2")}  # C111.1, 0.003 mm of overlap (docs/triage/zynq7035-som.md)
CELL = 0.25  # mm, columns of the edge grid
TESTS = tuple(f"tests/test_{n}.py" for n in ("planes", "reference", "connectivity", "return_via"))
Columns = dict[int, list[tuple[float, float, float, float]]]


def _raw(name: str, nets: set[str]) -> dict[str, list[Columns]]:
    """layer -> the contours of `nets` as columns of edges, from the text of the file alone."""
    text = _path(name).read_text(encoding="utf-8")
    codes = dict(re.findall(r'\n\s*\(net (\d+) "((?:[^"\\]|\\.)*)"\)', text))
    out: dict[str, list[Columns]] = defaultdict(list)
    for zone in re.split(r"\n(?:\t|  )\(zone\b", text)[1:]:
        m = re.search(r'\(net_name "([^"]*)"\)', zone) or re.search(r'\(net "([^"]*)"\)', zone)
        code = re.search(r"\(net (\d+)\)", zone)
        net = m[1] if m else codes.get(code[1], "") if code else ""
        if net not in nets:
            continue
        end = re.search(r"\n(?:\t|  )\)", zone)  # tabs since KiCad 8, two blanks before
        assert end
        zone = zone[: end.start()]
        for part in zone.split("(filled_polygon")[1:]:
            layer = re.search(r'\(layer "([^"]+)"\)', part)
            pts = [(float(x), float(y)) for x, y in re.findall(r"\(xy (\S+) ([^\s)]+)\)", part)]
            assert layer
            columns: Columns = defaultdict(list)
            for (ax, ay), (bx, by) in zip(pts, [*pts[1:], pts[0]], strict=True):
                if ax != bx:
                    for k in range(int(min(ax, bx) // CELL), int(max(ax, bx) // CELL) + 1):
                        columns[k].append((ax, ay, bx, by))
            out[layer[1]].append(columns)
    return out


def _covered(contours: list[Columns], x: float, y: float) -> bool:
    """A vertical ray upwards crosses one of the contours an odd number of times."""
    for columns in contours:
        odd = False
        for ax, ay, bx, by in columns.get(int(x // CELL), ()):
            if (ax > x) != (bx > x) and ay + (x - ax) * (by - ay) / (bx - ax) > y:
                odd = not odd
        if odd:
            return True
    return False


def _board(name: str) -> dict[str, object]:
    board, constraints = _load(name)
    nets = tuple(sorted({n for g in constraints.spec.groups for n in g.reference}))
    raw, planes = _raw(name, set(nets)), Planes(board, nets)
    corners = np.asarray([(p.x, p.y) for z in board.zones if z.net in nets for p in z.outline], dtype=np.float64)
    rng, differ, tested, share = np.random.default_rng(43), 0, 0, []
    for layer in sorted(raw):
        points = rng.uniform(corners.min(axis=0), corners.max(axis=0), (POINTS, 2))
        ours = planes.over(points, nets, [layer])
        theirs = np.asarray([_covered(raw[layer], x, y) for x, y in points.tolist()])
        differ += int((ours != theirs).sum())
        tested += POINTS
        share.append(float(ours.mean()))
    copper = list(board.copper_layers)
    found = reference_plane(board, constraints).findings
    wrong: list[str] = []
    for f in found:
        assert f.x is not None and f.y is not None and f.layer is not None
        i = copper.index(f.layer)
        near = [copper[j] for j in (i - 1, i + 1) if 0 <= j < len(copper)]
        if any(_covered(raw.get(la, []), f.x, f.y) for la in near):
            wrong.append(f.subject)
    return {
        "layers": len(raw),
        "points": tested,
        "differ": differ,
        "copper_share": round(sum(share) / max(1, len(share)), 3),
        "findings": len(found),
        "errors": sum(f.severity.value == "error" for f in found),
        "longest_mm": max((f.measured or 0.0 for f in found), default=0.0),
        "wrong": wrong,
        "pass": differ == 0 and not wrong and tested > 0,
    }


def fills() -> dict[str, object]:
    with ProcessPoolExecutor(max_workers=4) as pool:
        boards = dict(zip(FILLED, pool.map(_board, FILLED), strict=True))
    return {"boards": boards, "pass": all(bool(b["pass"]) for b in boards.values())}


def seeded() -> dict[str, object]:
    rows: dict[str, dict[str, object]] = {}
    for name in SEEDED:
        board, constraints = _load(name)
        before = {(f.rule_id, f.subject) for f in reference_plane(board, constraints).findings}
        variants = plane_gap(board, constraints, before, 2)
        got = {
            v.expected[0][1]: {f.subject: f.measured for f in reference_plane(v.board, constraints).findings}
            for v in variants
        }
        hit = {net: found.get(net) for net, found in got.items()}
        rows[name] = {"gap_mm": hit, "pass": len(hit) == 2 and all(v is not None and v >= 0.9 for v in hit.values())}
    return {"boards": rows, "pass": all(bool(r["pass"]) for r in rows.values())}


def open_nets(runs: dict[str, dict[str, Any]]) -> dict[str, object]:
    rows: dict[str, dict[str, object]] = {}
    for name in FILLED:
        found = runs[name]["findings"]
        ours = sorted(f["subject"] for f in found if f["rule_id"] == "t1.open_net")
        kicad = sum(f["rule_id"] == "kicad.unconnected_items" for f in found)
        left = [net for net in ours if (name, net) not in EXPLAINED]
        rows[name] = {"ours": ours, "kicad": kicad, "unexplained": left, "pass": not left and kicad == 0}
    return {"boards": rows, "pass": all(bool(r["pass"]) for r in rows.values())}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(_path(n).relative_to(ROOT)) for n in BOARDS if not _path(n).is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase43", "times": times()}  # first, alone on the machine
    runs = tier2_runs()
    result |= {"fills": fills(), "seeded": seeded(), "open_nets": open_nets(runs), "triage": triage(runs)}
    result |= {"phase_tests": phase_tests(), "gates": gates((5, *range(8, 43)))}
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase43_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name in ("times", "fills", "seeded", "open_nets", "triage", "phase_tests", "gates"):
        print(f"{name}: {result[name]}")
    print(f"gate phase43: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
