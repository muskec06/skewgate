# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Skew groups, delay range and pair skew."""

from pathlib import Path
from typing import Any

import pytest

from skewgate.checks.registry import CheckResult, CheckSpec
from skewgate.checks.t1.skew import best_window, delay_range, skew
from skewgate.constraints import Constraints, ConstraintsError, constraints_from_data, load_constraints
from skewgate.constraints.packs import resolve
from skewgate.constraints.pairs import same_pair
from skewgate.pipeline import run_pipeline
from skewgate.report import Finding
from tests.fixtures.boards import FIXTURES
from tests.fixtures.builder import BoardBuilder

BUS_YAML = Path(__file__).parent / "fixtures" / "constraints" / "bus.yaml"
SRC = {"document": "test doc", "revision": "A", "section": "1"}
MICRO_PS = 5.70412  # ps/mm, fixture microstrip (see test_length_delay.py)


def _c(*groups: dict[str, Any]) -> Constraints:
    return constraints_from_data({"groups": [{"source": SRC, **g} for g in groups]})


def _skew(name: str, c: Constraints) -> list[Finding]:
    result = skew(FIXTURES[name]().build(), c)
    assert isinstance(result, CheckResult)
    return result.findings


def test_best_window() -> None:
    assert best_window([0, 1, 2, 10], 3) == (0, 3)
    assert best_window([0, 10, 11, 12], 3) == (10, 13)
    assert best_window([5], 1) == (5, 6)


def test_fixture_window() -> None:
    c = load_constraints(BUS_YAML)
    assert _skew("bus_matched", c) == []
    (f,) = _skew("bus_skewed", c)
    assert (f.rule_id, f.subject, f.unit, f.limit, f.source) == (
        "t1.skew",
        "DQ7",
        "ps",
        6.0,
        "skewgate fixture targets 1, tests/fixtures/README.md, bus",
    )
    # window covers DQ0..DQ6 (30.0..30.6 mm); DQ7 is 40.7 mm
    assert f.measured == pytest.approx((40.7 - 30.0) * MICRO_PS, rel=1e-3)
    assert "shorten by" in f.message and (f.x, f.y) == pytest.approx((0.0, 7 * 0.8))


def test_relative_to_and_range() -> None:
    c = _c({"name": "DQ", "nets": ["DQ[1-7]"], "max_skew": "6 ps", "relative_to": "DQ0", "max_delay": "200 ps"})
    assert _skew("bus_matched", c) == []
    (f,) = _skew("bus_skewed", c)
    assert f.subject == "DQ7" and f.measured == pytest.approx(10.7 * MICRO_PS, rel=1e-3)
    (r,) = delay_range(FIXTURES["bus_skewed"]().build(), c).findings
    assert (r.rule_id, r.subject, r.limit) == ("t1.delay_range", "DQ7", 200.0)
    assert r.measured == pytest.approx(40.7 * MICRO_PS, rel=1e-3)
    low = _c(
        {"name": "DQ", "nets": ["DQ*"], "min_delay": "172 ps"}
    )  # 30.0 mm = 171.1 ps, 30.1 mm = 171.7 ps, 30.2 mm = 172.3 ps
    assert {f.subject for f in delay_range(FIXTURES["bus_matched"]().build(), low).findings} == {"DQ0", "DQ1"}


def test_pair_skew_and_reference_pair() -> None:
    b = BoardBuilder()
    for net, y, extra in (("CK_P", 0.0, 0.0), ("CK_N", 0.5, 2.0), ("A0", 3.0, 0.0)):
        b.pad("U1", net, net, (0, y)).pad("U2", net, net, (20 + extra, y)).track(net, [(0, y), (20 + extra, y)])
    c = _c(
        {"name": "CK", "nets": ["CK_*"], "pairs": True, "max_pair_skew": "2 ps"},
        {"name": "ADDR", "nets": ["A*"], "max_skew": "3 ps", "relative_to": "CK"},
    )
    result = skew(b.build(), c)
    assert isinstance(result, CheckResult)
    by_rule = {f.rule_id: f for f in result.findings}
    assert by_rule["t1.pair_skew"].subject == "CK_N"
    assert by_rule["t1.pair_skew"].measured == pytest.approx(2 * MICRO_PS, rel=1e-3)
    # A0 (20 mm) vs CK pair average (21 mm): -1 mm = -5.7 ps, limit 3 ps
    assert by_rule["t1.skew"].subject == "A0" and "lengthen by" in by_rule["t1.skew"].message


