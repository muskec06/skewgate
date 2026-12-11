# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""scripts/compare_triage.py: findings against a triage file (phase-13/03)."""

import json
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "compare_triage.py"
ROWS = [
    {"rule": "t1.skew", "subject": "DQ3", "verdict": "true", "reason": "seeded"},
    {"rule": "t2.crosstalk", "subject": "DQ1", "verdict": "false", "reason": "screen"},
]


def _run(tmp_path: Path, findings: list[dict[str, str]]) -> subprocess.CompletedProcess[str]:
    f = tmp_path / "findings.json"
    f.write_text(json.dumps({"findings": findings}))
    t = tmp_path / "triage.yaml"
    t.write_text(yaml.safe_dump({"board": "x", "findings": ROWS}))
    return subprocess.run([sys.executable, str(SCRIPT), str(f), str(t)], capture_output=True, text=True)


def test_all_true_passes(tmp_path: Path) -> None:
    res = _run(tmp_path, [{"rule_id": "t1.skew", "subject": "DQ3"}, {"rule_id": "kicad.x", "subject": "U1"}])
    assert res.returncode == 0, res.stdout
    assert "true 1" in res.stdout


def test_false_untriaged_and_missed_fail(tmp_path: Path) -> None:
    res = _run(tmp_path, [{"rule_id": "t2.crosstalk", "subject": "DQ1"}, {"rule_id": "t1.open_net", "subject": "A"}])
    assert res.returncode == 1
    assert "false: t2.crosstalk DQ1" in res.stdout
    assert "untriaged: t1.open_net A" in res.stdout
    assert "missed: t1.skew DQ3" in res.stdout


def test_bad_input(tmp_path: Path) -> None:
    res = subprocess.run([sys.executable, str(SCRIPT), str(tmp_path / "none.json"), str(tmp_path / "none.yaml")])
    assert res.returncode == 2


def test_hdi_fixture_matches_triage(tmp_path: Path) -> None:
    """The CI step: tiers 1-3 on the committed fixture, compared with its triage (kicad.* skipped)."""
    from skewgate.pipeline import run_pipeline

    hdi = ROOT / "boards" / "hdi-fixture"
    report = run_pipeline(hdi / "hdi-fixture.kicad_pcb", 3, hdi / "constraints.yaml")
    findings = [{"rule_id": f.rule_id, "subject": f.subject} for f in report.findings]
    f = tmp_path / "findings.json"
    f.write_text(json.dumps({"findings": findings}))
    t = ROOT / "docs" / "triage" / "hdi-fixture.yaml"
    res = subprocess.run([sys.executable, str(SCRIPT), str(f), str(t)], capture_output=True, text=True)
    assert res.returncode == 0, res.stdout
