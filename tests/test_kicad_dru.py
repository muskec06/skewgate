# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""KiCad rule emitter: golden files, glob expansion, CLI, KiCad acceptance."""

import shutil
import subprocess
from pathlib import Path

import pytest
from typer.testing import CliRunner

from skewgate.board.sexpr import parse
from skewgate.cli import app
from skewgate.constraints import load_constraints
from skewgate.constraints.kicad_dru import emit_kicad_dru, kicad_patterns
from tests.fixtures.boards import FIXTURES

DATA = Path(__file__).parent / "data"
CASES = {
    "constraints_full": DATA / "constraints_full.yaml",
    "bus": Path(__file__).parent / "fixtures" / "constraints" / "bus.yaml",
}


@pytest.mark.parametrize("name", sorted(CASES))
def test_golden(name: str) -> None:
    text = emit_kicad_dru(load_constraints(CASES[name]))
    assert text == (DATA / "golden" / f"{name}.kicad_dru").read_text()
    assert text == emit_kicad_dru(load_constraints(CASES[name]))  # deterministic


def test_rules_are_balanced_s_expressions() -> None:
    text = emit_kicad_dru(load_constraints(CASES["constraints_full"]))
    body = "\n".join(line for line in text.splitlines() if not line.startswith("#"))
    rules = parse("(rules " + body + ")")
    assert [r[0] for r in rules[1:] if isinstance(r, list)][:2] == ["version", "rule"]
    assert sum(1 for r in rules[1:] if isinstance(r, list) and r[0] == "rule") == 5


def test_every_rule_cites_a_source() -> None:
    lines = emit_kicad_dru(load_constraints(CASES["constraints_full"])).splitlines()
    for i, line in enumerate(lines):
        if line.startswith("(rule "):
            assert lines[i - 1].startswith("# ") and " from " in lines[i - 1]


def test_kicad_patterns() -> None:
    assert kicad_patterns("DQ*") == ["DQ*"]
    assert kicad_patterns("DQ[0-2]") == ["DQ0", "DQ1", "DQ2"]
    assert kicad_patterns("A[13]_[PN]") == ["A1_P", "A1_N", "A3_P", "A3_N"]
    assert kicad_patterns("A[!0]") == ["A?"]
    assert kicad_patterns("A[0-9][0-9]") == ["A??"]  # 100 alternatives: broadened


def test_cli(tmp_path: Path) -> None:
    out = tmp_path / "board.kicad_dru"
    runner = CliRunner()
    args = ["constraints", "emit-kicad", str(CASES["bus"]), "--out", str(out)]
    first = runner.invoke(app, args)
    assert first.exit_code == 0 and "2 rules" in first.output
    assert runner.invoke(app, args).exit_code == 2  # exists
    assert runner.invoke(app, [*args, "--force"]).exit_code == 0


@pytest.mark.kicad
def test_kicad_loads_emitted_rules(tmp_path: Path) -> None:
    exe = shutil.which("kicad-cli")
    assert exe is not None
    board = FIXTURES["bus_skewed"]().write(tmp_path / "bus_skewed.kicad_pcb")
    (tmp_path / "bus_skewed.kicad_dru").write_text(emit_kicad_dru(load_constraints(CASES["constraints_full"])))
    proc = subprocess.run(
        [exe, "pcb", "drc", "--format", "json", "--output", str(tmp_path / "drc.json"), str(board)],
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert proc.returncode in (0, 5), proc.stderr[-500:]
    assert "rule" not in proc.stderr.lower(), proc.stderr[-500:]
