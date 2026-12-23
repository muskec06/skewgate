# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Skew against a strobe and pair skew as KiCad rules (phase-33/03, D-166)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from skewgate.board import load_board
from skewgate.board.kicad_drc import run_drc
from skewgate.checks.t1.kicad_skew import skew_sets
from skewgate.cli import app
from skewgate.constraints import constraints_from_data, load_constraints
from skewgate.constraints.altium_rul import emit_altium_rul
from skewgate.constraints.kicad_dru import SILENT, emit_kicad_dru
from skewgate.constraints.kicad_pro import build_patch, patch_project, untimed_nets
from skewgate.pipeline import run_board
from tests.fixtures.boards import BUS_X, PITCH
from tests.fixtures.builder import BoardBuilder

SRC = {"document": "test doc", "revision": "A", "section": "1"}
LANE = {"name": "LANE", "nets": ["DQ[0-9]"], "relative_to": "DQS", "max_skew": "5 ps", "source": SRC}
PAIR = {"name": "PAIR", "nets": ["DQS_*"], "pairs": True, "max_pair_skew": "2 ps", "source": SRC}
CLASS = {"name": "DDR", "nets": ["DQ*"], "track_width": "0.127 mm", "source": SRC}


def _lane(tmp_path: Path, extra: dict[str, float], pair: str = "PN", third_pad: str = "") -> Path:
    """DQ0..DQ3 and the DQS pair, 30 mm on F.Cu; `extra` adds mm (1 mm is about 5.8 ps)."""
    b = BoardBuilder(planes=("In1.Cu",))
    nets = ["DQ0", "DQ1", "DQ2", "DQ3", f"DQS_{pair[0]}", f"DQS_{pair[1]}"]
    for i, net in enumerate(nets):
        y, h = i * 2 * PITCH, extra.get(net, 0.0) / 2
        b.pad("U1", str(i), net, (0, y)).pad("U2", str(i), net, (BUS_X, y))
        b.track(net, [(0, y), (10, y), (10, y + h), (11, y + h), (11, y), (BUS_X, y)] if h else [(0, y), (BUS_X, y)])
        if net == third_pad:
            b.pad("R1", "1", net, (20, y))
    b.zone("GND", "In1.Cu", [(-2, -4), (BUS_X + 2, -4), (BUS_X + 2, 14), (-2, 14)])
    return b.write(tmp_path / "lane.kicad_pcb")


def _emit(board: Path, *groups: dict[str, Any], **more: Any) -> str:
    c = constraints_from_data({"groups": list(groups), **more})
    return emit_kicad_dru(c, board.name, skew_sets(load_board(board), c))


def _rules(text: str) -> list[str]:
    return re.findall(r'^\(rule "(.*)"$', text, re.M)


def test_one_skew_rule_per_net(tmp_path: Path) -> None:
    board = _lane(tmp_path, {})
    text = _emit(board, LANE, PAIR)
    assert _rules(text) == ["group LANE skew to DQS"]  # KiCad would apply only the last rule to DQS
    assert "A.NetName == 'DQ9' || A.NetName == 'DQS_N' || A.NetName == 'DQS_P'" in text
    assert "# group PAIR: pair skew 2 ps: DQS_N is in the skew rule of group LANE, KiCad applies one per net" in text
    alone = _emit(board, PAIR)
    assert _rules(alone) == ["group PAIR pair skew"] and "(constraint skew (within_diff_pairs) (max 2ps))" in alone
    window = {"name": "ALL", "nets": ["DQ*"], "max_skew": "9 ps", "source": SRC}
    assert _rules(_emit(board, window, LANE)) == ["group LANE skew to DQS"]


def test_no_rule_where_kicad_measures_something_else(tmp_path: Path) -> None:
    ends = {"endpoints": {"*": ["U1", "U2"]}}
    c = constraints_from_data({"groups": [LANE]})
    assert "skew 5 ps relative to DQS: needs the board" in emit_kicad_dru(c)
    text = _emit(_lane(tmp_path, {}, "TC"), PAIR)
    assert not _rules(text) and "KiCad knows pairs by P/N or +/-" in text
    board = _lane(tmp_path, {}, third_pad="DQ1")
    c = constraints_from_data({"groups": [LANE], **ends})
    text = emit_kicad_dru(c, board.name, skew_sets(load_board(board), c))
    assert not _rules(text) and "DQ1 has 3 pads, KiCad measures the whole net" in text


