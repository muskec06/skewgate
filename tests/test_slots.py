# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Slots between clearance holes, named with the clearance that closes them (phase-46/01)."""

from __future__ import annotations

import pytest

from skewgate.board.model import Board, Fill
from skewgate.checks.registry import CheckResult
from skewgate.checks.t2.reference import reference_plane
from skewgate.report.causes import causes
from skewgate.report.model import Finding
from tests.fixtures.builder import BoardBuilder
from tests.test_reference import _c  # pyright: ignore[reportPrivateUsage]


def _board(*openings: tuple[float, float], min_thickness: float | None = 0.1) -> Board:
    """S on F.Cu between vias A and B, 0.8 mm apart with 0.45 mm copper, over a GND plane open from x0 to x1 at each of
    `openings`, 0.35 mm to each side: 0.125 mm of clearance around the vias."""
    b = BoardBuilder().track("S", [(10.4, -4), (10.4, 0), (10.4, 4)]).via("A", (10, 0)).via("B", (10.8, 0))
    b.via("A", (2, 0)).via("B", (18, 0))
    b.zone("GND", "In1.Cu", [(-5, -5), (25, -5), (25, 5), (-5, 5)])
    ring = [(-5.0, -5.0), (25.0, -5.0), (25.0, 5.0)]
    for x0, x1 in sorted(((1.65, 2.35), (17.65, 18.35), *openings), reverse=True):
        x, y, cut = (x0 + x1) / 2, 0.35, 0.145  # rounded ends: half an octagon around each via
        ring += [(x, 5.0), (x, y), (x1 - cut, y), (x1, cut), (x1, -cut), (x1 - cut, -y)]
        ring += [(x0 + cut, -y), (x0, -cut), (x0, cut), (x0 + cut, y), (x, y), (x, 5.0)]
    ring.append((-5.0, 5.0))
    board = b.build()
    fill = Fill(layer="In1.Cu", xy=tuple(v for p in ring for v in p))
    zone = board.zones[0].model_copy(update={"fills": (fill,), "min_thickness": min_thickness})
    return board.model_copy(update={"zones": (zone,)})


def _found(board: Board) -> list[Finding]:
    result = reference_plane(board, _c(groups=[{"name": "G", "nets": ["S"], "reference": ["GND"]}]))
    assert isinstance(result, CheckResult)
    return result.findings


def test_a_slot_names_its_vias_and_the_clearance() -> None:
    (f,) = _found(_board((9.65, 11.15), min_thickness=0.15))
    assert f.measured == pytest.approx(0.7, abs=0.1)
    assert "clearance holes of A and B leave no copper between them (0.80 mm apart" in f.message
    assert f.change is not None
    assert (f.change.action, f.change.mm) == ("clearance", 0.1)  # (0.8 - 0.45 - 0.15) / 2
    assert "with the holes 0.85 mm apart (zone width 0.15 mm or more)" in f.message
    assert (
        causes((f,))[0]
        .text()
        .endswith("1 slot between clearance holes, copper stays at a clearance of 0.100 mm or less")
    )


def test_no_clearance_closes_holes_that_are_too_near() -> None:
    (f,) = _found(_board((9.65, 11.15), min_thickness=0.4))
    assert f.change is None and "it stays with the holes 1.10 mm apart" in f.message


def test_two_holes_with_copper_between_them_are_no_slot() -> None:
    assert _found(_board((9.65, 10.35), (10.45, 11.15))) == []
    (f,) = _found(_board((9.65, 11.15), min_thickness=0.1))  # wide enough for copper: something else took it away
    assert f.change is None and "leave no copper" not in f.message
