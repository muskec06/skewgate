#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 53 gate: Microchip's LPDDR4 limits for PolarFire, and a real LPDDR4 board.

Parts (all must pass):
1. Pack: each limit in rules/polarfire-lpddr4.yaml is the number that docs/triage/pack-sources.md records from the
   guide.
2. LPDDR4 board: its one memory is found by its balls, both channels; with every memory net renamed to say nothing,
   init gives the same groups with the same references and limits; a data net made 10 mm longer in the package is
   reported, and a pad moved off its via leaves an open net; the checks of tier 2 are in their time budget.
3. Names: gate 49's part. Memories: gate 51's part.
4. Series parts (gate 50's part), init (gate 47's part) and triage: each board's run, the new one's too, compares OK.
5. The tests of this phase pass, none skipped.
6. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
7. Gates 5 and 8-52 pass, are fresh (D-087) and took under 30 min of wall time together.
Writes evals/phase53_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import gate_phase46
import gate_phase47
import gate_phase49
import gate_phase50
import gate_phase51
import shared_runs
from gate_phase29 import BOARDS, _path, tier2_runs  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]
from gate_phase40 import triage

from skewgate.board.load import load_board
from skewgate.board.model import Board, Point
from skewgate.constraints.balls import renamed
from skewgate.constraints.lpballs import lpddr4s
from skewgate.constraints.packs import find_pack, load_pack
from skewgate.pipeline import run_board

ROOT = Path(__file__).resolve().parent.parent
BOARD = "polarfire-som"
PCB = ROOT / "boards" / BOARD / f"{BOARD}.kicad_pcb"
MEMORY = "U12"
PACK = "polarfire-lpddr4"
T2_S = 300.0
LONGER_MM = 10.0  # 65 ps in the package, over the 50 ps to the strobe
# (row of the triage table, template, fields); the numbers of the row are in the order of the fields
LIMITS = (
    ("data to DQS", "dq_lane", ("max_skew",)),
    ("address and control", "addr_cmd", ("max_skew",)),
    ("CK to DQS (clock lag)", "dqs_pair", ("min_clock_lag", "max_clock_lag")),
    ("trace length", "dq_lane", ("max_delay",)),
    ("trace length", "addr_cmd", ("max_delay",)),
)
TESTS = tuple(f"tests/test_{n}.py" for n in ("polarfire_pack", "lpddr4_pack", "lpddr4_init", "connectivity", "packs"))


def pack() -> dict[str, object]:
    """The pack's numbers against those of the triage table, which were read from the guide."""
    table = (ROOT / "docs" / "triage" / "pack-sources.md").read_text()
    rows = {c[2].strip(): c[3] for x in table.splitlines() if len(c := x.split("|")) > 5 and c[1].strip() == PACK}
    data = load_pack(find_pack(PACK))
    groups = {g.name: g for g in data.templates}

    def numbers(row: str) -> list[float]:
        return [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", rows[row].replace("+/-", ""))]

    wrong = [
        f"{template}: {', '.join(fields)}"
        for row, template, fields in LIMITS
        if [getattr(groups[template], f).value for f in fields] != numbers(row) or not groups[template].verified
    ]
    single, pair, tolerance = numbers("impedance")
    want = {f"{PACK}-single-ended": (single, tolerance, True), f"{PACK}-differential": (pair, tolerance, True)}
    got = {i.name: (i.target.value, i.tolerance.value, i.verified) for i in data.impedance if i.target and i.tolerance}
    wrong += [n for n in want.keys() | got.keys() if want.get(n) != got.get(n)]
    return {"compared": len(LIMITS) + len(want), "wrong": sorted(wrong), "pass": not wrong}


def _with_pad(board: Board, ref: str, net: str, **new: object) -> Board:
    """The board with fields of the pad of `ref` on `net` changed."""
    return board.model_copy(
        update={
            "footprints": tuple(
                f.model_copy(update={"pads": tuple(p.model_copy(update=new) if p.net == net else p for p in f.pads)})
                if f.refdes == ref
                else f
                for f in board.footprints
            )
        }
    )


def seeded(board: Board) -> dict[str, bool]:
    """No own finding on the board as it is says little, so two faults have to be found."""
    rules = PCB.parent / "constraints.yaml"
    net = "/FPGA MSS/LPDDR4.DQ20"
    (pad,) = [p for p in board.pads if p.refdes == "U1" and p.net == net]
    longer = _with_pad(board, "U1", net, die_length=(pad.die_length or 0.0) + LONGER_MM)
    skew = {f.subject for f in run_board(longer, BOARD, 1, rules).findings if f.rule_id == "t1.skew"}
    end = "/FPGA GPIO/ULPI.DATA0"  # its via sits on the end of U13.16
    (pin,) = [p for p in board.pads if p.refdes == "U13" and p.net == end]
    away = _with_pad(board, "U13", end, position=Point(x=pin.position.x, y=pin.position.y + 0.25))
    opened = {f.subject for f in run_board(away, BOARD, 1, rules).findings if f.rule_id == "t1.open_net"}
    return {"longer_net_found": skew == {net}, "open_net_found": opened == {end}}


@shared_runs.once("lpddr4")
def lpddr4() -> dict[str, object]:
    board = load_board(PCB)
    chips = lpddr4s(board)
    new = {net: f"/bus/w{i}" for i, net in enumerate(sorted({n for c in chips for n in c.nets.values()}))}
    for c in chips:
        for f, net in c.nets.items():
            if f.endswith("_P"):
                new[c.nets[f"{f[:-1]}N"]], new[net] = f"{new[net]}-", f"{new[net]}+"
    want, _ = gate_phase49._groups(board, {})  # pyright: ignore[reportPrivateUsage]
    got, named = gate_phase49._groups(renamed(board, new), {v: k for k, v in new.items()})  # pyright: ignore[reportPrivateUsage]
    seconds = round(sum(c["seconds"] for c in shared_runs.board_tier2(BOARD)[1]["checks"]), 1)
    faults = seeded(board)
    found = [(c.refdes, c.channels) for c in chips]
    ok = found == [(MEMORY, "AB")] and want == got and all(faults.values()) and seconds < T2_S
    return {
        "memories": found,
        "groups": len(want),
        "missing": len(want - got),
        "named_by_init": named,
        "t2_checks_s": seconds,
        **faults,
        "pass": ok,
    }


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(p.relative_to(ROOT)) for p in (*map(_path, BOARDS), PCB) if not p.is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase53", "times": times()}  # first, alone on the machine
    runs = tier2_runs() | shared_runs.tier2([gate_phase47.FIXTURE, BOARD])
    gate_phase46.CHAIN = (5, *range(8, 53))
    result |= {
        "pack": pack(),
        "lpddr4": lpddr4(),
        "memories": gate_phase51.memories(),
        "names": gate_phase49.names(),
        "series": gate_phase50.series(),
    }
    result |= {"init": gate_phase47.init(), "triage": triage(runs), "phase_tests": phase_tests()}
    result["gates"] = gate_phase46.chain()
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase53_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, part in result.items():
        if isinstance(part, dict):
            print(f"{name}: {part}")
    print(f"gate phase53: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
