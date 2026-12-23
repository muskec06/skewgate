# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Crosstalk added up along the route (phase-32/01, D-160), against hand-calculated sums."""

from __future__ import annotations

import pytest

from skewgate.board.length import build_length_graph, route_times
from skewgate.checks.t2.crosstalk import Coupling, crosstalk_pairs, strongest_window
from skewgate.constraints import load_constraints
from tests.fixtures.builder import BoardBuilder
from tests.fixtures.expected import XTALK

type XY = tuple[float, float]
W = 0.1


def _pair(v: list[XY], a: list[XY], *, pads: bool = True) -> Coupling:
    """B <- A on F.Cu, both nets pad to pad (or without pads: no known route)."""
    b = BoardBuilder()
    for net, points in (("B", v), ("A", a)):
        b.track(net, points, width=W)
        if pads:
            b.pad(f"U{net}", "1", net, points[0], size=(0.05, 0.05))
            b.pad(f"J{net}", "1", net, points[-1], size=(0.05, 0.05))
    pairs = crosstalk_pairs(b.build(), load_constraints(XTALK))
    return next(c for c in pairs if (c.victim, c.aggressor) == ("B", "A"))


def _single(gap: float, length: float = 200.0) -> Coupling:
    return _pair([(0, 0), (length, 0)], [(0, gap), (length, gap)])


def _necks(*at: float, neck: float = 2.0, near: float = 0.3, far: float = 6.0, end: float = 200.0) -> list[XY]:
    """A line at `far` (over 10 x H: not coupled) that comes to `near` for `neck` mm at each x in `at`."""
    points: list[XY] = [(0, far)]
    for x in at:
        points += [(x, far), (x, near), (x + neck, near), (x + neck, far)]
    return [*points, (end, far)]


def test_strongest_window() -> None:
    masses = [(1.0, 0.0, 10.0), (0.5, 12.0, 14.0), (2.0, 100.0, 120.0)]
    assert strongest_window(masses, 200.0) == (3.5, 0.0)
    assert strongest_window(masses, 20.0)[0] == pytest.approx(2.0)
    assert strongest_window(masses[:2], 5.0)[0] == pytest.approx(0.6)  # 12-14 whole, 9-10 of the first
    assert strongest_window([(1.0, 0.0, 10.0)], 4.0)[0] == pytest.approx(0.4)


@pytest.mark.parametrize("pads", [True, False])
@pytest.mark.parametrize("share", [0.25, 4.0])
def test_one_gap_keeps_its_value(pads: bool, share: float) -> None:
    lsat = _single(0.3).lsat
    n = share * lsat
    c = _pair([(0, 0), (n, 0)], [(0, 0.3), (n, 0.3)], pads=pads)
    old = Coupling("V", "A", "G", length=n, d_min=c.d_min, h=c.h, lsat=lsat, width=W, outer=True)
    assert c.estimate_pct == pytest.approx(old.estimate_pct, rel=1e-3)


def test_short_neck_counts_with_its_own_length() -> None:
    line = _single(0.3)
    assert line.lsat > 2.0
    c = _pair([(0, 0), (200, 0)], _necks(50.0))
    assert line.h * 10 < 6.0
    assert c.estimate_pct == pytest.approx(line.estimate_pct * 2.0 / line.lsat, rel=1e-3)
    assert c.d_min == pytest.approx(0.3)


def test_necks_further_apart_than_lsat_are_not_added() -> None:
    victim: list[XY] = [(0, 0), (600, 0)]
    one = _pair(victim, _necks(50.0, end=600.0)).estimate_pct
    x2 = 50.0 + 4 * _single(0.3).lsat
    assert x2 < 500.0
    assert _pair(victim, _necks(50.0, x2, end=600.0)).estimate_pct == pytest.approx(one, rel=1e-3)
    # no pads: when the noise of the necks arrives is not known, so both count
    assert _pair(victim, _necks(50.0, x2, end=600.0), pads=False).estimate_pct == pytest.approx(2 * one, rel=1e-3)


def test_necks_within_one_rise_time_are_added() -> None:
    victim: list[XY] = [(0, 0), (200, 0)]
    lsat = _single(0.3).lsat
    neck = 0.05 * lsat
    one = _pair(victim, _necks(50.0, neck=neck)).estimate_pct
    # half of the round trip: 0.35 x Lsat along both nets, plus the aggressor's two legs of 5.7 mm at half
    assert 5.7 + 0.35 * lsat < lsat
    two = _pair(victim, _necks(50.0, 50.0 + 0.3 * lsat, neck=neck)).estimate_pct
    assert two == pytest.approx(2 * one, rel=1e-3)


def test_crossed_order_arrives_together() -> None:
    """The aggressor meets the victim's far piece first and runs the same way in both pieces: the longer
    way back on the victim makes up for the earlier start, so far pieces can arrive together."""
    lsat = _single(0.3).lsat
    n, x2 = 0.1 * lsat, 3 * lsat
    victim: list[XY] = [(0, 0), (x2 + n + 5, 0)]
    # piece at x2 first, back to the start over a line 9 mm away, then the piece at x = 1
    aggressor: list[XY] = [(x2, 0.3), (x2 + n, 0.3), (x2 + n, 9), (1, 9), (1, 0.3), (1 + n, 0.3)]
    c = _pair(victim, aggressor)
    one = _pair(victim, [(x2, 0.3), (x2 + n, 0.3)]).estimate_pct
    assert 8.7 + 2 * n < lsat  # half of the round trip differs by the legs and the pieces only
    assert c.estimate_pct == pytest.approx(2 * one, rel=1e-3)


def test_aggressor_on_both_sides_counts_twice() -> None:
    n = 3.0
    loop: list[XY] = [(0, 0.3), (n, 0.3), (n, 3), (n + 3, 3), (n + 3, -3), (n, -3), (n, -0.3), (0, -0.3)]
    victim: list[XY] = [(0, 0), (n, 0)]
    one = _pair(victim, [(0, 0.3), (n, 0.3)]).estimate_pct
    assert _pair(victim, loop).estimate_pct == pytest.approx(2 * one, rel=0.02)
    assert _pair(victim, loop, pads=False).estimate_pct == pytest.approx(2 * one, rel=0.02)


def test_route_times_need_two_pads_and_leave_stubs_out() -> None:
    b = BoardBuilder()
    b.track("V", [(0, 0), (10, 0), (10, 10)], width=W)
    b.track("V", [(10, 0), (15, 0)], width=W)  # stub
    b.pad("U1", "1", "V", (0, 0), size=(0.05, 0.05))
    assert route_times(build_length_graph(b.build(), "V")) == {}
    b.pad("U2", "1", "V", (10, 10), size=(0.05, 0.05))
    times = route_times(build_length_graph(b.build(), "V"))
    assert sorted(times) == [0, 1]
    assert times[0][1] == pytest.approx(times[1][0]) and times[1][1] == pytest.approx(2 * times[0][1])
