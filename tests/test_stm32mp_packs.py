# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-71/03 (D-293 to D-295): ST's limits for STM32MP1 and STM32MP2, as lengths, and which parts get them."""

from __future__ import annotations

from pathlib import Path

import pytest

from skewgate.board.model import Board
from skewgate.constraints import ConstraintsError, constraints_from_data
from skewgate.constraints.altium_rul import emit_altium_rul
from skewgate.constraints.init import FAMILIES, ST_PACKS, build
from skewgate.constraints.kicad_dru import emit_kicad_dru
from skewgate.constraints.packs import find_pack, load_pack, resolve
from skewgate.pipeline import run_board
from skewgate.report.write import device_parts
from tests.fixtures.builder import BoardBuilder
from tests.test_lpddr4_init import _add, _made  # pyright: ignore[reportPrivateUsage]
from tests.test_polarfire_pack import _ddr  # pyright: ignore[reportPrivateUsage]

MIL = 0.0254
PARTS = {
    "STM32MP157CAA3": "stm32mp1",
    "STM32MP135DAE7": "stm32mp1",
    "STM32MP255DAI3": "stm32mp2",
    "STM32MP235AAK3": "stm32mp2",
    "STM32MP215FAN3": "stm32mp21",
}


@pytest.mark.parametrize("name", ST_PACKS)
def test_limits(name: str) -> None:
    pack = load_pack(find_pack(name))
    t = {g.name: g for g in pack.templates}
    one, wide = name.startswith("stm32mp1-"), name.startswith("stm32mp21-")
    skew = t["dq_lane"].max_skew
    assert skew and skew.value == pytest.approx((40 if one else 56) * MIL)
    lags = {k: (g.min_clock_lag, g.max_clock_lag) for k, g in t.items()}
    window = {k: (a.value / MIL, b.value / MIL) for k, (a, b) in lags.items() if a and b}
    if one:
        assert window == {"dqs_pair": pytest.approx((0, 590)), "addr_cmd": pytest.approx((0, 40))}
        assert t["diff_pair"].max_delay and t["diff_pair"].max_delay.value == 120
    else:
        assert window == {"dqs_pair": pytest.approx((-872, 872) if wide else (-475, 475))}
        addr = t["addr_cmd"].max_skew
        assert addr and addr.value == pytest.approx(140 * MIL)
    between = t["diff_pair"].max_skew
    assert (between and between.value) == (pytest.approx(570 * MIL) if name.endswith("lpddr4") else None)
    assert all(g.max_pair_skew is None for g in pack.templates)  # ST does not allow equalizing inside a pair
    assert {lim.unit for g in pack.templates for _, lim in g.limits()} == {"mm"}
    assert [(i.target.value, i.tolerance.value) for i in pack.impedance if i.target and i.tolerance] == [
        (55, 10),
        (100, 10),
    ]


@pytest.mark.parametrize("part", sorted(PARTS))
@pytest.mark.parametrize("kind", ["ddr3", "ddr4", "lpddr4"])
def test_parts(part: str, kind: str) -> None:
    if kind == "lpddr4":
        b = BoardBuilder()
        _add(b, "LP4_{f}")
        board = b.value("U1", part).build()
    else:
        board = _ddr(kind, part)
    assert [k for k, f in FAMILIES.items() if f.part.search(part)] == [PARTS[part]]
    result, groups, _ = _made(board)
    if PARTS[part] == "stm32mp1" and kind != "ddr3":  # ST has no such memory on these parts
        assert result.packs == [kind] and any("limits are AMD's" in n for n in result.notes)
        return
    assert result.packs == [f"{PARTS[part]}-{kind}"] and "fpga:" not in result.text
    assert not any("limits are AMD's" in n or "family pack" in n for n in result.notes)
    assert any("store no die length" in n for n in result.notes)
    lanes = [g for n, (_, g) in groups.items() if n.startswith("DQ_lane")]
    assert lanes and all(g.relative_to and g.match_unit == "mm" for g in lanes)


@pytest.mark.parametrize("value", ["STM32MP1", "STM32H743", "STPMIC25", "STM32MP2"])
def test_other_parts(value: str) -> None:
    assert not any(f.part.search(value) for f in FAMILIES.values())


