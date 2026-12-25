# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Pads beside their hole and rings that differ per layer, as the checks take them (phase-66/01, D-280)."""

import pytest

from skewgate.board.foreign import foreign_copper
from skewgate.board.graph import build_graph, net_items
from skewgate.board.length import build_length_graph, path_between
from skewgate.board.model import Board, Fill, Pad
from skewgate.checks.t2.slots import signal_holes
from skewgate.checks.t2.track_stub import track_stubs
from tests.fixtures.builder import BoardBuilder

BOTH = ("F.Cu", "B.Cu")


def _pads(board: Board, refdes: str, **new: object) -> Board:
    """The board with fields of the pads of a part replaced."""
    parts = tuple(
        fp.model_copy(update={"pads": tuple(p.model_copy(update=new) for p in fp.pads)}) if fp.refdes == refdes else fp
        for fp in board.footprints
    )
    return board.model_copy(update={"footprints": parts})


def _vias(board: Board, *rings: tuple[str, float]) -> Board:
    return board.model_copy(update={"vias": tuple(v.model_copy(update={"rings": rings}) for v in board.vias)})


def _islands(board: Board, net: str = "A") -> int:
    return len(build_graph(net, net_items(board)[net]).islands)


@pytest.mark.parametrize(("x", "joined"), [(0.0, True), (0.9, True), (1.45, True), (1.7, False), (-0.4, False)])
def test_a_track_ends_at_the_hole_or_on_the_copper_beside_it(x: float, joined: bool) -> None:
    """Hole of 0.4 mm at 0, copper from 0.5 to 1.5 mm."""
    b = BoardBuilder().pad("U1", "1", "A", (0, 0), size=(1.0, 0.4)).track("A", [(x, 0), (x, 5)], width=0.1)
    b.pad("U2", "1", "A", (x, 5))
    new = {"offset": (1.0, 0.0), "drill": 0.4, "layers": BOTH, "angle": 0.0, "shape": "rect"}
    board = _pads(b.build(), "U1", **new)
    assert (_islands(board) == 1) is joined
    assert (track_stubs(board, "A", net_items(board)["A"]) == []) is joined


def test_a_via_on_the_shifted_copper_and_not_where_it_would_be() -> None:
    def islands(x: float) -> int:
        b = BoardBuilder().pad("U1", "1", "A", (0, 0), size=(0.6, 0.6)).via("A", (x, 0), size=0.4)
        return _islands(_pads(b.build(), "U1", offset=(1.0, 0.0), angle=0.0))

    assert [islands(x) for x in (0.0, 1.0, 1.4, -0.4)] == [2, 1, 1, 2]


def test_length_runs_to_the_track_end_in_the_shifted_pad() -> None:
    b = BoardBuilder().track("A", [(1, 0), (11, 0)])
    b.pad("U1", "1", "A", (0, 0), size=(0.6, 0.6)).pad("U2", "1", "A", (11, 0))
    board = _pads(b.build(), "U1", offset=(1.0, 0.0), angle=0.0)
    g = build_length_graph(board, "A")
    path = path_between(g, *sorted(g.pads))
    assert path is not None and path.length_mm == pytest.approx(10.0)


def test_corner_radius_of_the_file() -> None:
    """A via beside the corner: a nearly square one reaches it, one rounded to a quarter (not given) or a half not."""
    b = BoardBuilder().pad("U1", "1", "A", (0, 0), size=(1.0, 1.0)).via("A", (0.6, 0.6), size=0.4)
    board = b.build()
    got = [
        _islands(_pads(board, "U1", shape="roundrect", angle=0.0, corner_ratio=ratio)) for ratio in (0.05, 0.5, None)
    ]
    assert got == [1, 2, 2]


def test_a_via_without_a_ring_on_a_layer() -> None:
    b = BoardBuilder().via("A", (0, 0), size=0.6, drill=0.3)
    b.track("A", [(0.25, 0), (5, 0)], width=0.1).track("A", [(0.25, 0), (5, 0)], layer="In2.Cu", width=0.1)
    b.track("A", [(0.1, 0), (0.1, 5)], layer="B.Cu", width=0.1)
    board = b.build()
    assert _islands(board) == 1
    assert _islands(_vias(board, ("F.Cu", 0.6))) == 2  # In2.Cu ends 0.05 mm beside the hole, B.Cu on it
    assert _islands(_vias(board, ("F.Cu", 0.6), ("In2.Cu", 0.5))) == 1


def test_a_fill_that_keeps_clear_of_the_bare_hole() -> None:
    b = BoardBuilder().via("A", (0, 0), size=0.6, drill=0.3)
    b.zone("A", "In1.Cu", [(0.25, -5), (5, -5), (5, 5), (0.25, 5)])
    fill = Fill(layer="In1.Cu", xy=(0.25, -5.0, 5.0, -5.0, 5.0, 5.0, 0.25, 5.0))
    board = b.build()
    board = board.model_copy(update={"zones": (board.zones[0].model_copy(update={"fills": (fill,)}),)})
    assert _islands(board) == 1
    assert _islands(_vias(board, ("F.Cu", 0.6))) == 2
    assert _islands(_vias(board, ("F.Cu", 0.6), ("In1.Cu", 0.6))) == 1


def test_a_through_pad_without_copper_on_a_layer() -> None:
    b = BoardBuilder().pad("J1", "1", "A", (0, 0), size=(1.0, 1.0)).track("A", [(0.4, 0), (5, 0)], layer="B.Cu")
    board = _pads(b.build(), "J1", layers=BOTH, drill=0.4)
    assert _islands(board) == 1
    assert _islands(_pads(board, "J1", rings=(("B.Cu", 0.4),))) == 2
    assert _islands(_pads(board, "J1", rings=(("F.Cu", 0.4),))) == 1


def test_copper_beside_its_hole_inside_the_fill_of_another_net() -> None:
    b = BoardBuilder().pad("J1", "1", "A", (0, 0), size=(1.0, 1.0)).net("B")
    b.zone("B", "F.Cu", [(1, -5), (5, -5), (5, 5), (1, 5)])
    fill = Fill(layer="F.Cu", xy=(1.0, -5.0, 5.0, -5.0, 5.0, 5.0, 1.0, 5.0))
    board = b.build()
    board = board.model_copy(update={"zones": (board.zones[0].model_copy(update={"fills": (fill,)}),)})
    assert foreign_copper(board) == []
    (one,) = foreign_copper(_pads(board, "J1", offset=(2.0, 0.0), drill=0.4))
    assert (one.net, one.x, one.y) == ("B", 2.0, 0.0)


def test_holes_in_the_planes_have_the_size_of_the_layer() -> None:
    board = BoardBuilder().via("A", (0, 0), size=0.6, drill=0.3).build()
    board = _vias(board, ("F.Cu", 0.6), ("B.Cu", 0.5))
    got = {la: h.radius for h in signal_holes(board, {"A"}) for la in h.layers}
    assert got == {"F.Cu": 0.3, "In1.Cu": 0.15, "In2.Cu": 0.15, "B.Cu": 0.25}


def test_middle() -> None:
    pad = BoardBuilder().pad("U1", "1", "A", (1, 2)).build().pads[0]
    assert isinstance(pad, Pad) and pad.middle == (1.0, 2.0)
    assert pad.model_copy(update={"offset": (0.5, -1.0)}).middle == (1.5, 1.0)
