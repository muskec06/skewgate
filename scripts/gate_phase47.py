#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 47 gate: UltraScale and UltraScale+ boards are screened like 7-series ones.

Parts (all must pass):
1. Fixture (phase-47/03): a second reader (text of the board file and of pl.xdc alone) finds the two rows that are
   longer than the clock or strobe of their bus and the two pins that break their bank; the tier 2 run gives these four.
2. Skew trial: every net of both buses that is judged against a clock or strobe is made longer in turn; t1.skew names
   this net and no other, against the clock or strobe of its bus.
3. Pin trial: each port of pl.xdc gets a standard of another supply in turn; t2.fpga_pins names it and no other.
4. Init: `constraints init` gives the packs and prefixes that the constraints.yaml of each board has, and at least its
   endpoints. hdi-fixture is left out: its constraints were written by hand and use no pack.
5. Triage: each board's run compares OK with its file, the fixture too.
6. The tests of this phase pass, none skipped.
7. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
8. Gates 5 and 8-46 pass, are fresh (D-087) and took under 30 min of wall time together.
Writes evals/phase47_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import json
import math
import re
import sys
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Any

import gate_phase46
import make_mpsoc_fixture as fixture
import shared_runs
import yaml
from gate_phase29 import BOARDS, _path, tier2_runs  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]
from gate_phase40 import triage

from skewgate.board.load import load_board
from skewgate.checks.registry import CheckResult
from skewgate.checks.t1.skew import skew
from skewgate.checks.t2.fpga_pins import fpga_pins
from skewgate.constraints import load_constraints
from skewgate.constraints.init import build
from skewgate.constraints.packs import resolve
from skewgate.report.model import Finding

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = "mpsoc-fixture"
TESTS = tuple(
    f"tests/test_{n}.py"
    for n in ("ultrascale_pack", "ultrascale_init", "two_buses", "pair_signs", "lanes_by_pin", "mpsoc_fixture")
)
SUPPLY = {"POD12": 1.2, "SSTL12": 1.2, "LVCMOS18": 1.8, "LVCMOS33": 3.3}  # UG571 Table 1-77, for the second reader
OTHER = {1.2: "LVCMOS18", 1.8: "LVCMOS12", 3.3: "LVCMOS18"}


def _findings(result: CheckResult | list[Finding]) -> list[Finding]:
    return result.findings if isinstance(result, CheckResult) else result


def _reference(net: str) -> str:
    """The true net of the clock or strobe that `net` is timed by, from the script's own names."""
    if m := re.match(r"PS_DQ(\d+)$", net):
        return "U2_LDQS+" if int(m[1]) < 8 else "U2_UDQS+"
    if m := re.match(r"U2_([LU])DM#$", net):
        return f"U2_{m[1]}DQS+"
    if m := re.match(r"PL_DQ(\d+)$", net):
        return f"PL_DQS{int(m[1]) // 8}_T"
    if m := re.match(r"PL_DM(\d)_N$", net):
        return f"PL_DQS{m[1]}_T"
    return "PS_CK+" if net.startswith("PS_") else "PL_CK_T"


def _timed_nets() -> list[str]:
    rows = [*fixture.ps_bus(), *fixture.pl_bus()]
    return [str(r[0]) for r in rows if not isinstance(r[0], tuple)]


def seeded(run: dict[str, Any]) -> dict[str, object]:
    text = fixture.PCB.read_text(encoding="utf-8")
    code = {int(k): n for k, n in re.findall(r'\n\t\(net (\d+) "([^"]+)"\)', text)}
    length: dict[str, float] = defaultdict(float)
    for x0, y0, x1, y1, k in re.findall(
        r"\(segment \(start (\S+) (\S+)\) \(end (\S+) (\S+)\) .*?\(net (\d+)\)\)", text
    ):
        length[code[int(k)]] += math.dist((float(x0), float(y0)), (float(x1), float(y1)))
    longer = {n for n in _timed_nets() if abs(length[n] - length[_reference(n)]) > 0.001}
    body = text[text.index('"Reference" "U1"') :]
    body = body[: body.index("\n\t)")]
    pads = {
        p: (n, f)
        for p, n, f in re.findall(r'\(pad "(\w+)" .*?\(net \d+ "([^"]+)"\)(?: \(pinfunction "([^"]+)"\))?\)', body)
    }
    supply = {f[5:]: float(n[1:].partition("_")[0].replace("V", ".")) for n, f in pads.values() if "VCCO_" in f}
    xdc = fixture.XDC.read_text(encoding="utf-8")
    ports = re.findall(r"PACKAGE_PIN (\w+) IOSTANDARD (\w+)\} \[get_ports (\S+)\]", xdc)
    pins = {p: pads[pin][1] for pin, _, p in ports}
    broken = {
        p
        for _, std, p in ports
        if SUPPLY[std.removeprefix("DIFF_").removesuffix("_DCI")] != supply[pins[p].rpartition("_")[2]]
    }
    clocks = {p for p in re.findall(r"create_clock .*?\[get_ports (\S+)\]", xdc) if "_GC_" not in pins[p]}
    want = {("t1.skew", n) for n in longer} | {("t2.fpga_pins", p) for p in broken | clocks}
    got = [(f["rule_id"], f["subject"]) for f in run["findings"] if not f["rule_id"].startswith("kicad.")]
    ok = len(want) == len(got) == 4 and set(got) == want
    return {"second_reader": sorted(map(list, want)), "found": sorted(map(list, got)), "pass": ok}


