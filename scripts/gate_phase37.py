#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 37 gate: 0.6.0 is what the documents describe.

Parts (all must pass):
1. Release (phase-37/03): version 0.6.0 or later in pyproject, `skewgate --version` and the goldens;
   CHANGELOG has the 0.6.0 entry and the current one; the wheel installs and runs.
2. Documents: the commands of the user documents run, as in gate 34.
3. Fast solves (phase-37/01, D-181): the crosstalk trial of gate 36 on both Zynq boards, solved here again,
   gives the recorded medians within 0.1 % points in under TRIAL_LIMIT_S.
4. The tests of this phase pass, none skipped.
5. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
6. Verdicts: every own T2 finding on the seven boards has a true or undecided verdict.
7. Gates 5 and 8-36 pass and are fresh (D-087).
Writes evals/phase37_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import gate_phase34
import shared_runs
from gate_phase13 import gates
from gate_phase29 import BOARDS, _path, tier2_runs, verdicts  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]
from gate_phase36 import joined

ROOT = Path(__file__).resolve().parent.parent
VERSION = "0.6.0"
TRIAL_LIMIT_S = 60.0  # both boards with reading them; the solves of the first alone took 783 s before
# screen, solve: docs/triage/pack-sources.md; before the solve's grid was corrected (D-189): 4.4, 1.1 and 15.3, 7.2
MEDIANS = {"zynq7020-som": (5.7, 1.2), "zynq7035-som": (15.6, 7.1)}
TESTS = ("tests/test_coupled.py", "tests/test_zynq7_family_pack.py", "tests/test_crosstalk_route.py")


def release() -> dict[str, object]:
    """Gate 34's release part (current version everywhere, wheel), for 0.6.0 or later."""
    row = gate_phase34.release()
    later = tuple(int(x) for x in str(row["pyproject"]).split(".")) >= tuple(int(x) for x in VERSION.split("."))
    entry = f"## {VERSION}" in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    return row | {"entry_0_6_0": entry, "pass": bool(row["pass"]) and later and entry}


@shared_runs.once("gate37-solves")
def fast_solves() -> dict[str, object]:

    def solve() -> dict[str, object]:
        (shared_runs.OUT / "crosstalk-trial.json").unlink(missing_ok=True)  # solve here, take no stored result
        return joined()

    trial, walls = shared_runs.within(TRIAL_LIMIT_S, solve)
    seconds = walls[-1]
    found: dict[str, dict[str, float]] = trial["boards"]  # type: ignore[assignment]
    medians = {n: (b["median_screen_pct"], b["median_solve_pct"]) for n, b in found.items()}
    near = all(abs(x - y) < 0.1 + 1e-9 for n in MEDIANS for x, y in zip(medians[n], MEDIANS[n], strict=True))
    ok = bool(trial["pass"]) and near and seconds < TRIAL_LIMIT_S
    return {
        "seconds": seconds,
        "walls_s": walls,
        "limit_s": TRIAL_LIMIT_S,
        "medians_pct": medians,
        "as_recorded": near,
        "pass": ok,
    }


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(_path(n).relative_to(ROOT)) for n in BOARDS if not _path(n).is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase37", "times": times()}  # first, alone on the machine
    result["fast_solves"] = fast_solves()  # timed, alone as well
    result |= shared_runs.side_by_side(release=release, documents=gate_phase34.documents, phase_tests=phase_tests)
    result |= {
        "verdicts": verdicts(tier2_runs()),
        "gates": gates((5, *range(8, 37))),
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase37_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name in ("times", "release", "documents", "fast_solves", "phase_tests", "verdicts", "gates"):
        print(f"{name}: {result[name]}")
    print(f"gate phase37: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
