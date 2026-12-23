# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-36/01 (D-177): a signal that goes on behind a series resistor or a net tie is one victim."""

from __future__ import annotations

import pytest

from skewgate.board.graph import net_items
from skewgate.board.length import signal_times
from skewgate.board.model import Board
from skewgate.checks.t2.crosstalk import Coupling, crosstalk_pairs
from skewgate.constraints import load_constraints
from skewgate.sim.outer_speed import SolvedDelays
from tests.fixtures.builder import BoardBuilder
from tests.fixtures.expected import XTALK

W = 0.1
GAP = 0.3


def _line(b: BoardBuilder, nets: tuple[str, ...], y: float, cut: float = 5.0, step: float = 0.0) -> None:
    """A 10 mm line at `y`; with two nets it is cut at `cut` by a net tie (step 0) or 22 ohm (pads `step` apart)."""
    ends = [0.0, 10.0] if len(nets) == 1 else [0.0, cut, cut + step, 10.0]
    for k, net in enumerate(nets):
        b.track(net, [(ends[2 * k], y), (ends[2 * k + 1], y)], width=W)
    b.pad(f"U{y:g}", "1", nets[0], (0, y), size=(0.05, 0.05)).pad(f"J{y:g}", "1", nets[-1], (10, y), size=(0.05, 0.05))
    if len(nets) == 2:
        ref = f"R{len(b.footprints)}" if step else f"NT{len(b.footprints)}"
        for k, net in enumerate(nets):
            b.pad(ref, str(k + 1), net, (ends[1 + k], y), size=(0.05, 0.05))
        if step:
            b.value(ref, "22R")
        else:
            b.tie(ref, ("1", "2"))


def _board(victim: tuple[str, ...], aggressor: tuple[str, ...], step: float = 0.0) -> Board:
    b = BoardBuilder()
    _line(b, victim, 0.0, step=step)
    _line(b, aggressor, GAP, step=step)
    return b.build()


def _pairs(board: Board) -> dict[tuple[str, str], Coupling]:
    return {(c.victim, c.aggressor): c for c in crosstalk_pairs(board, load_constraints(XTALK))}


WHOLE = _pairs(_board(("B",), ("A",)))["B", "A"].estimate_pct


@pytest.mark.parametrize(
    ("victim", "aggressor"), [(("B", "B_T"), ("A",)), (("B",), ("A", "A_T")), (("B", "B_T"), ("A", "A_T"))]
)
def test_a_net_tie_changes_nothing(victim: tuple[str, ...], aggressor: tuple[str, ...]) -> None:
    pairs = _pairs(_board(victim, aggressor))
    assert {k for k in pairs if k[0] == "B"} == {("B", "A")}  # one victim, one aggressor
    c = pairs["B", "A"]
    assert c.length == pytest.approx(10.0) and c.estimate_pct == pytest.approx(WHOLE)
    assert all(p.arrival is not None for p in c.pieces)


def test_a_series_resistor_leaves_only_its_own_length_out() -> None:
    c = _pairs(_board(("B", "B_T"), ("A", "A_T"), step=1.0))["B", "A"]
    assert c.length == pytest.approx(9.0) and 0.85 * WHOLE < c.estimate_pct <= WHOLE


def test_the_two_nets_of_a_signal_are_no_pair() -> None:
    """The victim's own second half and the other half of its differential pair are left out."""
    b = BoardBuilder()
    _line(b, ("B_P", "B_T_P"), 0.0)
    _line(b, ("B_N", "B_T_N"), GAP)
    assert _pairs(b.build()) == {}


def test_times_run_through_the_joining_part() -> None:
    whole, cut = _board(("B",), ("A",)), _board(("B", "B_T"), ("A",), step=1.0)

    def times(board: Board, chain: tuple[str, ...]) -> list[tuple[tuple[float, float], ...]]:
        return list(signal_times(board, chain, SolvedDelays(board, None), net_items(board)).values())

    ((from_u, from_j),) = times(whole, ("B",))
    first, second = times(cut, ("B", "B_T"))
    assert first[1][0] == 0 and second[0][1] == 0  # J, then U: each sees its own end at once
    assert second[1][1] == pytest.approx(from_u[1], rel=0.01) and first[0][0] == pytest.approx(from_j[0], rel=0.01)
    assert times(cut, ("B",)) != times(cut, ("B", "B_T"))
