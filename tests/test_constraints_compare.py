# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-22/02: `constraints init --compare` lists how a constraints file differs from the skeleton (D-117)."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from skewgate.cli import app
from skewgate.constraints.compare import compare
from skewgate.constraints.model import constraints_from_data

ROOT = Path(__file__).resolve().parent.parent
BOARDS = {
    "artix-dc-scm": "artix-dc-scm.kicad_pcb",
    "data-center-dram-tester": "data-center-rdimm-ddr4-tester.kicad_pcb",
    "butterstick": "ButterStick.kicad_pcb",
    "hdi-fixture": "hdi-fixture.kicad_pcb",
}
# group lines expected per board: the committed files are hand-checked, the differences are deliberate
GROUPS = {
    # DDR3_CS has no FPGA pin (board constraints.yaml comment), so the file leaves it out of DDR3_T2
    "artix-dc-scm": ["group DDR3_T2: nets only in the skeleton [DDR3_CS], only in the file []"],
    "data-center-dram-tester": [],
    # the file measures rank 0 only and leaves RST (no pack pattern) out of its T2 group (D-121)
    # rank-1 groups are board entries until init writes them (phase-25/02, D-129)
    "butterstick": [
        "group ADDR_CMD_R1: only in the file",
        "group CK_pairs_R1: only in the file",
        "group ADDR_CMD: nets only in the skeleton [/FPGA-DDR3L/CKE1, /FPGA-DDR3L/CS1, /FPGA-DDR3L/ODT1], "
        "only in the file []",
        "group DDR3_T2: nets only in the skeleton [], only in the file [/FPGA-DDR3L/RST]",
    ],
}


def _run(name: str) -> tuple[int, list[str]]:
    board = ROOT / "boards" / name / BOARDS[name]
    if not board.is_file():
        pytest.skip(f"{board.name} missing; run bash scripts/fetch_boards.sh")
    res = CliRunner().invoke(
        app, ["constraints", "init", str(board), "--compare", str(board.parent / "constraints.yaml")]
    )
    lines = res.output.splitlines()
    assert lines[0].startswith(f"compare: skeleton of {board.name} vs constraints.yaml: {len(lines) - 1} difference")
    return res.exit_code, lines[1:]


@pytest.mark.parametrize("name", sorted(BOARDS))
def test_boards(name: str) -> None:
    code, lines = _run(name)
    assert code == (1 if lines else 0)
    assert _run(name) == (code, lines)  # deterministic
    groups = [line for line in lines if line.startswith("group ")]
    if name in GROUPS:
        assert groups == GROUPS[name]
    if name == "data-center-dram-tester":  # the file lists only GND on these planes
        assert "layer In8.Cu: nets skeleton [1V8_SYS, GND, VIN], file [GND, VPP]" in lines


def _set(data: dict[str, object]) -> object:
    return constraints_from_data({"version": 1, **data}).spec


def test_compare_lines() -> None:
    src = {"document": "d", "revision": "1", "section": "s"}
    a = _set(
        {
            "groups": [
                {"name": "G", "nets": ["A*"], "reference": ["GND"], "source": src},
                {"name": "X", "nets": ["X"], "source": src},
            ],
            "layers": [{"name": "In1.Cu", "role": "plane", "nets": ["GND"], "source": src}],
            "endpoints": {"*": ["U1", "U2"]},
        }
    )
    b = _set(
        {
            "groups": [
                {"name": "G", "nets": ["A1", "A2", "A3"], "max_skew": "5 ps", "source": src},
                {"name": "Y", "nets": ["Y"], "source": src},
            ],
            "layers": [{"name": "In1.Cu", "role": "mixed", "nets": ["GND"], "source": src}],
        }
    )
    lines = compare(a, b, ["A1", "A2", "A4", "X", "Y"])  # type: ignore[arg-type]
    assert lines == [
        "group X: only in the skeleton",
        "group Y: only in the file",
        "group G: nets only in the skeleton [A4], only in the file []",
        "group G: reference skeleton [GND], file []",
        "layer In1.Cu: role skeleton plane, file mixed",
        "endpoints *: skeleton [U1, U2], file -",
    ]
    assert compare(a, a, ["A1"]) == []  # type: ignore[arg-type]


def test_writes_nothing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    board = ROOT / "boards" / "hdi-fixture" / "hdi-fixture.kicad_pcb"
    monkeypatch.chdir(tmp_path)
    res = CliRunner().invoke(
        app, ["constraints", "init", str(board), "--compare", str(board.parent / "constraints.yaml")]
    )
    assert res.exit_code == 1 and list(tmp_path.iterdir()) == []
    res = CliRunner().invoke(app, ["constraints", "init", str(board), "--compare", str(tmp_path / "none.yaml")])
    assert res.exit_code == 2
