# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Decoupling capacitor count and distance."""

from pathlib import Path

import pytest

from skewgate.board import load_board
from skewgate.checks.registry import CheckResult, SkipCheck
from skewgate.checks.t2.decoupling import capacitors, decoupling
from skewgate.constraints import Constraints, ConstraintsError, constraints_from_data, load_constraints
from skewgate.constraints.schema import farads
from tests.fixtures.boards import FIXTURES
from tests.fixtures.expected import DECOUPLING


@pytest.mark.parametrize(
    ("text", "value"),
    [("100nF", 1e-7), ("0.1u", 1e-7), ("4u7", 4.7e-6), ("1 uF 16V", 1e-6), ("22p", 22e-12), ("47k", None)],
)
def test_farads(text: str, value: float | None) -> None:
    assert farads(text) == (pytest.approx(value) if value else None)


def test_value_round_trip(tmp_path: Path) -> None:
    path = FIXTURES["decoupling"]().write(tmp_path / "d.kicad_pcb")
    values = {fp.refdes: fp.value for fp in load_board(path).footprints}
    assert values["C3"] == "0.1uF" and values["U1"] == ""


def test_capacitors_assigned_to_nearest_device() -> None:
    board = FIXTURES["decoupling"]().build()
    rule = load_constraints(DECOUPLING).spec.decoupling[0]
    caps = capacitors(board, rule, "VCC")
    assert [(c.refdes, c.device, c.distance) for c in caps] == [
        ("C1", "U1", 2.0),
        ("C2", "U1", 2.0),
        ("C3", "U2", 2.0),
        ("C4", "U2", 15.0),
    ]


def test_check() -> None:
    board = FIXTURES["decoupling"]().build()
    res = decoupling(board, load_constraints(DECOUPLING))
    assert isinstance(res, CheckResult)
    assert [(f.subject, f.measured, f.limit, f.unit) for f in res.findings] == [
        ("C4 VCC", 15.0, 5.0, "mm"),
        ("U2 VCC", 1.0, 2.0, "count"),
    ]
    with pytest.raises(SkipCheck):
        decoupling(board, Constraints())


def test_rule_needs_source() -> None:
    with pytest.raises(ConstraintsError):
        constraints_from_data({"version": 1, "decoupling": [{"name": "X", "device": "U1", "nets": ["VCC"]}]})
