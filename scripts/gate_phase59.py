#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 59 gate: files from other tools, and version 0.16.0.

Parts (all must pass):
1. Release (phase-59/03b): pyproject and `skewgate --version` agree, are 0.16.0 or later, CHANGELOG.md has the 0.16.0
   entry, and the wheel installs, runs and loads every pack.
2. Old report: tests/data/findings-0.15.0.json, written by the code of 0.15.0 on flyby-fixture, is read and compared
   with today's run: nothing new, gone or changed.
3. Altium's manner: kicad-cli's IPC-2581 of flyby-fixture and zynq7020-som with every pad and hole moved to `PadStack`
   gives the pads, vias, open nets and routed lengths of the file as exported (D-259).
4. Allegro's manner: the ground planes of zynq7020-som written as negative planes. With thermal reliefs the open nets
   stay the same and ground is a fill on each of them; without reliefs the planes are named and no other net is open;
   read as positive planes ground is open (D-260).
5. init: packs from the KiCad file and from its IPC-2581 export are the same; on zynq7020-som the groups too (D-261).
6. Gate 58's drawn, named and two_readers, gate 57's stubs, returns, sheets and to_fill, gate 56's report_first, gate
   55's packs, parts and no_pack, gate 53's pack and lpddr4, gate 49's names, gate 51's memories, gate 50's series,
   gate 47's init.
7. Triage: each board's run compares OK with its file.
8. The tests of this phase pass, none skipped.
9. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
10. Gates 5 and 8-58 pass, are fresh (D-087) and took under 30 min of wall time together (D-243).
Writes evals/phase59_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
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
import shared_runs
from gate_phase29 import BOARDS, _path, tier2_runs  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]
from gate_phase40 import triage
from gate_phase58 import _open, _placed_vias, _routed, _same  # pyright: ignore[reportPrivateUsage]

from skewgate.board import load_board
from skewgate.board.kicad_drc import find_kicad_cli
from skewgate.board.model import Board
from skewgate.constraints import Constraints, constraints_from_data
from skewgate.constraints.init import build
from skewgate.report.coverage import not_checked

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tests.test_ipc_altium import _as_altium, _tag  # noqa: E402  # pyright: ignore[reportPrivateUsage]

VERSION = "0.16.0"
OLD = "0.15.0"
NAMES = ("ipc_altium", "ipc_negative", "ipc_shapes", "pins_without_functions", "ipc2581", "kicad_drc", "findings_diff")
TESTS = tuple(f"tests/test_{n}.py" for n in NAMES)
SOM = "zynq7020-som"
ALTIUM = ("flyby-fixture", SOM)
SAME_PACKS = ("flyby-fixture", "mpsoc-fixture", SOM)
GROUND = "GND"

type Loaded = dict[str, tuple[Path, Board, Constraints]]


def _export(path: Path, out: Path) -> ET.Element:
    exe = find_kicad_cli()
    assert exe is not None
    cmd = [exe, "pcb", "export", "ipc2581", "--units", "mm", "--output", str(out), str(path)]
    subprocess.run(cmd, check=True, capture_output=True, timeout=600)
    return ET.parse(out).getroot()


def _read(root: ET.Element, folder: str) -> Board:
    path = Path(folder) / "changed.xml"
    path.write_text(ET.tostring(root, encoding="unicode"), encoding="utf-8")
    return load_board(path)


@shared_runs.once("gate59-altium")
def altium(boards: Loaded) -> dict[str, object]:
    rows: dict[str, object] = {}
    ok = True
    for name in ALTIUM:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "b.xml"
            root = _export(boards[name][0], out)
            before = load_board(out)
            _as_altium(root)
            left = sum(_tag(e) == "Pad" for e in root.iter())
            after = _read(root, tmp)
        row = {
            "pads": sorted(p.model_dump_json() for p in after.pads) == sorted(p.model_dump_json() for p in before.pads),
            "vias": _placed_vias(after) == _placed_vias(before),
            "open": _open(after) == _open(before),
            "routed": _same(_routed(after), _routed(before)),
            "moved": left == 0 and len(after.pads) > 0,
        }
        ok = ok and all(row.values())
        rows[name] = row | {"pads_read": len(after.pads), "vias_read": len(after.vias)}
    return {"boards": rows, "pass": ok}


