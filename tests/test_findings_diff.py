# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-16/02: `skewgate diff` between two runs of a board (D-098)."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from skewgate.board import kicad_drc
from skewgate.cli import app
from skewgate.pipeline import run_pipeline
from skewgate.report import write_report
from skewgate.report.baseline import compare, dump_triage, load_triage, update_triage
from skewgate.report.diff import diff_reports, lines, markdown
from skewgate.report.model import Finding, Report, Severity
from tests.fixtures.boards import _bus  # pyright: ignore[reportPrivateUsage]

ROOT = Path(__file__).resolve().parent.parent
BUS = ROOT / "tests" / "fixtures" / "constraints" / "bus.yaml"


def _runs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path]:
    """Old: DQ3 and DQ7 too long. New: DQ3 fixed, DQ5 added, DQ7 longer still."""
    monkeypatch.setattr(kicad_drc, "find_kicad_cli", lambda: None)
    out: list[Path] = []
    for name, extra in (("old", {7: 10.0, 3: 2.0}), ("new", {7: 12.0, 5: 2.0})):
        board = _bus(extra).write(tmp_path / f"{name}.kicad_pcb")
        json_path, _ = write_report(run_pipeline(board, 1, BUS), tmp_path / name)
        out.append(json_path)
    return out[0], out[1]


def _load(path: Path) -> Report:
    return Report.model_validate_json(path.read_text(encoding="utf-8"))


def test_new_gone_changed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    old, new = _runs(tmp_path, monkeypatch)
    d = diff_reports(_load(old), _load(new))
    assert [f.subject for f in d.new] == ["DQ5"]
    assert [f.subject for f in d.gone] == ["DQ3"]
    assert [(o.subject, n.subject) for o, n in d.changed] == [("DQ7", "DQ7")]
    o, n = d.changed[0]
    assert o.measured is not None and n.measured is not None and n.measured > o.measured
    assert d.counts() == {"new": 1, "gone": 1, "changed": 1, "same": 0}
    text = lines(d)
    assert text[0] == "old.kicad_pcb -> new.kicad_pcb: 1 new, 1 gone, 1 changed, 0 same"
    assert [t.split(":")[0].strip() for t in text[1:]] == ["new", "gone", "changed"]
    assert diff_reports(_load(new), _load(new)).counts() == {"new": 0, "gone": 0, "changed": 0, "same": 2}


def test_cli_diff_writes_markdown(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    old, new = _runs(tmp_path, monkeypatch)
    md = tmp_path / "review" / "diff.md"
    result = CliRunner().invoke(app, ["diff", str(old), str(new), "--out", str(md)])
    assert result.exit_code == 0, result.output
    assert "1 new, 1 gone, 1 changed" in result.output and "changed: t1.skew DQ7" in result.output
    text = md.read_text(encoding="utf-8")
    assert text.startswith("### skewgate findings: old.kicad_pcb -> new.kicad_pcb")
    assert "| new | t1.skew | DQ5 |" in text and "| gone | t1.skew | DQ3 |" in text
    assert CliRunner().invoke(app, ["diff", str(tmp_path / "missing.json"), str(new)]).exit_code == 2


def _f(subject: str, measured: float | None, severity: Severity = Severity.ERROR) -> Finding:
    return Finding(
        rule_id="t1.x", tier=1, severity=severity, subject=subject, measured=measured, source="s", message="m"
    )


def test_threshold_severity_and_duplicates() -> None:
    def rep(*fs: Finding) -> Report:
        return Report(board="b", tool_version="0", tiers=(1,), findings=fs)

    d = diff_reports(
        rep(_f("A", 100.0), _f("B", 1.0), _f("C", None)),
        rep(_f("A", 100.9), _f("B", 1.0, Severity.WARNING), _f("C", None), _f("C", None)),
    )
    assert [o.subject for o, _ in d.changed] == ["B"]  # 0.9 % is not a change, severity is
    assert [f.subject for f in d.new] == ["C"] and d.same == 2
    assert "| changed | t1.x | B |" in markdown(d)


OLD = sorted(p.stem.removeprefix("findings-") for p in (Path(__file__).parent / "data").glob("findings-*.json"))


def test_a_report_of_every_version_since_0_9_is_here() -> None:
    assert len(OLD) >= 11 and "0.19.0" in OLD


@pytest.mark.parametrize("version", OLD)
def test_reports_of_older_versions_are_read(version: str) -> None:
    """phase-50/03b: `--previous` with a report an older skewgate wrote."""
    path = Path(__file__).parent / "data" / f"findings-{version}.json"
    old = Report.model_validate_json(path.read_text(encoding="utf-8"))
    assert old.tool_version == version and len(old.findings) > 0
    assert diff_reports(old, old).counts()["same"] == len(old.findings)


def _renamed(*subjects: str) -> Report:
    found = [
        Finding(rule_id="t1.skew", tier=1, severity=Severity.ERROR, subject=s, source="d", message="m", measured=9.0)
        for s in subjects
    ]
    return Report(board="b", tool_version="0", tiers=(1,), findings=tuple(found))


def test_a_net_on_another_sheet() -> None:
    """phase-74/04b (D-311): the same finding when nothing but the sheet of its nets changed, and only one fits."""
    old = _renamed("/S/D0", "/S/CK_P F.Cu 0.1 mm", "/S/X, /S/Y", "/A/E", "/B/E")
    new = _renamed("/F/D0", "/F/G/CK_P F.Cu 0.1 mm", "/F/X, /S/Y", "/F/E", "/F/D1")
    d = diff_reports(old, new)
    assert (d.same, d.renamed, d.counts()["changed"]) == (3, 3, 0)
    assert [f.subject for f in d.new] == ["/F/D1", "/F/E"] and [f.subject for f in d.gone] == ["/A/E", "/B/E"]
    assert "another sheet: 3" in "\n".join(lines(d)) and "3 of them matched" in markdown(d)


def test_triage_update_follows_the_net(tmp_path: Path) -> None:
    path = tmp_path / "t.yaml"
    rows = [{"rule": "t1.skew", "subject": s, "verdict": "true", "reason": "seen"} for s in ("/S/D0", "/S/D1")]
    path.write_text(dump_triage("b", rows))
    got = update_triage(path, [("t1.skew", "/F/D0"), ("t1.skew", "/F/D2")])
    assert (got.moved, got.added, got.gone) == (1, ["t1.skew /F/D2"], ["t1.skew /S/D1"])
    path.write_text(got.text)
    assert load_triage(path)["t1.skew", "/F/D0"] == "true"


def test_verdicts_follow_the_net() -> None:
    triage = {("t1.skew", "/S/D0"): "true", ("t1.skew", "/A/E"): "true", ("t1.skew", "/B/E"): "true"}
    result = compare([("t1.skew", "/F/D0"), ("t1.skew", "/F/E")], triage)
    assert result.counts == {"true": 1, "untriaged": 1}
    assert result.problems == ("untriaged: t1.skew /F/E", "missed: t1.skew /A/E", "missed: t1.skew /B/E")
