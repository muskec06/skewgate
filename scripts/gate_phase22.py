#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 22 gate: onboarding on the boards that did not fit is measured.

Parts (all must pass):
1. Sheet-path nets (phase-22/01, D-116): `constraints init` on butterstick includes a DDR3 pack
   (ddr3, or ecp5-ddr3 since D-121) with prefix /FPGA-DDR3L/, and the file validates.
2. Compare (phase-22/02, D-117): `constraints init --compare` reports no group difference on the
   DDR4 tester and only the documented DDR3_CS line on artix-dc-scm.
3. Doctor (phase-22/03, D-118): `skewgate doctor` in this container (kicad-cli and openEMS
   installed) exits 0 and says every tier can run.
4. Quick start: every `uv run skewgate` block of docs/quickstart.md exits as stated.
5. Gates 5 and 8-21 pass and are fresh (scripts/run_gates.py, D-087).
Writes evals/phase22_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from gate_phase13 import gates
from gate_phase21 import OUT as OUT21
from gate_phase21 import _sk, quickstart  # pyright: ignore[reportPrivateUsage]

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "gate22"
ARTIX_GROUPS = ["group DDR3_T2: nets only in the skeleton [DDR3_CS], only in the file []"]


def sheet_paths() -> dict[str, object]:
    board = ROOT / "boards" / "butterstick" / "ButterStick.kicad_pcb"
    out = OUT / "butterstick" / "constraints.yaml"
    made = _sk(["constraints", "init", str(board), "--out", str(out), "--force"])
    valid = _sk(["constraints", "validate", str(out)]).returncode
    text = out.read_text(encoding="utf-8") if out.is_file() else ""
    # ddr3 in phase 22; the vendor pack ecp5-ddr3 from phase 23 on (D-121): either way with the sheet path
    pack = any(
        f"includes: [{p}]" in text and f'prefixes: {{{p}: "/FPGA-DDR3L/"}}' in text for p in ("ddr3", "ecp5-ddr3")
    )
    unfit = [line.removeprefix("check: ") for line in made.stdout.splitlines() if "fit no " in line]
    ok = made.returncode == 0 and valid == 0 and pack
    return {"init_exit": made.returncode, "validate_exit": valid, "ddr3_with_prefix": pack, "unfit": unfit, "pass": ok}


def compare() -> dict[str, object]:
    rows: dict[str, object] = {}
    expected = {
        "artix-dc-scm": ("artix-dc-scm.kicad_pcb", ARTIX_GROUPS),
        "data-center-dram-tester": ("data-center-rdimm-ddr4-tester.kicad_pcb", []),
    }
    ok = True
    for name, (file, want) in expected.items():
        d = ROOT / "boards" / name
        res = _sk(["constraints", "init", str(d / file), "--compare", str(d / "constraints.yaml")])
        lines = res.stdout.splitlines()[1:]
        groups = [line for line in lines if line.startswith("group ")]
        rows[name] = {"exit": res.returncode, "differences": len(lines), "group_lines": groups}
        ok = ok and groups == want and res.returncode == (1 if lines else 0)
    return {"boards": rows, "pass": ok}


def doctor() -> dict[str, object]:
    res = _sk(["doctor"])
    lines = res.stdout.splitlines()
    home = str(Path.home())
    ok = res.returncode == 0 and lines[-1:] == ["doctor: every tier can run"] and not any(home in x for x in lines)
    return {"exit": res.returncode, "lines": lines, "pass": ok}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    OUT21.mkdir(parents=True, exist_ok=True)
    result: dict[str, object] = {
        "gate": "phase22",
        "sheet_paths": sheet_paths(),
        "compare": compare(),
        "doctor": doctor(),
        "quickstart": quickstart(),
        "gates": gates((5, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21)),
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase22_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for key in ("sheet_paths", "compare", "doctor", "quickstart", "gates"):
        print(f"{key}: {result[key]}")
    print(f"gate phase22: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
