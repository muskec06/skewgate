# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Tier 2: layer roles and reference-plane gaps; tier-2 fixture expectations."""

import math
from pathlib import Path
from typing import Any

import pytest

from skewgate.board.model import Arc, Board, Fill, Point
from skewgate.checks.registry import CheckResult
from skewgate.checks.t2.reference import layer_role, reference_plane
from skewgate.constraints import Constraints, constraints_from_data, load_constraints
from skewgate.pipeline import run_pipeline
from skewgate.report.causes import causes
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
    assert f.x == pytest.approx(15.0, abs=0.11) and f.y == 0.0 and f.measured == pytest.approx(1.0)
    assert "antipads and slots not seen" in (result.note or "")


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


ROUND = [(0.5 * math.cos(math.pi * k / 24), 0.5 * math.sin(math.pi * k / 24)) for k in range(48)]


def _holed(*holes: tuple[float, float], stretch: float = 0.0) -> Board:
    """S on F.Cu from its via at (0, 0) to (20, 0) over a filled GND plane with a 1 mm clearance hole at each place;
    `stretch` pulls the holes of `holes` long, as a row of them that run into each other."""
    b = BoardBuilder().track("S", [(0, 0), (12, 0), (20, 0)]).via("S", (0, 0)).via("X", (30, 0))
    b.zone("GND", "In1.Cu", [(-5, -5), (35, -5), (35, 5), (-5, 5)])
    ring = [(-5.0, -5.0), (35.0, -5.0), (35.0, 5.0)]
    for x, y in sorted(((0.0, 0.0), (30.0, 0.0), *holes), reverse=True):  # each joined to the upper edge by a slit
        pull = stretch if (x, y) in holes else 0.0
        turned = ROUND[12:] + ROUND[:13]
        ring += [(x, 5.0), *((x + dx + math.copysign(pull, dx), y + dy) for dx, dy in turned), (x, 5.0)]
    ring.append((-5.0, 5.0))
    board = b.build()
    fill = Fill(layer="In1.Cu", xy=tuple(v for p in ring for v in p))
    return board.model_copy(update={"zones": (board.zones[0].model_copy(update={"fills": (fill,)}),)})


def _measured(board: Board) -> list[tuple[str, float]]:
    result = reference_plane(board, _c(groups=[{"name": "G", "nets": ["S"], "reference": ["GND"]}]))
    assert isinstance(result, CheckResult)
    assert "as filled" in (result.note or "")
    return [(f.severity.value, f.measured or 0.0) for f in result.findings]


def test_the_void_around_the_nets_own_via_is_no_gap() -> None:
    assert _measured(_holed()) == []


def test_one_clearance_hole_is_a_warning_and_a_row_of_them_an_error() -> None:
    ((severity, length),) = _measured(_holed((6.0, 0.3)))  # the track cuts it 0.3 mm off its centre: 0.8 mm
    assert severity == "warning" and length == pytest.approx(0.8, abs=0.11)
    # over the joint of two track pieces at x = 12
    ((severity, length),) = _measured(_holed((12.0, 0.0), stretch=0.8))
    assert severity == "error" and length == pytest.approx(2.6, abs=0.11)


def test_arcs_are_followed() -> None:
    b = BoardBuilder()
    b.zone("GND", "In1.Cu", [(-10, -10), (10, -10), (10, 0), (-10, 0)])
    board = b.net("S").build()
    p = [Point(x=x, y=y) for x, y in ((5.0, 0.0), (0.0, 5.0), (-5.0, 0.0))]
    for start, mid, end in (p, reversed(p)):
        arc = Arc(start=start, mid=mid, end=end, width=0.1, layer="F.Cu", net="S")
        result = reference_plane(
            board.model_copy(update={"arcs": (arc,)}), _c(groups=[{"name": "G", "nets": ["S"], "reference": ["GND"]}])
        )
        assert isinstance(result, CheckResult)
        assert result.findings[0].measured == pytest.approx(math.pi * 5, abs=0.11)
        assert (result.findings[0].x, result.findings[0].y) == (pytest.approx(0, abs=0.1), pytest.approx(5, abs=0.1))


def test_the_finding_names_the_copper_in_the_gap() -> None:
    """phase-44/01: a supply plane in the gap needs another fix than a slot."""
    b = BoardBuilder(copper=4).track("S", [(0, 0), (20, 0)])
    b.zone("GND", "In1.Cu", [(-1, -1), (10, -1), (10, 1), (-1, 1)])
    c = _c(groups=[{"name": "G", "nets": ["S"], "reference": ["GND"]}])
    for supply in (False, True):
        if supply:
            b.zone("VCC", "In1.Cu", [(10, -1), (21, -1), (21, 1), (10, 1)])
        result = reference_plane(b.build(), c)
        assert isinstance(result, CheckResult)
        (f,) = result.findings
        assert f.message.endswith("there In1.Cu has VCC" if supply else "there In1.Cu has no copper")
        assert f.over == (("VCC",) if supply else ())
        (cause,) = causes((f,))
        assert cause.text().endswith("1 over VCC" if supply else "1 over no copper")
