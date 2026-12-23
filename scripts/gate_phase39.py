#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 39 gate: 0.7.0 solves every section, on a grid that does not move the result.

Parts (all must pass):
1. Release (phase-39/03): version 0.7.0 or later in pyproject, `skewgate --version` and the goldens; CHANGELOG has the
   0.7.0 entry and the current one; the wheel installs and runs.
2. Every section (phase-39/01, D-188): t2.impedance and t3.field_solve on each of the seven boards leave no section
   out, and every finding has a true or undecided verdict in docs/triage/.
3. Pair impedance (phase-39/01 and 39/02, D-189, D-190): thin outer pairs within 1 % of Kirschning/Jansen 1984; on
   random pairs the two own solvers agree within 1 %, and another cell count moves Zdiff by less than 1 %.
4. The tests of this phase pass, none skipped.
5. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
6. Verdicts: every own T2 finding on the seven boards has a true or undecided verdict.
7. Gates 5 and 8-38 pass and are fresh (D-087).
Writes evals/phase39_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import json
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import gate_phase34
import yaml
from gate_phase13 import gates
from gate_phase29 import BOARDS, _path, tier2_runs, verdicts  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]

from skewgate.board import load_board
from skewgate.checks.registry import CheckResult, SkipCheck
from skewgate.checks.t2.impedance import impedance
from skewgate.checks.t3.field_solve import field_solve
from skewgate.constraints import load_constraints
from skewgate.constraints.packs import resolve
from skewgate.sim.coupled import CoupledLine, solve_extrapolated
from skewgate.sim.microstrip import OuterSection, pair_zdiff
from skewgate.sim.select import select_sections

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tests.test_microstrip import _kirschning_jansen_zdiff  # noqa: E402  # pyright: ignore[reportPrivateUsage]

VERSION = "0.7.0"
LIMIT = 0.01
PAIRS = 40
TESTS = tuple(f"tests/test_{n}.py" for n in ("coupled", "t3_select", "microstrip", "diff_impedance", "parallel_t3"))


def release() -> dict[str, object]:
    """Gate 34's release part (current version everywhere, wheel), for 0.7.0 or later."""
    row = gate_phase34.release()
    later = tuple(int(x) for x in str(row["pyproject"]).split(".")) >= tuple(int(x) for x in VERSION.split("."))
    entry = f"## {VERSION}" in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    return row | {"entry_0_7_0": entry, "pass": bool(row["pass"]) and later and entry}


def _sections(name: str) -> dict[str, object]:
    board = load_board(_path(name))
    constraints, _ = resolve(load_constraints(ROOT / "boards" / name / "constraints.yaml"), board)
    count = len(select_sections(board, constraints))
    results: list[CheckResult] = []
    skipped: list[str] = []
    for check in (impedance, field_solve):
        try:
            results.append(check(board, constraints))
        except SkipCheck as exc:
            skipped.append(str(exc))
    if not results:
        return {"sections": count, "skipped": skipped, "pass": count == 0}
    triage = ROOT / "docs" / "triage" / f"{name}.yaml"
    verdict = {(r["rule"], r["subject"]): r["verdict"] for r in yaml.safe_load(triage.read_text())["findings"]}
    found = [verdict.get((f.rule_id, f.subject), "untriaged") for r in results for f in r.findings]
    counts = {v: found.count(v) for v in ("true", "undecided", "false", "untriaged")}
    left = [g for r in results for g in r.not_checked]
    ok = not left and not counts["false"] and not counts["untriaged"]
    return {"sections": count, "findings": counts, "left_out": left, "pass": ok}


def every_section() -> dict[str, object]:
    with ProcessPoolExecutor(max_workers=2) as pool:  # each check starts its own workers
        boards = dict(zip(BOARDS, pool.map(_sections, BOARDS), strict=True))
    solved = sum(int(str(b["sections"])) for b in boards.values())
    return {"boards": boards, "sections": solved, "pass": solved > 0 and all(bool(b["pass"]) for b in boards.values())}


def pair_impedance() -> dict[str, object]:
    rng = random.Random(39)
    closed, own, cells = 0.0, 0.0, 0.0
    for _ in range(PAIRS):
        w, gap = round(rng.uniform(0.08, 0.25), 3), round(rng.uniform(0.08, 0.4), 3)
        h, er = round(rng.uniform(0.06, 0.25), 3), round(rng.uniform(3.4, 4.6), 2)
        thin = pair_zdiff(OuterSection(w, h, er, 0.0, gap))
        closed = max(closed, abs(thin / _kirschning_jansen_zdiff(w, gap, h, er) - 1))
        line = CoupledLine(w, gap, h, er, 0.035)
        ten = 2 * solve_extrapolated(line).z_odd
        own = max(own, abs(ten / pair_zdiff(OuterSection(w, h, er, 0.035, gap)) - 1))
        inner = CoupledLine(w, gap, h, er, 0.035, top=round(rng.uniform(0.06, 0.4), 3))
        z = [solve_extrapolated(inner, cells=n).z_odd for n in (7, 10, 13)]
        cells = max(cells, max(z) / min(z) - 1)
    worst = {"closed_form_pct": closed, "two_solvers_pct": own, "cell_count_pct": cells}
    ok = max(worst.values()) < LIMIT
    return {"pairs": PAIRS, **{k: round(100 * v, 2) for k, v in worst.items()}, "limit_pct": 100 * LIMIT, "pass": ok}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(_path(n).relative_to(ROOT)) for n in BOARDS if not _path(n).is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase39", "times": times()}  # first, alone on the machine
    result |= {
        "release": release(),
        "every_section": every_section(),
        "pair_impedance": pair_impedance(),
        "phase_tests": phase_tests(),
        "verdicts": verdicts(tier2_runs()),
        "gates": gates((5, *range(8, 39))),
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase39_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name in ("times", "release", "every_section", "pair_impedance", "phase_tests", "verdicts", "gates"):
        print(f"{name}: {result[name]}")
    print(f"gate phase39: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
