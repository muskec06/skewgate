#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 72 gate: TI's limits are applied as written; FPGA and STM32MP boards are judged as before.

Parts (all must pass):
1. Limits. Boards of our own per TI pack, tried on both sides of each limit, 0.05 ps inside (no finding) and 0.05 ps
   outside (just the seeded nets). TI's numbers are written here in ps from the guides, and the gate works the delays
   out itself. LPDDR4: track in stripline alone, sqrt(eps_r) / c per mm, plus a package delay of its own for each net
   where TI counts it. DDR4: 5 mil per ps, with track on both outer layers and inside, two vias, microstrip / 1.1.
2. Package. The same faults without package delays are warnings where TI counts the package, and named as not decided.
3. Parts: init picks the pack by the part name, none for a memory that TI does not name for the part.
4. Boards as before: the code of 0.27.0, taken from git, gives the same tier 1 and 2 findings, margins and "not checked"
   lines on the nine boards of the repo (KiCad's own DRC left out); gate 71's limits, package and parts for STM32MP.
5. Release 0.28.0 and the report of 0.27.0 (gate 58's release and old_report).
6. The parts of gates 47 to 70 that gate 71 repeats.
7. Triage: each board's run compares OK with its file.
8. The tests of this phase pass, none skipped.
9. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
10. Gates 5 and 8-71 pass, are fresh (D-087) and took under 30 min of wall time together (D-243).
Writes evals/phase72_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh, kicad-cli 10 and the git history.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
from typing import Any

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
import shared_runs
from gate_phase29 import BOARDS, _path, tier2_runs
from gate_phase32 import _pytest, times
from gate_phase40 import triage

from skewgate.board.model import Board
from skewgate.pipeline import run_board
from skewgate.report.model import Report

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tests.fixtures.builder import BoardBuilder  # noqa: E402

VERSION = "0.28.0"
OLD = "0.27.0"
OLD_COMMIT = "48550db"  # phase-71/06, version 0.27.0
NAMES = ("ti_packs", "adopt", "ipc_negative", "constraints_schema", "findings_diff")
TESTS = tuple(f"tests/test_{n}.py" for n in NAMES)

STEP = 0.05  # ps inside or outside a limit
C_MM_PER_PS = 0.299792458
EPS_R = 4.3  # the builder's stackup
MM_PER_PS = C_MM_PER_PS / EPS_R**0.5  # stripline
TI_MM_PER_PS = 5 * 0.0254  # SPRAD06C Table 2-6 note 12: 1 ps is 5 mil of stripline
MICROSTRIP = 1.1  # SPRAD06C Table 2-6 note 10
VIA_MM = 0.5 + 0.035  # the builder's stackup, middle of an outer copper layer to middle of the next inner one

# TI's numbers in ps. "dq": DQ minus DQS; "addr": address minus clock; "ck", "dqs": P to N; "longest": per net;
# "lag": least clock minus DQS; "die": the package counts.
# SPRAD06C pp. 19-21 and 27-29; SPRAD66B pp. 15-17; SPRACU1A pp. 18-20 and 27-29; SPRACN9F pp. 16-18.
LIMITS: dict[str, dict[str, Any]] = {
    "ti-am62x-ddr4": {"dq": (-2, 2), "addr": (-4, 4), "ck": 0.8, "dqs": 0.4, "longest": 500},
    "ti-am62x-lpddr4": {
        "dq": (-49, 150), "addr": (-312.5, 312.5), "ck": 0.75, "dqs": 1.5, "longest": 450, "lag": 0, "die": True,
    },
    "ti-am62a-lpddr4": {
        "dq": (-50, 150), "addr": (-75, 75), "ck": 0.75, "dqs": 1.5, "longest": 250, "lag": 0, "die": True,
    },
    "ti-am64x-lpddr4": {"dq": (-2, 2), "addr": (-3, 3), "ck": 0.4, "dqs": 0.4, "longest": 500},
    "ti-j722s-lpddr4": {
        "dq": (0, 25), "addr": (-60, 60), "ck": 0.75, "dqs": 0.75, "longest": 300, "lag": 0, "die": True,
    },
}  # fmt: skip
LONGEST_DDR4_CLOCK = 642  # ps, clock and address of DDR4: 3210 mil, A1+A2 and A3 and AS of SPRAD06C Table 2-6
PARTS = {
    "AM6254ATCGGAALW": {"ddr4": "ti-am62x-ddr4", "lpddr4": "ti-am62x-lpddr4"},
    "AM62L32": {"ddr4": "ti-am62x-ddr4", "lpddr4": "ti-am62x-lpddr4"},
    "AM6442BSEFHAALV": {"ddr4": "ti-am62x-ddr4", "lpddr4": "ti-am64x-lpddr4"},
    "AM62A74": {"lpddr4": "ti-am62a-lpddr4"},
    "AM62P54": {"lpddr4": "ti-am62a-lpddr4"},
    "XJ722S5AAMW": {"lpddr4": "ti-j722s-lpddr4"},
}
KINDS = ("ddr3", "ddr4", "lpddr4")


def _nets(pack: str) -> dict[str, list[str]]:
    """Nets of one byte, addresses and the clock."""
    if pack.endswith("-lpddr4"):
        return {
            "dq": ["DQ0_A", "DQ7_A", "DMI0_A"],
            "dqs": ["DQS0_A_P", "DQS0_A_N"],
            "addr": ["CA0_A", "CA5_A", "CKE0_A"],
            "ck": ["CK_A_P", "CK_A_N"],
        }
    return {
        "dq": ["DQ0", "DQ7", "DM0"],
        "dqs": ["DQS0_P", "DQS0_N"],
        "addr": ["A0", "A9", "WE_N"],
        "ck": ["CK_P", "CK_N"],
    }


def _package_ps(i: int) -> float:
    """Package delay of the net `i`: another one for each."""
    return 10 + 1.3 * i


def _board(ps: dict[str, float], ddr4: bool, die: bool) -> Board:
    """Every net with the delay `ps`, as TI counts it. DDR4: F.Cu, via, In1.Cu, via, B.Cu; else In1.Cu alone."""
    b = BoardBuilder(epsilon_r=EPS_R)
    for i, (net, delay) in enumerate(ps.items()):
        y = 3.0 * i
        if not ddr4:
            x = (delay - (_package_ps(i) if die else 0)) * MM_PER_PS
            b.pad("U1", str(i), net, (0, y), layer="In1.Cu").pad("U2", str(i), net, (x - 1, y + 1), layer="In1.Cu")
            b.track(net, [(0, y), (2, y), (2, y + 1), (x - 1, y + 1)], layer="In1.Cu")
            continue
        top, bottom = 11 + 0.7 * i, 5.0  # mm on F.Cu, bend of 1 mm included, and on B.Cu
        inside = delay * TI_MM_PER_PS - (top + bottom) / MICROSTRIP - 3 * VIA_MM  # one layer down, then two
        x = top - 1
        b.pad("U1", str(i), net, (0, y)).pad("U2", str(i), net, (x + inside + bottom, y + 1), layer="B.Cu")
        b.track(net, [(0, y), (2, y), (2, y + 1), (x, y + 1)]).via(net, (x, y + 1))
        b.track(net, [(x, y + 1), (x + inside, y + 1)], layer="In1.Cu").via(net, (x + inside, y + 1))
        b.track(net, [(x + inside, y + 1), (x + inside + bottom, y + 1)], layer="B.Cu")
    return b.value("U1", "CPU").build()


FPGA = (
    "fpga: [{name: CPU, refdes: U1, family: ti, package_delays: pkg.csv, "
    "source: {document: made up, revision: '1', section: '1'}}]\n"
)


def _found(pack: str, ps: dict[str, float], folder: Path, die: bool) -> Report:
    path = folder / "own.yaml"
    path.write_text(f"version: 1\nincludes: [{pack}]\nendpoints: {{'*': [U1, U2]}}\n" + (FPGA if die else ""))
    (folder / "pkg.csv").write_text("".join(f"{i},{_package_ps(i)},{_package_ps(i)}\n" for i in range(len(ps))))
    return run_board(_board(ps, pack.endswith("-ddr4"), die), "b", 1, path)


def _cases(pack: str) -> dict[str, tuple[dict[str, float], set[str]]]:
    """Case -> delays of all nets, and the nets that must be found."""
    limits, nets = LIMITS[pack], _nets(pack)
    ddr4 = pack.endswith("-ddr4")
    longest = limits["longest"]
    middle = sum(limits["dq"]) / 2

    def base(ck: float, dqs: float, dq: float = middle) -> dict[str, float]:
        more = 200 if ddr4 else 0  # room for the outer layers
        out = {n: ck + more for n in (*nets["ck"], *nets["addr"])}
        return out | {n: dqs + more for n in nets["dqs"]} | {n: dqs + dq + more for n in nets["dq"]}

    out: dict[str, tuple[dict[str, float], set[str]]] = {"base": (base(200, 100), set())}
    dq, addr = nets["dq"][1], nets["addr"][1]
    for where, by in (("inside", -STEP), ("outside", STEP)):
        seed = where == "outside"

        def case(name: str, ps: dict[str, float], *bad: str, where: str = where, seed: bool = seed) -> None:
            out[f"{name} {where}"] = (ps, set(bad) if seed else set())

        for side, sign in (("low", -1), ("high", 1)):
            ps = base(200, 60 if sign > 0 else 100)
            case(f"dq {side}", ps | {dq: ps[nets["dqs"][0]] + limits["dq"][sign > 0] + sign * by}, dq)
            low = 300 if ddr4 else longest - 30  # room for a shorter address, below the longest net
            ps = base(100 if sign > 0 else low, 60)
            case(f"addr {side}", ps | {addr: ps[nets["ck"][0]] + limits["addr"][sign > 0] + sign * by}, addr)
        for pair in ("ck", "dqs"):
            for longer in nets[pair]:
                ps = base(200, 100)
                case(f"{longer} longer", ps | {longer: ps[longer] + limits[pair] + by}, longer)
        if "lag" in limits:
            case("lag", base(120, 120 - limits["lag"] + by), *nets["dqs"])
        if ddr4:
            data = {n: longest + by for part in ("dq", "dqs") for n in nets[part]}
            case("longest data", base(200, 100) | data, *data)
            clock = {n: LONGEST_DDR4_CLOCK + by for part in ("ck", "addr") for n in nets[part]}
            case("longest clock", base(200, 100) | clock, *clock)
        else:
            most = longest + by
            case("longest", base(most, most - 1, 1), *nets["ck"], *nets["addr"], *nets["dq"])
            case("longest strobe", base(most + 0.02, most, 0.02), *(n for part in nets.values() for n in part))
    return out


def limits() -> dict[str, object]:
    wrong = list[str]()
    tried = seeded = 0
    with tempfile.TemporaryDirectory() as tmp:
        for pack, numbers in LIMITS.items():
            for name, (ps, want) in _cases(pack).items():
                report = _found(pack, ps, Path(tmp), "die" in numbers)
                hits = [f for f in report.findings if f.unit in ("mm", "ps")]
                tried, seeded = tried + 1, seeded + bool(want)
                errors = all(f.severity.value == "error" for f in hits)
                undecided = any("not decided" in x or "not judged" in x for x in report.not_checked)
                if {f.subject for f in hits} != want or not errors or undecided:
                    rows = sorted((f.rule_id, f.subject or "", f.measured) for f in hits)
                    wrong.append(f"{pack} {name}: found {rows}, seeded {sorted(want)}, undecided {undecided}")
    return {"packs": len(LIMITS), "boards": tried, "with_a_fault": seeded, "wrong": wrong, "pass": not wrong}


def package() -> dict[str, object]:
    """No package delays given: a warning where TI counts the package, an error where it does not."""
    wrong = list[str]()
    with tempfile.TemporaryDirectory() as tmp:
        for pack, numbers in LIMITS.items():
            ps, want = _cases(pack)["dq high outside"]
            report = _found(pack, ps, Path(tmp), False)
            found = {(f.subject, f.severity.value) for f in report.findings if f.unit in ("mm", "ps")}
            named = any("not decided" in x for x in report.not_checked)
            if found != {(n, "warning" if "die" in numbers else "error") for n in want} or named != ("die" in numbers):
                wrong.append(f"{pack}: {sorted(found)}, named {named}")
    return {"packs": len(LIMITS), "wrong": wrong, "pass": not wrong}


def parts() -> dict[str, object]:
    got = {f"{part} {kind}": gate_phase71._packs_of(part, kind) for part in PARTS for kind in KINDS}
    want = {f"{part} {kind}": [packs.get(kind, kind)] for part, packs in PARTS.items() for kind in KINDS}
    return {"packs": got, "wrong": sorted(k for k in want if got[k] != want[k]), "pass": got == want}


@shared_runs.once("gate72-as-before")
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
    result: dict[str, object] = {"gate": "phase72", "times": times()}  # first, alone on the machine
    runs = tier2_runs() | shared_runs.tier2([gate_phase47.FIXTURE, gate_phase53.BOARD])
    gate_phase46.CHAIN = (5, *range(8, 72))
    boards = gate_phase57._loaded()
    result |= {
        "release": gate_phase58.release(VERSION),
        "old_report": gate_phase58.old_report(runs["flyby-fixture"], OLD),
        "limits": limits(),
        "package": package(),
        "ti_parts": parts(),
        "as_before": as_before(),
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
    (ROOT / "evals" / "phase72_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, part in result.items():
        if isinstance(part, dict):
            print(f"{name}: {part}")
    print(f"gate phase72: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
