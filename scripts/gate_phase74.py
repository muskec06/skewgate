#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 74 gate: what the pilot board taught. The report says what the file lacks, judges nothing on numbers nobody
entered, and keeps a finding whose net changed the sheet.

Parts (all must pass):
1. Missing input. Boards of our own with no stackup, KiCad's made-up one and one of their own, each with and without a
   fill of the plane, for an AMD part, with and without its package delays: the head of the report names just what is
   missing, and nothing where all is there. A skew seeded on each is found where there is a stackup. Impedance has a
   verdict on the stackup of their own alone.
2. Short ways. The same trace as one piece and as two pieces on both sides of a gap, 0.05 mm under and over 2 mm in all:
   listed, or judged. A track 0.01 mm inside and outside the edge of a via on a plane layer: no finding, or one.
3. Sheets. The findings of the nine boards of the repo with every net put on a sheet, and then on another: `diff` finds
   nothing new or gone, and each verdict of the triage files is kept. Two nets that then have one name are not matched.
4. Boards as before: the code of 0.29.0, taken from git, gives the same tier 1 and 2 findings, margins and "not checked"
   lines on the nine boards but for D-310 (gate 71's same_as), and that changes 22 impedance findings and one track.
5. Release 0.30.0 and the report of 0.29.0 (gate 58's release and old_report).
6. The owners, limits and package of gate 73, and the parts of gates 47 to 72 that it repeats.
7. Triage: each board's run compares OK with its file.
8. The tests of this phase pass, none skipped.
9. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
10. Gates 5 and 8-73 pass, are fresh (D-087) and took under 30 min of wall time together (D-243).
Writes evals/phase74_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh, kicad-cli 10 and the git history.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

import itertools
import json
import sys
import tempfile
from pathlib import Path
from typing import Any

import gate_phase46
import gate_phase47
import gate_phase49
import gate_phase50
import gate_phase51
import gate_phase53
import gate_phase55
import gate_phase56
import gate_phase57
import gate_phase58
import gate_phase59
import gate_phase60
import gate_phase61
import gate_phase62
import gate_phase63
import gate_phase64
import gate_phase65
import gate_phase66
import gate_phase67
import gate_phase68
import gate_phase69
import gate_phase70
import gate_phase71
import gate_phase72
import gate_phase73
import shared_runs
from gate_phase29 import BOARDS, _path, tier2_runs
from gate_phase32 import _pytest, times
from gate_phase40 import triage

from skewgate.board.model import Board, Fill
from skewgate.pipeline import run_board
from skewgate.report.baseline import compare
from skewgate.report.causes import by_kicad
from skewgate.report.diff import diff_reports
from skewgate.report.model import Finding, Report
from skewgate.report.write import summary

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tests.fixtures.builder import BoardBuilder  # noqa: E402

VERSION = "0.30.0"
OLD = "0.29.0"
OLD_COMMIT = "872b7b2"  # phase-73/05, version 0.29.0
NAMES = ("missing_input", "findings_diff", "split_sheets", "baseline", "triage_init")
TESTS = tuple(f"tests/test_{n}.py" for n in NAMES)

SOURCE = "source: {document: made up, revision: '1', section: '1'}"
SPEC = f"""version: 1
layers: [{{name: In1.Cu, role: plane, nets: [GND], {SOURCE}}}]
groups: [{{name: G, nets: ["D*"], max_skew: 5 ps, reference: [GND], {SOURCE}}}]
impedance: [{{name: Z, target: 30 ohm, tolerance: 5 %, layers: [F.Cu], {SOURCE}}}]
"""
FPGA = f"fpga: [{{name: F, refdes: U1, family: kintex7, {SOURCE}}}]\n"
STACKS: dict[str, float | None] = {"none": None, "KiCad's": 4.5, "own": 4.2}  # dielectrics of the builder's board
SHORT = 2.0  # mm of a section on a net that are listed only (D-310)
MOVED = (22, 1)  # findings of the nine boards that D-310 changes: impedance without a verdict, tracks on a plane layer


def _board(epsilon_r: float | None, filled: bool = True, length: float = 40.0) -> Board:
    """Three nets of `length` over a ground plane, the first 3 mm longer."""
    b = BoardBuilder(copper=4, epsilon_r=epsilon_r or 4.2)
    for i in range(3):
        end = length + 3 * (i == 0)
        b.pad("U1", f"{i}", f"D{i}", (0, i)).pad("U2", f"{i}", f"D{i}", (end, i)).track(f"D{i}", [(0, i), (end, i)])
    ring = [(-5.0, -5.0), (length + 9, -5.0), (length + 9, 9.0), (-5.0, 9.0)]
    board = b.zone("GND", "In1.Cu", ring).build()
    if filled:
        zones = tuple(
            z.model_copy(update={"fills": (Fill(layer="In1.Cu", xy=tuple(v for p in z.outline for v in (p.x, p.y))),)})
            for z in board.zones
        )
        board = board.model_copy(update={"zones": zones})
    return board if epsilon_r else board.model_copy(update={"stackup": None})


def _report(board: Board, folder: Path, fpga: str = "") -> Report:
    path = folder / "own.yaml"
    path.write_text(SPEC + fpga)
    (folder / "pkg.csv").write_text("".join(f"{i},10,10\n" for i in range(9)))
    return run_board(board, "b", 2, path)


def missing_input() -> dict[str, object]:
    wrong, tried = list[str](), 0
    with tempfile.TemporaryDirectory() as tmp:
        for (stack, eps), filled, package in itertools.product(STACKS.items(), (False, True), (None, False, True)):
            fpga = "" if package is None else FPGA
            if package:
                fpga = fpga.replace("kintex7", "kintex7, package_delays: pkg.csv")
            report = _report(_board(eps, filled), Path(tmp), fpga)
            want = (
                {"t1.skew", "t2.impedance"} if eps is None else {"t2.impedance"} if stack == "KiCad's" else set[str]()
            )
            want |= set() if filled else {"t2.reference_plane"}
            want |= {"package"} if package is False and eps is not None else set()
            got = {line.split()[0] for line in report.missing_input}
            head = summary(report).split("\n")[:12]
            shown = {line.split()[1] for line in head if line.startswith("MISSING: ")}
            skews = {f.subject for f in report.findings if f.rule_id == "t1.skew"}
            ohms = {f.severity.value for f in report.findings if f.rule_id == "t2.impedance"}
            levels = {"none": set[str](), "KiCad's": {"info"}, "own": {"warning"}}[stack]
            tried += 1
            if not got == shown == want or skews != ({"D0"} if eps else set()) or ohms != levels:
                wrong.append(f"{stack}, filled {filled}, package {package}: {sorted(got)}, {sorted(skews)}, {ohms}")
    return {"boards": tried, "wrong": wrong, "pass": tried == 18 and not wrong}


def short_ways() -> dict[str, object]:
    wrong = list[str]()
    with tempfile.TemporaryDirectory() as tmp:
        for over, pieces in itertools.product((-0.05, 0.05), (1, 2)):
            way = (SHORT + over) / pieces
            b = BoardBuilder(copper=4, epsilon_r=4.2)
            for k in range(pieces):  # the second piece on the far side of a way on the other outer layer
                x = 10.0 * k
                b.pad(f"U{k}", "1", "D0", (x, 0)).track("D0", [(x, 0), (x + way, 0)])
            ring = [(-5.0, -5.0), (20.0, -5.0), (20.0, 5.0), (-5.0, 5.0)]
            report = _report(b.zone("GND", "In1.Cu", ring).build(), Path(tmp))
            got = [f.severity.value for f in report.findings if f.rule_id == "t2.impedance"]
            if got != ["info" if over < 0 else "warning"]:
                wrong.append(f"{pieces} piece(s), {SHORT + over:.2f} mm: {got}")
        for over in (-0.01, 0.01):
            b = BoardBuilder(copper=4).pad("U1", "1", "D0", (0, 0)).via("D0", (0, 0), size=0.5)
            b.track("D0", [(-0.1, 0), (0.25 + over, 0)], "In1.Cu")
            got = [f.subject for f in _report(b.build(), Path(tmp)).findings if f.rule_id == "t2.layer_role"]
            if got != ([] if over < 0 else ["D0"]):
                wrong.append(f"track {over:+.2f} mm at the edge of a via: {got}")
    return {"tried": 6, "wrong": wrong, "pass": not wrong}


def _on_sheet(report: Report, sheet: str) -> Report:
    """Every net on one sheet; a subject can name several nets."""

    def moved(f: Finding) -> Finding:
        nets = [f"/{sheet}/{n.strip('/').replace('/', '_')}" for n in (f.subject or "").split(", ")]
        return f.model_copy(update={"subject": ", ".join(nets)})

    return report.model_copy(update={"findings": tuple(moved(f) for f in report.findings)})


def sheets(runs: dict[str, dict[str, Any]]) -> dict[str, object]:
    wrong, total = list[str](), 0
    for name, run in runs.items():
        report = Report.model_validate(run)
        old, new = _on_sheet(report, "SDRAM"), _on_sheet(report, "FPGA/BANK")
        got = diff_reports(old, new)
        total += got.renamed
        if got.new or got.gone or got.changed or got.renamed != got.same or got.same != len(report.findings):
            wrong.append(f"{name}: {got.counts()}, {got.renamed} matched of {len(report.findings)}")
        keys = [[(f.rule_id, f.subject or "") for f in r.findings if not by_kicad(f.rule_id)] for r in (old, new)]
        verdicts = dict.fromkeys(keys[0], "true")
        result = compare(keys[1], verdicts)
        if not result.ok or set(result.counts) - {"true"}:
            wrong.append(f"{name}: {dict(result.counts)}")
        both = old.model_copy(update={"findings": old.findings + _on_sheet(report, "OTHER").findings})
        if diff_reports(both, new).renamed:
            wrong.append(f"{name}: matched though two sheets had the net")
    return {"findings": total, "boards": len(runs), "wrong": wrong, "pass": not wrong and total > 300}


@shared_runs.once("gate74-as-before")
def as_before() -> dict[str, object]:
    got = gate_phase71.same_as(OLD_COMMIT, ("findings", "margins", "not_checked"))
    rows = got["boards"]
    assert isinstance(rows, dict)
    changed = tuple(sum(r["changed"][k] for r in rows.values()) for k in (0, 1))
    return got | {"changed": changed, "pass": got["pass"] and changed == MOVED}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(p.relative_to(ROOT)) for p in (*map(_path, BOARDS), gate_phase53.PCB) if not p.is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase74", "times": times()}  # first, alone on the machine
    runs = tier2_runs() | shared_runs.tier2([gate_phase47.FIXTURE, gate_phase53.BOARD])
    gate_phase46.CHAIN = (5, *range(8, 74))
    boards = gate_phase57._loaded()
    result |= {
        "release": gate_phase58.release(VERSION),
        "old_report": gate_phase58.old_report(runs["flyby-fixture"], OLD),
        "missing_input": missing_input(),
        "short_ways": short_ways(),
        "sheets_of_nets": sheets(runs),
        "owners": gate_phase73.owners(),
        "limits": gate_phase73.limits(),
        "package": gate_phase73.package(),
        "as_before": as_before(),
        "ti_limits": gate_phase72.limits(),
        "ti_package": gate_phase72.package(),
        "ti_parts": gate_phase72.parts(),
        "st_limits": gate_phase71.limits(),
        "st_package": gate_phase71.package(),
        "stm32mp_parts": gate_phase71.parts(),
        "corners": gate_phase70.corners(),
        "moved": gate_phase70.moved(boards),
        "pads": gate_phase69.pads(boards),
        "read_alike": gate_phase69.read_alike(boards),
        "reading": gate_phase69.reading(),
        "joins": gate_phase68.joins(boards),
        "pairs": gate_phase68.pairs(boards),
        "speed": gate_phase68.speed(),
        "padstacks": gate_phase67.padstacks(boards),
        "back_drills": gate_phase67.back_drills(boards),
        "loose_copper": gate_phase67.loose_copper(boards),
        "copper_place": gate_phase66.copper_place(boards),
        "drawn_pads": gate_phase66.drawn_pads(boards),
        "shorts": gate_phase65.shorts_found(boards, runs),
        "margins": gate_phase64.margins(runs),
        "closer": gate_phase64.closer(runs),
        "track_stubs": gate_phase63.track_stubs(boards),
        "connections": gate_phase62.connections(boards),
        "shown_names": gate_phase62.shown_names(boards, runs),
        "places": gate_phase61.places(boards),
        "large": gate_phase61.large(boards),
        "loading": gate_phase60.loading(boards),
        "layer_names": gate_phase60.layer_names(boards),
        "functions": gate_phase60.functions(boards),
        "altium": gate_phase59.altium(boards),
        "allegro": gate_phase59.allegro(boards),
        "same_packs": gate_phase59.same_packs(boards),
        "drawn": gate_phase58.drawn(boards),
        "named": gate_phase58.named(boards),
        "two_readers": gate_phase58.two_readers(boards),
        "stubs": gate_phase57.stubs(boards),
        "returns": gate_phase57.returns(boards),
        "sheets": gate_phase57.sheets(boards),
        "to_fill": gate_phase57.to_fill(boards),
        "report_first": gate_phase56.report_first(runs),
        "packs": gate_phase55.packs(),
        "parts": gate_phase55.parts(),
        "no_pack": gate_phase55.no_pack(),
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
    (ROOT / "evals" / "phase74_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, part in result.items():
        if isinstance(part, dict):
            print(f"{name}: {part}")
    print(f"gate phase74: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
