# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-24/02b: ECP5 bank per ball from a device pinout CSV for t2.fpga_pins (D-126)."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from skewgate.board.model import Board
from skewgate.board.pinout import PinoutError, parse_pinout
from skewgate.checks.registry import CheckResult
from skewgate.checks.t2.fpga_pins import fpga_pins
from skewgate.constraints import load_constraints
from skewgate.constraints.packs import resolve
from tests.fixtures.builder import BoardBuilder
from tests.fixtures.expected import FPGA

PINOUT = FPGA.parent / "ecp5_pinout.csv"
SRC = {"document": "skewgate fixture targets", "revision": "1", "section": "fpga_pins"}
LPF = """LOCATE COMP "a" SITE "C1"; IOBUF PORT "a" IO_TYPE=SSTL135_I;
LOCATE COMP "b" SITE "D1"; IOBUF PORT "b" IO_TYPE=LVCMOS33;
LOCATE COMP "clk" SITE "C2"; IOBUF PORT "clk" IO_TYPE=LVCMOS18;
"""


def test_parse() -> None:
    table = parse_pinout(PINOUT.read_text())
    assert table.packages == ["CABGA256", "CABGA381"] and table.function_col == "Pin/Ball Function"
    banks = table.banks("CABGA381")
    assert banks["C1"] == "7" and banks["D1"] == "2" and banks["V1"] == "7" and "G1" not in banks  # '-' bank
    assert table.best_package({"C1", "C2", "D1", "E1"}) == ("CABGA381", 1.0)
    with pytest.raises(PinoutError):
        parse_pinout("a,b\n1,2\n")


def _board() -> Board:
    b = BoardBuilder()
    for pin, net, function, at in [
        ("C1", "A", "PL20A/LDQ17", (0, 0)),
        ("C2", "CLK", "PL44A/PCLKT7_1/LDQ41", (1, 0)),
        ("D1", "B", "PR44A/PCLKT2_1/RDQ41", (2, 0)),
        ("E1", "SPARE", "PT9A", (3, 0)),
        ("V1", "+1V35", "VCCIO7[3]", (0, 1)),
        ("V2", "+1V8", "VCCIO2[3]", (1, 1)),
    ]:
        b.pad("U1", pin, net, at, size=(0.4, 0.4), function=function)
    return b.build()


def _run(tmp_path: Path, **fpga: object) -> CheckResult:
    (tmp_path / "pins.lpf").write_text(LPF)
    (tmp_path / "pinout.csv").write_text(PINOUT.read_text())
    entry = {"name": "FPGA", "refdes": "U1", "lpf": "pins.lpf", "family": "ecp5", "source": SRC, **fpga}
    path = tmp_path / "c.yaml"
    path.write_text(yaml.safe_dump({"version": 1, "includes": ["ecp5"], "fpga": [entry]}))
    board = _board()
    constraints, _ = resolve(load_constraints(path), board)
    res = fpga_pins(board, constraints)
    assert isinstance(res, CheckResult)
    return res


def test_banks_checked(tmp_path: Path) -> None:
    res = _run(tmp_path, pinout="pinout.csv")
    got = {f.subject: f for f in res.findings}
    # a: SSTL135_I in bank 7 on +1V35: fine; b: LVCMOS33 in bank 2 on +1V8: wrong VCCIO
    assert "a" not in got
    assert (got["b"].measured, got["b"].limit, got["b"].unit) == (1.8, 3.3, "V") and "bank 2" in got["b"].message
    # clk: LVCMOS18 in bank 7 (1.35 V) is also a VCCIO error; the pin is clock-capable
    assert "bank 7" in got["clk"].message and "clock" not in got["clk"].message
    assert "SPARE" in got and "no port in the LPF" in got["SPARE"].message
    assert "banks from pinout.csv column CABGA381 (100% of pins)" in (res.note or "")


def test_without_pinout(tmp_path: Path) -> None:
    res = _run(tmp_path)
    assert not any("VCCO" in f.message for f in res.findings)
    assert "bank VCCIO not checked (pin functions carry no bank; set fpga pinout)" in (res.note or "")


def test_wrong_package(tmp_path: Path) -> None:
    res = _run(tmp_path, pinout="pinout.csv", pinout_package="CABGA256")
    assert "covers" in (res.note or "") and not any("VCCO" in f.message for f in res.findings)
    res = _run(tmp_path, pinout="pinout.csv", pinout_package="X")
    assert "no column X" in (res.note or "")
