# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Synthetic HDI fixture (phase-10/03, D-067): the committed board matches its generator, the
reader sees blind/buried/micro vias, and tiers 1-3 find exactly the three seeded faults."""

from __future__ import annotations

import collections
import importlib.util
from pathlib import Path

import pytest
import yaml

from skewgate.board import load_board
from skewgate.pipeline import run_pipeline

ROOT = Path(__file__).resolve().parent.parent
BOARD = ROOT / "boards" / "hdi-fixture" / "hdi-fixture.kicad_pcb"
CONSTRAINTS = ROOT / "boards" / "hdi-fixture" / "constraints.yaml"
TRIAGE = ROOT / "docs" / "triage" / "hdi-fixture.yaml"


def test_generator_matches_committed_board() -> None:
    spec = importlib.util.spec_from_file_location("make_hdi_fixture", ROOT / "scripts" / "make_hdi_fixture.py")
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.build().text() == BOARD.read_text(encoding="utf-8")


def test_via_kinds() -> None:
    kinds = collections.Counter(v.via_type for v in load_board(BOARD).vias)
    # written with the blind keyword (KiCad 9), read back as buried from the span (phase-12/01)
    assert kinds == {"blind": 18, "buried": 10, "micro": 2, "through": 2}  # 4 GND return vias (phase-15/01)


def test_seeded_faults_only() -> None:
    report = run_pipeline(BOARD, 3, CONSTRAINTS)
    found = sorted({(f.rule_id, f.subject) for f in report.findings if not f.rule_id.startswith("kicad.")})
    triage = yaml.safe_load(TRIAGE.read_text())["findings"]
    assert found == sorted((r["rule"], r["subject"]) for r in triage)
    assert all(r["verdict"] == "true" for r in triage)


KICAD_EXPECTED = {
    ("kicad.lib_footprint_issues", "Footprint U1"),
    ("kicad.lib_footprint_issues", "Footprint U2"),
    ("kicad.unconnected_items", "GND"),
    ("kicad.via_dangling", "GND"),
}


@pytest.mark.kicad
def test_kicad_drc_loads_fixture() -> None:
    """kicad-cli loads the fixture; only fixture artefacts remain (docs/triage/hdi-fixture.md)."""
    report = run_pipeline(BOARD, 1, CONSTRAINTS)
    assert [r.status for r in report.checks if r.rule_id == "kicad.drc"] == ["ok"]
    assert {(f.rule_id, f.subject) for f in report.findings if f.rule_id.startswith("kicad.")} == KICAD_EXPECTED
