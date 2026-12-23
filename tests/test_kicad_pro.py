# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Net classes and tuning profiles as a .kicad_pro patch."""

import json
import re
import shutil
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from skewgate.board import load_board
from skewgate.board.kicad_drc import run_drc
from skewgate.board.length import net_lengths
from skewgate.cli import app
from skewgate.constraints import constraints_from_data, load_constraints
from skewgate.constraints.kicad_pro import PATCH_FORMAT, apply_patch, build_patch, patch_project
from skewgate.sim.outer_speed import SolvedDelays

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "tests" / "data"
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


def _rows(project: dict[str, Any]) -> dict[str, dict[str, Any]]:
    rows = project.get("tuning_profiles", {}).get("tuning_profiles_impedance_geometric", [])
    return {r["profile_name"]: r for r in rows}


def _profile_of(project: dict[str, Any], name: str) -> str | None:
    return next(c for c in project["net_settings"]["classes"] if c["name"] == name).get("tuning_profile")


def _patch(**extra: Any) -> dict[str, Any]:
    c = constraints_from_data(
        {
            "net_classes": [
                {"name": "DDR", "nets": ["DDR_*"], "track_width": "0.1 mm", "source": SRC},
                {"name": "CK", "nets": ["DDR_CK_[PN]"], "source": SRC, "diff_pair_width": "0.1 mm"}
                | {"diff_pair_gap": "0.15 mm"},
            ],
            **extra,
        }
    )
    return build_patch(c, load_board(DATA / "four_layer.kicad_pcb"))


def test_profiles_in_the_kicad_format() -> None:
    target = {"name": "se", "layers": ["*"], "net_classes": ["DDR"], "target": "40 ohm", "tolerance": "10 %"}
    out, diff = patch_project({}, _patch(impedance=[{**target, "source": SRC}]))
    rows = _rows(out)
    assert set(rows) == {"skewgate DDR", "skewgate CK (pair)"}
    assert _profile_of(out, "DDR") == "skewgate DDR" and _profile_of(out, "CK") == "skewgate CK (pair)"
    ddr, ck = rows["skewgate DDR"], rows["skewgate CK (pair)"]
    assert (ddr["type"], ddr["target_impedance"], ddr["enable_time_domain_tuning"]) == (0, 40.0, True)
    assert (ck["type"], ck["target_impedance"]) == (1, 0.0)  # no target names the class
    top, inner = ddr["layer_entries"][0], ddr["layer_entries"][1]
    assert (top["signal_layer"], top["top_reference_layer"]) == ("F.Cu", "UNDEFINED")
    assert (inner["top_reference_layer"], inner["bottom_reference_layer"]) == ("F.Cu", "In2.Cu")
    assert (inner["width"], inner["diff_pair_gap"]) == (100_000, 0)  # nm
    assert inner["delay"] == pytest.approx(7_128_500, rel=1e-4)  # as/mm, see test_patch_content
    assert ck["layer_entries"][0]["diff_pair_gap"] == 150_000
    assert any(line.startswith("+ tuning profile skewgate DDR: width 0.1 mm") for line in diff)


def test_profiles_of_the_user_stay() -> None:
    own = {"profile_name": "MINE", "type": 0, "layer_entries": []}
    ours = {"profile_name": "skewgate DDR", "type": 0, "via_overrides": ["kept"], "layer_entries": []}
    project = {
        "net_settings": {
            "classes": [{"name": "Default", "tuning_profile": "MINE"}, {"name": "CK", "tuning_profile": "MINE"}],
            "meta": {"version": 5},
        },
        "tuning_profiles": {"meta": {"version": 0}, "tuning_profiles_impedance_geometric": [own, ours]},
    }
    out, diff = patch_project(project, _patch())
    rows = _rows(out)
    assert rows["MINE"] == own and set(rows) == {"MINE", "skewgate DDR"}
    assert _profile_of(out, "CK") == "MINE" and any("the class keeps its own profile MINE" in x for x in diff)
    assert _profile_of(out, "DDR") == "skewgate DDR"  # a new class does not inherit Default's profile
    assert rows["skewgate DDR"]["via_overrides"] == ["kept"] and len(rows["skewgate DDR"]["layer_entries"]) == 4
    assert any(x.startswith("~ tuning profile skewgate DDR") for x in diff)


