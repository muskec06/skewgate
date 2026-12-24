# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""2D coupled-line solve (D-060) against Cohn's closed form for zero-thickness coupled stripline.

References (Cohn, "Shielded coupled-strip transmission line", IRE Trans. MTT-3, 1955, eq. for
Z0e/Z0o with complete elliptic integrals, evaluated by AGM): w = s = 0.2, b = 0.4 mm,
eps_r 4.3 -> Z0e 51.71, Z0o 44.98, Kb 0.0348; w = s = 0.1, b = 0.28, eps_r 3.9 -> Kb 0.0632;
w = 0.1, s = 0.2, b = 0.28, eps_r 3.9 -> Kb 0.0203.
"""

from __future__ import annotations

import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from skewgate.constraints import load_constraints
from skewgate.sim.coupled import (
    CoupledLine,
    _grid,  # pyright: ignore[reportPrivateUsage]
    solve_coupled,
    solve_extrapolated,
)
from skewgate.sim.microstrip import FREE_SPACE_OHM, OuterSection, _capacitance
from skewgate.sim.select import crosstalk_candidates
from tests.fixtures.boards import FIXTURES
from tests.fixtures.builder import BoardBuilder
from tests.fixtures.expected import XTALK


def _stripline(w: float, s: float, b: float, er: float) -> CoupledLine:
    return CoupledLine(w, s, b / 2, er, copper=0.0, top=b / 2)


def test_cohn_stripline_coarse() -> None:
    r = solve_extrapolated(_stripline(0.2, 0.2, 0.4, 4.3), cells=4)
    assert r.kb == pytest.approx(0.0348, rel=0.05)
    assert r.z_even == pytest.approx(51.71, rel=0.02)
    assert r.z_odd == pytest.approx(44.98, rel=0.02)
    assert abs(r.kf_ratio) < 1e-9  # homogeneous: no far-end coupling


def test_trends() -> None:
    near = solve_coupled(CoupledLine(0.1, 0.1, 0.1, 4.0, 0.035), cells=3)
    far = solve_coupled(CoupledLine(0.1, 0.3, 0.1, 4.0, 0.035), cells=3)
    assert near.kb > far.kb > 0
    assert near.kf_ratio < 0  # microstrip: inductive coupling dominates far end
    assert near.z_even > near.z0 > near.z_odd


@pytest.mark.slow
@pytest.mark.parametrize(
    ("w", "s", "b", "er", "kb"),
    [(0.2, 0.2, 0.4, 4.3, 0.0348), (0.1, 0.1, 0.28, 3.9, 0.0632), (0.1, 0.2, 0.28, 3.9, 0.0203)],
)
def test_cohn_stripline(w: float, s: float, b: float, er: float, kb: float) -> None:
    assert solve_extrapolated(_stripline(w, s, b, er)).kb == pytest.approx(kb, rel=0.01)


def test_crosstalk_section_cross_section() -> None:
    secs = [s for s in crosstalk_candidates(FIXTURES["tight_parallel"]().build(), load_constraints(XTALK))]
    xt = next(s for s in secs if s.kind == "crosstalk" and s.net == "A")
    assert xt.coupled is not None
    assert xt.coupled.width == pytest.approx(0.1) and xt.coupled.gap == pytest.approx(0.1)
    assert xt.coupled.top is None  # outer layer: microstrip
    assert xt.group and xt.parts[0].aggressor == "B" and xt.parts[0].lines == (xt.coupled,)


def test_broadside_wide_plate_limit() -> None:
    """D-066: stacked wide strips approach the parallel-plate Kb = h / (2 (h + sep))."""
    h, sep = 0.1, 0.1
    r = solve_extrapolated(CoupledLine(4.0, -4.0, h, 4.0, 0.0, top=h, sep=sep), cells=4)
    assert r.kb == pytest.approx(h / (2 * (h + sep)), rel=0.03)
    off = solve_extrapolated(CoupledLine(0.1, 0.4, h, 4.0, 0.035, top=h, sep=sep), cells=4)
    stacked = solve_extrapolated(CoupledLine(0.1, -0.1, h, 4.0, 0.035, top=h, sep=sep), cells=4)
    assert stacked.kb > off.kb > 0


def test_outer_broadside_limits() -> None:
    """phase-10/02: strip 2 on the outer layer (air above). Wide stacked strips still give the
    plate value for strip 1 (strip 2 at 0 V shields the air), and Kb falls as `sep` grows."""
    h, sep = 0.1, 0.1
    r = solve_extrapolated(CoupledLine(4.0, -4.0, h, 4.0, 0.0, sep=sep), cells=4)
    assert r.kb == pytest.approx(h / (2 * (h + sep)), rel=0.03)
    near = solve_extrapolated(CoupledLine(0.1, -0.1, h, 4.0, 0.035, sep=0.1), cells=4)
    far = solve_extrapolated(CoupledLine(0.1, -0.1, h, 4.0, 0.035, sep=1.0), cells=4)
    assert near.kb > 5 * far.kb > 0
    assert abs(near.kf_ratio) > 1e-4  # air above: inhomogeneous, far-end coupling appears


_BROADSIDE = """version: 1
groups:
  - name: BUS
    nets: [V, A]
    rise_time: 100 ps
    max_crosstalk: 1 pct
    source: {document: skewgate fixture targets, revision: "1", section: crosstalk}
