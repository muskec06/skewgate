# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""t1.short: copper of two nets that overlaps (phase-65/01, D-277)."""

import re
from pathlib import Path

import pytest

from skewgate.board import load_board
from skewgate.board.model import Arc, Board, Fill, Point, Zone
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
    for depth in (0.0, 0.05):  # edge on edge is a short too
        got = _found(_items(kind_a, kind_b, -depth))
        assert [(nets, deep) for nets, _, deep, _ in got] == [(("A", "B"), depth)]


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


def test_copper_off_the_hole(tmp_path: Path) -> None:
    b = BoardBuilder().pad("U1", "1", "A", (0, 0), size=(0.4, 0.4)).via("B", (0.6, 0), size=0.4)
    path = b.write(tmp_path / "offset.kicad_pcb")
    assert _found(load_board(path)) == []
    text = path.read_text()
    assert text.count("(size 0.4 0.4)") == 1
    path.write_text(text.replace("(size 0.4 0.4)", "(size 0.4 0.4) (drill (offset 0.3 0))"))
    assert [d for _, _, d, _ in _found(load_board(path))] == [0.1]
    # turned by 90 degrees (counter-clockwise on screen) the copper goes up, away from the via
    path.write_text(re.sub(r"(\(at [^()]*)\) \(size 0.4 0.4\)", r"\1 90) (size 0.4 0.4) (drill (offset 0.3 0))", text))
    (pad,) = load_board(path).pads
    assert pad.offset == pytest.approx((0.0, -0.3))
    assert _found(load_board(path)) == []


def test_corner_ratio_of_the_file() -> None:
    board = BoardBuilder().pad("U1", "1", "A", (0, 0), size=(1, 1)).via("B", (0.6, 0.6), size=0.4).build()
    assert len(_found(_pad(board, "U1", shape="roundrect", corner_ratio=0.05))) == 1
    assert _found(_pad(board, "U1", shape="roundrect", corner_ratio=0.5)) == []


def test_layers_without_a_ring(tmp_path: Path) -> None:
    b = BoardBuilder().via("A", (0, 0), size=0.5, drill=0.2).track("B", [(0.3, -2), (0.3, 2)], "In1.Cu", 0.1)
    b.track("A", [(0, 0), (-2, 0)], "In2.Cu").track("C", [(0.3, -2), (0.3, 2)], "In2.Cu", 0.1)
    path = b.write(tmp_path / "rings.kicad_pcb")
    assert [n for n, *_ in _found(load_board(path))] == [("A", "B"), ("A", "C")]
    text = path.read_text()
    trimmed = text.replace("(drill 0.2)", "(drill 0.2) (remove_unused_layers yes) (keep_end_layers yes)")
    path.write_text(trimmed)
    board = load_board(path)
    assert board.vias[0].rings == (("F.Cu", 0.5), ("In2.Cu", 0.5), ("B.Cu", 0.5))
    assert [n for n, *_ in _found(board)] == [("A", "C")]  # its own track holds the ring there
    path.write_text(trimmed.replace("end_layers yes)", 'end_layers yes) (zone_layer_connections "In1.Cu")'))
    assert load_board(path).vias[0].rings == ()  # copper on every layer
    path.write_text(text.replace("(drill 0.2)", "(drill 0.2) (remove_unused_layers no)"))
    assert load_board(path).vias[0].rings == ()


def test_a_free_pad_on_which_two_nets_meet() -> None:
    b = BoardBuilder().pad("U2", "1", "NC", (0, 0))
    for net, x, y in (("A", -0.2, 5), ("B", 0.2, 8)):
        b.pad("U1", net, net, (x, y)).pad("U3", net, net, (x, -y)).track(net, [(x, y), (x, -y)], width=0.1)
    board = _pad(b.build(), "U2", free=True)
    result = short(board, constraints_from_data({"version": 1}))
    assert isinstance(result, CheckResult)
    assert [(f.subject, f.severity) for f in result.findings] == [("A", "error"), ("B", "error")]


def test_net_ties_where_the_file_has_no_word_for_them() -> None:
    b = BoardBuilder().pad("NT1", "1", "A", (0, 0)).pad("NT1", "2", "B", (0.2, 0)).track("A", [(0, 0), (0, 5)])
    b.pad("U1", "1", "C", (5, 0)).pad("U2", "1", "B", (5.2, 0))
    board = b.build()
    assert [n for n, *_ in _found(board)] == [("A", "B"), ("B", "C")]
    assert [n for n, *_ in _found(board.model_copy(update={"marks_net_ties": False}))] == [("B", "C")]


L_SHAPE = ((0.0, 0.0), (4.0, 0.0), (4.0, 1.0), (1.0, 1.0), (1.0, 4.0), (0.0, 4.0))


def _shape(ring: tuple[tuple[float, float], ...], net: str = "A", part: str | None = "U1", filled: bool = True) -> Zone:
    fill = Fill(layer="F.Cu", xy=tuple(v for p in ring for v in p))
    corners = tuple(Point(x=x, y=y) for x, y in ring)
    fills = (fill,) if filled else None
    return Zone(
        net=net, layers=("F.Cu",), outline=corners, fills=fills, teardrop=part is not None, drawn=True, part=part
    )


def _drawn(b: BoardBuilder, *zones: Zone, **pad: object) -> Board:
    """A board whose U1 has a pad of a drawn shape."""
    board = _pad(b.pad("U1", "1", "A", (0.5, 0.5)).build(), "U1", shape="custom", **pad)
    return board.model_copy(update={"zones": zones})


