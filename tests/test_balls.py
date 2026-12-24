# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-49/03b (D-226): lanes and commands of a DDR3 bus from the memory's balls when net names say something else."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

from skewgate.board import load_board
from skewgate.board.model import Board
from skewgate.constraints import ConstraintsError, constraints_from_data
from skewgate.constraints.balls import BALLS, drams
from skewgate.constraints.init import build
from skewgate.constraints.packs import resolve
from skewgate.constraints.schema import Group
from skewgate.pipeline import run_board
from tests.fixtures.builder import BoardBuilder

ROOT = Path(__file__).resolve().parent.parent
GOOD = {
    **{f"DQ{i}": f"M_DQ{i}" for i in range(16)},
    **{
        "LDQS": "M_DQS0_P",
        "LDQS/": "M_DQS0_N",
        "UDQS": "M_DQS1_P",
        "UDQS/": "M_DQS1_N",
        "LDM": "M_DM0",
        "UDM": "M_DM1",
    },
    **{f"A{i}": f"M_A{i}" for i in range(15)},
    **{f"BA{i}": f"M_BA{i}" for i in range(3)},
    **{"RAS": "M_RAS_N", "CAS": "M_CAS_N", "WE": "M_WE_N", "CS": "M_CS_N", "CKE": "M_CKE", "ODT": "M_ODT"},
    **{"CK": "M_CK_P", "CK/": "M_CK_N"},
}


def _board(nets: dict[str, str], far: str = "") -> Board:
    """A x16 DDR3 at x = 0 and its controller at x = 20 (or, with `far`, series parts there)."""
    b = BoardBuilder()
    for i, (ball, f) in enumerate(BALLS.items()):
        net = nets.get(f) or {"VSS": "GND", "VDD": "VDDQ"}.get(f[:3])
        b.pad("U2", ball, net or f"unconnected-(U2-{f}-Pad{ball})", (0, i))
        if f in nets:
            ref = f"RN{i // 4}" if far else "U1"
            b.pad(ref, f"P{i}", nets[f], (20, i)).track(nets[f], [(0, i), (20, i)])
    return b.build()


def _groups(board: Board) -> tuple[dict[str, Group], str, list[str]]:
    result = build(board, "x.kicad_pcb")
    spec = resolve(constraints_from_data(yaml.safe_load(result.text)), board)[0].spec
    return {g.name: g for g in spec.groups}, result.text, result.notes


def _check(nets: dict[str, str], lanes: tuple[int, int], bases: tuple[str, str, str]) -> str:
    groups, text, _ = _groups(_board(nets))
    for byte, lane in enumerate(lanes):
        g = groups[f"DQ_lane{lane}"]
        assert set(g.nets) == {*(nets[f"DQ{8 * byte + i}"] for i in range(8)), nets["LU"[byte] + "DM"]}
        assert g.relative_to == bases[byte]
    command = {n for f, n in nets.items() if re.fullmatch(r"B?A\d+|RAS|CAS|WE|CS|CKE|ODT", f)}
    assert set(groups["ADDR_CMD"].nets) == command and groups["ADDR_CMD"].relative_to == bases[2]
    return text


@pytest.mark.parametrize(
    ("path", "ref"), [("artix-dc-scm/artix-dc-scm.kicad_pcb", "U7"), ("zynq7020-som/Zynq_SoM.kicad_pcb", "U1")]
)
def test_balls_are_those_of_the_symbols(path: str, ref: str) -> None:
    """The table against the pin functions of two makers' parts on boards here."""
    if not (ROOT / "boards" / path).exists():
        pytest.skip(f"{path} missing; run bash scripts/fetch_boards.sh")
    board = load_board(ROOT / "boards" / path)
    fp = next(f for f in board.footprints if f.refdes == ref)
    seen = 0
    for p in fp.pads:
        f = re.sub(r"[~{}]|_[A-Z]\d+$|/.*", "", p.pin_function or "").replace("_", "")
        if f and f != "NC":
            assert BALLS[p.pin].rstrip("/") == re.sub(r"[#BN]$", "", f), (path, p.pin)
            seen += 1
    assert seen > 80 and [c.refdes for c in drams(board)] == [ref]


def test_good_names_stay() -> None:
    text = _check(GOOD, (0, 1), ("M_DQS0", "M_DQS1", "M_CK"))
    assert "names:" not in text


def test_swapped_strobe_names() -> None:
    """OrangeCrab: the pair called LDQS is on the UDQS balls."""
    nets = {f: re.sub(r"M_DQ(?=\d)", "M_D", n) for f, n in GOOD.items()}
    nets |= {
        "LDQS": "M_UDQS+",
        "LDQS/": "M_UDQS-",
        "UDQS": "M_LDQS+",
        "UDQS/": "M_LDQS-",
        "LDM": "M_LDM",
        "UDM": "M_UDM",
    }
    text = _check(nets, (0, 1), ("M_UDQS", "M_LDQS", "M_CK"))
    assert '"M_LDQS+": "M_DQS1_P"' in text and '"M_A0"' not in text.split("endpoints:")[0]


