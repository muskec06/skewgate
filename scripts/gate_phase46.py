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
3. IPC-2581 (phase-46/02): KiCad's export of three boards gives the findings of the .kicad_pcb for t1.open_net,
   t1.stale_fill, t2.reference_plane and t2.return_via, value for value (0.02 mm); the zones of both are filled.
4. Triage: each board's run compares OK with its file (gate 40's part).
5. The tests of this phase pass, none skipped.
6. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
7. Gates 5 and 8-45 pass, are fresh (D-087) and took under CHAIN_LIMIT_S of wall time together (phase-46/03).
Writes evals/phase46_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

from gate_phase13 import gates
from gate_phase29 import BOARDS, _path, tier2_runs  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]
from gate_phase40 import triage
from gate_phase41 import _load  # pyright: ignore[reportPrivateUsage]
from gate_phase43 import Columns, _covered, _raw  # pyright: ignore[reportPrivateUsage]
from run_gates import load_runs

from skewgate.board.kicad_drc import find_kicad_cli
from skewgate.board.load import load_board
from skewgate.board.model import Board
from skewgate.checks.registry import CheckResult, SkipCheck
from skewgate.checks.t1.open_net import open_net
from skewgate.checks.t1.stale_fill import stale_fill
from skewgate.checks.t2.reference import reference_plane
from skewgate.checks.t2.return_via import return_via
from skewgate.constraints import load_constraints
from skewgate.constraints.model import Constraints
from skewgate.constraints.packs import resolve
from skewgate.constraints.schema import Group
from skewgate.report.model import Finding

ROOT = Path(__file__).resolve().parent.parent
SLOTTED = "zynq7035-som"
EXPORTED = ("butterstick", "zynq7020-som", SLOTTED)  # kicad-cli 10.0.9 does not finish the export of the other two
CHAIN = (5, *range(8, 46))
CHAIN_LIMIT_S = 30 * 60.0
TESTS = tuple(f"tests/test_{n}.py" for n in ("slots", "ipc2581", "stale_fill", "reference", "causes"))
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


def _values(
    check: Any, board: Board, constraints: Constraints
) -> dict[tuple[str, str | None], tuple[object, float]] | str:
    try:
        result = check(board, constraints)
    except SkipCheck as exc:
        return exc.reason
    found = result.findings if isinstance(result, CheckResult) else result
    return {(f.subject, f.layer): ((f.severity.value, f.over), f.measured or 0.0) for f in found}


def _trial(constraints: Constraints) -> Constraints:
    """No board sets max_return_via; 1 mm for every group with a reference, so that t2.return_via has work."""
    source = {"document": "skewgate gate phase46", "revision": "1", "section": "trial value, not a board limit"}
    groups = tuple(
        Group.model_validate({**g.model_dump(exclude_none=True), "max_return_via": "1 mm", "source": source})
        if g.reference
        else g
        for g in constraints.spec.groups
    )
    return constraints.model_copy(update={"spec": constraints.spec.model_copy(update={"groups": groups})})


def _same(name: str) -> dict[str, object]:
    board, constraints = _load(name)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / f"{name}.xml"
        command = [str(find_kicad_cli()), "pcb", "export", "ipc2581", "-o", str(path), str(_path(name))]
        subprocess.run(command, check=True, capture_output=True, timeout=300)
        other = load_board(path)
    exported, _ = resolve(load_constraints(ROOT / "boards" / name / "constraints.yaml"), other)
    row: dict[str, object] = {}
    ok = all(z.fills is not None for b in (board, other) for z in b.zones)
    for check in (open_net, stale_fill, reference_plane, return_via):
        a, b = _values(check, board, _trial(constraints)), _values(check, other, _trial(exported))
        if isinstance(a, str) or isinstance(b, str):
            same, row[check.__name__] = a == b, "skipped"
        else:
            same = a.keys() == b.keys() and all(a[k][0] == b[k][0] and abs(a[k][1] - b[k][1]) < 0.02 for k in a)
            row[check.__name__] = [len(a), len(b)]
        ok &= same
    return row | {"pass": ok}


def ipc2581() -> dict[str, object]:
    with ProcessPoolExecutor(len(EXPORTED)) as pool:
        rows = dict(zip(EXPORTED, pool.map(_same, EXPORTED), strict=True))
    return {"boards": rows, "pass": all(bool(r["pass"]) for r in rows.values())}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def chain() -> dict[str, object]:
    fresh, runs = gates(CHAIN), load_runs()
    rows = [runs.get(f"phase{n}", {}) for n in CHAIN]
    spans = sorted((float(str(r.get("start", 0))), float(str(r.get("seconds", "inf")))) for r in rows)
    wall, until = 0.0, 0.0  # without the pauses between gates; some run side by side
    for start, took in spans:
        wall += max(0.0, start + took - max(start, until))
        until = max(until, start + took)
    ok = bool(fresh["pass"]) and wall < CHAIN_LIMIT_S
    return fresh | {"wall_s": round(wall, 1), "limit_s": CHAIN_LIMIT_S, "pass": ok}


def main() -> int:
    missing = [str(_path(n).relative_to(ROOT)) for n in BOARDS if not _path(n).is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase46", "times": times()}
    with ProcessPoolExecutor(2) as pool:
        parts = {"slots": pool.submit(slots), "refill": pool.submit(refill)}
        result |= {"ipc2581": ipc2581(), "triage": triage(tier2_runs())}
        result |= {name: part.result() for name, part in parts.items()}
    result |= {"phase_tests": phase_tests(), "gates": chain()}
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase46_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name in ("times", "slots", "refill", "ipc2581", "triage", "phase_tests", "gates"):
        print(f"{name}: {result[name]}")
    print(f"gate phase46: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