def _package(tmp_path: Path, table: str | None) -> tuple[Path, Path]:
    """LANE and a delay window with a package_delays file for U1 (absent when `table` is None)."""
    if table is not None:
        (tmp_path / "pkg.csv").write_text(table)
    window = {"name": "WIN", "nets": ["DQ[0-3]"], "min_delay": "100 ps", "max_delay": "200 ps", "source": SRC}
    far = {"name": "FAR", "nets": ["ZZ*"], "max_delay": "200 ps", "source": SRC}
    fpga = {"name": "F", "refdes": "U1", "family": "artix7", "package_delays": "pkg.csv", "source": SRC}
    limits = tmp_path / "constraints.yaml"
    limits.write_text(json.dumps({"version": 1, "groups": [LANE, window, far], "fpga": [fpga]}))
    return limits, _lane(tmp_path, {})


def test_missing_package_file_writes_no_rule(tmp_path: Path) -> None:
    """D-169: without the file the rule would hold the routed delay alone against the limit."""
    limits, board = _package(tmp_path, None)
    out = tmp_path / "x.kicad_dru"
    args = ["constraints", "emit-kicad", str(limits), "--out", str(out), "--force"]
    res = CliRunner().invoke(app, [*args, "--board", str(board)])
    text = out.read_text()
    assert res.exit_code == 0 and "package delay file pkg.csv does not exist, so limits on nets of" in res.output
    assert _rules(text) == ["group FAR delay"]  # no net at the FPGA
    assert "# group LANE: skew 5 ps relative to DQS: the package delay file pkg.csv does not exist" in text
    assert "# group WIN: delay min 100 ps, max 200 ps: the package delay file pkg.csv does not exist" in text
    assert "package delay file pkg.csv does not exist" in CliRunner().invoke(app, args).output  # without a board too

    args = ["constraints", "emit-altium", str(limits), "--out", str(out), "--force", "--ps-per-mm", "6"]
    res = CliRunner().invoke(app, [*args, "--board", str(board)])
    text = out.read_text()
    assert res.exit_code == 0 and "package delay file pkg.csv does not exist" in res.output
    assert text.count("RULEKIND=") == 1 and "NAME=FAR length" in text
    assert "; not written: group LANE: skew 5 ps: the package delay file pkg.csv does not exist" in text


def test_package_delay_off_the_pads(tmp_path: Path) -> None:
    limits, board = _package(tmp_path, "\n".join(f"{i},10,10" for i in range(6)) + "\n")
    c = load_constraints(limits)
    sets = skew_sets(load_board(board), c)
    text = emit_kicad_dru(c, board.name, sets)
    assert _rules(text) == ["group FAR delay"]
    assert "# group WIN: delay min 100 ps, max 200 ps: the package delay of DQ0 is not on its pad" in text
    assert emit_altium_rul(c, 6.0, board.name, sets).count("RULEKIND=") == 1
    limits, board = _package(tmp_path, "\n".join(f"{i},0,0" for i in range(6)) + "\n")  # nothing to miss
    c = load_constraints(limits)
    assert len(_rules(emit_kicad_dru(c, board.name, skew_sets(load_board(board), c)))) == 3


CASES = [
    ({}, [LANE], set[str]()),
    ({"DQ2": 2.0}, [LANE], {"DQ2"}),  # too long: KiCad names the shorter nets, the strobe among them
    ({"DQ0": 2.0, "DQ1": 2.0, "DQ3": 2.0, "DQS_P": 2.0, "DQS_N": 2.0}, [LANE], {"DQ2"}),  # too short
    ({"DQS_P": 0.1}, [PAIR], set[str]()),
    ({"DQS_P": 1.0}, [PAIR], {"DQS_P"}),
]


@pytest.mark.kicad
@pytest.mark.parametrize(("extra", "groups", "expected"), CASES)
def test_kicad_never_silent_on_a_skew_finding(
    tmp_path: Path, extra: dict[str, float], groups: list[dict[str, Any]], expected: set[str]
) -> None:
    path = _lane(tmp_path, extra)
    board = load_board(path)
    limits = tmp_path / "constraints.yaml"
    limits.write_text(json.dumps({"version": 1, "groups": groups, "net_classes": [CLASS]}))  # JSON is YAML
    c = load_constraints(limits)
    ours = {
        f.subject for f in run_board(board, path.name, 1, limits).findings if f.rule_id in ("t1.skew", "t1.pair_skew")
    }
    assert ours == expected
    project, _ = patch_project({}, build_patch(c, board))
    path.with_suffix(".kicad_pro").write_text(json.dumps(project))
    untimed = untimed_nets(project, (n.name for n in board.nets))
    text = emit_kicad_dru(c, path.name, skew_sets(board, c), untimed)
    assert untimed == {"GND"} and SILENT not in text
    path.with_suffix(".kicad_dru").write_text(text)
    kicad = [v for v in run_drc(path).violations if v.type == "skew_out_of_range"]
    assert bool(kicad) == bool(expected)
    named = {i.net for v in kicad for i in v.items} | {
        n for v in kicad for n in re.findall(r"from (\S+)\)", v.description)
    }
    assert expected <= named  # the net itself, or the target KiCad compares with


