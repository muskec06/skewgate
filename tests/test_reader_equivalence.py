# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""KiCad and IPC-2581 readers give the same board model for the same design (phase-6/02).

The IPC-2581 file is exported with `kicad-cli pcb export ipc2581`, so these tests carry the
`kicad` marker. Known format limits (not compared): die lengths, pin functions and net
classes are not in IPC-2581; zones arrive as filled contours rather than outlines; the
copper layer names map back by stack order (D-047).
"""

import math
import subprocess
from pathlib import Path

import pytest

from skewgate.board import load_board
from skewgate.board.kicad_drc import find_kicad_cli
from skewgate.board.length import net_lengths
from skewgate.board.model import Board
from skewgate.pipeline import run_board

ROOT = Path(__file__).resolve().parent.parent
BOARDS = [
    (ROOT / "tests" / "data" / "four_layer.kicad_pcb", None),
    (
        ROOT / "boards" / "artix-dc-scm" / "artix-dc-scm.kicad_pcb",
        ROOT / "boards" / "artix-dc-scm" / "constraints.yaml",
    ),
]
LENGTH_TOL_MM = 0.01


def _export(board: Path, out: Path) -> Path:
    exe = find_kicad_cli()
    assert exe is not None
    target = out / f"{board.stem}.xml"
    cmd = [exe, "pcb", "export", "ipc2581", "--units", "mm", "--output", str(target), str(board)]
    subprocess.run(cmd, check=True, capture_output=True, timeout=600)
    return target


def _routed(board: Board) -> dict[str, float]:
    out: dict[str, float] = {}
    for s in board.segments:
        if s.net:
            out[s.net] = out.get(s.net, 0.0) + math.dist((s.start.x, s.start.y), (s.end.x, s.end.y))
    for a in board.arcs:
        if a.net:  # chord pair is enough to compare readers
            pts = [(a.start.x, a.start.y), (a.mid.x, a.mid.y), (a.end.x, a.end.y)]
            out[a.net] = out.get(a.net, 0.0) + math.dist(pts[0], pts[1]) + math.dist(pts[1], pts[2])
    return out


@pytest.mark.kicad
@pytest.mark.parametrize(("board", "constraints"), BOARDS, ids=lambda p: p.stem if isinstance(p, Path) else "-")
def test_readers_agree(tmp_path: Path, board: Path, constraints: Path | None) -> None:
    if not board.exists():
        pytest.skip(f"{board.name} missing; run bash scripts/fetch_boards.sh")
    a = load_board(board)
    b = load_board(_export(board, tmp_path))
    assert [la.name for la in b.layers] == [la.name for la in a.layers if la.is_copper]
    assert sum(len(f.pads) for f in b.footprints) == sum(len(f.pads) for f in a.footprints)
    assert len(b.vias) == len(a.vias)
    ra, rb = _routed(a), _routed(b)
    assert set(rb) == set(ra)
    assert all(abs(rb[n] - ra[n]) < LENGTH_TOL_MM for n in ra), "routed copper per net differs"
    la = {r.net: r for r in net_lengths(a)}
    lb = {r.net: r for r in net_lengths(b)}
    assert set(lb) == set(la)
    for net, r in la.items():
        assert abs(lb[net].length_mm - (r.length_mm - r.die_mm)) < LENGTH_TOL_MM, net
    fa = run_board(a, board.name, 2, constraints)
    fb = run_board(b, board.name, 2, constraints)
    key = sorted((f.rule_id, f.subject) for f in fa.findings if f.rule_id != "kicad.drc")
    assert sorted((f.rule_id, f.subject) for f in fb.findings if f.rule_id != "kicad.drc") == key
