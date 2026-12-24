#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 40 gate: tier 2 holds what is solved in seconds, and every committed board matches its triage.

Parts (all must pass):
1. Tiers (phase-40/01, D-192): on the seven boards t2.impedance reports nothing it left out, every impedance finding is
   a tier-2 one, and the sections of a board take under 10 s.
2. Mask (phase-40/02, D-193): KB_TABLE holds on 3000 random points, bare and masked (scripts/calibrate_crosstalk.py
   --check); on the crosstalk trial of gate 38 no victim is solved above its bound.
3. Triage (phase-40/03, D-194): each board's run compares OK with its file, no missed row included, and every retired
   row has a reason.
4. The tests of this phase pass, none skipped.
5. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
6. Gates 5 and 8-39 pass and are fresh (D-087).
Writes evals/phase40_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import shared_runs
import yaml
from gate_phase13 import gates
from gate_phase29 import BOARDS, _path, _run, tier2_runs  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]
from gate_phase38 import solved_crosstalk

from skewgate.report.baseline import compare, load_triage

ROOT = Path(__file__).resolve().parent.parent
IMPEDANCE_S = 10.0
BOUND = 1.0
TESTS = tuple(
    f"tests/test_{n}.py"
    for n in ("t3_select", "parallel_t3", "microstrip", "crosstalk", "crosstalk_sum", "triage_init", "baseline")
)


def _seconds(name: str, run: dict[str, Any]) -> list[float]:
    """Seconds of t2.impedance in the shared run, which other boards' runs may have slowed; over the limit the board is
    run again alone, at most three times."""

    def alone() -> float:
        _, data = _run(name, 2, ROOT / "out" / "gate40" / name)
        return next(c["seconds"] for c in data["checks"] if c["rule_id"] == "t2.impedance")

    first = round(run["seconds"], 1)
    return [first] if first < IMPEDANCE_S else [first, *shared_runs.timed(f"impedance-{name}", IMPEDANCE_S, alone)]


def tiers(runs: dict[str, dict[str, Any]]) -> dict[str, object]:
    boards: dict[str, dict[str, object]] = {}
    for name, data in runs.items():
        run = next((c for c in data.get("checks", []) if c["rule_id"] == "t2.impedance"), None)
        if run is None or run["status"] == "failed":
            boards[name] = {"pass": False}
            continue
        left = [g for g in data["not_checked"] if g.startswith("t2.impedance") and "skipped" not in g]
        ohms = [f["rule_id"] for f in data["findings"] if f["unit"] == "ohm"]
        seconds = _seconds(name, run)
        ok = not left and set(ohms) <= {"t2.impedance"} and seconds[-1] < IMPEDANCE_S
        boards[name] = {"status": run["status"], "findings": len(ohms), "seconds": seconds[-1], "pass": ok}
        boards[name] |= {"all_seconds": seconds} if len(seconds) > 1 else {}
    ran = sum(b.get("status") == "ok" for b in boards.values())
    return {"boards": boards, "solved_on": ran, "pass": ran >= 5 and all(bool(b["pass"]) for b in boards.values())}


def mask() -> dict[str, object]:
    cmd = [sys.executable, str(ROOT / "scripts" / "calibrate_crosstalk.py"), "--check"]
    with ThreadPoolExecutor(1) as pool:  # the two are independent
        solved = pool.submit(solved_crosstalk)
        proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    last = (proc.stdout.strip().splitlines() or ["0 nothing printed"])[-1]
    worst = float(last.split()[-1]) if proc.returncode == 0 else 9.9
    trial = solved.result()
    return {"bound_check": last, "worst": worst, "trial": trial, "pass": worst <= BOUND and bool(trial["pass"])}


def triage(runs: dict[str, dict[str, Any]]) -> dict[str, object]:
    boards: dict[str, dict[str, object]] = {}
    for name, data in runs.items():
        path = ROOT / "docs" / "triage" / f"{name}.yaml"
        got = compare([(f["rule_id"], f["subject"]) for f in data.get("findings", [])], load_triage(path))
        retired = yaml.safe_load(path.read_text(encoding="utf-8")).get("retired") or []
        reasons = all(str(r.get("retired", "")).strip() for r in retired)
        ok = bool(data.get("checks")) and got.ok and reasons
        boards[name] = {**got.counts, "retired": len(retired), "problems": list(got.problems), "pass": ok}
    return {"boards": boards, "pass": all(bool(b["pass"]) for b in boards.values())}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(_path(n).relative_to(ROOT)) for n in BOARDS if not _path(n).is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase40", "times": times()}  # first, alone on the machine
    runs = tier2_runs()
    result |= {"tiers": tiers(runs), "mask": mask(), "triage": triage(runs), "phase_tests": phase_tests()}
    result["gates"] = gates((5, *range(8, 40)))
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase40_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name in ("times", "tiers", "mask", "triage", "phase_tests", "gates"):
        print(f"{name}: {result[name]}")
    print(f"gate phase40: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
