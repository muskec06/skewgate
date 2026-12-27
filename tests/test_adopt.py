# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-72/03 (D-303): poured copper whose net a converter has lost."""

from __future__ import annotations

from pathlib import Path

import pytest

from skewgate.board.adopt import with_nets
from skewgate.board.model import Board, Fill, Point, Zone
from skewgate.pipeline import run_board
from tests.fixtures.builder import BoardBuilder

SQUARE = ((-2.0, -2.0), (12.0, -2.0), (12.0, 12.0), (-2.0, 12.0))
SMALL = ((8.0, 8.0), (9.0, 8.0), (9.0, 9.0), (8.0, 9.0))


def _board(
    fill: tuple[tuple[float, float], ...], net: str | None = None, layer: str = "In1.Cu", other: bool = False
) -> Board:
    """Four pads of GND in the corners, each with a via, and an area on one layer that joins them."""
    b = BoardBuilder()
    for i, at in enumerate(((0, 0), (10, 0), (10, 10), (0, 10))):
        b.pad(f"C{i}", "1", "GND", at).via("GND", at)
    if other:
        b.via("VCC", (5, 5))
    xy = tuple(v for p in fill for v in p)
    zone = Zone(
        net=net, layers=(layer,), outline=tuple(Point(x=x, y=y) for x, y in SQUARE), fills=(Fill(layer=layer, xy=xy),)
    )
    return b.build().model_copy(update={"zones": (zone,)})


def _open(board: Board, tmp_path: Path) -> tuple[int, tuple[str, ...]]:
    path = tmp_path / "c.yaml"
    path.write_text("version: 1\n")
    report = run_board(board, "b", 1, path)
    return sum(f.rule_id == "t1.open_net" for f in report.findings), report.not_checked


def test_the_vias_name_the_area(tmp_path: Path) -> None:
    lost = _board(SQUARE)
    assert _open(lost, tmp_path)[0] == 1
    board = with_nets(lost)
    assert [z.net for z in board.zones] == ["GND"] and board.adopted == ("In1.Cu: GND, 4 vias",)
    count, said = _open(board, tmp_path)
    assert count == 0 and any("In1.Cu: GND, 4 vias" in x for x in said)


def test_two_nets_name_nothing() -> None:
    board = with_nets(_board(SQUARE, other=True))
    assert [z.net for z in board.zones] == [None] and not board.adopted and not board.unknown_planes


def test_a_named_area_stays() -> None:
    board = _board(SQUARE, "GND")
    assert with_nets(board) is board


@pytest.mark.parametrize(("layer", "unknown"), [("In1.Cu", ("In1.Cu",)), ("F.Cu", ())])
def test_an_area_poured_again_is_not_known(tmp_path: Path, layer: str, unknown: tuple[str, ...]) -> None:
    """The outline covers the board, the fill keeps clear of every via: the plane of the board is not in the file."""
    board = with_nets(_board(SMALL, layer=layer))
    assert board.unknown_planes == unknown and not board.adopted
    count, said = _open(board, tmp_path)
    assert count == (0 if unknown else 1)
    assert any("planes whose net the file does not give: In1.Cu" in x for x in said) == bool(unknown)


def test_areas_off_the_copper_are_left_alone() -> None:
    board = _board(SQUARE, layer="F.Mask")
    assert with_nets(board) is board
