# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-75/01 (D-313): the skew limits of a pack for the rate the memory runs at."""

from __future__ import annotations

from pathlib import Path

import pytest

from skewgate.board.model import Board
from skewgate.constraints.init import build
from skewgate.constraints.model import ConstraintsError, constraints_from_data
from skewgate.constraints.packs import find_pack, load_pack, resolve
from skewgate.constraints.schema import Derating
from skewgate.pipeline import run_board
from skewgate.report.model import Report
from tests.fixtures.builder import BoardBuilder


def _rate(fpga: int, memory: int, actual: int) -> dict[str, int]:
    return {"fpga": fpga, "memory": memory, "actual": actual}


def _limits(pack: str = "ddr3", **more: object) -> tuple[dict[str, float], list[str]]:
    b = BoardBuilder()
    for net in ("DQ0", "DQS0_P", "DQS0_N", "A0", "CK_P", "CK_N"):
        b.pad("U1", net, net, (0, 0))
    got, notes = resolve(constraints_from_data({"includes": [pack], **more}), b.build())
    skews = {g.name: g.max_skew for g in got.spec.groups}
    documents = {s.source.document.split()[1] for s in skews.values() if s is not None}
    assert documents == {{"ddr3": "UG586", "zynq-ps-ddr3": "UG933"}.get(pack, "UG583")}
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
    got, notes = _limits(data_rate={"ddr3": rate}, topology={"ddr3": "dimm"} if dimm else {})
    assert got == {"DQ_lane0": data, "ADDR_CMD": address}
    assert any(f"skew limits for {rate['actual']} Mb/s" in n and f"dq_lane +/-{data:g} ps" in n for n in notes)


def test_without_a_rate_the_highest_counts() -> None:
    got, notes = _limits()
    assert got == {"DQ_lane0": 5, "ADDR_CMD": 25}
    assert any("for the highest rate" in n and "Table 68" in n and "Table 69" in n for n in notes)


@pytest.mark.parametrize(
    ("pack", "rate", "data", "address"),
    [
        ("ultrascale-ddr3", _rate(2133, 1333, 1333), 87, 77),  # the example of UG583 p. 353
        ("ultrascale-ddr3", _rate(1866, 1866, 1866), 10, 8),
        ("ddr4", _rate(2666, 2666, 2666), 10, 8),
        ("ddr4", _rate(2400, 3200, 1866), 84, 149),
        ("ddr4", _rate(2667, 2400, 2400), 24, 43),
        ("zynq-ps-ddr3", _rate(1066, 1600, 1066), 50, 103),
        ("zynq-ps-ddr3", _rate(1333, 1600, 1333), 15, 30),  # DDR3L; UG933 gives 38 for DDR3 (D-314)
    ],
)
def test_limits_of_other_guides(pack: str, rate: dict[str, int], data: float, address: float) -> None:
    got, notes = _limits(pack, data_rate={pack: rate})
    assert list(got.values()) == [data, address]
    assert any(f"skew limits for {rate['actual']} Mb/s" in n for n in notes)
    assert list(_limits(pack)[0].values()) != [data, address] or rate["actual"] == rate["fpga"]


PACKS = ("ddr3", "ddr4", "ultrascale-ddr3", "zynq-ps-ddr3")


@pytest.mark.parametrize("name", PACKS)
def test_the_highest_rate_is_the_pack_s_own_limit(name: str) -> None:
    """The guides give the same limit in their rules and in both tables where all three rates are the same."""
    pack = load_pack(find_pack(name))
    own = {t.name: t.max_skew for t in pack.templates}
    for d in pack.derating:
        for name in d.templates:
            limit = own[name]
            assert limit is not None
            same = {r: rows[r][d.memory.index(r)] for r, rows in d.fpga.items()}
            if (pack.pack.name, limit.value) == ("ultrascale-ddr3", 8):
                assert same.pop(800) == 150  # as UG583 Table 158 prints it
            assert set(same.values()) == {limit.value}


@pytest.mark.parametrize("name", PACKS)
def test_a_lower_rate_is_never_tighter(name: str) -> None:
    for d in load_pack(find_pack(name)).derating:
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


