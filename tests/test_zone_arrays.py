# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-35/03 (D-175): the array forms of the zone tests give the answers of the plain ones."""

from __future__ import annotations

import math
import random
from itertools import pairwise

import numpy as np

from skewgate.board.graph import (
    EPS,
    OVERLAP_MM,
    _cross,  # pyright: ignore[reportPrivateUsage]
    in_polygon,
    inside,
    path_dist,
    zones_overlap,
)

type XY = tuple[float, float]


def _outline(rnd: random.Random) -> list[XY]:
    n, x, y = rnd.randint(3, 14), rnd.uniform(0, 12), rnd.uniform(0, 12)
    turn = [2 * math.pi * k / n for k in range(n)]
    pts = [(x + rnd.uniform(1, 5) * math.cos(t), y + rnd.uniform(0.5, 5) * math.sin(t)) for t in turn]
    grid = rnd.random() < 0.4  # shared corners and collinear edges
    return [(float(round(a)), float(round(b))) for a, b in pts] if grid else pts


def _plain(a: list[XY], b: list[XY]) -> bool:
    if any(in_polygon(p, tuple(b)) for p in a) or any(in_polygon(p, tuple(a)) for p in b):
        return True
    if any(_cross(p, q, r, t) for p, q in pairwise((*a, a[0])) for r, t in pairwise((*b, b[0]))):
        return True
    on = [p for p in a if path_dist(p, (*b, b[0])) <= EPS] + [p for p in b if path_dist(p, (*a, a[0])) <= EPS]
    return any(max(abs(p[0] - q[0]), abs(p[1] - q[1])) >= OVERLAP_MM for p in on for q in on)  # a common edge


def test_edge_on_edge_joins_and_a_corner_does_not() -> None:
    """phase-58/02: two fills that meet along a line are one piece of copper."""
    square = np.asarray([(0.0, 0.0), (2.0, 0.0), (2.0, 2.0), (0.0, 2.0)])
    assert zones_overlap(square, square + np.asarray((2.0, 0.0))) and zones_overlap(
        square, square + np.asarray((0.5, 2.0))
    )
    assert not zones_overlap(square, np.asarray([(2.0, 1.0), (3.0, 0.0), (4.0, 1.0), (3.0, 2.0)]))
    assert not zones_overlap(square, square + np.asarray((2.001, 0.0)))


def test_same_answers_on_random_outlines() -> None:
    rnd = random.Random(35)
    seen = {True: 0, False: 0}
    for _ in range(1500):
        a, b = _outline(rnd), _outline(rnd)
        want = _plain(a, b)
        assert zones_overlap(np.asarray(a), np.asarray(b)) == want
        pts = [(rnd.uniform(0, 12), rnd.uniform(0, 12)) for _ in range(5)] + a
        assert inside(np.asarray(pts), np.asarray(b)).tolist() == [in_polygon(p, tuple(b)) for p in pts]
        seen[want] += 1
    assert min(seen.values()) > 300


def test_large_outlines_are_cut_into_parts() -> None:
    turn = [2 * math.pi * k / 3000 for k in range(3000)]
    ring = np.asarray([(10 * math.cos(t), 10 * math.sin(t)) for t in turn])
    assert inside(ring * 0.99, ring).all() and not inside(ring * 1.01, ring).any()
    assert zones_overlap(ring, ring + np.asarray((15.0, 0.0))) and not zones_overlap(
        ring, ring + np.asarray((21.0, 0.0))
    )
