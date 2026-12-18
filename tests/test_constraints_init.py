# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-21/01: `skewgate constraints init` writes a valid skeleton from the board (D-113)."""

from __future__ import annotations

import fnmatch
import re
from pathlib import Path

import pytest
from typer.testing import CliRunner

from skewgate.board import load_board
from skewgate.cli import app
from skewgate.constraints import load_constraints
from skewgate.constraints.init import _glob, build  # pyright: ignore[reportPrivateUsage]
from skewgate.constraints.packs import match_net, resolve

ROOT = Path(__file__).resolve().parent.parent
BOARDS = {
    "artix-dc-scm": "artix-dc-scm.kicad_pcb",
    "data-center-dram-tester": "data-center-rdimm-ddr4-tester.kicad_pcb",
    "butterstick": "ButterStick.kicad_pcb",
    "hdi-fixture": "hdi-fixture.kicad_pcb",
}
# boards whose committed constraints use the packs: init must find the same groups, layers, endpoints
PACKED = {"artix-dc-scm": ["ddr3", "artix7"], "data-center-dram-tester": ["ddr4"]}


@pytest.mark.parametrize("name", sorted(BOARDS))
def test_init_validates(name: str, tmp_path: Path) -> None:
    path = ROOT / "boards" / name / BOARDS[name]
    if not path.is_file():
        pytest.skip(f"{path.name} missing; run bash scripts/fetch_boards.sh")
    board = load_board(path)
    result = build(board, path.name)
    out = tmp_path / "constraints.yaml"
    out.write_text(result.text)
    ours, _ = resolve(load_constraints(out), board)
    assert all(not layer.verified for layer in ours.spec.layers)
    assert all(str(layer.source).startswith(path.name) for layer in ours.spec.layers)
    assert ours.spec.layers, "every committed board has plane layers"
    if name in PACKED:
        assert result.packs == PACKED[name]
        committed, _ = resolve(load_constraints(ROOT / "boards" / name / "constraints.yaml"), board)
        assert {g.name for g in ours.spec.groups} == {g.name for g in committed.spec.groups}
        assert {layer.name for layer in ours.spec.layers} == {layer.name for layer in committed.spec.layers}
        assert ours.spec.endpoints == committed.spec.endpoints
    if name == "butterstick":  # sheet-path nets (/FPGA-DDR3L/DQ0); the committed file is hand-written (Lattice)
        assert result.packs == ["ddr3"] and 'prefixes: {ddr3: "/FPGA-DDR3L/"}' in result.text
        committed, _ = resolve(load_constraints(ROOT / "boards" / name / "constraints.yaml"), board)
        assert ours.spec.endpoints == committed.spec.endpoints
        mine = {g.name for g in ours.spec.groups}
        theirs = {g.name for g in committed.spec.groups}
        # LDQS/UDQS and LDM/UDM fit no ddr3 pattern: the DQS groups stay hand-written; init says so
        assert mine & theirs == {"DQ_lane0", "DQ_lane1", "ADDR_CMD", "DDR3_T2"}
        assert theirs - mine == {"DQS_lanes", "DQS_pairs", "CK_pairs"} and mine - theirs == {"CK_pair"}
        assert any("LDQS_P" in n and "fit no ddr3 pattern" in n for n in result.notes)
        lane0 = next(g for g in ours.spec.groups if g.name == "DQ_lane0")
        assert set(lane0.nets) == {f"/FPGA-DDR3L/DQ{i}" for i in range(8)}


def test_match_net_keeps_the_sheet_path() -> None:
    rx = re.compile(r"(?P<prefix>(?:.*_)?)DQ(?P<bit>\d+)")
    hit = match_net(rx, "/FPGA-DDR3L/DQ7")
    assert hit is not None and hit[1] == "/FPGA-DDR3L/" and hit[0].group("bit") == "7"
    hit = match_net(rx, "/a/b/MEM_DQ3")
    assert hit is not None and hit[1] == "/a/b/MEM_"
    hit = match_net(rx, "DDR3_DQ1")
    assert hit is not None and hit[1] == "DDR3_"
    assert match_net(rx, "/DQ1") is not None and match_net(rx, "/sheet/VDDRX") is None


def test_glob_matches_only_itself() -> None:
    for name in ("~{CS0}", "DQ[3]", "A*B", "x?y"):
        pattern = _glob(name)
        assert fnmatch.fnmatchcase(name, pattern)
        assert not fnmatch.fnmatchcase(name + "x", pattern)
    assert not fnmatch.fnmatchcase("DQ3", _glob("DQ[3]"))


def test_cli_refuses_overwrite(tmp_path: Path) -> None:
    board = ROOT / "boards" / "hdi-fixture" / "hdi-fixture.kicad_pcb"
    out = tmp_path / "c.yaml"
    runner = CliRunner()
    res = runner.invoke(app, ["constraints", "init", str(board), "--out", str(out)])
    assert res.exit_code == 0, res.output
    assert "written:" in res.output and "check: " in res.output
    first = out.read_text()
    res = runner.invoke(app, ["constraints", "init", str(board), "--out", str(out)])
    assert res.exit_code == 2 and out.read_text() == first
    res = runner.invoke(app, ["constraints", "init", str(board), "--out", str(out), "--force", "--pack", "ddr4"])
    assert res.exit_code == 0 and "includes: [ddr4]" in out.read_text()
    res = runner.invoke(app, ["check", str(board), "--constraints", str(out), "--out", str(tmp_path / "o")])
    assert res.exit_code in (0, 1), res.output