def _bus(value: str, memories: int) -> Board:
    """From U1 to `memories` devices in a row: a byte with its strobe each, twelve addresses and the clock to all. DQ0
    is 5 mm and A0 7 mm longer than its reference."""
    b = BoardBuilder(copper=4)
    at = {n: k for k in range(memories) for n in (f"DM{k}", f"DQS{k}_P", f"DQS{k}_N")}
    at |= {f"DQ{i}": i // 8 for i in range(8 * memories)}  # the device of a net that goes to one alone
    addr = [*(f"A{i}" for i in range(12)), "BA0", "RAS_N", "CAS_N", "WE_N", "CK_P", "CK_N"]
    for i, net in enumerate([*at, *addr]):
        start = -{"DQ0": 5, "A0": 7}.get(net, 0)
        devices = [at[net]] if net in at else list(range(memories))
        b.pad("U1", f"{i}", net, (start, i)).track(net, [(start, i), *((20 + 20 * k, i) for k in devices)])
        for k in devices:
            b.pad(f"U{k + 2}", f"{i}", net, (20 + 20 * k, i))
    for k in range(memories):
        b.value(f"U{k + 2}", "MT41K256M8")
    return b.value("U1", value).build()


HINT = "# data_rate: {ddr3: {fpga: , memory: , actual: }}"


@pytest.mark.parametrize("memories", [1, 2])
def test_init_asks_for_the_rate(memories: int, tmp_path: Path) -> None:
    """phase-75/03: a line to fill in, and what the board says; the groups init writes per device follow the rate."""
    board = _bus("XC7K160T-2FFG676", memories)
    made = build(board, "x.kicad_pcb")
    (note,) = [n for n in made.notes if n.startswith("data_rate: ")]
    assert "U1 XC7K160T-2FFG676; U2" in note and note.endswith("MT41K256M8")
    assert sum(line.startswith(HINT) for line in made.text.splitlines()) == 1

    path = tmp_path / "c.yaml"
    path.write_text(made.text)
    first = run_board(board, "x", 1, path)
    skews = [f for f in first.findings if f.rule_id == "t1.skew"]
    assert sorted(f.subject for f in skews) == ["A0"] * memories + ["DQ0"]
    (asked,) = [m for m in first.missing_input if m.startswith("data rate of the memory")]
    assert f"{len(skews)} of {len(skews)} t1.skew finding(s)" in asked and "UG586" in asked

    path.write_text(made.text.replace(HINT, "data_rate: {ddr3: {fpga: 1600, memory: 1600, actual: 1333}}"))
    second = run_board(board, "x", 1, path)
    assert not [f for f in second.findings if f.rule_id == "t1.skew"]
    assert not [m for m in second.missing_input if m.startswith("data rate")]
    assert any("also in" in n for n in second.notes) == (memories > 1)


@pytest.mark.parametrize("value", ["LFE5U-85F", "STM32MP157", "FPGA"])
def test_init_asks_only_for_amd_parts(value: str) -> None:
    made = build(_bus(value, 1), "x.kicad_pcb")
    assert "# data_rate" not in made.text and not [n for n in made.notes if n.startswith("data_rate")]


def test_what_a_lower_rate_cannot_change(tmp_path: Path) -> None:
    """Past the widest limit of the table, or on a limit of the board's own: not counted."""
    b = BoardBuilder()
    for i, (net, x) in enumerate({"DQ0": 25, "DQ1": 60, "DQS0_P": 20, "DQS0_N": 20, "X": 30, "Y": 20}.items()):
        b.pad("U1", f"{i}", net, (0, i)).pad("U2", f"{i}", net, (x, i)).track(net, [(0, i), (x, i)])
    path = tmp_path / "c.yaml"
    path.write_text(
        "version: 1\nincludes: [ddr3]\nendpoints: {'*': [U1, U2]}\ngroups:\n"
        "  - {name: own, nets: [X, Y], relative_to: DQS0, max_skew: 5 ps, verified: true, "
        "source: {document: ours, revision: '1', section: s}}\n"
    )
    report = run_board(b.build(), "b", 1, path)
    assert [f.subject for f in report.findings if f.rule_id == "t1.skew"] == ["DQ0", "DQ1", "X"]
    assert "1 of 3 t1.skew finding(s)" in " ".join(report.missing_input)