def test_profiles_not_written_where_kicad_would_go_wrong() -> None:
    old = {"net_settings": {"classes": [], "meta": {"version": 4}}}
    out, diff = patch_project(old, _patch())
    assert "tuning_profiles" not in out and any("last saved before KiCad 10" in x for x in diff)
    patch = _patch()
    for prof in patch["tuning_profiles"]:
        prof["ps_per_mm"]["In1.Cu"] = None
    out, diff = patch_project({}, patch)
    assert not _rows(out) and any("KiCad counts a missing one as 0 ps" in x for x in diff)
    # one class with single and pair values: KiCad has one profile per class
    out, diff = patch_project({}, build_patch(load_constraints(FULL), load_board(DATA / "four_layer.kicad_pcb")))
    assert set(_rows(out)) == {"skewgate DDR"} and any("give pairs their own class" in x for x in diff)


def test_new_classes_get_priorities() -> None:
    project = {"net_settings": {"classes": [{"name": "Default", "priority": 2147483647}, {"name": "A", "priority": 0}]}}
    out, diff = patch_project(project, _patch())
    prio = {c["name"]: c["priority"] for c in out["net_settings"]["classes"]}
    assert prio == {"CK": 0, "DDR": 1, "A": 2, "Default": 2147483647}  # DDR_CK_P is more specific than DDR_*
    assert "+ class priority CK > DDR > 1 existing classes" in diff
    assert patch_project(out, _patch()) == (out, [])


def _measured(board: Path, nets: str) -> dict[str, float]:
    """Delays KiCad's DRC prints for a rule in ps that every net breaks."""
    rule = f'(rule "L"\n  (constraint length (max 0.1ps))\n  (condition "A.NetName == \'{nets}\'"))\n'
    board.with_suffix(".kicad_dru").write_text("(version 1)\n" + rule)
    got: dict[str, float] = {}
    for v in run_drc(board).violations:
        m = re.search(r"actual ([\d.]+) ps", v.description)
        if v.type == "length_out_of_range" and m and v.items[0].net:
            got[v.items[0].net] = float(m.group(1))
    return got


@pytest.mark.kicad
@pytest.mark.parametrize(
    ("folder", "stem", "nets", "count", "width"),
    [
        ("tests/data", "four_layer", "DDR_DQ0", 1, "0.127 mm"),
        ("boards/artix-dc-scm", "artix-dc-scm", "DDR3_DQ*", 20, "0.1 mm"),
    ],
)
def test_rules_in_ps_act_only_after_the_patch(
    tmp_path: Path, folder: str, stem: str, nets: str, count: int, width: str
) -> None:
    source = ROOT / folder / f"{stem}.kicad_pcb"
    if not source.is_file():
        pytest.skip(f"{source.name} missing; run bash scripts/fetch_boards.sh")
    copy, project = tmp_path / source.name, tmp_path / f"{stem}.kicad_pro"
    shutil.copy(source, copy)
    data = json.loads(source.with_suffix(".kicad_pro").read_text())
    data["net_settings"]["meta"] = {"version": 5}  # as after one save in KiCad 10
    project.write_text(json.dumps(data))
    assert _measured(copy, nets) == {}  # silent without a profile
    board = load_board(copy)
    entry = {"name": "T", "nets": [nets], "track_width": width, "source": SRC}
    apply_patch(project, build_patch(constraints_from_data({"net_classes": [entry]}), board))
    kicad = _measured(copy, nets)
    ours = {n.net: n.delay_ps for n in net_lengths(board, sorted(kicad), delays=SolvedDelays(board, None))}
    assert len(kicad) == count
    for net, ps in kicad.items():
        assert ps == pytest.approx(ours[net], abs=0.3), net  # largest difference seen: 0.21 ps of 167 ps


@pytest.mark.kicad
def test_kicad_takes_the_class_of_the_most_specific_pattern(tmp_path: Path) -> None:
    """ZZ (exact name) and AA (DDR_*) both match DDR_DQ0; with equal priorities KiCad took AA, the first by name."""
    board = tmp_path / "four_layer.kicad_pcb"
    shutil.copy(DATA / "four_layer.kicad_pcb", board)
    entries = [("AA", "DDR_*"), ("ZZ", "DDR_DQ0")]
    classes = [{"name": n, "nets": [g], "track_width": "0.127 mm", "source": SRC} for n, g in entries]
    patch = build_patch(constraints_from_data({"net_classes": classes}), load_board(board))
    slow = next(p for p in patch["tuning_profiles"] if p["name"] == "ZZ")
    slow["ps_per_mm"] = {layer: 20.0 for layer in slow["ps_per_mm"]}
    project, _ = patch_project({"net_settings": {"classes": [{"name": "Default"}]}}, patch)
    board.with_suffix(".kicad_pro").write_text(json.dumps(project))
    assert _measured(board, "DDR_DQ0")["DDR_DQ0"] > 500  # about 205 ps with the speeds of AA
