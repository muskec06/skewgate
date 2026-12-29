# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-75/01 (D-313): the skew limits of a pack for the rate the memory runs at."""

from __future__ import annotations

from pathlib import Path

import pytest

from skewgate.constraints.model import ConstraintsError, constraints_from_data
from skewgate.constraints.packs import find_pack, load_pack, resolve
from skewgate.constraints.schema import Derating
from skewgate.pipeline import run_board
from skewgate.report.model import Report
from tests.fixtures.builder import BoardBuilder


def _rate(fpga: int, memory: int, actual: int) -> dict[str, int]:
    return {"fpga": fpga, "memory": memory, "actual": actual}


def _limits(**more: object) -> tuple[dict[str, float], list[str]]:
    b = BoardBuilder()
    for net in ("DQ0", "DQS0_P", "DQS0_N", "A0", "CK_P", "CK_N"):
        b.pad("U1", net, net, (0, 0))
    got, notes = resolve(constraints_from_data({"includes": ["ddr3"], **more}), b.build())
    skews = {g.name: g.max_skew for g in got.spec.groups}
    assert all(s is None or s.source.document.startswith("Xilinx UG586") for s in skews.values())
    return {k: s.value for k, s in skews.items() if s is not None}, notes


@pytest.mark.parametrize(
    ("rate", "data", "address"),
    [
        (_rate(1600, 1600, 1600), 5, 25),
        (_rate(1600, 1600, 1333), 67.6, 150),
        (_rate(1866, 1600, 1600), 31.3, 94.1),  # the example of UG586 p. 179
        (_rate(1600, 1333, 1066), 134, 150),
        (_rate(1601, 1867, 1067), 150, 150),  # 1867 and 1067 are 1866 and 1066
        (_rate(1700, 1700, 1100), 67.6, 150),  # between two rates the tighter side
    ],
)
@pytest.mark.parametrize("dimm", [False, True])
def test_limits_of_a_rate(rate: dict[str, int], data: float, address: float, dimm: bool) -> None:
    got, notes = _limits(data_rate={"ddr3": rate}, **({"topology": {"ddr3": "dimm"}} if dimm else {}))
    assert got == {"DQ_lane0": data, "ADDR_CMD": address}
    assert any(f"skew limits for {rate['actual']} Mb/s" in n and f"dq_lane +/-{data:g} ps" in n for n in notes)


def test_without_a_rate_the_highest_counts() -> None:
    got, notes = _limits()
    assert got == {"DQ_lane0": 5, "ADDR_CMD": 25}
    assert any("for the highest rate" in n and "Table 68" in n and "Table 69" in n for n in notes)


def test_the_highest_rate_is_the_pack_s_own_limit() -> None:
    """UG586 gives 5 and 25 ps in its rules, and in both tables where all three rates are the same."""
    pack = load_pack(find_pack("ddr3"))
    own = {t.name: t.max_skew for t in pack.templates}
    for d in pack.derating:
        for name in d.templates:
            limit = own[name]
            assert limit is not None
            assert {rows[r][d.memory.index(r)] for r, rows in d.fpga.items()} == {limit.value}


def test_a_lower_rate_is_never_tighter() -> None:
    for d in load_pack(find_pack("ddr3")).derating:
        for rows in d.fpga.values():
            for column in range(len(d.memory)):
                values = [v for r in sorted(rows, reverse=True) if (v := rows[r][column]) is not None]
                assert values == sorted(values)
            for row in rows.values():
                known = [v for v in row if v is not None]
                assert known == sorted(known, reverse=True)


@pytest.mark.parametrize(
    ("data", "said"),
    [
        ({"includes": ["ddr3"], "data_rate": {"ddr3": _rate(1600, 1333, 1600)}}, "no limit for 1600 Mb/s"),
        ({"includes": ["ddr3"], "data_rate": {"ddr3": _rate(1600, 1600, 1866)}}, "no limit for 1866 Mb/s"),
        ({"includes": ["ddr3"], "data_rate": {"ddr3": _rate(600, 1600, 600)}}, "no limit for 600 Mb/s"),
        ({"includes": ["ecp5-ddr3"], "data_rate": {"ecp5-ddr3": _rate(800, 800, 800)}}, "no limits for lower rates"),
        ({"includes": ["ddr3"], "data_rate": {"ddr4": _rate(1600, 1600, 1600)}}, "not in includes: ddr4"),
        ({"includes": ["ddr3"], "data_rate": {"ddr3": _rate(1600, 1600, 0)}}, "data_rate"),
    ],
)
def test_errors(data: dict[str, object], said: str) -> None:
    with pytest.raises(ConstraintsError, match=said):
        resolve(constraints_from_data(data), BoardBuilder().build())


def test_a_short_row_is_refused() -> None:
    source = {"document": "d", "revision": "1", "section": "s"}
    with pytest.raises(ValueError, match="one value per memory rating"):
        Derating.model_validate(
            {"templates": ["a"], "memory": [2, 1], "fpga": {2: {2: [1.0]}}, "source": source, "verified": True}
        )


@pytest.mark.parametrize(("actual", "found"), [(1600, ["DQ0"]), (1333, [])])
def test_findings_follow_the_rate(actual: int, found: list[str], tmp_path: Path) -> None:
    """5 mm more than the strobe: past 5 ps, within 67.6 ps."""
    b = BoardBuilder()
    for i, (net, x) in enumerate({"DQ0": 25, "DQS0_P": 20, "DQS0_N": 20}.items()):
        b.pad("U1", f"{i}", net, (0, i)).pad("U2", f"{i}", net, (x, i)).track(net, [(0, i), (x, i)])
    path = tmp_path / "c.yaml"
    path.write_text(
        "version: 1\nincludes: [ddr3]\nendpoints: {'*': [U1, U2]}\n"
        f"data_rate: {{ddr3: {{fpga: 1600, memory: 1600, actual: {actual}}}}}\n"
    )
    report: Report = run_board(b.build(), "b", 1, path)
    assert [f.subject for f in report.findings if f.rule_id == "t1.skew"] == found
