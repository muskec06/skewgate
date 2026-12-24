#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 50 gate: version 0.11.0 is checked as a whole.

Parts (all must pass):
1. Release (phase-50/03b): pyproject and `skewgate --version` agree, are 0.11.0 or later, and CHANGELOG.md has the
   0.11.0 entry.
2. Old report: tests/data/findings-0.10.0.json, written by the code of 0.10.0 on flyby-fixture, is read and compared
   with today's run: nothing new, gone or changed.
3. Series parts (phase-50/01, 03a): on every board here no chain joins the two nets of a pair, and the boards with
   series resistors or net ties in their memory bus still have their chains.
4. Names: gate 49's part, DDR3 buses found from the balls when no net name says anything.
5. Init (gate 47's part) and triage: each board's run compares OK with its file.
6. The tests of this phase pass, none skipped.
7. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
8. Gates 5 and 8-49 pass, are fresh (D-087) and took under 30 min of wall time together.
Writes evals/phase50_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import json
import sys
from itertools import combinations
from pathlib import Path
from typing import Any

import gate_phase34
import gate_phase46
import gate_phase47
import gate_phase49
import shared_runs
from gate_phase29 import BOARDS, _path, tier2_runs  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]
from gate_phase40 import triage
from gate_phase48 import _report  # pyright: ignore[reportPrivateUsage]

from skewgate.board.load import load_board
from skewgate.constraints.pairs import same_pair
from skewgate.report.diff import diff_reports

ROOT = Path(__file__).resolve().parent.parent
VERSION = "0.11.0"
CHAINS = {"artix-dc-scm": 32, "data-center-dram-tester": 57, "zynq7020-som": 30, "zynq7035-som": 57}  # counted in 03a
TESTS = tuple(f"tests/test_{n}.py" for n in ("balls", "resistor_arrays", "third_round", "findings_diff", "once"))


def release() -> dict[str, object]:
    row = gate_phase34.release()
    later = tuple(int(x) for x in str(row["pyproject"]).split(".")) >= tuple(int(x) for x in VERSION.split("."))
    entry = f"## {VERSION}" in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    return row | {"entry_0_11_0": entry, "pass": bool(row["pass"]) and later and entry}


def old_report(run: dict[str, Any]) -> dict[str, object]:
    old = json.loads((ROOT / "tests" / "data" / "findings-0.10.0.json").read_text(encoding="utf-8"))
    got = diff_reports(_report(old), _report(run)).counts()
    ok = got["new"] == got["gone"] == got["changed"] == 0 and got["same"] > 0 and old["tool_version"] == "0.10.0"
    return {**got, "written_by": old["tool_version"], "pass": ok}


@shared_runs.once("series")
def series() -> dict[str, object]:
    rows: dict[str, object] = {}
    ok = True
    for name in BOARDS:
        chains = set(load_board(_path(name)).tie_chains().values())
        joined = [c for c in chains if any(same_pair(a, b) for a, b in combinations(c, 2))]
        rows[name] = {"chains": len(chains), "pairs_joined": len(joined)}
        ok &= not joined and len(chains) == CHAINS.get(name, len(chains))
    return {"boards": rows, "pass": ok and rows.keys() >= CHAINS.keys()}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(_path(n).relative_to(ROOT)) for n in BOARDS if not _path(n).is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase50", "times": times()}  # first, alone on the machine
    runs = tier2_runs() | shared_runs.tier2([gate_phase47.FIXTURE])
    gate_phase46.CHAIN = (5, *range(8, 50))
    result |= {"release": release(), "old_report": old_report(runs["flyby-fixture"]), "series": series()}
    result |= {"names": gate_phase49.names(), "init": gate_phase47.init(), "triage": triage(runs)}
    result |= {"phase_tests": phase_tests(), "gates": gate_phase46.chain()}
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase50_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, part in result.items():
        if isinstance(part, dict):
            print(f"{name}: {part}")
    print(f"gate phase50: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
