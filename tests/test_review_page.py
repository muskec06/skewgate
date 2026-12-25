# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-31/02: docs/review.md shows what this version prints. Every `uv run skewgate` block runs with
its stated exit code and every output excerpt is found in the real output."""

from __future__ import annotations

import re
import shlex
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from skewgate import __version__
from skewgate.board import kicad_drc
from skewgate.cli import app
from skewgate.pipeline import run_pipeline

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "docs" / "review.md"
NEEDS_KICAD = ("KiCad's own DRC: ", "19 same")  # excerpts that count KiCad's own DRC findings


def _blocks() -> list[tuple[str, str]]:
    return re.findall(r"```(bash)?\n(.*?)```", PAGE.read_text(), re.S)


def _run_page(tmp_path: Path) -> str:
    """The output of all commands of the page in order, out/ moved to tmp_path."""
    runner, seen = CliRunner(), ""
    for lang, body in _blocks():
        if not lang:
            continue
        m = re.search(r"^# exit (\d+)", body, re.M)
        assert m, f"block without '# exit N': {body!r}"
        cmd = " ".join(ln for ln in body.replace("\\\n", " ").splitlines() if not ln.startswith("#"))
        args = shlex.split(cmd)
        assert args[:3] == ["uv", "run", "skewgate"], args
        args = [re.sub(r"^out/", f"{tmp_path}/", a) for a in args[3:]]
        res = runner.invoke(app, args)
        assert res.exit_code == int(m.group(1)), (args, res.output)
        seen += res.output
    html = re.sub(r"<[^>]+>", "", (tmp_path / "report.html").read_text())
    return (seen + html).replace(f"{tmp_path}/", "out/")


def _excerpts() -> list[str]:
    """Lines of the page's HDI output blocks, up to "..."; the other boards have their own test."""
    out = [ln for lang, body in _blocks() if not lang for ln in body.splitlines() if ln.strip()]
    skip = ("|", "1 new", "  U5", "PS_DDR")
    return [ln.split("...")[0].strip() for ln in out if not ln.startswith(skip)]


def test_version_is_the_current_one() -> None:
    assert f"excerpts from skewgate {__version__};" in PAGE.read_text()


def test_page_runs_without_kicad(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(kicad_drc, "find_kicad_cli", lambda: None)
    monkeypatch.chdir(ROOT)
    seen = _run_page(tmp_path)
    lines = [ln for ln in _excerpts() if not any(k in ln for k in NEEDS_KICAD)]
    assert len(lines) >= 5
    assert [ln for ln in lines if ln not in seen] == []


@pytest.mark.kicad
def test_page_with_kicad(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    if kicad_drc.find_kicad_cli() is None:
        pytest.skip("kicad-cli not installed")
    monkeypatch.chdir(ROOT)
    seen = _run_page(tmp_path)
    assert [ln for ln in _excerpts() if ln not in seen] == []


def test_device_row_excerpt(tmp_path: Path) -> None:
    row = next(ln for ln in PAGE.read_text().splitlines() if ln.startswith("  U5 from U1"))
    fly = ROOT / "boards" / "flyby-fixture"
    args = ["check", str(fly / "flyby-fixture.kicad_pcb"), "--constraints", str(fly / "constraints.yaml")]
    res = CliRunner().invoke(app, [*args, "--tier", "1", "--out", str(tmp_path)])
    assert row in res.output.splitlines()


def test_mask_warning_excerpt(tmp_path: Path) -> None:
    row = next(ln for ln in PAGE.read_text().splitlines() if ln.startswith("PS_DDR_A0_TAP0: "))
    som = ROOT / "boards" / "zynq7035-som"
    if not (som / "XC7Z035.kicad_pcb").exists():
        pytest.skip("board not fetched (scripts/fetch_boards.sh)")
    data = yaml.safe_load((som / "constraints.yaml").read_text())
    trial = {"document": "trial range", "revision": "1", "section": "not a fab value"}
    data["solder_mask"] = {"min_thickness": "0.0127 mm", "max_thickness": "0.0254 mm", "source": trial}
    path = tmp_path / "constraints.yaml"
    path.write_text(yaml.safe_dump(data))
    found = run_pipeline(som / "XC7Z035.kicad_pcb", 1, path).findings
    f = next(f for f in found if (f.rule_id, f.subject) == ("t1.skew", "PS_DDR_A0_TAP0"))
    assert f.severity.value == "warning"
    head, tail = row.removeprefix("PS_DDR_A0_TAP0: ").split("; ")
    assert head in f.message and tail in f.message
