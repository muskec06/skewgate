#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 48 gate: version 0.10.0 is checked as a whole.

Parts (all must pass):
1. Release (phase-48/02): pyproject and `skewgate --version` agree, are 0.10.0 or later, and CHANGELOG.md has the 0.10.0
   entry; the wheel installs and runs (gate 34's part).
2. Old report: tests/data/findings-0.9.0.json, written by the code of 0.9.0 on flyby-fixture, is read and compared with
   a run of this code: nothing new, gone or changed.
3. 7 series (phase-48/01): on data-center-dram-tester (XC7K160T) every connected I/O pin gets a standard of its bank's
   supply and t2.fpga_pins finds nothing; then one pin per bank in turn gets another one and is found alone.
4. Init: gate 47's part, now with a family pack for that board.
5. Triage: each board's run compares OK with its file, mpsoc-fixture too.
6. The tests of this phase pass, none skipped.
7. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
8. Gates 5 and 8-47 pass, are fresh (D-087) and took under 30 min of wall time together.
Writes evals/phase48_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

import gate_phase34
import gate_phase46
import gate_phase47
import shared_runs
import yaml
from gate_phase29 import BOARDS, _path, tier2_runs  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]
from gate_phase40 import triage

from skewgate.board.load import load_board
from skewgate.checks.t2.fpga_pins import fpga_pins, reference_pins
from skewgate.constraints import load_constraints
from skewgate.constraints.packs import find_pack, load_pack, resolve
from skewgate.report.diff import diff_reports
from skewgate.report.model import Report

ROOT = Path(__file__).resolve().parent.parent
VERSION = "0.10.0"
K7 = "data-center-dram-tester"
SUPPLIES = {"VDDQ": 1.2, "3V3_SYS": 3.3}  # DDR4 supply and the 3.3 V rail of the schematic
STANDARD = {1.2: "SSTL12", 3.3: "LVCMOS33"}  # UG471 Table 1-55
TESTS = tuple(f"tests/test_{n}.py" for n in ("zynq7_family_pack", "ultrascale_init", "constraints_init", "docs"))


def release() -> dict[str, object]:
    row = gate_phase34.release()
    later = tuple(int(x) for x in str(row["pyproject"]).split(".")) >= tuple(int(x) for x in VERSION.split("."))
    entry = f"## {VERSION}" in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    return row | {"entry_0_10_0": entry, "pass": bool(row["pass"]) and later and entry}


def _report(run: dict[str, Any]) -> Report:
    data = {k: v for k, v in run.items() if k in Report.model_fields}
    data["findings"] = [f for f in run["findings"] if not f["rule_id"].startswith("kicad.")]
    return Report.model_validate(data)


def old_report(run: dict[str, Any]) -> dict[str, object]:
    old = json.loads((ROOT / "tests" / "data" / "findings-0.9.0.json").read_text(encoding="utf-8"))
    got = diff_reports(_report(old), _report(run)).counts()
    ok = got["new"] == got["gone"] == got["changed"] == 0 and got["same"] > 0 and old["tool_version"] == "0.9.0"
    return {**got, "written_by": old["tool_version"], "pass": ok}


def seven_series() -> dict[str, object]:
    board = load_board(_path(K7))
    kept = yaml.safe_load((ROOT / "boards" / K7 / "constraints.yaml").read_text(encoding="utf-8"))["fpga"][0]
    fpga = next(f for f in board.footprints if f.refdes == kept["refdes"])
    bank_of = {m[1]: p.net for p in fpga.pads if p.net and (m := re.match(r"VCCO_(\d+)", p.pin_function or ""))}
    references = reference_pins(board, fpga, bank_of, load_pack(find_pack("7series")).io_standards[0].io_bank)
    pins: dict[str, tuple[str, str]] = {}  # port -> (ball, bank)
    for pad in fpga.pads:
        m = re.match(r"IO_.*?_(\d+)$", pad.pin_function or "")
        if m and pad.net and pad.pin not in references and not pad.net.startswith("unconnected-"):
            pins[pad.net.rsplit("/", 1)[-1]] = (pad.pin, m[1])
    source = {"document": "skewgate gate phase48", "revision": "1", "section": "trial, not a board limit"}
    entry = {"name": "FPGA", "refdes": kept["refdes"], "family": "kintex7", "xdc": "pins.xdc"}
    entry |= {"net_voltages": SUPPLIES, "source": source}

    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        limits = yaml.safe_dump({"version": 1, "includes": ["7series"], "fpga": [entry]})
        (folder / "constraints.yaml").write_text(limits, encoding="utf-8")

        def found(wrong: str | None) -> list[str]:
            lines: list[str] = []
            for port, (pin, bank) in sorted(pins.items()):
                volts = SUPPLIES[bank_of[bank]]
                standard = STANDARD[volts if port != wrong else 3.3 if volts == 1.2 else 1.2]
                line = f"set_property -dict {{PACKAGE_PIN {pin} IOSTANDARD {standard}}} [get_ports {{{port}}}]"
                lines.append(line)
            (folder / "pins.xdc").write_text("\n".join(lines) + "\n", encoding="utf-8")
            known, _ = resolve(load_constraints(folder / "constraints.yaml"), board)
            return [f.subject for f in fpga_pins(board, known).findings]

        quiet = found(None)
        trial = {bank: min(p for p, (_, b) in pins.items() if b == bank) for bank in {b for _, b in pins.values()}}
        wrong = [port for port in sorted(trial.values()) if found(port) != [port]]
    ok = not quiet and not wrong and len(trial) >= 4 and len(pins) >= 100
    return {"pins": len(pins), "banks": sorted(trial), "without_fault": quiet, "wrong": wrong, "pass": ok}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(_path(n).relative_to(ROOT)) for n in BOARDS if not _path(n).is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase48", "times": times()}  # first, alone on the machine
    runs = tier2_runs() | shared_runs.tier2([gate_phase47.FIXTURE])
    result |= {"release": release(), "old_report": old_report(runs["flyby-fixture"]), "seven_series": seven_series()}
    gate_phase46.CHAIN = (5, *range(8, 48))
    result |= {"init": gate_phase47.init(), "triage": triage(runs), "phase_tests": phase_tests()}
    result["gates"] = gate_phase46.chain()
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase48_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name in ("times", "release", "old_report", "seven_series", "init", "triage", "phase_tests", "gates"):
        print(f"{name}: {result[name]}")
    print(f"gate phase48: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
