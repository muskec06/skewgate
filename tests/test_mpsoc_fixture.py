# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Synthetic Zynq UltraScale+ board (phase-47/03, D-218): files match the generator, only seeded faults are found."""

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
from pathlib import Path
from types import ModuleType

import pytest
import yaml

from skewgate.board import kicad_drc, load_board
from skewgate.constraints.init import build
from skewgate.pipeline import run_pipeline

ROOT = Path(__file__).resolve().parent.parent
BOARD = ROOT / "boards" / "mpsoc-fixture" / "mpsoc-fixture.kicad_pcb"


def _script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("make_mpsoc_fixture", ROOT / "scripts" / "make_mpsoc_fixture.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_generator_matches_committed_files() -> None:
    mod = _script()
    assert mod.build().text() == BOARD.read_text(encoding="utf-8")
    assert mod.project() == mod.PRO.read_text(encoding="utf-8")
    assert mod.xdc() == mod.XDC.read_text(encoding="utf-8")


def test_constraints_are_what_init_writes() -> None:
    """Only `verified` and the XDC were added by hand."""
    made = yaml.safe_load(build(load_board(BOARD), BOARD.name).text)
    kept = yaml.safe_load((BOARD.parent / "constraints.yaml").read_text(encoding="utf-8"))
    assert kept["fpga"][0].pop("xdc") == "pl.xdc"
    text = json.dumps(made).replace('"verified": false', '"verified": true')
    assert json.loads(text) == json.loads(json.dumps(kept).replace('"verified": false', '"verified": true'))
    assert made["includes"] == ["ddr4", "ultrascale"] and made["prefixes"] == {"ddr4": ["PL_", "PS_"]}


def test_only_the_seeded_faults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(kicad_drc, "find_kicad_cli", lambda: None)  # own checks only
    report = run_pipeline(BOARD, 2, BOARD.parent / "constraints.yaml")
    found = {(f.rule_id, f.subject) for f in report.findings}
    assert found == {
        ("t1.skew", "PS_A3"),
        ("t1.skew", "PL_DQ15"),
        ("t2.fpga_pins", "led"),
        ("t2.fpga_pins", "refclk"),
    }
    assert len(report.findings) == 4
    triage = yaml.safe_load((ROOT / "docs" / "triage" / "mpsoc-fixture.yaml").read_text(encoding="utf-8"))
    assert {(t["rule"], t["subject"]) for t in triage["findings"]} == found
    skew = next(c for c in report.checks if c.rule_id == "t1.skew")
    assert skew.note and "delay groups: 12 checked" in skew.note and "not measured" not in skew.note


@pytest.mark.kicad
def test_kicad_drc_clean(tmp_path: Path) -> None:
    cli = shutil.which("kicad-cli")
    if cli is None:
        pytest.skip("kicad-cli missing")
    out = tmp_path / "drc.json"
    subprocess.run([cli, "pcb", "drc", "--format", "json", "-o", str(out), str(BOARD)], check=True, capture_output=True)
    data = json.loads(out.read_text())
    assert data["unconnected_items"] == []
    assert {v["type"] for v in data["violations"]} == {"lib_footprint_issues"}  # no "fixture" footprint library
