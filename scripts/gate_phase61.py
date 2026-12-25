#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 61 gate: places, sizes, release.

Parts (all must pass):
1. Places (D-266): the export of zynq7020-som in mm and in inches gives the same findings; the text and the page name
   them at pads' places as the file has them; a KiCad board's report has no `file_axes`.
2. Large (phase-61/02): COPIES of zynq7020-som side by side in one board model (over 8000 pads), some tracks left out,
   take under 10 s in t1.open_net and t1.stale_fill, with COPIES times the findings of one.
3. Release 0.17.0 and the report of 0.16.0 (gate 58's release and old_report).
4. Gate 60's loading, layer_names and functions, gate 59's altium, allegro and same_packs, gate 58's drawn, named and
   two_readers, gate 57's stubs, returns, sheets and to_fill, gate 56's report_first, gate 55's packs, parts and
   no_pack, gate 53's pack and lpddr4, gate 49's names, gate 51's memories, gate 50's series, gate 47's init.
5. Triage: each board's run compares OK with its file.
6. The tests of this phase pass, none skipped.
7. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
8. Gates 5 and 8-60 pass, are fresh (D-087) and took under 30 min of wall time together (D-243).
Writes evals/phase61_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import json
import re
import subprocess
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
import gate_phase60
import shared_runs
from gate_phase29 import BOARDS, _path, tier2_runs  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]
from gate_phase40 import triage
from gate_phase59 import SOM, Loaded  # pyright: ignore[reportPrivateUsage]

from skewgate.board.kicad_drc import find_kicad_cli
from skewgate.board.model import Board
from skewgate.checks.registry import REGISTRY, run_checks
from skewgate.constraints import constraints_from_data
from skewgate.pipeline import run_pipeline
from skewgate.report import summary
from skewgate.report.html import render_html

ROOT = Path(__file__).resolve().parent.parent
VERSION = "0.17.0"
OLD = "0.16.0"
NAMES = ("file_places", "layer_names", "methods", "findings_diff", "ipc2581", "ipc_shapes", "stale_fill")
TESTS = tuple(f"tests/test_{n}.py" for n in NAMES)
COPIES = 5
SAME = 0.05  # ps, mm or count, between two exports of one board
LARGE_S = 10.0


@shared_runs.once("gate61-places")
def places(boards: Loaded) -> dict[str, object]:
    path = boards[SOM][0]
    exe = find_kicad_cli()
    assert exe is not None
    rows: dict[str, dict[str, object]] = {}
    found: list[list[tuple[str, str, float]]] = []
    ok = True
    for unit, name in (("mm", "mm"), ("in", "in")):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "b.xml"
            cmd = [
                exe,
                "pcb",
                "export",
                "ipc2581",
                "--units",
                unit,
                "--precision",
                "6",
                "--output",
                str(out),
                str(path),
            ]
            subprocess.run(cmd, check=True, capture_output=True, timeout=600)
            report = run_pipeline(out, 1, path.parent / "constraints.yaml")
            text = out.read_text(encoding="utf-8")
        there = {(float(x), float(y)) for x, y in re.findall(r'<Location x="([-\d.]+)" y="([-\d.]+)"', text)}
        axes = report.file_axes
        at = [(f.x, f.y) for f in report.findings if f.x is not None and f.y is not None]
        near = 0
        for x, y in at:
            shown = axes.place(x or 0.0, y or 0.0) if axes else (x or 0.0, y or 0.0)
            near += any(abs(shown[0] - a) < 1e-3 and abs(shown[1] - b) < 1e-3 for a, b in there)
        line = f"places: in the coordinates of the file, y pointing up, {name}"
        row = {
            "unit": axes is not None and axes.unit == name and axes.y_up,
            "named": line in summary(report) and line in render_html(report),
            "at_the_pads": near == len(at) > 0,
        }
        ok = ok and all(row.values())
        rows[unit] = {**row, "findings": len(at)}
        found.append([(f.rule_id, f.subject, f.measured or 0.0) for f in report.findings])
    kicad = run_pipeline(path, 1, path.parent / "constraints.yaml").file_axes is None
    pairs = list(zip(sorted(found[0]), sorted(found[1]), strict=False))  # the files round at different places
    same = len(found[0]) == len(found[1]) and all(a[:2] == b[:2] and abs(a[2] - b[2]) < SAME for a, b in pairs)
    return {"units": rows, "kicad_has_none": kicad, "same_findings": same, "pass": ok and kicad and same}


def _side_by_side(board: Board, copies: int) -> Board:
    """`copies` of the board in one model, each with its own nets and parts."""
    box = board.extent()
    assert box is not None
    step = box[2] - box[0] + 10

    def moved(value: object, k: int) -> object:
        if isinstance(value, dict):
            row: dict[str, object] = {}
            for key, v in value.items():
                named = key in ("net", "refdes") and isinstance(v, str) and v
                row[key] = f"{v}#{k}" if named else moved(v, k)
            if {"x", "y"} == value.keys():
                row["x"] = value["x"] + k * step
            if isinstance(xy := value.get("xy"), (tuple, list)):
                row["xy"] = [v + k * step if n % 2 == 0 else v for n, v in enumerate(xy)]
            return row
        return [moved(v, k) for v in value] if isinstance(value, (tuple, list)) else value

    data = board.model_dump()
    parts = ("footprints", "segments", "arcs", "vias", "zones")
    for part in parts:
        data[part] = [moved(v, k) for k in range(copies) for v in data[part]]
    data["nets"] = [{**n, "name": f"{n['name']}#{k}"} for k in range(copies) for n in data["nets"]]
    return Board.model_validate(data)


@shared_runs.once("gate61-large")
def large(boards: Loaded) -> dict[str, object]:
    whole = boards[SOM][1]
    left = tuple(s for i, s in enumerate(whole.segments) if i % 10)  # without every tenth track nets fall apart
    one = whole.model_copy(update={"segments": left})
    many = _side_by_side(one, COPIES)
    none = constraints_from_data({"version": 1})
    checks = [REGISTRY["t1.open_net"], REGISTRY["t1.stale_fill"]]
    few = run_checks(one, none, checks)[0]
    start = time.perf_counter()
    found, runs = run_checks(many, none, checks)
    seconds = round(time.perf_counter() - start, 1)
    row = {
        "pads_enough": len(many.pads) > 8000,
        "in_time": seconds < LARGE_S,
        "ran": all(r.status == "ok" for r in runs),
        "findings_times_copies": len(found) == COPIES * len(few) > 0,
    }
    return {**row, "pads": len(many.pads), "seconds": seconds, "findings": len(found), "pass": all(row.values())}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(p.relative_to(ROOT)) for p in (*map(_path, BOARDS), gate_phase53.PCB) if not p.is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase61", "times": times()}  # first, alone on the machine
    runs = tier2_runs() | shared_runs.tier2([gate_phase47.FIXTURE, gate_phase53.BOARD])
    gate_phase46.CHAIN = (5, *range(8, 61))
    boards = gate_phase57._loaded()  # pyright: ignore[reportPrivateUsage]
    result |= {
        "release": gate_phase58.release(VERSION),
        "old_report": gate_phase58.old_report(runs["flyby-fixture"], OLD),
        "places": places(boards),
        "large": large(boards),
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
    (ROOT / "evals" / "phase61_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, part in result.items():
        if isinstance(part, dict):
            print(f"{name}: {part}")
    print(f"gate phase61: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
