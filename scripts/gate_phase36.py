#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 36 gate: the three gaps the unseen board showed stay closed.

Parts (all must pass):
1. Joined nets (phase-36/01, D-177): with trial limits on the address groups of the two Zynq boards each
   signal is one victim, and the screen is at or above the 2D solve for every aggressor solved.
2. Zynq pins (phase-36/02, D-178): t2.fpga_pins on both boards with an XDC made here from the board's own PL
   pins. A wrong standard on one port gives one finding, and nothing else does (no processor pin is judged).
3. KiCad's silence (phase-36/03, D-179) and the other tests of this phase pass, none skipped.
4. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
5. Verdicts: every own T2 finding on the seven boards has a true or undecided verdict.
6. Gates 5 and 8-35 pass and are fresh (D-087); gate 35 holds the limit on their time.
Writes evals/phase36_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import json
import re
import statistics
import sys
from pathlib import Path

import yaml
from gate_phase13 import gates
from gate_phase29 import BOARDS, _path, tier2_runs, verdicts  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, compare_all, times  # pyright: ignore[reportPrivateUsage]

from skewgate.board import load_board
from skewgate.checks.t2.crosstalk import crosstalk_pairs
from skewgate.checks.t2.fpga_pins import fpga_pins, norm, reference_pins
from skewgate.constraints import load_constraints
from skewgate.constraints.packs import find_pack, load_pack, resolve
from skewgate.constraints.schema import Group
from skewgate.sim.select import Section, crosstalk_candidates

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "gate36"
MIN_COUPLED_MM = {"zynq7020-som": 600.0, "zynq7035-som": 2000.0}  # 489 and 2 mm while a join ended the victim
TESTS = ("tests/test_crosstalk_joined.py", "tests/test_zynq7_family_pack.py", "tests/test_kicad_skew.py")
# bank -> (standard that fits its supply, V); the supply where the net name does not say it is assumed here
BANKS = {
    "zynq7020-som": {b: ("LVCMOS18", 1.8) for b in ("13", "33", "34", "35")},
    "zynq7035-som": {
        "12": ("LVCMOS25", 2.5),
        "13": ("LVCMOS25", 2.5),
        "33": ("SSTL15", 1.5),
        "34": ("SSTL15", 1.5),
        "35": ("LVCMOS18", 1.8),
    },
}


def _trial(name: str) -> dict[str, object]:
    folder = ROOT / "boards" / name
    board = load_board(_path(name))
    constraints, _ = resolve(load_constraints(folder / "constraints.yaml"), board)
    source = {"document": "skewgate gate phase36", "revision": "1", "section": "trial values, not a board limit"}
    trial = Group.model_validate(
        {"name": "t", "nets": ["x"], "rise_time": "50 ps", "max_crosstalk": "5 %", "source": source}
    )
    new = {"rise_time": trial.rise_time, "max_crosstalk": trial.max_crosstalk}
    groups = tuple(g.model_copy(update=new) if "ADDR" in g.name else g for g in constraints.spec.groups)
    constraints = constraints.model_copy(update={"spec": constraints.spec.model_copy(update={"groups": groups})})
    pairs = crosstalk_pairs(board, constraints)
    chains = board.tie_chains()
    signals = [chains.get(v, (v,)) for v in {c.victim for c in pairs}]
    coupled = sum(c.length for c in pairs)
    first: dict[str, Section] = {}
    for s in crosstalk_candidates(board, constraints):
        first.setdefault(s.net, s)
    rows = compare_all(list(first.values()))
    low = [net for net, _, _, above in rows if not above]
    return {
        "victims": len(signals),
        "one_victim_per_signal": len(set(signals)) == len(signals),
        "coupled_mm": round(coupled),
        "nets_solved": len(rows),
        "median_screen_pct": round(statistics.median(r[1] for r in rows), 1),
        "median_solve_pct": round(statistics.median(r[2] for r in rows), 1),
        "screen_below_solve": low,
        "pass": len(set(signals)) == len(signals) and coupled >= MIN_COUPLED_MM[name] and bool(rows) and not low,
    }


def joined() -> dict[str, object]:
    boards = {name: _trial(name) for name in MIN_COUPLED_MM}
    return {"boards": boards, "pass": all(bool(b["pass"]) for b in boards.values())}


def _pins(name: str) -> dict[str, object]:
    board = load_board(_path(name))
    data = yaml.safe_load((ROOT / "boards" / name / "constraints.yaml").read_text(encoding="utf-8"))
    entry = {k: v for k, v in data["fpga"][0].items() if k != "die_length_ps_per_mm"}
    fpga = next(f for f in board.footprints if f.refdes == entry["refdes"])
    vcco = {m[1]: p.net for p in fpga.pads if p.net and (m := re.match(r"VCCO_(\d+)", p.pin_function or ""))}
    references = reference_pins(board, fpga, vcco, load_pack(find_pack("zynq7")).io_standards[0].io_bank)
    lines: list[str] = []
    supplies: dict[str, float] = {}
    wrong = ""
    for pad in sorted(fpga.pads, key=lambda p: p.pin):
        func = pad.pin_function or ""
        if pad.net and pad.pin not in references and (m := re.match(r"IO_.*?_(\d+)(?:_[A-Z]+\d+)?$", func)):
            standard = BANKS[name][m[1]][0]
            port = pad.net.rsplit("/", 1)[-1]
            if not wrong:
                wrong, standard = port, "LVCMOS33"
            lines.append(f"set_property -dict {{PACKAGE_PIN {pad.pin} IOSTANDARD {standard}}} [get_ports {{{port}}}]")
        elif pad.net and (m := re.match(r"VCCO_(\d+)", func)) and m[1] in BANKS[name]:
            supplies[pad.net] = BANKS[name][m[1]][1]
    folder = OUT / name
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "pins.xdc").write_text("\n".join(lines) + "\n", encoding="utf-8")
    limits = folder / "constraints.yaml"
    entry |= {"xdc": "pins.xdc", "net_voltages": supplies}
    limits.write_text(yaml.safe_dump({"version": 1, "includes": ["zynq7"], "fpga": [entry]}), encoding="utf-8")
    constraints, _ = resolve(load_constraints(limits), board)
    found = list(fpga_pins(board, constraints).findings)  # raises SkipCheck when it cannot run
    seeded = [norm(f.subject) for f in found] == [norm(wrong)] and found[0].limit == 3.3
    row = {"ports": len(lines), "seeded": wrong, "pass": seeded and len(lines) >= 100}
    return row | {"found": [f.message[:120] for f in found[:5]], "findings": len(found)}


def pins() -> dict[str, object]:
    boards = {name: _pins(name) for name in BANKS}
    return {"boards": boards, "pass": all(bool(b["pass"]) for b in boards.values())}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    missing = [str(_path(n).relative_to(ROOT)) for n in BOARDS if not _path(n).is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase36", "times": times()}  # first, alone on the machine
    result |= {
        "joined": joined(),
        "pins": pins(),
        "phase_tests": phase_tests(),
        "verdicts": verdicts(tier2_runs()),
        "gates": gates((5, *range(8, 36))),
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase36_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name in ("times", "joined", "pins", "phase_tests", "verdicts", "gates"):
        print(f"{name}: {result[name]}")
    print(f"gate phase36: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
