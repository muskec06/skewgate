# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Limits given as a length are judged on lengths, not on a delay made from them (phase-71/02, D-294)."""

import json
from pathlib import Path
from typing import Any

import pytest

from skewgate.board import load_board
from skewgate.board.kicad_drc import run_drc
from skewgate.checks.registry import CheckResult, SkipCheck
from skewgate.checks.t1.kicad_skew import skew_sets
from skewgate.checks.t1.skew import skew
from skewgate.constraints import Constraints, ConstraintsError, constraints_from_data
from skewgate.constraints.altium_rul import emit_altium_rul
from skewgate.constraints.kicad_dru import SILENT, emit_kicad_dru
from skewgate.report import methods
from skewgate.report.model import DeviceRow
from skewgate.report.write import device_parts
from tests.fixtures.builder import BoardBuilder

SRC = {"document": "test doc", "revision": "A", "section": "1"}


def _c(*groups: dict[str, Any], **more: Any) -> Constraints:
    return constraints_from_data({"groups": [{"source": SRC, **g} for g in groups], **more})


def _run(b: BoardBuilder, c: Constraints) -> CheckResult:
    result = skew(b.build(), c)
    assert isinstance(result, CheckResult)
    return result


def _lane(lengths: dict[str, float], die: dict[str, float] | None = None) -> BoardBuilder:
    b = BoardBuilder()
    for i, (net, mm) in enumerate(lengths.items()):
        y = 2.0 * i
        b.pad("U1", net, net, (0, y), die_length=(die or {}).get(net)).pad("U2", net, net, (mm, y))
        b.track(net, [(0, y), (mm, y)])
    return b


LANE = {"CK_P": 32.0, "CK_N": 32.2, "DQS_P": 20.0, "DQS_N": 20.4, "DQ0": 21.0, "DQ1": 21.5, "DQ2": 19.0}
DQ: dict[str, Any] = {"name": "DQ", "nets": ["DQ[0-9]"], "relative_to": "DQS", "max_skew": "40 mil"}


def test_relative_skew_in_length() -> None:
    result = _run(_lane(LANE), _c(DQ))
    got = [(f.subject, f.unit, f.measured, f.limit, f.method) for f in result.findings]
    # DQS is the mean of P and N, 20.2 mm; 40 mil = 1.016 mm
    assert got == [
        ("DQ1", "mm", pytest.approx(1.3), 1.016, methods.ROUTED_LENGTH),
        ("DQ2", "mm", pytest.approx(1.2), 1.016, methods.ROUTED_LENGTH),
    ]
    text = result.findings[0].message
    assert "+1.30 mm against DQS, limit +/-1.016 mm (40 mil); shorten by 0.28 mm; package (pad-to-die) length" in text
    assert " ps" not in text and result.findings[0].change is not None
    assert result.findings[0].change.mm == pytest.approx(0.284)
    (margin,) = result.margins
    assert (margin.net, margin.unit, margin.measured) == ("DQ1", "mm", pytest.approx(1.3))


def test_die_length_of_the_pads_counts() -> None:
    """DQ1 is 1.3 mm longer on the board and 1 mm shorter in the package."""
    die = {**dict.fromkeys(LANE, 5.0), "DQ1": 4.0}
    result = _run(_lane(LANE, die), _c(DQ))
    assert [f.subject for f in result.findings] == ["DQ2"]
    assert "die length of the pads included" in result.findings[0].message


def test_window_in_length() -> None:
    result = _run(_lane(LANE), _c({"name": "DQ", "nets": ["DQ[0-9]"], "max_skew": "1 mm"}))
    (f,) = result.findings
    assert (f.subject, f.unit, f.measured) == ("DQ2", "mm", pytest.approx(3.0))  # to the far end of 21..22 mm
    assert "length 19.00 mm outside window [" in f.message and "lengthen by" in f.message


def test_the_same_length_on_another_layer_is_no_skew() -> None:
    """An inner layer is slower: a skew in ps, none in length."""
    b = BoardBuilder()
    for net, layer, y in (("A", "F.Cu", 0.0), ("B", "In1.Cu", 2.0)):
        for ref, x in (("U1", 0.0), ("U2", 30.0)):
            b.pad(ref, net, net, (x, y), layer=layer)
        b.track(net, [(0, y), (30, y)], layer=layer)
    group: dict[str, Any] = {"name": "X", "nets": ["A", "B"]}
    assert _run(b, _c({**group, "max_skew": "1 mil"})).findings == []
    assert len(_run(b, _c({**group, "max_skew": "5 ps"})).findings) == 1


