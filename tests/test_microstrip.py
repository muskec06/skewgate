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
from skewgate.sim.microstrip import OuterSection, eps_eff, outer_section, solve_speed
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
