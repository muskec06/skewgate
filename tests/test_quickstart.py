# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-21/03: every `uv run skewgate` block of docs/quickstart.md runs with its stated exit code."""

from __future__ import annotations

import re
import shlex
from pathlib import Path

import pytest
from typer.testing import CliRunner

from skewgate import doctor
from skewgate.board import kicad_drc
from skewgate.cli import app

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "docs" / "quickstart.md"


def blocks() -> list[tuple[int, list[str]]]:
    """(expected exit code, skewgate arguments) per block, in page order."""
    out: list[tuple[int, list[str]]] = []
    for block in re.findall(r"```bash\n(.*?)```", PAGE.read_text(), re.S):
        if "uv run skewgate" not in block:
            continue
        m = re.search(r"^# exit (\d+)", block, re.M)
        assert m, f"block without '# exit N': {block!r}"
        cmd = " ".join(line for line in block.replace("\\\n", " ").splitlines() if not line.startswith("#"))
        args = shlex.split(cmd)
        assert args[:3] == ["uv", "run", "skewgate"], args
        out.append((int(m.group(1)), args[3:]))
    return out


def test_page_runs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(kicad_drc, "find_kicad_cli", lambda: None)  # same check exit codes with or without it
    monkeypatch.setattr(doctor, "find_kicad_cli", lambda: "kicad-cli")  # doctor: the page shows a full install
    monkeypatch.setattr(doctor, "find_openems", lambda: "openEMS")
    monkeypatch.setattr(doctor, "kicad_version", lambda exe: "version 10")
    monkeypatch.chdir(ROOT)
    found = blocks()
    assert [a[:2] for _, a in found] == [
        ["doctor"],
        ["constraints", "init"],
        ["constraints", "validate"],
        ["check", "boards/hdi-fixture/hdi-fixture.kicad_pcb"],
        ["check", "boards/hdi-fixture/hdi-fixture.kicad_pcb"],
        ["explain", "t2.via_stub"],
    ]
    runner = CliRunner()
    for code, args in found:
        args = [a.replace("out/quickstart", str(tmp_path)) for a in args]
        res = runner.invoke(app, args)
        assert res.exit_code == code, (args, res.output)
    assert (tmp_path / "report.html").read_text().startswith("<!DOCTYPE html>")
    assert (
        "error t1.skew DQ3 at (0, 2.4, F.Cu): measured 20.098 ps, limit 5 ps (routed-delay)"
        in (tmp_path / "t1" / "summary.txt").read_text()
    )


def test_readme_links_it_first() -> None:
    docs = (ROOT / "README.md").read_text().split("## Documentation", 1)[1]
    first = next(line for line in docs.splitlines() if line.startswith("- "))
    assert "docs/quickstart.md" in first
