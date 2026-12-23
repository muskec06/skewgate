# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Outer-layer speed solve (sim/microstrip.py) against closed forms, the uniform-grid solver and itself.

References, zero-thickness strips without mask, static values:
- single: E. Hammerstad, O. Jensen, "Accurate Models for Microstrip Computer-Aided Design",
  IEEE MTT-S Digest 1980, pp. 407-409 (eps_eff, stated within 0.2 %);
- pair: M. Kirschning, R. H. Jansen, "Accurate Wide-Range Design Equations for the
  Frequency-Dependent Characteristic of Parallel Coupled Microstrip Lines", IEEE Trans. MTT-32,
  1984, pp. 83-90 (even and odd eps_eff at f = 0).
"""

from __future__ import annotations

import math
from dataclasses import replace

import pytest

from skewgate.board.delay import StackupDelays, ps_per_mm
from skewgate.board.model import Board, Stackup, StackupLayer
from skewgate.sim.coupled import CoupledLine, solve_extrapolated
from skewgate.sim.microstrip import (
    FREE_SPACE_OHM,
    OuterSection,
    _capacitance,
    eps_eff,
    line_z0,
    outer_section,
    pair_kb,
    pair_zdiff,
    solve_speed,
)
from tests.fixtures.boards import FIXTURES

# zynq7035-som F.Cu (its KiCad stackup)
ZYNQ = OuterSection(0.149, 0.064262, 4.2, 0.035052, mask=0.0127, mask_eps_r=3.5)
ZYNQ_CK = replace(ZYNQ, width=0.1121, gap=0.1)


def _single(u: float, er: float) -> float:
    a = 1 + math.log((u**4 + (u / 52) ** 2) / (u**4 + 0.432)) / 49 + math.log(1 + (u / 18.1) ** 3) / 18.7
    b = 0.564 * ((er - 0.9) / (er + 3)) ** 0.053
    return (er + 1) / 2 + (er - 1) / 2 * (1 + 10 / u) ** (-a * b)


def _even(u: float, g: float, er: float) -> float:
    return _single(u * (20 + g * g) / (10 + g * g) + g * math.exp(-g), er)


def _odd(u: float, g: float, er: float) -> float:
    e = _single(u, er)
    ao = 0.7287 * (e - (er + 1) / 2) * (1 - math.exp(-0.179 * u))
    bo = 0.747 * er / (0.15 + er)
    co = bo - (bo - 0.207) * math.exp(-0.414 * u)
    do = 0.593 + 0.694 * math.exp(-0.562 * u)
    return ((er + 1) / 2 + ao - e) * math.exp(-co * g**do) + e


@pytest.mark.parametrize("er", [3.0, 4.5])
@pytest.mark.parametrize("u", [0.5, 1.0, 2.0])
def test_single_closed_form(u: float, er: float) -> None:
    assert eps_eff(OuterSection(0.1 * u, 0.1, er, 0.0)) == pytest.approx(_single(u, er), rel=0.003)


@pytest.mark.parametrize("er", [3.0, 4.5])
@pytest.mark.parametrize(("u", "g"), [(0.5, 0.5), (1.0, 1.0), (1.0, 2.0), (2.0, 0.5)])
def test_pair_closed_form(u: float, g: float, er: float) -> None:
    pair = OuterSection(0.1 * u, 0.1, er, 0.0, gap=0.1 * g)
    assert eps_eff(pair, odd=True) == pytest.approx(_odd(u, g, er), rel=0.006)
    assert eps_eff(pair) == pytest.approx(_even(u, g, er), rel=0.006)


def test_matches_uniform_grid_solver() -> None:
    """Thick copper, no mask, sizes that the uniform grid meets exactly (0.02 and 0.01 mm steps). The
    even mode reaches further and feels that solver's walls at 8 h, so it agrees less closely."""
    old = solve_extrapolated(CoupledLine(0.1, 0.1, 0.1, 4.0, 0.04), cells=5)
    new = solve_speed(OuterSection(0.1, 0.1, 4.0, 0.04, gap=0.1))
    assert new.odd == pytest.approx(ps_per_mm((old.c11 - old.c12) / (old.c11_air - old.c12_air)), rel=0.002)
    assert new.even == pytest.approx(ps_per_mm((old.c11 + old.c12) / (old.c11_air + old.c12_air)), rel=0.012)