def skew_trial() -> dict[str, object]:
    constraints = load_constraints(fixture.DIR / "constraints.yaml")
    nets, wrong = _timed_nets(), list[str]()
    for net in nets:
        board = fixture.build({net: fixture.DETOUR}).build()
        known, _ = resolve(constraints, board)
        found = _findings(skew(board, known))
        base = re.sub(r"[+]$|_T$", "", _reference(net))
        if [f.subject for f in found] != [net] or f"against {base}," not in found[0].message:
            wrong.append(net)
    board = fixture.build({}).build()
    quiet = len(_findings(skew(board, resolve(constraints, board)[0])))
    return {"nets": len(nets), "wrong": wrong, "findings_without_fault": quiet, "pass": not wrong and not quiet}


def pin_trial() -> dict[str, object]:
    board = load_board(fixture.PCB)
    text = fixture.XDC.read_text(encoding="utf-8").replace("LVCMOS33", "LVCMOS18")
    text = "\n".join(line for line in text.splitlines() if not line.endswith("[get_ports refclk]") or "PACKAGE" in line)
    ports = re.findall(r"IOSTANDARD (\w+)\} \[get_ports (\S+)\]", text)
    wrong = list[str]()
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "constraints.yaml").write_text((fixture.DIR / "constraints.yaml").read_text(encoding="utf-8"))

        def subjects(xdc: str) -> list[str]:
            (folder / "pl.xdc").write_text(xdc, encoding="utf-8")
            known, _ = resolve(load_constraints(folder / "constraints.yaml"), board)
            return sorted({f.subject for f in _findings(fpga_pins(board, known))})

        quiet = subjects(text)
        for std, port in ports:
            volts = SUPPLY[std.removeprefix("DIFF_").removesuffix("_DCI")]
            changed = text.replace(
                f"IOSTANDARD {std}}} [get_ports {port}]", f"IOSTANDARD {OTHER[volts]}}} [get_ports {port}]"
            )
            if changed == text or subjects(changed) != [port]:
                wrong.append(port)
    return {"ports": len(ports), "wrong": wrong, "found_without_fault": quiet, "pass": not wrong and not quiet}


@shared_runs.once("init")
def init() -> dict[str, object]:
    rows: dict[str, dict[str, object]] = {}
    for name in (*(b for b in BOARDS if b != "hdi-fixture"), FIXTURE):
        path = fixture.PCB if name == FIXTURE else _path(name)
        made = yaml.safe_load(build(load_board(path), path.name).text)
        kept = yaml.safe_load((path.parent / "constraints.yaml").read_text(encoding="utf-8"))
        same = {k: made.get(k) == kept.get(k) for k in ("includes", "prefixes")}
        ends, had = made.get("endpoints") or {}, kept.get("endpoints") or {}
        same["endpoints"] = all(ends.get(k) == v for k, v in had.items())
        rows[name] = {"packs": made.get("includes"), **same, "pass": all(same.values())}
    return {"boards": rows, "pass": all(bool(r["pass"]) for r in rows.values())}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(_path(n).relative_to(ROOT)) for n in BOARDS if not _path(n).is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase47", "times": times()}  # first, alone on the machine
    runs = tier2_runs() | shared_runs.tier2([FIXTURE])
    result |= {"seeded": seeded(runs[FIXTURE]), "skew_trial": skew_trial(), "pin_trial": pin_trial(), "init": init()}
    gate_phase46.CHAIN = (5, *range(8, 47))
    result |= {"triage": triage(runs), "phase_tests": phase_tests(), "gates": gate_phase46.chain()}
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase47_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name in ("times", "seeded", "skew_trial", "pin_trial", "init", "triage", "phase_tests", "gates"):
        print(f"{name}: {result[name]}")
    print(f"gate phase47: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
