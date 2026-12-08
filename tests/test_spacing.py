# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Parallel spacing screen."""

import time
from pathlib import Path
from typing import Any

import pytest

from skewgate.board.model import Point, Segment
from skewgate.checks.registry import CheckResult
from skewgate.checks.t1.spacing import parallel_overlap, parallel_spacing
from skewgate.constraints import Constraints, ConstraintsError, load_constraints
from tests.fixtures.boards import FIXTURES
from tests.fixtures.builder import BoardBuilder
from tests.fixtures.large import large_board

YAML = Path(__file__).parent / "fixtures" / "constraints" / "bus.yaml"


def _run(b: BoardBuilder, c: Constraints) -> CheckResult:
    result = parallel_spacing(b.build(), c)
    assert isinstance(result, CheckResult)
    return result


def _c(**rule: Any) -> Constraints:
    return Constraints(data={"spacing": [{"name": "r", "nets": ["*"], "source": "src rev A sec 1", **rule}]})


def _seg(x0: float, y0: float, x1: float, y1: float) -> Segment:
    return Segment(start=Point(x=x0, y=y0), end=Point(x=x1, y=y1), width=0.1, layer="F.Cu", net="A")


def test_parallel_overlap() -> None:
    hit = parallel_overlap(_seg(0, 0, 10, 0), _seg(4, 0.3, 14, 0.3))
    assert hit is not None and hit[0] == pytest.approx(6) and hit[1] == pytest.approx(0.3)
    assert hit[2] == pytest.approx((7, 0))
    assert parallel_overlap(_seg(0, 0, 10, 0), _seg(0, 1, 10, 2)) is None  # 5.7 degrees
    assert parallel_overlap(_seg(0, 0, 10, 0), _seg(11, 0.3, 20, 0.3)) is None  # no overlap
    rev = parallel_overlap(_seg(0, 0, 10, 0), _seg(14, -0.3, 4, -0.3))
    assert rev is not None and rev[0] == pytest.approx(6)


@pytest.mark.parametrize("name", sorted(FIXTURES))
def test_fixtures(name: str) -> None:
    findings = _run(FIXTURES[name](), load_constraints(YAML)).findings
    if name != "tight_parallel":
        assert findings == []
        return
    (f,) = findings
    assert (f.subject, f.layer, f.unit) == ("A / B", "F.Cu", "mm")
    assert f.measured == pytest.approx(0.1) and f.limit == pytest.approx(0.15)
    assert (f.x, f.y) == pytest.approx((5.0, 0.0))
    assert "10.00 mm parallel run" in f.message


def test_gap_factor_min_run_and_pairs() -> None:
    b = FIXTURES["tight_parallel"]()
    assert len(_run(b, _c(gap_factor=2)).findings) == 1  # 2 x 0.1 mm = 0.2 mm > 0.1 mm gap
    assert _run(b, _c(gap_factor=0.5)).findings == []
    assert _run(b, _c(min_gap_mm=0.15, min_run_mm=11)).findings == []
    pair = BoardBuilder()
    for net, y in (("CK_P", 0.0), ("CK_N", 0.2)):
        pair.track(net, [(0, y), (10, y)], width=0.1)
    assert _run(pair, _c(min_gap_mm=0.15)).findings == []  # inside one differential pair
    other_layer = BoardBuilder().track("A", [(0, 0), (10, 0)], width=0.1)
    other_layer.track("B", [(0, 0.2), (10, 0.2)], width=0.1, layer="B.Cu")
    assert _run(other_layer, _c(min_gap_mm=0.15)).findings == []


def test_rule_scope_and_errors() -> None:
    b = FIXTURES["tight_parallel"]()
    scoped = Constraints(data={"spacing": [{"name": "r", "nets": ["C", "D"], "min_gap_mm": 0.15, "source": "s"}]})
    assert _run(b, scoped).findings == []
    with pytest.raises(ConstraintsError, match="exactly one"):
        _run(b, _c())
    with pytest.raises(ConstraintsError, match="source"):
        _run(b, Constraints(data={"spacing": [{"name": "r", "nets": ["*"], "min_gap_mm": 1}]}))


def test_large_board_time() -> None:
    # 100 nets at 0.5 mm pitch cycle over 4 layers: same-layer neighbours are 2 mm apart,
    # edge gap 2 - 0.127 = 1.873 mm < 2 mm -> 24 neighbour pairs on each of 4 layers.
    board = large_board(5000).build()
    start = time.perf_counter()
    result = parallel_spacing(board, _c(min_gap_mm=2.0, min_run_mm=1))
    elapsed = time.perf_counter() - start
    assert isinstance(result, CheckResult)
    assert elapsed < 2.0
    assert len(result.findings) == 96
