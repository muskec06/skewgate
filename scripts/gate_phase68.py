#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 68 gate: faster on large boards, with the same answers.

Parts (all must pass):
1. Joins (D-287). On the nine boards the pairs of touching items of every net are those of a plain comparison of all
   pairs whose boxes meet; what an area of copper touches is worked out here, with every edge of its outline.
2. Pairs (D-288). On the nine boards with gate 65's seeded shorts: t1.short's pairs of items per layer and their overlap
   are those of all pairs of parts whose boxes meet, each measured alone. Points strewn over the boards lie on the
   planes as every outline asked alone says, and as far from their edges.
3. Speed, alone on the machine: the checks of SLOW on the largest boards and on one written here, a plane of CORNERS
   corners with 2,000 vias and 1,000 pads, each within its limit in s.
4. Release 0.24.0 and the report of 0.23.0 (gate 58's release and old_report).
5. Gate 67's padstacks, back_drills and loose_copper, and the parts of gates 47 to 66 that gate 67 repeats.
6. Triage: each board's run compares OK with its file.
7. The tests of this phase pass, none skipped.
8. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
9. Gates 5 and 8-67 pass, are fresh (D-087) and took under 30 min of wall time together (D-243).
Writes evals/phase68_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

import json
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from functools import partial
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
import gate_phase63
import gate_phase64
import gate_phase65
import gate_phase66
import gate_phase67
import numpy as np
import shared_runs
from gate_phase29 import BOARDS, _path, tier2_runs
from gate_phase32 import _pytest, times
from gate_phase40 import triage
from gate_phase59 import Loaded

from skewgate.board import load_board
from skewgate.board.graph import EPS, OVERLAP_MM, Bools, Floats, Item, net_items, pad_corners, touches, touching_pairs
from skewgate.board.model import Board, Fill, Zone
from skewgate.board.planes import VOID_MM, Planes, contours
from skewgate.board.shorts import ARC_MM, TOUCH_MM, _Depths, _inside, _overlaps, _parts, _tied
from skewgate.checks.registry import REGISTRY, run_checks
from skewgate.constraints import Constraints

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tests.fixtures.builder import BoardBuilder  # noqa: E402

VERSION = "0.24.0"
OLD = "0.23.0"
NAMES = ("joints", "short", "loose_copper", "planes", "findings_diff")
TESTS = tuple(f"tests/test_{n}.py" for n in NAMES)
TABLE = 4_000_000  # cells of one table here
POINTS = 1000  # strewn over a board
CORNERS = 200_000


def _boxes_meet(low: Floats, high: Floats) -> set[tuple[int, int]]:
    """All pairs of rows whose boxes meet, first below second, from the whole table."""
    out: set[tuple[int, int]] = set()
    n = len(low)
    step = max(1, TABLE // max(n, 1))
    for at in range(0, n, step):
        meet = ((low[at : at + step, None] <= high) & (low <= high[at : at + step, None])).all(axis=2)
        i, j = np.nonzero(meet)
        i = i + at
        out |= set(zip(i[i < j].tolist(), j[i < j].tolist(), strict=True))
    return out


def _held(points: Floats, ring: Floats) -> Bools:
    """Points inside an outline: a ray against every edge."""
    out = np.zeros(len(points), dtype=np.bool_)
    a, b = ring, np.roll(ring, -1, axis=0)
    step = max(1, TABLE // len(ring))
    for at in range(0, len(points), step):
        x, y = points[at : at + step, 0:1], points[at : at + step, 1:2]
        over = (a[:, 1] > y) != (b[:, 1] > y)
        rise = np.where(b[:, 1] == a[:, 1], 1.0, b[:, 1] - a[:, 1])
        right = x < (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / rise + a[:, 0]
        out[at : at + step] = (over & right).sum(axis=1) % 2 == 1
    return out


def _far(points: Floats, ring: Floats) -> Floats:
    """Distance of points to an outline: the nearest of every edge."""
    out = np.empty(len(points))
    a, d = ring, np.roll(ring, -1, axis=0) - ring
    square = np.maximum((d * d).sum(axis=1), 1e-30)
    step = max(1, TABLE // len(ring))
    for at in range(0, len(points), step):
        v = points[at : at + step, None] - a
        t = np.clip((v * d).sum(axis=2) / square, 0.0, 1.0)
        out[at : at + step] = np.hypot(*np.moveaxis(v - t[..., None] * d, 2, 0)).min(axis=1)
    return out


def _close(points: Floats, ring: Floats, reach: float) -> Bools:
    """Points within `reach` of an outline; edges farther than that from the box around all points are left out."""
    a, b = ring, np.roll(ring, -1, axis=0)
    low, high = points.min(axis=0) - reach, points.max(axis=0) + reach
    out = np.full(len(points), np.inf)
    for part in np.flatnonzero(((np.minimum(a, b) <= high) & (np.maximum(a, b) >= low)).all(axis=1)).tolist():
        d, v = b[part] - a[part], points - a[part]
        t = np.clip((v @ d) / max(float(d @ d), 1e-30), 0.0, 1.0)
        out = np.minimum(out, np.hypot(*(v - t[:, None] * d).T))
    return out <= reach


def _side(a: Floats, b: Floats, p: Floats) -> Floats:
    return (b[..., 0] - a[..., 0]) * (p[..., 1] - a[..., 1]) - (b[..., 1] - a[..., 1]) * (p[..., 0] - a[..., 0])


def _in(points: Floats, ring: Floats) -> Floats:
    low, high = ring.min(axis=0) - EPS, ring.max(axis=0) + EPS
    return points[((points >= low) & (points <= high)).all(axis=1)]


def _meet(p: Floats, q: Floats) -> bool:
    """Two outlines share area or a piece of edge (58/02): a corner of one in the other, corners of either on the edge
    of the other that lie apart, or two edges that cross. One common point is no joint."""
    # only corners in the box around the other outline can lie in it or on it
    p_near, q_near = _in(p, q), _in(q, p)
    if bool(_held(p_near, q).any()) or bool(_held(q_near, p).any()):
        return True
    on = np.concatenate([a[_close(a, b, EPS)] for a, b in ((p_near, q), (q_near, p)) if len(a)] or [p[:0]])
    if len(on) > 1 and float(np.ptp(on, axis=0).max()) >= OVERLAP_MM:
        return True
    rows: list[tuple[Floats, Floats]] = []
    for own, other in ((p, q), (q, p)):  # edges beyond the other outline cannot cross it
        a, b = own, np.roll(own, -1, axis=0)
        near = ((np.minimum(a, b) <= other.max(axis=0)) & (np.maximum(a, b) >= other.min(axis=0))).all(axis=1)
        rows.append((a[near], b[near]))
    (a, b), (c, d) = rows
    if not len(a) or not len(c):
        return False
    step = max(1, TABLE // len(c))
    for at in range(0, len(a), step):
        s, e = a[at : at + step, None], b[at : at + step, None]
        if bool(((_side(s, e, c) * _side(s, e, d) < 0) & (_side(c, d, s) * _side(c, d, e) < 0)).any()):
            return True
    return False


def _joined(zone: Item, ring: Floats, other: Item, layer: str) -> bool:
    """An area of copper and another item on a layer, with the rules of board/graph.py `touches`."""
    there = other.on(layer)
    at = there.ends if there.kind == "track" else () if there.center is None else (there.center, there.middle)
    if at:
        points = np.asarray(at, dtype=np.float64)
        reach = min(there.half) if there.kind == "pad" else there.width / 2
        if bool(_held(points, ring).any()) or (reach > 0 and bool(_close(points, ring, reach + EPS).any())):
            return True
    shape = pad_corners(there) if there.kind == "pad" and zone.fill else None
    return shape is not None and _meet(shape, ring)


def _plain(items: list[Item]) -> set[tuple[int, int]]:
    box = np.asarray([i.bbox for i in items], dtype=np.float64)
    rings = {k: np.asarray(i.outline, dtype=np.float64) for k, i in enumerate(items) if i.kind == "zone"}
    out: set[tuple[int, int]] = set()
    for i, j in _boxes_meet(box[:, :2], box[:, 2:]):
        a, b = items[i], items[j]
        if not (shared := a.layers & b.layers):
            continue
        if i in rings and j in rings:
            hit = _meet(rings[i], rings[j])
        elif i in rings or j in rings:
            z, k = (i, j) if i in rings else (j, i)
            hit = any(_joined(items[z], rings[z], items[k], la) for la in sorted(shared))
        else:
            hit = touches(a, b) if a.bbox[0] <= b.bbox[0] else touches(b, a)  # of two pads the order can count
        if hit:
            out.add((i, j))
    return out


def _joins(name: str) -> dict[str, int | bool]:
    path = _path_of(name)
    pairs = areas = 0
    wrong: list[str] = []
    for net, items in sorted(net_items(load_board(path)).items()):
        got, want = [(min(p), max(p)) for p in touching_pairs(items)], _plain(items)
        if len(got) != len(set(got)) or set(got) != want:
            wrong.append(net)
        pairs += len(want)
        areas += sum("zone" in (items[i].kind, items[j].kind) for i, j in want)
    return {"same": not wrong, "nets_wrong": len(wrong), "joints": pairs, "with_an_area": areas}


def _path_of(name: str) -> Path:
    (path,) = (ROOT / "boards" / name).glob("*.kicad_pcb")
    return path


@shared_runs.once("gate68-joins")
def joins(boards: Loaded) -> dict[str, object]:
    with ProcessPoolExecutor(3) as pool:
        rows = dict(zip(boards, pool.map(_joins, boards), strict=True))
    ok = all(r["same"] for r in rows.values()) and sum(r["with_an_area"] for r in rows.values()) > 1000
    return {"boards": rows, "pass": ok}


def _overlapping(board: Board) -> tuple[bool, int]:
    """t1.short's pairs of items on each layer against all pairs of parts, each measured alone."""
    same, total = True, 0
    tied, kept = _tied(board), _Depths()
    for layer, parts in sorted(_parts(board)[0].items()):
        ends = np.asarray([[*p.line] if p.corners is None else [*map(tuple, _span(p.corners))] for p in parts])
        grow = np.asarray([p.radius if p.corners is None else p.corner for p in parts]) + TOUCH_MM
        grow += np.asarray([0.0 if p.arc is None else ARC_MM for p in parts])
        want: dict[tuple[int, int], float] = {}
        for i, j in _boxes_meet(ends.min(axis=1) - grow[:, None], ends.max(axis=1) + grow[:, None]):
            a, b = sorted((parts[i], parts[j]), key=lambda p: p.net)
            if a.net == b.net or (a.net, b.net) in tied:
                continue
            depth, key = _Depths().of(a, b), (a.owner, b.owner)
            if depth >= -TOUCH_MM:
                want[key] = max(depth, want.get(key, depth))
        got = {(o.a.owner, o.b.owner): o.depth for o in _overlaps(parts, layer, tied, kept)}
        # the middle of an item in a drawn shape counts as well, and as deeper
        within = {tuple(p.owner for p in sorted(ab[:2], key=lambda p: p.net)) for ab in _inside(parts)}
        same &= want.keys() <= got.keys() and got.keys() - want.keys() <= within
        same &= all(abs(got[k] - d) < 1e-9 or (k in within and got[k] > d) for k, d in want.items())
        total += len(want)
    return same, total


def _span(corners: Floats) -> tuple[Floats, Floats]:
    return corners.min(axis=0), corners.max(axis=0)


def _on_planes(board: Board) -> tuple[bool, bool, int]:
    """Points on each net's copper and their distance to it against every outline asked alone."""
    rng = np.random.default_rng(68)
    where = np.asarray([(p.position.x, p.position.y) for p in board.pads], dtype=np.float64)
    points = rng.uniform(where.min(axis=0), where.max(axis=0), (POINTS, 2))
    over = near = True
    hits = 0
    by_place: dict[tuple[str, str], list[Floats]] = {}
    for zone in board.zones:
        for layer, ring in contours(zone):
            if zone.net:
                by_place.setdefault((zone.net, layer), []).append(ring)
    planes = Planes(board, {net for net, _ in by_place})
    for (net, layer), rings in sorted(by_place.items()):
        want = np.any([_held(points, r) for r in rings], axis=0)
        over &= bool((planes.over(points, [net], [layer]) == want).all())
        off = points[~want][:: POINTS // 200]
        if len(off):
            far = np.min([_far(off, r) for r in rings], axis=0)
            far[far > VOID_MM] = np.inf
            got = planes.distances(off, [net], layer)
            near &= np.allclose(got, far, rtol=0, atol=1e-9)
        hits += int(want.sum())
    return over, near, hits


def _pairs(name: str) -> dict[str, int | bool]:
    board = load_board(_path_of(name))
    seeds = gate_phase65._seeds(board).values()
    same, found = _overlapping(board.model_copy(update={"segments": (*board.segments, *seeds)}))
    over, near, hits = _on_planes(board)
    return {"overlaps": same, "over": over, "distances": near, "found": found, "seeds": len(seeds), "points_on": hits}


@shared_runs.once("gate68-pairs")
def pairs(boards: Loaded) -> dict[str, object]:
    with ProcessPoolExecutor(3) as pool:
        rows = dict(zip(boards, pool.map(_pairs, boards), strict=True))
    ok = all(r["overlaps"] and r["over"] and r["distances"] and r["found"] >= r["seeds"] for r in rows.values())
    return {"boards": rows, "pass": ok and sum(r["seeds"] for r in rows.values()) >= 80}


def _plane() -> Board:
    """A round plane whose edge goes in and out CORNERS times, and vias and pads of its net on and off it."""
    turn = np.linspace(0, 2 * math.pi, CORNERS, endpoint=False)
    far = np.where(np.arange(CORNERS) % 2, 60.0, 59.0)
    xy = np.stack((far * np.cos(turn), far * np.sin(turn)), axis=1).round(6)
    b = BoardBuilder()
    for x, y in np.random.default_rng(68).uniform(-60, 60, (2000, 2)).round(3).tolist():
        b.via("GND", (x, y))
    for k, (x, y) in enumerate(np.random.default_rng(69).uniform(-60, 60, (1000, 2)).round(3).tolist()):
        b.pad(f"J{k}", "1", "GND", (x, y), size=(0.3, 0.8))
    zone = Zone(net="GND", layers=("F.Cu",), outline=(), fills=(Fill(layer="F.Cu", xy=tuple(xy.ravel().tolist())),))
    return b.build().model_copy(update={"zones": (zone,)})


def _seconds(board: Board, constraints: Constraints, rule: str) -> float:
    """Of one check on a board that nothing was asked about yet."""
    fresh = board.model_copy()
    start = time.perf_counter()
    run_checks(fresh, constraints, [REGISTRY[rule]])
    return time.perf_counter() - start


# (board, check): limit in s. The plane took 8 to 9 s before this phase.
SLOW = {
    ("plane", "t1.open_net"): 3.0,
    ("data-center-dram-tester", "t1.open_net"): 3.0,
    ("data-center-dram-tester", "t1.short"): 3.0,
    ("data-center-dram-tester", "t2.reference_plane"): 4.0,
    ("zynq7035-som", "t1.open_net"): 3.0,
    ("artix-dc-scm", "t1.short"): 3.0,
}


@shared_runs.once("gate68-speed")
def speed() -> dict[str, object]:
    """Alone on the machine (gate_alone.py)."""
    boards = gate_phase57._loaded()
    rows: dict[str, object] = {}
    ok = True
    for (name, rule), limit in SLOW.items():
        board, constraints = (_plane(), Constraints()) if name == "plane" else boards[name][1:]
        values = shared_runs.timed(f"gate68-{name}-{rule}", limit, partial(_seconds, board, constraints, rule))
        rows[f"{name} {rule}"] = {"seconds": values, "limit_s": limit}
        ok = ok and values[-1] < limit
    return {"checks": rows, "pass": ok}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(p.relative_to(ROOT)) for p in (*map(_path, BOARDS), gate_phase53.PCB) if not p.is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase68", "times": times()}  # first, alone on the machine
    runs = tier2_runs() | shared_runs.tier2([gate_phase47.FIXTURE, gate_phase53.BOARD])
    gate_phase46.CHAIN = (5, *range(8, 68))
    boards = gate_phase57._loaded()
    result |= {
        "release": gate_phase58.release(VERSION),
        "old_report": gate_phase58.old_report(runs["flyby-fixture"], OLD),
        "joins": joins(boards),
        "pairs": pairs(boards),
        "speed": speed(),
        "padstacks": gate_phase67.padstacks(boards),
        "back_drills": gate_phase67.back_drills(boards),
        "loose_copper": gate_phase67.loose_copper(boards),
        "copper_place": gate_phase66.copper_place(boards),
        "drawn_pads": gate_phase66.drawn_pads(boards),
        "shorts": gate_phase65.shorts_found(boards, runs),
        "margins": gate_phase64.margins(runs),
        "closer": gate_phase64.closer(runs),
        "track_stubs": gate_phase63.track_stubs(boards),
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
    (ROOT / "evals" / "phase68_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, part in result.items():
        if isinstance(part, dict):
            print(f"{name}: {part}")
    print(f"gate phase68: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
