# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-73/03b (D-307): the DDR5 pack, UG863 v1.12: components, DIMM halves with x4 or x8 strobes, a shared clock."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

from skewgate.board.length import NetLength
from skewgate.board.model import Board
from skewgate.checks.t1.kicad_skew import skew_sets
from skewgate.checks.t1.skew import Member
from skewgate.constraints import load_constraints
from skewgate.constraints.init import build
from skewgate.constraints.kicad_dru import emit_kicad_dru
from skewgate.constraints.packs import find_pack, load_pack, resolve, shared_clock
from skewgate.pipeline import run_board
from tests.fixtures.builder import BoardBuilder
from tests.test_lpddr4_init import _made  # pyright: ignore[reportPrivateUsage]

MM = 0.0254


def _half(prefix: str, x4: bool, clock: bool = True) -> list[str]:
    """One sub-channel of a DIMM: 32 data nets with 4 (SO-DIMM) or 8 (RDIMM) check bits."""
    out = [f"DQ{i}" for i in range(32)] + [f"CB{i}" for i in range(8 if x4 else 4)]
    out += [f"DQS{i}_{s}" for i in range(10 if x4 else 5) for s in "PN"]
    out += [f"CA{i}" for i in range(7 if x4 else 13)] + ["~{CS0}", "~{CS1}"]
    out += ["PAR"] if x4 else [f"~{{DM{i}}}" for i in range(4)]
    out += ["CK0_P", "CK0_N"] if clock else []
    return [prefix + n for n in out]


SOLDERED = [f"D5_{n}" for n in [f"DQ{i}" for i in range(8)] + ["DM_N", "DQS_P", "DQS_N", "CS_N", "CK_P", "CK_N"]]
SOLDERED += [f"D5_CA{i}" for i in range(14)] + ["D5_LBDQ", "D5_LBDQS"]


def _board(nets: list[str], change: dict[str, float] | None = None, to: str = "U2", socket: str = "") -> Board:
    b = BoardBuilder()
    for i, n in enumerate(nets):
        end = 20.0 + (change or {}).get(n, 0.0)
        b.pad("U1", f"A{i}", n, (0.0, float(i))).pad(to, str(i), n, (end, float(i)))
        b.track(n, [(0.0, float(i)), (end, float(i))])
    return (b.value(to, socket) if socket else b).build()


def test_values_and_sources() -> None:
    pack = load_pack(find_pack("ddr5"))
    for dimm, length, lag in ((False, 5000, (-149, 1796)), (True, 4000, (-150, 150))):
        t = {g.name: g for g in pack.templates}
        if dimm:
            t |= {g.name: g for g in pack.topologies["dimm"]}
        assert {n: g.max_skew.value for n, g in t.items() if g.max_skew} == dict.fromkeys(
            ("dq_lane", "addr_cmd", "loopback"), 50
        )
        assert {n: g.max_pair_skew.value for n, g in t.items() if g.max_pair_skew} == {"diff_pair": 2, "dqs_pair": 2}
        dqs = t["dqs_pair"]
        assert dqs.min_clock_lag and dqs.max_clock_lag and (dqs.min_clock_lag.value, dqs.max_clock_lag.value) == lag
        data, command = pytest.approx(length * MM), pytest.approx(10000 * MM)
        assert {n: g.max_delay.value for n, g in t.items() if g.max_delay} == {
            "dq_lane": data,
            "dqs_pair": data,
            "addr_cmd": command,
            "diff_pair": command,
        }
        assert all(g.trace_only for g in t.values() if g.max_delay)
        assert all(g.with_package and g.source and "UG863" in g.source.document for g in t.values())
    bands = {
        i.name: (i.target.value * (1 - i.tolerance.value / 100), i.target.value * (1 + i.tolerance.value / 100))
        for i in pack.impedance
        if i.target and i.tolerance
    }
    assert bands == {
        "ddr5-single-ended": pytest.approx((36, 44)),
        "ddr5-breakout": pytest.approx((36, 60)),
        "ddr5-differential": pytest.approx((67.5, 82.5)),
        "ddr5-differential-breakout": pytest.approx((67.5, 120)),
    }