@pytest.mark.parametrize("filled", [True, False])
@pytest.mark.parametrize(
    ("at", "depth"),
    [((2.0, 2.0), None), ((3.0, 1.15), 0.05), ((0.5, 3.0), 0.4), ((4.25, 0.5), None), ((3.0, 1.2), 0.0)],
)
def test_drawn_pad(at: tuple[float, float], depth: float | None, filled: bool) -> None:
    """A via of 0.4 mm in the notch, on an edge, inside, beside, and edge on edge."""
    board = _drawn(BoardBuilder().via("B", at, size=0.4), _shape(L_SHAPE, filled=filled))
    found, left = shorts(board)
    assert left == 0
    assert [(s.what, round(s.depth, 3)) for s in found] == ([] if depth is None else [(("pad U1.1", "via"), depth)])


def test_drawn_pads_of_two_parts() -> None:
    shift = tuple((x + 0.9, y + 2.0) for x, y in L_SHAPE)
    small = ((0.2, 0.2), (0.4, 0.2), (0.3, 0.4))
    for other, names in ((shift, ("pad U1.1", "pad U2.1")), (small, ("pad U1.1", "pad U2.1"))):
        b = BoardBuilder().pad("U2", "1", "B", other[0])
        board = _pad(_drawn(b, _shape(L_SHAPE), _shape(other, "B", "U2")), "U2", shape="custom", size=(0.0, 0.0))
        assert [s.what for s in shorts(board)[0]] == [names]


def test_drawn_area_without_a_part_and_a_large_pad_inside_it() -> None:
    b = BoardBuilder().pad("U2", "1", "B", (5, 5), size=(1.0, 0.5)).pad("U3", "1", "A", (50, 50))
    board = b.build().model_copy(update={"zones": (_shape(((0, 0), (10, 0), (10, 10), (0, 10)), part=None),)})
    (one,) = shorts(_pad(board, "U2", angle=0.0))[0]
    assert one.what == ("area", "pad U2.1") and one.depth == pytest.approx(0.5)


def test_anchor_of_a_drawn_pad() -> None:
    """Copper of `size` at the pad's position: round, or square where the file says so."""
    b = BoardBuilder().via("B", (0.75, 0.75), size=0.2)
    far = _shape(((3, 3), (4, 3), (4, 4)))
    assert _found(_drawn(b, far, corner_ratio=0.5, size=(0.4, 0.4), angle=0.0)) == []
    b = BoardBuilder().via("B", (0.75, 0.75), size=0.2)
    assert len(_found(_drawn(b, far, corner_ratio=0.0, size=(0.4, 0.4), angle=0.0))) == 1


def test_pads_of_one_pin_may_have_two_net_names() -> None:
    b = BoardBuilder().pad("U1", "1", "NC", (0, 0)).pad("U1", "1", "NC_1", (0.1, 0)).net("X")
    assert _found(b.build()) == []
    b = BoardBuilder().pad("U1", "1", "NC", (0, 0)).pad("U1", "2", "NC_1", (0.1, 0))
    assert len(_found(b.build())) == 1


def test_a_shape_that_nothing_draws_is_counted() -> None:
    assert shorts(_drawn(BoardBuilder().via("B", (0.5, 0.5)), size=(0.0, 0.0))) == ([], 1)


@pytest.mark.parametrize(("turn", "corner"), [(0.0, (0.45, -0.45)), (90.0, (-0.45, -0.45))])
def test_chamfered_corner(turn: float, corner: tuple[float, float], tmp_path: Path) -> None:
    """The top right corner cut by 0.3 mm, turned with the pad."""
    b = BoardBuilder().pad("U1", "1", "A", (0, 0), size=(1.0, 1.0))
    for x, y in ((0.45, -0.45), (-0.45, -0.45), (-0.45, 0.45), (0.45, 0.45)):
        b.via(f"B{x}{y}", (x, y), size=0.1)
    path = b.write(tmp_path / "chamfer.kicad_pcb")
    text, n = re.subn(
        r"smd \w+ \(at ([-0-9.]+ [-0-9.]+)[^()]*\) \(size 1(?:\.0)? 1(?:\.0)?\)",
        rf"smd roundrect (at \1 {turn}) (size 1 1) (roundrect_rratio 0) (chamfer_ratio 0.3) (chamfer top_right)",
        path.read_text(),
    )
    assert n == 1
    path.write_text(text)
    board = load_board(path)
    assert board.pads[0].chamfers == (0.0, pytest.approx(0.3), 0.0, 0.0)
    found = {nets[1] for nets, *_ in _found(board)}
    every = {f"B{x}{y}" for x in (0.45, -0.45) for y in (0.45, -0.45)}
    assert found == every - {f"B{corner[0]}{corner[1]}"}


def test_pads_that_lie_in_each_other_have_a_shape_each() -> None:
    def square(a: float) -> tuple[tuple[float, float], ...]:
        return ((-a, -a), (a, -a), (a, a), (-a, a))

    b = BoardBuilder().pad("U1", "1", "A", (0, 0)).pad("U1", "2", "A", (0, 0)).pad("U1", "3", "A", (0.3, 0))
    board = _pad(b.build(), "U1", shape="custom", size=(0.0, 0.0))
    third = tuple((x + 0.3, y) for x, y in square(0.1))
    for zones in ((square(1.0), square(0.5), third), (third, square(0.5), square(1.0))):
        assert shorts(board.model_copy(update={"zones": tuple(_shape(z) for z in zones)})) == ([], 0)
