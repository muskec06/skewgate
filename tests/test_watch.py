# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""`skewgate watch`: reruns on a settled change, skips half-written files, survives bad files."""

import shutil
from pathlib import Path

import pytest
from typer.testing import CliRunner

from skewgate.board import kicad_drc
from skewgate.cli import app
from skewgate.watch import watch
from tests.fixtures.boards import _bus  # pyright: ignore[reportPrivateUsage]

DATA = Path(__file__).parent / "data"
BUS = Path(__file__).parent / "fixtures" / "constraints" / "bus.yaml"


def test_reruns_after_change(tmp_path: Path) -> None:
    board = tmp_path / "b.kicad_pcb"
    shutil.copy(DATA / "four_layer.kicad_pcb", board)
    lines: list[str] = []
    ticks = {"n": 0}

    def sleep(_: float) -> None:
        ticks["n"] += 1
        if ticks["n"] == 3:  # after the first run: the ECAD tool saves a broken file ...
            board.write_text("(kicad_pcb (version 2024")
        elif ticks["n"] == 5:  # ... then a good one
            shutil.copy(DATA / "four_layer.kicad_pcb", board)
            board.write_text(board.read_text() + "\n")

    runs = watch(board, 1, None, tmp_path / "out", interval=0.01, max_runs=3, echo=lines.append, sleep=sleep)
    assert runs == 3
    assert [line for line in lines if line.startswith("--- run")] == [
        f"--- run {i}: b.kicad_pcb (tier 1) ---" for i in (1, 2, 3)
    ]
    assert sum(line.startswith("error:") for line in lines) == 1
    assert (tmp_path / "out" / "summary.txt").is_file()


def test_waits_while_written(tmp_path: Path) -> None:
    board = tmp_path / "b.kicad_pcb"
    shutil.copy(DATA / "four_layer.kicad_pcb", board)
    ticks = {"n": 0}

    def sleep(_: float) -> None:
        ticks["n"] += 1
        if ticks["n"] <= 2:  # still growing during the settle checks
            board.write_text(board.read_text() + " ")

    lines: list[str] = []
    assert watch(board, 1, None, tmp_path / "out", interval=0.01, max_runs=1, echo=lines.append, sleep=sleep) == 1
    assert ticks["n"] == 3


def test_cli(tmp_path: Path) -> None:
    board = tmp_path / "b.kicad_pcb"
    shutil.copy(DATA / "four_layer.kicad_pcb", board)
    args = ["watch", str(board), "--max-runs", "1", "--interval", "0.1", "--out", str(tmp_path / "out")]
    res = CliRunner().invoke(app, args)
    assert res.exit_code == 0, res.output
    assert "--- run 1" in res.output and "screening, not sign-off" in res.output


def _saves(tmp_path: Path, full: bool) -> list[str]:
    """Three saves: DQ3 and DQ7 long; DQ3 fixed, DQ5 added, DQ7 longer; same board again."""
    board = tmp_path / "bus.kicad_pcb"
    _bus({7: 10.0, 3: 2.0}).write(board)
    ticks = {"n": 0}

    def sleep(_: float) -> None:
        ticks["n"] += 1
        if ticks["n"] == 3:
            _bus({7: 12.0, 5: 2.0}).write(board)
        elif ticks["n"] == 5:
            board.write_text(board.read_text() + "\n")

    out: list[str] = []
    watch(board, 1, BUS, tmp_path / "out", interval=0.01, max_runs=3, echo=out.append, sleep=sleep, full=full)
    return out


def test_prints_changes_after_first_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(kicad_drc, "find_kicad_cli", lambda: None)
    out = _saves(tmp_path, full=False)
    runs = [i for i, line in enumerate(out) if line.startswith("--- run")]
    first, second, third = out[runs[0] : runs[1]], out[runs[1] : runs[2]], out[runs[2] :]
    assert any("screening, not sign-off" in line for line in first)
    assert not any(line.startswith("since last run") for line in first)
    assert not any("screening, not sign-off" in line for line in second + third)
    assert second[1].startswith("since last run: 1 new, 1 gone, 1 changed,")
    assert any(line.startswith("  new: ") and "DQ5" in line for line in second)
    assert any(line.startswith("  gone: ") and "DQ3" in line for line in second)
    assert any(line.startswith("  changed: ") and "DQ7" in line for line in second)
    assert third[1].startswith("since last run: 0 new, 0 gone, 0 changed,")
    assert len(third) == 2


def test_full_keeps_summary(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(kicad_drc, "find_kicad_cli", lambda: None)
    out = _saves(tmp_path, full=True)
    assert sum("screening, not sign-off" in line for line in out) == 3
    assert sum(line.startswith("since last run") for line in out) == 2
