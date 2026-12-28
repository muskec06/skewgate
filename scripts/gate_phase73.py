#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 73 gate: limits come from the memory's own controller; LPDDR5 and DDR5 by UG863; all else judged as before.

Parts (all must pass):
1. Owners. A known part with the memory gives its limits, per bus; the same part beside another controller gives none.
2. Limits. Boards of our own for lpddr5, ddr5 and ddr5 with a DIMM slot, tried on both sides of each limit, 0.05 ps or
   0.01 mm inside (no finding) and outside (just the seeded nets). AMD's numbers are written here again from the guide,
   and the gate works the delays out itself: track in stripline alone, sqrt(eps_r) / c per mm, plus a package delay of
   its own for each net. The longest lengths are for the track alone.
3. Package. Without package delays a skew is a warning and named as not decided; a longest length stays an error.
4. Boards as before: the code of 0.28.0, taken from git, gives the same tier 1 and 2 findings, margins and "not checked"
   lines on the nine boards of the repo (KiCad's own DRC left out); the limits, package and parts of gate 72 (TI)
   and gate 71 (STM32MP).
5. Release 0.29.0 and the report of 0.28.0 (gate 58's release and old_report).
6. The parts of gates 47 to 70 that gate 72 repeats.
7. Triage: each board's run compares OK with its file.
8. The tests of this phase pass, none skipped.
9. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
10. Gates 5 and 8-72 pass, are fresh (D-087) and took under 30 min of wall time together (D-243).
Writes evals/phase73_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh, kicad-cli 10 and the git history.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

import json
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
import shared_runs
from gate_phase29 import BOARDS, _path, tier2_runs
from gate_phase32 import _pytest, times
from gate_phase40 import triage

from skewgate.board.model import Board
from skewgate.constraints.init import build
from skewgate.pipeline import run_board
from skewgate.report.model import Report

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tests import test_memory_owner  # noqa: E402
from tests.fixtures.builder import BoardBuilder  # noqa: E402

VERSION = "0.29.0"
OLD = "0.28.0"
OLD_COMMIT = "da06657"  # phase-72/05, version 0.28.0
NAMES = ("memory_owner", "lpddr5", "ddr5", "lpddr4_init", "findings_diff")
TESTS = tuple(f"tests/test_{n}.py" for n in NAMES)

STEP = 0.05  # ps inside or outside a limit
STEP_MM = 0.01
C_MM_PER_PS = 0.299792458
EPS_R = 4.3  # the builder's stackup
MM_PER_PS = C_MM_PER_PS / EPS_R**0.5  # stripline
MIL = 0.0254

# UG863 v1.12, "Timing Constraint Rules" and "Physical Design Rules" for LPDDR5/5x and DDR5 signals, Table 1 of each:
# (signals, their target, least and most of signal minus target); a clock lag is clock minus strobe.
Rule = tuple[str, str, float, float]
SKEWS: dict[str, list[Rule]] = {
    "lpddr5": [("dq", "wck", -50, 50), ("dq", "rdqs", 0, 80), ("ca", "ck", -50, 50), ("cs", "ck", -20, 20)],
    "ddr5": [("dq", "dqs", -50, 50), ("ca", "ck", -50, 50), ("lbdq", "lbdqs", -50, 50)],
}
SKEWS["ddr5 dimm"] = SKEWS["ddr5"]
LAGS = {"lpddr5": ("wck", -50, 50), "ddr5": ("dqs", -149, 1796), "ddr5 dimm": ("dqs", -150, 150)}
PAIR = 2.0  # ps, P to N of every pair
LONGEST = {  # mil of track
    "lpddr5": dict.fromkeys(("dq", "wck", "rdqs", "ca", "cs", "ck"), 2000),
    "ddr5": {"dq": 5000, "dqs": 5000, "ca": 10000, "ck": 10000},
    "ddr5 dimm": {"dq": 4000, "dqs": 4000},  # commands as above; so late a clock would break the lag of 150 ps
}
NETS = {
    "lpddr5": {  # the package delays grow in this order; RDQS has the smallest, as data must not come before it
        "rdqs": ["RDQS0_A_P", "RDQS0_A_N"],
        "dq": [*(f"DQ{i}_A" for i in range(8)), "DMI0_A"],
        "wck": ["WCK0_A_P", "WCK0_A_N"],
        "ca": ["CA0_A", "CA6_A"],
        "cs": ["CS0_A"],
        "ck": ["CK_A_P", "CK_A_N"],
    },
    "ddr5": {
        "dq": [*(f"DQ{i}" for i in range(8)), "DM0_N"],
        "dqs": ["DQS0_P", "DQS0_N"],
        "ca": ["CA0", "CA13", "CS_N"],
        "ck": ["CK_P", "CK_N"],
        "lbdq": ["LBDQ"],
        "lbdqs": ["LBDQS"],
    },
}
NETS["ddr5 dimm"] = NETS["ddr5"]
BASE = {"rdqs": 180.0}  # ps; all others 200, so that data come 20 ps after RDQS
Delays = dict[str, float]


def _package_ps(kind: str) -> Delays:
    """A package delay of its own for each net. DDR5's commands get 100 ps more: a clock 1796 ps behind the strobe would
    otherwise be longer than 10,000 mil."""
    out: Delays = {}
    for part, nets in NETS[kind].items():
        for n in nets:
            pair = n.endswith("_N") and n[:-1] + "P" in out
            late = 100 if part in ("ca", "ck") and kind != "lpddr5" else 0
            out[n] = out[n[:-1] + "P"] + 0.7 if pair else 10 + 1.3 * (len(out) % 11) + late
    return out


def _board(kind: str, ps: Delays) -> Board:
    b = BoardBuilder(epsilon_r=EPS_R)
    package = _package_ps(kind)
    for i, (net, delay) in enumerate(ps.items()):
        x, y = (delay - package[net]) * MM_PER_PS, 3.0 * i
        b.pad("U1", str(i), net, (0, y), layer="In1.Cu").pad("U2", str(i), net, (x - 1, y + 1), layer="In1.Cu")
        b.track(net, [(0, y), (2, y), (2, y + 1), (x - 1, y + 1)], layer="In1.Cu")
    return b.value("U1", "CPU").build()


FPGA = (
    "fpga: [{name: CPU, refdes: U1, family: versal, package_delays: pkg.csv, "
    "source: {document: made up, revision: '1', section: '1'}}]\n"
)


def _found(kind: str, ps: Delays, folder: Path, package: bool = True) -> Report:
    pack, _, dimm = kind.partition(" ")
    text = f"version: 1\nincludes: [{pack}]\nendpoints: {{'*': [U1, U2]}}\n"
    text += f"topology: {{{pack}: dimm}}\n" if dimm else ""
    path = folder / "own.yaml"
    path.write_text(text + (FPGA if package else ""))
    delays = _package_ps(kind)
    (folder / "pkg.csv").write_text("".join(f"{i},{delays[n]},{delays[n]}\n" for i, n in enumerate(ps)))
    return run_board(_board(kind, ps), "b", 1, path)


def _cases(kind: str) -> dict[str, tuple[Delays, set[str]]]:
    """Case -> delays of all nets, and the nets that must be found."""
    nets, package = NETS[kind], _package_ps(kind)

    def base(**parts: float) -> Delays:
        return {n: parts.get(part, BASE.get(part, 200.0)) for part in nets for n in nets[part]}

    out: dict[str, tuple[Delays, set[str]]] = {"base": (base(), set())}
    for where, sign in (("inside", -1), ("outside", 1)):

        def case(name: str, ps: Delays, *bad: str, where: str = where) -> None:
            out[f"{name} {where}"] = (ps, set(bad) if where == "outside" else set())

        by = sign * STEP
        for part, target, least, most in SKEWS[kind]:
            for net in (nets[part][0], nets[part][-1]):
                for side, at in (("low", least - by), ("high", most + by)):
                    ps = base()
                    if part == "dq" and target == "wck":  # RDQS stays 10 ps before this net, the others within 80
                        ps |= {n: min(200, 200 + at) - 10 for n in nets["rdqs"]}
                    if target == "rdqs":  # the others in the middle
                        ps |= {n: 160 for n in nets["rdqs"]}
                    case(f"{net} to {target} {side}", ps | {net: ps[nets[target][0]] + at}, net)
        for part in nets:
            for longer in nets[part] if len(nets[part]) == 2 and nets[part][1].endswith("_N") else ():
                ps = base()
                case(f"{longer} longer", ps | {longer: ps[longer] + PAIR + by}, longer)
        strobe, least, most = LAGS[kind]
        data = ("dq", "rdqs", strobe)
        for side, lag in (("low", least - by), ("high", most + by)):
            early = 60.0 if lag > 0 else 60.0 - lag  # the strobe, with its data
            clock = early + lag
            if clock < 130 and kind != "lpddr5":
                early, clock = early + 100, clock + 100
            ps = base(ca=clock, cs=clock, ck=clock) | {n: early for part in data for n in nets.get(part, [])}
            ps |= {n: early - 10 for n in nets.get("rdqs", [])}
            case(f"lag {side}", ps, *nets[strobe])
        for part, mil in LONGEST[kind].items():
            net = nets[part][0]
            most_ps = (mil * MIL + sign * STEP_MM) / MM_PER_PS + package[net]
            rest = most_ps - 16  # spread of the package delays: 13.7 ps
            if kind == "ddr5" and part in ("ca", "ck"):  # the bytes are held to half of it
                ps = base(ca=rest, ck=rest, dq=800, dqs=800)
            else:
                ps = {n: rest - (2 if n in nets.get("rdqs", ()) else 0) for part in nets.values() for n in part}
                if part == "rdqs":  # data are not earlier than RDQS: it is long and they, with less package, are not
                    ps |= {n: most_ps + 0.1 for n in nets["dq"]}
            ps[net] = most_ps
            if net.endswith("_P"):
                ps[net[:-1] + "N"] = most_ps - 1
            case(f"longest {net}", ps, net)
    return out


def limits() -> dict[str, object]:
    wrong = list[str]()
    tried = seeded = 0
    with tempfile.TemporaryDirectory() as tmp:
        for kind in SKEWS:
            for name, (ps, want) in _cases(kind).items():
                report = _found(kind, ps, Path(tmp))
                hits = [f for f in report.findings if f.unit in ("mm", "ps")]
                tried, seeded = tried + 1, seeded + bool(want)
                errors = all(f.severity.value == "error" for f in hits)
                undecided = any("not decided" in x or "not judged" in x for x in report.not_checked)
                if {f.subject for f in hits} != want or not errors or undecided:
                    rows = sorted((f.rule_id, f.subject or "", f.measured) for f in hits)
                    wrong.append(f"{kind} {name}: found {rows}, seeded {sorted(want)}, undecided {undecided}")
    return {"packs": len(SKEWS), "boards": tried, "with_a_fault": seeded, "wrong": wrong, "pass": not wrong}


def package() -> dict[str, object]:
    """No package delays given: a skew is a warning and not decided, a longest length an error as before."""
    wrong = list[str]()
    with tempfile.TemporaryDirectory() as tmp:
        for kind in SKEWS:
            part = NETS[kind]["dq"][0]
            target = SKEWS[kind][0][1]
            delays = _package_ps(kind)
            for name, severity in (
                (f"{part} to {target} high outside", "warning"),
                (f"longest {part} outside", "error"),
            ):
                ps, want = _cases(kind)[name]
                track = {n: v - delays[n] for n, v in ps.items()}  # what is on the board
                report = _found(kind, ps, Path(tmp), False)
                found = {(f.subject, f.severity.value) for f in report.findings if f.unit in ("mm", "ps")}
                if severity == "warning":  # by the board alone: the target and the pairs of this pack at the same delay
                    skew = track[part] - (track[NETS[kind][target][0]] + track[NETS[kind][target][1]]) / 2
                    want = want if skew > 50 else set[str]()
                    found = {x for x in found if x[0] == part}
                named = any("not decided" in x for x in report.not_checked)
                if not found >= {(n, severity) for n in want} or not named:
                    wrong.append(f"{kind} {name}: {sorted(found)}, named {named}")
                if any(s == "error" for n, s in found if n not in want):
                    wrong.append(f"{kind} {name}: an error on {sorted(found)}")
    return {"packs": len(SKEWS), "wrong": wrong, "pass": not wrong}


OWNED = {  # part -> its DDR4 pack
    "MPF300T-FCG1152": "polarfire-ddr4",
    "AM6254": "ti-am62x-ddr4",
    "STM32MP257F": "stm32mp2-ddr4",
}


def owners() -> dict[str, object]:
    """One bus on the known part, one bus on another controller beside it, and one bus on each."""
    other, wrong, rows = "MIMX943", list[str](), dict[str, list[str]]()
    for part, pack in OWNED.items():
        boards = {
            "owner": ({"D_": "U1"}, {"U1": part, "U9": other}, {pack}),
            "beside": ({"D_": "U1"}, {"U1": other, "U9": part}, {"ddr4"}),
            "each": ({"D_": "U1", "E_": "U9"}, {"U1": other, "U9": part}, {"ddr4", pack}),
        }
        for resistors in (False, True):
            for name, (buses, parts, want) in boards.items():
                board = test_memory_owner._board(buses, parts, resistors=resistors)
                key = f"{part} {name}{' behind resistors' if resistors else ''}"
                rows[key] = [p for p in build(board, "b.kicad_pcb").packs if "ddr" in p]
                if set(rows[key]) != want:
                    wrong.append(f"{key}: {rows[key]}, not {sorted(want)}")
    return {"packs": rows, "wrong": wrong, "pass": not wrong}


@shared_runs.once("gate73-as-before")
def as_before() -> dict[str, object]:
    return gate_phase71.same_as(OLD_COMMIT, ("findings", "margins", "not_checked"))


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(p.relative_to(ROOT)) for p in (*map(_path, BOARDS), gate_phase53.PCB) if not p.is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase73", "times": times()}  # first, alone on the machine
    runs = tier2_runs() | shared_runs.tier2([gate_phase47.FIXTURE, gate_phase53.BOARD])
    gate_phase46.CHAIN = (5, *range(8, 73))
    boards = gate_phase57._loaded()
    result |= {
        "release": gate_phase58.release(VERSION),
        "old_report": gate_phase58.old_report(runs["flyby-fixture"], OLD),
        "owners": owners(),
        "limits": limits(),
        "package": package(),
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
    (ROOT / "evals" / "phase73_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, part in result.items():
        if isinstance(part, dict):
            print(f"{name}: {part}")
    print(f"gate phase73: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