def test_zero_mask_is_bare() -> None:
    for s in (ZYNQ, ZYNQ_CK):
        bare = replace(s, mask=0.0, mask_eps_r=1.0)
        odd = s.gap is not None
        assert eps_eff(replace(s, mask=0.0), odd) == eps_eff(bare, odd)
        assert eps_eff(replace(s, mask_eps_r=1.0), odd) == pytest.approx(eps_eff(bare, odd), rel=5e-4)
        assert eps_eff(replace(s, mask=1e-5), odd) == pytest.approx(eps_eff(bare, odd), rel=2e-3)
        assert eps_eff(s, odd) > eps_eff(bare, odd)


def test_homogeneous_and_wide_gap() -> None:
    assert eps_eff(replace(ZYNQ, eps_r=1.0, mask_eps_r=1.0)) == pytest.approx(1.0, abs=1e-9)
    far = solve_speed(replace(ZYNQ, gap=5.0))
    single = solve_speed(ZYNQ).single
    assert single is not None
    assert far.odd == pytest.approx(single, rel=1e-3) and far.even == pytest.approx(single, rel=1e-3)


def test_grid_convergence() -> None:
    for s in (ZYNQ, ZYNQ_CK):
        odd = s.gap is not None
        assert eps_eff(s, odd) == pytest.approx(eps_eff(s, odd, level=1), rel=1e-3)


def test_zynq_reference_points() -> None:
    """The phase-28/03 check (docs/triage/zynq7035-som.md): 6.04 ps/mm single, about 5.70 odd mode."""
    single, pair = solve_speed(ZYNQ), solve_speed(ZYNQ_CK)
    assert single.single == pytest.approx(6.04, rel=0.005)
    assert single.odd is None and pair.single is None
    assert pair.odd == pytest.approx(5.70, rel=0.005)


@pytest.mark.parametrize(
    ("width", "gap", "speed"),
    [(0.1493, None, 6.188), (0.1, None, 6.129), (0.1273, 0.15, 5.971), (0.09, 0.3, 6.012), (0.09, 0.18, 5.948)],
)
def test_designer_profile_speeds(width: float, gap: float | None, speed: float) -> None:
    """The five F.Cu speeds in the tuning profiles of zynq7035-som (XC7Z035.kicad_pro), from the designer's own
    calculator: all match at a 0.0254 mm mask, twice the board's stackup (docs/triage/zynq7035-som.md)."""
    result = solve_speed(replace(ZYNQ, width=width, gap=gap, mask=0.0254))
    assert (result.single if gap is None else result.odd) == pytest.approx(speed, rel=0.002)


def _delays(mask: StackupLayer | None, copper: float | None = 0.035) -> StackupDelays:
    layers = [
        StackupLayer(name="F.Cu", type="copper", thickness=copper),
        StackupLayer(name="d1", type="prepreg", thickness=0.1, epsilon_r=4.2),
        StackupLayer(name="In1.Cu", type="copper", thickness=0.035),
        StackupLayer(name="d2", type="core", thickness=0.1, epsilon_r=4.2),
        StackupLayer(name="B.Cu", type="copper", thickness=0.035),
        StackupLayer(name="B.Mask", type="Bottom Solder Mask", thickness=0.02, epsilon_r=3.1),
    ]
    board: Board = FIXTURES["bus_skewed"]().build()
    stack = Stackup(layers=((mask, *layers) if mask else tuple(layers)))
    return StackupDelays(board.model_copy(update={"stackup": stack}))


def test_section_from_stackup() -> None:
    delays = _delays(StackupLayer(name="F.Mask", type="Top Solder Mask", thickness=0.01, epsilon_r=3.5))
    assert outer_section(delays, "F.Cu", 0.12, 0.1) == (
        OuterSection(0.12, 0.1, 4.2, 0.035, 0.1, mask=0.01, mask_eps_r=3.5),
        None,
    )
    back = outer_section(delays, "B.Cu", 0.12)
    assert back is not None and (back[0].mask, back[0].mask_eps_r) == (0.02, 3.1)
    assert outer_section(delays, "In1.Cu", 0.12) is None  # inner layer
    assert delays.solder_mask("In1.Cu") is None


