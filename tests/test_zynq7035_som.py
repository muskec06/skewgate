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
        ("U13", "PL_DDR_A0_TAP1"): (("NT2001", "NT2002"), 61.4),
    }


def test_screen_is_triaged(monkeypatch: pytest.MonkeyPatch) -> None:
    """phase-27/01c (D-140): with the board's die_delay, each finding has a verdict; 37 with
    solved outer-layer speeds (phase-29/02, D-151), 3 more from solved impedance (D-192)."""
    if not BOARD.is_file():
        pytest.skip("XC7Z035.kicad_pcb missing; run bash scripts/fetch_boards.sh")
    import yaml

    from skewgate.board import kicad_drc
    from skewgate.pipeline import run_pipeline

    monkeypatch.setattr(kicad_drc, "find_kicad_cli", lambda: None)
    report = run_pipeline(BOARD, 2, BOARD.parent / "constraints.yaml")
    triage = Path(__file__).resolve().parent.parent / "docs" / "triage" / "zynq7035-som.yaml"
    rows = yaml.safe_load(triage.read_text(encoding="utf-8"))["findings"]
    verdicts = {(r["rule"], r["subject"]): r["verdict"] for r in rows}
    found = [(f.rule_id, f.subject) for f in report.findings]
    assert len(found) == 236 and all(k in verdicts for k in found)
    note = next(c.note for c in report.checks if c.rule_id == "t1.skew") or ""
    assert "outer-layer speed: F.Cu, B.Cu 2D solve, mask 0.0127 mm eps_r 3.5" in note
    assert "FPGA package delay included for U1" in note and "PS_DQS0_pair +278.5 to +278.6," in note
