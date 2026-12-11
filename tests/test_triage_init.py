# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""`skewgate triage init/update` (phase-15/02, D-090)."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from skewgate.cli import app
from skewgate.report.baseline import load_triage

ROOT = Path(__file__).resolve().parent.parent
HDI = ROOT / "boards" / "hdi-fixture"
TRIAGE = ROOT / "docs" / "triage" / "hdi-fixture.yaml"
runner = CliRunner()


@pytest.fixture(scope="module")
def findings(tmp_path_factory: pytest.TempPathFactory) -> Path:
    out = tmp_path_factory.mktemp("run")
    args = ["check", str(HDI / "hdi-fixture.kicad_pcb"), "--tier", "3", "--constraints", str(HDI / "constraints.yaml")]
    runner.invoke(app, [*args, "--out", str(out)])
    return out / "findings.json"


def test_init_has_the_triaged_keys(findings: Path, tmp_path: Path) -> None:
    out = tmp_path / "t.yaml"
    res = runner.invoke(app, ["triage", "init", str(findings), "--out", str(out)])
    assert res.exit_code == 0, res.output
    text = out.read_text()
    assert text.startswith("# Triage file for `skewgate check --baseline`")
    made = load_triage(out)
    assert set(made) == set(load_triage(TRIAGE))  # same keys as the hand triage; kicad.* left out
    assert set(made.values()) == {"undecided"}
    assert yaml.safe_load(text)["board"] == "hdi-fixture"
    again = runner.invoke(app, ["triage", "init", str(findings), "--out", str(out)])
    assert again.exit_code == 2 and "--force" in again.output
    assert runner.invoke(app, ["triage", "init", str(findings), "--out", str(out), "--force"]).exit_code == 0


def test_update_keeps_verdicts_and_adds_new(findings: Path, tmp_path: Path) -> None:
    rows = yaml.safe_load(TRIAGE.read_text())
    dropped = rows["findings"].pop(0)  # becomes new in the run
    rows["findings"].append({"rule": "t2.via_stub", "subject": "OLD", "verdict": "true", "reason": "gone"})
    path = tmp_path / "t.yaml"
    path.write_text(yaml.safe_dump(rows))
    res = runner.invoke(app, ["triage", "update", str(findings), str(path)])
    assert res.exit_code == 0, res.output
    assert f"new: {dropped['rule']} {dropped['subject']}" in res.output
    assert "not reported: t2.via_stub OLD" in res.output
    after = load_triage(path)
    assert after[(dropped["rule"], dropped["subject"])] == "undecided"
    assert after[("t2.via_stub", "OLD")] == "true"  # kept: --baseline reports it as missed
    assert all(after[k] == "true" for k in load_triage(TRIAGE) if k != (dropped["rule"], dropped["subject"]))


def test_bad_inputs(tmp_path: Path) -> None:
    res = runner.invoke(app, ["triage", "init", str(tmp_path / "none.json"), "--out", str(tmp_path / "t.yaml")])
    assert res.exit_code == 2
    bad = tmp_path / "bad.yaml"
    bad.write_text("board: x")
    findings = tmp_path / "f.json"
    findings.write_text('{"board": "b", "findings": []}')
    res = runner.invoke(app, ["triage", "update", str(findings), str(bad)])
    assert res.exit_code == 2
