#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 19 gate: repeatable openEMS values, the T3 cache in watch and release 0.3.0 are measured.

Parts (all must pass):
1. Repeatability (phase-19/01, D-106): two cold tier-3 runs of the reference board (gate 18's first
   run and one with --no-cache; five runs before D-174) give identical findings.json (timings and
   cache counts aside); the field-solve values are listed. One openEMS line solved twice gives the same Z0,
   within 4 % of the own solve (D-184).
2. Cache in watch (phase-19/02, D-107): tests/test_t3_cache.py passes (watch second run from
   cache, files unused for 30 days removed, a hit keeps a file).
3. Release (phase-19/03, D-108): pyproject, `skewgate --version` and the goldens say 0.3.0 or
   later, CHANGELOG has the current and the 0.3.0 entry, the wheel installs and runs.
4. Gates 5 and 8-18 pass and are fresh (scripts/run_gates.py, D-087).
Writes evals/phase19_gate.json; exit 0 on pass. Needs kicad-cli, openEMS and
bash scripts/fetch_boards.sh.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import shared_runs
from gate_phase13 import gates

from skewgate.sim.microstrip import OuterSection, line_z0
from skewgate.sim.openems import Microstrip, run, solved_z0, z0_line

ROOT = Path(__file__).resolve().parent.parent
VERSION = "0.3.0"
LINE = Microstrip(width=0.1, length=1.0, height=0.185714, eps_r=4.5)  # artix-dc-scm DDR3_A0 on F.Cu
F_MAX = 5e9


def _last(cmd: list[str]) -> tuple[int, str]:
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return proc.returncode, (proc.stdout.strip().splitlines() or [""])[-1]


def repeatability() -> dict[str, object]:
    """The cold run of gate 18 against one more made here with --no-cache (D-174)."""
    first = shared_runs.cold("cold-cache")
    rows = [first, shared_runs.cold("no-cache", "--no-cache")]
    runs: list[dict[str, object]] = []
    for r in rows:
        report = json.loads(r["findings"])
        values = [(f["subject"], f["measured"]) for f in report["findings"] if f["rule_id"] == "t2.impedance"]
        runs.append({"exit": r["exit"], "seconds": r["seconds"], "field_solve": values})
    same = shared_runs.normalised(rows[0]["findings"]) == shared_runs.normalised(rows[1]["findings"])
    openems = openems_twice()
    ok = same and runs[0]["exit"] == runs[1]["exit"] and bool(runs[0]["field_solve"]) and bool(openems["pass"])
    return {"runs": runs, "identical": same, "openems": openems, "pass": ok}


def _solver() -> dict[str, object]:
    return shared_runs.source_state(("skewgate.sim.openems", "skewgate.sim.microstrip"), Path(__file__).resolve())


@shared_runs.once("gate19-openems", key=_solver)
def openems_twice() -> dict[str, object]:
    """Tier 3 no longer runs openEMS unless asked (D-184): one address line of the reference board, solved twice. It
    takes five minutes of all cores and depends on the solver code alone, so it is kept until that changes (D-275)."""
    line = z0_line(LINE, F_MAX)

    def solve(_: int) -> float:
        with tempfile.TemporaryDirectory(prefix="skewgate-gate19-") as tmp:
            return solved_z0(run(line, F_MAX, 40.0, Path(tmp)))

    with ThreadPoolExecutor(2) as pool:  # side by side: a fifth less time than one after the other (phase-49/04)
        z0 = list(pool.map(solve, range(2)))
    own = line_z0(OuterSection(LINE.width, LINE.height, LINE.eps_r, LINE.copper))
    near = abs(z0[0] / own - 1) < 0.04
    return {"z0": z0, "own_solve": round(own, 2), "pass": z0[0] == z0[1] and near}


def cache_in_watch() -> dict[str, object]:
    code, last = _last([sys.executable, "-m", "pytest", "-q", "tests/test_t3_cache.py"])
    return {"pytest": last, "pass": code == 0}


@shared_runs.once("gate19-release", key=shared_runs.project_state)
def release() -> dict[str, object]:
    ver = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    _, cli = _last(["uv", "run", "skewgate", "--version"])
    golden = sorted((ROOT / "tests" / "data" / "golden").iterdir())
    stale = [p.name for p in golden if "skewgate " in p.read_text() and f"skewgate {ver}" not in p.read_text()]
    text = (ROOT / "CHANGELOG.md").read_text()
    changelog = f"## {VERSION}" in text and f"## {ver}" in text
    code, wheel = _last([sys.executable, "-m", "pytest", "-q", "-m", "package", "tests/test_package.py"])
    later = tuple(int(x) for x in ver.split(".")) >= tuple(int(x) for x in VERSION.split("."))
    ok = later and cli == f"skewgate {ver}" and not stale and changelog and code == 0
    return {"pyproject": ver, "cli": cli, "stale_goldens": stale, "changelog": changelog, "wheel": wheel, "pass": ok}


def main() -> int:
    result: dict[str, object] = {
        "gate": "phase19",
        "repeatability": repeatability(),
        "cache_in_watch": cache_in_watch(),
        "release": release(),
        "gates": gates((5, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18)),
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase19_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for key in ("repeatability", "cache_in_watch", "release", "gates"):
        print(f"{key}: {result[key]}")
    print(f"gate phase19: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
