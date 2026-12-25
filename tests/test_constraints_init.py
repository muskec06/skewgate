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
from skewgate.board.model import Board, Fill
from skewgate.cli import app
from skewgate.constraints import constraints_from_data, load_constraints
from skewgate.constraints.init import _glob, _group_lines, build, layer_roles  # pyright: ignore[reportPrivateUsage]
from skewgate.constraints.packs import find_pack, load_pack, match_net, resolve
from tests.fixtures.builder import BoardBuilder

ROOT = Path(__file__).resolve().parent.parent
BOARDS = {
    "artix-dc-scm": "artix-dc-scm.kicad_pcb",
    "data-center-dram-tester": "data-center-rdimm-ddr4-tester.kicad_pcb",
    "butterstick": "ButterStick.kicad_pcb",
    "hdi-fixture": "hdi-fixture.kicad_pcb",
    "flyby-fixture": "flyby-fixture.kicad_pcb",
    "zynq7035-som": "XC7Z035.kicad_pcb",
}
# boards whose committed constraints use the packs: init must find the same groups, layers, endpoints
PACKED = {
    "artix-dc-scm": ["ddr3", "artix7"],
    "data-center-dram-tester": ["ddr4", "7series"],
    "flyby-fixture": ["ddr3"],
    "zynq7035-som": ["ddr3", "zynq-ps-ddr3", "zynq7"],  # PL bus (MIG) and PS bus, trunks cut by net ties (D-141)
}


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
    if name != "butterstick":  # one DRAM (or one DIMM) per bus: no rank split (D-130)
        assert "_R1" not in result.text
    if name != "flyby-fixture":  # no fly-by bus of several DRAMs on the board (D-134)
        assert "_D1" not in result.text and not any(n.startswith("fly-by:") for n in result.notes)
    if name in PACKED:
        assert result.packs == PACKED[name]
        committed, _ = resolve(load_constraints(ROOT / "boards" / name / "constraints.yaml"), board)
        assert {g.name for g in ours.spec.groups} == {g.name for g in committed.spec.groups}
        assert {layer.name for layer in ours.spec.layers} == {layer.name for layer in committed.spec.layers}
        assert ours.spec.endpoints == committed.spec.endpoints
        assert ours.spec.topology == committed.spec.topology
    dimm = "topology: {ddr4: dimm}" in result.text  # the socket's footprint name, not the library's (D-146)
    assert dimm == (name == "data-center-dram-tester")
    if name == "butterstick":  # sheet-path nets (/FPGA-DDR3L/DQ0) on a Lattice ECP5 board (D-116, D-121)
        assert result.packs == ["ecp5-ddr3", "ecp5"] and 'prefixes: {ecp5-ddr3: "/FPGA-DDR3L/"}' in result.text
        assert any(n.startswith("memory pack ecp5-ddr3: Lattice ECP5 U4") for n in result.notes)
        assert "refdes: U4" in result.text and "family: ecp5" in result.text  # ECP5 pack (phase-24/03)
        assert any(n.startswith("fpga U4: no package_delays or lpf and pinout") for n in result.notes)
        committed, _ = resolve(load_constraints(ROOT / "boards" / name / "constraints.yaml"), board)
        assert ours.spec.endpoints == committed.spec.endpoints  # *_R1: U4 to U12 (phase-25/02, D-130)
        assert {g.name for g in ours.spec.groups} == {g.name for g in committed.spec.groups}
        assert any(n.startswith("ranks: U11 (rank 0) and U12 (rank 1") for n in result.notes)
        # LDQS/UDQS and LDM/UDM now fit the pack; only RST is left for a person
        assert any("(RST)" in n and "fit no ecp5-ddr3 pattern" in n for n in result.notes)
        lane0 = next(g for g in ours.spec.groups if g.name == "DQ_lane0")
        assert set(lane0.nets) == {f"/FPGA-DDR3L/DQ{i}" for i in range(8)} | {"/FPGA-DDR3L/LDM"}
        assert lane0.relative_to == "/FPGA-DDR3L/LDQS"


def test_forced_pack_wins_over_the_vendor_pack() -> None:
    path = ROOT / "boards" / "butterstick" / "ButterStick.kicad_pcb"
    if not path.is_file():
        pytest.skip(f"{path.name} missing; run bash scripts/fetch_boards.sh")
    result = build(load_board(path), path.name, ("ddr3",))
    assert result.packs == ["ddr3", "ecp5"] and not any(n.startswith("memory pack") for n in result.notes)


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


def test_flyby_per_device() -> None:
    """phase-26/02 (D-134): each DRAM on the fly-by bus gets its own address/command and CK groups,
    and each lane is measured to the DRAM that holds it."""
    path = ROOT / "boards" / "flyby-fixture" / "flyby-fixture.kicad_pcb"
    result = build(load_board(path), path.name)
    assert any(n.startswith("fly-by: U2 (D0), U3 (D1), U4 (D2), U5 (D3)") for n in result.notes)
    for k in (1, 2, 3):
        assert f"name: ADDR_CMD_D{k}" in result.text and f"name: CK_pair_D{k}" in result.text
    assert "name: ADDR_CMD_D4" not in result.text
    line = next(x for x in result.text.splitlines() if x.startswith("endpoints:"))
    assert line == (
        'endpoints: {"DQ_lane1": [U1, U3], "DQ_lane2": [U1, U4], "DQ_lane3": [U1, U5], "DQS1_pair": [U1, U3], '
        '"DQS2_pair": [U1, U4], "DQS3_pair": [U1, U5], "*_D1": [U1, U3], "*_D2": [U1, U4], "*_D3": [U1, U5], '
        '"*": [U1, U2]}'
    )


