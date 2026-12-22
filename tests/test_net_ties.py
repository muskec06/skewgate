# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-27/01b (D-139): a net split by net-tie footprints is measured end to end."""

from __future__ import annotations

from pathlib import Path

import pytest

from skewgate.board import load_board
from skewgate.board.length import net_lengths
from skewgate.board.model import Board
from tests.fixtures.builder import BoardBuilder


def _chain() -> BoardBuilder:
    """U1 -A_S0- NT1 -A_S1- NT2 -A_TERM- RN1; A_TAP0 from NT1 to U2, U3 on NT2's pad (no copper)."""
    b = BoardBuilder()
    b.pad("U1", "1", "A_S0", (0, 0)).track("A_S0", [(0, 0), (10, 0)])
    for pin, net in (("1", "A_S0"), ("2", "A_TAP0"), ("3", "A_S1")):
        b.pad("NT1", pin, net, (10, 0))
    b.tie("NT1", ("1", "2", "3"))
    b.track("A_TAP0", [(10, 0), (10, 5)]).pad("U2", "1", "A_TAP0", (10, 5))
    b.track("A_S1", [(10, 0), (20, 0)])
    for pin, net in (("1", "A_S1"), ("2", "A_TAP1"), ("3", "A_TERM")):
        b.pad("NT2", pin, net, (20, 0))
    b.tie("NT2", ("1", "2", "3"))
    b.pad("U3", "1", "A_TAP1", (20, 0))  # tie at the DRAM ball, as on zynq7035-som
    b.track("A_TERM", [(20, 0), (30, 0)]).pad("RN1", "1", "A_TERM", (30, 0))
    return b


def _check(board: Board) -> None:
    assert board.tie_chains()["A_TAP1"] == ("A_S0", "A_S1", "A_TAP0", "A_TAP1", "A_TERM")
    (u2,) = net_lengths(board, ["A_S0", "A_TAP0", "A_TERM"], ("U1", "U2"))
    assert (u2.net, u2.path, u2.ties) == ("A_TAP0", "U1.1-U2.1", ("NT1",))
    assert u2.length_mm == pytest.approx(15.0)
    (u3,) = net_lengths(board, ["A_S0", "A_S1", "A_TAP1"], ("U1", "U3"))
    assert (u3.net, u3.path, u3.ties) == ("A_TAP1", "U1.1-U3.1", ("NT1", "NT2"))
    assert u3.length_mm == pytest.approx(20.0) and u3.delay_ps is not None


def test_chain_in_the_model() -> None:
    _check(_chain().build())


def test_chain_read_from_kicad(tmp_path: Path) -> None:
    board = load_board(_chain().write(tmp_path / "ties.kicad_pcb"))
    assert next(fp for fp in board.footprints if fp.refdes == "NT2").net_tie_groups == (("1", "2", "3"),)
    _check(board)


def test_without_ties_nothing_changes() -> None:
    b = BoardBuilder().pad("U1", "1", "N", (0, 0)).track("N", [(0, 0), (5, 0)]).pad("U2", "1", "N", (5, 0))
    board = b.build()
    assert board.tie_chains() == {}
    (r,) = net_lengths(board, ["N"], ("U1", "U2"))
    assert r.ties == () and r.length_mm == pytest.approx(5.0)


def test_finding_names_the_ties() -> None:
    from skewgate.checks.t1.skew import delay_range
    from skewgate.constraints import constraints_from_data

    src = {"document": "test doc", "revision": "A", "section": "1"}
    group = {"name": "A_D1", "nets": ["A_*"], "max_delay": "1 ps", "source": src}
    c = constraints_from_data({"endpoints": {"*": ["U1", "U3"]}, "groups": [group]})
    (f,) = delay_range(_chain().build(), c).findings
    assert f.subject == "A_TAP1" and "measured U1.1-U3.1 through net ties NT1, NT2" in f.message