def test_missing_data_is_said() -> None:
    no_eps = outer_section(_delays(StackupLayer(name="F.Mask", type="Top Solder Mask", thickness=0.01)), "F.Cu", 0.12)
    none = outer_section(_delays(None, copper=None), "F.Cu", 0.12)
    assert no_eps is not None and none is not None
    assert no_eps[0].mask == none[0].mask == none[0].copper == 0.0
    assert no_eps[1] == "F.Cu: solder mask has no eps_r in the stackup, solved without mask"
    assert none[1] is not None and "no copper thickness" in none[1] and "no solder mask thickness" in none[1]


def test_bad_section() -> None:
    with pytest.raises(ValueError):
        OuterSection(0.0, 0.1, 4.0, 0.035)
    with pytest.raises(ValueError):
        OuterSection(0.1, 0.1, 4.0, 0.035, gap=0.0)


def _hammerstad_jensen_z0(w: float, h: float, er: float, t: float) -> float:
    """Z0 with strip thickness: Hammerstad/Jensen 1980, eq. 1-9."""
    u, th = w / h, t / h
    d1 = th / math.pi * math.log(1 + 4 * math.e / (th / math.tanh(math.sqrt(6.517 * u)) ** 2))
    dr = d1 * (1 + 1 / math.cosh(math.sqrt(er - 1))) / 2

    def z01(x: float) -> float:
        f = 6 + (2 * math.pi - 6) * math.exp(-((30.666 / x) ** 0.7528))
        return FREE_SPACE_OHM / (2 * math.pi) * math.log(f / x + math.sqrt(1 + 4 / x**2))

    x = u + dr
    a = 1 + math.log((x**4 + (x / 52) ** 2) / (x**4 + 0.432)) / 49 + math.log(1 + (x / 18.1) ** 3) / 18.7
    b = 0.564 * ((er - 0.9) / (er + 3)) ** 0.053
    return z01(x) / math.sqrt((er + 1) / 2 + (er - 1) / 2 * (1 + 10 / x) ** (-a * b))


@pytest.mark.parametrize(
    ("w", "h", "er", "t"),
    [
        (0.1, 0.185714, 4.5, 0.035),  # artix-dc-scm address nets on F.Cu
        (0.2, 0.185714, 4.5, 0.035),
        (0.127, 0.074, 3.9, 0.035),  # DDR4 tester A0 on F.Cu
        (0.1, 0.1, 3.7, 0.018),
        (3.0, 1.6, 4.3, 0.035),  # gate 5's openEMS section
    ],
)
def test_line_z0_against_hammerstad_jensen(w: float, h: float, er: float, t: float) -> None:
    assert line_z0(OuterSection(w, h, er, t)) == pytest.approx(_hammerstad_jensen_z0(w, h, er, t), rel=0.01)


def test_mask_lowers_z0() -> None:
    bare = OuterSection(0.1, 0.1, 4.0, 0.035)
    masked = OuterSection(0.1, 0.1, 4.0, 0.035, mask=0.025, mask_eps_r=3.5)
    assert 0.92 < line_z0(masked) / line_z0(bare) < 0.99


