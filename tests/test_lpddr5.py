# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-73/03a (D-306): the LPDDR5 pack, UG863 v1.12, its groups, and init by names and by balls."""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

import pytest
import yaml

from skewgate.board.model import Board
from skewgate.constraints import constraints_from_data
from skewgate.constraints.init import FAMILIES, build
from skewgate.constraints.lpballs import LPDDR5_BALLS, lpddr4s, lpddr5s, memories
from skewgate.constraints.packs import find_pack, load_pack, resolve
from skewgate.constraints.pairs import find_pair
from skewgate.pipeline import run_board
from tests.fixtures.builder import BoardBuilder
from tests.test_lpddr4_init import _add, _made  # pyright: ignore[reportPrivateUsage]

ROWS: list[str] = [*"ABCDEFGHJKLMNPRTUVWY", "AA"]
MM = 0.0254


def _board(name: str = "LP5_{f}", value: str = "SoC", **kw: object) -> tuple[Board, dict[str, str]]:
    b = BoardBuilder()
    net = _add(b, name, balls=LPDDR5_BALLS, **kw)  # type: ignore[arg-type]
    return b.value("U1", value).build(), net


def _nets(channels: str = "AB") -> list[str]:
    out: list[str] = []
    for c in channels:
        out += [f"DQ{i}_{c}" for i in range(16)] + [f"DMI{i}_{c}" for i in (0, 1)] + [f"CA{i}_{c}" for i in range(7)]
        out += [f"CS0_{c}", *(f"{x}_{c}_{s}" for x in ("CK", "WCK0", "WCK1", "RDQS0", "RDQS1") for s in "PN")]
    return [f"LP5_{n}" for n in out]


def test_values_and_sources() -> None:
    pack = load_pack(find_pack("lpddr5"))
    t = {g.name: g for g in pack.templates}
    skew = {n: (g.min_skew and g.min_skew.value, g.max_skew.value) for n, g in t.items() if g.max_skew}
    assert skew == {"dq_lane": (None, 50), "dq_read": (0, 80), "addr": (None, 50), "cs": (None, 20)}
    assert {n: g.max_pair_skew.value for n, g in t.items() if g.max_pair_skew} == dict.fromkeys(
        ("diff_pair", "wck_pair", "rdqs_pair"), 2
    )
    lag = t["wck_pair"]
    assert lag.min_clock_lag and lag.max_clock_lag and (lag.min_clock_lag.value, lag.max_clock_lag.value) == (-50, 50)
    longest = {n: g.max_delay.value for n, g in t.items() if g.max_delay}
    assert longest == dict.fromkeys(set(t) - {"dq_read"}, pytest.approx(2000 * MM))
    assert all(g.with_package and g.source and "UG863" in g.source.document for g in t.values())
    bands = {
        i.name: (i.target.value * (1 - i.tolerance.value / 100), i.target.value * (1 + i.tolerance.value / 100))
        for i in pack.impedance
        if i.target and i.tolerance
    }
    assert bands == {
        "lpddr5-single-ended": pytest.approx((36, 44)),
        "lpddr5-breakout": pytest.approx((36, 55), abs=0.02),
        "lpddr5-differential": pytest.approx((67.5, 82.5)),
        "lpddr5-differential-breakout": pytest.approx((67.5, 100), abs=0.02),
    }


def test_the_table() -> None:
    assert len(LPDDR5_BALLS) == 315
    signals = Counter(f for f in LPDDR5_BALLS.values() if re.search(r"_[AB](_[PN])?$", f))
    assert set(signals.values()) == {1} and len(signals) == 2 * (16 + 2 + 8 + 7 + 2 + 2)
    swap = {"A": "B", "B": "A"}  # channel B is channel A turned about the middle of the package
    for ball, f in LPDDR5_BALLS.items():
        if m := re.search(r"_([AB])(?=_[PN]$|$)", f):
            row, column = re.fullmatch(r"([A-Z]+)(\d+)", ball).groups()  # type: ignore[union-attr]
            other = f"{ROWS[len(ROWS) - 1 - ROWS.index(row)]}{16 - int(column)}"
            assert LPDDR5_BALLS[other] == f[: m.start()] + "_" + swap[m[1]] + f[m.end() :]


