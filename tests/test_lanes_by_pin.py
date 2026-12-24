# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-47/03b (D-217): a lane's strobe and mask from the memory's pins when the net names do not tell."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from skewgate.board import load_board
from skewgate.board.model import Board
from skewgate.constraints import constraints_from_data
from skewgate.constraints.init import build
from skewgate.constraints.lanes import strobe_of
from skewgate.constraints.packs import resolve
from skewgate.constraints.schema import Group
from tests.fixtures.builder import BoardBuilder

ROOT = Path(__file__).resolve().parent.parent
BOARDS = {
    "zynq7020-som": "Zynq_SoM.kicad_pcb",  # names lanes otherwise than the FPGA's pins do: bytes are swapped there
    "artix-dc-scm": "artix-dc-scm.kicad_pcb",
}


def _renamed(board: Board, new: dict[str, str]) -> Board:
    """The board with other net names, in every place that holds one."""
    data = board.model_dump()

    def walk(x: object) -> object:
        if isinstance(x, dict):
            return {k: walk(v) for k, v in x.items()}  # pyright: ignore[reportUnknownVariableType, reportUnknownArgumentType]
        if isinstance(x, list | tuple):
            return type(x)(walk(v) for v in x)  # pyright: ignore[reportUnknownVariableType, reportUnknownArgumentType, reportCallIssue]
        return new.get(x, x) if isinstance(x, str) else x

    return Board.model_validate(walk(data))


def _groups(board: Board) -> tuple[dict[str, Group], dict[str, tuple[str, str] | None], list[str]]:
    result = build(board, "x.kicad_pcb")
    spec, notes = resolve(constraints_from_data(yaml.safe_load(result.text)), board)
    groups = {g.name: g for g in spec.spec.groups}
    return groups, {n: spec.spec.endpoints_for(n) for n in groups}, [*result.notes, *notes]


@pytest.mark.parametrize("name", sorted(BOARDS))
def test_pins_give_what_the_names_give(name: str) -> None:
    """The strobe and mask nets of a real board get names without a lane: the same groups come out."""
    path = ROOT / "boards" / name / BOARDS[name]
    if not path.is_file():
        pytest.skip(f"{path.name} missing; run bash scripts/fetch_boards.sh")
    board = load_board(path)
    want, want_ends, _ = _groups(board)
    lanes = {n: g for n, g in want.items() if n.partition("DQ_lane")[2] and g.relative_to}
    old = sorted({f"{g.relative_to}_{s}" for g in lanes.values() for s in "PN"})
    old += [n for g in lanes.values() for n in g.nets if "DM" in n.rsplit("/", 1)[-1]]
    assert len(old) == 3 * len(lanes) >= 6
    new = {n: f"X{i // 2}{'+-'[i % 2]}" if i < 2 * len(lanes) else f"Y{i}" for i, n in enumerate(old)}
    names = {v: k for k, v in new.items()}
    got, got_ends, notes = _groups(_renamed(board, new))
    assert got.keys() == want.keys() and got_ends == want_ends
    for n, g in want.items():
        assert {names.get(x, x) for x in got[n].nets} == set(g.nets), n
        assert (got[n].clock, got[n].max_skew, got[n].max_clock_lag) == (g.clock, g.max_skew, g.max_clock_lag)
    for n, g in lanes.items():
        assert (
            names[f"{got[n].relative_to}+"] == f"{g.relative_to}_N"
            or names[f"{got[n].relative_to}+"][:-2] == g.relative_to
        )
    assert any(x.startswith("strobes and masks taken from the memory's pins") for x in notes)
    assert not any("window skew used" in x for x in notes)


@pytest.mark.parametrize(
    ("data", "strobe", "mask"),
    [
        (
            ("DQL{}", "DQU{}"),
            (("DQSL_t", "DQSL_c"), ("DQSU_t", "DQSU_c")),
            ("DML_n/DBIL_n", "DMU_n/DBIU_n"),
        ),  # JESD79-4
        (
            ("DQL{}_G2", "DQU{}_A3"),
            (("LDQS_G3", "LDQS#_F3"), ("UDQS_B7", "UDQS#_A7")),
            ("LDM#/LDBI#_E7", "UDM#/UDBI#_E2"),
        ),
        (("DQL{}", "DQU{}"), (("LDQS", "~{LDQS}"), ("UDQS", "~{UDQS}")), ("LDM", "UDM")),
    ],
)
def test_pin_names_of_x16_devices(
    data: tuple[str, str], strobe: tuple[tuple[str, str], tuple[str, str]], mask: tuple[str, str]
) -> None:
    b = BoardBuilder()
    for k in (0, 1):  # the design's lane 0 sits on the upper byte of the device, bits reversed
        pins = [(f"D{8 * k + i}", data[1 - k].format(7 - i)) for i in range(8)]
        pins += [(f"S{k}+", strobe[1 - k][0]), (f"S{k}-", strobe[1 - k][1]), (f"M{k}", mask[1 - k])]
        for i, (net, function) in enumerate(pins):
            b.pad("U1", f"A{k}_{i}", net, (i, k)).pad("U2", f"B{k}_{i}", net, (i, 20 + k), function=function)
    board = b.build()
    for k in (0, 1):
        got = strobe_of(board, {f"D{8 * k + i}" for i in range(8)}, "U1")
        assert got is not None and (got.device, got.pair, got.mask) == ("U2", (f"S{k}+", f"S{k}-"), f"M{k}")
        assert got.base == f"S{k}"
    assert strobe_of(board, {f"D{i}" for i in range(4, 12)}, "U1") is None  # two bytes: names that mean something else


def test_x8_device_and_strobe_that_stops_short() -> None:
    b = BoardBuilder()
    for i, (net, function) in enumerate([*((f"D{i}", f"DQ{i}") for i in range(8)), ("S+", "DQS_t"), ("S-", "DQS_c")]):
        b.pad("U2", f"B{i}", net, (i, 20), function=function)
        if net != "S-":
            b.pad("U1", f"A{i}", net, (i, 0))
    data = {f"D{i}" for i in range(8)}
    assert strobe_of(b.build(), data, "U1") is None  # S- does not reach the FPGA
    b.pad("U1", "A9", "S-", (9, 0))
    got = strobe_of(b.build(), data, "U1")
    assert got is not None and got.pair == ("S+", "S-") and got.mask is None