def test_names_that_say_nothing(tmp_path: Path) -> None:
    """Any names will do as long as the pairs are pairs; the overbar CK/~{CK} is one."""
    nets = {f: f"/mem/N{i:02}" for i, f in enumerate(GOOD)}
    nets |= {"LDQS": "/mem/s0+", "LDQS/": "/mem/s0-", "UDQS": "/mem/s1+", "UDQS/": "/mem/s1-"}
    nets |= {"CK": "/mem/run", "CK/": "/mem/~{run}"}
    text = _check(nets, (0, 1), ("/mem/s0", "/mem/s1", "/mem/run"))
    path = tmp_path / "c.yaml"
    path.write_text(text)
    report = run_board(_board(nets), "x", 1, path)
    assert {f.subject for f in report.findings if f.rule_id.startswith("t1.")} == {"GND", "VDDQ"}  # not routed here
    assert "[U1, U2]" in text  # the controller first, though the memory has as many pads on the bus
    assert next(c for c in report.checks if c.rule_id == "t1.skew").status == "ok"


def test_only_the_commands_differ() -> None:
    nets = GOOD | {"RAS": "M_RASN", "WE": "M_WEN", "CS": "M_CSN"}
    text = _check(nets, (0, 1), ("M_DQS0", "M_DQS1", "M_CK"))
    assert set(yaml.safe_load(text)["names"]) == {"M_RASN", "M_WEN", "M_CSN"}


def test_overbar_pairs_get_a_pair_group() -> None:
    """A13_test_project: DDR3_LDQS and DDR3_~{LDQS}, with everything else named well."""
    nets = GOOD | {"LDQS": "M_LDQS", "LDQS/": "M_~{LDQS}", "UDQS": "M_UDQS", "UDQS/": "M_~{UDQS}"}
    nets |= {"CK": "M_CK", "CK/": "M_~{CK}"}
    _check(nets, (0, 1), ("M_LDQS", "M_UDQS", "M_CK"))
    paired = {n for g in _groups(_board(nets))[0].values() if g.pairs for n in g.nets}
    assert paired == {nets[f] for f in ("LDQS", "LDQS/", "UDQS", "UDQS/", "CK", "CK/")}


def test_pair_named_the_other_way_round() -> None:
    nets = {f: f"/mem/N{i:02}" for i, f in enumerate(GOOD)}
    nets |= {"LDQS": "s0-", "LDQS/": "s0+", "UDQS": "s1_N", "UDQS/": "s1_P", "CK": "run+", "CK/": "run-"}
    _check(nets, (0, 1), ("s0", "s1", "run"))


def test_commands_behind_series_resistors() -> None:
    """phase-49/03c: a resistor in every command net; the nets on both sides are one signal."""
    command = [f for f in GOOD if re.fullmatch(r"B?A\d+|RAS|CAS|WE|CS|CKE|ODT|CK/?", f)]
    nets = {f: f"/mem/N{i:02}" for i, f in enumerate(GOOD)}
    nets |= {"LDQS": "s0+", "LDQS/": "s0-", "UDQS": "s1+", "UDQS/": "s1-", "CK": "run+", "CK/": "run-"}
    b = BoardBuilder()
    for i, (ball, f) in enumerate(BALLS.items()):
        b.pad("U2", ball, nets.get(f) or {"VSS": "GND", "VDD": "VDDQ"}.get(f[:3]) or f"nc-{ball}", (0, i))
        if f in command:
            b.pad(f"R{i}", "1", nets[f], (10, i)).pad(f"R{i}", "2", f"/far/{i}", (11, i)).value(f"R{i}", "22")
        if f in nets:
            b.pad("U1", f"P{i}", f"/far/{i}" if f in command else nets[f], (20, i))
    groups, text, _ = _groups(b.build())
    assert groups["DQ_lane0"].relative_to == "s0" and groups["DQ_lane1"].relative_to == "s1"
    g = groups["ADDR_CMD_U2"]
    assert g.relative_to == "run" and set(g.nets) == {nets[f] for f in command if not f.startswith("CK") or f == "CKE"}
    assert '"/far/' in text.split("endpoints:")[0]  # both nets of a signal are named


def test_series_parts_are_said() -> None:
    nets = {f: f"/mem/d-{f.lower().replace('/', '-')}" for f in GOOD}
    _, text, notes = _groups(_board(nets, far="RN"))
    assert "names:" not in text and any("series resistors?" in n for n in notes)


def test_names_in_constraints() -> None:
    board = _board(GOOD)
    data = {"version": 1, "includes": ["ddr3"], "names": {"M_A0": "M_BA7", "nowhere": "M_A20"}}
    c, notes = resolve(constraints_from_data(data), board)
    assert any("names: 1 net(s) not on the board: nowhere" in n for n in notes)
    assert "M_A0" in next(g for g in c.spec.groups if g.name == "ADDR_CMD").nets
    with pytest.raises(ConstraintsError, match="M_A1 would stand for two nets"):
        resolve(constraints_from_data(data | {"names": {"M_A0": "M_A1"}}), board)
    odd = {f: {"LDQS": "one", "LDQS/": "two"}.get(f, n) for f, n in GOOD.items()}
    c, notes = resolve(constraints_from_data(data | {"names": {"one": "M_DQS0_P", "two": "M_DQS0_N"}}), _board(odd))
    assert next(g for g in c.spec.groups if g.name == "DQ_lane0").relative_to == "one"
    assert any("are no pair by name" in n for n in notes)