def _project(*classes: str, profile: str = "P", timed: bool = True) -> dict[str, Any]:
    return {
        "net_settings": {
            "classes": [{"name": "Default"}, *({"name": c, "tuning_profile": profile} for c in classes)],
            "netclass_patterns": [
                {"netclass": "A", "pattern": "/x/DQ?"},
                {"netclass": "B", "pattern": "/x/DQS_[PN]"},
                {"netclass": "C", "pattern": "(broken*"},
            ],
            "netclass_assignments": {"/x/CK": ["B"], "/x/ODD": "A"},
        },
        "tuning_profiles": {
            "tuning_profiles_impedance_geometric": [{"profile_name": "P", "enable_time_domain_tuning": timed}]
        },
    }


def test_nets_without_a_tuning_profile() -> None:
    nets = {"/x/DQ1", "/x/DQS_P", "/x/CK", "/x/ODD", "/x/DQ10", "(broken1"}
    assert untimed_nets(_project("A", "B", "C"), nets) == {"/x/DQ10"}
    assert untimed_nets(_project("A"), nets) == nets - {"/x/DQ1", "/x/ODD"}
    for silent in ({}, _project("A", "B", "C", profile="gone"), _project("A", "B", "C", timed=False)):
        assert untimed_nets(silent, nets) == nets
    by_default = _project("A")
    by_default["net_settings"]["classes"][0]["tuning_profile"] = "P"
    assert untimed_nets(by_default, nets) == set()  # KiCad falls back to the profile of Default
    by_default["net_settings"]["classes"][1]["tuning_profile"] = "gone"
    assert untimed_nets(by_default, nets) == {"/x/DQ1", "/x/ODD"}


def _emitted(path: Path) -> tuple[str, str]:
    """(output, rules) of `emit-kicad --board` for the lane."""
    limits, rules = path.parent / "c.yaml", path.with_suffix(".kicad_dru")
    limits.write_text(json.dumps({"version": 1, "groups": [LANE], "net_classes": [CLASS]}))
    args = ["constraints", "emit-kicad", str(limits), "--board", str(path), "--out", str(rules), "--force"]
    res = CliRunner().invoke(app, args)
    assert res.exit_code == 0, res.output
    return res.output, rules.read_text()


def _with_profile(path: Path) -> None:
    project, _ = patch_project({}, build_patch(load_constraints(path.parent / "c.yaml"), load_board(path)))
    path.with_suffix(".kicad_pro").write_text(json.dumps(project))


def test_emit_warns_where_kicad_stays_silent(tmp_path: Path) -> None:
    path = _lane(tmp_path, {})
    output, text = _emitted(path)
    assert "KiCad stays silent on nets of 1 rules in ps: lane.kicad_pro (no such file)" in output
    assert f"{SILENT} the next rule to 6 of 6 nets, and does not say so: no tuning profile (DQ0, DQ1, DQ2, ...)" in text
    _with_profile(path)
    output, text = _emitted(path)
    assert "warning" not in output and SILENT not in text


@pytest.mark.kicad
def test_the_warning_tells_what_kicad_does(tmp_path: Path) -> None:
    """DQ2 is 2 mm too long: KiCad reports nothing exactly where emit-kicad warns; a limit in mm it compares."""
    path = _lane(tmp_path, {"DQ2": 2.0})

    def reports() -> bool:
        return any(v.type == "skew_out_of_range" for v in run_drc(path).violations)

    output, text = _emitted(path)
    assert "KiCad stays silent" in output and not reports()
    path.with_suffix(".kicad_dru").write_text(text.replace("(max 5ps)", "(max 0.5mm)"))
    assert reports()
    _with_profile(path)
    assert "KiCad stays silent" not in _emitted(path)[0] and reports()
