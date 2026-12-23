# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Crosstalk added up along the route (phase-32/01 and 02, D-160, D-161), against hand-calculated sums."""

from __future__ import annotations

import pytest

from skewgate.board.length import build_length_graph, route_times
from skewgate.checks.t2.crosstalk import Coupling, crosstalk_pairs
from skewgate.constraints import load_constraints
from skewgate.sim import noise
from skewgate.sim.coupled import CoupledLine
from skewgate.sim.noise import (
    CrosstalkPart,
    _gap,  # pyright: ignore[reportPrivateUsage]
    strongest_window,
)
from skewgate.sim.select import crosstalk_candidates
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


def test_route_times_from_every_pad_and_leave_stubs_out() -> None:
    b = BoardBuilder()
    b.track("V", [(0, 0), (10, 0), (10, 10)], width=W)
    b.track("V", [(10, 0), (15, 0)], width=W)  # stub
    b.pad("U1", "1", "V", (0, 0), size=(0.05, 0.05))
    assert route_times(build_length_graph(b.build(), "V")) == {}
    b.pad("U2", "1", "V", (10, 10), size=(0.05, 0.05))
    times = route_times(build_length_graph(b.build(), "V"))
    assert sorted(times) == [0, 1]
    half = times[0][0][1]  # 10 mm
    assert [x for track in (0, 1) for t in times[track] for x in t] == pytest.approx(
        [0, half, 2 * half, half, half, 2 * half, half, 0]
    )
    b.pad("U3", "1", "V", (15, 0), size=(0.05, 0.05))  # the stub becomes a branch
    times = route_times(build_length_graph(b.build(), "V"))
    assert sorted(times) == [0, 1, 2]
    assert [x for t in times[2] for x in t] == pytest.approx([half, 1.5 * half, half, 1.5 * half, 0.5 * half, 0])


def _tee(a: list[XY], trunk: float, branch: float, *, pads: bool = True) -> Coupling:
    """B <- A; B runs from UB `trunk` mm along x to a junction, then `branch` mm to J1 (+y) and J2 (-y)."""
    b = BoardBuilder()
    b.track("B", [(0, 0), (trunk, 0), (trunk, branch)], width=W).track("B", [(trunk, 0), (trunk, -branch)], width=W)
    b.track("A", a, width=W)
    b.pad("UA", "1", "A", a[0], size=(0.05, 0.05)).pad("JA", "1", "A", a[-1], size=(0.05, 0.05))
    if pads:
        for ref, at in (("UB", (0, 0)), ("J1", (trunk, branch)), ("J2", (trunk, -branch))):
            b.pad(ref, "1", "B", at, size=(0.05, 0.05))
    pairs = crosstalk_pairs(b.build(), load_constraints(XTALK))
    return next(c for c in pairs if (c.victim, c.aggressor) == ("B", "A"))


def test_pieces_far_apart_on_the_trunk_are_not_added() -> None:
    """Three pads: the noise of both necks runs to UB (or, driven from JA, to J1 and J2), 4 x Lsat apart."""
    lsat = _single(0.3).lsat
    x2 = 50.0 + 4 * lsat
    end = x2 + 20.0
    one = _tee(_necks(50.0, end=end), end + 10, 20.0).estimate_pct
    two = _necks(50.0, x2, end=end)
    assert _tee(two, end + 10, 20.0).estimate_pct == pytest.approx(one, rel=2e-3)
    assert _tee(two, end + 10, 20.0, pads=False).estimate_pct == pytest.approx(2 * one, rel=2e-3)


def test_branch_noise_reaches_the_other_pads() -> None:
    """Pieces on the trunk and on J2's branch arrive together at UB (and J1's branch is empty): both count,
    although the second one is not on the route UB - J1."""
    lsat = _single(0.3).lsat
    n, trunk = 0.1 * lsat, 50.0
    one = _single(0.3, n).estimate_pct
    x = trunk - 0.3  # below the trunk and beside J2's branch: the aggressor turns with the route
    a: list[XY] = [(x - n - 3, -9), (x - n - 3, -0.3), (x - 3, -0.3), (x - 3, -3), (x, -3), (x, -3 - n)]
    c = _tee(a, trunk, 3 + n + 5)
    assert 3 + 3 + 3 + 2 * n < lsat
    assert c.estimate_pct == pytest.approx(2 * one, rel=0.02)  # and the 3 mm leg between them, 3 mm away


