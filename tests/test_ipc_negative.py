# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Negative planes of an IPC-2581 file, as Cadence Allegro writes them (phase-59/02, D-260)."""

import re
from pathlib import Path

import numpy as np

from skewgate.board import load_board
from skewgate.board.model import Board, Point
from skewgate.board.planes import Planes
from skewgate.checks.registry import CheckResult
from skewgate.checks.t1.open_net import open_net
from skewgate.constraints import constraints_from_data
from skewgate.report.coverage import not_checked

IPC = Path(__file__).parent / "data" / "four_layer.xml"
NONE = constraints_from_data({"version": 1})


def _hole(net: str, x: float, y: float, contact: bool, pin: str = "") -> str:
    """What is etched around a hole: a circle of 1 mm, or the relief that joins it to the plane."""
    shape = '<UserPrimitiveRef id="RELIEF"/>' if contact else '<Circle diameter="1.0"/>'
    ref = f'<PinRef componentRef="J1" pin="{pin}"/>' if pin else ""
    usage = "" if pin else ' padUsage="VIA"'
    return f'<Set net="{net}"{usage}><Pad><Location x="{x}" y="{y}"/>{shape}{ref}</Pad></Set>'


def _board(tmp_path: Path, contact: bool) -> Board:
    text = IPC.read_text()
    text = re.sub(r'(<Layer name="GND1"[^>]*?)( polarity="\w+")?(/?>)', r'\1 polarity="NEGATIVE"\3', text)
    plane = _hole("GND", 9, -20, contact) + _hole("GND", 42.54, -20, contact, "2")
    plane += _hole("DDR_DQ0", 22, -22, False) + _hole("DDR_DQ0", 40, -20, False, "1")
    text = re.sub(
        r'<LayerFeature layerRef="GND1">.*?</LayerFeature>',
        f'<LayerFeature layerRef="GND1">{plane}</LayerFeature>',
        text,
        flags=re.S,
    )
    path = tmp_path / "b.xml"
    path.write_text(text)
    return load_board(path)


def _open(board: Board) -> CheckResult:
    result = open_net(board, NONE)
    assert isinstance(result, CheckResult)
    return result


def test_contacts_name_the_net_of_the_plane(tmp_path: Path) -> None:
    board = _board(tmp_path, contact=True)
    assert board.unknown_planes == ()
    (zone,) = [z for z in board.zones if z.layers == ("In1.Cu",)]
    assert zone.net == "GND"
    at = np.asarray([(22.0, 22.0), (22.45, 22.0), (22.55, 22.0), (30.0, 21.0), (9.0, 20.0)])
    assert Planes(board, ["GND"]).over(at, ["GND"], ["In1.Cu"]).tolist() == [False, False, True, True, True]
    via = next(v for v in board.vias if v.position.x == 22)
    assert via.size == 0.45  # not the hole in the plane
    assert not [f for f in _open(board).findings if f.subject == "DDR_DQ0"]


def test_a_plane_without_a_net_is_named_and_not_judged(tmp_path: Path) -> None:
    known, board = _board(tmp_path, contact=True), _board(tmp_path, contact=False)
    assert board.unknown_planes == ("In1.Cu",)
    result = _open(board)
    assert {f.subject for f in result.findings} <= {f.subject for f in _open(known).findings}
    (line,) = [x for x in not_checked(board, NONE, (1, 2, 3), ()) if "whose net the file does not give" in x]
    assert "In1.Cu (GND1)" in line


def test_what_does_not_reach_the_plane_is_still_open(tmp_path: Path) -> None:
    board = _board(tmp_path, contact=False)
    assert "GND" not in {f.subject for f in _open(board).findings}
    note = _open(board).note or ""
    assert "1 not judged" in note
    alone = board.footprints[0].pads[0].model_copy(update={"net": "GND", "position": Point(x=48, y=38), "pin": "Z1"})
    first = board.footprints[0].model_copy(update={"pads": (*board.footprints[0].pads, alone)})
    more = board.model_copy(update={"footprints": (first, *board.footprints[1:])})
    (gnd,) = [f for f in _open(Board.model_validate(more.model_dump())).findings if f.subject == "GND"]
    assert gnd.measured == 2.0  # what may be joined on the plane counts as one
