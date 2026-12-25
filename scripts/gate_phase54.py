#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 54 gate: version 0.12.0, and Microchip's limits for DDR3 and DDR4 on PolarFire.

Parts (all must pass):
1. Release (phase-54/03): pyproject and `skewgate --version` agree, are 0.12.0 or later, CHANGELOG.md has the 0.12.0
   entry, and the wheel installs, runs and loads every pack.
2. Old report: tests/data/findings-0.11.0.json, written by the code of 0.11.0 on flyby-fixture, is read and compared
   with today's run: nothing new, gone or changed.
3. Packs: each limit in rules/polarfire-ddr3.yaml and polarfire-ddr4.yaml is the number that
   docs/triage/pack-sources.md records from the guide, and no other limit is in them.
4. Gate 53's pack and lpddr4 (polarfire-som), gate 49's names, gate 51's memories, gate 50's series, gate 47's init.
5. Triage: each board's run compares OK with its file.
6. The tests of this phase pass, none skipped.
7. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
8. Gates 5 and 8-53 pass, are fresh (D-087) and took under 30 min of wall time together (D-243).
Writes evals/phase54_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

import gate_phase34
import gate_phase46
import gate_phase47
import gate_phase49
import gate_phase50
import gate_phase51
import gate_phase53
import shared_runs
from gate_phase29 import BOARDS, _path, tier2_runs  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]
from gate_phase40 import triage

from skewgate.constraints.packs import find_pack, load_pack
from skewgate.report.diff import diff_reports
from skewgate.report.model import Report

ROOT = Path(__file__).resolve().parent.parent
VERSION = "0.12.0"
OLD = "0.11.0"
# (row of the triage table, template, fields); the numbers of the row are in the order of the fields
LIMITS = (("DQ, DM to DQS", "dq_lane", "max_skew"), ("address and command to CK", "addr_cmd", "max_skew"))
FIELDS = ("max_skew", "max_pair_skew", "min_clock_lag", "max_clock_lag", "min_delay", "max_delay")
TESTS = tuple(f"tests/test_{n}.py" for n in ("polarfire_pack", "packs", "findings_diff", "once"))


def release() -> dict[str, object]:
    row = gate_phase34.release()
    later = tuple(int(x) for x in str(row["pyproject"]).split(".")) >= tuple(int(x) for x in VERSION.split("."))
    entry = f"## {VERSION}" in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    return row | {"entry_0_12_0": entry, "pass": bool(row["pass"]) and later and entry}


def old_report(run: dict[str, Any]) -> dict[str, object]:
    text = (ROOT / "tests" / "data" / f"findings-{OLD}.json").read_text(encoding="utf-8")
    old = Report.model_validate_json(text)
    got = diff_reports(old, Report.model_validate(run)).counts()
    ok = got["new"] == got["gone"] == got["changed"] == 0 and got["same"] > 0 and old.tool_version == OLD
    return {**got, "written_by": old.tool_version, "pass": ok}


def packs() -> dict[str, object]:
    """The limits of the two packs against the triage table, which was read from the guide."""
    table = (ROOT / "docs" / "triage" / "pack-sources.md").read_text(encoding="utf-8").splitlines()
    wrong = list[str]()
    for name in ("polarfire-ddr3", "polarfire-ddr4"):
        rows = {c[2].strip(): c[3] for x in table if len(c := x.split("|")) > 5 and c[1].strip() == name}
        data = load_pack(find_pack(name))

        def numbers(row: str, rows: dict[str, str] = rows) -> list[float]:
            return [float(x) for x in re.findall(r"\d+(?:\.\d+)?", rows[row])]

        got = {(g.name, f): v.value for g in data.templates for f in FIELDS if (v := getattr(g, f))}
        if got != {(template, field): numbers(row)[0] for row, template, field in LIMITS}:
            wrong.append(f"{name}: limits {got}")
        values = {
            i.differential: (i.target.value, i.tolerance.value) for i in data.impedance if i.target and i.tolerance
        }
        text = numbers("impedance")
        # "a ohm +/-t %, b ohm +/-u %" or "a / b ohm +/-t %"
        (a, t, b, u) = text if len(text) == 4 else (text[0], text[2], text[1], text[2])
        if values != {False: (a, t), True: (b, u)}:
            wrong.append(f"{name}: impedance {values}")
        if not all(x.verified for x in (*data.templates, *data.impedance)):
            wrong.append(f"{name}: not verified")
    return {"packs": 2, "wrong": wrong, "pass": not wrong}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(p.relative_to(ROOT)) for p in (*map(_path, BOARDS), gate_phase53.PCB) if not p.is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase54", "times": times()}  # first, alone on the machine
    runs = tier2_runs() | shared_runs.tier2([gate_phase47.FIXTURE, gate_phase53.BOARD])
    gate_phase46.CHAIN = (5, *range(8, 54))
    result |= {
        "release": release(),
        "old_report": old_report(runs["flyby-fixture"]),
        "packs": packs(),
        "lpddr4_pack": gate_phase53.pack(),
        "lpddr4": gate_phase53.lpddr4(),
        "memories": gate_phase51.memories(),
        "names": gate_phase49.names(),
        "series": gate_phase50.series(),
    }
    result |= {"init": gate_phase47.init(), "triage": triage(runs), "phase_tests": phase_tests()}
    result["gates"] = gate_phase46.chain()
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase54_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, part in result.items():
        if isinstance(part, dict):
            print(f"{name}: {part}")
    print(f"gate phase54: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
