# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Copper drawn as graphics, and copper the reader names instead of taking it as drawn (phase-58/01, D-255)."""

from pathlib import Path

import pytest

from skewgate.board import load_board
from skewgate.board.model import Board
from skewgate.checks.registry import CheckResult
from skewgate.checks.t1.open_net import open_net
from skewgate.constraints import constraints_from_data
from skewgate.report.coverage import not_checked
from tests.fixtures.builder import BoardBuilder

STROKE = "(stroke (width 0.2) (type solid))"


def _board(tmp_path: Path, *items: str) -> Board:
    """U1.1 at 0/0 and U2.1 at 10/0 on net A, joined only by `items`."""
    b = BoardBuilder()
    b.pad("U1", "1", "A", (0.0, 0.0))
    b.pad("U2", "1", "A", (10.0, 0.0))
    text = b.text().rstrip()
    path = tmp_path / "b.kicad_pcb"
    path.write_text(text[: text.rindex(")")] + "\n".join(items) + "\n)\n", encoding="utf-8")
    return load_board(path)


def _open(board: Board) -> list[str]:
    result = open_net(board, constraints_from_data({"version": 1}))
    return [f.subject for f in (result.findings if isinstance(result, CheckResult) else result)]


@pytest.mark.parametrize(
    "item",
    [
        f'(gr_line (start 0 0) (end 10 0) {STROKE} (layer "F.Cu") (net "A"))',
        f'(gr_arc (start 0 0) (mid 5 5) (end 10 0) {STROKE} (layer "F.Cu") (net "A"))',
        f'(gr_rect (start -1 -1) (end 11 1) {STROKE} (fill yes) (layer "F.Cu") (net "A"))',
        f'(gr_rect (start 0 0) (end 10 3) {STROKE} (fill no) (layer "F.Cu") (net "A"))',
        f'(gr_circle (center 5 0) (end 11 0) {STROKE} (fill solid) (layer "F.Cu") (net "A"))',
        f'(gr_poly (pts (xy -1 -1) (xy 11 -1) (xy 11 1) (xy -1 1)) {STROKE} (fill yes) (layer "F.Cu") (net "A"))',
    ],
)
def test_drawn_copper_connects(tmp_path: Path, item: str) -> None:
    assert _open(_board(tmp_path)) == ["A"]
    assert _open(_board(tmp_path, item)) == []
    assert _open(_board(tmp_path, item.replace('(net "A")', ""))) == ["A"]  # no net: no connection
    assert _open(_board(tmp_path, item.replace("F.Cu", "F.SilkS"))) == ["A"]
    assert _open(_board(tmp_path, item.replace("F.Cu", "B.Cu"))) == ["A"]


def test_shapes_become_tracks_and_zones(tmp_path: Path) -> None:
    line = f'(gr_line (start 0 0) (end 10 0) {STROKE} (layers "F.Cu" "F.Mask") (net "A"))'
    empty = f'(gr_rect (start 0 0) (end 4 2) {STROKE} (fill no) (layer "F.Cu") (net "A"))'
    board = _board(tmp_path, line, empty)
    assert len(board.segments) == 5 and not board.zones and {s.width for s in board.segments} == {0.2}
    solid = "(gr_rect (start 0 0) (end 4 2) (stroke (width 0) (type solid)) (fill yes) (layer B.Cu) (net A))"
    (zone,) = _board(tmp_path, solid).zones
    assert zone.net == "A" and zone.layers == ("B.Cu",) and len(zone.outline) == 4


def test_copper_not_taken_as_drawn_is_named(tmp_path: Path) -> None:
    curve = f'(gr_curve (pts (xy 0 0) (xy 3 3) (xy 6 3) (xy 10 0)) {STROKE} (layer "F.Cu") (net "A"))'
    board = _board(tmp_path, curve)
    assert board.unread == {"a curve drawn on copper": ["A"]}
    source = {"document": "test", "revision": "1", "section": "1"}
    group = {"name": "G", "nets": ["A"], "max_skew": "10 ps", "source": source}
    gaps = not_checked(board, constraints_from_data({"version": 1, "groups": [group]}), (1, 2, 3), ())
    assert "board file: a curve drawn on copper on 1 group net(s): A" in gaps
    assert not [g for g in not_checked(board, constraints_from_data({"version": 1}), (1, 2, 3), ()) if "curve" in g]
