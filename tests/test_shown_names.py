# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Names in reports as KiCad shows them, stored as the file has them (phase-62/02, D-269)."""

import json
import re
import subprocess
from pathlib import Path

import pytest

from skewgate.board.kicad_drc import find_kicad_cli
from skewgate.board.net_names import _WORDS, shown  # pyright: ignore[reportPrivateUsage]
from skewgate.checks.t1.open_net import open_net
from skewgate.constraints import Constraints, constraints_from_data
from skewgate.report import summary
from skewgate.report.causes import causes
from skewgate.report.coverage import not_checked
from skewgate.report.diff import diff_reports, lines, markdown
from skewgate.report.html import render_html
from skewgate.report.model import Change, Finding, Report, Severity
from skewgate.report.write import to_json
from tests.fixtures.builder import BoardBuilder

NET = "Net-(U3-EN{slash}A{lt}B)"


def _finding(mm: float, net: str = NET) -> Finding:
    return Finding(
        rule_id="t1.skew",
        tier=1,
        severity=Severity.ERROR,
        subject=net,
        measured=2,
        limit=1,
        unit="ps",
        source="test",
        message=f"{net} is long",
        group="G",
        change=Change(action="shorten", mm=mm),
    )


def test_reports_show_the_name_and_findings_keep_it() -> None:
    report = Report(board="b", tool_version="0", tiers=(1,), findings=(_finding(1),))
    empty = report.model_copy(update={"findings": ()})
    assert "t1.skew Net-(U3-EN/A<B)" in summary(report)
    page = render_html(report)
    assert "Net-(U3-EN/A&lt;B) is long" in page and "{slash}" not in page and "A<B" not in page
    diff = diff_reports(empty, report)
    assert "Net-(U3-EN/A<B)" in lines(diff)[1] and "Net-(U3-EN/A<B)" in markdown(diff)
    assert NET in to_json(report)


def test_bars_and_other_braces_stay() -> None:
    assert shown("~{slash} /~{RST}{amp} ${V} plain") == "~{slash} /~{RST}{amp} ${V} plain"
    assert shown("a{dblquote}b{brace}") == 'a"b{'


@pytest.mark.parametrize(
    ("mm", "text"),
    [
        ((0.001, 0.004), "to shorten by under 0.01 mm"),
        ((0.001, 0.02), "to shorten by 0.01 to 0.02 mm"),
        ((0.3, 0.3), "to shorten by 0.30 mm"),
    ],
)
def test_no_change_of_nothing(mm: tuple[float, ...], text: str) -> None:
    (cause,) = causes(tuple(_finding(v, f"N{i}") for i, v in enumerate(mm)))
    assert cause.text().endswith(text)


def test_a_pattern_typed_from_the_screen_gets_a_hint() -> None:
    board = BoardBuilder().pad("U1", "1", "ON{slash}OFF", (0, 0)).build()
    source = {"document": "test", "revision": "1", "section": "1"}
    groups = [{"name": "G", "nets": ["ON/OFF", "NOPE", "ON*OFF"], "max_skew": "5 ps", "source": source}]
    got = [g for g in not_checked(board, constraints_from_data({"version": 1, "groups": groups}), (1, 2, 3), ())]
    assert got == [
        "group G: net pattern ON/OFF matches no net on the board; put * for its special characters, which KiCad stores "
        "as words",
        "group G: net pattern NOPE matches no net on the board",
    ]


@pytest.mark.kicad
def test_every_word_reads_as_in_kicad(tmp_path: Path) -> None:
    exe = find_kicad_cli()
    if exe is None:
        pytest.skip("kicad-cli not found")
    b = BoardBuilder()
    nets = [f"N{k}A{{{word}}}B" for k, word in enumerate(_WORDS)]
    for k, net in enumerate(nets):
        b.pad(f"R{k}", "1", net, (0, 3 * k)).pad(f"Q{k}", "1", net, (10, 3 * k))
    out = tmp_path / "drc.json"
    cmd = [exe, "pcb", "drc", "--format", "json", "--output", str(out), str(b.write(tmp_path / "b.kicad_pcb"))]
    subprocess.run(cmd, check=True, capture_output=True, timeout=300)
    items = [u["items"][0]["description"] for u in json.loads(out.read_text())["unconnected_items"]]
    theirs = {re.sub(r"\s", " ", m[1]) for d in items if (m := re.search(r"\[(.*)\]", d, re.DOTALL))}
    assert theirs == {shown(n) for n in nets}
    result = open_net(b.build(), Constraints())
    assert not isinstance(result, list) and {f.subject for f in result.findings} == set(nets)