def test_soldered() -> None:
    result, groups, _ = _made(_board(SOLDERED))
    assert result.packs == ["ddr5"] and "topology" not in yaml.safe_load(result.text)
    skew = {frozenset(nets): g.relative_to for nets, g in groups.values() if g.max_skew}
    assert skew == {
        frozenset([*(f"D5_DQ{i}" for i in range(8)), "D5_DM_N"]): "D5_DQS",
        frozenset([*(f"D5_CA{i}" for i in range(14)), "D5_CS_N"]): "D5_CK",
        frozenset(["D5_LBDQ"]): "D5_LBDQS",
    }
    (dqs,) = [g for nets, g in groups.values() if nets == {"D5_DQS_P", "D5_DQS_N"}]
    assert dqs.clock == "D5_CK" and dqs.max_clock_lag and dqs.max_clock_lag.value == 1796


def _groups(x4: bool, clock: str) -> tuple[dict[str, tuple[set[str], str | None]], dict[str, object], list[str]]:
    nets = [*_half("/S/A.", x4, not clock), *_half("/S/B.", x4, not clock)]
    nets += [f"{clock}_{s}" for s in "PN"] if clock else []
    result, groups, notes = _made(_board(nets, to="J2"))
    assert result.packs == ["ddr5"]
    held = {n: (m, g.relative_to or g.clock) for n, (m, g) in groups.items() if g.max_skew or g.max_clock_lag}
    return held, yaml.safe_load(result.text), [*result.notes, *notes]


def test_sodimm_halves() -> None:
    """The slot is told by its 64 data nets; its name says nothing."""
    held, spec, _ = _groups(False, "")
    assert spec["prefixes"] == {"ddr5": ["/S/A.", "/S/B."]} and spec["topology"] == {"ddr5": "dimm"}
    of = {frozenset(m): r for m, r in held.values()}
    for h in ("/S/A.", "/S/B."):
        for k in range(4):
            lane = frozenset([*(f"{h}DQ{8 * k + i}" for i in range(8)), f"{h}~{{DM{k}}}"])
            assert of[lane] == f"{h}DQS{k}"
        assert of[frozenset(f"{h}CB{i}" for i in range(4))] == f"{h}DQS4"
        assert of[frozenset([*(f"{h}CA{i}" for i in range(13)), f"{h}~{{CS0}}", f"{h}~{{CS1}}"])] == f"{h}CK0"
        assert all(of[frozenset(f"{h}DQS{k}_{s}" for s in "PN")] == f"{h}CK0" for k in range(5))


@pytest.mark.parametrize("clock", ["/S/CTRL.CK", ""])
def test_rdimm_halves(clock: str) -> None:
    """x4 strobes, CA0 to CA6 as LPDDR5 has, and one clock pair for both halves under a name of its own."""
    held, spec, notes = _groups(True, clock)
    want = ["/S/A.", "/S/B.", *(["/S/CTRL."] if clock else [])]
    assert spec["prefixes"] == {"ddr5": want} and spec["topology"] == {"ddr5": "dimm"}
    assert any("taken for them all" in n for n in notes) == bool(clock)
    of = {frozenset(m): r for m, r in held.values()}
    for h in ("/S/A.", "/S/B."):
        ck = clock or f"{h}CK0"
        for k in range(8):  # DQ0 to DQ3 with DQS0, DQ4 to DQ7 with DQS5, ...
            assert of[frozenset(f"{h}DQ{4 * k + i}" for i in range(4))] == f"{h}DQS{k // 2 + 5 * (k % 2)}"
        assert of[frozenset(f"{h}CB{i}" for i in range(4))] == f"{h}DQS4"
        assert of[frozenset(f"{h}CB{i}" for i in range(4, 8))] == f"{h}DQS9"
        commands = frozenset([*(f"{h}CA{i}" for i in range(7)), f"{h}~{{CS0}}", f"{h}~{{CS1}}", f"{h}PAR"])
        assert of[commands] == ck
        assert all(of[frozenset(f"{h}DQS{k}_{s}" for s in "PN")] == ck for k in range(10))


