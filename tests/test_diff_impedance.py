# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Differential impedance sections (phase-10/01): Zdiff = 2 Zodd from the 2D coupled solve.

Reference: Cohn 1955 zero-thickness coupled stripline, w = s = 0.2, b = 0.4 mm, eps_r 4.3:
Z0o 44.98 ohm -> Zdiff 89.96 ohm (see tests/test_coupled.py).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from skewgate.board.model import Stackup, StackupLayer
from skewgate.checks.registry import CheckResult
from skewgate.checks.t3 import field_solve as fs
from skewgate.constraints import load_constraints
from skewgate.sim.coupled import CoupledLine, solve_extrapolated
from skewgate.sim.select import differential_candidates, select_sections
from tests.fixtures.builder import BoardBuilder

_YAML = """version: 1
groups:
  - name: CK
    nets: ["CK_[PN]"]
    pairs: true
    source: {{document: skewgate fixture targets, revision: "1", section: pairs}}
impedance:
  - name: diff
    layers: ["*.Cu"]
    differential: true
    target: {target} ohm
    tolerance: 10 %
    source: {{document: skewgate fixture targets, revision: "1", section: differential}}
"""


def _board() -> BoardBuilder:
    """CK pair on In1.Cu between 0.2 mm dielectrics: w 0.15, gap 0.15 mm (pitch 0.3), 12 mm."""
    b = BoardBuilder(dielectric=0.2)
    for net, y in (("CK_P", 0.0), ("CK_N", 0.3)):
        b.track(net, [(0, y), (12, y)], layer="In1.Cu", width=0.15)
    b.track("CK_P", [(0, 5.0), (3, 5.0)], layer="In1.Cu", width=0.15)  # far from CK_N: not a pair run
    for net, y in (("CK_P", 10.0), ("CK_N", 10.4)):  # 0.5 mm split at another gap: below the minimum run
        b.track(net, [(0, y), (0.5, y)], layer="In1.Cu", width=0.15)
    return b


def _constraints(tmp_path: Path, target: float) -> Path:
    path = tmp_path / "c.yaml"
    path.write_text(_YAML.format(target=target))
    return path


def test_cohn_zdiff() -> None:
    r = solve_extrapolated(CoupledLine(0.2, 0.2, 0.2, 4.3, copper=0.0, top=0.2), cells=4)
    assert 2 * r.z_odd == pytest.approx(89.96, rel=0.02)


def test_pair_section(tmp_path: Path) -> None:
    secs = differential_candidates(_board().build(), load_constraints(_constraints(tmp_path, 90)))
    assert len(secs) == 1
    s = secs[0]
    assert s.kind == "diff_impedance" and s.net == "CK_P" and s.layer == "In1.Cu"
    assert s.coupled is not None and s.coupled.top is not None  # inner layer: stripline
    assert s.coupled.width == pytest.approx(0.15) and s.coupled.gap == pytest.approx(0.15)
    assert s.y == pytest.approx(0.0) and s.length == pytest.approx(12.0)


def test_no_differential_target(tmp_path: Path) -> None:
    path = tmp_path / "c.yaml"
    path.write_text(_YAML.format(target=90).replace("differential: true", "differential: false"))
    assert not [s for s in select_sections(_board().build(), load_constraints(path)) if s.kind == "diff_impedance"]


def test_differential_finding(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(fs, "find_openems", lambda: None)
    board = _board().build()
    sec = differential_candidates(board, load_constraints(_constraints(tmp_path, 90)))[0]
    assert sec.coupled is not None
    zd = 2 * solve_extrapolated(sec.coupled).z_odd
    far = fs.field_solve(board, load_constraints(_constraints(tmp_path, round(zd * 1.5))))
    assert isinstance(far, CheckResult) and len(far.findings) == 1
    f = far.findings[0]
    assert (
        f.unit == "ohm"
        and f.measured == pytest.approx(zd, abs=0.01)
        and f.subject == "CK pair In1.Cu 0.15/0.15 mm (diff)"
    )
    assert "Zdiff" in f.message and "not sign-off" in f.message
    near = fs.field_solve(board, load_constraints(_constraints(tmp_path, round(zd))))
    assert isinstance(near, CheckResult) and not near.findings


def test_outer_pair_is_solved_with_its_mask(tmp_path: Path) -> None:
    b = BoardBuilder(dielectric=0.1)
    for net, y in (("CK_P", 0.0), ("CK_N", 0.2)):
        b.track(net, [(0, y), (12, y)], width=0.1)
    bare = b.build()
    assert bare.stackup is not None
    mask = StackupLayer(name="F.Mask", type="Top Solder Mask", thickness=0.0254, epsilon_r=3.5)
    masked = bare.model_copy(update={"stackup": Stackup(layers=(mask, *bare.stackup.layers))})
    constraints = load_constraints(_constraints(tmp_path, 60))
    found: list[float] = []
    for board, words in ((bare, "without solder mask"), (masked, "with solder mask")):
        res = fs.field_solve(board, constraints)
        assert isinstance(res, CheckResult) and len(res.findings) == 1
        f = res.findings[0]
        assert words in f.message and "Kirschning" in f.message and f.measured is not None
        found.append(f.measured)
    assert 0.85 < found[1] / found[0] < 0.95
