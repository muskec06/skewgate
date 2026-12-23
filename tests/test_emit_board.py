# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""`constraints emit-kicad` / `emit-altium` with --board: limits that packs derive (phase-32/03)."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from typer.testing import CliRunner, Result

from skewgate.cli import app
from tests.kicad_probe import drc_reads_rules

BOARDS = Path(__file__).parent.parent / "boards"
FLYBY = BOARDS / "flyby-fixture"
BUTTERSTICK = BOARDS / "butterstick"


def _emit(kind: str, cons: Path, out: Path, *more: str) -> Result:
    return CliRunner().invoke(app, ["constraints", f"emit-{kind}", str(cons), "--out", str(out), *more])


def _board(folder: Path) -> Path:
    found = sorted(folder.glob("*.kicad_pcb"))
    if not found:
        pytest.skip(f"{folder.name} is not fetched (scripts/fetch_boards.sh)")
    return found[0]


def test_altium_gets_the_pack_limits(tmp_path: Path) -> None:
    cons, out = FLYBY / "constraints.yaml", tmp_path / "b.RUL"
    bare = _emit("altium", cons, out, "--ps-per-mm", "6.6")
    assert "limits of packs ddr3 are missing (add --board)" in bare.output
    own = out.read_text().count("RULEKIND=")  # the file's own groups
    full = _emit("altium", cons, out, "--ps-per-mm", "6.6", "--board", str(_board(FLYBY)), "--force")
    text = out.read_text()
    assert full.exit_code == 0 and "missing" not in full.output
    assert "; Packs ddr3 resolved against the nets of flyby-fixture.kicad_pcb." in text
    rules = [line for line in text.splitlines() if "RULEKIND=MatchedLengths" in line]
    assert len(rules) > own and all(" from " in line.split("|COMMENT=")[1] for line in rules)


def test_kicad_counts_what_stays_a_comment(tmp_path: Path) -> None:
    out = tmp_path / "b.kicad_dru"
    res = _emit("kicad", FLYBY / "constraints.yaml", out, "--board", str(_board(FLYBY)))
    comments = [x for x in out.read_text().splitlines() if x.startswith(("# group ", "# impedance "))]
    assert res.exit_code == 0 and comments
    assert f": 0 rules, {len(comments)} limits KiCad rules cannot hold" in res.output


def test_kicad_note_on_rules_in_ps(tmp_path: Path) -> None:
    bus = Path(__file__).parent / "fixtures" / "constraints" / "bus.yaml"
    assert "only to nets whose net class has a tuning profile" in " ".join(
        _emit("kicad", bus, tmp_path / "a.kicad_dru").output.split()
    )
    none = _emit("kicad", FLYBY / "constraints.yaml", tmp_path / "b.kicad_dru", "--board", str(_board(FLYBY)))
    assert "tuning profile" not in none.output  # comments only


def test_unreadable_board_and_existing_file(tmp_path: Path) -> None:
    out = tmp_path / "b.kicad_dru"
    cons = FLYBY / "constraints.yaml"
    assert _emit("kicad", cons, out, "--board", str(tmp_path / "none.kicad_pcb")).exit_code == 2
    assert not out.exists()
    out.write_text("mine")
    assert _emit("kicad", cons, out, "--board", str(_board(FLYBY))).exit_code == 2
    assert out.read_text() == "mine"


@pytest.mark.kicad
@pytest.mark.parametrize("folder", [FLYBY, BUTTERSTICK], ids=lambda p: p.name)
def test_kicad_drc_reads_the_file(tmp_path: Path, folder: Path) -> None:
    board = Path(shutil.copy(_board(folder), tmp_path / "b.kicad_pcb"))
    rules = tmp_path / "b.kicad_dru"
    res = _emit("kicad", folder / "constraints.yaml", rules, "--board", str(board))
    assert res.exit_code == 0, res.output
    assert drc_reads_rules(board, rules)


@pytest.mark.kicad
def test_the_probe_sees_a_broken_file(tmp_path: Path) -> None:
    board = Path(shutil.copy(_board(FLYBY), tmp_path / "b.kicad_pcb"))
    rules = tmp_path / "b.kicad_dru"
    rules.write_text('(version 1)\n(rule "x" (constraint skew (max 1ps))\n')  # one ")" short
    assert not drc_reads_rules(board, rules)
