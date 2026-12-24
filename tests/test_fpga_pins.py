# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""XDC reader and the t2.fpga_pins check."""

from pathlib import Path

import pytest

from skewgate.board import load_board
from skewgate.board.model import Board
from skewgate.board.xdc import XdcError, parse_xdc
from skewgate.checks.registry import CheckResult, SkipCheck
from skewgate.checks.t2.fpga_pins import fpga_pins, net_volts, norm
from skewgate.constraints import Constraints, load_constraints
from skewgate.constraints.packs import resolve
from skewgate.report.model import Finding
from tests.fixtures.boards import FIXTURES
from tests.fixtures.expected import FPGA

XDC = """# comment
set_property PACKAGE_PIN A1 [get_ports {dq[0]}]
set_property IOSTANDARD SSTL15 [get_ports {dq[0] dq[1]}] ; # trailing comment
set_property -dict { PACKAGE_PIN B2  IOSTANDARD LVCMOS33 } [get_ports clk_in]
create_clock -period 10.000 -name sys \\
   [get_ports clk_in]
set_property PACKAGE_PIN "C3" [get_ports "led"]
set_false_path -from [get_ports led]
"""


def test_parse_xdc() -> None:
    ports = parse_xdc(XDC)
    assert [(p.name, p.pin, p.iostandard, p.clock) for p in ports.values()] == [
        ("dq[0]", "A1", "SSTL15", False),
        ("dq[1]", None, "SSTL15", False),
        ("clk_in", "B2", "LVCMOS33", True),
        ("led", "C3", None, False),
    ]
    assert ports["clk_in"].lines == [4, 5]


def test_parse_xdc_error() -> None:
    with pytest.raises(XdcError, match="line 1"):
        parse_xdc("set_property PACKAGE_PIN A1 [get_cells x]")


def test_names_and_volts() -> None:
    assert norm("ddr_dq[3]") == norm("/top/DDR_DQ3") == "ddrdq3"
    assert [net_volts(n, {}) for n in ("+1V8", "VCCO_3V3", "VCC_1.35V", "VCCO_14")] == [1.8, 3.3, 1.35, None]
    assert net_volts("VCCO_14", {"VCCO_14": 2.5}) == 2.5


def test_pin_function_round_trip(tmp_path: Path) -> None:
    path = FIXTURES["fpga_pins"]().write(tmp_path / "f.kicad_pcb")
    pads = {p.pin: p.pin_function for p in load_board(path).pads}
    assert pads["C2"] == "IO_L12P_T1_MRCC_15"


def _run(board: Board) -> dict[str, Finding]:
    res = fpga_pins(board, resolve(load_constraints(FPGA), board)[0])
    return {f.subject: f for f in res.findings}


def test_check() -> None:
    board = FIXTURES["fpga_pins"]().build()
    constraints, _ = resolve(load_constraints(FPGA), board)
    res = fpga_pins(board, constraints)
    assert isinstance(res, CheckResult)
    got = {f.subject: f for f in res.findings}
    assert sorted(got) == ["clk", "dq[0]", "dq[1]", "led"]
    assert "net for dq[0] is on pin A2" in got["dq[0]"].message
    assert (got["led"].measured, got["led"].limit, got["led"].unit) == (1.8, 3.3, "V")
    assert "not clock-capable" in got["clk"].message
    assert "fpga.xdc" in got["led"].source and "UG471" in got["led"].source


def test_unported_io_pin() -> None:
    board = FIXTURES["fpga_pins"]().pad("U1", "D1", "SPARE", (3, 0), function="IO_L4P_T0_15").build()
    constraints, _ = resolve(load_constraints(FPGA), board)
    res = fpga_pins(board, constraints)
    assert isinstance(res, CheckResult)
    assert any(f.subject == "SPARE" and "no port" in f.message for f in res.findings)


@pytest.mark.parametrize("net", ["unconnected-(U1-IO_L4P_T0_15-PadD1)", "Net-(U1-PadD1)"])
def test_open_pin(net: str) -> None:
    """phase-48/02b (D-222): a net KiCad made for an open pin has no port; with a second pad it is a signal."""
    b = FIXTURES["fpga_pins"]().pad("U1", "D1", net, (3, 0), function="IO_L4P_T0_15")
    assert net not in _run(b.build())
    assert "has no port" in _run(b.pad("R9", "1", net, (3, 9)).build())[net].message


def test_skips() -> None:
    board = FIXTURES["fpga_pins"]().build()
    with pytest.raises(SkipCheck):
        fpga_pins(board, Constraints())
    with pytest.raises(SkipCheck, match="unknown family"):
        fpga_pins(board, load_constraints(FPGA))  # pack not merged
