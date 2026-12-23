# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""2D coupled-line solve (D-060) against Cohn's closed form for zero-thickness coupled stripline.

References (Cohn, "Shielded coupled-strip transmission line", IRE Trans. MTT-3, 1955, eq. for
Z0e/Z0o with complete elliptic integrals, evaluated by AGM): w = s = 0.2, b = 0.4 mm,
eps_r 4.3 -> Z0e 51.71, Z0o 44.98, Kb 0.0348; w = s = 0.1, b = 0.28, eps_r 3.9 -> Kb 0.0632;
w = 0.1, s = 0.2, b = 0.28, eps_r 3.9 -> Kb 0.0203.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from skewgate.checks.registry import CheckResult
from skewgate.checks.t3 import field_solve as fs
from skewgate.constraints import load_constraints
from skewgate.sim.coupled import CoupledLine, CoupledResult, solve_coupled, solve_extrapolated
from skewgate.sim.select import crosstalk_candidates, select_sections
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
    secs = [s for s in select_sections(FIXTURES["tight_parallel"]().build(), load_constraints(XTALK))]
    xt = next(s for s in secs if s.kind == "crosstalk" and s.net == "A")
    assert xt.coupled is not None
    assert xt.coupled.width == pytest.approx(0.1) and xt.coupled.gap == pytest.approx(0.1)
    assert xt.coupled.top is None  # outer layer: microstrip
    assert xt.group and xt.parts[0].aggressor == "B" and xt.parts[0].lines == (xt.coupled,)


def test_crosstalk_finding(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    calls: list[CoupledLine] = []

    def fake(cl: CoupledLine, cells: int = 10) -> CoupledResult:
        calls.append(cl)
        return CoupledResult(10.0, -9.0, 4.0, -3.6, 0.0)  # Kb 0.45: x factor 0.11 = 5.1 % > 5 %

    monkeypatch.setattr(fs, "find_openems", lambda: None)
    monkeypatch.setattr(fs, "solve_extrapolated", fake)
    monkeypatch.setattr(fs.os, "cpu_count", lambda: 1)  # in-process: `calls` sees the solves (D-091)
    res = fs.field_solve(FIXTURES["tight_parallel"]().build(), load_constraints(XTALK))
    assert isinstance(res, CheckResult) and calls
    assert res.findings and all(f.unit == "pct" for f in res.findings)
    f = res.findings[0]
    assert f.rule_id == "t3.field_solve" and "<-" in f.subject and "not sign-off" in f.message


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
