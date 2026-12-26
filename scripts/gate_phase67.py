#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 67 gate: nothing left unread.

Parts (all must pass):
1. Copper per layer (D-283). On the nine boards the copper of every via and pad said again for each layer: the same
   joined pads, shorts and copper in foreign fills. In the files of FILES, beside the board, vias with a ring of its own
   size on every layer, each with a speck of another net on or off its ring: kicad-cli names those on a ring and no
   others, t1.short the same, on the .kicad_pcb and on the IPC-2581 file exported from it.
2. Back drills (D-284). On the nine boards every via drilled up to the last layer in use: the same joined pads, no
   finding of t1.back_drill, no stub longer and many shorter; the last track cut too: t1.back_drill names those vias
   and no others. In the files of FILES: kicad-cli's rule for tracks on drilled layers names the same nets, and the
   export has the same cuts.
3. Copper without a net (D-285). On the nine boards specks of other nets beside tracks: no short; a bridge without a net
   from the track to each: t1.short names them and no others. In the files of FILES: kicad-cli sees each bridge on both
   nets, t1.short names the same nets, also on the export.
4. Release 0.23.0 and the report of 0.22.0 (gate 58's release and old_report).
5. Gate 66's copper_place and drawn_pads, gate 65's shorts, gate 64's margins and closer, gate 63's track_stubs, gate
   62's connections and shown_names, gate 61's places and large, gate 60's loading, layer_names and functions, gate
   59's altium, allegro and same_packs, gate 58's drawn, named and two_readers, gate 57's stubs, returns, sheets and
   to_fill, gate 56's report_first, gate 55's packs, parts and no_pack, gate 53's pack and lpddr4, gate 49's names, gate
   51's memories, gate 50's series, gate 47's init.
6. Triage: each board's run compares OK with its file.
7. The tests of this phase pass, none skipped.
8. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
9. Gates 5 and 8-66 pass, are fresh (D-087) and took under 30 min of wall time together (D-243).
Writes evals/phase67_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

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
import shared_runs
from gate_phase29 import BOARDS, _path, tier2_runs
from gate_phase32 import _pytest, times
from gate_phase40 import triage
from gate_phase59 import Loaded
from gate_phase65 import FILES, OUTER, SEEDS, Pair

from skewgate.board import load_board
from skewgate.board.delay import StackupDelays
from skewgate.board.foreign import foreign_copper
from skewgate.board.graph import net_items, touching_pairs
from skewgate.board.kicad_drc import find_kicad_cli
from skewgate.board.model import Board, Drawing, Pad, PadShape, Point, Segment, Via
from skewgate.board.shorts import shorts
from skewgate.checks.t1.back_drill import back_drill
from skewgate.checks.t2.via_stub import via_stubs
from skewgate.constraints import Constraints

ROOT = Path(__file__).resolve().parent.parent
VERSION = "0.23.0"
OLD = "0.22.0"
NAMES = ("padstacks", "back_drill", "loose_copper", "short", "via_stub", "return_via", "findings_diff")
TESTS = tuple(f"tests/test_{n}.py" for n in NAMES)
FINE = 0.002  # mm, width of a speck and of a bridge
GAP = 0.012  # mm from the edge of a track to the middle of a speck: closer than any other copper
POST = "track_on_post_machined_layer"

type Spots = dict[Pair, tuple[Segment, Segment]]


def _with_vias(board: Board, new: Callable[[int, Via], Via]) -> Board:
    return board.model_copy(update={"vias": tuple(new(i, v) for i, v in enumerate(board.vias))})


def _drc(path: Path) -> list[dict[str, Any]]:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "drc.json"
        cmd = [str(find_kicad_cli()), "pcb", "drc", "--severity-all", "--format", "json", "-o", str(out), str(path)]
        subprocess.run(cmd, check=True, capture_output=True, timeout=600)
        return json.loads(out.read_text(encoding="utf-8"))["violations"]


class _File:
    """A copy of a board file to write into, with its project."""

    def __init__(self, path: Path, folder: Path) -> None:
        self.path = folder / path.name
        self.text = path.read_text(encoding="utf-8").rstrip()
        self.codes = {n: c for c, n in re.findall(r'^\s*\(net (\d+) "(.*)"\)$', self.text, re.MULTILINE)}
        self.parts = 0
        if (project := path.with_suffix(".kicad_pro")).is_file():
            shutil.copy(project, folder / project.name)

    def net(self, name: str) -> str:
        return self.codes[name] if self.codes else json.dumps(name)

    def of(self, name: str) -> str:
        """The net as a pad names it."""
        return f"{self.codes[name]} {json.dumps(name)}" if self.codes else json.dumps(name)

    def pad(self, s: Segment) -> str:
        """A round pad at the start of a speck; a track that joins no pad of its net would get another net."""
        self.parts += 1
        side = s.layer[0]
        return (
            f'(footprint "gate:SPECK" (layer "{s.layer}") (at {s.start.x} {s.start.y})\n'
            f'(property "Reference" "SPECK{self.parts}" (at 0 0 0) (layer "{side}.SilkS"))\n'
            f'(property "Value" "SPECK" (at 0 0 0) (layer "{side}.Fab"))\n(attr smd)\n'
            f'(pad "1" smd circle (at 0 0) (size {s.width} {s.width}) (layers "{s.layer}") '
            f"(net {self.of(s.net or '')})))"
        )

    def read(self, rows: list[str]) -> tuple[list[dict[str, Any]], Board, Board]:
        """What kicad-cli's DRC says, the file, and its export."""
        assert self.text.endswith(")")
        self.path.write_text(self.text[:-1] + "\n".join(rows) + "\n)\n", encoding="utf-8")
        xml = self.path.with_suffix(".xml")
        with ThreadPoolExecutor(2) as pool:
            drc, export = pool.submit(_drc, self.path), pool.submit(gate_phase59._export, self.path, xml)
            export.result()
            return drc.result(), load_board(self.path), load_board(xml)


def _nets(rows: list[dict[str, Any]], rule: str) -> list[list[str]]:
    """The nets of the items of each violation of a rule, as KiCad shows them."""
    texts = [[i["description"] for i in v["items"]] for v in rows if v["type"] == rule]
    return [[m[1] for d in t if (m := re.search(r"\[(.*?)\]", d))] for t in texts]


def _per_layer(pad: Pad, copper: tuple[str, ...]) -> Pad:
    if pad.rings or pad.stack or pad.shape == "custom":
        return pad
    names = ("shape", "size", "angle", "offset", "corner_ratio", "chamfers")
    same = PadShape(**{k: getattr(pad, k) for k in names})
    return pad.model_copy(update={"stack": tuple((la, same) for la in copper if la in pad.layers)})


def _ringed(path: Path, board: Board) -> dict[str, object]:
    """Vias in a row beside the board, one for each layer and side of its ring's edge."""
    copper = board.copper_layers
    size = {la: round(0.5 + 0.1 * (k % 4), 1) for k, la in enumerate(copper)}
    many = sorted(n for n, k in Counter(p.net for p in board.pads).items() if n and k > 1 and "{" not in n)
    left = max(p.position.x for p in board.pads) + 50
    top = min(p.position.y for p in board.pads)
    with tempfile.TemporaryDirectory() as tmp:
        file, rows, want = _File(path, Path(tmp)), list[str](), set[Pair]()
        first, *others = copper
        stack = " ".join(f'(layer "{la}" (size {size[la]}))' for la in others)
        spots = [(la, on) for la in copper for on in (True, False)]
        pairs = list(zip(many[::2], many[1::2], strict=False))[: len(spots)]
        assert len(pairs) == len(spots)
        for k, ((la, on), (net, other)) in enumerate(zip(spots, pairs, strict=True)):
            x, y = left + 3 * k, top
            rows.append(
                f'(via (at {x} {y}) (size {size[first]}) (drill 0.2) (layers "{first}" "{copper[-1]}") '
                f"(padstack (mode custom) {stack}) (net {file.net(net)}))"
            )
            at = x + size[la] / 2 + (-0.02 if on else 0.02)
            ends = "".join(  # a track or via that joins no pad of its net would get another net from KiCad
                f'(footprint "gate:END" (layer "F.Cu") (at {x + dx} {y}) (property "Reference" "{ref}{k}" (at 0 0 0) '
                f'(layer "F.SilkS")) (pad "1" thru_hole circle (at 0 0) (size 0.4 0.4) (drill 0.2) (layers "*.Cu") '
                f"(net {file.of(n)})))\n"
                for dx, ref, n in ((1.2, "SPECK", other), (-1.2, "RING", net))
            )
            rows.append(
                f'{ends}(segment (start {at + 0.005} {y}) (end {x + 1.2} {y}) (width 0.01) (layer "{la}") '
                f"(net {file.net(other)}))\n(segment (start {x - 1.2} {y}) (end {x} {y}) (width 0.1) "
                f'(layer "{first}") (net {file.net(net)}))'
            )
            if on:
                want.add(gate_phase65._pair(net, other))
        drc, own, export = file.read(rows)
        before = set(gate_phase65._found(board))
        seen = {gate_phase65._pair(*n) for r in gate_phase65.RULES for n in _nets(drc, r) if len(n) == 2}
        ours = {gate_phase65._pair(a, b) for a, b in pairs}
        return {
            "kicad_rings": seen & ours - before == want - before,
            "kicad_pcb_rings": set(gate_phase65._found(own)) == want | before,
            "ipc2581_rings": set(gate_phase65._found(export)) & ours == want,
            "rings": len(spots),
        }


@shared_runs.once("gate67-padstacks")
def padstacks(boards: Loaded) -> dict[str, object]:
    rows: dict[str, object] = {}
    ok = True
    for name, (path, board, _) in boards.items():
        copper = board.copper_layers

        def ringed(i: int, v: Via, copper: tuple[str, ...] = copper) -> Via:
            del i
            lo, hi = sorted(copper.index(la) for la in v.layers)
            return v.model_copy(update={"rings": tuple((la, v.diameter(la)) for la in copper[lo : hi + 1])})

        said = gate_phase66._with_pads(_with_vias(board, ringed), lambda p, c=copper: _per_layer(p, c))
        row: dict[str, object] = {
            "islands": gate_phase66._islands(said) == gate_phase66._islands(board),
            "shorts": gate_phase65._found(said) == gate_phase65._found(board),
            "fills": foreign_copper(said) == foreign_copper(board),
        }
        if name in FILES:
            row |= _ringed(path, board)
        ok = ok and all(v is not False for v in row.values())
        rows[name] = {**row, "pads": sum(bool(p.stack) for p in said.pads), "vias": len(said.vias)}
    return {"boards": rows, "pass": ok}


def _in_use(board: Board) -> dict[int, dict[str, set[str]]]:
    """Via -> layer -> kinds of copper of its net that meet it there."""
    used: dict[int, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    for items in net_items(board).values():
        for i, j in touching_pairs(items):
            for a, b in ((items[i], items[j]), (items[j], items[i])):
                if a.kind == "via":
                    for la in a.layers & b.layers:
                        used[a.index][la].add(b.kind)
    return used


def _cuts(board: Board, in_use: dict[int, dict[str, set[str]]], too_deep: bool) -> dict[int, tuple[str, ...]]:
    """Through via -> the layers that a drill from the back takes: all after the last one in use, or with that one too
    where a track or pad ends there."""
    copper = board.copper_layers
    out: dict[int, tuple[str, ...]] = {}
    for i, used in in_use.items():
        if set(board.vias[i].layers) != {copper[0], copper[-1]}:
            continue
        last = max(copper.index(la) for la in used)
        if too_deep and not (last and used[copper[last]] & {"track", "pad"}):
            continue
        if cut := tuple(copper[last + (not too_deep) :]):
            out[i] = cut
    return out


def _drilled(board: Board, cuts: dict[int, tuple[str, ...]]) -> Board:
    return _with_vias(board, lambda i, v: v.model_copy(update={"cut": cuts[i]}) if i in cuts else v)


def _stubs(board: Board) -> dict[int, float]:
    """Via -> its longest stub in mm."""
    by_net, delays = net_items(board), StackupDelays(board)
    return {via: stub for net in by_net for via, _, _, stub in via_stubs(board, net, by_net, delays)}


def _number(x: float) -> str:
    """As KiCad writes it."""
    return f"{x:.6f}".rstrip("0").rstrip(".")


def _bored(path: Path, board: Board) -> dict[str, object]:
    """Real vias of the file drilled: up to SEEDS too deep and as many as far as they may."""
    copper = board.copper_layers
    used = _in_use(board)
    deep, fine = _cuts(board, used, True), _cuts(board, used, False)
    some = [i for i in deep if "track" in used[i][deep[i][0]] and board.vias[i].net]
    nets = {board.vias[i].net: i for i in reversed(some)}
    chosen = {i: deep[i] for i in sorted(nets.values())[:SEEDS]}
    chosen |= {i: fine[i] for i in sorted(i for n, i in nets.items() if i not in chosen and i in fine)[:SEEDS]}
    with tempfile.TemporaryDirectory() as tmp:
        file = _File(path, Path(tmp))
        for i, cut in chosen.items():
            v = board.vias[i]
            at = re.escape(f"(at {_number(v.position.x)} {_number(v.position.y)})")
            drill = f'(backdrill (size {v.drill + 0.2:g}) (layers "{copper[-1]}" "{cut[0]}"))'
            file.text, n = re.subn(rf"(\(via\s+{at})", lambda m, d=drill: f"{m[1]} {d}", file.text, count=1)
            assert n == 1, (path.name, v)
        drc, own, export = file.read([])
    want = {gate_phase65.shown(board.vias[i].net or "") for i in chosen if chosen[i] == deep.get(i)}
    cut_in = [{(round(v.position.x, 3), round(v.position.y, 3)): v.cut for v in b.vias if v.cut} for b in (own, export)]
    return {
        "kicad_cut": {n for row in _nets(drc, POST) for n in row} == want,
        "kicad_pcb_cut": {gate_phase65.shown(f.subject) for f in back_drill(own, Constraints()).findings} == want,
        "ipc2581_cut": cut_in[0] == cut_in[1] and len(cut_in[0]) == len(chosen),
        "written": len(chosen),
        "too_deep": len(want),
    }


@shared_runs.once("gate67-back-drills")
def back_drills(boards: Loaded) -> dict[str, object]:
    rows: dict[str, object] = {}
    ok, shorter = True, 0
    for name, (path, board, _) in boards.items():
        used = _in_use(board)
        fine, deep = _cuts(board, used, False), _cuts(board, used, True)
        good, bad = _drilled(board, fine), _drilled(board, deep)
        before, after = _stubs(board), _stubs(good)
        less = sum(after[k] < before[k] for k in before)
        found = {(f.x, f.y) for f in back_drill(bad, Constraints()).findings}
        row: dict[str, object] = {
            "islands": gate_phase66._islands(good) == gate_phase66._islands(board),
            "none_cut": not back_drill(good, Constraints()).findings,
            "cut_found": found == {(board.vias[i].position.x, board.vias[i].position.y) for i in deep},
            "stubs": before.keys() == after.keys() and all(after[k] <= before[k] for k in before),
        }
        if name in FILES:
            row |= _bored(path, board)
        ok = ok and all(v is not False for v in row.values())
        shorter += less
        rows[name] = {**row, "drilled": len(fine), "drilled_too_deep": len(deep), "stubs_shorter": less}
    return {"boards": rows, "stubs_shorter": shorter, "pass": ok and shorter > 100}


def _bridges(board: Board, clean: set[Pair], layers: tuple[str, ...] = ()) -> Spots:
    """_spots on the side of the track where nothing else is; without those that have none."""

    def clear(spots: Spots) -> Spots:
        specks = tuple(s for s, _ in spots.values())
        hit = set(gate_phase65._found(board.model_copy(update={"segments": (*board.segments, *specks)}))) - clean
        return {p: s for p, s in spots.items() if p not in hit}

    left = clear(_spots(board, layers, 1))
    return left | clear({p: s for p, s in _spots(board, layers, -1).items() if p not in left})


def _spots(board: Board, layers: tuple[str, ...], side: int) -> Spots:
    """Pair of nets -> a speck of the second beside the longest track of the first, and a line without a net to it."""
    out: Spots = {}
    for pair, seed in gate_phase65._seeds(board, layers).items():
        (net,) = {n for n in pair if n != gate_phase65.shown(seed.net or "")}
        x, y = seed.start.x, seed.start.y
        track = max(
            (s for s in board.segments if gate_phase65.shown(s.net or "") == net and s.layer == seed.layer),
            key=gate_phase65._length,
        )
        long = gate_phase65._length(track)
        nx, ny = -(track.end.y - track.start.y) / long, (track.end.x - track.start.x) / long
        far = side * (track.width / 2 + GAP)
        at = Point(x=round(x + nx * far, 6), y=round(y + ny * far, 6))
        end = at.model_copy(update={"x": at.x + 0.0001})
        speck = Segment(start=at, end=end, width=FINE, layer=seed.layer, net=seed.net)
        line = Segment(start=Point(x=x, y=y), end=at, width=FINE, layer=seed.layer, net=None)
        out[pair] = (speck, line)
    return out


def _bridged(path: Path, board: Board) -> dict[str, object]:
    before = set(gate_phase65._found(board))
    spots = _bridges(board, before, OUTER)
    assert spots
    with tempfile.TemporaryDirectory() as tmp:
        file, rows = _File(path, Path(tmp)), list[str]()
        for speck, line in spots.values():
            rows.append(file.pad(speck))
            rows.append(
                f"(gr_line (start {line.start.x} {line.start.y}) (end {line.end.x} {line.end.y}) "
                f'(stroke (width {FINE}) (type solid)) (layer "{line.layer}"))'
            )
        drc, own, export = file.read(rows)
    seen = {n for r in gate_phase65.RULES for row in _nets(drc, r) for n in row}
    return {
        "kicad_bridges": {n for p in spots for n in p} <= seen,
        "kicad_pcb_bridges": _through(own) == set(spots) and set(gate_phase65._found(own)) == before,
        "ipc2581_bridges": _through(export) == set(spots),
        "on_files": len(spots),
    }


def _through(board: Board) -> set[Pair]:
    return {gate_phase65._pair(*s.nets) for s in shorts(board)[0] if s.through is not None and not s.jumper}


@shared_runs.once("gate67-loose-copper")
def loose_copper(boards: Loaded) -> dict[str, object]:
    rows: dict[str, object] = {}
    ok, total = True, 0
    for name, (path, board, _) in boards.items():
        clean = set(gate_phase65._found(board))
        spots = _bridges(board, clean)
        with_specks = board.model_copy(update={"segments": (*board.segments, *(s for s, _ in spots.values()))})
        lines = tuple(Drawing(copper=line) for _, line in spots.values())
        drawn = with_specks.model_copy(update={"drawings": (*board.drawings, *lines)})
        tracks = with_specks.model_copy(update={"segments": (*with_specks.segments, *(b for _, b in spots.values()))})
        row: dict[str, object] = {
            "none_before": _through(with_specks) == set(),
            "drawings": _through(drawn) == set(spots),
            "tracks": _through(tracks) == set(spots),
        }
        if name in FILES:
            row |= _bridged(path, board)
        ok = ok and all(v is not False for v in row.values())
        rows[name] = {**row, "bridges": len(spots)}
        total += len(spots)
    return {"boards": rows, "bridges": total, "pass": ok and total >= 80}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(p.relative_to(ROOT)) for p in (*map(_path, BOARDS), gate_phase53.PCB) if not p.is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase67", "times": times()}  # first, alone on the machine
    runs = tier2_runs() | shared_runs.tier2([gate_phase47.FIXTURE, gate_phase53.BOARD])
    gate_phase46.CHAIN = (5, *range(8, 67))
    boards = gate_phase57._loaded()
    result |= {
        "release": gate_phase58.release(VERSION),
        "old_report": gate_phase58.old_report(runs["flyby-fixture"], OLD),
        "padstacks": padstacks(boards),
        "back_drills": back_drills(boards),
        "loose_copper": loose_copper(boards),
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
    (ROOT / "evals" / "phase67_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, part in result.items():
        if isinstance(part, dict):
            print(f"{name}: {part}")
    print(f"gate phase67: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
