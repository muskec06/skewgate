#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 70 gate: pads have the same corners from both kinds of file.

Parts (all must pass):
1. Corners. Six boards are exported to IPC-2581 by kicad-cli, one of them in inches too (the other three take it
   minutes): each pad on each copper layer has the shape, the sides and the corner radius that the file's own words
   give, read here without skewgate's reader, and those of the pad of the KiCad file.
2. Moved pads: gate 69's `moved` with no pair wrong, those with other corners included.
3. Release 0.26.0 and the report of 0.25.0 (gate 58's release and old_report).
4. Gate 69's pads, read_alike and reading, and the parts of gates 47 to 68 that gate 69 repeats.
5. Triage: each board's run compares OK with its file.
6. The tests of this phase pass, none skipped.
7. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
8. Gates 5 and 8-69 pass, are fresh (D-087) and took under 30 min of wall time together (D-243).
Writes evals/phase70_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import cast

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
import gate_phase69
import shared_runs
from gate_phase29 import BOARDS, _path, tier2_runs
from gate_phase32 import _pytest, times
from gate_phase40 import triage
from gate_phase59 import Loaded

from skewgate.board import load_board
from skewgate.board.kicad_drc import find_kicad_cli
from skewgate.board.model import Board, Pad

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


VERSION = "0.26.0"
OLD = "0.25.0"
NAMES = ("ipc2581", "ipc_shapes", "connectivity", "findings_diff")
TESTS = tuple(f"tests/test_{n}.py" for n in NAMES)
EXPORTED = ("zynq7035-som", "butterstick", "zynq7020-som", "flyby-fixture", "hdi-fixture", "mpsoc-fixture")
IN_INCHES = "zynq7020-som"
UNITS = {"MILLIMETER": 1.0, "INCH": 25.4, "MICRON": 1e-3}
SAME = 2e-3  # mm; the export rounds
Shape = tuple[float, float, float]  # shorter side, longer side, corner radius, in mm


def _own_shapes(root: ET.Element) -> dict[str, Shape]:
    """Shapes of the file's dictionary by their words; those of another kind are left out."""
    out: dict[str, Shape] = {}
    for dic in root.iter("DictionaryStandard"):
        k = UNITS[dic.get("units", "MILLIMETER")]
        for entry in dic.iter("EntryStandard"):
            el = entry[0]
            if el.tag == "Circle":
                d = float(el.get("diameter", "")) * k
                out[entry.get("id", "")] = (d, d, d / 2)
            elif el.tag in ("RectCenter", "RectRound", "Oval"):
                a, b = sorted(float(el.get(side, "")) * k for side in ("width", "height"))
                radius = {"RectCenter": 0.0, "Oval": a / 2}.get(el.tag, float(el.get("radius", "0")) * k)
                out[entry.get("id", "")] = (a, b, radius)
    return out


def _own_pads(path: Path, copper: tuple[str, ...]) -> dict[tuple[str, str, str], set[Shape | None]]:
    """Shapes of each pin on each of the `copper` layers, as many as the file has and in its order; None for a shape of
    another kind."""
    root = ET.fromstring(re.sub(r'\sxmlns="[^"]*"', "", path.read_text(encoding="utf-8"), count=1))
    shapes = _own_shapes(root)
    metal = ("CONDUCTOR", "SIGNAL", "PLANE", "POWER_GROUND", "MIXED")
    names = [la.get("name", "") for la in root.iter("Layer") if la.get("layerFunction") in metal]
    layers = dict(zip(names, copper, strict=True))
    out: dict[tuple[str, str, str], set[Shape | None]] = {}
    for feature in root.iter("LayerFeature"):
        layer = layers.get(feature.get("layerRef", ""))
        for pad in feature.iter("Pad") if layer is not None else ():
            pin, ref = pad.find("PinRef"), pad.find("StandardPrimitiveRef")
            if pin is not None:
                key = (pin.get("componentRef", ""), pin.get("pin", ""), layer or "")
                out.setdefault(key, set()).add(shapes.get(ref.get("id", "")) if ref is not None else None)
    return out


def _shape(pad: Pad, layer: str) -> Shape | None:
    there = pad.on(layer)
    ratio = {"rect": 0.0, "oval": 0.5, "circle": 0.5, "roundrect": there.corner_ratio}.get(there.shape)
    a, b = sorted(there.size)
    return None if ratio is None or there.chamfers else (a, b, ratio * a)


def _alike(a: Shape, b: Shape) -> bool:
    return all(abs(u - v) < SAME for u, v in zip(a, b, strict=True))


def _by_place(board: Board) -> dict[tuple[str, str, float, float], list[Pad]]:
    out: dict[tuple[str, str, float, float], list[Pad]] = {}
    for p in board.pads:
        out.setdefault((p.refdes, p.pin, round(p.position.x, 1), round(p.position.y, 1)), []).append(p)
    return out


def _corners(name: str, unit: str) -> dict[str, int]:
    exe = find_kicad_cli()
    assert exe is not None
    (path,) = (ROOT / "boards" / name).glob("*.kicad_pcb")
    with tempfile.TemporaryDirectory() as tmp:
        xml = Path(tmp) / "b.xml"
        cmd = [exe, "pcb", "export", "ipc2581", "--units", unit, "--precision", "6", "--output", str(xml), str(path)]
        subprocess.run(cmd, check=True, capture_output=True, timeout=600)
        board, kicad = load_board(xml), load_board(path)
        words = _own_pads(xml, tuple(board.copper_layers))
    n = {"by_the_words": 0, "not_as_the_words": 0, "with_kicad": 0, "not_as_kicad": 0, "round_corners": 0, "other": 0}
    copper = set(board.copper_layers)
    there = _by_place(kicad)
    for key, pads in _by_place(board).items():
        for pad in pads:
            for layer in sorted(copper & set(pad.layers)):
                own = _shape(pad, layer)
                said = words.get((pad.refdes, pad.pin, layer), set())
                if own is None or not said or None in said:
                    n["other"] += 1
                    continue
                n["by_the_words"] += 1
                n["not_as_the_words"] += not any(s is not None and _alike(own, s) for s in said)
                n["round_corners"] += pad.on(layer).shape == "roundrect" and abs(own[2] / own[0] - 0.25) > 0.02
                twins = [s for p in there.get(key, []) if layer in p.layers and (s := _shape(p, layer)) is not None]
                n["with_kicad"] += bool(twins)
                n["not_as_kicad"] += bool(twins) and not any(_alike(own, s) for s in twins)
    return n


@shared_runs.once("gate70-corners")
def corners() -> dict[str, object]:
    jobs = [*((name, "mm") for name in EXPORTED), (IN_INCHES, "in")]
    with ProcessPoolExecutor(3) as pool:
        rows = {f"{a} {u}": n for (a, u), n in zip(jobs, pool.map(_corners, *zip(*jobs, strict=True)), strict=True)}
    ok = all(r["not_as_the_words"] == r["not_as_kicad"] == 0 < r["with_kicad"] for r in rows.values())
    return {"files": rows, "pass": ok and sum(r["round_corners"] for r in rows.values()) >= 100}


def moved(boards: Loaded) -> dict[str, object]:
    """Gate 69's, with nothing counted apart."""
    row = gate_phase69.moved(boards)
    by = cast(dict[str, dict[str, list[str]]], row["by"])
    return row | {"pass": row["pass"] and not any(v["wrong"] or v["wrong_by_the_corner"] for v in by.values())}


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
    gate_phase46.CHAIN = (5, *range(8, 70))
    boards = gate_phase57._loaded()
    result |= {
        "release": gate_phase58.release(VERSION),
        "old_report": gate_phase58.old_report(runs["flyby-fixture"], OLD),
        "corners": corners(),
        "moved": moved(boards),
        "pads": gate_phase69.pads(boards),
        "read_alike": gate_phase69.read_alike(boards),
        "reading": gate_phase69.reading(),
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
    (ROOT / "evals" / "phase70_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, part in result.items():
        if isinstance(part, dict):
            print(f"{name}: {part}")
    print(f"gate phase70: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
