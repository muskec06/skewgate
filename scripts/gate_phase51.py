#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 51 gate: memories known by their balls, DDR3 and DDR4, x8 and x16.

Parts (all must pass):
1. Memories: on every board here the devices found by their balls are the memories, no more and no less.
2. Names: gate 49's part, DDR3 buses found from the balls when no net name says anything; for the packages that no board
   here has, the tests of this phase do the same on built boards.
3. Series parts (gate 50's part), init (gate 47's part) and triage: each board's run compares OK with its file.
4. The tests of this phase pass, none skipped.
5. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
6. Gates 5 and 8-50 pass, are fresh (D-087) and took under 30 min of wall time together.
Writes evals/phase51_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import gate_phase46
import gate_phase47
import gate_phase49
import gate_phase50
import shared_runs
from gate_phase29 import BOARDS, _path, tier2_runs  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]
from gate_phase40 import triage

from skewgate.board.load import load_board
from skewgate.constraints.balls import drams

ROOT = Path(__file__).resolve().parent.parent
# x16 DDR3 parts by the schematics; the tester has a DIMM socket and the fixtures have no whole memory
MEMORIES = {
    "artix-dc-scm": ("U7",),
    "butterstick": ("U11", "U12"),
    "zynq7020-som": ("U1",),
    "zynq7035-som": ("U10", "U12", "U13", "U9"),
}
TESTS = tuple(f"tests/test_{n}.py" for n in ("ball_packages", "balls", "third_round", "resistor_arrays"))


@shared_runs.once("memories")
def memories() -> dict[str, object]:
    rows = {n: [d.refdes for d in drams(load_board(_path(n)))] for n in BOARDS}
    return {"boards": rows, "pass": all(tuple(r) == MEMORIES.get(n, ()) for n, r in rows.items())}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(_path(n).relative_to(ROOT)) for n in BOARDS if not _path(n).is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase51", "times": times()}  # first, alone on the machine
    runs = tier2_runs() | shared_runs.tier2([gate_phase47.FIXTURE])
    gate_phase46.CHAIN = (5, *range(8, 51))
    result |= {"memories": memories(), "names": gate_phase49.names(), "series": gate_phase50.series()}
    result |= {"init": gate_phase47.init(), "triage": triage(runs), "phase_tests": phase_tests()}
    result["gates"] = gate_phase46.chain()
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase51_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, part in result.items():
        if isinstance(part, dict):
            print(f"{name}: {part}")
    print(f"gate phase51: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
