# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-27/01a (D-138): the public fly-by board zynq7035-som loads; its fly-by nets are split by net ties."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

import pytest

from skewgate.board import load_board
from skewgate.board.length import net_lengths

BOARD = Path(__file__).resolve().parent.parent / "boards" / "zynq7035-som" / "XC7Z035.kicad_pcb"


def test_loads_with_four_drams_and_net_ties() -> None:
    if not BOARD.is_file():
        pytest.skip("XC7Z035.kicad_pcb missing; run bash scripts/fetch_boards.sh")
    board = load_board(BOARD)
    refs: dict[str, set[str]] = defaultdict(set)
    for p in board.pads:
        if p.net:
            refs[p.net].add(p.refdes)
    assert len({p.refdes for p in board.pads if p.refdes.startswith("NT")}) == 108
    # point-to-point lanes: PS lanes 0-1 to U9, 2-3 to U10; PL lanes 0-1 to U12, 2-3 to U13
    assert refs["PS_DDR_DQ0"] == {"U1", "U9"} and refs["PS_DDR_DQ16"] == {"U1", "U10"}
    assert refs["PL_DDR_DQ0"] == {"U1", "U12"} and refs["PL_DDR_DQ24"] == {"U1", "U13"}
    # fly-by trunk split by ties: U1 -> NT1001 -> U10 (tap 0), NT1002 -> U9 (tap 1), RN12 (end)
    assert refs["PS_DDR_A0_S0"] == {"U1", "NT1001"} and refs["PS_DDR_A0_TAP0"] == {"NT1001", "U10"}
    assert refs["PS_DDR_A0_TAP1"] == {"NT1002", "U9"} and refs["PS_DDR_A0_TERM"] == {"NT1002", "RN12"}


def test_flyby_measured_through_net_ties() -> None:
    """phase-27/01b (D-139): address and CK from U1 through the ties to each DRAM of both buses."""
    if not BOARD.is_file():
        pytest.skip("XC7Z035.kicad_pcb missing; run bash scripts/fetch_boards.sh")
    board = load_board(BOARD)
    got = {}
    for ends in (("U1", "U10"), ("U1", "U9"), ("U1", "U12"), ("U1", "U13")):
        nets = [f"{bus}_DDR_{n}" for bus in ("PS", "PL") for n in ("A0_S0", "A0_TAP0", "A0_TAP1", "A0_TERM")]
        for r in net_lengths(board, nets, ends):
            got[(ends[1], r.net)] = (r.ties, round(r.length_mm, 1))
    assert got == {
        ("U10", "PS_DDR_A0_TAP0"): (("NT1001",), 41.6),
        ("U9", "PS_DDR_A0_TAP1"): (("NT1001", "NT1002"), 56.9),
        ("U12", "PL_DDR_A0_TAP0"): (("NT2001",), 46.0),
        ("U13", "PL_DDR_A0_TAP1"): (("NT2001", "NT2002"), 61.3),
    }
