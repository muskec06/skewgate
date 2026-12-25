# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""t2.fpga_pins on a board that names balls alone, with the functions of a package file (phase-60/03). Files made up."""

from pathlib import Path

import pytest

from skewgate.board.model import Board
from skewgate.board.package_delay import parse_pin_functions
from skewgate.board.pinout import parse_pinout
from skewgate.checks.registry import CheckResult
from skewgate.checks.t2.fpga_pins import fpga_pins
from skewgate.constraints import load_constraints
from skewgate.constraints.packs import resolve
from tests.fixtures.boards import FIXTURES
from tests.fixtures.expected import FPGA

BOARD = FIXTURES["fpga_pins"]().build()
PINS = {p.pin: p.pin_function or "" for p in BOARD.pads}
CSV = "#Part: made up\n\nIO Bank,Pin Number,Site,Site Type,Min Trace Delay (ps),Max Trace Delay (ps)\n" + "".join(
    f"14,{pin},,{f},{'100,101' if f.startswith('IO_') else ','}\n" for pin, f in PINS.items()
)
TXT = (
    "Device/Package made up\n\nPin   Pin Name              Memory Byte Group  Bank\n"
    + "".join(f"{pin:<6}{f:<22}NA                 14\n" for pin, f in PINS.items())
    + f"\nTotal Number of Pins, {len(PINS)}\n"
)


def _balls_only() -> Board:
    footprints = tuple(
        f.model_copy(update={"pads": tuple(p.model_copy(update={"pin_function": None}) for p in f.pads)})
        for f in BOARD.footprints
    )
    return BOARD.model_copy(update={"footprints": footprints})


def _run(board: Board, tmp_path: Path, entry: str = "", text: str = "") -> CheckResult:
    (tmp_path / "fpga.xdc").write_text((FPGA.parent / "fpga.xdc").read_text())
    (tmp_path / "file").write_text(text)
    path = tmp_path / "c.yaml"
    path.write_text(FPGA.read_text().replace("    xdc: fpga.xdc\n", f"    xdc: fpga.xdc\n{entry}"))
    result = fpga_pins(board, resolve(load_constraints(path), board)[0])
    assert isinstance(result, CheckResult)
    return result


@pytest.mark.parametrize(("key", "text"), [("package_delays", CSV), ("pinout", TXT), ("pinout", CSV)])
def test_the_file_gives_what_the_board_gives(tmp_path: Path, key: str, text: str) -> None:
    assert parse_pin_functions(text) == PINS
    whole = _run(BOARD, tmp_path)
    got = _run(_balls_only(), tmp_path, f"    {key}: file\n", text)
    assert got.findings == whole.findings and len(got.findings) == 4
    assert "the board names no pin functions, read from file (100% of pins)" in (got.note or "")
    assert "read from" not in (_run(BOARD, tmp_path, f"    {key}: file\n", text).note or "")


@pytest.mark.parametrize(
    ("entry", "text", "reason"),
    [
        ("", "", "give the maker's package file"),
        ("    package_delays: file\n", "A1,1,2\nA2,1,2\n", "file cannot be read for them"),
        ("    package_delays: absent\n", "", "absent cannot be read for them"),
        ("    pinout: file\n", "\n".join(TXT.splitlines()[:5]), "file covers 25% of its pins"),
        ("    pinout: file\n", "Pin   Pin Name\nA1    IOB33\n", "file names none"),
    ],
)
def test_without_functions_only_ports_are_compared(tmp_path: Path, entry: str, text: str, reason: str) -> None:
    got = _run(_balls_only(), tmp_path, entry, text)
    assert sorted(f.subject for f in got.findings) == ["dq[0]", "dq[1]"]  # swapped; no word on clocks and banks
    assert "ports compared with nets only" in (got.note or "") and reason in (got.note or "")


def test_lattice_table_joins_both_functions() -> None:
    text = "Pad,Pin/Ball Function,Bank,Dual Function,CABGA381\n1,PL44A,7,PCLKT7_1,C2\n2,PL20A,7,-,C1\n3,GND,-,-,A1\n"
    assert parse_pinout(text).functions("CABGA381") == {"C2": "PL44A/PCLKT7_1", "C1": "PL20A", "A1": "GND"}