def test_multi_drop_never_above_one_place() -> None:
    """A long aggressor along trunk and branch: at most what the same pieces give in one place."""
    a: list[XY] = [(0, -0.3), (49.7, -0.3), (49.7, -40)]
    known, unknown = _tee(a, 50.0, 40.0), _tee(a, 50.0, 40.0, pads=False)
    assert 0 < known.estimate_pct <= unknown.estimate_pct * (1 + 1e-9)


def _part(v: list[XY], a: list[XY]) -> CrosstalkPart:
    b = BoardBuilder()
    for net, points in (("B", v), ("A", a)):
        b.track(net, points, width=W)
        b.pad(f"U{net}", "1", net, points[0], size=(0.05, 0.05))
        b.pad(f"J{net}", "1", net, points[-1], size=(0.05, 0.05))
    section = next(s for s in crosstalk_candidates(b.build(), load_constraints(XTALK)) if s.net == "B")
    return section.parts[0]


def _count_kb(monkeypatch: pytest.MonkeyPatch, near: float, far: float) -> list[float]:
    """Kb `near` for gaps under 0.5 mm, else `far`; returns the gaps solved so far."""
    gaps: list[float] = []

    def fake(cl: CoupledLine) -> float:
        gaps.append(cl.gap)
        return near if cl.gap < 0.5 else far

    monkeypatch.setattr(noise, "_kb", fake)
    return gaps


def test_solve_takes_the_same_sum_along_the_route(monkeypatch: pytest.MonkeyPatch) -> None:
    gaps = _count_kb(monkeypatch, 0.1, 0.01)
    lsat = _single(0.3).lsat
    n = 0.1 * lsat
    part = _part([(0, 0), (200, 0)], _necks(50.0, neck=n, far=2.0))
    res = noise.solve_part(part)
    # the window: the neck at Kb 0.1, the rest of the line at Kb 0.01; with the neck
    # at the window's edge only one of the 1.7 mm legs lies inside, at half of the round trip
    rest = 1 - 0.1 - 0.85 / lsat
    assert res.noise == pytest.approx(0.1 * 0.1 + 0.01 * rest, rel=1e-3)
    assert sorted(gaps) == pytest.approx([0.2, 1.9]) and res.solved == 2 and res.bound_share == 0.0


def test_small_remainder_keeps_the_bound(monkeypatch: pytest.MonkeyPatch) -> None:
    gaps = _count_kb(monkeypatch, 0.2, 0.01)
    part = _part([(0, 0), (200, 0)], [(0, 0.3), (199, 0.3), (199, 3), (199.2, 3)])
    res = noise.solve_part(part)
    assert gaps == pytest.approx([0.2])  # 0.2 mm at 3 mm is not worth a solve
    assert res.bound_share <= noise.OPEN_SHARE


def test_solve_moves_to_the_stretch_that_is_strongest_once_solved(monkeypatch: pytest.MonkeyPatch) -> None:
    """The screen's strongest stretch solves low: the next one is solved too, and the larger value counts."""
    _count_kb(monkeypatch, 0.001, 0.05)
    lsat = _single(0.3).lsat
    n = 1.5 * lsat
    aggressor: list[XY] = [(0, 0.3), (n, 0.3), (n, 1.5), (3 * n, 1.5)]
    res = noise.solve_part(_part([(0, 0), (3 * n, 0)], aggressor))
    assert res.solved == 2 and res.noise == pytest.approx(0.05, rel=1e-3)


def test_gap_is_rounded_down() -> None:
    assert _gap(0.3, 0.1) == pytest.approx(0.2)
    assert _gap(0.3049, 0.1) == pytest.approx(0.2)
    assert _gap(0.103, 0.1) == pytest.approx(0.003)  # never down to touching strips
    assert _gap(0.0, 0.1, broadside=True) == pytest.approx(-0.1)
    assert _gap(0.052, 0.1, broadside=True) == pytest.approx(-0.05)
    assert _gap(0.1047, 0.1, broadside=True) == 0.0  # 5 um sideways would ask for a 0.25 um solver cell
    assert _gap(0.19, 0.1, broadside=True) == pytest.approx(0.05)
