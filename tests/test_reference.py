# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Tier 2: layer roles and reference-plane gaps; tier-2 fixture expectations."""

from pathlib import Path
from typing import Any

import pytest

from skewgate.checks.registry import CheckResult
from skewgate.checks.t2.reference import layer_role, reference_plane
from skewgate.constraints import Constraints, constraints_from_data, load_constraints
from skewgate.pipeline import run_pipeline
from tests.fixtures.boards import FIXTURES
from tests.fixtures.builder import BoardBuilder
from tests.fixtures.expected import CONSTRAINTS, PLANE, TIER2

SRC = {"document": "test doc", "revision": "A", "section": "1"}


def _c(**data: Any) -> Constraints:
    return constraints_from_data(data)


def test_plane_split() -> None:
    result = reference_plane(FIXTURES["plane_split"]().build(), load_constraints(PLANE))
    assert isinstance(result, CheckResult)
    (f,) = result.findings
    assert (f.subject, f.layer, f.unit, f.limit) == ("CLK", "F.Cu", "mm", 0.0)
    assert f.x == pytest.approx(14.5) and f.y == 0.0 and f.measured == pytest.approx(1.0)
    assert "fills and antipads not modelled" in (result.note or "")


def test_inner_layer_uses_either_neighbour() -> None:
    b = BoardBuilder(copper=6).track("S", [(0, 0), (10, 0)], layer="In2.Cu")
    b.zone("GND", "In1.Cu", [(-1, -1), (5, -1), (5, 1), (-1, 1)])
    b.zone("GND", "In3.Cu", [(4, -1), (11, -1), (11, 1), (4, 1)])
    c = _c(groups=[{"name": "G", "nets": ["S"], "reference": ["GND"]}])
    result = reference_plane(b.build(), c)
    assert isinstance(result, CheckResult) and result.findings == []
    b2 = BoardBuilder(copper=6).track("S", [(0, 0), (10, 0)], layer="In2.Cu")
    b2.zone("GND", "In4.Cu", [(-1, -1), (11, -1), (11, 1), (-1, 1)])  # not adjacent to In2.Cu
    result2 = reference_plane(b2.build(), c)
    assert isinstance(result2, CheckResult) and result2.findings[0].measured == pytest.approx(10.0)


def test_layer_role() -> None:
    b = BoardBuilder().track("X", [(0, 0), (3, 0)], layer="In1.Cu").track("GND", [(0, 1), (9, 1)], layer="In1.Cu")
    b.track("Y", [(0, 2), (1, 2)], layer="In1.Cu")
    role = {"name": "In1.Cu", "role": "plane", "nets": ["GND"], "max_escape": "2 mm", "source": SRC}
    (f,) = layer_role(b.build(), _c(layers=[role]))
    assert (f.subject, f.layer, f.measured, f.limit, f.source) == ("X", "In1.Cu", 3.0, 2.0, "test doc A, 1")
    strict = {k: v for k, v in role.items() if k != "max_escape"}
    assert sorted(f.subject for f in layer_role(b.build(), _c(layers=[strict]))) == ["X", "Y"]


@pytest.mark.parametrize("name", sorted(FIXTURES))
def test_tier2_expectations(name: str, tmp_path: Path) -> None:
    path = FIXTURES[name]().write(tmp_path / f"{name}.kicad_pcb")
    report = run_pipeline(path, 2, CONSTRAINTS[name])
    assert not [r for r in report.checks if r.status == "failed"]
    got = sorted({(f.rule_id, f.subject) for f in report.findings if f.rule_id[:3] in ("t1.", "t2.")})
    assert got == sorted(TIER2[name])
