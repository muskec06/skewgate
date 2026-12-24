# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-49/03d (D-227): what follows from a board is worked out once, for that board alone."""

from __future__ import annotations

import gc

from skewgate.board.delay import StackupDelays
from skewgate.board.graph import net_items
from skewgate.board.length import build_length_graph, net_lengths
from skewgate.board.model import Board
from skewgate.board.once import _KEPT, once  # pyright: ignore[reportPrivateUsage]
from tests.fixtures.builder import BoardBuilder


def _board() -> Board:
    b = BoardBuilder().pad("U1", "1", "A", (0, 0)).pad("U2", "1", "A", (10, 0))
    return b.track("A", [(0, 0), (10, 0)]).build()


def test_worked_out_once_per_object() -> None:
    board, made = _board(), list[int]()
    for _ in range(3):
        once(board, "x", lambda: made.append(1))
    assert made == [1] and board.pads is board.pads and net_items(board) is net_items(board)
    other = _board()
    assert other == board and net_items(other) is not net_items(board)  # equal, not the same


def test_a_changed_copy_starts_anew() -> None:
    board = _board()
    assert len(board.pads) == 2 and net_lengths(board, ["A"])[0].length_mm == 10
    s = board.segments[0]
    longer = board.model_copy(update={"footprints": (), "segments": (s, s.model_copy(update={"layer": "B.Cu"}))})
    assert longer.pads == () and net_lengths(longer, ["A"])[0].length_mm == 20
    assert net_lengths(board, ["A"])[0].length_mm == 10


def test_graphs_belong_to_board_items_and_speeds() -> None:
    board = _board()
    delays = StackupDelays(board)
    g = build_length_graph(board, "A", delays)
    assert build_length_graph(board, "A", delays, net_items(board)["A"]) is g
    assert build_length_graph(board, "A", StackupDelays(board)) is not g
    assert build_length_graph(board, "A", delays, net_items(board)["A"][:1]).items != g.items


def test_nothing_is_kept_after_the_board() -> None:
    board = _board()
    build_length_graph(board, "A")
    at = id(board)
    assert at in _KEPT
    del board
    gc.collect()
    assert at not in _KEPT or _KEPT[at][0]() is not None
