#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 58 gate: what the reader leaves out, and version 0.15.0.

Parts (all must pass):
1. Release (phase-58/03b): pyproject and `skewgate --version` agree, are 0.15.0 or later, CHANGELOG.md has the 0.15.0
   entry, and the wheel installs, runs and loads every pack.
2. Old report: tests/data/findings-0.14.0.json, written by the code of 0.14.0 on flyby-fixture, is read and compared
   with today's run: nothing new, gone or changed.
3. Drawn copper: on five boards all track segments are rewritten as graphic lines with their net; open nets and
   routed length per net and layer stay the same (D-255). Without these lines more nets are open.
4. Named: a curve and a back drill that takes nothing away, on a group net, show in the report's "not checked"; a
   board without copper layers is refused; a stackup of equal dielectrics is named, here only on artix-dc-scm (D-255,
   D-257).
5. Two readers: the fixtures and zynq7020-som, exported by kicad-cli as IPC-2581, give the open nets, the vias, the
   routed length per net and layer and the pad angles of the KiCad file (D-257).
6. Gate 57's stubs, returns, sheets and to_fill, gate 56's report_first, gate 55's packs, parts and no_pack, gate 53's
   pack and lpddr4, gate 49's names, gate 51's memories, gate 50's series, gate 47's init.
7. Triage: each board's run compares OK with its file.
8. The tests of this phase pass, none skipped.
9. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
10. Gates 5 and 8-57 pass, are fresh (D-087) and took under 30 min of wall time together (D-243).
Writes evals/phase58_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import fnmatch
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

import gate_phase34
import gate_phase46
import gate_phase47
import gate_phase49
import gate_phase50
import gate_phase51
import gate_phase53
import gate_phase55
import gate_phase56
import gate_phase57
import shared_runs
from gate_phase29 import BOARDS, _path, tier2_runs  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]
from gate_phase40 import triage

from skewgate.board import BoardFormatError, load_board
from skewgate.board.kicad_drc import find_kicad_cli
from skewgate.board.length import arc_length
from skewgate.board.model import Board
from skewgate.checks.registry import REGISTRY, run_checks
from skewgate.constraints import Constraints, constraints_from_data
from skewgate.report.coverage import not_checked
from skewgate.report.diff import diff_reports
from skewgate.report.model import Report

ROOT = Path(__file__).resolve().parent.parent

VERSION = "0.15.0"
OLD = "0.14.0"
NAMES = ("board_graphics", "ipc_shapes", "zone_arrays", "connectivity", "ipc2581", "findings_diff")
TESTS = tuple(f"tests/test_{n}.py" for n in NAMES)
TWICE = ("flyby-fixture", "hdi-fixture", "mpsoc-fixture", "zynq7020-som")
DRAWN = (*TWICE, "polarfire-som")
MADE_UP = ["artix-dc-scm"]  # its file carries KiCad's own stackup: seven dielectrics of 0.1857 mm, er 4.5
SEGMENT = re.compile(
    r"\(segment\s*(\(start [^()]*\))\s*(\(end [^()]*\))\s*\(width ([^()]*)\)\s*"
    r"((?:\(locked[^()]*\)\s*|locked\s*)?)(\(layer [^()]*\))"
)
SAME_MM = 0.01

type Routed = dict[tuple[str, str], float]


def release(version: str = VERSION) -> dict[str, object]:
    row = gate_phase34.release()
    later = tuple(int(x) for x in str(row["pyproject"]).split(".")) >= tuple(int(x) for x in version.split("."))
    entry = f"## {version}" in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    return row | {f"entry_{version.replace('.', '_')}": entry, "pass": bool(row["pass"]) and later and entry}


def old_report(run: dict[str, Any], version: str = OLD) -> dict[str, object]:
    text = (ROOT / "tests" / "data" / f"findings-{version}.json").read_text(encoding="utf-8")
    old = Report.model_validate_json(text)
    got = diff_reports(old, Report.model_validate(run)).counts()
    ok = got["new"] == got["gone"] == got["changed"] == 0 and got["same"] > 0 and old.tool_version == version
    return {**got, "written_by": old.tool_version, "pass": ok}


def _open(board: Board) -> set[str]:
    findings, _ = run_checks(board, constraints_from_data({"version": 1}), [REGISTRY["t1.open_net"]])
    return {f.subject for f in findings}


def _routed(board: Board) -> Routed:
    out: Counter[tuple[str, str]] = Counter()
    for s in board.segments:
        if s.net:
            out[s.net, s.layer] += ((s.end.x - s.start.x) ** 2 + (s.end.y - s.start.y) ** 2) ** 0.5  # pyright: ignore[reportArgumentType]
    for a in board.arcs:
        if a.net:
            out[a.net, a.layer] += arc_length(*((p.x, p.y) for p in (a.start, a.mid, a.end)))  # pyright: ignore[reportArgumentType]
    return dict(out)


def _same(a: Routed, b: Routed) -> bool:
    return all(abs(a.get(k, 0.0) - b.get(k, 0.0)) < SAME_MM for k in {*a, *b})


def _load(text: str) -> Board:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "b.kicad_pcb"
        path.write_text(text, encoding="utf-8")
        return load_board(path)


