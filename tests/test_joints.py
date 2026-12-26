# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Which copper touches which, asked in tables and by blocks of edges (phase-68/01, D-287), against plain answers."""

import math
from itertools import combinations, pairwise

import numpy as np
import pytest

from skewgate.board import graph
from skewgate.board.graph import Edges, Floats, Item, in_polygon, touches, touching_pairs, zones_overlap
from skewgate.board.model import Board, Fill, Zone
from skewgate.checks.t2 import track_stub
from tests.fixtures.builder import BoardBuilder


def _star(corners: int, seed: int, at: tuple[float, float] = (0.0, 0.0), size: float = 10.0) -> Floats:
    """An outline without crossings: corners around a point, at distances that vary."""
    rng = np.random.default_rng(seed)
    turn = np.sort(rng.uniform(0, 2 * math.pi, corners))
    far = size * rng.uniform(0.5, 1.0, corners)
    return np.stack((at[0] + far * np.cos(turn), at[1] + far * np.sin(turn)), axis=1)


def _plain_cross(a: Floats, b: Floats) -> bool:
    rings = [[*map(tuple, p.tolist()), tuple(p[0].tolist())] for p in (a, b)]
    return any(graph._cross(p, q, r, s) for p, q in pairwise(rings[0]) for r, s in pairwise(rings[1]))  # pyright: ignore[reportPrivateUsage]


@pytest.mark.parametrize("corners", [40, 1500])  # below and above the size that is asked by blocks
def test_edges_of_a_box(corners: int) -> None:
    edges = Edges.of(_star(corners, 1))
    rng = np.random.default_rng(2)
    for _ in range(50):
        lo = rng.uniform(-11, 9, 2)
        hi = lo + rng.uniform(0, 4, 2)
        want = np.all((edges.low <= hi) & (edges.high >= lo), axis=1)
        got = edges.near(lo, hi)
        assert (got.a == edges.a[want]).all() and (got.b == edges.b[want]).all() and len(got.a) == want.sum()


def test_outlines_against_plain_answers() -> None:
    big = _star(1500, 3)
    ring = tuple(map(tuple, big.tolist()))
    rng = np.random.default_rng(4)
    seen: set[bool] = set()
    for k in range(120):
        small = _star(5, 10 + k, tuple(rng.uniform(-11, 11, 2).tolist()), size=1.0)
        corner_in = any(in_polygon((x, y), ring) for x, y in small.tolist())
        other_in = any(in_polygon((x, y), tuple(map(tuple, small.tolist()))) for x, y in big.tolist())
        want = corner_in or other_in or _plain_cross(small, big)
        assert zones_overlap(small, big) is want and zones_overlap(big, small) is want
        seen.add(want)
    assert seen == {True, False}


def test_a_bar_through_a_long_outline() -> None:
    """Crossing edges alone, with no corner of one inside the other."""
    x = np.linspace(0, 100, 1000)
    comb = np.concatenate((np.stack((x, np.zeros(1000)), axis=1), np.stack((x[::-1], np.ones(1000)), axis=1)))
    bar = np.asarray([(50.01, -5.0), (50.02, -5.0), (50.02, 5.0), (50.01, 5.0)])
    assert zones_overlap(bar, comb) and not zones_overlap(bar + np.asarray((60.0, 0.0)), comb)


def _mixed() -> Board:
    """Tracks, vias and pads of one net strewn over two fills of a zone."""
    rng = np.random.default_rng(5)
    b = BoardBuilder()
    for k in range(60):
        x, y = rng.uniform(-12, 12, 2).round(3).tolist()
        dx, dy = rng.uniform(-2, 2, 2).round(3).tolist()
        b.track("A", [(x, y), (x + dx, y + dy)], width=0.2, layer=("F.Cu", "In1.Cu")[k % 2])
        x, y = rng.uniform(-12, 12, 2).round(3).tolist()
        b.pad(f"U{k}", "1", "A", (x, y), size=(0.3, 1.5))
        b.via("A", tuple(rng.uniform(-12, 12, 2).round(3).tolist()))
    fills = tuple(
        Fill(layer="F.Cu", xy=tuple(_star(n, n, at, 6.0).ravel().tolist())) for n, at in ((900, (-6, 0)), (30, (6, 0)))
    )
    zone = Zone(net="A", layers=("F.Cu",), outline=(), fills=fills)
    return b.build().model_copy(update={"zones": (zone,)})


def test_pairs_in_the_same_order_as_one_by_one() -> None:
    items = graph.net_items(_mixed())["A"]
    near = graph._near_pairs(items)  # pyright: ignore[reportPrivateUsage]
    want = [(i, j) for i, j in near if touches(items[i], items[j])]
    assert list(touching_pairs(items)) == want
    kinds = {frozenset((items[i].kind, items[j].kind)) for i, j in want}
    assert all(frozenset(("zone", k)) in kinds for k in ("track", "via", "pad"))
    solid = [(i, j) for i, j in want if "zone" not in (items[i].kind, items[j].kind)]
    assert list(touching_pairs(items, zones=False)) == solid
    every = {(i, j) for i, j in combinations(range(len(items)), 2) if touches(items[i], items[j])}
    assert {(min(p), max(p)) for p in want} == every


def test_points_that_an_item_holds() -> None:
    """The box asked first must not leave out the corner of a turned pad."""
    turned = Item("pad", 0, frozenset({"F.Cu"}), (-1.0, -1.0, 1.0, 1.0), center=(0.0, 0.0), half=(1.0, 1.0), angle=45.0)
    items = [*graph.net_items(_mixed())["A"], turned]
    grid = np.linspace(-3, 3, 41)
    points = np.stack(np.meshgrid(grid, grid), axis=-1).reshape(-1, 2)
    for grow in (0.0, 0.1):
        for item in items:
            want = [k for k, (x, y) in enumerate(points.tolist()) if track_stub._holds(item, (x, y), grow)]  # pyright: ignore[reportPrivateUsage]
            assert track_stub._held(item, points, grow) == want  # pyright: ignore[reportPrivateUsage]
