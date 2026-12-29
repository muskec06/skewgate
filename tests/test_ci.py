# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""GitHub Action entry point (skewgate.ci): outputs, job summary, exit codes."""

from pathlib import Path

import pytest
import yaml

from skewgate.ci import main

DATA = Path(__file__).parent / "data"
ROOT = Path(__file__).resolve().parent.parent


def test_outputs_and_summary(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    step = tmp_path / "step.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(step))
    code = main(["--board", str(DATA / "four_layer.kicad_pcb"), "--out", str(tmp_path / "o")])
    assert code in (0, 1)
    assert {p.name for p in (tmp_path / "o").iterdir()} == {"findings.json", "summary.txt", "report.html"}
    assert step.read_text().startswith("## skewgate: four_layer.kicad_pcb")


def test_fail_on(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    bad = tmp_path / "bad.kicad_pcb"
    bad.write_text("(kicad_pcb (version 2024")
    assert main(["--board", str(bad), "--fail-on", "never", "--out", str(tmp_path / "o")]) == 2
    skewed = tmp_path / "skewed.kicad_pcb"
    from tests.fixtures.boards import FIXTURES

    FIXTURES["bus_skewed"]().write(skewed)
    args = ["--board", str(skewed), "--constraints", str(ROOT / "tests/fixtures/constraints/bus.yaml")]
    assert main([*args, "--out", str(tmp_path / "a")]) == 1
    assert main([*args, "--out", str(tmp_path / "b"), "--fail-on", "never"]) == 0


def test_action_file() -> None:
    action = yaml.safe_load((ROOT / "action.yml").read_text())
    names = {"board", "constraints", "tier", "fail-on", "baseline", "previous", "compare-base"}
    assert set(action["inputs"]) == names | {"fail-on-missing", "require"}
    run = next(s for s in action["runs"]["steps"] if s.get("name") == "Run skewgate")["run"]
    assert "python -m skewgate.ci" in run and "${{" not in run  # inputs go through env, not the script
