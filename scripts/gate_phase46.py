#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 46 gate: plane findings say what to change, for KiCad and IPC-2581 boards alike.

Parts (all must pass):
1. Slots (phase-46/01) on zynq7035-som: for every finding that names two vias or pads, a second reader (text of the file
   alone) finds holes of these nets that far apart with that copper size, the nearest ground edge at that clearance and
   no ground on the line between them.
2. Refill: KiCad fills the ground planes of a copy again with the clearance that the findings name; no slot finding is
   left and the longest gaps add up to less than half.
Writes evals/phase46_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import math
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from gate_phase29 import _path  # pyright: ignore[reportPrivateUsage]
from gate_phase41 import _load  # pyright: ignore[reportPrivateUsage]
from gate_phase43 import Columns, _covered, _raw  # pyright: ignore[reportPrivateUsage]

from skewgate.board.kicad_drc import find_kicad_cli
from skewgate.board.load import load_board
from skewgate.board.model import Board
from skewgate.checks.registry import CheckResult
from skewgate.checks.t2.reference import reference_plane
from skewgate.constraints.model import Constraints
from skewgate.report.model import Finding

SLOTTED = "zynq7035-som"
SLOT = re.compile(
    r"on (\S+) the clearance holes of (\S+) and (\S+) leave no copper between them \(([\d.]+) mm apart, "
    r"copper ([\d.]+) and ([\d.]+) mm, clearance ([\d.]+) and ([\d.]+) mm\)"
)


def _edge(contours: list[Columns], x: float, y: float) -> float:
    """Distance to the nearest edge of the contours' columns within 1 mm."""
    best = math.inf
    for columns in contours:
        for k in range(int((x - 1) // 0.25), int((x + 1) // 0.25) + 1):
            for ax, ay, bx, by in columns.get(k, ()):
                dx, dy = bx - ax, by - ay
                t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
                best = min(best, math.hypot(ax + t * dx - x, ay + t * dy - y))
    return best


def _vias(name: str) -> dict[str, list[tuple[float, float, float]]]:
    """net -> (x, y, size) of its vias and round through pads, from the text of the file alone."""
    out: dict[str, list[tuple[float, float, float]]] = {}
    text = _path(name).read_text(encoding="utf-8")

    def place(part: str) -> tuple[float, float, float]:
        at = re.search(r"\(at (\S+) ([^\s)]+)(?: ([^\s)]+))?\)", part)
        assert at
        return float(at[1]), float(at[2]), math.radians(float(at[3] or 0))

    def add(part: str, x: float, y: float) -> None:
        size, net = re.search(r"\(size ([\d.]+)", part), re.search(r'\(net "([^"]*)"\)', part)
        if size and net:
            out.setdefault(net[1], []).append((x, y, float(size[1])))

    for part in re.findall(r"\n\t\(via\b.*?\n\t\)", text, re.S):
        add(part, *place(part)[:2])
    for footprint in re.findall(r"\n\t\(footprint\b.*?\n\t\)", text, re.S):
        x, y, turn = place(footprint)
        for pad in re.findall(r'\n\t\t\(pad "[^"]*" thru_hole circle.*?\n\t\t\)', footprint, re.S):
            dx, dy, _ = place(pad)
            add(pad, x + dx * math.cos(turn) + dy * math.sin(turn), y - dx * math.sin(turn) + dy * math.cos(turn))
    return out


def _findings(board: Board, constraints: Constraints) -> list[Finding]:
    result = reference_plane(board, constraints)
    assert isinstance(result, CheckResult)
    return result.findings


def slots() -> dict[str, object]:
    board, constraints = _load(SLOTTED)
    raw, vias = _raw(SLOTTED, {"GND"}), _vias(SLOTTED)
    named, wrong = 0, list[str]()
    for f in _findings(board, constraints):
        m = SLOT.search(f.message)
        if m is None:
            continue
        named += 1
        layer, first, second = m.groups()[:3]
        apart, size_a, size_b, clear_a, clear_b = (float(v) for v in m.groups()[3:])
        at = (f.x or 0.0, f.y or 0.0)
        a, b = (min(vias.get(n, [(0, 0, 0)]), key=lambda v: math.dist(v[:2], at)) for n in (first, second))
        ok = abs(math.dist(a[:2], b[:2]) - apart) < 0.006 and (a[2], b[2]) == (size_a, size_b)
        for v, clear in ((a, clear_a), (b, clear_b)):
            ok &= abs(_edge(raw[layer], v[0], v[1]) - v[2] / 2 - clear) < 0.02
        line = [(a[0] + (b[0] - a[0]) * k / 40, a[1] + (b[1] - a[1]) * k / 40) for k in range(41)]
        ok &= not any(_covered(raw[layer], x, y) for x, y in line)
        if not ok:
            wrong.append(f.subject)
    return {"named": named, "wrong": wrong, "pass": named > 0 and not wrong}


def refill() -> dict[str, object]:
    board, constraints = _load(SLOTTED)
    before = _findings(board, constraints)
    clearances = [f.change.mm for f in before if f.change]
    clearance, changed = min(clearances), 0

    def zone(m: re.Match[str]) -> str:
        nonlocal changed
        text = m[0]
        if '"GND"' in text and re.search(r'\(layer "In\d+\.Cu"\)', text):
            text, n = re.subn(r"\(clearance [\d.]+\)", f"(clearance {clearance})", text, count=1)
            changed += n
        return text

    source, cli = _path(SLOTTED), find_kicad_cli()
    assert cli is not None, "kicad-cli missing"
    with tempfile.TemporaryDirectory() as tmp:
        for suffix in (".kicad_pro", ".kicad_dru"):
            shutil.copy(source.with_suffix(suffix), tmp)
        path = Path(tmp) / source.name
        text = source.read_text(encoding="utf-8")
        path.write_text(re.sub(r"\n\t\(zone\n.*?\n\t\)", zone, text, flags=re.S), encoding="utf-8")
        command = [str(cli), "pcb", "drc", "--refill-zones", "--save-board", "-o", f"{tmp}/drc.rpt", str(path)]
        subprocess.run(command, check=True, capture_output=True)
        after = _findings(load_board(path), constraints)
    left = [f.subject for f in after if SLOT.search(f.message)]
    total = [round(sum(f.measured or 0.0 for f in fs), 1) for fs in (before, after)]
    errors = [sum(f.severity.value == "error" for f in fs) for fs in (before, after)]
    row = {"clearance_mm": clearance, "zones": changed, "slots": [len(clearances), len(left)], "errors": errors}
    return {**row, "longest_gaps_mm": total, "pass": changed > 0 and not left and total[1] < total[0] / 2}
