#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 65 gate: files without a DRC.

Parts (all must pass):
1. Shorts (D-277, D-278). In the tier 2 runs of the nine boards every t1.short finding is a pair of nets that kicad-cli
   calls shorted, and there is no other pair of KiCad's between two nets. Up to SEEDS
   pieces of copper per board, each inside a track of another net: just these pairs are new, each an error. Pads
   in the same way in the files of FILES: kicad-cli names them, and so does t1.short on the .kicad_pcb and on the
   IPC-2581 file that kicad-cli exports from it, and nothing else that the clean file has not.
2. Release 0.21.0 and the report of 0.20.0 (gate 58's release and old_report).
3. Gate 64's margins and closer, gate 63's track_stubs, gate 62's connections and shown_names, gate 61's places and
   large, gate 60's loading, layer_names and functions, gate 59's altium, allegro and same_packs, gate 58's drawn, named
   and two_readers, gate 57's stubs, returns, sheets and to_fill, gate 56's report_first, gate 55's packs, parts and
   no_pack, gate 53's pack and lpddr4, gate 49's names, gate 51's memories, gate 50's series, gate 47's init.
4. Triage: each board's run compares OK with its file.
5. The tests of this phase pass, none skipped.
6. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
7. Gates 5 and 8-64 pass, are fresh (D-087) and took under 30 min of wall time together (D-243).
Writes evals/phase65_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import pairwise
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
import shared_runs
from gate_phase29 import BOARDS, _path, tier2_runs  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]
from gate_phase40 import triage
from gate_phase59 import Loaded  # pyright: ignore[reportPrivateUsage]

from skewgate.board import load_board
from skewgate.board.kicad_drc import find_kicad_cli
from skewgate.board.model import Board, Point, Segment
from skewgate.board.net_names import shown
from skewgate.board.shorts import shorts

ROOT = Path(__file__).resolve().parent.parent
VERSION = "0.21.0"
OLD = "0.20.0"
NAMES = ("short", "ipc_shapes", "board_load", "methods", "report_html", "findings_diff")
TESTS = tuple(f"tests/test_{n}.py" for n in NAMES)
MARKS = ("not kicad", "kicad")
FILES = ("flyby-fixture", "mpsoc-fixture", "zynq7020-som")
SEEDS = 12
OUTER = ("F.Cu", "B.Cu")
RULES = ("shorting_items", "tracks_crossing")

type Pair = tuple[str, str]


def _pair(a: str, b: str) -> Pair:
    """In order, and as KiCad shows them (a file has {slash} for /)."""
    a, b = sorted((shown(a), shown(b)))
    return a, b


def _found(path_or_board: Path | Board) -> dict[Pair, bool]:
    """Pairs of nets whose own copper meets, and whether each is one of two nets with more than one pad."""
    board = path_or_board if isinstance(path_or_board, Board) else load_board(path_or_board)
    return {_pair(*s.nets): s.lone is None for s in shorts(board)[0] if s.through is None}


def _drc(path: Path, rules: tuple[str, ...] = RULES, excluded: bool = False) -> set[Pair]:
    """Pairs of nets that kicad-cli calls shorted or crossing; copper without a net and tracks of no length left out.
    With `excluded` those alone that the project excludes, which no report of skewgate has (D-310)."""
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "drc.json"
        cmd = [str(find_kicad_cli()), "pcb", "drc", "--severity-all", "--format", "json", "-o", str(out), str(path)]
        subprocess.run(cmd, check=True, capture_output=True, timeout=600)
        rows = json.loads(out.read_text(encoding="utf-8"))["violations"]
    pairs: set[Pair] = set()
    for v in rows:
        items = [i["description"] for i in v["items"]]
        if excluded and not v.get("excluded"):
            continue
        if v["type"] not in rules or any("<no net>" in d or "length 0.0000 mm" in d for d in items):
            continue
        nets = [m[1] for d in items if (m := re.search(r"\[(.*?)\]", d))]
        if len(nets) == 2:
            pairs.add(_pair(*nets))
    return pairs


def _named(run: dict[str, Any]) -> set[Pair]:
    """Pairs of nets that KiCad's DRC calls shorted in a run."""
    subjects = [f["subject"] for f in run["findings"] if f["rule_id"] == "kicad.shorting_items"]
    return {_pair(*s.split(", ")) for s in subjects if "<no net>" not in s and s.count(", ") == 1}


