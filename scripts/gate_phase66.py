#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 66 gate: copper where the file has it.

Parts (all must pass):
1. Place of the copper (D-280), on the nine boards. The position of every pad without a hole moved off its copper: the
   same joined pads, shorts and copper in foreign fills. Vias without a ring on the layers where nothing of their net
   meets it: the same joined pads and shorts; vias without any ring: nets fall apart.
2. Drawn pads (D-281). Every pad with corners turned into a drawn shape: the same shorts, no more pads left out, and up
   to SEEDS specks of other nets in the middle of them found, no others. Pads whose drawn part alone lies on a track,
   in the files of FILES: kicad-cli names them, t1.short names all that kicad-cli names, and the same on the .kicad_pcb
   and on the IPC-2581 file exported from it.
3. Release 0.22.0 and the report of 0.21.0 (gate 58's release and old_report).
4. Gate 65's shorts, gate 64's margins and closer, gate 63's track_stubs, gate 62's connections and shown_names, gate
   61's places and large, gate 60's loading, layer_names and functions, gate 59's altium, allegro and same_packs, gate
   58's drawn, named and two_readers, gate 57's stubs, returns, sheets and to_fill, gate 56's report_first, gate 55's
   packs, parts and no_pack, gate 53's pack and lpddr4, gate 49's names, gate 51's memories, gate 50's series, gate
   47's init.
5. Triage: each board's run compares OK with its file.
6. The tests of this phase pass, none skipped.
7. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
8. Gates 5 and 8-65 pass, are fresh (D-087) and took under 30 min of wall time together (D-243).
Writes evals/phase66_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

import json
import re
import shutil
import sys
import tempfile
from collections import Counter, defaultdict
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from itertools import pairwise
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
import shared_runs
from gate_phase29 import BOARDS, _path, tier2_runs
from gate_phase32 import _pytest, times
from gate_phase40 import triage
from gate_phase59 import Loaded
from gate_phase65 import FILES, OUTER, SEEDS, Pair

from skewgate.board.foreign import foreign_copper
from skewgate.board.graph import Floats, connectivity, net_items, pad_corners, touching_pairs
from skewgate.board.model import Board, Fill, Pad, Point, Segment, Via, Zone
from skewgate.board.shorts import shorts

ROOT = Path(__file__).resolve().parent.parent
VERSION = "0.22.0"
OLD = "0.21.0"
NAMES = ("copper_place", "short", "connectivity", "ipc_shapes", "board_graphics", "board_load", "findings_diff")
TESTS = tuple(f"tests/test_{n}.py" for n in NAMES)
MARKS = ("not kicad", "kicad")
REACH = 0.3  # mm between the anchor of a written pad and the track that its drawn part reaches


def _islands(board: Board) -> dict[str, set[frozenset[int]]]:
    """Net -> the sets of pads that its copper joins."""
    return {
        g.net: {p for isl in g.islands if (p := frozenset(g.items[i].index for i in isl if g.items[i].kind == "pad"))}
        for g in connectivity(board)
    }


def _with_pads(board: Board, new: Callable[[Pad], Pad]) -> Board:
    parts = tuple(fp.model_copy(update={"pads": tuple(map(new, fp.pads))}) for fp in board.footprints)
    return board.model_copy(update={"footprints": parts})


def _apart(pad: Pad) -> Pad:
    """The copper where it was, the pad's position half a millimetre beside it."""
    if pad.drill:
        return pad
    at = Point(x=pad.position.x - 0.5, y=pad.position.y - 0.4)
    return pad.model_copy(update={"position": at, "offset": (0.5, 0.4)})


def _trimmed(board: Board, keep: bool) -> tuple[Board, int]:
    """The board whose vias have a ring only where copper of their net meets it (`keep`), or none at all."""
    used: dict[int, set[str]] = defaultdict(set)
    for items in net_items(board).values():
        for i, j in touching_pairs(items):
            for a, b in ((items[i], items[j]), (items[j], items[i])):
                if a.kind == "via":
                    used[a.index] |= a.layers & b.layers
    copper = board.copper_layers
    vias: list[Via] = []
    gone = 0
    for i, v in enumerate(board.vias):
        lo, hi = sorted(copper.index(la) for la in v.layers)
        rings = tuple((la, v.size) for la in copper[lo : hi + 1] if keep and la in used[i])
        gone += hi - lo + 1 - len(rings)
        # a ring as wide as the hole: `rings` may not be empty
        vias.append(v.model_copy(update={"rings": rings or ((copper[lo], v.drill),)}))
    return board.model_copy(update={"vias": tuple(vias)}), gone


@shared_runs.once("gate66-copper-place")
def copper_place(boards: Loaded) -> dict[str, object]:
    """Where the file puts the copper is all that counts: positions beside it and rings that nothing meets change
    nothing; vias without any ring lose joints."""
    rows: dict[str, object] = {}
    ok, split = True, 0
    for name, (_, board, _) in boards.items():
        joined, found, stale = _islands(board), gate_phase65._found(board), foreign_copper(board)
        moved, (trimmed, gone), (bare, _) = _with_pads(board, _apart), _trimmed(board, True), _trimmed(board, False)
        lost = sum(a != b for a, b in zip(joined.values(), _islands(bare).values(), strict=True))
        row = {
            "moved_islands": _islands(moved) == joined,
            "moved_shorts": gate_phase65._found(moved) == found,
            "moved_fills": foreign_copper(moved) == stale,
            "trimmed_islands": _islands(trimmed) == joined,
            "trimmed_shorts": gate_phase65._found(trimmed) == found,
        }
        ok = ok and all(row.values())
        split += lost
        shifted = sum(any(p.offset) for p in moved.pads)
        rows[name] = {**row, "pads": shifted, "rings_gone": gone, "nets_split_without_rings": lost}
    return {"boards": rows, "pass": ok and split > 0}


def _redrawn(board: Board) -> tuple[Board, list[tuple[Pad, Floats]]]:
    """The board whose pads with corners are drawn shapes, as a file of another tool has them."""
    items = {i.index: i for part in net_items(board).values() for i in part if i.kind == "pad"}
    drawn: dict[int, tuple[Pad, Floats]] = {}
    for i, pad in enumerate(board.pads):
        ring = pad_corners(items[i]) if i in items and pad.shape in ("rect", "roundrect") and not pad.drill else None
        if ring is not None and not pad.free:
            drawn[i] = (pad, ring)
    zones = [
        Zone(
            net=pad.net,
            layers=(la,),
            outline=(),
            fills=(Fill(layer=la, xy=tuple(ring.ravel().tolist())),),
            teardrop=True,
            drawn=True,
            part=pad.refdes,
        )
        for pad, ring in drawn.values()
        for la in pad.layers
        if la in board.copper_layers
    ]
    count = iter(range(len(board.pads)))
    custom = {"shape": "custom", "size": (0.0, 0.0), "corner_ratio": None}
    out = _with_pads(board, lambda p: p.model_copy(update=custom) if next(count) in drawn else p)
    return out.model_copy(update={"zones": (*board.zones, *zones)}), list(drawn.values())


def _specks(board: Board, drawn: list[tuple[Pad, Floats]]) -> dict[Pair, Segment]:
    """A speck of copper of the net after it in the middle of up to SEEDS drawn pads."""
    many = {n for n, k in Counter(p.net for p in board.pads).items() if n and k > 1}
    one: dict[str, tuple[Pad, Floats]] = {}
    for pad, ring in drawn:
        if pad.net in many:
            one.setdefault(pad.net, (pad, ring))
    nets = sorted(one)
    known, out = gate_phase65._found(board), dict[Pair, Segment]()
    for net, other in pairwise(nets[:: max(1, len(nets) // (SEEDS + 1))]):
        pad, ring = one[net]
        x, y = ring.mean(axis=0).tolist()
        ends = {"start": Point(x=x, y=y), "end": Point(x=x + 0.001, y=y)}
        layer = next(la for la in pad.layers if la in board.copper_layers)
        if (pair := gate_phase65._pair(net, other)) not in known and len(out) < SEEDS:
            out[pair] = Segment(**ends, width=0.002, layer=layer, net=other)
    return out


def _written(path: Path, seeds: dict[Pair, Segment], folder: Path) -> Path:
    """The board file with a pad for each seed with its anchor REACH beside it and its drawn part, an L, on it."""
    text = path.read_text(encoding="utf-8")
    codes = {name: code for code, name in re.findall(r'^\s*\(net (\d+) "(.*)"\)$', text, re.MULTILINE)}
    rows: list[str] = []
    for i, s in enumerate(seeds.values()):
        net = f"{codes[s.net or '']} {json.dumps(s.net)}" if codes else json.dumps(s.net)
        h, up = s.width / 2, -REACH
        corners = ((-h, 0.02), (0.1, 0.02), (0.1, -0.01), (h, -0.01), (h, up), (-h, up))
        points = " ".join(f"(xy {x} {y + REACH})" for x, y in corners)
        side = s.layer[0]
        rows.append(
            f'\t(footprint "gate:DRAWN" (layer "{s.layer}") (at {s.start.x} {s.start.y - REACH})\n'
            f'\t\t(property "Reference" "DRAWN{i}" (at 0 0 0) (layer "{side}.SilkS"))\n'
            f'\t\t(property "Value" "DRAWN" (at 0 0 0) (layer "{side}.Fab"))\n'
            f'\t\t(attr smd)\n\t\t(pad "1" smd custom (at 0 0) (size {s.width} {s.width}) (layers "{s.layer}") '
            f"(net {net})\n\t\t\t(options (clearance outline) (anchor circle))\n"
            f"\t\t\t(primitives (gr_poly (pts {points}) (width 0) (fill yes)))))"
        )
    body = text.rstrip()
    assert body.endswith(")")
    out = folder / path.name
    out.write_text(body[:-1] + "\n".join(rows) + "\n)\n", encoding="utf-8")
    if (project := path.with_suffix(".kicad_pro")).is_file():
        shutil.copy(project, folder / project.name)
    return out


def _on_files(path: Path, seeds: dict[Pair, Segment]) -> dict[str, object]:
    want = set(seeds)
    assert want
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        seeded, xml = _written(path, seeds, folder), folder / "b.xml"
        with ThreadPoolExecutor(2) as pool:
            drc, export = pool.submit(gate_phase65._drc, seeded), pool.submit(gate_phase59._export, seeded, xml)
            named = drc.result()
            export.result()
        own = set(gate_phase65._found(seeded))
        return {
            "kicad": want <= named,
            "kicad_pcb": want | named <= own,
            "ipc2581": set(gate_phase65._found(xml)) == own,
            "on_files": len(want),
            "pairs": len(own),
        }


@shared_runs.once("gate66-drawn-pads")
def drawn_pads(boards: Loaded) -> dict[str, object]:
    rows: dict[str, object] = {}
    ok, total = True, 0
    for name, (path, board, _) in boards.items():
        clean = gate_phase65._found(board)
        redrawn, drawn = _redrawn(board)
        seeds = _specks(board, drawn)
        after = gate_phase65._found(redrawn.model_copy(update={"segments": (*board.segments, *seeds.values())}))
        row: dict[str, object] = {
            "clean": gate_phase65._found(redrawn) == clean,
            "none_left_out": shorts(redrawn)[1] <= shorts(board)[1],
            "seeds_found": set(after) == set(seeds) | set(clean),
        }
        if name in FILES:
            row |= _on_files(path, gate_phase65._seeds(board, OUTER))
        ok = ok and all(v is not False for v in row.values())
        rows[name] = {**row, "drawn": len(drawn), "seeded": len(seeds)}
        total += len(seeds)
    return {"boards": rows, "seeded": total, "pass": ok and total >= 80}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(p.relative_to(ROOT)) for p in (*map(_path, BOARDS), gate_phase53.PCB) if not p.is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase66", "times": times()}  # first, alone on the machine
    runs = tier2_runs() | shared_runs.tier2([gate_phase47.FIXTURE, gate_phase53.BOARD])
    gate_phase46.CHAIN = (5, *range(8, 66))
    boards = gate_phase57._loaded()
    result |= {
        "release": gate_phase58.release(VERSION),
        "old_report": gate_phase58.old_report(runs["flyby-fixture"], OLD),
        "copper_place": copper_place(boards),
        "drawn_pads": drawn_pads(boards),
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
    (ROOT / "evals" / "phase66_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, part in result.items():
        if isinstance(part, dict):
            print(f"{name}: {part}")
    print(f"gate phase66: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
