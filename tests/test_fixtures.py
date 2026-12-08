# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Fixture boards: they load, round-trip exactly and have the intended geometry."""

import math
from pathlib import Path

import pytest

from skewgate.board import load_board
from skewgate.board.model import Board
from tests.fixtures.boards import FIXTURES


def _length(board: Board, net: str) -> float:
    return sum(math.dist((s.start.x, s.start.y), (s.end.x, s.end.y)) for s in board.segments if s.net == net)


@pytest.mark.parametrize("name", sorted(FIXTURES))
def test_round_trip(name: str, tmp_path: Path) -> None:
    builder = FIXTURES[name]()
    path = builder.write(tmp_path / f"{name}.kicad_pcb")
    assert load_board(path).model_copy(update={"source": None}) == builder.build()


def test_bus_lengths() -> None:
    matched = FIXTURES["bus_matched"]().build()
    lengths = [_length(matched, f"DQ{i}") for i in range(8)]
    assert max(lengths) - min(lengths) == pytest.approx(0.7)
    skewed = FIXTURES["bus_skewed"]().build()
    assert _length(skewed, "DQ7") - _length(skewed, "DQ0") == pytest.approx(10.7)


def test_open_net_has_unrouted_pad() -> None:
    board = FIXTURES["open_net"]().build()
    ends = {(p.x, p.y) for s in board.segments if s.net == "RST" for p in (s.start, s.end)}
    rst = [p for p in board.pads if p.net == "RST"]
    assert len(rst) == 3
    assert [p.refdes for p in rst if (p.position.x, p.position.y) not in ends] == ["C1"]


def test_tight_parallel_gap() -> None:
    board = FIXTURES["tight_parallel"]().build()
    seg = {s.net: s for s in board.segments}
    gap = (seg["B"].start.y - seg["A"].start.y) - (seg["A"].width + seg["B"].width) / 2
    assert gap == pytest.approx(0.1)


def test_plane_split_gap() -> None:
    board = FIXTURES["plane_split"]().build()
    left, right = (z for z in board.zones if z.layers == ("In1.Cu",))
    assert min(p.x for p in right.outline) - max(p.x for p in left.outline) == pytest.approx(1.0)
