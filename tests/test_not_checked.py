# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-20/01: the report lists what the run did not look at."""

from __future__ import annotations

from pathlib import Path

import pytest

from skewgate.board import kicad_drc
from skewgate.pipeline import run_board, run_pipeline
from skewgate.report import summary
from tests.fixtures.boards import FIXTURES

ROOT = Path(__file__).resolve().parent.parent
HDI = ROOT / "boards" / "hdi-fixture"
BUS = ROOT / "tests" / "fixtures" / "constraints" / "bus.yaml"


@pytest.fixture(autouse=True)
def _no_kicad(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(kicad_drc, "find_kicad_cli", lambda: None)


def test_bus_tier_1() -> None:
    report = run_board(FIXTURES["bus_skewed"]().build(), "bus.kicad_pcb", 1, BUS)
    gaps = report.not_checked
    assert "tiers not run: 2, 3" in gaps
    assert "t1.delay_range (T1): skipped, no group has min_delay or max_delay" in gaps
    assert not any(g.startswith("kicad.drc") for g in gaps)  # tier 2 (D-148)
    text = summary(report)
    assert "not checked (screening covers only what is listed above):" in text
    assert "  tiers not run: 2, 3" in text


def test_hdi_tier_3_lists_skipped_checks_and_the_unfilled_area() -> None:
    report = run_pipeline(HDI / "hdi-fixture.kicad_pcb", 3, HDI / "constraints.yaml")
    assert [g for g in report.not_checked if not g.startswith("kicad.drc")] == [
        "t1.delay_range (T1): skipped, no group has min_delay or max_delay",
        "t1.parallel_spacing (T1): skipped, no spacing rules in constraints",
        "t1.stale_fill (T1): skipped, no zone fills in the board file",
        "t2.crosstalk (T2): skipped, no group has rise_time (needs a cited edge rate, docs/constraints.md)",
        "t2.decoupling (T2): skipped, no decoupling rules in the constraints",
        "t2.fpga_pins (T2): skipped, no fpga entry in the constraints",
        "t1.open_net: areas without a fill taken as copper, so GND may be open; fill the areas and save",
    ]


def test_budget_missing_limit_and_unmatched_pattern(tmp_path: Path) -> None:
    text = (HDI / "constraints.yaml").read_text()
    extra = (
        "  - name: SPARE\n"
        '    nets: ["NOPE*", "DQ0"]\n'
        "    max_skew: 10 ps\n"
        "    source: {document: test, revision: '1', section: '1'}\n"
    )
    text = text.replace("groups:\n", "groups:\n" + extra, 1) + "t3: {max_sections: 1}\n"
    constraints = tmp_path / "c.yaml"
    constraints.write_text(text)
    report = run_pipeline(HDI / "hdi-fixture.kicad_pcb", 3, constraints)
    gaps = report.not_checked
    assert "group SPARE: no limit for t2.reference_plane, t2.via_stub, t2.return_via" in gaps
    assert "group SPARE: net pattern NOPE* matches no net on the board" in gaps
    assert not any("pattern DQ0" in g for g in gaps)
    assert not [g for g in gaps if g.startswith("t3.field_solve:")]  # own solves have no budget (D-188)
    assert run_pipeline(HDI / "hdi-fixture.kicad_pcb", 3, constraints).not_checked == gaps  # deterministic
