# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""KiCad and IPC-2581 readers give the same board model for the same design (phase-6/02).

The IPC-2581 file is exported with `kicad-cli pcb export ipc2581`, so these tests carry the
`kicad` marker. Known format limits (not compared): die lengths, pin functions and net classes
are not in IPC-2581, nor pads without a net; zones arrive as filled contours
rather than outlines; the copper layer names map back by stack order (D-047). KiCad 9.0.9
writes the dielectric stack shifted by one (silkscreen as the first dielectric, the last
prepreg dropped), so via lengths are compared with the KiCad stackup and the exported total is
only reported (D-056).
On public boards (phase-58/03): zones without fills are not exported, a board without a stackup gets a
made-up one, and a colon in a net name becomes an underscore.
"""

import math
import subprocess
from pathlib import Path

import pytest

from skewgate.board import load_board
from skewgate.board.kicad_drc import find_kicad_cli
from skewgate.board.length import net_lengths
from skewgate.board.model import Board
from skewgate.board.shorts import shorts
from skewgate.pipeline import run_board

ROOT = Path(__file__).resolve().parent.parent
BOARDS = [
    (ROOT / "tests" / "data" / "four_layer.kicad_pcb", None),
    (
        ROOT / "boards" / "artix-dc-scm" / "artix-dc-scm.kicad_pcb",
        ROOT / "boards" / "artix-dc-scm" / "constraints.yaml",
    ),
    (ROOT / "boards" / "butterstick" / "ButterStick.kicad_pcb", None),  # KiCad 6 file (D-059)
]
LENGTH_TOL_MM = 0.01


def _export(board: Path) -> Path:
    """Export once per board revision; a large board takes kicad-cli over 10 minutes (D-056)."""
    exe = find_kicad_cli()
    assert exe is not None
    cache = ROOT / "out" / "ipc-cache"
    cache.mkdir(parents=True, exist_ok=True)
    target = cache / f"{board.stem}-{board.stat().st_mtime_ns}.xml"
    if not target.is_file():
        tmp = target.with_suffix(".part")
        cmd = [exe, "pcb", "export", "ipc2581", "--units", "mm", "--output", str(tmp), str(board)]
        subprocess.run(cmd, check=True, capture_output=True, timeout=3600)
        tmp.rename(target)
    return target


def _named_pads(board: Board) -> list[tuple[str, str, str | None]]:
    # pads without a net: KiCad 9 drops some and names others PAD<n> in IPC-2581
    return sorted((p.refdes, p.pin, p.net) for f in board.footprints for p in f.pads if p.net)


def _via_kinds(board: Board) -> list[tuple[float, float, str]]:
    # IPC-2581 has no micro via: a micro via is blind there
    kind = {"micro": "blind"}
    return sorted(
        (round(v.position.x, 3), round(v.position.y, 3), kind.get(v.via_type, v.via_type)) for v in board.vias
    )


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
def test_readers_agree(board: Path, constraints: Path | None) -> None:
    if not board.exists():
        pytest.skip(f"{board.name} missing; run bash scripts/fetch_boards.sh")
    a = load_board(board)
    b = load_board(_export(board))
    assert [la.name for la in b.layers] == [la.name for la in a.layers if la.is_copper]
    assert _named_pads(b) == _named_pads(a)
    assert len(b.vias) == len(a.vias)
    assert _via_kinds(b) == _via_kinds(a)  # phase-12/01, D-077
    if a.stackup is not None:  # exporter stack bug (D-056): measure both with the KiCad stack
        b = b.model_copy(update={"stackup": a.stackup})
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
    # IPC zones are fill contours with via anti-pads cut out, inside the KiCad outlines, so the
    # reference-plane check can only find more gaps there (D-056)
    plane = "t2.reference_plane"
    # IPC-2581 marks no net ties: jumpers drawn closed are a warning on the KiCad file alone (D-285)
    assert [(s.nets, s.jumper) for s in shorts(b)[0]] == [(s.nets, s.jumper) for s in shorts(a)[0]]
    jumpers = {("t1.short", s.nets[0]) for s in shorts(a)[0] if s.jumper}
    ka, kb = (
        sorted((f.rule_id, f.subject) for f in found if not f.rule_id.startswith("kicad.") and f.rule_id != plane)
        for found in (fa.findings, fb.findings)
    )
    assert kb == [k for k in ka if k not in jumpers]
    assert {f.subject for f in fa.findings if f.rule_id == plane} <= {
        f.subject for f in fb.findings if f.rule_id == plane
    }
