# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""`skewgate watch`: reruns on a settled change, skips half-written files, survives bad files."""

import shutil
from pathlib import Path

from typer.testing import CliRunner

from skewgate.cli import app
from skewgate.watch import watch

DATA = Path(__file__).parent / "data"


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
