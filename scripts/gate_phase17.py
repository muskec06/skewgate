#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 17 gate: the release, the CI base diff and the T2 speed-up are measured.

Parts (all must pass):
1. Release: pyproject, `skewgate --version` and the HTML/RUL/DRU goldens say 0.2.0 or a later
   version, CHANGELOG has its entry and the 0.2.0 one, the wheel installs and runs (tests/test_package.py; D-101).
2. Review guide: every bash command in docs/review.md runs on the HDI fixture with the exit
   code the page states (check 1, triage 0, baseline 0, diff 0, html 0); written under out/.
3. CI base diff: tests/test_ci_base.py passes (diff lines in the job summary, D-102).
4. via_stub speed: t2.via_stub on the DDR4 tester takes at most half of the phase-16 time
   (26.1 s in evals/runtimes.json then) and every group net gives the same stubs as the per-net
   path of phase 16 (net items rebuilt per net).
5. Gates 5 and 8-16 pass and are fresh (scripts/run_gates.py, D-087).
Writes evals/phase17_gate.json; exit 0 on pass. Needs kicad-cli and bash scripts/fetch_boards.sh.
"""

from __future__ import annotations

import fnmatch
import json
import re
import subprocess
import sys
import time
import tomllib
from pathlib import Path

from gate_phase13 import gates

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skewgate.board import load_board  # noqa: E402
from skewgate.checks.t2.via_stub import via_stub, via_stubs  # noqa: E402
from skewgate.constraints import load_constraints  # noqa: E402
from skewgate.constraints.packs import resolve  # noqa: E402

VERSION = "0.2.0"
PHASE16_VIA_STUB_S = 26.1
DDR4 = ROOT / "boards" / "data-center-dram-tester"
OUT = "out/gate17"


def _run(cmd: list[str]) -> tuple[int, str]:
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return proc.returncode, (proc.stdout.strip().splitlines() or [""])[-1]


def release() -> dict[str, object]:
    """0.2.0 or a later version (phase-19/03: as gate 13 since D-101): CHANGELOG keeps the 0.2.0
    entry and has the current one, CLI and goldens say the current version."""
    ver = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    _, cli = _run(["uv", "run", "skewgate", "--version"])
    golden = sorted((ROOT / "tests" / "data" / "golden").iterdir())
    stale = [p.name for p in golden if "skewgate " in p.read_text() and f"skewgate {ver}" not in p.read_text()]
    text = (ROOT / "CHANGELOG.md").read_text()
    changelog = f"## {VERSION}" in text and f"## {ver}" in text
    code, wheel = _run([sys.executable, "-m", "pytest", "-q", "-m", "package", "tests/test_package.py"])
    later = tuple(int(x) for x in ver.split(".")) >= tuple(int(x) for x in VERSION.split("."))
    ok = later and cli == f"skewgate {ver}" and not stale and changelog and code == 0
    return {"pyproject": ver, "cli": cli, "stale_goldens": stale, "changelog": changelog, "wheel": wheel, "pass": ok}


def review_guide() -> dict[str, object]:
    text = (ROOT / "docs" / "review.md").read_text()
    blocks = re.findall(r"```bash\n(.*?)```", text, re.S)
    results: list[dict[str, object]] = []
    for block in blocks:
        stated = re.search(r"^# exit (\d+)", block, re.M)  # the page names the exit code (phase-31/02)
        lines = [ln for ln in block.replace("\\\n", " ").splitlines() if not ln.startswith("#")]
        cmd = " ".join(lines).strip().replace("out/", f"{OUT}/")
        if " triage init " in cmd:
            cmd += " --force"
        code = subprocess.run(["bash", "-c", cmd], cwd=ROOT, capture_output=True, text=True).returncode
        verb = cmd.split()[3]
        ok = stated is not None and code == int(stated.group(1))
        results.append({"command": f"skewgate {verb}", "exit": code, "ok": ok})
    ok = len(blocks) >= 5 and all(r["ok"] for r in results)
    return {"commands": results, "pass": ok}


def ci_base() -> dict[str, object]:
    code, last = _run([sys.executable, "-m", "pytest", "-q", "tests/test_ci_base.py"])
    return {"pytest": last, "pass": code == 0}


def via_stub_speed() -> dict[str, object]:
    board = load_board(DDR4 / "data-center-rdimm-ddr4-tester.kicad_pcb")
    constraints, _ = resolve(load_constraints(DDR4 / "constraints.yaml"), board)
    start = time.perf_counter()
    findings = via_stub(board, constraints).findings
    seconds = time.perf_counter() - start
    patterns = [p for g in constraints.spec.groups if g.max_stub is not None for p in g.nets]
    nets = sorted(n.name for n in board.nets if any(fnmatch.fnmatchcase(n.name, p) for p in patterns))
    from skewgate.board.delay import StackupDelays
    from skewgate.board.graph import net_items

    by_net, delays = net_items(board), StackupDelays(board)
    same = all(via_stubs(board, n, by_net, delays) == via_stubs(board, n) for n in nets)
    ok = seconds <= PHASE16_VIA_STUB_S / 2 and same
    return {
        "seconds": round(seconds, 2),
        "phase16_seconds": PHASE16_VIA_STUB_S,
        "findings": len(findings),
        "nets_compared": len(nets),
        "same_stubs": same,
        "pass": ok,
    }


def main() -> int:
    (ROOT / OUT).mkdir(parents=True, exist_ok=True)
    result: dict[str, object] = {
        "gate": "phase17",
        "release": release(),
        "review_guide": review_guide(),
        "ci_base": ci_base(),
        "via_stub_speed": via_stub_speed(),
        "gates": gates((5, 8, 9, 10, 11, 12, 13, 14, 15, 16)),
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase17_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for key in ("release", "review_guide", "ci_base", "via_stub_speed", "gates"):
        print(f"{key}: {result[key]}")
    print(f"gate phase17: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
