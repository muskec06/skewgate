# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""`skewgate triage init/update` (phase-15/02, D-090)."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from skewgate.cli import app
from skewgate.report.baseline import compare, load_triage, renamed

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


FILE = """# my notes
board: b
owner: me
findings:
- {rule: t1.skew, subject: DQ1, verdict: 'true', reason: 7 ps vs 5 ps}
- {rule: t2.impedance, subject: "CB0 (F.Cu, 0.1 mm)", verdict: 'true', reason: 60 ohm}
"""


def _run(path: Path, *keys: tuple[str, str]) -> str:
    import json

    from skewgate.report.model import Finding, Report, Severity

    found = [Finding(rule_id=r, tier=1, severity=Severity.WARNING, subject=s, source="s", message="m") for r, s in keys]
    report = json.loads(
        Report(board="b.kicad_pcb", tool_version="0", tiers=(1, 2), findings=tuple(found)).model_dump_json()
    )
    path.write_text(json.dumps(report))
    return str(path)


def test_retire_needs_a_reason_and_a_return_is_undecided(tmp_path: Path) -> None:
    triage, new = tmp_path / "t.yaml", ("t2.impedance", "CB0 (F.Cu, 0.1 mm)")
    triage.write_text(FILE)
    without = _run(tmp_path / "a.json", new)
    assert compare([new], load_triage(triage)).problems == ("missed: t1.skew DQ1",)
    args = ["triage", "retire", without, str(triage), "--reason"]
    assert runner.invoke(app, [*args, " "]).exit_code == 2 and triage.read_text() == FILE
    assert runner.invoke(app, [*args, "limit is 10 ps", "--rule", "t2.crosstalk"]).exit_code == 0
    assert triage.read_text() == FILE  # no row of that rule is missing
    res = runner.invoke(app, [*args, "limit is 10 ps"])
    assert res.exit_code == 0 and "retired: t1.skew DQ1" in res.output
    data = yaml.safe_load(triage.read_text())
    assert triage.read_text().startswith("# my notes\nboard") and data["owner"] == "me"
    assert data["retired"] == [
        {"rule": "t1.skew", "subject": "DQ1", "verdict": "true", "reason": "7 ps vs 5 ps", "retired": "limit is 10 ps"}
    ]
    assert compare([new], load_triage(triage)).ok
    both = [("t1.skew", "DQ1"), new]
    assert compare(both, load_triage(triage)).problems == ("untriaged: t1.skew DQ1",)
    res = runner.invoke(app, ["triage", "update", _run(tmp_path / "b.json", *both), str(triage)])
    assert "back: t1.skew DQ1" in res.output and "new:" not in res.output
    data = yaml.safe_load(triage.read_text())
    assert "retired" not in data and data["findings"][-1]["verdict"] == "undecided"
    assert "limit is 10 ps" in data["findings"][-1]["reason"] and "7 ps vs 5 ps" in data["findings"][-1]["reason"]


def test_a_new_name_is_offered_not_applied(tmp_path: Path) -> None:
    triage, rule = tmp_path / "t.yaml", "t2.impedance"
    triage.write_text(FILE)
    old, new = "CB0 (F.Cu, 0.1 mm)", "CB0 (F.Cu, 0.1 mm, 50 ohm)"
    res = runner.invoke(
        app, ["triage", "update", _run(tmp_path / "a.json", ("t1.skew", "DQ1"), (rule, new)), str(triage)]
    )
    assert "perhaps renamed: t2.impedance" in res.output
    assert load_triage(triage)[(rule, new)] == "undecided" and load_triage(triage)[(rule, old)] == "true"
    assert runner.invoke(app, ["triage", "rename", str(triage), rule, old, new]).exit_code == 0
    assert load_triage(triage) == {("t1.skew", "DQ1"): "true", (rule, new): "true"}
    assert runner.invoke(app, ["triage", "rename", str(triage), rule, old, new]).exit_code == 2  # no such row
    assert runner.invoke(app, ["triage", "rename", str(triage), "t1.skew", "DQ1", "DQ1"]).exit_code == 2
    assert renamed([(rule, "CB0 a"), (rule, "CB0 b")], [(rule, "CB0 c")]) == []  # two candidates: no offer


def test_a_bad_retired_list_is_an_error(tmp_path: Path) -> None:
    triage = tmp_path / "t.yaml"
    for bad in ("retired: x\n", "retired: [x]\n", "retired: [{rule: r}]\n"):
        triage.write_text(FILE + bad)
        assert runner.invoke(app, ["triage", "update", _run(tmp_path / "a.json"), str(triage)]).exit_code == 2