def test_clock_lag() -> None:
    """phase-26/03 (D-135): clock delay minus each member's, both pad to pad, against [min, max]."""
    b = BoardBuilder()
    nets = (("CK_P", 0.0, 10.0), ("CK_N", 0.5, 10.0), ("S0_P", 2.0, 5.0), ("S0_N", 2.5, 5.0))
    nets += (("S1_P", 4.0, 12.0), ("S1_N", 4.5, 12.0))
    for net, y, length in nets:
        b.pad("U1", net, net, (0, y)).pad("U2", net, net, (length, y)).track(net, [(0, y), (length, y)])
    window = {"pairs": True, "clock": "CK", "min_clock_lag": "0 ps", "max_clock_lag": "20 ps"}
    c = _c({"name": "S0", "nets": ["S0_*"], **window}, {"name": "S1", "nets": ["S1_*"], **window})
    result = skew(b.build(), c)
    assert isinstance(result, CheckResult)
    # S0: CK 10 mm - 5 mm = +28.5 ps > 20 ps (lengthen S0); S1: 10 - 12 mm = -11.4 ps < 0 ps (shorten S1)
    found = [(f.rule_id, f.subject, f.limit, "shorten" in f.message) for f in result.findings]
    assert found == [
        ("t1.clock_lag", "S0_N", 20.0, False),
        ("t1.clock_lag", "S0_P", 20.0, False),
        ("t1.clock_lag", "S1_N", 0.0, True),
        ("t1.clock_lag", "S1_P", 0.0, True),
    ]
    assert result.findings[0].measured == pytest.approx(5 * MICRO_PS, rel=1e-3)
    assert "clock lag (clock minus group, ps): S0 +28.5, S1 -11.4" in (result.note or "")
    with pytest.raises(ConstraintsError, match="need clock"):
        _c({"name": "S0", "nets": ["S0_*"], "pairs": True, "min_clock_lag": "0 ps"})


def test_t_c_pair_names() -> None:
    """phase-28/01 (D-145): a DDR4 board with _T/_C names is judged through the pack like a _P/_N one."""

    def run(true: str, comp: str) -> CheckResult:
        b = BoardBuilder()
        nets = (("CK0", 0.0, 10.0, 10.0), ("DQS0", 3.0, 60.0, 61.0), ("DQS1", 6.0, 12.0, 12.0))
        for name, y0, true_mm, comp_mm in nets:
            for net, y, length in ((name + true, y0, true_mm), (name + comp, y0 + 0.5, comp_mm)):
                b.pad("U1", net, net, (0, y)).pad("U2", net, net, (length, y)).track(net, [(0, y), (length, y)])
        board = b.build()
        c, notes = resolve(constraints_from_data({"includes": ["ddr4"], "endpoints": {"*": ["U1", "U2"]}}), board)
        assert not [n for n in notes if "not checked" in n]
        result = skew(board, c)
        assert isinstance(result, CheckResult)
        return result

    tc, pn = run("_T", "_C"), run("_P", "_N")
    # DQS0: C is 1 mm (5.7 ps) longer than T, limit 2 ps; CK0 - DQS0 is about -285 ps, limit -149 ps
    assert [(f.rule_id, f.subject) for f in tc.findings] == [
        ("t1.pair_skew", "DQS0_C"),
        ("t1.clock_lag", "DQS0_C"),
        ("t1.clock_lag", "DQS0_T"),
    ]
    assert "pair DQS0 T-C -5.7 ps" in tc.findings[0].message
    as_pn = {"DQS0_T": "DQS0_P", "DQS0_C": "DQS0_N"}
    assert sorted((f.rule_id, as_pn[f.subject], f.measured) for f in tc.findings) == sorted(
        (f.rule_id, f.subject, f.measured) for f in pn.findings
    )