def _planes(root: ET.Element, polarity: str, relief: bool) -> list[str]:
    """Take ground's area out of every layer where it is the only one, and draw the layer as `polarity` says."""
    ns = root.tag[: root.tag.index("}") + 1] if "}" in root.tag else ""
    changed: list[str] = []
    for feature in [e for e in root.iter() if _tag(e) == "LayerFeature"]:
        areas = [(st, f) for st in feature for f in st if any(_tag(c) == "Contour" for c in f.iter())]
        name = feature.get("layerRef", "")
        lines = any(_tag(e) in ("Line", "Polyline", "Arc") for e in feature.iter())
        if lines or not areas or {st.get("net") for st, _ in areas} != {GROUND}:
            continue
        for st, f in areas:
            st.remove(f)
        for st in feature:
            for pad in [p for p in st if _tag(p) == "Pad"]:
                old = next(e for e in pad if _tag(e) == "StandardPrimitiveRef")
                at = list(pad).index(old)
                pad.remove(old)
                own = relief and st.get("net") == GROUND
                kind, shape = ("UserPrimitiveRef", {"id": "RELIEF"}) if own else ("Circle", {"diameter": "0.8"})
                pad.insert(at, ET.Element(f"{ns}{kind}", shape))
        for la in root.iter():
            if _tag(la) == "Layer" and la.get("name") == name:
                la.set("polarity", polarity)
        changed.append(name)
    return changed


@shared_runs.once("gate59-allegro")
def allegro(boards: Loaded) -> dict[str, object]:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "b.xml"
        _export(boards[SOM][0], out)
        plain = load_board(out)
        read: dict[str, Board] = {}
        layers: list[str] = []
        for key, polarity, relief in (
            ("relief", "NEGATIVE", True),
            ("bare", "NEGATIVE", False),
            ("positive", "POSITIVE", True),
        ):
            root = ET.parse(out).getroot()
            layers = _planes(root, polarity, relief)
            read[key] = _read(root, tmp)
    before = _open(plain)
    model = {ipc: name for name, ipc in plain.layer_aliases.items()}
    where = {model[n] for n in layers}
    filled = {la for z in read["relief"].zones if z.net == GROUND and z.fills for la in z.layers}
    none = constraints_from_data({"version": 1})
    line = [x for x in not_checked(read["bare"], none, (1, 2, 3), ()) if "negative planes without a net" in x]
    row = {
        "planes": len(layers) > 1,
        "relief_open_same": _open(read["relief"]) == before,
        "relief_filled": where <= filled and not read["relief"].unknown_planes,
        "bare_named": len(line) == 1 and set(read["bare"].unknown_planes) == where,
        "bare_nothing_new": _open(read["bare"]) <= before,
        "positive_ground_open": GROUND in _open(read["positive"]) - before,
    }
    return {**row, "layers": layers, "pass": all(row.values())}


@shared_runs.once("gate59-same_packs")
def same_packs(boards: Loaded) -> dict[str, object]:
    rows: dict[str, object] = {}
    ok = True
    for name in SAME_PACKS:
        path, board, _ = boards[name]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / f"{path.stem}.xml"
            _export(path, out)
            ours, theirs = build(board, path.stem), build(load_board(out), path.stem)
        groups = [[x.strip() for x in r.text.split("\n") if x.startswith("  - name: ")] for r in (ours, theirs)]
        fine = ours.packs == theirs.packs and (name != SOM or groups[0] == groups[1])
        ok = ok and fine
        rows[name] = {"packs": theirs.packs, "groups": [len(g) for g in groups], "pass": fine}
    return {"boards": rows, "pass": ok}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(p.relative_to(ROOT)) for p in (*map(_path, BOARDS), gate_phase53.PCB) if not p.is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase59", "times": times()}  # first, alone on the machine
    runs = tier2_runs() | shared_runs.tier2([gate_phase47.FIXTURE, gate_phase53.BOARD])
    gate_phase46.CHAIN = (5, *range(8, 59))
    boards = gate_phase57._loaded()  # pyright: ignore[reportPrivateUsage]
    result |= {
        "release": gate_phase58.release(VERSION),
        "old_report": gate_phase58.old_report(runs["flyby-fixture"], OLD),
        "altium": altium(boards),
        "allegro": allegro(boards),
        "same_packs": same_packs(boards),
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
    (ROOT / "evals" / "phase59_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, part in result.items():
        if isinstance(part, dict):
            print(f"{name}: {part}")
    print(f"gate phase59: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