"""


@pytest.mark.parametrize(("victim", "aggressor"), [("In1.Cu", "F.Cu"), ("B.Cu", "In4.Cu")])
def test_outer_broadside_section(tmp_path: Path, victim: str, aggressor: str) -> None:
    b = BoardBuilder(copper=6, dielectric=0.1, planes=("In2.Cu", "In3.Cu"))
    b.track("V", [(0, 0), (20, 0)], layer=victim, width=0.1)
    b.track("A", [(0, 0.05), (20, 0.05)], layer=aggressor, width=0.1)
    path = tmp_path / "c.yaml"
    path.write_text(_BROADSIDE)
    secs = [s for s in crosstalk_candidates(b.build(), load_constraints(path)) if s.coupled is not None]
    assert secs
    cl = secs[0].coupled
    assert cl is not None and cl.sep == pytest.approx(0.1) and cl.top is None
    assert cl.height == pytest.approx(0.1) and cl.gap == pytest.approx(-0.05)
    mask = "solder_mask: {thickness: 0.02 mm, eps_r: 3.5, source: {document: d, revision: r, section: s}}\n"
    path.write_text(_BROADSIDE + mask)
    under = next(s.coupled for s in crosstalk_candidates(b.build(), load_constraints(path)) if s.coupled is not None)
    assert (under.mask, under.mask_eps_r) == (0.02, 3.5)
    assert 1.02 < solve_extrapolated(under).kb / solve_extrapolated(cl).kb < 1.10


def test_flat_mask_over_an_outer_broadside_strip() -> None:
    """phase-45/03: a mask of air changes nothing, a thicker or denser one couples more, and two grids agree."""

    def kb(mask: float, eps_r: float, cells: int = 10) -> float:
        line = CoupledLine(0.1, 0.05, 0.1, 4.2, 0.035, sep=0.1, mask=mask, mask_eps_r=eps_r)
        return solve_extrapolated(line, cells).kb

    assert kb(0.02, 1.0) == pytest.approx(kb(0.0, 1.0), rel=0.001)
    assert kb(0.0, 1.0) < kb(0.0127, 3.5) < kb(0.0254, 3.5) < kb(0.0254, 4.2)
    assert kb(0.0254, 3.5, 5) == pytest.approx(kb(0.0254, 3.5), rel=0.01)
    with pytest.raises(ValueError, match="solder mask"):
        solve_extrapolated(CoupledLine(0.1, 0.1, 0.1, 4.2, 0.035, mask=0.02, mask_eps_r=3.5))


@pytest.mark.parametrize(
    "cl",
    [
        CoupledLine(0.1, 0.12, 0.1, 4.2),  # microstrip, two dielectrics
        CoupledLine(0.12, 0.2, 0.09, 3.9, 0.0, top=0.2),  # stripline without thickness
        CoupledLine(0.1, -0.05, 0.1, 4.0, 0.03, top=0.1, sep=0.1),  # broadside
    ],
)
def test_direct_solve_against_the_full_equation_system(cl: CoupledLine) -> None:
    """The same grid, solved node by node as one dense system written down here."""
    g = _grid(cl, 2, air=False)
    volts = {}
    for strip, (i0, i1, k0, k1) in enumerate(g.strips):
        volts |= {(k, i): 1.0 - strip for k in range(k0, k1 + 1) for i in range(i0, i1 + 1)}
    index = {(k, i): n for n, (k, i) in enumerate((k, i) for k in range(1, g.nz - 1) for i in range(1, g.nx - 1))}

    def edges(k: int, i: int) -> list[tuple[tuple[int, int], float]]:
        flat = g.along[k - 1]
        return [((k, i - 1), flat), ((k, i + 1), flat), ((k - 1, i), g.across[k - 1]), ((k + 1, i), g.across[k])]

    a, b = np.zeros((len(index), len(index))), np.zeros(len(index))
    for node, n in index.items():
        if node in volts:
            a[n, n], b[n] = 1.0, volts[node]
            continue
        for other, eps in edges(*node):
            a[n, n] += eps
            if other in index:
                a[n, index[other]] -= eps
    phi = np.linalg.solve(a, b)
    charge = [0.0, 0.0]
    for node, v in volts.items():
        for other, eps in edges(*node):
            if other not in volts:
                charge[int(v == 0.0)] += eps * (v - (phi[index[other]] if other in index else 0.0))
    res = solve_coupled(cl, 2)
    assert (res.c11, res.c12) == pytest.approx(tuple(charge), rel=1e-9)


@pytest.mark.parametrize(
    ("w", "gap", "h", "top"),
    [
        (0.143, 0.16, 0.112, 0.1263),  # DDR4 tester, DQS on In9.Cu: 69.5 to 76.0 ohm on the uniform grid
        (0.127, 0.16, 0.106, 0.13),
        (0.1121, 0.1, 0.064262, None),  # zynq7035-som, DQS on F.Cu: 78.2 to 85.4 ohm
        (0.137, 0.211, 0.0931, None),
    ],
)
def test_the_grid_does_not_move_the_result(w: float, gap: float, h: float, top: float | None) -> None:
    """Dimensions are not rounded to whole cells (D-189): the cell count changes Zdiff by the grid error alone."""
    cl = CoupledLine(w, gap, h, 4.2, 0.035, top=top)
    zd = [solve_extrapolated(cl, cells=n).z_odd for n in (6, 7, 9, 10, 13)]
    assert max(zd) / min(zd) - 1 < 0.01


@pytest.mark.parametrize(
    ("w", "gap", "h"), [(0.1, 0.1, 0.1), (0.1, 0.4, 0.1), (0.143, 0.16, 0.112), (0.1, 0.3, 0.06), (0.233, 0.09, 0.2)]
)
def test_microstrip_pair_against_the_solver_of_outer_layers(w: float, gap: float, h: float) -> None:
    """sim/microstrip.py: another grid, half the cross-section, energy instead of charge, walls 40 times as far."""
    s = OuterSection(w, h, 4.2, 0.035, gap)
    odd, odd_air, even, even_air = (
        2 * _capacitance(s, mode, air, 2) - _capacitance(s, mode, air, 1)
        for mode, air in ((True, False), (True, True), (False, False), (False, True))
    )
    kb = ((odd - even) / (odd + even) + (odd_air - even_air) / (odd_air + even_air)) / 4
    res = solve_extrapolated(CoupledLine(w, gap, h, 4.2, 0.035))
    assert res.z_odd == pytest.approx(FREE_SPACE_OHM / math.sqrt(odd * odd_air), rel=0.005)
    assert res.kb == pytest.approx(kb, rel=0.03)  # 20 to 40 % low at wide gaps with the lid 8 heights up


def test_one_blas_thread_per_process() -> None:
    code = "import os, skewgate; print(os.environ['OPENBLAS_NUM_THREADS'])"
    for given, want in ((None, "1"), ("3", "3")):
        env = {k: v for k, v in os.environ.items() if k != "OPENBLAS_NUM_THREADS"}
        env |= {"OPENBLAS_NUM_THREADS": given} if given else {}
        out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, check=True).stdout
        assert out.strip() == want