def test_same_pair_names() -> None:
    assert same_pair("CK_T", "CK_C") and same_pair("CK_N", "CK_P")
    assert not same_pair("CK_T", "CK_N") and not same_pair("CK_P", "CK_P") and not same_pair("A_C", "B_T")


def test_empty_group_and_bad_constraints() -> None:
    (f,) = _skew("bus_matched", _c({"name": "X", "nets": ["NOPE*"], "max_skew": "1 ps"}))
    assert f.severity.value == "warning" and f.subject == "X"
    with pytest.raises(ConstraintsError, match="source"):
        constraints_from_data({"groups": [{"name": "X", "nets": ["DQ*"], "max_skew": "1 ps"}]})
    with pytest.raises(ConstraintsError, match="relative_to"):
        _skew("bus_matched", _c({"name": "X", "nets": ["DQ*"], "max_skew": "1 ps", "relative_to": "CLK"}))


def test_pipeline_with_constraints(tmp_path: Path) -> None:
    specs = [CheckSpec("t1.skew", 1, skew), CheckSpec("t1.delay_range", 1, delay_range)]
    path = FIXTURES["bus_skewed"]().write(tmp_path / "bus_skewed.kicad_pcb")
    report = run_pipeline(path, 1, BUS_YAML, specs=specs)
    assert [(r.rule_id, r.status) for r in report.checks] == [("t1.delay_range", "skipped"), ("t1.skew", "ok")]
    assert report.exit_code() == 1 and [f.subject for f in report.findings] == ["DQ7"]
    no_groups = run_pipeline(path, 1, specs=specs)
    assert {r.status for r in no_groups.checks} == {"skipped"}


def test_rank_branch_delay() -> None:
    """phase-25/03 (D-131): a T-routed net measured to each rank; the branch difference is reported."""
    b = BoardBuilder().pad("U1", "1", "A0", (0, 0)).pad("U2", "1", "A0", (10, 5)).pad("U3", "1", "A0", (10, -15))
    b.track("A0", [(0, 0), (10, 0)]).track("A0", [(10, 0), (10, 5)]).track("A0", [(10, 0), (10, -15)])
    b.pad("U1", "2", "CK0", (0, 1)).pad("U2", "2", "CK0", (15, 1)).track("CK0", [(0, 1), (15, 1)])
    b.pad("U1", "3", "CK1", (0, -1)).pad("U3", "2", "CK1", (25, -1)).track("CK1", [(0, -1), (25, -1)])
    groups = [
        {"name": "ADDR", "nets": ["A0"], "relative_to": "CK0", "max_skew": "500 ps"},
        {"name": "ADDR_R1", "nets": ["A0"], "relative_to": "CK1", "max_skew": "500 ps"},
    ]
    data: dict[str, Any] = {
        "groups": [{"source": SRC, **g} for g in groups],
        "endpoints": {"*_R1": ["U1", "U3"], "*": ["U1", "U2"]},
    }
    result = skew(b.build(), constraints_from_data(data))
    assert isinstance(result, CheckResult) and result.findings == []
    assert result.note is not None
    want = f"branch ADDR/ADDR_R1: 1 shared nets, delay U3 - U2 {10 * MICRO_PS:+.1f} to {10 * MICRO_PS:+.1f} ps"
    assert want in result.note
    assert result.not_checked == ("branch ADDR/ADDR_R1: no limit (branch delay reported, not judged)",)
    one = skew(b.build(), constraints_from_data({**data, "groups": data["groups"][:1]}))
    assert isinstance(one, CheckResult) and one.note is not None and "branch" not in one.note