def _routed(value: str, ends: dict[str, float], die: dict[str, float] | None = None) -> Board:
    b = BoardBuilder()
    nets = ["DQ0", "DQ1", "DQS0_P", "DQS0_N", *(f"A{i}" for i in range(4)), "CK_P", "CK_N"]
    for i, n in enumerate(nets):
        x = ends.get(n, 30.0)
        b.pad("U1", str(i), n, (0, i), die_length=(die or {}).get(n)).pad("U2", str(i), n, (x, i))
        b.track(n, [(0, i), (x, i)])
    return b.value("U1", value).build()


def _yaml(tmp_path: Path, pack: str) -> Path:
    path = tmp_path / "c.yaml"
    path.write_text(f"version: 1\nincludes: [{pack}]\nendpoints: {{'*': [U1, U2]}}\n")
    return path


def test_addresses_are_shorter_than_the_clock(tmp_path: Path) -> None:
    """0 to 40 mil (1.016 mm) shorter: A1 is 0.5 mm longer than the clock, A2 is 1.5 mm shorter, A3 fits."""
    board = _routed("STM32MP157", {"A1": 30.5, "A2": 28.5, "A3": 29.1})
    report = run_board(board, "b", 1, _yaml(tmp_path, "stm32mp1-ddr3"))
    found = [(f.rule_id, f.subject, f.unit, f.measured) for f in report.findings if f.unit == "mm"]
    assert found == [
        ("t1.clock_lag", "A1", "mm", pytest.approx(-0.5)),
        ("t1.clock_lag", "A2", "mm", pytest.approx(1.5)),
    ]
    (row,) = report.devices
    cells = device_parts(row)
    assert cells[2] == "CK minus addr/cmd -0.50 to +1.50 mm, window 0 to 1.016 mm"
    assert cells[3] == "+0.00 mm, window 0 to 14.986 mm"  # the strobes alone


def test_the_package_counts(tmp_path: Path) -> None:
    """DQ1 is 2 mm longer on the board and as much shorter in the package."""
    path = _yaml(tmp_path, "stm32mp1-ddr3")
    die = {n: 4.0 for n in ("DQ0", "DQ1", "DQS0_P", "DQS0_N", "A0", "A1", "A2", "A3", "CK_P", "CK_N")}
    bare = run_board(_routed("STM32MP157", {"DQ1": 32.0}), "b", 1, path)
    assert [f.subject for f in bare.findings if f.rule_id == "t1.skew"] == ["DQ1"]
    whole = run_board(_routed("STM32MP157", {"DQ1": 32.0}, {**die, "DQ1": 2.0}), "b", 1, path)
    assert not [f for f in whole.findings if f.unit == "mm"]


def test_clock_length(tmp_path: Path) -> None:
    """A pair counts as the mean of P and N (D-299): 119.4 and 120.5 mm are 119.95."""
    ends = dict.fromkeys(("DQ0", "DQ1", "DQS0_P", "DQS0_N", "A0", "A1", "A2", "A3", "CK_P"), 119.4) | {"CK_N": 120.5}
    fine = run_board(_routed("STM32MP135", ends), "b", 1, _yaml(tmp_path, "stm32mp1-ddr3"))
    assert not [f for f in fine.findings if f.rule_id == "t1.delay_range"]
    ends |= {"CK_P": 120.0, "CK_N": 121.0}
    report = run_board(_routed("STM32MP135", ends), "b", 1, _yaml(tmp_path, "stm32mp1-ddr3"))
    f, other = [f for f in report.findings if f.rule_id == "t1.delay_range"]
    assert (f.subject, f.unit, f.measured, f.limit, other.subject) == ("CK_N", "mm", 120.5, 120, "CK_P")
    assert "the mean of P and N, this net 121.00" in f.message
    assert "length 120.50 mm above max 120 mm (120 mm); shorten by 0.50 mm" in f.message
    source = {"document": "d", "revision": "1", "section": "1"}
    with pytest.raises(ConstraintsError, match="both delays or both lengths"):
        constraints_from_data(
            {"groups": [{"name": "G", "nets": ["A"], "min_delay": "1 ps", "max_delay": "1 mm", "source": source}]}
        )


