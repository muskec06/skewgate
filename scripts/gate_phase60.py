#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 60 gate: everyday use with other tools.

Parts (all must pass):
1. Loading (phase-60/01): the IPC-2581 export of zynq7020-som loads in under 5 s, and the garbage collector is on after.
2. Layer names (D-263): the exports of flyby-fixture and zynq7020-som with layers named as another tool would give the
   findings of the plain export, also with those names in the constraints; the text and the page use them and KiCad's
   appear in the explaining note alone; a KiCad board's report has no `layer_names`.
3. Functions (D-264): mpsoc-fixture without pin functions and with a made-up package file gives the t2.fpga_pins
   findings it gives with them, and without the file no word on clocks and banks.
4. Gate 59's release, old_report, altium, allegro and same_packs, gate 58's drawn, named and two_readers, gate 57's
   stubs, returns, sheets and to_fill, gate 56's report_first, gate 55's packs, parts and no_pack, gate 53's pack and
   lpddr4, gate 49's names, gate 51's memories, gate 50's series, gate 47's init.
5. Triage: each board's run compares OK with its file.
6. The tests of this phase pass, none skipped.
7. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
8. Gates 5 and 8-59 pass, are fresh (D-087) and took under 30 min of wall time together (D-243).
Writes evals/phase60_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import gc
import json
import re
import sys
import tempfile
import time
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
import shared_runs
from gate_phase29 import BOARDS, _path, tier2_runs  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]
from gate_phase40 import triage
from gate_phase59 import SOM, Loaded, _export  # pyright: ignore[reportPrivateUsage]

from skewgate.board import load_board
from skewgate.checks.t2.fpga_pins import fpga_pins
from skewgate.pipeline import run_pipeline
from skewgate.report import summary
from skewgate.report.html import render_html

ROOT = Path(__file__).resolve().parent.parent
VERSION = gate_phase59.VERSION
OLD = gate_phase59.OLD
NAMES = ("layer_names", "pin_functions_from_file", "ipc_shapes", "ipc_altium", "ipc_negative", "ipc2581", "pinout")
TESTS = tuple(f"tests/test_{n}.py" for n in (*NAMES, "package_delay", "fpga_pins"))
LOAD_S = 5.0
NAMED = ("flyby-fixture", SOM)
FPGA_BOARD = "mpsoc-fixture"
_MODEL = re.compile(r"\b(?:F|B|In\d+)\.Cu\b(?! = )")


@shared_runs.once("gate60-loading")
def loading(boards: Loaded) -> dict[str, object]:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "b.xml"
        _export(boards[SOM][0], out)
        start = time.perf_counter()
        board = load_board(out)
        seconds = round(time.perf_counter() - start, 1)
    row = {"in_time": seconds < LOAD_S, "collector_on": gc.isenabled(), "pads_there": len(board.pads) > 1000}
    return {**row, "seconds": seconds, "limit_s": LOAD_S, "pads": len(board.pads), "pass": all(row.values())}


@shared_runs.once("gate60-layer_names")
def layer_names(boards: Loaded) -> dict[str, object]:
    rows: dict[str, object] = {}
    ok = True
    for name in NAMED:
        path, board, _ = boards[name]
        words = {la: f"LYR{i}_X" for i, la in enumerate(board.copper_layers, start=1)}
        with tempfile.TemporaryDirectory() as tmp:
            plain, renamed, own = Path(tmp) / "b.xml", Path(tmp) / "c.xml", Path(tmp) / "own.yaml"
            _export(path, plain)
            text = plain.read_text(encoding="utf-8")
            for model, name_there in load_board(plain).layer_aliases.items():
                text = text.replace(f'"{name_there}"', f'"{words[model]}"')
            renamed.write_text(text, encoding="utf-8")
            constraints = path.parent / "constraints.yaml"
            lines = constraints.read_text(encoding="utf-8")
            for model, word in words.items():  # the entries, not the sources that mention a layer
                lines = lines.replace(f"{{name: {model},", f"{{name: {word},")
            own.write_text(lines, encoding="utf-8")
            before = run_pipeline(plain, 2, constraints)
            after, both = run_pipeline(renamed, 2, constraints), run_pipeline(renamed, 2, own)
        text, page = summary(after), render_html(after)
        here = [f for f in after.findings if f.layer]
        row = {
            "names": after.layer_names == words,
            "same_findings": after.findings == before.findings and len(here) > 0,
            "own_names_used": "_X, role" in lines,
            "same_with_own_names": both.findings == before.findings,
            "text": not _MODEL.search(text),
            "page": not _MODEL.search(page) and all(words[f.layer or ""] in page for f in here),
        }
        ok = ok and all(row.values())
        rows[name] = row | {"findings": len(after.findings)}
    return {"boards": rows, "pass": ok}


@shared_runs.once("gate60-functions")
def functions(boards: Loaded) -> dict[str, object]:
    path, board, constraints = boards[FPGA_BOARD]
    (entry,) = [f for f in constraints.spec.fpga if f.xdc]
    pins = {p.pin: p.pin_function or "" for f in board.footprints if f.refdes == entry.refdes for p in f.pads}
    bare = board.model_copy(
        update={
            "footprints": tuple(
                f.model_copy(update={"pads": tuple(p.model_copy(update={"pin_function": None}) for p in f.pads)})
                for f in board.footprints
            )
        }
    )
    with tempfile.TemporaryDirectory() as tmp:
        table = Path(tmp) / "package.txt"
        rows = "".join(f"{pin:<6}{function:<40}NA\n" for pin, function in pins.items() if function)
        table.write_text(f"Pin   Pin Name                                Bank\n{rows}", encoding="utf-8")
        entries = tuple(f.model_copy(update={"pinout": str(table)}) if f is entry else f for f in constraints.spec.fpga)
        given = constraints.model_copy(update={"spec": constraints.spec.model_copy(update={"fpga": entries})})
        whole, read, without = fpga_pins(board, constraints), fpga_pins(bare, given), fpga_pins(bare, constraints)
    row = {
        "same": read.findings == whole.findings and len(whole.findings) > 0,
        "source_named": "read from" in (read.note or "") and "read from" not in (whole.note or ""),
        "nothing_guessed": all("board pin carries" in f.message for f in without.findings),
        "gap_named": "ports compared with nets only" in (without.note or ""),
    }
    return {**row, "board": path.parent.name, "findings": len(whole.findings), "pass": all(row.values())}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(p.relative_to(ROOT)) for p in (*map(_path, BOARDS), gate_phase53.PCB) if not p.is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase60", "times": times()}  # first, alone on the machine
    runs = tier2_runs() | shared_runs.tier2([gate_phase47.FIXTURE, gate_phase53.BOARD])
    gate_phase46.CHAIN = (5, *range(8, 60))
    boards = gate_phase57._loaded()  # pyright: ignore[reportPrivateUsage]
    result |= {
        "release": gate_phase58.release(VERSION),
        "old_report": gate_phase58.old_report(runs["flyby-fixture"], OLD),
        "loading": loading(boards),
        "layer_names": layer_names(boards),
        "functions": functions(boards),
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
    (ROOT / "evals" / "phase60_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, part in result.items():
        if isinstance(part, dict):
            print(f"{name}: {part}")
    print(f"gate phase60: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
