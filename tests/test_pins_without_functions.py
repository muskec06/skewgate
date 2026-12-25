# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""init on boards whose pads carry no pin functions, as every IPC-2581 file (phase-59/03c, D-261)."""

from collections.abc import Sequence
from pathlib import Path

import pytest

from skewgate.board import load_board
from skewgate.board.model import Board, Footprint, Pad, Point
from skewgate.constraints.init import build
from skewgate.constraints.zynqps import on_processor

ROOT = Path(__file__).resolve().parent.parent
D16 = ["C3", "B3", "A2", "A4", "D3", "D1", "C1", "E1", "E2", "E3", "G3", "H3", "J3", "H2", "H1", "J1"]


def _bare(board: Board) -> Board:
    """The board as an IPC-2581 file gives it: balls, but no functions."""
    return board.model_copy(
        update={
            "footprints": tuple(
                f.model_copy(update={"pads": tuple(p.model_copy(update={"pin_function": None}) for p in f.pads)})
                for f in board.footprints
            )
        }
    )


def _zynq(balls: Sequence[str], total: int = 400, functions: dict[str, str] | None = None) -> Footprint:
    pins = [*balls, *(f"Z{i}" for i in range(total - len(balls)))]
    pads = [
        Pad(
            refdes="U1",
            pin=pin,
            net=f"DQ{i}" if i < len(balls) else None,
            position=Point(x=i, y=0),
            layers=("F.Cu",),
            kind="smd",
            shape="circle",
            size=(0.4, 0.4),
            pin_function=(functions or {}).get(pin),
        )
        for i, pin in enumerate(pins)
    ]
    return Footprint(refdes="U1", lib_id="", position=Point(x=0, y=0), rotation=0, layer="F.Cu", pads=tuple(pads))


def test_the_balls_tell_the_processor_side() -> None:
    data = {f"DQ{i}" for i in range(16)}
    assert on_processor(_zynq(D16), data) is True
    assert on_processor(_zynq([*D16[:15], "K17"]), data) is False  # one net at another pin: the logic's
    assert on_processor(_zynq(D16, total=225), data) is None  # a package without a table
    assert on_processor(_zynq(D16, functions={"C3": "IO_L1P_34"}), data) is False  # functions count first
    assert on_processor(_zynq(D16, functions={"C3": "PS_DDR_DQ0_502"}), data) is True


@pytest.mark.parametrize("name", ["zynq7020-som", "zynq7035-som"])
def test_same_groups_without_functions(name: str) -> None:
    path = next(iter((ROOT / "boards" / name).glob("*.kicad_pcb")), None)
    if path is None:
        pytest.skip(f"{name} missing; run bash scripts/fetch_boards.sh")
    board = load_board(path)
    assert build(_bare(board), name).packs == build(board, name).packs


def test_lanes_without_a_strobe_are_named() -> None:
    path = ROOT / "boards" / "mpsoc-fixture" / "mpsoc-fixture.kicad_pcb"
    board = load_board(path)
    assert not [n for n in build(board, path.name).notes if "give a strobe" in n]
    (note,) = [n for n in build(_bare(board), path.name).notes if "give a strobe" in n]
    assert note.startswith("lanes DQ_lane0_PS, DQ_lane1_PS: ")
