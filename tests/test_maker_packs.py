# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-55/02 (D-245): the limits of Altera, Efinix and Gowin, and which parts get them."""

from __future__ import annotations

from pathlib import Path

import pytest

from skewgate.constraints import ConstraintsError
from skewgate.constraints.init import FAMILIES, MAKER_PACKS, build
from skewgate.constraints.packs import find_pack, load_pack
from skewgate.pipeline import run_board
from tests.fixtures.builder import BoardBuilder
from tests.test_lpddr4_init import _add, _made  # pyright: ignore[reportPrivateUsage]
from tests.test_polarfire_pack import _ddr, _pack  # pyright: ignore[reportPrivateUsage]

MIL = 0.165  # ps, Gowin TN662 4.4.6: 1000 mil are about 165 ps
SKEWS = {  # data to DQS, address and command, inside the CK pair, inside the DQS pair
    "altera-ddr3": (10, 20, 2, None),
    "altera-ddr3-balanced": (10, 50, 2, None),
    "efinix-lpddr4": (75, 100, 1, 1),
    "gowin-ddr3": (40 * MIL, 40 * MIL, 10 * MIL, 10 * MIL),
}
LAGS = {"altera-ddr3": (0, None), "efinix-lpddr4": (0, 350)}
OHMS = {"efinix-lpddr4": [40, 80], "gowin-ddr3": [50, 100]}
PARTS = {
    "10CX220YF780I5G": "altera-ddr3",
    "10AX115S2F45I1SG": "altera-ddr3",
    "5SGXEA7N2F45C2N": "altera-ddr3",
    "5AGZME5K2F40C3N": "altera-ddr3",
    "5CSEBA6U23I7": "altera-ddr3-balanced",
    "5CEBA4F23C8N": "altera-ddr3-balanced",
    "5CGXFC5C6F27C7N": "altera-ddr3-balanced",
    "5AGXMA5G4F31C5N": "altera-ddr3-balanced",
    "GW2A-LV18PG256C8/I7": "gowin-ddr3",
    "GW5AT-LV60UG225": "gowin-ddr3",
    "GW5A-LV25UG324": "gowin-ddr3",
}


@pytest.mark.parametrize("name", sorted(SKEWS))
def test_limits(name: str) -> None:
    pack = load_pack(find_pack(name))
    t = {g.name: g for g in pack.templates}
    got = [t["dq_lane"].max_skew, t["addr_cmd"].max_skew, t["diff_pair"].max_pair_skew, t["dqs_pair"].max_pair_skew]
    assert [q and q.value for q in got] == [w and pytest.approx(w) for w in SKEWS[name]]
    lag = t["dqs_pair"]
    assert tuple(q and q.value for q in (lag.min_clock_lag, lag.max_clock_lag)) == LAGS.get(name, (None, None))
    assert [i.target.value for i in pack.impedance if i.target] == OHMS.get(name, [])
    assert all(i.tolerance and i.tolerance.value == 10 for i in pack.impedance)
    delays = [t[n].max_delay for n in ("dq_lane", "addr_cmd")]
    assert [d and d.value for d in delays] == ([500, 500] if name == "efinix-lpddr4" else [None, None])
    assert name in MAKER_PACKS and pack.pack.notes


@pytest.mark.parametrize("part", sorted(PARTS))
def test_ddr3_parts(part: str) -> None:
    name = PARTS[part]
    result, groups, _ = _made(_ddr("ddr3", part))
    assert result.packs == [name]
    assert not any("limits are AMD's" in n for n in result.notes)
    skew = {n[:7]: g.max_skew.value for n, (_, g) in groups.items() if g.max_skew}
    assert skew == {"DQ_lane": pytest.approx(SKEWS[name][0]), "ADDR_CM": pytest.approx(SKEWS[name][1])}
    refs = {n[:7]: g.relative_to for n, (_, g) in groups.items() if g.max_skew}
    assert refs["DQ_lane"] and bool(refs["ADDR_CM"]) == (name != "gowin-ddr3")


@pytest.mark.parametrize("part", ["Ti180M484", "TJ375N1156", "Tz170J484"])
def test_efinix_lpddr4(part: str) -> None:
    b = BoardBuilder()
    _add(b, "LP4_{f}")
    result, groups, _ = _made(b.value("U1", part).build())
    assert result.packs == ["efinix-lpddr4"]
    assert not any("limits are AMD's" in n for n in result.notes)
    lags = [g for n, (_, g) in groups.items() if n.startswith("DQS")]
    assert len(lags) == 4 and all(g.clock and g.max_clock_lag and g.max_clock_lag.value == 350 for g in lags)


@pytest.mark.parametrize(
    "value", ["TI180", "TPS62130", "5CE", "10A", "GW1N-9", "10M50DAF484", "XC7A100T", "MT41K256M16"]
)
def test_other_parts(value: str) -> None:
    makers = [f for k, f in FAMILIES.items() if k in ("altera", "altera-balanced", "efinix", "gowin")]
    assert not any(f.part.search(value) for f in makers)


def test_one_family_per_part() -> None:
    for part in (*PARTS, "Ti180M484", "XC7A100T-2FGG484", "LFE5U-85F", "MPFS250T"):
        assert sum(bool(f.part.search(part)) for f in FAMILIES.values()) == 1, part


def test_address_nets_are_matched_to_each_other(tmp_path: Path) -> None:
    """Gowin: a long clock is no finding, one long address net is."""
    b = BoardBuilder()
    nets = ["DQ0", "DQS0_P", "DQS0_N", *(f"A{i}" for i in range(6)), "CK_P", "CK_N"]
    ends = {"A5": 22.0, "CK_P": 30.0, "CK_N": 30.0}
    for i, n in enumerate(nets):
        x = ends.get(n, 20.0)
        b.pad("U1", str(i), n, (0, i)).pad("U2", str(i), n, (x, i)).track(n, [(0, i), (x, i)])
    path = tmp_path / "c.yaml"
    path.write_text("version: 1\nincludes: [gowin-ddr3]\n")
    found = [f for f in run_board(b.build(), "b", 1, path).findings if f.rule_id == "t1.skew"]
    assert [f.subject for f in found] == ["A5"]


def test_within_errors(tmp_path: Path) -> None:
    with pytest.raises(ConstraintsError, match="within needs derive_from"):
        load_pack(_pack(tmp_path, "a", within=["addr_cmd"]))
    names = ("dq_lane", "addr_cmd", "dqs_pair", "diff_pair")
    source = {"document": "d", "revision": "1", "section": "1"}
    templates = [{"name": n, "nets": ["<template>"], "max_skew": "5 ps", "source": source} for n in names]
    with pytest.raises(ConstraintsError, match="within names"):
        load_pack(_pack(tmp_path, "b", derive_from="ddr3", templates=templates, within=["other"]))


def test_ddr4_on_arria10_says_whose_limits() -> None:
    result = build(_ddr("ddr4", "10AX115S2F45I1SG"), "b.kicad_pcb")
    assert result.packs[0] == "ddr4"
    assert any(n.startswith("memory pack ddr4: its limits are AMD's") for n in result.notes)
