#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 31 gate: 0.4.0 is what the documents describe.

Parts (all must pass):
1. Release (phase-31/03): version 0.4.0 or later in pyproject, `skewgate --version` and the goldens;
   CHANGELOG has the 0.4.0 entry and the current one; the wheel installs and runs.
2. Documents (phase-31/02): the commands of the user documents exist, those of docs/quickstart.md and
   docs/review.md run with their stated exit codes, and the excerpts of docs/review.md are current.
3. Crosstalk (phase-31/01, D-158): t2.crosstalk runs on a committed board, or it is skipped on all
   with the reason that names what is needed, and docs/triage/pack-sources.md holds the search.
4. Verdicts: every own T2 finding on the six boards has a true or undecided verdict.
5. Gates 5 and 8-30 pass and are fresh (scripts/run_gates.py, D-087).
Writes evals/phase31_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh.
"""

from __future__ import annotations

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import gate_phase19
from gate_phase13 import gates
from gate_phase29 import BOARDS, _path, _run, verdicts  # pyright: ignore[reportPrivateUsage]

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "gate31"
VERSION = "0.4.0"
SEARCH = "## Crosstalk screen: edge rate and noise limit"
DOC_TESTS = ("tests/test_docs.py", "tests/test_quickstart.py", "tests/test_review_page.py")


def release() -> dict[str, object]:
    """Gate 19's release part (current version everywhere, wheel), for 0.4.0 or later."""
    result = gate_phase19.release()
    later = tuple(int(x) for x in str(result["pyproject"]).split(".")) >= (0, 4, 0)
    entry = f"## {VERSION}" in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    return result | {"entry_0_4_0": entry, "pass": bool(result["pass"]) and later and entry}


def documents() -> dict[str, object]:
    proc = subprocess.run([sys.executable, "-m", "pytest", "-q", *DOC_TESTS], cwd=ROOT, capture_output=True, text=True)
    last = (proc.stdout.strip().splitlines() or [""])[-1]
    return {"pytest": last, "pass": proc.returncode == 0 and "skipped" not in last}


def crosstalk(runs: dict[str, dict[str, Any]]) -> dict[str, object]:
    checks = {n: next((c for c in d.get("checks", []) if c["rule_id"] == "t2.crosstalk"), {}) for n, d in runs.items()}
    status = {n: str(c.get("status", "missing")) for n, c in checks.items()}
    ran = sorted(n for n, s in status.items() if s == "ok")
    named = all("cited edge rate and noise limit" in str(c.get("reason", "")) for c in checks.values())
    searched = SEARCH in (ROOT / "docs" / "triage" / "pack-sources.md").read_text(encoding="utf-8")
    all_skipped = set(status.values()) == {"skipped"}
    ok = bool(ran) or (all_skipped and named and searched)
    return {"status": status, "ran_on": ran, "reason_names_needs": named, "search_recorded": searched, "pass": ok}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    missing = [str(_path(n).relative_to(ROOT)) for n in BOARDS if not _path(n).is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    with ThreadPoolExecutor(3) as pool:
        futures = {n: pool.submit(_run, n, 2, OUT / f"t2-{n}") for n in BOARDS}
    runs = {n: f.result()[1] for n, f in futures.items()}
    result: dict[str, object] = {
        "gate": "phase31",
        "release": release(),
        "documents": documents(),
        "crosstalk": crosstalk(runs),
        "verdicts": verdicts(runs),
        "gates": gates((5, *range(8, 31))),
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase31_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name in ("release", "documents", "crosstalk", "verdicts", "gates"):
        print(f"{name}: {result[name]}")
    print(f"gate phase31: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