@shared_runs.once("gate58-drawn")
def drawn(boards: dict[str, tuple[Path, Board, Constraints]]) -> dict[str, object]:
    rows: dict[str, object] = {}
    ok = True
    for name in DRAWN:
        path, board, _ = boards[name]
        text = path.read_text(encoding="utf-8")
        lines, n = SEGMENT.subn(r"(gr_line \1 \2 (stroke (width \3) (type solid)) \5", text)
        got = _load(lines)
        without = _load(SEGMENT.sub(r"(nothing \1 \2 \5", text))
        now, before, bare = _open(got), _open(board), _open(without)
        fine = n == len(board.segments) and now == before and _same(_routed(got), _routed(board)) and bare > before
        ok = ok and fine
        rows[name] = {"lines": n, "segments": len(board.segments), "open": len(now), "open_without": len(bare)}
        rows[name] |= {"pass": fine}  # pyright: ignore[reportOperatorIssue]
    return {"boards": rows, "pass": ok}


def named(boards: dict[str, tuple[Path, Board, Constraints]]) -> dict[str, object]:
    path, board, constraints = boards["flyby-fixture"]
    text = path.read_text(encoding="utf-8")
    patterns = [p for g in constraints.spec.groups for p in g.nets]
    net = next(s.net for s in board.segments if s.net and any(fnmatch.fnmatchcase(s.net, p) for p in patterns))
    shape = "(pts (xy 0 0) (xy 1 0) (xy 1 1) (xy 2 1)) (stroke (width 0.1) (type solid))"
    curve = f'(gr_curve {shape} (layer "F.Cu") (net "{net}"))'
    via = f'(via (at 0 0) (size 0.5) (drill 0.2) (backdrill (size 0.2) (layers "B.Cu" "In1.Cu")) (net "{net}")'
    via += ' (layers "F.Cu" "B.Cu"))'
    more = _load(text[: text.rstrip().rindex(")")] + curve + via + ")\n")
    lines = not_checked(more, constraints, (1, 2, 3), ())
    seen = [w for w in ("a curve", "a back drill") if any(w in x and str(net) in x for x in lines)]
    try:
        _load('(kicad_pcb (version 20260206) (generator "pcbnew"))\n')
        empty = "read"
    except BoardFormatError:
        empty = "refused"
    assert board.stackup is not None
    sheets = ("core", "prepreg")
    flat = tuple(
        s.model_copy(update={"thickness": 0.2, "epsilon_r": 4.5}) if s.type in sheets else s
        for s in board.stackup.layers
    )
    made_up = board.model_copy(update={"stackup": board.stackup.model_copy(update={"layers": flat})})

    def stack_lines(b: Board, c: Constraints) -> int:
        return sum(x.startswith("stackup: all") for x in not_checked(b, c, (1, 2, 3), ()))

    here = [name for name, (_, b, c) in boards.items() if stack_lines(b, c)]
    ok = len(seen) == 2 and empty == "refused" and stack_lines(made_up, constraints) == 1 and here == MADE_UP
    return {
        "named": seen,
        "empty_board": empty,
        "made_up_stack": stack_lines(made_up, constraints),
        "here": here,
        "pass": ok,
    }


def _placed_vias(board: Board) -> list[tuple[float, float]]:
    return sorted((round(v.position.x, 2), round(v.position.y, 2)) for v in board.vias)


def _angles(board: Board) -> dict[tuple[str, str, float, float], tuple[float, float, float]]:
    """Pad and place -> its half turn and size, a quarter turn written as swapped sides."""
    out: dict[tuple[str, str, float, float], tuple[float, float, float]] = {}
    for p in board.pads:
        if p.net and p.shape in ("rect", "roundrect", "oval") and p.angle is not None:
            angle, (w, h) = p.angle % 180, p.size
            if angle >= 90:
                angle, w, h = angle - 90, h, w
            key = (p.refdes, p.pin, round(p.position.x, 2), round(p.position.y, 2))
            out[key] = (round(angle, 1), round(w, 3), round(h, 3))
    return out


@shared_runs.once("gate58-two_readers")
def two_readers(boards: dict[str, tuple[Path, Board, Constraints]]) -> dict[str, object]:
    exe = find_kicad_cli()
    assert exe is not None
    rows: dict[str, object] = {}
    ok = True
    for name in TWICE:
        path, board, _ = boards[name]
        if not any(z.fills for z in board.zones):  # kicad-cli exports no zone without a fill
            board = board.model_copy(update={"zones": ()})
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "b.xml"
            cmd = [exe, "pcb", "export", "ipc2581", "--units", "mm", "--output", str(out), str(path)]
            subprocess.run(cmd, check=True, capture_output=True, timeout=600)
            other = load_board(out)
        a, b = _angles(board), _angles(other)
        shared = {*a} & {*b}
        row = {
            "open": _open(other) == _open(board),
            "vias": _placed_vias(other) == _placed_vias(board),
            "routed": _same(_routed(other), _routed(board)),
            "angles": bool(shared) and all(a[k] == b[k] for k in shared),
        }
        ok = ok and all(row.values())
        rows[name] = row | {"pads": len(shared), "turned": sum(v[0] % 90 != 0 for v in a.values())}
    return {"boards": rows, "pass": ok}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(p.relative_to(ROOT)) for p in (*map(_path, BOARDS), gate_phase53.PCB) if not p.is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase58", "times": times()}  # first, alone on the machine
    runs = tier2_runs() | shared_runs.tier2([gate_phase47.FIXTURE, gate_phase53.BOARD])
    gate_phase46.CHAIN = (5, *range(8, 58))
    boards = gate_phase57._loaded()  # pyright: ignore[reportPrivateUsage]
    result |= {
        "release": release(),
        "old_report": old_report(runs["flyby-fixture"]),
        "drawn": drawn(boards),
        "named": named(boards),
        "two_readers": two_readers(boards),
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
    (ROOT / "evals" / "phase58_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, part in result.items():
        if isinstance(part, dict):
            print(f"{name}: {part}")
    print(f"gate phase58: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
