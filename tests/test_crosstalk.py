# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Crosstalk screen against hand calculations."""

import pytest

from skewgate.board.delay import StackupDelays
from skewgate.checks.registry import CheckResult, SkipCheck
from skewgate.checks.t2.crosstalk import crosstalk, crosstalk_pairs
from skewgate.constraints import Constraints, load_constraints
from tests.fixtures.boards import FIXTURES
from tests.fixtures.builder import BoardBuilder
from tests.fixtures.expected import XTALK


def _hand(d: float, length: float, rise_ps: float, ps_per_mm: float) -> float:
    h = 0.5 + 0.035  # F.Cu to In1.Cu, copper center to copper center
    lsat = rise_ps / ps_per_mm / 2
    return 100 * min(1.0, length / lsat) / (1 + (d / h) ** 2)


def test_ranking_and_values() -> None:
    board = FIXTURES["tight_parallel"]().build()
    per_mm = StackupDelays(board).track_ps_per_mm("F.Cu", 0.1)
    assert per_mm is not None
    pairs = crosstalk_pairs(board, load_constraints(XTALK))
    assert {(pairs[0].victim, pairs[0].aggressor), (pairs[1].victim, pairs[1].aggressor)} == {("A", "B"), ("B", "A")}
    assert pairs[0].estimate_pct == pytest.approx(_hand(0.2, 10.0, 1000, per_mm))
    cd = next(p for p in pairs if (p.victim, p.aggressor) == ("C", "D"))
    assert cd.estimate_pct == pytest.approx(_hand(0.6, 10.0, 1000, per_mm))
    assert cd.estimate_pct < pairs[0].estimate_pct


def test_check_findings() -> None:
    board = FIXTURES["tight_parallel"]().build()
    res = crosstalk(board, load_constraints(XTALK))
    assert isinstance(res, CheckResult)
    subjects = [f.subject for f in res.findings]
    assert subjects[:2] == ["A <- B", "B <- A"]
    assert all((f.measured or 0) > 5 and f.unit == "pct" and "not a simulation" in f.message for f in res.findings)
    assert res.note is not None and "A <- B" in res.note
    with pytest.raises(SkipCheck):
        crosstalk(board, Constraints())


def test_broadside_adjacent_layer() -> None:
    b = BoardBuilder()
    b.track("A", [(0, 0), (10, 0)], width=0.1)
    b.track("B", [(0, 0), (10, 0)], width=0.1, layer="In1.Cu")
    board = b.build()
    pairs = crosstalk_pairs(board, load_constraints(XTALK))
    ab = next(p for p in pairs if (p.victim, p.aggressor) == ("A", "B"))
    assert ab.d_min == pytest.approx(0.535) and ab.length == pytest.approx(10.0)


def test_calibrated_bound_covers_the_grid() -> None:
    """D-064: KB_MAX stays above every solved Kb * (1 + (S/H)^2) of the calibration grid."""
    import json
    from pathlib import Path

    from skewgate.checks.t2.crosstalk import KB_MAX

    data = json.loads((Path(__file__).parent.parent / "evals" / "crosstalk_calibration.json").read_text())
    assert data["points"] >= 200
    assert max(data["max_c"].values()) * 1.1 <= KB_MAX


def test_calibrated_pair_estimate() -> None:
    from skewgate.checks.t2.crosstalk import KB_MAX, Coupling

    c = Coupling("V", "A", "G", length=50.0, d_min=0.2, h=0.1, lsat=10.0, width=0.1)
    assert c.calibrated
    assert c.estimate_pct == pytest.approx(100 * KB_MAX / 2)  # S/H = 1
    broadside = Coupling("V", "A", "G", length=50.0, d_min=0.2, h=0.1, lsat=10.0, width=0.1, dz=0.1)
    assert not broadside.calibrated and broadside.estimate_pct == pytest.approx(100 / 5)
