# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Net classes and tuning profiles as a .kicad_pro patch."""

import json
import shutil
from pathlib import Path

import pytest
from typer.testing import CliRunner

from skewgate.board import load_board
from skewgate.cli import app
from skewgate.constraints import constraints_from_data, load_constraints
from skewgate.constraints.kicad_pro import PATCH_FORMAT, apply_patch, build_patch, patch_project

DATA = Path(__file__).parent / "data"
FULL = DATA / "constraints_full.yaml"
SRC = {"document": "test doc", "revision": "A", "section": "1"}


@pytest.fixture
def board_copy(tmp_path: Path) -> Path:
    for suffix in (".kicad_pcb", ".kicad_pro"):
        shutil.copy(DATA / f"four_layer{suffix}", tmp_path / f"four_layer{suffix}")
    return tmp_path / "four_layer.kicad_pcb"


def test_patch_content() -> None:
    board = load_board(DATA / "four_layer.kicad_pcb")
    patch = build_patch(load_constraints(FULL), board)
    assert patch["format"] == PATCH_FORMAT and patch["constraints"] == "constraints_full.yaml"
    (ddr,) = patch["net_settings"]["classes"]
    assert ddr == {
        "name": "DDR", "clearance": 0.1, "track_width": 0.1016, "via_diameter": 0.45,
        "via_drill": 0.2, "diff_pair_width": 0.1, "diff_pair_gap": 0.15,
    }  # fmt: skip
    assert patch["net_settings"]["netclass_patterns"] == [{"netclass": "DDR", "pattern": "DDR_*"}]
    prof, pair = patch["tuning_profiles"]
    # In1.Cu: (0.2104*4.4 + 1.065*4.6) / 1.2754 = 4.567 -> sqrt / c = 7.1285 ps/mm
    assert prof["ps_per_mm"]["In1.Cu"] == pytest.approx(7.1285, rel=1e-4)
    assert prof["ps_per_mm"]["F.Cu"] < prof["ps_per_mm"]["In1.Cu"]
    assert "pair_gap_mm" not in prof
    assert (pair["name"], pair["track_width_mm"], pair["pair_gap_mm"]) == ("DDR (pair)", 0.1, 0.15)
    assert pair["ps_per_mm"]["In1.Cu"] == prof["ps_per_mm"]["In1.Cu"]  # same dielectric all round


def test_profiles_equal_the_designers() -> None:
    """The committed zynq7035-som with the mask its designer's calculator used: his 6.188 (single)
    and 5.971 ps/mm (pair) from XC7Z035.kicad_pro (docs/triage/zynq7035-som.md)."""
    path = Path(__file__).resolve().parent.parent / "boards" / "zynq7035-som" / "XC7Z035.kicad_pcb"
    if not path.is_file():
        pytest.skip("XC7Z035.kicad_pcb missing; run bash scripts/fetch_boards.sh")
    pair = {"diff_pair_width": "0.1273 mm", "diff_pair_gap": "0.15 mm"}
    c = constraints_from_data(
        {
            "solder_mask": {"thickness": "0.0254 mm", "source": SRC},
            "net_classes": [
                {"name": "SE40", "nets": ["A*"], "track_width": "0.1493 mm", "source": SRC},
                {"name": "DIFF80", "nets": ["C*"], "source": SRC, **pair},
            ],
        }
    )
    patch = build_patch(c, load_board(path))
    got = {p["name"]: p["ps_per_mm"]["F.Cu"] for p in patch["tuning_profiles"]}
    assert got == {"SE40": pytest.approx(6.188, rel=0.002), "DIFF80 (pair)": pytest.approx(5.971, rel=0.002)}
    _, diff = patch_project({}, patch)
    assert sum("2D solve, mask 0.0254 mm" in line for line in diff) == 1


def test_round_trip_through_reader(board_copy: Path) -> None:
    c = constraints_from_data(
        {
            "net_classes": [
                {"name": "DDR", "nets": ["DDR_*"], "track_width": "0.09 mm", "source": SRC},
                {
                    "name": "ZCLK",
                    "nets": ["DDR_CK_[PN]"],
                    "track_width": "0.2 mm",
                    "clearance": "0.3 mm",
                    "source": SRC,
                },
            ]
        }
    )
    # ZCLK sorts after DDR by name; its exact patterns must still win over DDR_*
    diff = apply_patch(board_copy.with_suffix(".kicad_pro"), build_patch(c, load_board(board_copy)))
    assert "+ class ZCLK: clearance 0.3, track_width 0.2" in diff
    assert "+ pattern DDR_CK_P -> ZCLK" in diff
    assert (board_copy.parent / "four_layer.kicad_pro.bak").is_file()
    board = load_board(board_copy)
    classes = {nc.name: nc for nc in board.net_classes}
    assert classes["DDR"].track_width == 0.09 and classes["ZCLK"].clearance == 0.3
    assert classes["ZCLK"].via_drill == 0.3  # copied from the Default class
    nets = {n.name: n.netclass for n in board.nets}
    assert nets["DDR_CK_P"] == "ZCLK" and nets["DDR_DQ0"] == "DDR" and nets["GND"] == "Default"


def test_patch_is_idempotent_and_pure() -> None:
    project = json.loads((DATA / "four_layer.kicad_pro").read_text())
    patch = build_patch(load_constraints(FULL))
    once, diff = patch_project(project, patch)
    assert project == json.loads((DATA / "four_layer.kicad_pro").read_text())  # input untouched
    twice, diff2 = patch_project(once, patch)
    assert twice == once and diff and not [d for d in diff2 if not d.startswith("  tuning")]
    with pytest.raises(ValueError, match="patch"):
        patch_project(project, {"format": "other"})


def test_cli_dry_run_and_apply(board_copy: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    project = board_copy.with_suffix(".kicad_pro")
    before = project.read_text()
    out = tmp_path / "patch.json"
    dry = runner.invoke(app, ["constraints", "kicad-pro", str(FULL), "--board", str(board_copy), "--out", str(out)])
    assert dry.exit_code == 0, dry.output
    assert "dry run" in dry.output and "~ class DDR: track_width 0.127 -> 0.1016" in dry.output
    assert project.read_text() == before and json.loads(out.read_text())["format"] == PATCH_FORMAT
    done = runner.invoke(app, ["constraints", "kicad-pro", str(FULL), "--board", str(board_copy), "--apply"])
    assert done.exit_code == 0 and "patched" in done.output
    assert {nc.name: nc for nc in load_board(board_copy).net_classes}["DDR"].track_width == 0.1016
