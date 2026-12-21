# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-27/01c (D-140): KiCad 10 pad die_delay is read and used as package delay by t1.skew."""

from __future__ import annotations

from pathlib import Path

from skewgate.board import load_board
from skewgate.checks.registry import CheckResult
from skewgate.checks.t1.skew import skew
from skewgate.constraints import constraints_from_data
from tests.fixtures.builder import BoardBuilder


def test_die_delay_read_and_added(tmp_path: Path) -> None:
    b = BoardBuilder()
    for net, y in (("D0", 0.0), ("D1", 1.0)):
        b.pad("U1", net, net, (0, y)).track(net, [(0, y), (10, y)]).pad("U2", net, net, (10, y))
    path = b.write(tmp_path / "die.kicad_pcb")
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace('(pad "D1" smd rect ', '(pad "D1" smd rect (die_delay 20) ', 1), encoding="utf-8")
    board = load_board(path)
    pads = {p.pin: p.die_delay for p in board.pads if p.refdes == "U1"}
    assert pads == {"D0": None, "D1": 20.0}
    src = {"document": "test doc", "revision": "A", "section": "1"}
    c = constraints_from_data({"groups": [{"name": "D", "nets": ["D*"], "max_skew": "10 ps", "source": src}]})
    result = skew(board, c)
    assert isinstance(result, CheckResult)
    (f,) = result.findings
    assert f.subject == "D0" and "lengthen by 20.0 ps" in f.message  # D1 is 20 ps later at the die
    assert "FPGA package delay included for U1" in (result.note or "")