def test_clock_lag_in_length() -> None:
    """ST: DQS 0 to 590 mil shorter than the clock (AN5122); CK is 32.1 mm, 11.9 mm longer than DQS."""
    lag: dict[str, Any] = {"name": "DQS", "nets": ["DQS_*"], "pairs": True, "clock": "CK", "min_clock_lag": "0 mil"}
    ends = {"endpoints": {"*": ["U1", "U2"]}}
    fine = _run(_lane(LANE), _c({**lag, "max_clock_lag": "590 mil"}, **ends))
    assert fine.findings == [] and "clock lag (clock minus group, mm): DQS +11.90" in (fine.note or "")
    (row,) = fine.devices
    assert (row.unit, row.clock_lag_window) == ("mm", "0 to 14.986 mm")
    assert device_parts(row)[3] == "+11.90 mm, window 0 to 14.986 mm"
    late = _run(_lane({**LANE, "CK_P": 36.0, "CK_N": 36.0}), _c({**lag, "max_clock_lag": "590 mil"}, **ends))
    assert [(f.rule_id, f.subject, f.unit, f.limit) for f in late.findings] == [
        ("t1.clock_lag", "DQS_N", "mm", 14.986),
        ("t1.clock_lag", "DQS_P", "mm", 14.986),
    ]
    assert "CK minus DQS_P +15.80 mm, limit at most 590 mil; lengthen by 0.81 mm" in late.findings[1].message
    assert late.margins[0].unit == "mm"


def test_a_board_with_both_units() -> None:
    """Pair skew in ps beside a length limit, and one row per unit for a device with groups of both."""
    in_ps: dict[str, Any] = {"name": "ADDR_CMD", "nets": ["DQ[01]"], "max_skew": "1 ps"}
    pair: dict[str, Any] = {"name": "CK", "nets": ["CK_*"], "pairs": True, "max_pair_skew": "1 ps"}
    result = _run(_lane(LANE), _c(DQ, in_ps, pair, endpoints={"*": ["U1", "U2"]}))
    assert {(f.rule_id, f.unit, f.method) for f in result.findings} == {
        ("t1.skew", "mm", methods.ROUTED_LENGTH),
        ("t1.skew", "ps", methods.ROUTED_DELAY),
        ("t1.pair_skew", "ps", methods.ROUTED_DELAY),
    }
    assert [(d.unit, d.groups, d.findings) for d in result.devices] == [
        ("ps", ("ADDR_CMD", "CK"), 2),
        ("mm", ("DQ",), 2),
    ]
    assert "unit" not in json.loads(result.devices[0].model_dump_json())  # reports in ps stay as they were
    again = DeviceRow.model_validate_json(result.devices[1].model_dump_json())
    assert again == result.devices[1]


def test_units_of_a_group_do_not_mix() -> None:
    mixed: dict[str, Any] = {**DQ, "clock": "CK", "min_clock_lag": "0 ps"}
    with pytest.raises(ConstraintsError, match="all delays or all lengths"):
        _c(mixed)
    with pytest.raises(ConstraintsError, match=r"expected a delay \(ps\) or a length \(mm\)"):
        _c({**DQ, "max_skew": "5 ohm"})


def test_exports_keep_the_length() -> None:
    c = _c({"name": "DQ", "nets": ["DQ[0-9]"], "max_skew": "40 mil"})
    dru = emit_kicad_dru(c, None, None, {"DQ0"})
    assert "(constraint skew (max 1.016mm))" in dru and SILENT not in dru
    rul = emit_altium_rul(c)  # nothing to convert
    assert "RULEKIND=MatchedLengths" in rul and "TOLERANCE=1.016mm" in rul and "ps-per-mm" not in rul


