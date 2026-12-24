#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 52 gate: LPDDR4, a pack with a source for each limit, and init by names and by balls.

Parts (all must pass):
1. Pack: each limit in rules/lpddr4.yaml is the number that docs/triage/pack-sources.md
   records from the page, and is verified.
2. Memories: gate 51's part, and no device of a board here is taken for an LPDDR4 package (no board here has one).
3. Names: gate 49's part, DDR3 buses found from the balls when no net name says anything; for LPDDR4 the tests of this
   phase do the same on built boards.
4. Series parts (gate 50's part), init (gate 47's part) and triage: each board's run compares OK with its file.
5. The tests of this phase pass, none skipped.
6. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
7. Gates 5 and 8-51 pass, are fresh (D-087) and took under 30 min of wall time together.
Writes evals/phase52_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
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
import yaml
from gate_phase29 import BOARDS, _path, tier2_runs  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]
from gate_phase40 import triage

from skewgate.board.load import load_board
from skewgate.constraints.lpballs import lpddr4s

ROOT = Path(__file__).resolve().parent.parent
# (row of the triage table, template, fields); the numbers of the row are in the order of the fields
LIMITS = (
    ("data (DQ/DM) to DQS", "dq_lane", ("max_skew",)),
    ("address/command/control to CK of the channel", "addr_cmd", ("max_skew",)),
    ("CK_T/CK_C and DQS_T/DQS_C", "diff_pair", ("max_pair_skew",)),
    ("CK_T/CK_C and DQS_T/DQS_C", "dqs_pair", ("max_pair_skew",)),
    ("CK to DQS0/1 (clock lag)", "dqs_pair", ("min_clock_lag", "max_clock_lag")),
)
IMPEDANCE = ("lpddr4-single-ended", "lpddr4-differential", "lpddr4-breakout", "lpddr4-differential-breakout")
TESTS = tuple(f"tests/test_{n}.py" for n in ("lpddr4_pack", "lpddr4_init", "third_round", "ball_packages"))


def pack() -> dict[str, object]:
    """The pack's numbers against those of the triage table, which were read from the pages."""
    table = (ROOT / "docs" / "triage" / "pack-sources.md").read_text()
    rows = {
        c[2].strip(): c[3] for line in table.splitlines() if len(c := line.split("|")) > 5 and c[1].strip() == "lpddr4"
    }
    data = yaml.safe_load((ROOT / "rules" / "lpddr4.yaml").read_text())
    groups = {g["name"]: g for g in data["templates"]}
    wrong = list[str]()

    def number(value: object) -> float:
        text = str(value["value"] if isinstance(value, dict) else value)
        return float(text.split()[0])

    for row, template, fields in LIMITS:
        want = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", rows[row].replace("+/-", ""))]
        if [number(groups[template][f]) for f in fields] != want or groups[template]["verified"] is not True:
            wrong.append(f"{template}: {', '.join(fields)}")
    targets = {i["name"]: i for i in data["impedance"]}
    single, pair, tolerance, near, near_pair = map(float, re.findall(r"\d+", rows["impedance (main PCB, L1)"]))
    for name, want in zip(IMPEDANCE, (single, pair, near, near_pair), strict=True):
        i = targets[name]
        if (number(i["target"]), number(i["tolerance"]), i["verified"]) != (want, tolerance, True):
            wrong.append(name)
    return {"compared": len(LIMITS) + len(IMPEDANCE), "wrong": wrong, "pass": not wrong}


def memories() -> dict[str, object]:
    taken = {n: found for n in BOARDS if (found := [d.refdes for d in lpddr4s(load_board(_path(n)))])}
    earlier = gate_phase51.memories()
    return {"taken_for_lpddr4": taken, "ddr3": earlier["boards"], "pass": not taken and bool(earlier["pass"])}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(_path(n).relative_to(ROOT)) for n in BOARDS if not _path(n).is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase52", "times": times()}  # first, alone on the machine
    runs = tier2_runs() | shared_runs.tier2([gate_phase47.FIXTURE])
    gate_phase46.CHAIN = (5, *range(8, 52))
    result |= {"pack": pack(), "memories": memories(), "names": gate_phase49.names(), "series": gate_phase50.series()}
    result |= {"init": gate_phase47.init(), "triage": triage(runs), "phase_tests": phase_tests()}
    result["gates"] = gate_phase46.chain()
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase52_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, part in result.items():
        if isinstance(part, dict):
            print(f"{name}: {part}")
    print(f"gate phase52: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
