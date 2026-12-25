# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Seeded-fault evaluation on fixtures."""

from pathlib import Path

from typer.testing import CliRunner

from skewgate.cli import app
from skewgate.eval.run import evaluate
from tests.fixtures.boards import FIXTURES
from tests.fixtures.expected import CONSTRAINTS


def _run(tmp: Path, name: str) -> dict[str, dict[str, int]]:
    path = FIXTURES[name]().write(tmp / f"{name}.kicad_pcb")
    return evaluate(path, CONSTRAINTS[name], seeds=1)["per_fault"]


def test_bus_lengthen_and_cut(tmp_path: Path) -> None:
    got = _run(tmp_path, "bus_matched")
    # side effects are real findings of the seeded board: the 5 mm detour of DQ0 runs next to DQ6
    # and over other nets (t1.short), and the cut DQ0 is no longer measured pad to pad (skew changes)
    assert got["lengthen"] == {"seeded": 1, "hit": 1, "extra": 2}
    assert got["cut"] == {"seeded": 1, "hit": 1, "extra": 1}
    # bus.yaml has a spacing rule; the added copper also runs into the pads at the end of the track (t1.short)
    assert got["squeeze"] == {"seeded": 1, "hit": 1, "extra": 1}


def test_plane_gap(tmp_path: Path) -> None:
    got = _run(tmp_path, "plane_split")["plane_gap"]
    assert got["seeded"] == 1 and got["hit"] == 1  # CTRL; CLK already has a finding


def test_via_stub(tmp_path: Path) -> None:
    got = _run(tmp_path, "via_stub")
    assert got["via_stub"] == {"seeded": 1, "hit": 1, "extra": 0}  # LS: blind via made through


def test_cli(tmp_path: Path) -> None:
    path = FIXTURES["bus_matched"]().write(tmp_path / "b.kicad_pcb")
    out = tmp_path / "e.json"
    res = CliRunner().invoke(
        app, ["eval", str(path), "--constraints", str(CONSTRAINTS["bus_matched"]), "--seeds", "1", "--out", str(out)]
    )
    assert res.exit_code == 0, res.output
    assert "lengthen   seeded 1  hit 1" in res.output and out.exists()
