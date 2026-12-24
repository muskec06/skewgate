# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-52/01 (D-234): the LPDDR4 pack, UG583 v1.29 Tables 48 to 54, and its groups from the usual net names."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from skewgate.constraints import constraints_from_data
from skewgate.constraints.packs import find_pack, load_pack, resolve
from skewgate.constraints.pairs import complement, find_pair, pair_base, partner
from skewgate.constraints.schema import Group
from skewgate.pipeline import run_board
from tests.fixtures.builder import BoardBuilder

COMMANDS = [*(f"CA{i}" for i in range(6)), "CS0", "CKE0"]


def _channels(pairs: str, cks: tuple[str, ...] = ("A", "B")) -> list[str]:
    """Both channels, a pair written as `pairs`: {n} name, {s} side, {c} channel."""
    out = [f"{n}_{c}" for c in cks for n in COMMANDS]
    for c in "AB":
        out += [f"DQ{i}_{c}" for i in range(16)] + [f"DMI{i}_{c}" for i in (0, 1)]
        out += [pairs.format(n=f"DQS{i}", s=s, c=c) for i in (0, 1) for s in (0, 1)]
    return out + [pairs.format(n="CK", s=s, c=c) for c in cks for s in (0, 1)]


def _named(nets: list[str], sides: str) -> list[str]:
    return [f"LP4_{n.replace('<0>', sides[0]).replace('<1>', sides[1])}" for n in nets]


def _groups(nets: list[str]) -> tuple[dict[str, Group], list[str]]:
    b = BoardBuilder()
    for i, net in enumerate(nets):
        b.track(net, [(0.0, float(i)), (10.0, float(i))])
    data = {"includes": ["lpddr4"], "prefixes": {"lpddr4": "LP4_"}}
    c, notes = resolve(constraints_from_data(data), b.build())
    return {g.name: g for g in c.spec.groups}, notes


def test_values_and_sources() -> None:
    pack = load_pack(find_pack("lpddr4"))
    t = {g.name: g for g in pack.templates}
    assert t["dq_lane"].max_skew is not None and t["dq_lane"].max_skew.value == 5.0
    assert t["addr_cmd"].max_skew is not None and t["addr_cmd"].max_skew.value == 8.0
    lag = t["dqs_pair"]
    assert lag.min_clock_lag is not None and lag.max_clock_lag is not None
    assert (lag.min_clock_lag.value, lag.max_clock_lag.value) == (-500.0, 2500.0)
    assert {i.name.removeprefix("lpddr4-"): i.target.value for i in pack.impedance} == {
        "single-ended": 39.0,
        "breakout": 50.0,
        "differential": 76.0,
        "differential-breakout": 86.0,
    }
    assert all("LPDDR4" in e.source.section and "UG583" in e.source.document for e in pack.templates if e.source)


@pytest.mark.parametrize(
    ("form", "sides"),
    [("{n}_{c}_<{s}>", "PN"), ("{n}_<{s}>_{c}", "TC"), ("{n}_<{s}>_{c}", "tc")],
    ids=["DQS0_A_P", "DQS0_T_A", "DQS0_t_A"],
)
def test_two_channels(form: str, sides: str) -> None:
    groups, notes = _groups(_named(_channels(form), sides))
    assert sorted(groups) == sorted(
        [f"DQ_lane{i}_{c}" for i in (0, 1) for c in "AB"]
        + [f"DQS{i}_{c}_pair" for i in (0, 1) for c in "AB"]
        + ["ADDR_CMD_A", "ADDR_CMD_B", "CK_pair"]
    )
    assert not notes
    for c in "AB":
        assert groups[f"ADDR_CMD_{c}"].relative_to == f"LP4_CK_{c}" and len(groups[f"ADDR_CMD_{c}"].nets) == 8
        for i in (0, 1):
            lane, strobe = groups[f"DQ_lane{i}_{c}"], groups[f"DQS{i}_{c}_pair"]
            assert lane.relative_to == f"LP4_DQS{i}_{c}" and len(lane.nets) == 9
            assert strobe.clock == f"LP4_CK_{c}" and len(strobe.nets) == 2
    assert len(groups["CK_pair"].nets) == 4


