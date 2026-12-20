#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 24 gate: ECP5 pin screening is measured.

Parts (all must pass):
1. Pack (phase-24/01, D-124): rules/ecp5.yaml validates; io_standards ecp5 is verified, cites
   FPGA-TN-02032 and gives a VCCIO for every IO_TYPE.
2. LPF (phase-24/02a, D-125): the LPF fixture parses with no unknown lines and gives ports.
3. Pinout (phase-24/02b, D-126): the synthetic pinout fixture gives a ball-to-bank map and picks
   CABGA381 for that package's balls.
4. Init (phase-24/03, D-127): `constraints init` on butterstick writes `family: ecp5` and validates.
5. Board: t2.fpga_pins on butterstick runs, or skips with the named reason (no LPF upstream).
6. Gates 5 and 8-23 pass and are fresh (scripts/run_gates.py, D-087).
Writes evals/phase24_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from gate_phase13 import gates
from gate_phase21 import _sk  # pyright: ignore[reportPrivateUsage]

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skewgate.board.lpf import load_lpf  # noqa: E402
from skewgate.board.pinout import load_pinout  # noqa: E402
from skewgate.constraints.packs import find_pack, load_pack  # noqa: E402

OUT = ROOT / "out" / "gate24"
BOARD = ROOT / "boards" / "butterstick" / "ButterStick.kicad_pcb"
FIX = ROOT / "tests" / "fixtures" / "constraints"
SKIP_REASON = "no fpga entry names an xdc or lpf file"


def pack() -> dict[str, object]:
    fams = load_pack(find_pack("ecp5")).io_standards
    fam = fams[0] if [f.name for f in fams] == ["ecp5"] else None
    cited = bool(fam and fam.verified and fam.source and "FPGA-TN-02032" in fam.source.document)
    types = len(fam.vcco) if fam else 0
    return {"io_types": types, "cited": cited, "io_pin": bool(fam and fam.io_pin), "pass": cited and types >= 28}


def lpf() -> dict[str, object]:
    res = load_lpf(FIX / "fpga.lpf")
    return {"ports": len(res.ports), "unknown": len(res.unknown), "pass": bool(res.ports) and not res.unknown}


def pinout() -> dict[str, object]:
    table = load_pinout(FIX / "ecp5_pinout.csv")
    banks = table.banks("CABGA381")
    package, share = table.best_package(set(banks))
    ok = bool(banks) and package == "CABGA381" and share == 1.0
    return {"packages": table.packages, "balls": len(banks), "picked": package, "pass": ok}


def init() -> dict[str, object]:
    out = OUT / "init" / "constraints.yaml"
    made = _sk(["constraints", "init", str(BOARD), "--out", str(out), "--force"]).returncode
    valid = _sk(["constraints", "validate", str(out)]).returncode
    text = out.read_text(encoding="utf-8") if out.is_file() else ""
    named = "family: ecp5" in text and "refdes: U4" in text
    return {"init_exit": made, "validate_exit": valid, "family_ecp5": named, "pass": not made and not valid and named}


def board() -> dict[str, object]:
    out = OUT / "board"
    args = ["check", str(BOARD), "--tier", "2", "--constraints", str(BOARD.parent / "constraints.yaml")]
    code = _sk([*args, "--out", str(out)]).returncode
    data = json.loads((out / "findings.json").read_text(encoding="utf-8"))
    pins = next(c for c in data["checks"] if c["rule_id"] == "t2.fpga_pins")
    ok = code in (0, 1) and (pins["status"] != "skipped" or pins["reason"] == SKIP_REASON)
    return {
        "exit": code,
        "status": pins["status"],
        "reason": pins["reason"],
        "findings": len(data["findings"]),
        "pass": ok,
    }


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    result: dict[str, object] = {
        "gate": "phase24",
        "pack": pack(),
        "lpf": lpf(),
        "pinout": pinout(),
        "init": init(),
        "board": board(),
        "gates": gates((5, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23)),
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase24_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for key in ("pack", "lpf", "pinout", "init", "board", "gates"):
        print(f"{key}: {result[key]}")
    print(f"gate phase24: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
