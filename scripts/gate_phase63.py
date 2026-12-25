#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 63 gate: copper that leads nowhere.

Parts (all must pass):
1. Track stubs (D-271): none on group nets of the nine boards. On a copy of each with a branch of 1 mm off the longest
   straight track of up to ten group nets, a finding on each of these nets and on no other, with a length of 1 mm. A
   branch that another track or pad of the net takes up is left out of the count; at least 60 are left on all boards.
2. Release 0.19.0 and the report of 0.18.0 (gate 58's release and old_report).
3. Gate 62's connections and shown_names, gate 61's places and large, gate 60's loading, layer_names and functions, gate
   59's altium, allegro and same_packs, gate 58's drawn, named and two_readers, gate 57's stubs, returns, sheets and
   to_fill, gate 56's report_first, gate 55's packs, parts and no_pack, gate 53's pack and lpddr4, gate 49's names, gate
   51's memories, gate 50's series, gate 47's init.
4. Triage: each board's run compares OK with its file.
5. The tests of this phase pass, none skipped.
6. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
7. Gates 5 and 8-62 pass, are fresh (D-087) and took under 30 min of wall time together (D-243).
Writes evals/phase63_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import gate_phase46
import gate_phase47
import gate_phase49
import gate_phase50
import gate_phase51
import gate_phase53
import gate_phase55
import gate_phase56
import gate_phase57
import gate_phase58
import gate_phase59
import gate_phase60
import gate_phase61
import gate_phase62
import shared_runs
from gate_phase29 import BOARDS, _path, tier2_runs  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]
from gate_phase40 import triage
from gate_phase59 import Loaded  # pyright: ignore[reportPrivateUsage]

from skewgate.board.graph import Item, net_items, path_dist, path_gap
from skewgate.board.model import Board, Point, Segment
from skewgate.checks.t2.track_stub import group_of, track_stub

ROOT = Path(__file__).resolve().parent.parent
VERSION = "0.19.0"
OLD = "0.18.0"
NAMES = ("track_stub", "connectivity", "methods", "report_html", "findings_diff", "shown_names")
TESTS = tuple(f"tests/test_{n}.py" for n in NAMES)
MARKS = ("not kicad", "kicad")
SEEDS, BRANCH = 10, 1.0


def _branch(board: Board, items: list[Item]) -> Segment | None:
    """A track of BRANCH mm square off the middle of the net's longest straight one, clear of the net's other copper."""
    straight = [board.segments[i.index] for i in items if i.kind == "track" and len(i.path) == 2]
    if not straight:
        return None
    long = max(straight, key=lambda s: math.dist((s.start.x, s.start.y), (s.end.x, s.end.y)))
    dx, dy = long.end.x - long.start.x, long.end.y - long.start.y
    length = math.hypot(dx, dy)
    if length < 2 * long.width:
        return None
    mid = Point(x=(long.start.x + long.end.x) / 2, y=(long.start.y + long.end.y) / 2)
    end = Point(x=mid.x - dy / length * BRANCH, y=mid.y + dx / length * BRANCH)
    new = long.model_copy(update={"start": mid, "end": end})
    path = ((mid.x, mid.y), (end.x, end.y))
    for item in items:
        if long.layer not in item.layers or (item.kind == "track" and board_segment(board, item) is long):
            continue
        reach = (item.width + new.width) / 2 + max(item.half)
        shape = item.path or ((item.center,) if item.center else item.outline)
        if any(path_dist(p, path) <= reach for p in shape) or (item.path and path_gap(path, item.path) <= reach):
            return None
    return new


def board_segment(board: Board, item: Item) -> Segment | None:
    return board.segments[item.index] if item.index < len(board.segments) else None


@shared_runs.once("gate63-track-stubs")
def track_stubs(boards: Loaded) -> dict[str, object]:
    rows: dict[str, object] = {}
    ok, total = True, 0
    for name, (_, board, constraints) in boards.items():
        clean = track_stub(board, constraints).findings
        new: dict[str, Segment] = {}
        for net, items in sorted(net_items(board).items()):
            if len(new) < SEEDS and group_of(constraints, net) and (seg := _branch(board, items)):
                new[net] = seg
        seeded = board.model_copy(update={"segments": (*board.segments, *new.values())})
        found = {f.subject: f.measured or 0.0 for f in track_stub(seeded, constraints).findings}
        right = set(found) == set(new) and all(abs(v - BRANCH) <= 0.011 for v in found.values())
        rows[name] = {"clean": len(clean), "seeded": len(new), "found": len(found), "right": right}
        ok = ok and not clean and right
        total += len(new)
    return {"boards": rows, "seeded": total, "pass": ok and total >= 60}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(p.relative_to(ROOT)) for p in (*map(_path, BOARDS), gate_phase53.PCB) if not p.is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase63", "times": times()}  # first, alone on the machine
    runs = tier2_runs() | shared_runs.tier2([gate_phase47.FIXTURE, gate_phase53.BOARD])
    gate_phase46.CHAIN = (5, *range(8, 63))
    boards = gate_phase57._loaded()  # pyright: ignore[reportPrivateUsage]
    result |= {
        "release": gate_phase58.release(VERSION),
        "old_report": gate_phase58.old_report(runs["flyby-fixture"], OLD),
        "track_stubs": track_stubs(boards),
        "connections": gate_phase62.connections(boards),
        "shown_names": gate_phase62.shown_names(boards, runs),
        "places": gate_phase61.places(boards),
        "large": gate_phase61.large(boards),
        "loading": gate_phase60.loading(boards),
        "layer_names": gate_phase60.layer_names(boards),
        "functions": gate_phase60.functions(boards),
        "altium": gate_phase59.altium(boards),
        "allegro": gate_phase59.allegro(boards),
        "same_packs": gate_phase59.same_packs(boards),
        "drawn": gate_phase58.drawn(boards),
        "named": gate_phase58.named(boards),
        "two_readers": gate_phase58.two_readers(boards),
        "stubs": gate_phase57.stubs(boards),
        "returns": gate_phase57.returns(boards),
        "sheets": gate_phase57.sheets(boards),
        "to_fill": gate_phase57.to_fill(boards),
        "report_first": gate_phase56.report_first(runs),
        "packs": gate_phase55.packs(),
        "parts": gate_phase55.parts(),
        "no_pack": gate_phase55.no_pack(),
        "lpddr4_pack": gate_phase53.pack(),
        "lpddr4": gate_phase53.lpddr4(),
        "memories": gate_phase51.memories(),
        "names": gate_phase49.names(),
        "series": gate_phase50.series(),
    }
    result |= {"init": gate_phase47.init(), "triage": triage(runs), "phase_tests": phase_tests()}
    result["gates"] = gate_phase46.chain()
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase63_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, part in result.items():
        if isinstance(part, dict):
            print(f"{name}: {part}")
    print(f"gate phase63: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