def test_group_lines_clock_and_own_sources() -> None:
    """phase-26/03 (D-135): clock lag is written with its clock; a limit with another source keeps it."""
    import yaml

    template = next(t for t in load_pack(find_pack("ddr3")).templates if t.name == "dqs_pair")
    text = "\n".join(["groups:", *_group_lines(template, "DQS0_pair_R1", ["DQS0_P", "DQS0_N"], None, "CK1")])
    (g,) = constraints_from_data(yaml.safe_load(text)).spec.groups
    assert g.clock == "CK1" and g.min_clock_lag is not None and g.max_clock_lag is not None
    assert g.max_clock_lag.value == 1600.0 and "p. 178" in g.max_clock_lag.source.section
    assert g.max_pair_skew is not None and "D-062" in g.max_pair_skew.source.section
    bare = "\n".join(_group_lines(template, "DQS0_pair_R1", ["DQS0_P", "DQS0_N"], None))
    assert "clock" not in bare


def test_two_buses_with_net_ties() -> None:
    """phase-27/01d (D-141): the Zynq PS bus gets the UG933 pack, the PL bus ddr3; tie-cut trunks are
    written per DRAM with the chain net reaching it, strobes with that DRAM's clock net."""
    path = ROOT / "boards" / "zynq7035-som" / "XC7Z035.kicad_pcb"
    if not path.is_file():
        pytest.skip(f"{path.name} missing; run bash scripts/fetch_boards.sh")
    result = build(load_board(path), path.name)
    assert 'prefixes: {ddr3: "PL_DDR_", zynq-ps-ddr3: "PS_DDR_"}' in result.text
    assert '"PS_ADDR_CMD_U9": [U1, U9]' in result.text and '"DQ_lane2": [U1, U13]' in result.text
    assert '"PS_DDR_A0_TAP1"' in result.text and 'relative_to: "PS_DDR_CLK_TAP1"' in result.text
    assert 'clock: "PL_DDR_CLK_TAP0"' in result.text  # DQS0_pair at U12
    assert any(n.startswith("net ties and series resistors: ") for n in result.notes)
    assert not any("has no PS_DDR_CK" in n for n in result.notes)


def test_plane_layers_from_the_fills() -> None:
    b = BoardBuilder().track("S", [(0, 0), (40, 0)]).track("S", [(0, 10), (40, 10)])
    whole = [(0, 0), (40, 0), (40, 10), (0, 10)]
    for net, layer in (("GND", "In1.Cu"), ("V1", "In2.Cu"), ("V2", "In2.Cu"), ("V3", "In2.Cu")):
        b.zone(net, layer, whole)
    board = b.build()
    assert layer_roles(board) == [("In1.Cu", "plane", ["GND"]), ("In2.Cu", "plane", ["V1", "V2", "V3"])]

    def filled(spans: dict[str, tuple[int, int]]) -> Board:
        zones = []
        for z in board.zones:
            x0, x1 = spans.get(z.net or "", (0, 0))
            xy = (float(x0), 0.0, float(x1), 0.0, float(x1), 10.0, float(x0), 10.0)
            zones.append(z.model_copy(update={"fills": (Fill(layer=z.layers[0], xy=xy),) if x1 else ()}))
        return board.model_copy(update={"zones": tuple(zones)})

    # two supplies share In2, neither covers half of it alone; V3 has a zone but no copper
    got = layer_roles(filled({"GND": (0, 40), "V1": (0, 16), "V2": (17, 30)}))
    assert got == [("In1.Cu", "plane", ["GND"]), ("In2.Cu", "plane", ["V1", "V2"])]
    assert layer_roles(filled({"GND": (0, 40), "V1": (0, 16)})) == [("In1.Cu", "plane", ["GND"])]


def test_what_to_fill_in_comes_first() -> None:
    """phase-57/02 (D-252): missing values first, one line each, the choices of init after them."""
    board = load_board(ROOT / "boards" / "flyby-fixture" / "flyby-fixture.kicad_pcb")
    result = build(board, "flyby-fixture.kicad_pcb")
    lines = result.lines(["from a pack"])
    kinds = [line.split(": ", 1)[0] for line in lines]
    assert kinds == sorted(kinds, reverse=True) and set(kinds) == {"fill", "check"}
    assert len(lines) == len(result.notes) + 1 and lines[-1] == "check: from a pack"
    fills = [line for line in lines if line.startswith("fill: ")]
    assert sum("max_stub" in f for f in fills) == 1 and any("t2.crosstalk" in f for f in fills)
    assert any(line.startswith("check: fly-by: ") for line in lines)
