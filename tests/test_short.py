# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""t1.short: copper of two nets that overlaps (phase-65/01, D-277)."""

import re
from pathlib import Path

import pytest

from skewgate.board import load_board
from skewgate.board.model import Arc, Board, Point
from skewgate.board.shorts import shorts
from skewgate.checks.registry import CheckResult
from skewgate.checks.t1.short import short
from skewgate.constraints import constraints_from_data
from tests.fixtures.builder import BoardBuilder


def _pad(board: Board, refdes: str, **new: object) -> Board:
    """The board with fields of the pads of a part replaced."""
    parts = tuple(
        fp.model_copy(update={"pads": tuple(p.model_copy(update=new) for p in fp.pads)}) if fp.refdes == refdes else fp
        for fp in board.footprints
    )
    return board.model_copy(update={"footprints": parts})


def _found(board: Board) -> list[tuple[tuple[str, str], str, float, int]]:
    return [(s.nets, s.layer, round(s.depth, 3), s.count) for s in shorts(board)[0]]


def _items(kind_a: str, kind_b: str, apart: float) -> Board:
    """An item of net A at the origin and one of net B to its right; all are 0.4 mm wide."""
    b = BoardBuilder()
    for ref, kind, net, x in (("U1", kind_a, "A", 0.0), ("U2", kind_b, "B", 0.4 + apart)):
        if kind == "track":
            b.track(net, [(x, -3), (x, 3)], width=0.4)
        elif kind == "via":
            b.via(net, (x, 0.0), size=0.4)
        else:
            b.pad(ref, "1", net, (x, 0.0))
    return b.build()


KINDS = ("track", "via", "pad")


@pytest.mark.parametrize("kind_a", KINDS)
@pytest.mark.parametrize("kind_b", KINDS)
def test_each_pair_of_kinds(kind_a: str, kind_b: str) -> None:
    assert _found(_items(kind_a, kind_b, 0.01)) == []
    assert _found(_items(kind_a, kind_b, 0.0)) == []
    got = _found(_items(kind_a, kind_b, -0.05))
    assert [(nets, depth) for nets, _, depth, _ in got] == [(("A", "B"), 0.05)]


def test_tracks_that_cross_and_other_layers() -> None:
    b = BoardBuilder().track("A", [(-5, 0), (5, 0)], width=0.1).track("B", [(0.3, -5), (0.3, 5)], width=0.1)
    (one,) = shorts(b.build())[0]
    assert (one.nets, one.what, one.count) == (("A", "B"), ("track", "track"), 1) and one.depth == pytest.approx(0.1)
    assert abs(one.at[0] - 0.3) <= 0.5 and abs(one.at[1]) <= 0.5
    b = BoardBuilder().track("A", [(-5, 0), (5, 0)]).track("B", [(0, -5), (0, 5)], layer="B.Cu")
    assert _found(b.build()) == []


def test_arc() -> None:
    arc = Arc(start=Point(x=-2, y=0), mid=Point(x=0, y=2), end=Point(x=2, y=0), width=0.1, layer="F.Cu", net="A")
    at = 2 / 2**0.5  # on the arc between its three points
    on = BoardBuilder().via("B", (at, at), size=0.4).net("A").build().model_copy(update={"arcs": (arc,)})
    chord = BoardBuilder().via("B", (1.0, 1.0), size=0.4).net("A").build().model_copy(update={"arcs": (arc,)})
    assert [n for n, *_ in _found(on)] == [("A", "B")] and _found(chord) == []


def test_a_via_on_a_via_is_one_place_on_all_layers() -> None:
    b = BoardBuilder().via("A", (0, 0)).via("B", (0.2, 0)).via("A", (5, 0)).via("B", (5.2, 0))
    assert _found(b.build()) == [(("A", "B"), "F.Cu", 0.25, 1)] * 2


def test_turned_pads() -> None:
    b = BoardBuilder().pad("U1", "1", "A", (0, 0), size=(2.0, 0.2)).via("B", (0.6, 0.6), size=0.3)
    board = b.build()
    assert _found(board) == []
    assert _found(_pad(board, "U1", angle=45.0)) == []  # counter-clockwise on screen: up to the right, y points down
    assert _found(_pad(board, "U1", angle=-45.0)) == [(("A", "B"), "F.Cu", 0.25, 1)]
    assert _found(_pad(board, "U1", angle=-45.0, shape="oval")) == [(("A", "B"), "F.Cu", 0.25, 1)]


def test_pads_that_cross_without_a_corner_in_each_other() -> None:
    b = BoardBuilder().pad("U1", "1", "A", (0, 0), size=(2.0, 0.2)).pad("U2", "1", "B", (0, 0), size=(0.2, 2.0))
    assert [n for n, *_ in _found(b.build())] == [("A", "B")]


def test_round_pads_have_no_corners() -> None:
    board = BoardBuilder().pad("U1", "1", "A", (0, 0), size=(1, 1)).via("B", (0.55, 0.55), size=0.4).build()
    assert len(_found(board)) == 1
    assert _found(_pad(board, "U1", shape="circle")) == []


def test_pads_of_unknown_shape_are_counted_and_left_out() -> None:
    board = BoardBuilder().pad("U1", "1", "A", (0, 0)).via("B", (0, 0)).build()
    for new in ({"shape": "custom"}, {"angle": None}, {"shape": "circle", "size": (1.0, 2.0)}):
        assert shorts(_pad(board, "U1", **new)) == ([], 1)


def test_net_tie() -> None:
    b = BoardBuilder().pad("NT1", "1", "A", (0, 0)).pad("NT1", "2", "B", (0.2, 0))
    assert len(_found(b.build())) == 1
    assert _found(b.tie("NT1", ("1", "2")).build()) == []


def test_free_pins_and_nets_of_one_pad(tmp_path: Path) -> None:
    b = BoardBuilder().pad("U1", "1", "A", (0, 0)).pad("U3", "1", "A", (5, 0)).track("A", [(0, 0), (5, 0)])
    b.pad("U2", "1", "NC", (2, 0))
    result = short(b.build(), constraints_from_data({"version": 1}))
    assert isinstance(result, CheckResult)
    (f,) = result.findings
    assert (f.subject, f.severity, f.measured, f.unit) == ("A", "warning", 0.264, "mm")
    assert "NC has one pad" in f.message
    assert _found(_pad(b.build(), "U2", free=True)) == []
    path = b.write(tmp_path / "nc.kicad_pcb")
    text = path.read_text()
    assert len(_found(load_board(path))) == 1
    path.write_text(re.sub(r'(\(net [^()]*"NC"\))(?=[^\n]*\n?[^\n]*)', r'\1 (pintype "free")', text))
    assert [p.free for p in load_board(path).pads if p.refdes == "U2"] == [True]


def test_two_nets_with_many_pads_are_an_error() -> None:
    b = BoardBuilder()
    for net, y in (("A", 0.0), ("B", 1.0)):
        b.pad("U1", net, net, (0, y)).pad("U2", net, net, (5, y)).track(net, [(0, y), (5, y)])
    b.track("A", [(2, 0), (2, 1)])
    result = short(b.build(), constraints_from_data({"version": 1}))
    assert isinstance(result, CheckResult) and [f.severity for f in result.findings] == ["error"]
