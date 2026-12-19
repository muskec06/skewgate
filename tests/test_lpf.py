# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-24/02a: Lattice LPF pin files for t2.fpga_pins (D-125)."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from skewgate.board.lpf import parse_lpf
from skewgate.board.xdc import load_xdc
from skewgate.checks.registry import CheckResult
from skewgate.checks.t2.fpga_pins import fpga_pins
from skewgate.constraints import ConstraintsError, constraints_from_data, load_constraints
from skewgate.constraints.packs import resolve
from tests.fixtures.boards import FIXTURES
from tests.fixtures.builder import BoardBuilder
from tests.fixtures.expected import FPGA

LPF = FPGA.parent / "fpga.lpf"
SRC = {"document": "skewgate fixture targets", "revision": "1", "section": "fpga_pins"}


def test_same_ports_as_the_xdc() -> None:
    read = parse_lpf(LPF.read_text())
    xdc = load_xdc(FPGA.parent / "fpga.xdc")
    assert read.unknown == []
    assert {n: (p.pin, p.iostandard, p.clock) for n, p in read.ports.items()} == {
        n: (p.pin, p.iostandard, p.clock) for n, p in xdc.items()
    }


def test_statements() -> None:
    text = (
        '# c\nLOCATE COMP "a" SITE "B12"; IOBUF PORT "a" IO_TYPE=LVCMOS33 // x\n;\nFOO 1;\nIOBUF GROUP "g" IO_TYPE=X;\n'
    )
    read = parse_lpf(text)
    assert read.ports["a"].pin == "B12" and read.ports["a"].iostandard == "LVCMOS33"
    assert read.ports["a"].lines == [2]
    assert read.unknown == [4, 5]  # unknown statement; group without DEFINE
    quoted = parse_lpf('LOCATE COMP "x#1" SITE "C3";')
    assert quoted.ports["x#1"].pin == "C3"  # '#' inside quotes is not a comment


def _with_lpf(tmp_path: Path, family: str, extra: dict[str, object] | None = None) -> Path:
    path = tmp_path / "c.yaml"
    (tmp_path / "fpga.lpf").write_text(LPF.read_text())
    fpga = {"name": "FPGA", "refdes": "U1", "lpf": "fpga.lpf", "family": family, "source": SRC, **(extra or {})}
    path.write_text(yaml.safe_dump({"version": 1, "includes": [family], "fpga": [fpga]}))
    return path


def test_check_with_lpf_matches_xdc(tmp_path: Path) -> None:
    board = FIXTURES["fpga_pins"]().build()
    by_xdc, _ = resolve(load_constraints(FPGA), board)
    by_lpf, _ = resolve(load_constraints(_with_lpf(tmp_path, "artix7")), board)
    a, b = fpga_pins(board, by_xdc), fpga_pins(board, by_lpf)
    assert isinstance(a, CheckResult) and isinstance(b, CheckResult)
    strip = lambda r: [(f.subject, f.message.replace("XDC", "LPF"), f.measured, f.limit) for f in r.findings]  # noqa: E731
    assert strip(a) == strip(b) and len(b.findings) == 4
    assert all(f.source.startswith("fpga.lpf; ") for f in b.findings)


def test_ecp5_board(tmp_path: Path) -> None:
    b = BoardBuilder()
    for pin, net, function, at in [
        ("C1", "/FPGA-DDR3L/CLK", "PL20A/LDQ17", (0, 0)),
        ("C2", "/FPGA-DDR3L/CLK2", "PL44A/PCLKT7_1/LDQ41", (1, 0)),
        ("V1", "+1V35", "VCCIO7[3]", (2, 0)),
    ]:
        b.pad("U1", pin, net, at, size=(0.4, 0.4), function=function)
    board = b.build()
    constraints, _ = resolve(load_constraints(_with_lpf(tmp_path, "ecp5")), board)
    res = fpga_pins(board, constraints)
    assert isinstance(res, CheckResult)
    got = {f.subject: f.message for f in res.findings}
    assert "clk" in got and "not clock-capable" in got["clk"]  # PL20A has no PCLK function
    assert "clk2" not in got  # PCLKT7_1 is a clock pin and carries the net  # PCLKT7_1 is a clock pin
    assert all("bank" not in m for m in got.values())  # ECP5 banks need the pinout (step 02b)


def test_not_both() -> None:
    fpga = {"name": "F", "refdes": "U1", "xdc": "a.xdc", "lpf": "a.lpf", "family": "x", "source": SRC}
    with pytest.raises(ConstraintsError, match="either xdc or lpf"):
        constraints_from_data({"version": 1, "fpga": [fpga]})
