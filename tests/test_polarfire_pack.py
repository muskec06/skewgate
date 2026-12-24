# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-53/01, 54/01 (D-240): Microchip's limits for PolarFire, and packs that share derive rules."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from skewgate.board.model import Board
from skewgate.constraints import ConstraintsError
from skewgate.constraints.init import build
from skewgate.constraints.packs import find_pack, load_pack, resolve
from skewgate.constraints.schema import Group
from skewgate.pipeline import run_board
from tests.fixtures.builder import BoardBuilder
from tests.test_lpddr4_init import _add, _made  # pyright: ignore[reportPrivateUsage]

PACK = "polarfire-lpddr4"
PART = "MPFS250T-FCVG484"


def _board(value: str = PART, name: str = "LP4_{f}") -> Board:
    b = BoardBuilder()
    _add(b, name)
    return b.value("U1", value).build()


def test_limits() -> None:
    pack = load_pack(find_pack(PACK))
    t = {g.name: g for g in pack.templates}
    skew = {n: g.max_skew.value for n, g in t.items() if g.max_skew}
    assert skew == {"dq_lane": 50.0, "addr_cmd": 50.0}
    lag = t["dqs_pair"]
    assert lag.min_clock_lag and lag.max_clock_lag and (lag.min_clock_lag.value, lag.max_clock_lag.value) == (-100, 100)
    assert all(g.max_pair_skew is None for g in pack.templates)  # the guide has no number
    delay = t["dq_lane"].max_delay
    assert delay and delay.value == pytest.approx(2 * 25.4 * 6.5, abs=0.5)
    bands = {i.name: (i.target.value, i.tolerance.value) for i in pack.impedance if i.target and i.tolerance}
    for name, low, high in ((f"{PACK}-single-ended", 40, 50), (f"{PACK}-differential", 80, 100)):
        target, tolerance = bands[name]
        assert target * (1 - tolerance / 100) == pytest.approx(0.9 * low, abs=0.1)
        assert target * (1 + tolerance / 100) == pytest.approx(1.1 * high, abs=0.1)


def test_the_groups_are_those_of_lpddr4() -> None:
    assert load_pack(find_pack(PACK)).derive == load_pack(find_pack("lpddr4")).derive


@pytest.mark.parametrize("name", ["LP4_{f}", "/w{i}"])
def test_init_takes_the_makers_pack(name: str) -> None:
    result, groups, _ = _made(_board(name=name))
    assert result.packs == [PACK]
    assert not any("limits are AMD's" in n for n in result.notes)
    lanes = [g for n, (_, g) in groups.items() if n.startswith("DQ_lane")]
    assert len(lanes) == 4 and all(g.max_skew and g.max_skew.value == 50 and g.relative_to for g in lanes)


def test_two_memories() -> None:
    b = BoardBuilder()
    for n in (0, 1):
        _add(b, f"X{n}_{{f}}", ref=f"U{n + 2}")
    result, groups, _ = _made(b.value("U1", PART).build())
    limits = {g.max_skew.value for _, g in groups.values() if isinstance(g, Group) and g.max_skew}
    assert result.packs == [PACK] and limits == {50.0}


@pytest.mark.parametrize("value", ["XMPFS250T", "SMPF100", "TMPF3904"])
def test_other_parts_are_no_polarfire(value: str) -> None:
    assert build(_board(value), "b.kicad_pcb").packs == ["lpddr4"]


COMMANDS = ("BA0", "BA1", "RAS_N", "CAS_N", "WE_N", "CS_N", "CKE", "ODT")


def _ddr(kind: str, value: str, buses: tuple[str, ...] = ("D_",)) -> Board:
    more = ("BA2",) if kind == "ddr3" else ("BG0", "ACT_N")
    b = BoardBuilder()
    for k, prefix in enumerate(buses):
        nets = [*(f"DQ{i}" for i in range(16)), *(f"DQS{i}_{s}" for i in (0, 1) for s in "PN"), "DM0", "DM1"]
        nets += [*(f"A{i}" for i in range(14)), *COMMANDS, *more, "CK_P", "CK_N"]
        for i, n in enumerate(nets):
            b.pad("U1", f"{k}-{i}", prefix + n, (0, i + 60 * k)).pad(f"U{k + 2}", str(i), prefix + n, (9, i + 60 * k))
    return b.value("U1", value).build()