def test_shared_clock_is_only_taken_when_it_is_clear() -> None:
    one = ["/S/CTRL.CK_P", "/S/CTRL.CK_N", "/T/CK_P", "/T/CK_N", "/S/X.SCK_P", "/S/X.SCK_N"]
    assert shared_clock("/S/A.", set(one), one) == "/S/CTRL.CK"
    two = [*one, "/S/CTRL2.CK_P", "/S/CTRL2.CK_N"]
    assert shared_clock("/S/A.", set(two), two) is None
    assert shared_clock("A_", {"CK_P", "CK_N"}, ["CK_P", "CK_N"]) is None  # no sheet in the names


def test_not_ddr5() -> None:
    lpddr3 = [f"D_DQ{i}" for i in range(32)] + [f"D_CA{i}" for i in range(10)] + ["D_DQS0_P", "D_DQS0_N"]
    result = build(_board(lpddr3), "b.kicad_pcb")
    assert result.packs == [] and any("D_CA0 to CA9" in n for n in result.notes)
    narrow = [f"D_DQ{i}" for i in range(16)] + [f"D_CA{i}" for i in range(7)] + ["D_DQS0_P", "D_DQS0_N"]
    assert build(_board(narrow), "b.kicad_pcb").packs == []


@pytest.mark.parametrize(
    ("value", "said"),
    [("XCVM1802", None), ("XC7K160T-FFG676", "AMD's for Versal; compare"), ("RK3588", "no such part was found")],
)
def test_whose_limits_they_are(value: str, said: str | None) -> None:
    b = BoardBuilder()
    for i, n in enumerate(SOLDERED):
        b.pad("U1", f"A{i}", n, (0, i)).pad("U2", str(i), n, (9, i))
    result = build(b.value("U1", value).build(), "b.kicad_pcb")
    told = [n for n in result.notes if n.startswith("memory pack ddr5")]
    assert "ddr5" in result.packs and (said in told[0] if said else not told)
    assert any("package_delays" in n and "Vivado" in n for n in result.notes) == (said is None)


def _findings(tmp_path: Path, nets: list[str], change: dict[str, float], socket: str) -> dict[tuple[str, str], str]:
    board = _board(nets, change, "J2" if socket else "U2", socket)
    path = tmp_path / "constraints.yaml"
    path.write_text(build(board, "b.kicad_pcb").text, encoding="utf-8")
    found = run_board(board, "ddr5", 1, path).findings
    return {(f.rule_id, f.group or ""): f.severity.value for f in found if f.group}


def _all(change: float, *nets: str) -> dict[str, float]:
    return dict.fromkeys(nets, change)