def test_numbered_through_with_shared_commands() -> None:
    nets = [f"DQ{i}" for i in range(32)] + [f"DM{i}" for i in range(4)] + [*COMMANDS, "CK_P", "CK_N"]
    groups, notes = _groups([f"LP4_{n}" for n in [*nets, *(f"DQS{i}_{s}" for i in range(4) for s in "PN")]])
    assert not notes and len(groups["ADDR_CMD"].nets) == 8 and groups["ADDR_CMD"].relative_to == "LP4_CK"
    assert all(len(groups[f"DQ_lane{i}"].nets) == 9 for i in range(4))
    assert {groups[f"DQS{i}_pair"].clock for i in range(4)} == {"LP4_CK"}


def test_names_of_the_controller() -> None:
    """Table 47: A0 to A5 go to channel A, their copy A10 to A15 to channel B, with CK0 and CK1 (Table 46)."""
    nets = [f"A{i}" for i in (*range(6), *range(10, 16))] + ["CS0", "CKE0"]
    nets += [f"CK{i}_{s}" for i in (0, 1) for s in "PN"] + [f"DQS{i}_{s}" for i in range(4) for s in "PN"]
    groups, notes = _groups([f"LP4_{n}" for n in [*nets, *(f"DQ{i}" for i in range(32))]])
    assert not notes
    assert [(groups[f"ADDR_CMD{x}"].relative_to, len(groups[f"ADDR_CMD{x}"].nets)) for x in ("_A", "_B", "")] == [
        ("LP4_CK0", 6),
        ("LP4_CK1", 6),
        ("LP4_CK0", 2),
    ]
    assert [groups[f"DQS{i}_pair"].clock for i in range(4)] == ["LP4_CK0", "LP4_CK0", "LP4_CK1", "LP4_CK1"]


def test_a_shared_clock_with_channels_of_data() -> None:
    groups, notes = _groups(_named([*_channels("{n}_{c}_<{s}>", ()), *COMMANDS, "CK_<0>", "CK_<1>"], "PN"))
    assert not notes and groups["DQS1_B_pair"].clock == "LP4_CK" and groups["ADDR_CMD"].relative_to == "LP4_CK"


def test_skew_is_found(tmp_path: Path) -> None:
    nets = _named(_channels("{n}_<{s}>_{c}"), "TC")
    b = BoardBuilder()
    for i, net in enumerate(nets):
        end = 23.0 if net in ("LP4_DQ3_B", "LP4_CA2_A") else 20.0
        b.pad("U1", str(i), net, (0.0, float(i))).pad("U2", str(i), net, (end, float(i)))
        b.track(net, [(0.0, float(i)), (end, float(i))])
    data = {"includes": ["lpddr4"], "prefixes": {"lpddr4": "LP4_"}, "endpoints": {"*": ["U1", "U2"]}}
    path = tmp_path / "constraints.yaml"
    path.write_text(yaml.safe_dump({"version": 1, **data}), encoding="utf-8")
    report = run_board(b.build(), "lp4", 1, path)
    found = {f.subject for f in report.findings if f.rule_id == "t1.skew"}
    assert found == {"LP4_DQ3_B", "LP4_CA2_A"}


@pytest.mark.parametrize("net", ["DQS0_T_A", "CK_T_B", "DQS1_t_A", "CK0_P_A"])
def test_pairs_with_the_channel_last(net: str) -> None:
    other = complement(net)
    assert other and partner(other, {net}) == net and find_pair(pair_base(net), {net, other}) == (net, other)


@pytest.mark.parametrize("net", ["USB_P_A", "DQS0_A", "CK_A"])
def test_other_names_with_a_channel_are_no_pair_side(net: str) -> None:
    other = complement(net)
    assert other is None or not other.endswith("_A")
