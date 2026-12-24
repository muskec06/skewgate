# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""KiCad DRC wrapper: JSON parsing, finding mapping, skip without kicad-cli."""

import shutil
from pathlib import Path

import pytest

from skewgate.board import kicad_drc
from skewgate.checks.registry import REGISTRY
from skewgate.checks.t2.kicad_drc import kicad_drc_check, to_findings
from skewgate.pipeline import run_pipeline
from skewgate.report import Severity
from tests.fixtures.boards import FIXTURES

SAMPLE = Path(__file__).parent / "data" / "drc_sample.json"
SPEC = [REGISTRY["kicad.drc"]]
assert SPEC[0].file_fn is kicad_drc_check


def test_parse_sample() -> None:
    report = kicad_drc.parse_drc(SAMPLE.read_text())
    assert report.kicad_version == "10.0.0"
    assert [v.type for v in report.violations] == [
        "clearance", "silk_over_copper", "track_width", "courtyards_overlap", "unconnected_items",
    ]  # fmt: skip
    clearance = report.violations[0]
    assert (clearance.limit, clearance.measured, clearance.unit) == (0.2, 0.1, "mm")
    assert clearance.rule == "netclass 'Default' clearance"
    assert [i.net for i in clearance.items] == ["A", "B"]
    assert clearance.items[0].layer == "F.Cu"
    width = report.violations[2]
    assert (width.limit, width.measured, width.rule) == (0.127, 0.1, "board setup constraints min width")


def test_to_findings() -> None:
    findings = to_findings(kicad_drc.parse_drc(SAMPLE.read_text()))
    by_rule = {f.rule_id: f for f in findings}
    c = by_rule["kicad.clearance"]
    assert (c.severity, c.subject, c.x, c.y, c.layer) == (Severity.ERROR, "A, B", 5.0, 0.0, "F.Cu")
    assert (c.measured, c.limit, c.unit) == (0.1, 0.2, "mm")
    assert "kicad-cli 10.0.0" in c.source and "netclass 'Default'" in c.source
    assert by_rule["kicad.silk_over_copper"].severity == Severity.WARNING
    assert by_rule["kicad.silk_over_copper"].subject == "Reference field of U1"
    assert by_rule["kicad.courtyards_overlap"].severity == Severity.INFO
    u = by_rule["kicad.unconnected_items"]
    assert (u.subject, u.x, u.y, u.measured) == ("RST", 10.0, 5.0, None)


@pytest.mark.parametrize(
    "text", ["not json", "[]", '{"coordinate_units": "in", "violations": []}']
)  # fmt: skip
def test_parse_errors(text: str) -> None:
    with pytest.raises(kicad_drc.DrcError):
        kicad_drc.parse_drc(text)


def test_skipped_without_kicad_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(kicad_drc, "find_kicad_cli", lambda: None)
    path = FIXTURES["open_net"]().write(tmp_path / "open_net.kicad_pcb")
    report = run_pipeline(path, 2, specs=SPEC)
    assert report.checks[0].status == "skipped" and report.checks[0].reason == "kicad-cli not found"
    assert report.exit_code() == 0


def test_runs_tool_and_maps(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake = tmp_path / "kicad-cli"
    # A stand-in tool: copies the sample report to the --output path.
    fake.write_text(
        "#!/usr/bin/env python3\n"
        "import shutil, sys\n"
        "out = sys.argv[sys.argv.index('--output') + 1]\n"
        f"shutil.copy({str(SAMPLE)!r}, out)\n"
    )
    fake.chmod(0o755)
    monkeypatch.setattr(kicad_drc, "find_kicad_cli", lambda: str(fake))
    path = FIXTURES["tight_parallel"]().write(tmp_path / "tight_parallel.kicad_pcb")
    report = run_pipeline(path, 2, specs=SPEC)
    assert report.checks[0].status == "ok" and report.checks[0].findings == 5
    assert report.exit_code() == 1


def test_tool_failure_is_failed_check(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake = tmp_path / "kicad-cli"
    fake.write_text("#!/bin/sh\necho 'cannot load board' >&2\nexit 3\n")
    fake.chmod(0o755)
    monkeypatch.setattr(kicad_drc, "find_kicad_cli", lambda: str(fake))
    path = FIXTURES["open_net"]().write(tmp_path / "open_net.kicad_pcb")
    report = run_pipeline(path, 2, specs=SPEC)
    assert report.checks[0].status == "failed" and "cannot load board" in (report.checks[0].reason or "")
    assert report.exit_code() == 2


@pytest.mark.kicad
def test_real_kicad_cli_on_fixture(tmp_path: Path) -> None:
    exe = shutil.which("kicad-cli")
    assert exe is not None
    path = FIXTURES["open_net"]().write(tmp_path / "open_net.kicad_pcb")
    report = kicad_drc.run_drc(path, exe)
    assert any(v.type == "unconnected_items" for v in report.violations)


@pytest.mark.parametrize("with_project", [True, False])
def test_note_without_project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, with_project: bool) -> None:
    """phase-49/02c: without the .kicad_pro KiCad judges by its default rules, and the summary says so."""

    def drc(path: Path, exe: str) -> kicad_drc.DrcReport:
        del path, exe
        return kicad_drc.DrcReport(kicad_version="10.0.9", violations=())

    monkeypatch.setattr(kicad_drc, "find_kicad_cli", lambda: "kicad-cli")
    monkeypatch.setattr(kicad_drc, "run_drc", drc)
    if with_project:
        (tmp_path / "x.kicad_pro").write_text("{}")
    note = kicad_drc_check(tmp_path / "x.kicad_pcb").note
    assert (note is None) if with_project else (note is not None and "no x.kicad_pro" in note)
