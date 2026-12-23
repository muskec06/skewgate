# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Single-ended impedance on inner layers by the own 2D solve (phase-14/01).

Reference: Cohn, "Characteristic impedance of the shielded-strip transmission line", IRE Trans.
MTT-2, 1954: zero-thickness centred stripline Z0 = eta0 / (4 sqrt(eps_r)) K(k) / K(k'),
k = sech(pi w / 2b), k' = tanh(pi w / 2b); evaluated here with the arithmetic-geometric mean.
"""

from __future__ import annotations

import math

import pytest

from skewgate.checks.registry import CheckResult
from skewgate.checks.t3 import field_solve as fs
from skewgate.constraints import constraints_from_data
from skewgate.sim.coupled import ETA0, single_line, solve_extrapolated
from skewgate.sim.select import select_sections
from tests.fixtures.builder import BoardBuilder

SRC = {"document": "test", "revision": "1", "section": "s"}


def _k(k: float) -> float:
    a, b = 1.0, math.sqrt(1 - k * k)
    while abs(a - b) > 1e-15:
        a, b = (a + b) / 2, math.sqrt(a * b)
    return math.pi / (2 * a)


def cohn_z0(w: float, b: float, er: float) -> float:
    x = math.pi * w / (2 * b)
    return ETA0 / (4 * math.sqrt(er)) * _k(1 / math.cosh(x)) / _k(math.tanh(x))


@pytest.mark.parametrize(("w", "b", "er"), [(0.1, 0.28, 3.9), (0.2, 0.4, 4.3), (0.3, 0.25, 4.0)])
def test_cohn_stripline_z0(w: float, b: float, er: float) -> None:
    z0 = solve_extrapolated(single_line(w, b / 2, er, 0.0, b / 2)).z0
    assert z0 == pytest.approx(cohn_z0(w, b, er), rel=0.02)


def _board() -> BoardBuilder:
    b = BoardBuilder(dielectric=0.2)  # In1.Cu between two 0.2 mm dielectrics
    b.track("A", [(0, 0), (10, 0)], layer="In1.Cu", width=0.15)
    b.track("B", [(0, 5), (10, 5)], layer="In1.Cu", width=0.5)  # wide: Z0 far below 50 ohm
    return b


def _c() -> dict[str, object]:
    return {
        "version": 1,
        "groups": [{"name": "G", "nets": ["A", "B"], "source": SRC}],
        "impedance": [{"name": "se", "layers": ["In*.Cu"], "target": "50 ohm", "tolerance": "10 %", "source": SRC}],
        "t3": {"max_sections": 5},
    }


def test_inner_section_and_finding(monkeypatch: pytest.MonkeyPatch) -> None:
    secs = select_sections(_board().build(), constraints_from_data(_c()))
    assert [(s.kind, s.net) for s in secs] == [("impedance", "B"), ("impedance", "A")]
    s = secs[0]
    assert s.microstrip is None and s.coupled is not None and s.coupled.top is not None
    assert "coarse stripline Z0" in s.detail
    monkeypatch.setattr(fs, "find_openems", lambda: None)  # inner sections need no openEMS
    res = fs.field_solve(_board().build(), constraints_from_data(_c()))
    assert isinstance(res, CheckResult)
    assert [f.subject for f in res.findings] == ["B In1.Cu 0.5 mm (se)"]
    f = res.findings[0]
    assert f.unit == "ohm" and f.limit == 50.0 and f.measured is not None and f.measured < 45
    assert "stripline" in f.message and "Cohn" in f.message and "not sign-off" in f.message
    assert res.note is not None and "impedance 2/2" in res.note