@pytest.mark.parametrize("kind", ["ddr3", "ddr4"])
@pytest.mark.parametrize("buses", [("D_",), ("P_", "Q_")])
def test_ddr3_and_ddr4(kind: str, buses: tuple[str, ...]) -> None:
    result, groups, _ = _made(_ddr(kind, "MPF300T-FCG1152", buses))
    assert result.packs == [f"polarfire-{kind}"]
    assert not any("limits are AMD's" in n for n in result.notes)
    skew = {n[:7]: g.max_skew.value for n, (_, g) in groups.items() if g.max_skew}
    assert skew == {"DQ_lane": 25.0, "ADDR_CM": 100.0}
    assert sum(len(nets) for n, (nets, _) in groups.items() if n.startswith("DQ_lane")) == 18 * len(buses)
    assert all(g.relative_to for _, g in groups.values() if g.max_skew)
    assert all(g.max_pair_skew is None and g.max_clock_lag is None for _, g in groups.values())


@pytest.mark.parametrize("kind", ["ddr3", "ddr4"])
def test_the_lanes_are_those_of_the_base_pack(kind: str) -> None:
    pack = load_pack(find_pack(f"polarfire-{kind}"))
    assert pack.derive == load_pack(find_pack(kind)).derive
    low, high = {"ddr3": (0.9 * 40, 1.1 * 50), "ddr4": (45.0, 55.0)}[kind]
    (single,) = [i for i in pack.impedance if not i.differential]
    assert single.target and single.tolerance
    band = [single.target.value * (1 + k * single.tolerance.value / 100) for k in (-1, 1)]
    assert band == pytest.approx([low, high], abs=0.1)


def test_ddr4_on_ecp5_says_whose_limits() -> None:
    """Lattice's DDR3 pack is no DDR4 pack: AMD's limits, and a note that they are."""
    result = build(_ddr("ddr4", "LFE5UM5G-85F"), "b.kicad_pcb")
    assert result.packs[0] == "ddr4"
    assert any(n.startswith("memory pack ddr4: its limits are AMD's") and "U1" in n for n in result.notes)


def test_the_length_limit_is_checked(tmp_path: Path) -> None:
    """Lanes of 90 mm are longer than two inches."""
    b = BoardBuilder()
    nets = _add(b, "LP4_{f}")
    pads = {(p.refdes, p.net): p.position for p in b.build().pads}
    for net in nets.values():
        if net.startswith("LP4_DQ0_"):
            b.track(net, [(p.x, p.y) for p in (pads["U2", net], pads["U1", net])])
    board = b.value("U1", PART).build()
    path = tmp_path / "c.yaml"
    path.write_text(build(board, "b.kicad_pcb").text)
    found = [f for f in run_board(board, "b", 1, path).findings if f.rule_id == "t1.delay_range"]
    assert {f.subject for f in found} == {"LP4_DQ0_A", "LP4_DQ0_B"} and all(f.limit == 330 for f in found)


def _pack(folder: Path, name: str, **more: object) -> Path:
    data: dict[str, object] = {"version": 1, "pack": {"name": name, "title": name}}
    path = folder / f"{name}.yaml"
    path.write_text(yaml.safe_dump(data | more))
    return path


def test_derive_from_errors(tmp_path: Path) -> None:
    with pytest.raises(ConstraintsError, match="unknown template"):
        load_pack(_pack(tmp_path, "a", derive_from="lpddr4"))
    with pytest.raises(ConstraintsError, match="no derive rules"):
        load_pack(_pack(tmp_path, "b", derive_from="7series"))
    with pytest.raises(ConstraintsError, match="no nothere"):
        load_pack(_pack(tmp_path, "c", derive_from="nothere"))
    rule = [{"template": "t", "name": "T", "members": [{"regex": "(?P<prefix>)X"}]}]
    with pytest.raises(ConstraintsError, match="not both"):
        load_pack(_pack(tmp_path, "d", derive_from="lpddr4", derive=rule))


def test_resolve_reads_the_shared_rules() -> None:
    from skewgate.constraints import constraints_from_data

    c, _ = resolve(constraints_from_data({"version": 1, "includes": [PACK], "prefixes": {PACK: "LP4_"}}), _board())
    assert {"DQ_lane0_A", "ADDR_CMD_B", "DQS1_B_pair", "CK_pair"} <= {g.name for g in c.spec.groups}
