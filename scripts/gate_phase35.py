#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 35 gate: a seventh board, first run blind, is part of the regression set.

Parts (all must pass):
1. First run (phase-35/02): `constraints init` on zynq7020-som gives the committed constraints.yaml, apart
   from the fpga entry with the package speed, which the board file cannot give (D-173).
2. Lengths (D-172): on every memory net of that board KiCad's DRC gives our length within TOLERANCE_MM. A
   net behind a series resistor is compared as KiCad's two nets plus the distance between the pads.
3. IPC-2581 reading (phase-35/03, D-175): tests/test_reader_equivalence.py passes within READER_LIMIT_S.
4. The tests of this phase pass, none skipped.
5. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
6. Verdicts: every own T2 finding on the seven boards has a true or undecided verdict.
7. Gates 5 and 8-34 pass, are fresh (D-087) and took under RERUN_LIMIT_S together (phase-35/03, D-174).
Writes evals/phase35_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml
from gate_phase13 import gates
from gate_phase21 import _sk  # pyright: ignore[reportPrivateUsage]
from gate_phase29 import BOARDS, _path, tier2_runs, verdicts  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]
from run_gates import load_runs

from skewgate.board import load_board
from skewgate.board.kicad_drc import run_drc
from skewgate.board.length import net_lengths

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "gate35"
BOARD = "zynq7020-som"
PREFIX = "/Zynq_B502_DDR/DDR_"
ENDS = ("U2", "U1")
TOLERANCE_MM = 0.1  # KiCad adds 0.035 mm (outer copper) per via from F.Cu to B.Cu; two of them in a cut net
MIN_NETS = 45  # 22 DQ/DM/DQS and CK nets, 24 address/command nets
READER_LIMIT_S = 180.0
RERUN_LIMIT_S = 45 * 60.0
RERUN = (5, *range(8, 35))
TESTS = ("tests/test_series_resistors.py", "tests/test_zone_arrays.py", "tests/test_net_ties.py")
ACTUAL = re.compile(r"target net length ([\d.]+) mm \(from ([^)]+)\); actual ([\d.]+) mm")


def first_run() -> dict[str, object]:
    path = OUT / "init.yaml"
    path.unlink(missing_ok=True)
    proc = _sk(["constraints", "init", str(_path(BOARD)), "--out", str(path)])
    if proc.returncode:
        return {"error": proc.stderr[-300:], "pass": False}
    made = yaml.safe_load(path.read_text(encoding="utf-8"))
    committed = yaml.safe_load((_path(BOARD).parent / "constraints.yaml").read_text(encoding="utf-8"))
    fpga = committed.pop("fpga")
    made.pop("fpga", None)  # written by init since the zynq7 pack (phase-36/02)
    for e in [x for doc in (made, committed) for key in ("layers", "groups") for x in doc[key]]:
        if "constraints init" in str(e["source"]["revision"]):  # guesses, checked by hand since (step 03)
            e.pop("verified")
            e["source"].pop("section")
    by_hand = sorted(k for e in fpga for k in e if k not in ("name", "refdes", "family", "verified", "source"))
    named = "die_length_ps_per_mm" in proc.stdout
    ok = made == committed and by_hand == ["die_length_ps_per_mm"] and named
    return {"same_as_init": made == committed, "by_hand": by_hand, "named_by_init": named, "pass": ok}


def _kicad_lengths() -> dict[str, float]:
    """Net -> length from one skew rule of 0.001 mm over the memory nets."""
    folder = OUT / BOARD
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    board = Path(shutil.copy(_path(BOARD), folder))
    project = json.loads(_path(BOARD).with_suffix(".kicad_pro").read_text(encoding="utf-8"))
    project["board"]["design_settings"]["rules"]["use_height_for_length_calcs"] = True  # the project leaves vias out
    board.with_suffix(".kicad_pro").write_text(json.dumps(project), encoding="utf-8")
    rule = f"(version 1)\n(rule all (constraint skew (max 0.001mm)) (condition \"A.NetName == '{PREFIX}*'\"))\n"
    board.with_suffix(".kicad_dru").write_text(rule, encoding="utf-8")
    out: dict[str, float] = {}
    for v in run_drc(board).violations:
        if v.type == "skew_out_of_range" and (m := ACTUAL.search(v.description)) and v.items[0].net:
            out[v.items[0].net] = float(m[3])
            out[m[2]] = float(m[1])
    return out


def lengths() -> dict[str, object]:
    kicad = _kicad_lengths()
    board = load_board(_path(BOARD))
    joins = {j.refdes: j.mm for j in board.joins()}
    skip = re.compile(re.escape(PREFIX) + r"(VR[NP]|ZQ|~\{RST\})")
    nets = sorted(n.name for n in board.nets if n.name.startswith(PREFIX) and not skip.fullmatch(n.name))
    chains = board.tie_chains()
    rows = {r.net: r for r in net_lengths(board, nets, ENDS)}
    off: dict[str, float] = {}
    for net, r in rows.items():
        chain = chains.get(net, (net,))
        if net != max(chain, key=len):  # a chain once, by its net at the DRAM
            continue
        theirs = sum(kicad.get(n, float("nan")) for n in chain) + sum(joins[t] for t in r.ties)
        off[net] = round(r.length_mm - theirs, 4)
    apart = sorted(n for n, d in off.items() if not abs(d) <= TOLERANCE_MM)
    return {
        "nets": len(off),
        "through_a_resistor": sum(bool(rows[n].ties) for n in off),
        "largest_mm": max((abs(d) for d in off.values()), default=None),
        "apart": {n: off[n] for n in apart},
        "pass": len(off) >= MIN_NETS and not apart,
    }


def reader() -> dict[str, object]:
    start = time.perf_counter()
    cmd = [sys.executable, "-m", "pytest", "-q", "tests/test_reader_equivalence.py"]  # timed: no stored result
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, check=False)
    code, last = proc.returncode, (proc.stdout.strip().splitlines() or [""])[-1]
    seconds = round(time.perf_counter() - start, 1)
    ok = code == 0 and "skipped" not in last and seconds < READER_LIMIT_S
    return {"pytest": last, "seconds": seconds, "limit_s": READER_LIMIT_S, "pass": ok}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def earlier() -> dict[str, object]:
    runs = load_runs()
    rows = [runs.get(f"phase{n}", {}) for n in RERUN]
    spans = sorted((float(str(r.get("start", 0))), float(str(r.get("seconds", "inf")))) for r in rows)
    seconds, until = 0.0, 0.0  # wall time without the pauses between gates; some run side by side
    for start, took in spans:
        seconds += max(0.0, start + took - max(start, until))
        until = max(until, start + took)
    seconds = round(seconds, 1)
    fresh = gates(RERUN)
    ok = bool(fresh["pass"]) and seconds < RERUN_LIMIT_S
    return fresh | {"seconds": seconds, "limit_s": RERUN_LIMIT_S, "pass": ok}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    missing = [str(_path(n).relative_to(ROOT)) for n in BOARDS if not _path(n).is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase35", "times": times()}  # first, alone on the machine
    with ThreadPoolExecutor(1) as pool:  # the reader's tests need nothing of the other parts
        read = pool.submit(reader)
        result |= {"first_run": first_run(), "lengths": lengths()}
    result |= {
        "reader": read.result(),
        "phase_tests": phase_tests(),
        "verdicts": verdicts(tier2_runs()),
        "gates": earlier(),
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase35_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name in ("times", "first_run", "lengths", "reader", "phase_tests", "verdicts", "gates"):
        print(f"{name}: {result[name]}")
    print(f"gate phase35: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