def test_two_memories_keep_their_clock() -> None:
    """Fly-by: the addresses to the second memory are held behind the clock there."""
    b = BoardBuilder()
    data = [[*(f"DQ{8 * k + i}" for i in range(8)), f"DM{k}", f"DQS{k}_P", f"DQS{k}_N"] for k in range(4)]
    bus = [*(f"A{i}" for i in range(14)), "BA0", "BA1", "BA2", "RAS_N", "CAS_N", "WE_N", "CS_N", "CKE", "ODT"]
    bus += ["CK_P", "CK_N"]
    y = 0
    for ref, nets in (("U2", data[0] + data[1]), ("U3", data[2] + data[3]), ("", bus)):
        for n in nets:
            y += 1
            b.pad("U1", str(y), n, (0, y))
            for r, x in (("U2", 20), ("U3", 40)):
                if ref in ("", r):
                    b.pad(r, str(y), n, (x, y))
    _, groups, _ = _made(b.value("U1", "STM32MP157").build())
    addr = {n: g for n, (_, g) in groups.items() if n.startswith("ADDR")}
    assert len(addr) == 2
    assert all(
        g.clock and g.max_skew is None and g.max_clock_lag and g.max_clock_lag.given == "40 mil" for g in addr.values()
    )


def test_an_fpga_with_the_memory_comes_first() -> None:
    def board(memory_at: str) -> Board:
        fpga, cpu = "XC7A100T-2FGG484", "STM32MP157CAA3"
        base = _ddr("ddr3", fpga if memory_at == "fpga" else cpu)
        other = BoardBuilder().pad("U9", "1", "X", (0, 0)).value("U9", cpu if memory_at == "fpga" else fpga).build()
        return base.model_copy(update={"footprints": (*other.footprints, *base.footprints)})

    assert build(board("fpga"), "b.kicad_pcb").packs == ["ddr3", "artix7"]
    assert build(board("cpu"), "b.kicad_pcb").packs == ["stm32mp1-ddr3"]


def test_exports_name_what_they_leave_out() -> None:
    board = _routed("STM32MP157", {})
    c, _ = resolve(constraints_from_data({"includes": ["stm32mp1-ddr3"]}), board)
    dru = emit_kicad_dru(c, None, None, {"CK_P", "CK_N"})
    assert "# group ADDR_CMD: 0 mil to 40 mil shorter than CK: no such KiCad rule" in dru
    assert "(constraint length (max 120mm))" in dru
    assert "group ADDR_CMD: window behind CK" in emit_altium_rul(c)


def test_without_the_package_a_finding_is_a_warning(tmp_path: Path) -> None:
    """The verdict can turn with the package (D-297); a clock over 12 cm is over it with any package."""
    path = _yaml(tmp_path, "stm32mp1-ddr3")
    board = _routed("STM32MP157", {"DQ1": 32.0, "CK_P": 121.0, "CK_N": 121.0})
    report = run_board(board, "b", 1, path)
    level = {(f.rule_id, f.severity.value) for f in report.findings if f.unit == "mm"}
    assert level == {("t1.skew", "warning"), ("t1.clock_lag", "warning"), ("t1.delay_range", "error")}
    assert any("groups not decided: their limits count the package" in x for x in report.not_checked)
    nets = ("DQ0", "DQ1", "DQS0_P", "DQS0_N", "A0", "A1", "A2", "A3", "CK_P", "CK_N")
    whole = run_board(_routed("STM32MP157", {"DQ1": 32.0}, dict.fromkeys(nets, 4.0)), "b", 1, path)
    assert [f.severity.value for f in whole.findings if f.rule_id == "t1.skew"] == ["error"]
    assert not any("not decided" in x for x in whole.not_checked)


def test_the_supply_plane_is_a_reference() -> None:
    def text(value: str) -> tuple[str, list[str]]:
        base = _ddr("ddr3", value)
        b = BoardBuilder(planes=("In1.Cu", "In2.Cu"))
        for i, net in enumerate(("GND", "VDD_DDR")):
            for ref in ("U1", "U2"):
                for k in range(3):
                    b.pad(ref, f"P{i}{k}", net, (20 + k, 70 + i))
            b.zone(net, f"In{i + 1}.Cu", [(-5, -5), (30, -5), (30, 80), (-5, 80)])
        more = b.build()
        pads = {fp.refdes: fp.pads for fp in more.footprints}
        parts = tuple(fp.model_copy(update={"pads": (*fp.pads, *pads[fp.refdes])}) for fp in base.footprints)
        update = {"footprints": parts, "nets": (*base.nets, *more.nets), "zones": more.zones}
        result = build(base.model_copy(update=update), "b.kicad_pcb")
        return result.text, result.notes

    st, notes = text("STM32MP157CAA3")
    assert 'reference: ["GND", "VDD_DDR"]' in st and any("ST's guides put its plane" in n for n in notes)
    other, notes = text("RK3588")
    assert 'reference: ["GND"]' in other and any("add it to `reference`" in n for n in notes)
