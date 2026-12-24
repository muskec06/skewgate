# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Zone fills read from the file, and the point test over them (phase-43/01, D-203)."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pytest

from skewgate.board import graph
from skewgate.board.load import load_board
from skewgate.board.model import Board
from skewgate.board.planes import Planes
from tests.fixtures.builder import BoardBuilder

SQUARE = [(0.0, 0.0), (20.0, 0.0), (20.0, 20.0), (0.0, 20.0)]
# a slot x 5..6 open to the lower edge, and a hole 12..14 joined to the outline by a slit at y 13 as KiCad writes it
SLOT = [(0, 0), (5, 0), (5, 10), (6, 10), (6, 0), (20, 0), (20, 13), (14, 13), (14, 12), (12, 12), (12, 14), (14, 14)]
CONTOUR = [*SLOT, (14, 13), (20, 13), (20, 20), (0, 20)]


def _with_fills(tmp_path: Path, *contours: list[tuple[float, float]]) -> Board:
    """Two GND zones; the contours are written into the first as its fills on In1.Cu."""
    b = BoardBuilder()
    b.zone("GND", "In1.Cu", SQUARE)
    b.zone("GND", "In1.Cu", [(30, 0), (40, 0), (40, 10), (30, 10)])
    text = b.text()
    fills = "".join(
        f'(filled_polygon (layer "In1.Cu") (pts {" ".join(f"(xy {x} {y})" for x, y in c)}))' for c in contours
    )
    at = text.index("(zone")
    at = text.index("(polygon", at)
    path = tmp_path / "b.kicad_pcb"
    path.write_text(text[:at] + fills + text[at:])
    return load_board(path)


def test_slot_hole_and_empty_zone(tmp_path: Path) -> None:
    board = _with_fills(tmp_path, [(float(x), float(y)) for x, y in CONTOUR])
    planes = Planes(board, ["GND"])
    assert planes.filled
    points = np.asarray([(2, 5), (5.5, 5), (5.5, 12), (13, 13), (15, 12), (35, 5), (25, 5)], dtype=np.float64)
    got = planes.over(points, ["GND"], ["In1.Cu"])
    # the zone at x 30..40 has no fill although the file holds fills: no copper there
    assert got.tolist() == [True, False, True, False, True, False, False]
    assert not planes.over(points, ["GND"], ["F.Cu"]).any()
    assert not planes.over(points, ["VCC"], ["In1.Cu"]).any()


def test_without_fills_the_outline_counts(tmp_path: Path) -> None:
    board = _with_fills(tmp_path)
    planes = Planes(board, ["GND"])
    assert not planes.filled
    assert all(z.fills is None for z in board.zones)
    points = np.asarray([(5.5, 5), (35, 5), (25, 5)], dtype=np.float64)
    assert planes.over(points, ["GND"], ["In1.Cu"]).tolist() == [True, True, False]
    assert "outlines" in planes.note


def test_bands_agree_with_the_plain_test(monkeypatch: pytest.MonkeyPatch) -> None:
    rng = np.random.default_rng(1)
    angle = np.sort(rng.uniform(0, 2 * math.pi, 4000))
    radius = rng.uniform(4, 10, 4000)
    star = np.column_stack((radius * np.cos(angle), radius * np.sin(angle))).round(2)  # with level edges
    points = np.vstack((rng.uniform(-11, 11, (3000, 2)).round(2), star[:200]))
    banded = graph.inside(points, star)
    monkeypatch.setattr(graph, "BANDED", 10**12)
    assert (banded == graph.inside(points, star)).all()
    assert 0.1 < banded.mean() < 0.9
