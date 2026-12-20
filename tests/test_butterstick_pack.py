# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-23/03: butterstick constraints built on the ecp5-ddr3 pack give the findings of the
hand-written file (tests/data/butterstick-hand-written.yaml); only the citation's pointer to the
conversion note moves from the board file's header to the pack's header."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from skewgate.board import kicad_drc
from skewgate.cli import app

ROOT = Path(__file__).resolve().parent.parent
BOARD = ROOT / "boards" / "butterstick" / "ButterStick.kicad_pcb"
NEW = BOARD.parent / "constraints.yaml"
OLD = ROOT / "tests" / "data" / "butterstick-hand-written.yaml"


def _findings(constraints: Path, out: Path) -> list[dict[str, Any]]:
    res = CliRunner().invoke(
        app, ["check", str(BOARD), "--tier", "2", "--constraints", str(constraints), "--out", str(out)]
    )
    assert res.exit_code in (0, 1), res.output
    return json.loads((out / "findings.json").read_text())["findings"]


def test_same_findings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    if not BOARD.is_file():
        pytest.skip("ButterStick.kicad_pcb missing; run bash scripts/fetch_boards.sh")
    monkeypatch.setattr(kicad_drc, "find_kicad_cli", lambda: None)  # own checks only; DRC does not read constraints
    old = _findings(OLD, tmp_path / "old")
    new = _findings(NEW, tmp_path / "new")
    assert len(old) == len(new) and any(f["rule_id"] == "t1.skew" for f in new)
    for f in old:
        f["source"] = str(f["source"]).replace(
            "(mil value verbatim; ps at 6.5 ps/mm, file header)", "(mil value verbatim; ps at 6.5 ps/mm, pack header)"
        )
    assert old == new


def test_file_is_short_and_uses_the_pack() -> None:
    text = NEW.read_text()
    assert "includes: [ecp5-ddr3" in text
    names = [line.split("name:")[1].strip() for line in text.splitlines() if line.strip().startswith("- name:")]
    assert names == ["ADDR_CMD", "DDR3_T2", "FPGA"]  # rank-0 address/command, T2 reference group, fpga U4


def test_fpga_entry_skips_without_lpf(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """phase-24/03 (D-127): U4 is named as ecp5; with no LPF upstream t2.fpga_pins skips and adds no rows."""
    if not BOARD.is_file():
        pytest.skip("ButterStick.kicad_pcb missing; run bash scripts/fetch_boards.sh")
    monkeypatch.setattr(kicad_drc, "find_kicad_cli", lambda: None)
    out = tmp_path / "new"
    findings = _findings(NEW, out)
    assert not [f for f in findings if f["rule_id"] == "t2.fpga_pins"]
    checks = json.loads((out / "findings.json").read_text())["checks"]
    pins = next(c for c in checks if c["rule_id"] == "t2.fpga_pins")
    assert pins["status"] == "skipped" and pins["reason"] == "no fpga entry names an xdc or lpf file"
    text = NEW.read_text()
    assert "includes: [ecp5-ddr3, ecp5]" in text and "family: ecp5" in text and "lpf:" not in text
