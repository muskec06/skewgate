# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Via-stub quarter-wave resonance (phase-11/02, D-074).

Hand value: L = 2.0 mm, eps_r 4.0: f = 2.99792458e11 mm/s / (4 * 2.0 * 2) = 18.737 GHz.
"""

from __future__ import annotations

import math

import pytest

from skewgate.checks.registry import CheckResult
from skewgate.checks.t3 import field_solve as fs
from skewgate.constraints import constraints_from_data
from skewgate.sim.select import via_stub_candidates
from skewgate.sim.stub import stub_resonance_hz
from tests.fixtures.boards import FIXTURES


def test_hand_value() -> None:
    assert stub_resonance_hz(2.0, 4.0) == pytest.approx(18.737e9, rel=1e-4)
    assert stub_resonance_hz(0.0, 4.0) == math.inf


def _c(f_max_ghz: float) -> dict[str, object]:
    src = {"document": "skewgate fixture targets", "revision": "1", "section": "stub"}
    return {
        "version": 1,
        "groups": [{"name": "HS", "nets": ["HS"], "max_stub": "1 mm", "source": src}],
        "t3": {"f_max_ghz": f_max_ghz},
    }


def test_stub_section_and_finding(monkeypatch: pytest.MonkeyPatch) -> None:
    """via_stub fixture: HS through via used F.Cu-In1.Cu, 2.14 mm stub to B.Cu in eps_r 4.3."""
    monkeypatch.setattr(fs, "find_openems", lambda: None)
    board = FIXTURES["via_stub"]().build()
    secs = via_stub_candidates(board, constraints_from_data(_c(5.0)))
    assert secs and secs[0].eps_r == pytest.approx(4.3) and secs[0].stub > 2.0
    f_res = stub_resonance_hz(secs[0].stub, secs[0].eps_r)
    low = fs.field_solve(board, constraints_from_data(_c(f_res / 2e9 * 1.1)))  # 2 x f_max above f_res
    assert isinstance(low, CheckResult) and len(low.findings) == 1
    f = low.findings[0]
    assert f.unit == "Hz" and f.measured == pytest.approx(f_res, rel=1e-3) and "not sign-off" in f.message
    high = fs.field_solve(board, constraints_from_data(_c(f_res / 2e9 * 0.9)))
    assert isinstance(high, CheckResult) and not high.findings
    assert high.note is not None and "via_stub 1/" in high.note