@pytest.mark.parametrize("name", ["LP5_{f}", "/w{i}", "Net-(U1-P{i})"])
@pytest.mark.parametrize("shared", [False, True])
def test_every_ball_is_timed(name: str, shared: bool) -> None:
    board, net = _board(name, shared=shared)
    assert memories(board) == {"U2"} and not lpddr4s(board) and lpddr5s(board)[0].channels == "AB"
    result, groups, _ = _made(board)
    assert result.packs == ["lpddr5"] and ("names" in yaml.safe_load(result.text)) == (name != "LP5_{f}")
    names = {n.name for n in board.nets}

    def pair(x: str) -> set[str]:
        return {net[f"{x}_P"], net[f"{x}_N"]}

    def to(x: str) -> list[tuple[set[str], float]]:
        return [
            (nets, g.max_skew.value)
            for nets, g in groups.values()
            if g.max_skew and g.relative_to and set(find_pair(g.relative_to, names) or ()) == pair(x)
        ]

    for c in "AB":
        for k in (0, 1):
            want = {net[f"DQ{8 * k + i}_{c}"] for i in range(8)} | {net[f"DMI{k}_{c}"]}
            assert to(f"WCK{k}_{c}") == [(want, 50)] and to(f"RDQS{k}_{c}") == [(want, 80)]
            (wck,) = [g for nets, g in groups.values() if nets == pair(f"WCK{k}_{c}")]
            assert wck.clock and set(find_pair(wck.clock, names) or ()) == pair(f"CK_{c}")
        commands = to(f"CK_{c}")
        assert ({net[f"CA{i}_{c}"] for i in range(7)}, 50) in commands and ({net[f"CS0_{c}"]}, 20) in commands


def test_one_channel_and_no_rdqs() -> None:
    board, _ = _board(channels="A")
    assert lpddr5s(board)[0].channels == "A" and _made(board)[0].packs == ["lpddr5"]
    b = BoardBuilder()  # RDQS may be left out: no group for reads then
    for i, n in enumerate(n for n in _nets() if "RDQS" not in n):
        b.pad("U1", str(i), n, (0, i)).pad("U2", str(i), n, (9, i))
    _, groups, notes = _made(b.build())
    assert not notes and [n for n in groups if n.startswith("DQ_")] == [f"DQ_lane{k}_{c}" for c in "AB" for k in (0, 1)]


def test_a_ddr5_rdimm_is_no_lpddr5() -> None:
    """One half of a DDR5 RDIMM has CA0 to CA6 as well, but DQS and no WCK."""
    b = BoardBuilder()
    nets = [*(f"A_DQ{i}" for i in range(32)), *(f"A_DQS{i}_{s}" for i in range(4) for s in "PN")]
    for i, n in enumerate([*nets, *(f"A_CA{i}" for i in range(7)), "A_CK_P", "A_CK_N"]):
        b.pad("U1", str(i), n, (0, i)).pad("J2", str(i), n, (9, i))
    result = build(b.build(), "b.kicad_pcb")
    assert result.packs == [] and any("A_CA0 to CA6" in n for n in result.notes)


@pytest.mark.parametrize(
    ("value", "said"),
    [
        ("XCVE2302-SFVA784", None),
        ("STM32MP257F", "its limits are AMD's for its own memory controllers"),
        ("XCZU3EG-SBVA484", "its limits are AMD's for Versal"),
        ("RK3576", "no such part was found"),
    ],
)
def test_whose_limits_they_are(value: str, said: str | None) -> None:
    result = build(_board(value=value)[0], "b.kicad_pcb")
    told = [n for n in result.notes if n.startswith("memory pack lpddr5")]
    assert "lpddr5" in result.packs and (said in told[0] if said else not told)
    assert any("package_delays" in n and "Vivado" in n for n in result.notes) == (said is None)


def test_versal_parts() -> None:
    rx = FAMILIES["versal"].part
    assert all(
        rx.search(p) for p in ("XCVE2302", "XCVM1802", "XCVC1902", "XCVP1202", "XCVH1582", "XAVE2602", "XQVM1802")
    )
    assert not any(rx.search(p) for p in ("XCVU13P", "XCVU440", "XCV1000E", "XC7VX690T", "XC5VLX50T"))


