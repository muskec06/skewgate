# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-50/01 (D-229): each resistor of an array joins its two nets, when the file says which pads belong together."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest

from skewgate.board import load_board
from skewgate.board.length import net_lengths
from skewgate.checks.t1.skew import skew
from skewgate.constraints import constraints_from_data
from skewgate.constraints.balls import BALLS
from skewgate.constraints.init import build
from skewgate.constraints.packs import resolve
from tests.fixtures.builder import BoardBuilder
from tests.test_balls import GOOD


def _array(value: str = "22", ref: str = "RN1", order: str = "87654321", functions: bool = False) -> BoardBuilder:
    """Four resistors along y, pins 1-4 at x = 10, the pads opposite them at x = 11; nets a<k>, b<k>."""
    b = BoardBuilder().value(ref, value)
    for k in range(4):
        other = order[k]
        fs = (f"R{k + 1}.1_{k + 1}", f"R{k + 1}.2_{other}") if functions else (None, None)
        b.pad(ref, str(k + 1), f"a{k}", (10, k), function=fs[0]).pad(ref, other, f"b{k}", (11, k), function=fs[1])
        b.pad("U1", f"A{k}", f"a{k}", (0, k)).track(f"a{k}", [(0, k), (10, k)])
        b.track(f"b{k}", [(11, k), (16, k)]).pad("U2", f"B{k}", f"b{k}", (16, k))
    return b


FOUR = {n: (f"a{k}", f"b{k}") for k in range(4) for n in (f"a{k}", f"b{k}")}


def test_each_resistor_joins_its_nets() -> None:
    board = _array().build()
    assert board.tie_chains() == FOUR and len(board.joins()) == 4
    rows = net_lengths(board, ["a2", "b2"], ("U1", "U2"))
    assert [(r.path, r.length_mm, r.ties) for r in rows] == [("U1.A2-U2.B2", pytest.approx(16.0), ("RN1",))]


def test_pin_functions_say_which_pads_belong_together() -> None:
    assert _array(order="5678", functions=True).build().tie_chains() == FOUR


@pytest.mark.parametrize("kw", [{"order": "5678"}, {"value": "4x10k"}, {"value": "10k"}, {"ref": "U7"}])
def test_nothing_is_joined_without_evidence(kw: dict[str, Any]) -> None:
    assert _array(**kw).build().tie_chains() == {}


def test_open_and_terminating_elements() -> None:
    b = BoardBuilder().value("RN1", "33")
    nets = {1: "a0", 8: "b0", 2: "a1", 7: None, 3: "CK_P", 6: "CK_N", 4: "a3", 5: "VTT"}
    for pin, net in nets.items():
        b.pad("RN1", str(pin), net, (10, pin - 1) if pin < 5 else (11, 8 - pin))
    b.zone("VTT", "F.Cu", [(11, 2), (16, 2), (16, 4), (11, 4)])
    assert b.build().tie_chains() == {"a0": ("a0", "b0"), "b0": ("a0", "b0")}


def _ddr3(names: bool) -> BoardBuilder:
    """A x16 DDR3 whose every signal passes an array; with names that say something or nothing."""
    b = BoardBuilder()
    ends = {"/": "-", "S": "+", "K": "+"}
    nets = [(ball, f) for ball, f in BALLS.items() if f in GOOD]
    for ball, f in BALLS.items():
        if f not in GOOD:
            b.pad("U2", ball, {"VSS": "GND", "VDD": "VDDQ"}.get(f[:3], f"nc-{ball}"), (30, 0))
    for i, (ball, f) in enumerate(nets):
        pair = re.fullmatch(r"[LU]DQS/?|CK/?", f)
        end = ends[f[-1]] if pair else ""
        near = f"/near/s{f.strip('/')}{end}" if pair else f"/near/w{i}"
        far = f"/far/t{f.strip('/')}{end}" if pair else f"/far/v{i}"
        if names:
            near, far = GOOD[f], re.sub(r"(_[PN])?$", lambda m: f"_R{m[1] or ''}", GOOD[f], count=1)
        ref, k = f"RN{i // 4 + 1}", i % 4 + 1
        b.value(ref, "24").pad("U2", ball, near, (20, i)).track(near, [(20, i), (11, i)])
        b.pad(ref, str(k), near, (11, i)).pad(ref, str(9 - k), far, (10, i))
        b.track(far, [(10, i), (0, i)]).pad("U1", f"P{i}", far, (0, i))
    for i in range(4 - len(nets) % 4):
        b.pad(f"RN{len(nets) // 4 + 1}", str(4 - i), None, (11, len(nets) + 3 - i))
        b.pad(f"RN{len(nets) // 4 + 1}", str(5 + i), None, (10, len(nets) + 3 - i))
    return b


@pytest.mark.parametrize("names", [True, False])
def test_a_bus_behind_arrays_is_checked(names: bool) -> None:
    import yaml

    board = _ddr3(names).build()
    result = build(board, "x.kicad_pcb")
    assert "[U1, U2]" in result.text
    known, _ = resolve(constraints_from_data(yaml.safe_load(result.text)), board)
    groups = {g.name: g for g in known.spec.groups}
    at_dram = {f: next(p.net for p in board.pads if p.refdes == "U2" and p.pin == b) for b, f in BALLS.items()}
    for lane in (0, 1):
        want = {at_dram[f"DQ{8 * lane + i}"] for i in range(8)} | {at_dram["LU"[lane] + "DM"]}
        assert set(groups[f"DQ_lane{lane}"].nets) == want
    outcome = skew(board, known)
    assert not outcome.findings and "6 checked" in (outcome.note or "")


def test_teardrops_are_no_supply(tmp_path: Path) -> None:
    """KiCad keeps teardrops as zones of the signal; with them no series part joined anything."""
    b = _array()
    for k in range(4):
        b.zone(f"a{k}", "F.Cu", [(9, k - 0.1), (10, k - 0.1), (10, k + 0.1)])
    path = b.write(tmp_path / "t.kicad_pcb")
    assert load_board(path).tie_chains() == {}  # real zones: supplies
    text = path.read_text(encoding="utf-8")
    assert text.count("(zone") == 4
    path.write_text(re.sub(r"\(zone\b", "(zone (attr (teardrop (type padvia)))", text), encoding="utf-8")
    board = load_board(path)
    assert all(z.teardrop for z in board.zones) and board.tie_chains() == FOUR
