# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""t1.stale_fill: copper laid after the last zone fill (phase-45/01)."""

from __future__ import annotations

import pytest

from skewgate.board.model import Board, Point, Segment, Via
from skewgate.checks.registry import CheckResult, SkipCheck
from skewgate.checks.t1.stale_fill import stale_fill
from tests.test_reference import _c, _holed  # pyright: ignore[reportPrivateUsage]


def _found(board: Board) -> list[tuple[str, str | None, float | None, float | None, float | None]]:
    result = stale_fill(board, _c())
    assert isinstance(result, CheckResult)
    return [(f.subject, f.layer, f.x, f.y, f.measured) for f in result.findings]


def _track(x0: float, x1: float, y: float, net: str, layer: str = "In1.Cu") -> Segment:
    return Segment(start=Point(x=x0, y=y), end=Point(x=x1, y=y), width=0.1, layer=layer, net=net)


def test_vias_in_their_clearance_holes_are_fine() -> None:
    assert _found(_holed()) == []


def test_copper_laid_after_the_fill() -> None:
    board = _holed()
    via = Via(position=Point(x=15.0, y=2.0), size=0.45, drill=0.2, layers=("F.Cu", "B.Cu"), via_type="through", net="N")
    tracks = (
        *board.segments,
        _track(3.0, 6.0, 1.0, "T"),
        _track(3.0, 6.0, 2.0, "GND"),
        _track(3.0, 6.0, 1.0, "T", "B.Cu"),
    )
    stale = board.model_copy(update={"vias": (*board.vias, via), "segments": tracks})
    assert _found(stale) == [
        ("GND", "In1.Cu", 15.0, 2.0, 2.0)
    ]  # the via and one track; own net and other layer are fine


def test_without_fills_it_is_skipped() -> None:
    board = _holed()
    bare = board.model_copy(update={"zones": tuple(z.model_copy(update={"fills": None}) for z in board.zones)})
    with pytest.raises(SkipCheck, match="no zone fills"):
        stale_fill(bare, _c())