def _seeds(board: Board, layers: tuple[str, ...] = ()) -> dict[Pair, Segment]:
    """Short pieces of track, each in the middle of the longest straight track of a net (on `layers`) and of the
    net after it."""
    many = {n for n, k in Counter(p.net for p in board.pads).items() if n and k > 1}
    longest: dict[str, Segment] = {}
    for s in board.segments:
        if s.net in many and (not layers or s.layer in layers) and _length(s) > _length(longest.get(s.net)):
            longest[s.net] = s
    known, out = _found(board), dict[Pair, Segment]()
    nets = sorted(n for n, s in longest.items() if _length(s) > 1.0)
    for net, other in pairwise(nets[:: max(1, len(nets) // (SEEDS + 1))]):
        s = longest[net]
        x, y = (s.start.x + s.end.x) / 2, (s.start.y + s.end.y) / 2
        ends = {"start": Point(x=round(x, 4), y=round(y, 4)), "end": Point(x=round(x + 0.02, 4), y=round(y, 4))}
        if _pair(net, other) not in known and len(out) < SEEDS:
            out[_pair(net, other)] = s.model_copy(update={**ends, "width": round(s.width / 2, 4), "net": other})
    return out


def _length(s: Segment | None) -> float:
    return 0.0 if s is None else math.dist((s.start.x, s.start.y), (s.end.x, s.end.y))


def _written(path: Path, seeds: dict[Pair, Segment], folder: Path) -> Path:
    """The board file with a pad for each seed, next to a copy of its project. No tracks: KiCad gives a track that joins
    no pad of its net the net of the copper it lies on when it opens a file, so a short of such a track is gone."""
    text = path.read_text(encoding="utf-8")
    codes = {name: code for code, name in re.findall(r'^\s*\(net (\d+) "(.*)"\)$', text, re.MULTILINE)}
    rows: list[str] = []
    for i, s in enumerate(seeds.values()):
        side = s.layer[0]
        net = f"{codes[s.net or '']} {json.dumps(s.net)}" if codes else json.dumps(s.net)
        rows.append(
            f'\t(footprint "gate:SEED" (layer "{s.layer}") (at {s.start.x} {s.start.y})\n'
            f'\t\t(property "Reference" "SEED{i}" (at 0 0 0) (layer "{side}.SilkS"))\n'
            f'\t\t(property "Value" "SEED" (at 0 0 0) (layer "{side}.Fab"))\n'
            f'\t\t(attr smd)\n\t\t(pad "1" smd circle (at 0 0) (size {s.width} {s.width}) '
            f'(layers "{s.layer}") (net {net})))'
        )
    body = text.rstrip()
    assert body.endswith(")")
    out = folder / path.name
    out.write_text(body[:-1] + "\n".join(rows) + "\n)\n", encoding="utf-8")
    project = path.with_suffix(".kicad_pro")
    if project.is_file():
        shutil.copy(project, folder / project.name)
    return out


def _on_files(path: Path, seeds: dict[Pair, Segment]) -> dict[str, object]:
    want = set(seeds)
    assert want
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "clean").mkdir()
        seeded, clean, xml = _written(path, seeds, folder), folder / "clean" / "b.xml", folder / "b.xml"
        with ThreadPoolExecutor(3) as pool:
            drc = pool.submit(_drc, seeded)
            exports = [pool.submit(gate_phase59._export, p, x) for p, x in ((seeded, xml), (path, clean))]  # pyright: ignore[reportPrivateUsage]
            named = drc.result()
            for e in exports:
                e.result()
        before = set(_found(clean))
        return {
            "kicad": want <= named,
            "kicad_pcb": set(_found(seeded)) == want | set(_found(path)),
            "ipc2581": set(_found(xml)) == want | before,
            "on_files": len(want),
            "clean_export": len(before),
        }


@shared_runs.once("gate65-shorts")
def shorts_found(boards: Loaded, runs: dict[str, dict[str, Any]]) -> dict[str, object]:
    rows: dict[str, object] = {}
    ok, total = True, 0
    for name, (path, board, _) in boards.items():
        clean, named, seeds = _found(board), _named(runs[name]), _seeds(board)
        if set(clean) - named:
            named |= _drc(path, ("shorting_items",), excluded=True)
        extra = (*board.segments, *seeds.values())
        after = _found(board.model_copy(update={"segments": extra}))
        row: dict[str, object] = {
            "as_kicad": set(clean) == named,
            "seeds_found": set(after) == set(seeds) | set(clean) and all(after[p] for p in seeds),
        }
        if name in FILES:
            row |= _on_files(path, _seeds(board, OUTER))
        ok = ok and all(v is not False for v in row.values())
        rows[name] = {**row, "clean": len(clean), "seeded": len(seeds)}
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
    result: dict[str, object] = {"gate": "phase65", "times": times()}  # first, alone on the machine
    runs = tier2_runs() | shared_runs.tier2([gate_phase47.FIXTURE, gate_phase53.BOARD])
    gate_phase46.CHAIN = (5, *range(8, 65))
    boards = gate_phase57._loaded()  # pyright: ignore[reportPrivateUsage]
    result |= {
        "release": gate_phase58.release(VERSION),
        "old_report": gate_phase58.old_report(runs["flyby-fixture"], OLD),
        "shorts": shorts_found(boards, runs),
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
    (ROOT / "evals" / "phase65_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, part in result.items():
        if isinstance(part, dict):
            print(f"{name}: {part}")
    print(f"gate phase65: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
