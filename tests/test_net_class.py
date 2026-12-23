# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Which net class a net gets when several match (phase-34/01, D-169)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from skewgate.board import load_board
from skewgate.board.kicad_drc import run_drc
from skewgate.constraints import constraints_from_data
from skewgate.constraints.kicad_pro import apply_patch, build_patch
from tests.fixtures.builder import BoardBuilder


def _class(name: str, clearance: float, priority: int | None = None) -> dict[str, Any]:
    entry = {"name": name, "clearance": clearance, "track_width": 0.2, "via_diameter": 0.6, "via_drill": 0.3}
    return entry if priority is None else {**entry, "priority": priority}


def _board(tmp_path: Path, classes: list[dict[str, Any]], more: dict[str, Any], version: int | None = 5) -> Path:
    b = BoardBuilder(planes=("In1.Cu",))
    b.track("N1", [(0, 0), (10, 0)]).track("Z", [(0, 0.25), (10, 0.25)])  # closer than any class but Default allows
    settings = {"classes": [_class("Default", 0.05, 2147483647), *classes], **more}
    if version is not None:
        settings["meta"] = {"version": version}
    path = b.write(tmp_path / "b.kicad_pcb")
    path.with_suffix(".kicad_pro").write_text(json.dumps({"meta": {"version": 3}, "net_settings": settings}))
    return path


A, B = _class("A", 0.3), _class("B", 0.4)
A0, A1, B0, B1 = _class("A", 0.3, 0), _class("A", 0.3, 1), _class("B", 0.4, 0), _class("B", 0.4, 1)
ON_A, ON_B = {"netclass": "A", "pattern": "N*"}, {"netclass": "B", "pattern": "N1"}
CASES: dict[str, tuple[list[dict[str, Any]], dict[str, Any], int | None, str]] = {
    "lowest priority": ([A1, B0], {"netclass_patterns": [ON_A, ON_B]}, 5, "B"),
    "equal: first by name": ([B0, A0], {"netclass_patterns": [ON_B, ON_A]}, 5, "A"),
    "no priority is before 0": ([B, A0], {"netclass_patterns": [ON_A, ON_B]}, 5, "B"),
    "no version": ([B, A], {"netclass_patterns": [ON_B, ON_A]}, None, "A"),
    "old project: order of the list": ([B, A], {"netclass_patterns": [ON_A, ON_B]}, 3, "B"),
    "old project: not the priority": (
        [A1, B0],
        {"netclass_patterns": [ON_B]} | {"netclass_assignments": {"N1": "A"}},
        3,
        "A",
    ),
    "assignment and pattern": ([A1, B0], {"netclass_patterns": [ON_B], "netclass_assignments": {"N1": ["A"]}}, 5, "B"),
    "two assignments": ([A1, B0], {"netclass_assignments": {"N1": ["A", "B"]}}, 5, "B"),
    "unknown class": ([A1], {"netclass_patterns": [{"netclass": "X", "pattern": "N1"}, ON_A]}, 5, "A"),
    "Default is last": ([A1], {"netclass_patterns": [{"netclass": "Default", "pattern": "N1"}, ON_A]}, 5, "A"),
}


@pytest.mark.parametrize("case", CASES)
def test_class_of_a_net(tmp_path: Path, case: str) -> None:
    classes, more, version, expected = CASES[case]
    nets = {n.name: n.netclass for n in load_board(_board(tmp_path, classes, more, version)).nets}
    assert nets["N1"] == expected and nets["Z"] == "Default"


@pytest.mark.kicad
@pytest.mark.parametrize("case", CASES)
def test_kicad_names_the_same_class(tmp_path: Path, case: str) -> None:
    classes, more, version, expected = CASES[case]
    found = [v.description for v in run_drc(_board(tmp_path, classes, more, version)).violations]
    assert any(f"netclass '{expected}' clearance" in d for d in found)


@pytest.mark.kicad
@pytest.mark.parametrize(("classes", "version"), [([A], 5), ([A0], 5), ([A], 3)])
def test_a_class_we_add_goes_in_front(tmp_path: Path, classes: list[dict[str, Any]], version: int) -> None:
    """`kicad-pro --apply` on a project whose own class matches the net too, with and without a priority."""
    source = {"document": "test doc", "revision": "A", "section": "1"}
    c = constraints_from_data({"net_classes": [{"name": "Z", "nets": ["N1"], "clearance": "0.4 mm", "source": source}]})
    path = _board(tmp_path, classes, {"netclass_patterns": [ON_A]}, version)
    apply_patch(path.with_suffix(".kicad_pro"), build_patch(c, load_board(path)))
    assert next(n.netclass for n in load_board(path).nets if n.name == "N1") == "Z"
    assert any("netclass 'Z' clearance" in v.description for v in run_drc(path).violations)
