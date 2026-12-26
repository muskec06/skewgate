# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Vias and pads with their own copper per layer (phase-67/01, D-283). kicad-cli 10 writes these files back
unchanged; what a layer that is not named gets was read off its plots."""

from pathlib import Path

import pytest

from skewgate.board import load_board
from skewgate.board.foreign import items_by_layer
from skewgate.board.graph import build_graph, net_items
from skewgate.board.model import Board, PadShape
from skewgate.board.shorts import shorts
from skewgate.checks.t2.slots import signal_holes
from tests.fixtures.builder import BoardBuilder

HEAD = '(size {0}) (drill 0.3) (layers "F.Cu" "B.Cu")'
PAD = '(pad "1" thru_hole {} (at 0 0{}) (size {}) (drill 0.6) (layers "*.Cu" "*.Mask") (net 1 "A") {})'


def _load(tmp_path: Path, *extra: str, probes: tuple[tuple[float, float, str], ...] = ()) -> Board:
    b = BoardBuilder().net("A", "B").track("A", [(50, 0), (51, 0)])
    for x, y, layer in probes:
        b.track(f"P{x},{y},{layer}", [(x, y), (x + 0.001, y)], layer=layer, width=0.002)
    path = b.write(tmp_path / "stack.kicad_pcb")
    text = path.read_text().rstrip()
    path.write_text(text[:-1] + "\n".join(extra) + "\n)\n")
    return load_board(path)


def _via(stack: str) -> str:
    return f"(via (at 10 5) {HEAD.format(0.8)} (padstack {stack}) (net 1))"


def _part(pad: str, turn: str = "") -> str:
    name = '(property "Reference" "J1" (at 0 0 0) (layer "F.SilkS"))'
    return f'(footprint "x:Y" (layer "F.Cu") (at 20 5{turn}) {name} {pad})'


@pytest.mark.parametrize(
    ("stack", "sizes"),
    [
        ('(mode front_inner_back) (layer "Inner" (size 0.5)) (layer "B.Cu" (size 0.6))', (0.8, 0.5, 0.5, 0.6)),
        ('(mode front_inner_back) (layer "Inner" (size 0.5))', (0.8, 0.5, 0.5, 0.5)),  # the back as inside
        ('(mode custom) (layer "In1.Cu" (size 0.45))', (0.8, 0.45, 0.8, 0.8)),  # the others as the front
        ('(mode custom) (layer "In2.Cu" (size 0.8))', (0.8, 0.8, 0.8, 0.8)),
    ],
)
def test_via(tmp_path: Path, stack: str, sizes: tuple[float, ...]) -> None:
    board = _load(tmp_path, _via(stack))
    (via,) = board.vias
    assert tuple(via.diameter(la) for la in board.copper_layers) == sizes
    assert (via.rings == ()) is (len(set(sizes)) == 1) and board.unread == {}


def test_blind_via(tmp_path: Path) -> None:
    text = _via('(mode front_inner_back) (layer "Inner" (size 0.5)) (layer "B.Cu" (size 0.6))')
    text = text.replace("(via ", "(via blind ").replace('(layers "F.Cu" "B.Cu")', '(layers "In1.Cu" "B.Cu")')
    assert _load(tmp_path, text).vias[0].rings == (("In1.Cu", 0.5), ("In2.Cu", 0.5), ("B.Cu", 0.6))


def test_via_without_its_unused_layers(tmp_path: Path) -> None:
    text = _via('(mode front_inner_back) (layer "Inner" (size 0.5)) (layer "B.Cu" (size 0.6))')
    text = text.replace(
        "(padstack", "(remove_unused_layers yes) (keep_end_layers yes) (zone_layer_connections) (padstack"
    )
    track = '(segment (start 10.2 5) (end 13 7) (width 0.1) (layer "In1.Cu") (net 1))'
    assert _load(tmp_path, text, track).vias[0].rings == (("F.Cu", 0.8), ("In1.Cu", 0.5), ("B.Cu", 0.6))
    beside = track.replace("10.2", "10.35")  # on the front ring's size, not on the one inside
    assert _load(tmp_path, text, beside).vias[0].rings == (("F.Cu", 0.8), ("B.Cu", 0.6))


def _hits(board: Board) -> set[str]:
    return {next(n for n in s.nets if n != "A") for s in shorts(board)[0] if "A" in s.nets}


def test_pad_with_three_shapes(tmp_path: Path) -> None:
    """Rectangle in front, circle inside, an oval off the hole at the back; the footprint turned by 90 degrees."""
    inner = '(layer "Inner" (shape circle) (size 0.9 0.9))'
    back = '(layer "B.Cu" (shape oval) (size 0.6 2.4) (offset 0.5 0))'
    pad = PAD.format("rect", " 90", "2 1", f"(padstack (mode front_inner_back) {inner} {back})")
    spots = ((20.0, 4.1), (20.45, 4.1), (20.3, 5.0), (20.6, 5.0), (21.0, 4.5), (20.9, 4.5), (20.9, 5.5))
    probes = tuple((x, y, la) for x, y in spots for la in ("F.Cu", "In1.Cu", "B.Cu"))
    board = _load(tmp_path, _part(pad, " 90"), probes=probes)
    (got,) = board.pads
    assert got.rings == (("In1.Cu", 0.9), ("In2.Cu", 0.9)) and [la for la, _ in got.stack] == ["B.Cu"]
    assert got.on("B.Cu").middle == pytest.approx((20.0, 4.5)) and got.on("F.Cu").middle == (20.0, 5.0)
    assert got.on("In2.Cu").size == (0.9, 0.9) and board.unread == {}
    assert _hits(board) == {
        "P20.0,4.1,F.Cu",
        "P20.45,4.1,F.Cu",
        "P20.3,5.0,F.Cu",
        "P20.3,5.0,In1.Cu",
        "P21.0,4.5,B.Cu",
        "P20.9,4.5,B.Cu",
    }


def test_drawn_shape_on_one_layer_alone(tmp_path: Path) -> None:
    poly = "(primitives (gr_poly (pts (xy 0 0) (xy 2 0) (xy 2 1)) (width 0) (fill yes)))"
    back = f'(layer "B.Cu" (shape custom) (size 0.4 0.4) (options (anchor rect)) {poly})'
    pad = PAD.format("circle", "", "1 1", f"(padstack (mode custom) {back})")
    probes = (*((21.8, 5.5, la) for la in ("F.Cu", "In1.Cu", "B.Cu")), (20.4, 5.0, "In1.Cu"), (20.45, 5.4, "B.Cu"))
    board = _load(tmp_path, _part(pad), probes=probes)
    assert [z.layers for z in board.zones] == [("B.Cu",)] and shorts(board)[1] == 0
    assert _hits(board) == {"P21.8,5.5,B.Cu", "P20.4,5.0,In1.Cu"}
    assert list(board.unread) == ["a pad of a drawn shape (measured from its anchor)"]


def _stacked(shape: PadShape, layer: str = "In1.Cu") -> tuple[tuple[str, PadShape], ...]:
    return ((layer, shape),)


def test_joins_and_holes_follow_the_layer() -> None:
    """A track that ends 0.6 mm beside the hole joins the long pad of its layer, not the round one of the others."""
    long = PadShape(shape="rect", size=(2.0, 0.5), angle=0.0)

    def board(layer: str, stack: tuple[tuple[str, PadShape], ...]) -> Board:
        b = BoardBuilder().pad("J1", "1", "A", (0, 0), size=(0.8, 0.8), drill=0.4)
        made = b.track("A", [(0.7, 0), (5, 0)], layer=layer, width=0.1).build()
        part = made.footprints[0]
        pads = (part.pads[0].model_copy(update={"stack": stack}),)
        return made.model_copy(update={"footprints": (part.model_copy(update={"pads": pads}),)})

    def islands(b: Board) -> int:
        return len(build_graph("A", net_items(b)["A"]).islands)

    assert [islands(board(la, _stacked(long))) for la in ("F.Cu", "In1.Cu", "B.Cu")] == [2, 1, 2]
    assert islands(board("In1.Cu", ())) == 2
    far = long.model_copy(update={"offset": (1.0, 0.0)})
    b = board("In1.Cu", _stacked(far))
    holes = {la: (h.at, h.radius) for h in signal_holes(b, {"A"}) for la in h.layers}
    assert holes["In1.Cu"] == ((1.0, 0.0), 0.25) and holes["B.Cu"] == ((0.0, 0.0), 0.4)
    assert len(items_by_layer(b, tracks=False)["In1.Cu"].points) == 2
    assert len(items_by_layer(b, tracks=False)["In2.Cu"].points) == 1
