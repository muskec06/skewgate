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
import yaml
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


def _rank1(f: dict[str, Any]) -> bool:
    return "group ADDR_CMD_R1:" in str(f["message"]) or "group CK_pairs_R1:" in str(f["message"])


def test_same_findings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    if not BOARD.is_file():
        pytest.skip("ButterStick.kicad_pcb missing; run bash scripts/fetch_boards.sh")
    monkeypatch.setattr(kicad_drc, "find_kicad_cli", lambda: None)  # own checks only; DRC does not read constraints
    old = _findings(OLD, tmp_path / "old")
    every = _findings(NEW, tmp_path / "new")
    new = [f for f in every if not _rank1(f)]  # rank-1 groups came in phase 25 (D-129)
    assert len(every) - len(new) == 22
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
    assert names == ["ADDR_CMD", "ADDR_CMD_R1", "CK_pairs", "CK_pairs_R1", "DDR3_T2", "FPGA"]  # ranks 0+1, T2, U4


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


def test_rank1_measured_and_triaged(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """phase-25/01 (D-129): rank 1 is measured U4 to U12; every rank-1 finding has a true verdict."""
    if not BOARD.is_file():
        pytest.skip("ButterStick.kicad_pcb missing; run bash scripts/fetch_boards.sh")
    monkeypatch.setattr(kicad_drc, "find_kicad_cli", lambda: None)
    rank1 = [f for f in _findings(NEW, tmp_path / "r1") if _rank1(f)]
    checks = json.loads((tmp_path / "r1" / "findings.json").read_text())["checks"]
    note = next(c["note"] for c in checks if c["rule_id"] == "t1.skew")
    assert "branch ADDR_CMD/ADDR_CMD_R1: 22 shared nets, delay U12 - U11 +81.9 to +123.3 ps" in note  # D-131
    assert "clock lag (clock minus group, ps): DQS_pairs -28.9 to -13.3 (no limit)" in note  # D-135, not judged
    assert sorted({f["rule_id"] for f in rank1}) == ["t1.pair_skew", "t1.skew"]
    triage = yaml.safe_load((ROOT / "docs" / "triage" / "butterstick.yaml").read_text())["findings"]
    verdicts = {(r["rule"], r["subject"]): r["verdict"] for r in triage}
    assert all(verdicts.get((f["rule_id"], f["subject"])) == "true" for f in rank1)
    assert ("t1.pair_skew", "/FPGA-DDR3L/CK1_P") in verdicts


def test_device_rows(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """phase-27/03: rows for rank 0 (U11) and rank 1 (U12) in findings.json; U11 lag has no limit."""
    if not BOARD.is_file():
        pytest.skip("ButterStick.kicad_pcb missing; run bash scripts/fetch_boards.sh")
    monkeypatch.setattr(kicad_drc, "find_kicad_cli", lambda: None)
    _findings(NEW, tmp_path / "d")
    rows = {d["refdes"]: d for d in json.loads((tmp_path / "d" / "findings.json").read_text())["devices"]}
    assert list(rows) == ["U11", "U12"] and {d["driver"] for d in rows.values()} == {"U4"}
    assert rows["U11"]["clock_lag_window"] == "no limit" and rows["U11"]["addr_cmd_group"] == "ADDR_CMD"
    assert rows["U12"]["clock_lag_min"] is None and rows["U12"]["addr_cmd_group"] == "ADDR_CMD_R1"
    assert rows["U11"]["findings"] > 0 and rows["U12"]["findings"] > 0
    summary = (tmp_path / "d" / "summary.txt").read_text()
    assert "  U11 from U4: " in summary and "(no limit)" in summary and "  U12 from U4: " in summary