CASES = {  # net: change of its length in mm -> rule and group of the finding (about 6.6 ps/mm)
    "DQ3_A": (9.0, "t1.skew", {"DQ_lane0_A"}),
    "DQ4_A": (-2.0, "t1.skew", {"DQ_lane0_A_read"}),
    "CA2_B": (9.0, "t1.skew", {"ADDR_B"}),
    "CS0_B": (4.0, "t1.skew", {"CS_B"}),
    "CK_A_N": (1.0, "t1.pair_skew", {"CK_pair"}),
    "WCK1_B_N": (1.0, "t1.pair_skew", {"WCK1_B_pair"}),
    "RDQS1_A_N": (1.0, "t1.pair_skew", {"RDQS1_A_pair"}),
    "DQ9_B": (31.5, "t1.delay_range", {"DQ_lane1_B"}),
}


def _run(tmp_path: Path, change: dict[str, float], fpga: bool = False) -> dict[tuple[str, str], tuple[str, str]]:
    b = BoardBuilder()
    for i, net in enumerate(_nets()):
        base = 20.0 if re.search(r"DQ\d|DMI", net) else 19.0  # data a little later than RDQS
        end = base + change.get(net[4:], 0.0)
        b.pad("U1", f"A{i}", net, (0.0, float(i))).pad("U2", str(i), net, (end, float(i)))
        b.track(net, [(0.0, float(i)), (end, float(i))])
    data: dict[str, object] = {"version": 1, "includes": ["lpddr5"], "prefixes": {"lpddr5": "LP5_"}}
    data["endpoints"] = {"*": ["U1", "U2"]}
    if fpga:
        (tmp_path / "pkg.csv").write_text("pin,min_ps,max_ps\n" + "".join(f"A{i},50,60\n" for i in range(len(_nets()))))
        source = {"document": "test", "revision": "1", "section": "-"}
        data["fpga"] = [
            {"name": "FPGA", "refdes": "U1", "family": "versal", "package_delays": "pkg.csv", "source": source}
        ]
    path = tmp_path / "constraints.yaml"
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    report = run_board(b.build(), "lp5", 1, path)
    return {
        (f.rule_id, f.group or ""): (f.subject, f.severity.value) for f in report.findings if f.rule_id[:3] == "t1."
    }


def test_a_good_board_has_no_findings(tmp_path: Path) -> None:
    assert not [k for k in _run(tmp_path, {}) if k[1]]


@pytest.mark.parametrize("net", sorted(CASES))
def test_each_limit_finds_its_fault(tmp_path: Path, net: str) -> None:
    mm, rule, wanted = CASES[net]
    found = {k: v for k, v in _run(tmp_path, {net: mm}).items() if k[1] in wanted and k[0] == rule}
    assert {k[1] for k in found} == wanted
    # skew counts the package, which is not known here (D-297); the length of the trace does not
    assert {v[1] for v in found.values()} == {"error" if rule == "t1.delay_range" else "warning"}


def test_wck_too_late_for_the_clock(tmp_path: Path) -> None:
    found = _run(tmp_path, {"WCK0_A_P": 9.0, "WCK0_A_N": 9.0})
    assert ("t1.clock_lag", "WCK0_A_pair") in found


def test_with_package_delays_it_is_decided(tmp_path: Path) -> None:
    assert _run(tmp_path, {"CS0_B": 4.0}, fpga=True)[("t1.skew", "CS_B")][1] == "error"


def test_names_with_the_side_before_the_channel() -> None:
    nets = [re.sub(r"_([AB])_([PN])$", lambda m: f"_{'t' if m[2] == 'P' else 'c'}_{m[1]}", n) for n in _nets()]
    b = BoardBuilder()
    for i, n in enumerate(nets):
        b.track(n, [(0.0, float(i)), (10.0, float(i))])
    data = {"includes": ["lpddr5"], "prefixes": {"lpddr5": "LP5_"}}
    c, notes = resolve(constraints_from_data(data), b.build())
    assert not notes and {"WCK1_B_pair", "RDQS0_A_pair", "CK_pair"} <= {g.name for g in c.spec.groups}