def _kirschning_jansen_zdiff(w: float, gap: float, h: float, er: float) -> float:
    """2 Z_odd of thin edge-coupled microstrip: Kirschning/Jansen 1984, static equations."""
    u, g = w / h, gap / h
    a = 1 + math.log((u**4 + (u / 52) ** 2) / (u**4 + 0.432)) / 49 + math.log(1 + (u / 18.1) ** 3) / 18.7
    b = 0.564 * ((er - 0.9) / (er + 3)) ** 0.053
    single = (er + 1) / 2 + (er - 1) / 2 * (1 + 10 / u) ** (-a * b)
    f = 6 + (2 * math.pi - 6) * math.exp(-((30.666 / u) ** 0.7528))
    z = FREE_SPACE_OHM / (2 * math.pi) * math.log(f / u + math.sqrt(1 + 4 / u**2)) / math.sqrt(single)
    ao = 0.7287 * (single - (er + 1) / 2) * (1 - math.exp(-0.179 * u))
    bo = 0.747 * er / (0.15 + er)
    co = bo - (bo - 0.207) * math.exp(-0.414 * u)
    do = 0.593 + 0.694 * math.exp(-0.562 * u)
    odd = ((er + 1) / 2 + ao - single) * math.exp(-co * g**do) + single
    q1 = 0.8695 * u**0.194
    q2 = 1 + 0.7519 * g + 0.189 * g**2.31
    q3 = 0.1975 + (16.6 + (8.4 / g) ** 6) ** -0.387 + math.log(g**10 / (1 + (g / 3.4) ** 10)) / 241
    q4 = 2 * q1 / q2 / (math.exp(-g) * u**q3 + (2 - math.exp(-g)) * u**-q3)
    q5 = 1.794 + 1.14 * math.log(1 + 0.638 / (g + 0.517 * g**2.43))
    q6 = 0.2305 + math.log(g**10 / (1 + (g / 5.8) ** 10)) / 281.3 + math.log(1 + 0.598 * g**1.154) / 5.1
    q7 = (10 + 190 * g**2) / (1 + 82.3 * g**3)
    q8 = math.exp(-6.5 - 0.95 * math.log(g) - (g / 0.15) ** 5)
    q9 = math.log(q7) * (q8 + 1 / 16.5)
    q10 = (q2 * q4 - q5 * math.exp(math.log(u) * q6 * u**-q9)) / q2
    return 2 * z * math.sqrt(single / odd) / (1 - z / FREE_SPACE_OHM * math.sqrt(single) * q10)


@pytest.mark.parametrize(
    ("w", "gap", "h", "er"),
    [
        (0.1, 0.1, 0.1, 4.2),
        (0.2, 0.2, 0.2, 4.3),
        (0.1, 0.3, 0.1, 4.5),
        (0.3, 0.1, 0.1, 3.7),
        (0.1121, 0.1, 0.064262, 4.2),  # zynq7035-som, DQS on F.Cu
        (0.1, 0.1, 0.185714, 4.5),  # artix-dc-scm, CLK on F.Cu
    ],
)
def test_pair_zdiff_against_kirschning_jansen(w: float, gap: float, h: float, er: float) -> None:
    pair = OuterSection(w, h, er, 0.0, gap)
    assert pair_zdiff(pair) == pytest.approx(_kirschning_jansen_zdiff(w, gap, h, er), rel=0.01)


def test_mask_lowers_pair_zdiff() -> None:
    bare = OuterSection(0.1, 0.1, 4.2, 0.035, 0.1)
    masked = replace(bare, mask=0.0254, mask_eps_r=3.5)
    assert 0.85 < pair_zdiff(masked) / pair_zdiff(bare) < 0.95
    with pytest.raises(ValueError):
        pair_zdiff(OuterSection(0.1, 0.1, 4.2, 0.035))


@pytest.mark.parametrize(("w", "gap", "h"), [(0.1, 0.1, 0.1), (0.1, 0.4, 0.1), (0.112, 0.1, 0.064), (0.1, 0.15, 0.186)])
def test_mask_raises_the_coupling(w: float, gap: float, h: float) -> None:
    bare = OuterSection(w, h, 4.2, 0.035, gap)
    masked = replace(bare, mask=0.0254, mask_eps_r=3.5)
    assert pair_kb(bare) == pytest.approx(solve_extrapolated(CoupledLine(w, gap, h, 4.2, 0.035)).kb, rel=0.04)
    odd, odd_air, even, even_air = (
        2 * _capacitance(masked, mode, air, 2) - _capacitance(masked, mode, air, 1)
        for mode, air in ((True, False), (True, True), (False, False), (False, True))
    )
    fine = ((odd - even) / (odd + even) + (odd_air - even_air) / (odd_air + even_air)) / 4
    assert 1.0 < pair_kb(masked) / fine < 1.02  # the coarse grid is slightly on the high side
    assert 1.05 < pair_kb(masked) / pair_kb(bare) < 1.25
    with pytest.raises(ValueError, match="solder mask"):
        solve_extrapolated(CoupledLine(w, gap, h, 4.2, 0.035, mask=0.0254, mask_eps_r=3.5))
