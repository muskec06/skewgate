#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 62 gate: honest connections.

Parts (all must pass):
1. Connections (D-268): on every board here without a stored fill, and on zynq7020-som with its fills taken out, each
   net that kicad-cli's DRC reports as unconnected is an open net or named as resting on an area without a fill; a board
   with all its fills names none.
2. Names (D-269): every net that zynq7020-som, zynq7035-som, polarfire-som, artix-dc-scm and data-center-dram-tester
   store with a word in braces reads as kicad-cli writes it, and no such word is left in the text and the page.
3. Release 0.18.0 and the report of 0.17.0 (gate 58's release and old_report).
4. Gate 61's places and large, gate 60's loading, layer_names and functions, gate 59's altium, allegro and same_packs,
   gate 58's drawn, named and two_readers, gate 57's stubs, returns, sheets and to_fill, gate 56's report_first, gate
   55's packs, parts and no_pack, gate 53's pack and lpddr4, gate 49's names, gate 51's memories, gate 50's series, gate
   47's init.
5. Triage: each board's run compares OK with its file.
6. The tests of this phase pass, none skipped.
7. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
8. Gates 5 and 8-61 pass, are fresh (D-087) and took under 30 min of wall time together (D-243).
Writes evals/phase62_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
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
import shared_runs
from gate_phase29 import BOARDS, _path, tier2_runs  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]
from gate_phase40 import triage
from gate_phase59 import SOM, Loaded  # pyright: ignore[reportPrivateUsage]

from skewgate.board import load_board
from skewgate.board.graph import connectivity
from skewgate.board.kicad_drc import find_kicad_cli
from skewgate.board.net_names import shown
from skewgate.checks.t1.open_net import by_outline, open_net
from skewgate.constraints import constraints_from_data
from skewgate.report import summary
from skewgate.report.html import render_html
from skewgate.report.model import Report

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tests.fixtures.builder import BoardBuilder  # noqa: E402

VERSION = "0.18.0"
OLD = "0.17.0"
NAMES = ("connectivity", "shown_names", "not_checked", "findings_diff", "layer_names", "file_places")
TESTS = tuple(f"tests/test_{n}.py" for n in NAMES)
WORDS = ("{slash}", "{dblquote}", "{lt}", "{gt}", "{space}")


def _missing(path: Path) -> set[str]:
    """Nets that kicad-cli's DRC of the file reports as unconnected, as it writes them."""
    exe = find_kicad_cli()
    assert exe is not None
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "drc.json"
        cmd = [exe, "pcb", "drc", "--format", "json", "--output", str(out), str(path)]
        subprocess.run(cmd, check=True, capture_output=True, timeout=600)
        rows = json.loads(out.read_text(encoding="utf-8"))["unconnected_items"]
    found = (re.search(r"\[(.*)\]", u["items"][0]["description"], re.DOTALL) for u in rows)
    return {re.sub(r"\s", " ", m[1]) for m in found if m}


def _without_fills(text: str) -> str:
    """The board file with every `(filled_polygon ...)` taken out."""
    out: list[str] = []
    at = 0
    while (start := text.find("(filled_polygon", at)) >= 0:
        out.append(text[at:start])
        depth, at = 0, start
        while True:
            depth += {"(": 1, ")": -1}.get(text[at], 0)
            at += 1
            if depth == 0:
                break
    return "".join([*out, text[at:]])


@shared_runs.once("gate62-connections")
def connections(boards: Loaded) -> dict[str, object]:
    rows: dict[str, object] = {}
    ok = True
    none = constraints_from_data({"version": 1})
    with tempfile.TemporaryDirectory() as tmp:
        emptied = Path(tmp) / "emptied.kicad_pcb"
        emptied.write_text(_without_fills(boards[SOM][0].read_text(encoding="utf-8")), encoding="utf-8")
        jobs = {name: (path, board) for name, (path, board, _) in boards.items()}
        jobs = {n: (p, b) for n, (p, b) in jobs.items() if any(z.net and z.fills is None for z in b.zones)}
        jobs[f"{SOM} without fills"] = (emptied, load_board(emptied))
        for name, (path, board) in jobs.items():
            result = open_net(board, none)
            theirs = _missing(path)
            open_ = {shown(f.subject) for f in result.findings}
            assumed = {shown(g.net) for g in connectivity(board) if by_outline(g, board)}
            row = {"covered": theirs <= open_ | assumed, "named": bool(result.not_checked) == bool(assumed)}
            ok = ok and all(row.values())
            rows[name] = {**row, "kicad": len(theirs), "open": len(open_), "assumed": len(assumed)}
    full = boards[SOM][1]
    quiet = not open_net(full, none).not_checked and not any(z.net and z.fills is None for z in full.zones)
    emptied_row = rows[f"{SOM} without fills"]
    real = isinstance(emptied_row, dict) and emptied_row["assumed"] > 0 and emptied_row["kicad"] > 0
    return {"boards": rows, "filled_names_none": quiet, "emptied_has_some": real, "pass": ok and quiet and real}


@shared_runs.once("gate62-shown_names")
def shown_names(boards: Loaded, runs: dict[str, dict[str, Any]]) -> dict[str, object]:
    stored = sorted({n.name for _, board, _ in boards.values() for n in board.nets if n.name != shown(n.name)})
    small = BoardBuilder()
    for k, net in enumerate(stored):
        small.pad(f"R{k}", "1", net, (0, 3 * k)).pad(f"Q{k}", "1", net, (10, 3 * k))
    with tempfile.TemporaryDirectory() as tmp:
        same = _missing(small.write(Path(tmp) / "b.kicad_pcb")) == {shown(n) for n in stored}
    left = 0
    for data in runs.values():
        report = Report.model_validate(data)
        left += sum(w in text for text in (summary(report), render_html(report)) for w in WORDS)
    row = {"as_kicad": same, "none_left": left == 0, "some_there": len(stored) > 50}
    return {**row, "names": len(stored), "pass": all(row.values())}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(p.relative_to(ROOT)) for p in (*map(_path, BOARDS), gate_phase53.PCB) if not p.is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase62", "times": times()}  # first, alone on the machine
    runs = tier2_runs() | shared_runs.tier2([gate_phase47.FIXTURE, gate_phase53.BOARD])
    gate_phase46.CHAIN = (5, *range(8, 62))
    boards = gate_phase57._loaded()  # pyright: ignore[reportPrivateUsage]
    result |= {
        "release": gate_phase58.release(VERSION),
        "old_report": gate_phase58.old_report(runs["flyby-fixture"], OLD),
        "connections": connections(boards),
        "shown_names": shown_names(boards, runs),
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
    (ROOT / "evals" / "phase62_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, part in result.items():
        if isinstance(part, dict):
            print(f"{name}: {part}")
    print(f"gate phase62: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
