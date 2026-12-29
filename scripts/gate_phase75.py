#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 75 gate: AMD's skew limits for the rate the memory runs at.

Parts (all must pass):
1. Tables. The numbers of UG586 (68, 69), UG583 (157 to 160) and UG933 (A-3, A-4), written here from the PDFs by a
   second reading in another text order, are those of the packs, and `for_rate` gives each. A dash is an error, and so
   is a rate above or below the table. Between two rates of a table the tighter side counts.
2. Both sides. For every number a board of our own with a data net and an address net 0.2 ps inside and 0.2 ps outside
   of it: a finding for the net outside alone, with that limit and that table as its source; components and DIMMs.
3. The rate is asked for. Without `data_rate` the line at the head counts the findings within the widest limit of the
   table, not those beyond it and not those on a limit of the board's own; with it there is no line.
4. init. Boards with one, two and four memories in a row on a 7 series, an UltraScale and a Zynq-7000 part: a comment to
   fill in; filled in, every address group, those per device too, has the limit of the rate. Not for other makers.
5. Boards as before: the code of 0.30.0, taken from git, gives the same tier 1 and 2 findings, margins and "not checked"
   lines on the nine boards (gate 71's same_as).
6. Release 0.31.0 and the report of 0.30.0 (gate 58's release and old_report).
7. The missing input, short ways and sheets of gate 74, and the parts of gates 47 to 73 that it repeats.
8. Triage: each board's run compares OK with its file.
9. The tests of this phase pass, none skipped.
10. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
11. Gates 5 and 8-74 pass, are fresh (D-087) and took under 30 min of wall time together (D-243).
Writes evals/phase75_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh, kicad-cli 10 and the git history.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

import functools
import itertools
import json
import re
import sys
import tempfile
from pathlib import Path

import gate_phase46
import gate_phase47
import gate_phase49
import gate_phase50
import gate_phase51
import gate_phase53
import gate_phase55
import gate_phase56
import gate_phase57
import gate_phase58
import gate_phase59
import gate_phase60
import gate_phase61
import gate_phase62
import gate_phase63
import gate_phase64
import gate_phase65
import gate_phase66
import gate_phase67
import gate_phase68
import gate_phase69
import gate_phase70
import gate_phase71
import gate_phase72
import gate_phase73
import gate_phase74
import shared_runs
import yaml
from gate_phase29 import BOARDS, _path, tier2_runs
from gate_phase32 import _pytest, times
from gate_phase40 import triage

from skewgate.board.model import Board
from skewgate.constraints import constraints_from_data
from skewgate.constraints.init import build
from skewgate.constraints.model import ConstraintsError
from skewgate.constraints.packs import find_pack, load_pack, resolve
from skewgate.constraints.schema import DataRate, PackFile
from skewgate.pipeline import run_board
from skewgate.report.model import Report

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tests.fixtures.builder import BoardBuilder  # noqa: E402

VERSION = "0.31.0"
OLD = "0.30.0"
OLD_COMMIT = "258ded1"  # after phase-74/05, version 0.30.0
TESTS = tuple(f"tests/test_{n}.py" for n in ("data_rate", "packs", "missing_input", "findings_diff"))

TABLES: dict[tuple[str, str], str] = {  # rated Mb/s of the memory; then rated and actual Mb/s of the FPGA: ps
    ("ddr3", "dq_lane"): """2133 1866 1600 1333 1066 800
1866 1866: 18 5 - - - -
1866 1600: 62.6 49.5 31.3 - - -
1866 1333: 125.2 112.1 93.9 66.4 - -
1866 1066: 150 150 150 150 125.4 -
1866 800: 150 150 150 150 150 150
1600 1600: 36.2 23.2 5 - - -
1600 1333: 98.8 85.8 67.6 40.1 - -
1600 1066: 150 150 150 134 99 -
1600 800: 150 150 150 150 150 150
1333 1333: 63.7 50.7 32.5 5 - -
1333 1066: 150 144.7 126.4 98.9 63.9 -
1333 800: 150 150 150 150 150 150
1066 1066: 98.7 85.7 67.5 40 5 -
1066 800: 150 150 150 150 150 98.5
800 800: 150 148.2 130 102.5 67 5""",
    ("ddr3", "addr_cmd"): """2133 1866 1600 1333 1066 800
1866 1866: 35 25 - - - -
1866 1600: 124.1 114.1 94.1 - - -
1866 1333: 150 150 150 150 - -
1866 1066: 150 150 150 150 150 -
1866 800: 150 150 150 150 150 150
1600 1600: 55 45 25 - - -
1600 1333: 150 150 150 130.2 - -
1600 1066: 150 150 150 150 150 -
1600 800: 150 150 150 150 150 150
1333 1333: 75 65 45 25 - -
1333 1066: 150 150 150 150 140.4 -
1333 800: 150 150 150 150 150 150
1066 1066: 147.5 137.5 117.5 97.5 25 -
1066 800: 150 150 150 150 150 150
800 800: 150 150 150 150 100 25""",
    ("ultrascale-ddr3", "dq_lane"): """2133 1866 1600 1333 1066 800
2133 2133: 10 - - - - -
2133 1866: 39 26 - - - -
2133 1600: 83 70 52 - - -
2133 1333: 146 133 114 87 - -
2133 1066: 150 150 150 150 146 -
2133 800: 150 150 150 150 150 150
1866 1866: 18 10 - - - -
1866 1600: 63 50 31 - - -
1866 1333: 125 112 94 66 - -
1866 1066: 150 150 150 150 125 -
1866 800: 150 150 150 150 150 150
1600 1600: 36 23 10 - - -
1600 1333: 99 86 68 40 - -
1600 1066: 150 150 150 134 99 -
1600 800: 150 150 150 150 150 150
1333 1333: 64 51 33 10 - -
1333 1066: 150 145 126 99 64 -
1333 800: 150 150 150 150 150 150
1066 1066: 99 86 68 40 10 -
1066 800: 150 150 150 150 150 99
800 800: 150 148 130 102 67 10""",
    ("ultrascale-ddr3", "addr_cmd"): """2133 1866 1600 1333 1066 800
2133 2133: 8 - - - - -
2133 1866: 8 8 - - - -
2133 1600: 32 32 32 - - -
2133 1333: 77 77 77 77 - -
2133 1066: 119 119 119 119 119 -
2133 800: 150 150 150 150 150 150
1866 1866: 8 8 - - - -
1866 1600: 32 32 32 - - -
1866 1333: 77 77 77 77 - -
1866 1066: 119 119 119 119 119 -
1866 800: 150 150 150 150 150 150
1600 1600: 32 28 8 - - -
1600 1333: 77 77 77 77 - -
1600 1066: 119 119 119 119 119 -
1600 800: 150 150 150 150 150 150
1333 1333: 58 48 28 8 - -
1333 1066: 119 119 119 119 119 -
1333 800: 150 150 150 150 150 150
1066 1066: 119 119 101 81 8 -
1066 800: 150 150 150 150 150 150
800 800: 150 150 150 150 150 150""",
    ("ddr4", "dq_lane"): """3200 2933 2666 2400 2133 1866 1600
2666 2666: 18 16 10 - - - -
2666 2400: 38 37 31 24 - - -
2666 2133: 64 63 57 50 46 - -
2666 1866: 98 96 90 83 79 66 -
2666 1600: 142 141 135 128 124 110 92
2400 2400: 25 23 17 10 - - -
2400 2133: 51 49 43 36 32 - -
2400 1866: 84 82 77 70 65 52 -
2400 1600: 129 127 121 114 110 97 79
2133 2133: 29 27 21 14 10 - -
2133 1866: 62 61 55 48 44 30 -
2133 1600: 107 105 99 92 88 75 57
1866 1866: 42 40 35 28 23 10 -
1866 1600: 87 85 79 72 68 55 37
1600 1600: 60 58 52 45 41 28 10""",
    ("ddr4", "addr_cmd"): """3200 2933 2666 2400 2133 1866 1600
2666 2666: 23 15 8 - - - -
2666 2400: 65 57 50 43 - - -
2666 2133: 117 109 102 95 77 - -
2666 1866: 150 150 150 150 144 124 -
2666 1600: 150 150 150 150 150 150 150
2400 2400: 30 22 15 8 - - -
2400 2133: 82 74 67 60 42 - -
2400 1866: 149 141 134 127 109 89 -
2400 1600: 150 150 150 150 150 150 150
2133 2133: 48 40 33 26 8 - -
2133 1866: 115 107 100 93 75 55 -
2133 1600: 150 150 150 150 150 144 129
1866 1866: 68 60 53 46 28 8 -
1866 1600: 150 149 142 135 117 97 82
1600 1600: 83 75 68 61 43 23 8""",
    ("zynq-ps-ddr3", "dq_lane"): """2133 1866 1600 1333 1066 800
1333 1333: 69 56 15 10 - -
1333 1066: 150 150 109 104 69 -
1333 800: 150 150 150 150 150 150
1066 1066: 104 91 50 45 10 -
1066 800: 150 150 150 150 150 150
800 800: 150 150 113 107 72 10""",
    ("zynq-ps-ddr3", "addr_cmd"): """2133 1866 1600 1333 1066 800
1333 1333: 60 50 30 10 - -
1333 1066: 150 150 150 150 125 -
1333 800: 150 150 150 150 150 150
1066 1066: 133 123 103 83 10 -
1066 800: 150 150 150 150 150 150
800 800: 150 150 150 150 85 10""",
}
GUIDES = {  # table numbers of data and address
    "ddr3": ("UG586", "Table 68", "Table 69"),
    "ultrascale-ddr3": ("UG583", "Table 157", "Table 158"),
    "ddr4": ("UG583", "Table 159", "Table 160"),
    "zynq-ps-ddr3": ("UG933", "Table A-3", "Table A-4"),
}
OWN = {"ddr3": (5.0, 25.0), "ultrascale-ddr3": (10.0, 8.0), "ddr4": (10.0, 8.0), "zynq-ps-ddr3": (10.0, 10.0)}  # ps
HAIR = 0.2  # ps to either side of a limit
SOURCE = "{document: ours, revision: '1', section: s}"
Rates = tuple[int, int, int]  # FPGA, memory, actual


def _cells(pack: str, template: str) -> dict[Rates, float | None]:
    head, *rows = TABLES[pack, template].splitlines()
    out: dict[Rates, float | None] = {}
    for row in rows:
        rates, values = row.split(":")
        fpga, actual = map(int, rates.split())
        for memory, value in zip(head.split(), values.split(), strict=True):
            out[fpga, int(memory), actual] = None if value == "-" else float(value)
    return out


@functools.cache
def _pack(name: str) -> PackFile:
    return load_pack(find_pack(name))


def _limits(pack: str, rates: Rates) -> tuple[float, float] | None:
    rate = DataRate(fpga=rates[0], memory=rates[1], actual=rates[2])
    try:
        got = {t.name: t.max_skew for t in _pack(pack).for_rate(rate).templates}
    except ValueError:
        return None
    data, address = got["dq_lane"], got["addr_cmd"]
    assert data and address
    return data.value, address.value


def tables() -> dict[str, object]:
    wrong, numbers, dashes = list[str](), 0, 0
    for pack in GUIDES:
        data, address = _cells(pack, "dq_lane"), _cells(pack, "addr_cmd")
        entry = _pack(pack).derating
        for d, cells in zip(entry, (data, address), strict=True):
            mine = {
                (f, m, a): v
                for f, rows in d.fpga.items()
                for a, r in rows.items()
                for m, v in zip(d.memory, r, strict=True)
            }
            if mine != cells:
                wrong.append(f"{pack}: {d.source.section}")
        for rates in data:
            want = None if data[rates] is None else (data[rates], address[rates])
            numbers += 2 * (want is not None)
            dashes += want is None
            if _limits(pack, rates) != want:
                wrong.append(f"{pack} {rates}: {_limits(pack, rates)}, not {want}")
        top, low = max(f for f, _, _ in data), min(a for _, _, a in data)
        for f, m, a in data:  # between two rates; one off, as 1067 for 1066
            tighter = _limits(pack, (f, m, a))
            for near in ((f + 60, m, a), (f, m + 60, a), (f, m, a - 60), (f - 1, m - 1, a), (f, m, a + 1)):
                if _limits(pack, near) != tighter:
                    wrong.append(f"{pack} {near}: {_limits(pack, near)}, not {tighter}")
        for out in ((top, max(m for _, m, _ in data), top + 60), (low - 60, low, low - 60), (low, low - 60, low - 60)):
            if _limits(pack, out) is not None:
                wrong.append(f"{pack} {out}: a limit outside the table")
    return {"numbers": numbers, "dashes": dashes, "wrong": wrong, "pass": not wrong and numbers > 350}


def _spec(pack: str, rates: Rates | None, dimm: bool, more: str = "") -> str:
    text = f"version: 1\nincludes: [{pack}]\nendpoints: {{'*': [U1, U2]}}\n{more}"
    if dimm:
        text += f"topology: {{{pack}: dimm}}\n"
    if rates:
        text += f"data_rate: {{{pack}: {{fpga: {rates[0]}, memory: {rates[1]}, actual: {rates[2]}}}}}\n"
    return text


def _skewed(longer: dict[str, float]) -> Board:
    """Nets of 20 mm from U1 to U2, some longer by so many mm."""
    b = BoardBuilder(copper=4)
    for i, net in enumerate(("DQS0_P", "DQS0_N", "CK_P", "CK_N", *longer)):
        end = 20 + longer.get(net, 0.0)
        b.pad("U1", f"{i}", net, (0, i)).pad("U2", f"{i}", net, (end, i)).track(net, [(0, i), (end, i)])
    return b.build()


def _run(board: Board, folder: Path, text: str) -> Report:
    path = folder / "c.yaml"
    path.write_text(text)
    return run_board(board, "b", 1, path)


def _ps_per_mm(folder: Path) -> float:
    (found,) = [f for f in _run(_skewed({"DQ0": 10.0}), folder, _spec("ddr3", None, False)).findings]
    assert found.measured
    return found.measured / 10


def both_sides() -> dict[str, object]:
    wrong, tried = list[str](), 0
    with tempfile.TemporaryDirectory() as tmp:
        speed = _ps_per_mm(Path(tmp))
        for pack, (guide, *sections) in GUIDES.items():
            data, address = _cells(pack, "dq_lane"), _cells(pack, "addr_cmd")
            seen = set[tuple[float, float]]()
            for k, rates in enumerate(data):
                d, a = data[rates], address[rates]
                if d is None or a is None or (d, a) in seen:
                    continue
                seen.add((d, a))
                far = {"DQ0": d - HAIR, "DQ1": d + HAIR, "A0": a - HAIR, "A1": a + HAIR}
                board = _skewed({n: ps / speed for n, ps in far.items()})
                found = _run(
                    board, Path(tmp), _spec(pack, rates, dimm=k % 2 == 1 and bool(_pack(pack).topologies))
                ).findings
                got = {f.subject: f for f in found if f.rule_id == "t1.skew"}
                tried += 2
                ok = set(got) == {"DQ1", "A1"} and all(
                    got[n].limit == limit and guide in got[n].source and re.search(rf"{section}\b", got[n].source)
                    for n, limit, section in zip(("DQ1", "A1"), (d, a), sections, strict=True)
                )
                if not ok:
                    wrong.append(f"{pack} {rates}: {[(f.subject, f.limit) for f in got.values()]}, limits {d}, {a}")
    return {"ps_per_mm": round(speed, 3), "limits": tried, "wrong": wrong, "pass": not wrong and tried > 100}


def asked() -> dict[str, object]:
    """Nets within the pack's limit, within the widest of the table, and beyond it; one on a limit of the board."""
    wrong, tried = list[str](), 0
    with tempfile.TemporaryDirectory() as tmp:
        speed = _ps_per_mm(Path(tmp))
        for (pack, (data, address)), dimm in itertools.product(OWN.items(), (False, True)):
            if dimm and not _pack(pack).topologies:
                continue
            tried += 1
            widest = max(v for v in _cells(pack, "dq_lane").values() if v is not None)
            far = {"DQ0": data - 1, "DQ1": data + 1, "DQ2": widest - 1, "DQ3": widest + 1, "A0": address + 1, "X": 9.0}
            board = _skewed({n: ps / speed for n, ps in far.items()})
            own = f"groups: [{{name: own, nets: [X], relative_to: DQS0, max_skew: 5 ps, source: {SOURCE}}}]\n"
            lines = _run(board, Path(tmp), _spec(pack, None, dimm, own)).missing_input
            said = [
                re.search(r"the (\S+) limits .* and (\d+) of (\d+) t1", m) for m in lines if m.startswith("data rate")
            ]
            if [m and m.groups() for m in said] != [(pack, "3", "5")]:
                wrong.append(f"{pack}, dimm {dimm}: {lines}")
            top = max(r for r, _, _ in _cells(pack, "dq_lane"))
            report = _run(board, Path(tmp), _spec(pack, (top, top, top), dimm, own))
            if [m for m in report.missing_input if m.startswith("data rate")] or len(report.findings) != 5:
                wrong.append(f"{pack}, dimm {dimm}, with a rate: {report.missing_input}, {len(report.findings)}")
            near = _run(_skewed({"DQ0": (data - 1) / speed}), Path(tmp), _spec(pack, None, dimm)).missing_input
            if near:
                wrong.append(f"{pack}: asked without a finding: {near}")
    return {"tried": tried, "wrong": wrong, "pass": not wrong and tried == 7}


def _row(value: str, memories: int) -> Board:
    """U1 with a byte to each of `memories` devices in a row, twelve addresses and the clock to all."""
    b = BoardBuilder(copper=4).value("U1", value)
    at = {n: k for k in range(memories) for n in (f"DM{k}", f"DQS{k}_P", f"DQS{k}_N")}
    at |= {f"DQ{i}": i // 8 for i in range(8 * memories)}
    shared = [*(f"A{i}" for i in range(12)), "BA0", "RAS_N", "CAS_N", "WE_N", "CK_P", "CK_N"]
    for i, net in enumerate([*at, *shared]):
        devices = [at[net]] if net in at else list(range(memories))
        b.pad("U1", f"{i}", net, (0, i)).track(net, [(0, i), *((20 + 20 * k, i) for k in devices)])
        for k in devices:
            b.pad(f"U{k + 2}", f"{i}", net, (20 + 20 * k, i))
    for k in range(memories):
        b.value(f"U{k + 2}", "MT41K256M8")
    return b.build()


def init_asks() -> dict[str, object]:
    parts = {"XC7K160T-2FFG676": "ddr3", "XCKU040-2FFVA1156": "ultrascale-ddr3", "XC7Z020-1CLG484": "ddr3"}
    wrong, groups = list[str](), 0
    for (value, pack), memories in itertools.product(parts.items(), (1, 2, 4)):
        board = _row(value, memories)
        made = build(board, "x.kicad_pcb")
        hint = f"# data_rate: {{{pack}: {{fpga: , memory: , actual: }}}}"
        notes = [n for n in made.notes if n.startswith("data_rate: ") and value in n and "MT41K256M8" in n]
        if made.text.count(hint) != 1 or len(notes) != 1:
            wrong.append(f"{value}, {memories}: no line to fill in")
            continue
        filled = made.text.replace(hint, f"data_rate: {{{pack}: {{fpga: 1600, memory: 1600, actual: 1333}}}}")
        got, _ = resolve(constraints_from_data(yaml.safe_load(filled)), board)
        want = tuple(_cells(pack, t)[1600, 1600, 1333] for t in ("dq_lane", "addr_cmd"))
        for g in got.spec.groups:
            if g.max_skew is not None:
                groups += 1
                if g.max_skew.value != want[not g.name.startswith("DQ")]:
                    wrong.append(f"{value}, {memories}, {g.name}: {g.max_skew}")
    for value in ("LFE5U-85F-8BG554C", "STM32MP157CAA3", "5CEFA5F23"):
        made = build(_row(value, 1), "x.kicad_pcb")
        if "data_rate" in made.text or any(n.startswith("data_rate") for n in made.notes):
            wrong.append(f"{value}: asked for a rate")
    try:
        resolve(constraints_from_data({"includes": ["ddr3"], "data_rate": {"ddr3": {"fpga": None}}}), _row("U", 1))
        wrong.append("an entry without numbers was taken")
    except ConstraintsError:
        pass
    return {"groups": groups, "wrong": wrong, "pass": not wrong and groups > 20}


@shared_runs.once("gate75-as-before")
def as_before() -> dict[str, object]:
    got = gate_phase71.same_as(OLD_COMMIT, ("findings", "margins", "not_checked"))
    rows = got["boards"]
    assert isinstance(rows, dict)
    return got | {"pass": got["pass"] and all(r["changed"] == [0, 0] for r in rows.values())}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(p.relative_to(ROOT)) for p in (*map(_path, BOARDS), gate_phase53.PCB) if not p.is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase75", "times": times()}  # first, alone on the machine
    runs = tier2_runs() | shared_runs.tier2([gate_phase47.FIXTURE, gate_phase53.BOARD])
    gate_phase46.CHAIN = (5, *range(8, 75))
    boards = gate_phase57._loaded()
    result |= {
        "release": gate_phase58.release(VERSION),
        "old_report": gate_phase58.old_report(runs["flyby-fixture"], OLD),
        "tables": tables(),
        "both_sides": both_sides(),
        "asked": asked(),
        "init_asks": init_asks(),
        "missing_input": gate_phase74.missing_input(),
        "short_ways": gate_phase74.short_ways(),
        "sheets_of_nets": gate_phase74.sheets(runs),
        "owners": gate_phase73.owners(),
        "limits": gate_phase73.limits(),
        "package": gate_phase73.package(),
        "as_before": as_before(),
        "ti_limits": gate_phase72.limits(),
        "ti_package": gate_phase72.package(),
        "ti_parts": gate_phase72.parts(),
        "st_limits": gate_phase71.limits(),
        "st_package": gate_phase71.package(),
        "stm32mp_parts": gate_phase71.parts(),
        "corners": gate_phase70.corners(),
        "moved": gate_phase70.moved(boards),
        "pads": gate_phase69.pads(boards),
        "read_alike": gate_phase69.read_alike(boards),
        "reading": gate_phase69.reading(),
        "joins": gate_phase68.joins(boards),
        "pairs": gate_phase68.pairs(boards),
        "speed": gate_phase68.speed(),
        "padstacks": gate_phase67.padstacks(boards),
        "back_drills": gate_phase67.back_drills(boards),
        "loose_copper": gate_phase67.loose_copper(boards),
        "copper_place": gate_phase66.copper_place(boards),
        "drawn_pads": gate_phase66.drawn_pads(boards),
        "shorts": gate_phase65.shorts_found(boards, runs),
        "margins": gate_phase64.margins(runs),
        "closer": gate_phase64.closer(runs),
        "track_stubs": gate_phase63.track_stubs(boards),
        "connections": gate_phase62.connections(boards),
        "shown_names": gate_phase62.shown_names(boards, runs),
        "places": gate_phase61.places(boards),
        "large": gate_phase61.large(boards),
        "loading": gate_phase60.loading(boards),
        "layer_names": gate_phase60.layer_names(boards),
        "functions": gate_phase60.functions(boards),
        "altium": gate_phase59.altium(boards),
        "allegro": gate_phase59.allegro(boards),
        "same_packs": gate_phase59.same_packs(boards),
        "drawn": gate_phase58.drawn(boards),
        "named": gate_phase58.named(boards),
        "two_readers": gate_phase58.two_readers(boards),
        "stubs": gate_phase57.stubs(boards),
        "returns": gate_phase57.returns(boards),
        "sheets": gate_phase57.sheets(boards),
        "to_fill": gate_phase57.to_fill(boards),
        "report_first": gate_phase56.report_first(runs),
        "packs": gate_phase55.packs(),
        "parts": gate_phase55.parts(),
        "no_pack": gate_phase55.no_pack(),
        "lpddr4_pack": gate_phase53.pack(),
        "lpddr4": gate_phase53.lpddr4(),
        "memories": gate_phase51.memories(),
        "names": gate_phase49.names(),
        "series": gate_phase50.series(),
    }
    result |= {"init": gate_phase47.init(), "triage": triage(runs), "phase_tests": phase_tests()}
    result["gates"] = gate_phase46.chain()
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase75_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, part in result.items():
        if isinstance(part, dict):
            print(f"{name}: {part}")
    print(f"gate phase75: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
