#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 69 gate: pads that meet, files read faster.

Parts (all must pass):
1. Pads (D-291). On the nine boards every two pads of a net less than APART apart, on every layer both are on, and
   PAIRS pairs of random pads: board/graph.py joins them, in either order, where the distance of their shapes worked
   out here is nothing.
2. Moved pads. MOVED pairs of pads, shapes of the nine boards among them, each on its own net: half overlap by STEP mm
   or are that far apart. kicad-cli's DRC names the nets of those apart; t1.open_net names the same nets on the
   .kicad_pcb and on the IPC-2581 file that kicad-cli exports from it. Of the second, pairs with a corner radius other
   than a quarter of the smaller side are counted apart: its reader takes a quarter for all (found by this gate).
3. Reading. On the nine boards the model is that of a plain reader, one token per bracket, atom and string, which
   leaves nothing out; alone on the machine the largest file of each kind is read within its limit.
4. Release 0.25.0 and the report of 0.24.0 (gate 58's release and old_report).
5. Gate 68's joins, pairs and speed, and the parts of gates 47 to 67 that gate 68 repeats.
6. Triage: each board's run compares OK with its file.
7. The tests of this phase pass, none skipped.
8. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
9. Gates 5 and 8-68 pass, are fresh (D-087) and took under 30 min of wall time together (D-243).
Writes evals/phase69_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

import json
import math
import re
import subprocess
import sys
import tempfile
import time
from collections.abc import Iterable
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path
from unittest.mock import patch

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
import gate_phase68
import numpy as np
import shared_runs
from gate_phase29 import BOARDS, _path, tier2_runs
from gate_phase32 import _pytest, times
from gate_phase40 import triage
from gate_phase59 import Loaded

from skewgate.board import load, load_board
from skewgate.board.graph import CORNER, EPS, Floats, _pad_item, touches
from skewgate.board.kicad_drc import find_kicad_cli
from skewgate.board.model import Pad, Point
from skewgate.board.sexpr import Node
from skewgate.checks.registry import REGISTRY, run_checks
from skewgate.constraints import Constraints

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tests.fixtures.builder import BoardBuilder  # noqa: E402

VERSION = "0.25.0"
OLD = "0.24.0"
NAMES = ("connectivity", "joints", "sexpr", "board_load", "ipc2581", "findings_diff")
TESTS = tuple(f"tests/test_{n}.py" for n in NAMES)
APART = 1.0  # mm
PAIRS = 20_000
MOVED = 200  # KiCad's DRC lists 499 open places at most
STEP = 0.02  # mm
UNSURE = 1e-5  # mm, of a distance here
TURNS = 720  # directions tried first


def _ways(pad: Pad) -> list[tuple[float, float, float, float]]:
    """Half sides, radius of the corners and angle of a pad; one whose angle or shape is not known lies either way."""
    a, b = pad.size[0] / 2, pad.size[1] / 2
    ratio = {"rect": 0.0, "oval": 0.5, "circle": 0.5, "roundrect": CORNER["roundrect"]}.get(pad.shape)
    if pad.shape == "roundrect" and pad.corner_ratio is not None:
        ratio = pad.corner_ratio
    if ratio is None or (pad.angle is None and pad.shape != "circle"):
        r = (ratio or 0.0) * min(pad.size)
        return [(a, b, r, 0.0), (b, a, r, 0.0)]
    return [(a, b, ratio * min(pad.size), math.radians(pad.angle or 0.0))]


def _parts_of(pad: Pad) -> list[tuple[tuple[float, float], tuple[float, float, float, float]]]:
    """The copper of a pad: its shape, and around the hole of one whose copper lies off it."""
    out = [(pad.middle, w) for w in _ways(pad)]
    if any(pad.offset) and pad.drill:
        out.append(((pad.position.x, pad.position.y), (pad.drill / 2, pad.drill / 2, pad.drill / 2, 0.0)))
    return out


def _reach(shape: tuple[float, float, float, float], way: Floats) -> Floats:
    """How far a turned rectangle with round corners goes from its middle in each direction."""
    a, b, r, turn = shape
    own = way + turn  # angles count counter-clockwise with y pointing down
    return np.abs(np.cos(own)) * (a - r) + np.abs(np.sin(own)) * (b - r) + r


def _distance(a: Pad, b: Pad) -> float:
    """Between the copper of two pads: the widest gap seen from any direction; below 0 they overlap."""
    best = math.inf
    for p, u in _parts_of(a):
        for q, v in _parts_of(b):
            square = [k * math.pi / 2 - s[3] for k in range(4) for s in (u, v)]
            way = np.concatenate((np.linspace(0, 2 * math.pi, TURNS, endpoint=False), square))
            for width in (2 * math.pi / TURNS, 2 * math.pi / TURNS / 50, 0.0):
                gap = (q[0] - p[0]) * np.cos(way) + (q[1] - p[1]) * np.sin(way) - _reach(u, way) - _reach(v, way)
                at = int(gap.argmax())
                if width:
                    way = np.append(way[at] + np.linspace(-width, width, 101), way[at])
            best = min(best, float(gap.max()))
    return best


def _joined(a: Pad, b: Pad, copper: frozenset[str]) -> tuple[bool, bool, float]:
    """Joined in one order, in the other, and the distance."""
    i, j = (_pad_item(k, p, copper & frozenset(p.layers)) for k, p in enumerate((a, b)))
    shared = sorted(i.layers & j.layers)
    return touches(i, j), touches(j, i), min((_distance(a.on(la), b.on(la)) for la in shared), default=math.inf)


def _judge(rows: Iterable[tuple[bool, bool, float]]) -> dict[str, int]:
    n = {"pairs": 0, "joined": 0, "wrong": 0, "order_counts": 0, "too_close_to_say": 0}
    for one, other, gap in rows:
        n["pairs"] += 1
        n["joined"] += one
        n["order_counts"] += one != other
        close = abs(gap - EPS) < UNSURE
        n["too_close_to_say"] += close
        n["wrong"] += not close and one != (gap <= EPS)
    return n


def _path_of(name: str) -> Path:
    (path,) = (ROOT / "boards" / name).glob("*.kicad_pcb")
    return path


def _pads_of(name: str) -> dict[str, int]:
    board = load_board(_path_of(name))
    copper = frozenset(board.copper_layers)
    by_net: dict[str, list[Pad]] = {}
    for pad in board.pads:
        if pad.net and pad.free is False:
            by_net.setdefault(pad.net, []).append(pad)

    def rows() -> Iterable[tuple[bool, bool, float]]:
        for _, pads in sorted(by_net.items()):
            at = np.asarray([p.middle for p in pads], dtype=np.float64)
            far = np.asarray([math.hypot(*p.size) / 2 + APART / 2 for p in pads])[:, None]
            for i, j in sorted(gate_phase68._boxes_meet(at - far, at + far)):
                if copper & frozenset(pads[i].layers) & frozenset(pads[j].layers):
                    yield _joined(pads[i], pads[j], copper)

    return _judge(rows())


def _random_pad(rng: np.random.Generator) -> Pad:
    shape = str(rng.choice(["rect", "roundrect", "oval", "circle"]))
    w, h = rng.uniform(0.1, 2.0, 2).round(3).tolist()
    away = rng.uniform(-0.3, 0.3, 2).round(3).tolist() if rng.random() < 0.2 else (0.0, 0.0)
    x, y = rng.uniform(-1.2, 1.2, 2).round(3).tolist()
    return Pad(
        refdes="U1",
        pin="1",
        net="N",
        position=Point(x=x, y=y),
        layers=("F.Cu",),
        kind="smd",
        shape=shape,
        size=(w, w if shape == "circle" else h),
        drill=0.2 if any(away) else None,
        angle=None if rng.random() < 0.1 else float(rng.choice([0, 45, 90, 180, round(rng.uniform(0, 360), 1)])),
        offset=(away[0], away[1]),
        corner_ratio=round(rng.uniform(0, 0.5), 2) if shape == "roundrect" else None,
    )


def _random_pairs(seed: int) -> dict[str, int]:
    rng = np.random.default_rng(seed)
    copper = frozenset({"F.Cu"})
    return _judge(_joined(_random_pad(rng), _random_pad(rng), copper) for _ in range(PAIRS // 4))


@shared_runs.once("gate69-pads")
def pads(boards: Loaded) -> dict[str, object]:
    with ProcessPoolExecutor(3) as pool:
        strewn = [pool.submit(_random_pairs, 69 + k) for k in range(4)]
        rows = dict(zip(boards, pool.map(_pads_of, boards), strict=True))
        rows |= {f"random {k}": s.result() for k, s in enumerate(strewn)}
    ok = all(r["wrong"] == r["order_counts"] == 0 for r in rows.values())
    apart = sum(r["pairs"] - r["joined"] for k, r in rows.items() if k in boards)
    enough = apart > 1000 and all(PAIRS // 40 < rows[f"random {k}"]["joined"] < PAIRS // 5 for k in range(4))
    return {"pairs": rows, "apart_on_boards": apart, "pass": ok and enough}


def _shapes(boards: Loaded) -> list[Pad]:
    """Pads of the boards with a known shape, one of each, then random ones."""
    seen: dict[tuple[object, ...], Pad] = {}
    for _, board, _ in boards.values():
        for p in board.pads:
            known = p.shape in ("rect", "roundrect", "oval", "circle") and p.angle is not None and not p.chamfers
            if known and max(p.size) < 4 and min(p.size) > 0.1 and not any(p.offset):
                seen.setdefault((p.shape, p.size, p.corner_ratio, (p.angle or 0.0) % 180), p)
    rng = np.random.default_rng(6902)
    own = [seen[k] for k in sorted(seen, key=repr)]
    picked = [own[k] for k in rng.permutation(len(own))[:MOVED].tolist()]
    while len(picked) < 2 * MOVED:
        if (p := _random_pad(rng)).angle is not None and not any(p.offset):
            picked.append(p)
    return [picked[k] for k in rng.permutation(len(picked)).tolist()]


def _pad_text(ref: str, net: int, pad: Pad) -> str:
    ratio = f" (roundrect_rratio {pad.corner_ratio or 0.25})" if pad.shape == "roundrect" else ""
    return (
        f'(footprint "L:{ref}" (layer "F.Cu") (at {pad.position.x} {pad.position.y})'
        f' (property "Reference" "{ref}" (at 0 0 0) (layer "F.SilkS"))'
        f' (pad "1" smd {pad.shape} (at 0 0 {pad.angle}) (size {pad.size[0]} {pad.size[1]}) (layers "F.Cu"){ratio}'
        f' (net {net} "N{net}")))\n'
    )


def _moved_pairs(boards: Loaded, path: Path) -> tuple[set[str], set[str]]:
    """Writes the pairs to a file; the nets whose pads are apart, and those with a corner that is not a quarter."""
    shapes = _shapes(boards)
    rng = np.random.default_rng(6903)
    apart: set[str] = set()
    corners: set[str] = set()
    text = ""
    b = BoardBuilder()
    for k in range(MOVED):
        net = f"N{k + 1}"
        b.net(net)
        x, y = 10.0 * (k % 15), 10.0 * (k // 15)
        way = rng.uniform(0, 2 * math.pi)
        want = STEP if k % 2 else -STEP

        def at(pad: Pad, far: float, x: float = x, y: float = y, way: float = way) -> Pad:
            to = Point(x=round(x + far * math.cos(way), 5), y=round(y + far * math.sin(way), 5))
            size = {"position": to, "layers": ("F.Cu",), "stack": (), "rings": (), "cut": (), "drill": None}
            return pad.model_copy(update=size)

        first, low, high = at(shapes[2 * k], 0.0), 0.0, 9.0
        while high - low > 1e-6:  # the farther the wider the gap
            mid = (low + high) / 2
            low, high = (mid, high) if _distance(first, at(shapes[2 * k + 1], mid)) < want else (low, mid)
        text += _pad_text(f"A{k}", k + 1, first) + _pad_text(f"B{k}", k + 1, at(shapes[2 * k + 1], low))
        if want > 0:
            apart.add(net)
        if any(p.shape == "roundrect" and p.corner_ratio not in (None, 0.25) for p in shapes[2 * k : 2 * k + 2]):
            corners.add(net)
    whole = b.text().rstrip()
    path.write_text(whole[: whole.rindex(")")] + text + ")\n", encoding="utf-8")
    return apart, corners


@shared_runs.once("gate69-moved")
def moved(boards: Loaded) -> dict[str, object]:
    exe = find_kicad_cli()
    assert exe is not None
    with tempfile.TemporaryDirectory() as tmp:
        path, xml = Path(tmp) / "pairs.kicad_pcb", Path(tmp) / "pairs.xml"
        want, corners = _moved_pairs(boards, path)
        cmd = [exe, "pcb", "export", "ipc2581", "--precision", "6", "--output", str(xml), str(path)]
        subprocess.run(cmd, check=True, capture_output=True, timeout=600)
        found: dict[str, set[str]] = {"kicad_drc": gate_phase62._missing(path)}
        for name, file in (("kicad_file", path), ("ipc2581_file", xml)):
            findings, _ = run_checks(load_board(file), Constraints(), [REGISTRY["t1.open_net"]])
            found[name] = {f.subject for f in findings}
    aside = {"kicad_drc": set[str](), "kicad_file": set[str](), "ipc2581_file": corners}
    rows: dict[str, object] = {}
    for k, v in found.items():
        wrong = v ^ want
        rows[k] = {"named": len(v), "wrong": sorted(wrong - aside[k]), "wrong_by_the_corner": sorted(wrong & aside[k])}
    ok = all((v ^ want) <= aside[k] for k, v in found.items()) and len(corners) < MOVED / 2
    return {"pairs": MOVED, "apart": len(want), "with_other_corners": len(corners), "by": rows, "pass": ok}


def _plain(text: str) -> list[Node]:
    """One token per bracket, atom and string, and nothing left out."""
    top: list[Node] = []
    stack = [top]
    for m in re.finditer(r'[()]|"((?:[^"\\]|\\.)*)"|[^\s()"]+', text, re.DOTALL):
        tok = m[0]
        if tok == "(":
            new: list[Node] = []
            stack[-1].append(new)
            stack.append(new)
        elif tok == ")":
            stack.pop()
        elif tok[0] == '"':
            plain = re.sub(r"\\(.)", lambda e: {"n": "\n", "t": "\t", "r": "\r"}.get(e[1], e[1]), m[1], flags=re.DOTALL)
            stack[-1].append(plain)
        else:
            stack[-1].append(tok)
    (root,) = top
    assert isinstance(root, list)
    return root


def _same_model(name: str) -> dict[str, int | bool]:
    path = _path_of(name)
    fast = load_board(path)
    skipped = len(load._OFF_COPPER.findall(path.read_text(encoding="utf-8")))
    with patch.object(load, "_OFF_COPPER", re.compile(r"(?!)")), patch.object(load, "parse", _plain):
        plain = load_board(path)
    return {"same": fast == plain and repr(fast) == repr(plain), "graphics_left_out": skipped}


@shared_runs.once("gate69-read-alike")
def read_alike(boards: Loaded) -> dict[str, object]:
    with ProcessPoolExecutor(3) as pool:
        rows = dict(zip(boards, pool.map(_same_model, boards), strict=True))
    ok = all(r["same"] for r in rows.values()) and sum(r["graphics_left_out"] for r in rows.values()) > 100_000
    return {"boards": rows, "pass": ok}


# the largest KiCad file, and a board whose export is large; kicad-cli takes 10 min and more to export the first
READ = {"kicad_pcb": "data-center-dram-tester", "xml": "zynq7035-som"}
READ_S = {"kicad_pcb": 3.0, "xml": 4.0}


def _read(path: Path) -> float:
    start = time.perf_counter()
    load_board(path)
    return time.perf_counter() - start


@shared_runs.once("gate69-reading")
def reading() -> dict[str, object]:
    """Alone on the machine (gate_alone.py)."""
    exe = find_kicad_cli()
    assert exe is not None
    rows: dict[str, object] = {}
    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        xml = Path(tmp) / "b.xml"
        cmd = [exe, "pcb", "export", "ipc2581", "--output", str(xml), str(_path_of(READ["xml"]))]
        subprocess.run(cmd, check=True, capture_output=True, timeout=600)
        for file in (_path_of(READ["kicad_pcb"]), xml):
            kind = file.suffix[1:]
            values = shared_runs.timed(f"gate69-read-{kind}", READ_S[kind], partial(_read, file))
            rows[kind] = {"seconds": values, "limit_s": READ_S[kind], "MB": round(file.stat().st_size / 1e6)}
            ok = ok and values[-1] < READ_S[kind]
    return {"files": rows, "pass": ok}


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
    gate_phase46.CHAIN = (5, *range(8, 69))
    boards = gate_phase57._loaded()
    result |= {
        "release": gate_phase58.release(VERSION),
        "old_report": gate_phase58.old_report(runs["flyby-fixture"], OLD),
        "pads": pads(boards),
        "moved": moved(boards),
        "read_alike": read_alike(boards),
        "reading": reading(),
        "joins": gate_phase68.joins(boards),
        "pairs": gate_phase68.pairs(boards),
        "speed": gate_phase68.speed(),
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
    (ROOT / "evals" / "phase69_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, part in result.items():
        if isinstance(part, dict):
            print(f"{name}: {part}")
    print(f"gate phase69: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
