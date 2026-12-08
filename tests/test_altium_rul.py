# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Altium rule emitter (D-048): golden files, scopes, delay conversion, CLI."""

from pathlib import Path

import pytest
from typer.testing import CliRunner

from skewgate.cli import app
from skewgate.constraints import load_constraints
from skewgate.constraints.altium_rul import emit_altium_rul, scope

DATA = Path(__file__).parent / "data"
CASES = {
    "constraints_full": DATA / "constraints_full.yaml",
    "bus": Path(__file__).parent / "fixtures" / "constraints" / "bus.yaml",
}


@pytest.mark.parametrize("name", sorted(CASES))
def test_golden(name: str) -> None:
    text = emit_altium_rul(load_constraints(CASES[name]), ps_per_mm=6.5)
    assert text == (DATA / "golden" / f"{name}.RUL").read_text()
    assert text == emit_altium_rul(load_constraints(CASES[name]), ps_per_mm=6.5)  # deterministic


def test_records_and_sources() -> None:
    text = emit_altium_rul(load_constraints(CASES["constraints_full"]), ps_per_mm=6.5)
    rules = [line for line in text.splitlines() if "RULEKIND=" in line]
    assert rules and all(line.count("|NAME=") == 1 and "|COMMENT=" in line for line in rules)
    assert all(" from " in line.split("|COMMENT=")[1] for line in rules)  # every limit names its source
    assert all(line.startswith(";") for line in text.splitlines() if "RULEKIND=" not in line)


def test_without_conversion_lists_delay_limits() -> None:
    text = emit_altium_rul(load_constraints(CASES["constraints_full"]))
    assert "RULEKIND=MatchedLengths" not in text
    assert "(give --ps-per-mm to convert)" in text


def test_scope() -> None:
    assert scope(("CLK",)) == "InNet('CLK')"
    assert scope(("DQ[0-1]", "DQS*")) == "(InNet('DQ0')) Or (InNet('DQ1')) Or (Net Like 'DQS*')"


def test_cli(tmp_path: Path) -> None:
    out = tmp_path / "rules.RUL"
    args = ["constraints", "emit-altium", str(CASES["bus"]), "--out", str(out), "--ps-per-mm", "6.5"]
    res = CliRunner().invoke(app, args)
    assert res.exit_code == 0, res.output
    assert out.read_text() == (DATA / "golden" / "bus.RUL").read_text()
    assert CliRunner().invoke(app, args).exit_code == 2  # exists, no --force