DATA0 = [f"D5_DQ{i}" for i in range(8)] + ["D5_DM_N", "D5_DQS_P", "D5_DQS_N"]
A0 = [f"/S/A.DQ{i}" for i in range(8)] + ["/S/A.~{DM0}", "/S/A.DQS0_P", "/S/A.DQS0_N"]
CMD = [n for n in SOLDERED if re.match("D5_C[AKS]", n)]
A_CMD = [n for n in _half("/S/A.", False) if re.match(r"/S/A\.(CA|CK|~\{CS)", n)]
CASES = {  # changes of length in mm (about 6.6 ps/mm) -> rule and start of the group's name
    "dq": (SOLDERED, _all(9.0, "D5_DQ3"), "t1.skew", "DQ_lane0"),
    "dm": (SOLDERED, _all(-9.0, "D5_DM_N"), "t1.skew", "DQ_lane0"),
    "ca": (SOLDERED, _all(9.0, "D5_CA13"), "t1.skew", "ADDR_CMD"),
    "cs": (SOLDERED, _all(-9.0, "D5_CS_N"), "t1.skew", "ADDR_CMD"),
    "loopback": (SOLDERED, _all(9.0, "D5_LBDQ"), "t1.skew", "LBDQ"),
    "ck": (SOLDERED, _all(1.0, "D5_CK_N"), "t1.pair_skew", "CK_pair"),
    "dqs": (SOLDERED, _all(1.0, "D5_DQS_N"), "t1.pair_skew", "DQS0_pair"),
    "late strobe": (SOLDERED, _all(30.0, *DATA0), "t1.clock_lag", "DQS0_pair"),
    "long data": (SOLDERED, _all(108.0, *SOLDERED), "t1.delay_range", "DQ_lane0"),
    "long command": (SOLDERED, _all(235.0, *SOLDERED), "t1.delay_range", "ADDR_CMD"),
    "DIMM early strobe": (_half("/S/A.", False), _all(30.0, *A0), "t1.clock_lag", "DQS0_pair"),
    "DIMM late clock": (_half("/S/A.", False), _all(30.0, *A_CMD), "t1.clock_lag", "DQS0_pair"),
    "late clock": (SOLDERED, _all(30.0, *CMD), None, ""),  # up to 1796 ps for soldered memories
    "DIMM long data": (_half("/S/A.", False), _all(83.0, *_half("/S/A.", False)), "t1.delay_range", "DQ_lane0"),
    "RDIMM nibble": (_half("/S/A.", True), _all(9.0, "/S/A.DQ5"), "t1.skew", "DQ_nibble1"),
}


@pytest.mark.parametrize("nets", [SOLDERED, _half("/S/A.", False), _half("/S/A.", True)])
def test_a_good_board_has_no_findings(tmp_path: Path, nets: list[str]) -> None:
    assert _findings(tmp_path, nets, {}, "" if nets is SOLDERED else "DIMM") == {}


@pytest.mark.parametrize("case", CASES)
def test_each_limit_finds_its_fault(tmp_path: Path, case: str) -> None:
    nets, change, rule, group = CASES[case]
    found = _findings(tmp_path, nets, change, "" if nets is SOLDERED else "DIMM")
    if rule is None:
        assert not found
        return
    severity = {s for (r, g), s in found.items() if r == rule and re.match(re.escape(group), g)}
    # skew counts the package, which is not known here (D-297); the length of the trace does not
    assert severity == {"error" if rule == "t1.delay_range" else "warning"}
    assert {r for r, _ in found} == {rule}


def test_trace_only_leaves_die_length_out() -> None:
    m = Member("N", 90.0, 6.0, NetLength("N", "U1.1-U2.1", 14.0, 80.0, ("F.Cu",), 0, die_mm=4.0), package_ps=10.0)
    assert m.value("mm") == 14.0 and m.trace().value("mm") == 10.0 and m.trace().value("ps") == 80.0


@pytest.mark.parametrize("die", [None, 4.0])
def test_kicad_gets_no_length_rule_where_pads_store_die_length(tmp_path: Path, die: float | None) -> None:
    board = _board(SOLDERED)
    parts = [
        f.model_copy(update={"pads": [p.model_copy(update={"die_length": die}) for p in f.pads]})
        for f in board.footprints
    ]
    board = board.model_copy(update={"footprints": parts})
    path = tmp_path / "constraints.yaml"
    path.write_text(build(board, "b.kicad_pcb").text, encoding="utf-8")
    constraints, _ = resolve(load_constraints(path), board)
    rules = emit_kicad_dru(constraints, "b", skew_sets(board, constraints))
    assert ('(rule "group DQ_lane0 delay"' in rules) == (die is None)
    assert ("the limit is for the trace alone" in rules) == (die is not None)