@pytest.mark.kicad
@pytest.mark.parametrize(("die1", "expected"), [(None, True), (4.7, False)])
def test_kicad_holds_a_length_rule_without_a_tuning_profile(tmp_path: Path, die1: float | None, expected: bool) -> None:
    """DQ1 is 0.5 mm longer than DQ0 on the board; with the pads' die length only 0.2 mm."""
    die = None if die1 is None else {"DQ0": 5.0, "DQ1": die1}
    path = _lane({"DQ0": 21.0, "DQ1": 21.5}, die).write(tmp_path / "lane.kicad_pcb")
    board = load_board(path)
    c = _c({"name": "DQ", "nets": ["DQ[0-9]"], "max_skew": "0.3 mm"})
    assert bool(_run(_lane({"DQ0": 21.0, "DQ1": 21.5}, die), c).findings) == expected
    path.with_suffix(".kicad_dru").write_text(emit_kicad_dru(c, path.name, skew_sets(board, c), {"DQ0", "DQ1"}))
    assert any(v.type == "skew_out_of_range" for v in run_drc(path).violations) == expected


def _cut(net: str, limits: dict[str, Any]) -> CheckResult:
    """The lane with `net` routed for its first 5 mm only."""
    b = _lane({n: mm for n, mm in LANE.items() if n != net})
    b.pad("U1", net, net, (0, 30)).pad("U2", net, net, (20, 30)).track(net, [(0, 30), (5, 30)])
    return _run(b, _c(limits, endpoints={"*": ["U1", "U2"]}))


@pytest.mark.parametrize("limit", ["40 mil", "20 ps"])
def test_a_net_that_is_not_routed_through_is_not_judged(limit: str) -> None:
    group = {**DQ, "max_skew": limit}
    whole = {f.subject for f in _run(_lane(LANE), _c(group, endpoints={"*": ["U1", "U2"]})).findings}
    member = _cut("DQ1", group)
    assert {f.subject for f in member.findings} == whole - {"DQ1"}
    assert member.not_checked == ("1 nets not judged, no track path from U1 to U2 (open, or through a zone): DQ1",)
    reference = _cut("DQS_P", group)
    assert reference.findings == [] and "DQS_P" in reference.not_checked[0]


def test_a_clock_that_is_not_routed_through_gives_no_lag() -> None:
    lag: dict[str, Any] = {"name": "DQS", "nets": ["DQS_*"], "pairs": True, "clock": "CK", "min_clock_lag": "0 mil"}
    result = _cut("CK_P", lag)
    assert result.findings == [] and "CK_P" in result.not_checked[0]


def test_lengths_without_a_stackup() -> None:
    """A limit in mm needs no eps_r; the length of a via is not known, so its net is named and not judged."""
    b = _lane(LANE)
    b.pad("U1", "V", "DQ3", (0, 40)).pad("U2", "V", "DQ3", (30, 40))
    b.track("DQ3", [(0, 40), (10, 40)]).via("DQ3", (10, 40)).track("DQ3", [(10, 40), (20, 40)], layer="B.Cu")
    b.via("DQ3", (20, 40)).track("DQ3", [(20, 40), (30, 40)])
    board = b.build().model_copy(update={"stackup": None})
    result = skew(board, _c(DQ))
    assert isinstance(result, CheckResult)
    assert [f.subject for f in result.findings] == ["DQ1", "DQ2"]
    assert result.not_checked == ("1 nets not judged, no stackup, the length of vias is not known: DQ3",)
    with pytest.raises(SkipCheck, match="stackup lacks"):
        skew(board, _c({**DQ, "max_skew": "5 ps"}))


def test_a_pair_counts_as_its_mean() -> None:
    """P 0.8 mm longer and N 0.8 mm shorter are the same pair (D-299); half a pair is not judged."""
    lag: dict[str, Any] = {"name": "DQS", "nets": ["DQS_*"], "pairs": True, "clock": "CK", "min_clock_lag": "0 mil"}
    c = _c({**lag, "max_clock_lag": "11.95 mm"}, endpoints={"*": ["U1", "U2"]})
    apart = {**LANE, "DQS_P": LANE["DQS_P"] + 0.8, "DQS_N": LANE["DQS_N"] - 0.8}
    assert _run(_lane(LANE), c).findings == [] and _run(_lane(apart), c).findings == []
    both = {**LANE, "DQS_P": LANE["DQS_P"] - 0.1, "DQS_N": LANE["DQS_N"] - 0.1}
    assert [f.subject for f in _run(_lane(both), c).findings] == ["DQS_N", "DQS_P"]
    half = _cut("DQS_P", {**lag, "max_clock_lag": "1 mm"})
    assert half.findings == [] and any(
        "the other net of the pair is not measured: DQS_N" in x for x in half.not_checked
    )
