# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""How close each group is to its limits (phase-64/01, 02, D-273)."""

import json
from pathlib import Path

import pytest

from skewgate.checks.t1.skew import delay_range, skew
from skewgate.checks.t2.via_stub import via_stub
from skewgate.constraints import constraints_from_data
from skewgate.pipeline import run_pipeline
from skewgate.report import summary
from skewgate.report.diff import diff_reports, lines, markdown
from skewgate.report.html import render_html
from skewgate.report.model import Margin, Report
from skewgate.report.write import margin_line, to_json
from tests.fixtures.boards import FIXTURES
from tests.fixtures.builder import BoardBuilder

SOURCE = {"document": "test", "revision": "1", "section": "1"}


def _board(**lengths: float) -> BoardBuilder:
    b = BoardBuilder()
    for k, (net, length) in enumerate(lengths.items()):
        b.pad("U1", net, net, (0, 2 * k)).pad("U2", net, net, (length, 2 * k)).track(net, [(0, 2 * k), (length, 2 * k)])
    return b


def _margins(b: BoardBuilder, **group: object) -> tuple[Margin, ...]:
    data = {"version": 1, "groups": [{"name": "G", "nets": ["D*"], "source": SOURCE, **group}]}
    check = delay_range if {"min_delay", "max_delay"} & set(group) else skew
    result = check(b.build(), constraints_from_data(data))
    assert not isinstance(result, list)
    return result.margins


def test_a_group_within_its_limit_says_how_far() -> None:
    (m,) = _margins(_board(D0=10, D1=11, D2=10), max_skew="10 ps")
    assert (m.rule_id, m.group, m.net, m.limit) == ("t1.skew", "G", "D1", 10)
    assert 5 < m.measured < 8 and m.room == pytest.approx(10 - m.measured) and m.share == pytest.approx(m.measured / 10)


def test_a_group_over_its_limit_has_no_room() -> None:
    (m,) = _margins(_board(D0=10, D1=10, D2=5), max_skew="10 ps")
    assert m.net == "D2" and m.room < 0 and m.share is not None and m.share > 1


def test_against_a_reference_and_a_single_net() -> None:
    b = _board(D0=10, D1=12, CK=11)
    (m,) = _margins(b, max_skew="50 ps", relative_to="CK")
    assert 5 < m.measured < 8
    assert _margins(_board(D0=10), max_skew="10 ps") == ()


def test_a_window_gives_the_nearer_limit_and_no_share() -> None:
    board = _board(D0=10, D1=20)
    (hi,) = _margins(board, min_delay="1 ps", max_delay="150 ps")
    assert (hi.net, hi.limit, hi.share) == ("D1", 150, None) and hi.room == pytest.approx(150 - hi.measured)
    (lo,) = _margins(board, min_delay="50 ps", max_delay="1000 ps")
    assert (lo.net, lo.limit) == ("D0", 50) and lo.room == pytest.approx(lo.measured - 50)


def _margin(group: str, measured: float, share: float | None, room: float, limit: float = 10) -> Margin:
    return Margin(
        rule_id="t1.skew", group=group, net="N", measured=measured, limit=limit, unit="ps", room=room, share=share
    )


def _line(*margins: Margin) -> str:
    (line,) = margin_line(Report(board="b", tool_version="0", tiers=(1,), margins=margins))
    return line.removeprefix("limits kept: ")


def test_the_line_names_the_nearly_used_ones() -> None:
    over, near, far = _margin("A", 12, 1.2, -2), _margin("B", 9.5, 0.95, 0.5), _margin("C", 1, 0.1, 9)
    window = _margin("D", -140, None, 9, limit=-149)
    assert _line(over, near, far) == "2 of 3 (one per group and check); half used or more: B 9.5 of 10 ps, 95 %"
    assert _line(far) == "1 of 1 (one per group and check); none uses more than 10 % of its limit"
    assert _line(window).endswith("; least room in a window: D 9 ps (-140 ps, at least -149)")
    assert margin_line(Report(board="b", tool_version="0", tiers=(1,))) == []


def test_in_the_report(tmp_path: Path) -> None:
    path = _board(D0=10, D1=11).write(tmp_path / "b.kicad_pcb")
    group = {"name": "G", "nets": ["D*"], "source": SOURCE, "max_skew": "10 ps"}
    constraints = tmp_path / "c.yaml"
    constraints.write_text(json.dumps({"version": 1, "groups": [group]}))
    report = run_pipeline(path, 1, constraints)
    assert [m.group for m in report.margins] == ["G"] and "limits kept: 1 of 1" in summary(report)
    assert Report.model_validate_json(to_json(report)).margins == report.margins
    assert "margins" not in json.loads(to_json(run_pipeline(path, 1)))


def _report(*margins: Margin) -> Report:
    return Report(board="b", tool_version="0", tiers=(1,), margins=margins)


def test_the_page_has_a_row_per_group_and_check() -> None:
    pair = _margin("A", 1, 0.5, 1, limit=2).model_copy(update={"rule_id": "t1.pair_skew"})
    page = render_html(_report(_margin("A", 12, 1.2, -2), pair, _margin("B", 1, 0.1, 9)))
    assert "<th>group</th><th>check</th><th>worst value</th><th>where</th>" in page.replace("\n", "")
    assert page.count("<td>N</td>") == 3 and '<span class="error">12 of 10 ps, 120 %</span>' in page
    assert "Limits per group" not in render_html(_report())


def test_a_diff_names_groups_that_came_closer() -> None:
    before = [_margin(g, 2, 0.2, 8) for g in "ABC"]
    after = [_margin("A", 8, 0.8, 2), _margin("B", 2.5, 0.25, 7.5), _margin("C", 12, 1.2, -2)]
    old = _report(*before, _margin("D", 20, None, 20))
    new = _report(*after, _margin("D", 5, None, 5))
    diff = diff_reports(old, new)
    assert [m.group for _, m in diff.closer] == ["A", "D"]  # B hardly moved, C has findings
    assert lines(diff)[1] == "  closer to its limit: t1.skew A: 2 of 10 ps, 20 % -> 8 of 10 ps, 80 %"
    assert "| t1.skew | A | 2 of 10 ps, 20 % | 8 of 10 ps, 80 % |" in markdown(diff)
    assert not diff_reports(new, old).closer


def test_tier_2_checks_give_margins() -> None:
    board = FIXTURES["via_stub"]().build()
    data = {"version": 1, "groups": [{"name": "S", "nets": ["*S"], "max_stub": "3 mm", "source": SOURCE}]}
    result = via_stub(board, constraints_from_data(data))
    (m,) = result.margins
    assert (m.rule_id, m.group, m.net, m.unit) == ("t2.via_stub", "S", "HS", "mm") and 2 < m.measured < 2.3
