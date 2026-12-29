#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 76 gate: on request, a run that could not look does not pass (D-316).

Parts (all must pass):
1. Exit codes. Boards of our own that are whole, lack a stackup, lack a fill, have a group that meets no net, or have a
   skew error, each with every choice of options, by the command line in a process of its own and by the entry point of
   the Action: the code is the one written here, and INCOMPLETE lines are there just when the code is 3 or hides a gap.
2. Without the options. On the nine boards the command line of 0.31.0, taken from git, and this one end with the same
   code and print the same text but for the version.
3. Boards as before: the code of 0.31.0 gives the same tier 1 and 2 findings, margins and "not checked" lines (gate 71's
   same_as).
4. Release 0.32.0 and the report of 0.31.0 (gate 58's release and old_report).
5. The tables, both sides, the question for the rate and init of gate 75, and the parts of gates 47 to 74 it repeats.
6. Triage: each board's run compares OK with its file.
7. The tests of this phase pass, none skipped.
8. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
9. Gates 5 and 8-75 pass, are fresh (D-087) and took under 30 min of wall time together (D-243).
Writes evals/phase76_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh, kicad-cli 10 and the git history.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

import io
import itertools
import json
import re
import subprocess
import sys
import tarfile
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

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
import gate_phase74
import gate_phase75
import shared_runs
from gate_phase29 import BOARDS, _path, tier2_runs
from gate_phase32 import _pytest, times
from gate_phase40 import triage

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tests.fixtures.builder import BoardBuilder  # noqa: E402

VERSION = "0.32.0"
OLD = "0.31.0"
OLD_COMMIT = "ba54add"  # after phase-75/05, version 0.31.0
TESTS = tuple(f"tests/test_{n}.py" for n in ("complete", "ci", "ci_base", "missing_input", "findings_diff"))
SOURCE = "source: {document: ours, revision: '1', section: s}"
# what a board lacks -> what --fail-on-missing, --require t1.skew and --require t2.reference_plane see at tier 2
SEES = {
    "whole": (False, False, False),
    "no stackup": (True, True, False),
    "no fill": (True, False, False),
    "no net": (False, True, False),
    "error": (False, False, False),
}


def _files(folder: Path, lacks: str) -> list[str]:
    b = BoardBuilder(copper=4)
    for i in range(3):
        end = 20 + 5 * (lacks == "error" and i == 0)
        b.pad("U1", f"{i}", f"D{i}", (0, i)).pad("U2", f"{i}", f"D{i}", (end, i)).track(
            f"D{i}", [(0, i), (end, i)], width=0.25
        )
    text = b.zone("GND", "In1.Cu", [(-5, -5), (30, -5), (30, 9), (-5, 9)]).text()
    if lacks == "no stackup":
        start = at = text.index("(stackup")
        depth = 0
        while at == start or depth:
            depth += {"(": 1, ")": -1}.get(text[at], 0)
            at += 1
        text = text[:start] + text[at:]
    if lacks != "no fill":  # the builder writes outlines alone
        ring = "(pts (xy -5 -5) (xy 30 -5) (xy 30 9) (xy -5 9))"
        at = text.index("(polygon")
        text = f'{text[:at]}(filled_polygon (layer "In1.Cu") {ring}) {text[at:]}'
    edge = '(gr_rect (start -6 -6) (end 31 10) (stroke (width 0.1) (type solid)) (fill no) (layer "Edge.Cuts"))'
    text = f"{text.rstrip().removesuffix(')')}{edge})\n"  # else KiCad's own DRC finds an error
    folder.mkdir()
    (folder / "b.kicad_pcb").write_text(text)
    nets = "NOPE*" if lacks == "no net" else "D*"
    layer = f"layers: [{{name: In1.Cu, role: plane, nets: [GND], {SOURCE}}}]"
    group = f"groups: [{{name: G, nets: ['{nets}'], max_skew: 5 ps, reference: [GND], {SOURCE}}}]"
    (folder / "c.yaml").write_text(f"version: 1\n{layer}\n{group}\n")
    return [str(folder / "b.kicad_pcb"), "--constraints", str(folder / "c.yaml"), "--tier", "2"]


def _call(code: Path, module: str, args: list[str]) -> tuple[int, str]:
    start = f"import sys; sys.path.insert(0, {str(code)!r}); from {module}"
    done = subprocess.run([sys.executable, "-P", "-c", start, *args], cwd=ROOT, capture_output=True, text=True)
    return done.returncode, done.stdout


CLI = "skewgate.cli import app; app()"
ACTION = "skewgate.ci import main; sys.exit(main())"


def exit_codes() -> dict[str, object]:
    wrong, jobs = list[str](), list[tuple[str, int, bool, str, list[str]]]()
    with tempfile.TemporaryDirectory() as tmp:
        for lacks, (missing, skew, plane) in SEES.items():
            files = _files(Path(tmp) / lacks.replace(" ", "-"), lacks)
            for ask, one, two in itertools.product((False, True), repeat=3):
                gap = (ask and missing) or (one and skew) or (two and plane)
                want = 1 if lacks == "error" else 3 if gap else 0
                rules = ["t1.skew"] * one + ["t2.reference_plane"] * two
                out = ["--out", f"{tmp}/o{len(jobs)}"]
                cli = [
                    "check",
                    *files,
                    *out,
                    *["--fail-on-missing"] * ask,
                    *(x for r in rules for x in ("--require", r)),
                ]
                jobs.append((lacks, want, gap, CLI, cli))
                action = ["--board", *files, *out, "--fail-on-missing", str(ask).lower(), "--require", " ".join(rules)]
                jobs.append((lacks, want, gap, ACTION, action))
        with ThreadPoolExecutor(4) as pool:
            got = list(pool.map(lambda j: _call(ROOT, j[3], j[4]), jobs))
    for (lacks, want, gap, module, args), (code, text) in zip(jobs, got, strict=True):
        if code != want or ("INCOMPLETE: " in text) != gap:
            wrong.append(f"{lacks}, {module.split()[0]} {args[5:]}: {code}, not {want}")
    return {"runs": len(jobs), "wrong": wrong, "pass": not wrong and len(jobs) == 80}


@shared_runs.once("gate76-without-options")
def without_options() -> dict[str, object]:
    """Tier 1, by the command line of either version."""

    def text_of(text: str) -> str:
        return re.sub(r"skewgate \d+\.\d+\.\d+", "skewgate", text)

    with tempfile.TemporaryDirectory() as tmp:
        cmd = ["git", "archive", OLD_COMMIT, "skewgate", "rules", "pyproject.toml"]
        data = subprocess.run(cmd, cwd=ROOT, capture_output=True, check=True).stdout
        with tarfile.open(fileobj=io.BytesIO(data)) as tar:
            tar.extractall(Path(tmp) / "old", filter="data")
        jobs = [(name, code) for name in gate_phase71.FPGA_BOARDS for code in (Path(tmp) / "old", ROOT)]

        def run(job: tuple[str, Path]) -> tuple[int, str]:
            name, code = job
            own = ROOT / "boards" / name / "constraints.yaml"
            (board,) = (ROOT / "boards" / name).glob("*.kicad_pcb")
            out = f"{tmp}/{name}-{code.name}"
            return _call(code, CLI, ["check", str(board), "--constraints", str(own), "--out", out])

        with ThreadPoolExecutor(4) as pool:
            got = dict(zip(jobs, pool.map(run, jobs), strict=True))
    rows: dict[str, object] = {}
    same = True
    for name in gate_phase71.FPGA_BOARDS:
        (a, before), (b, now) = got[name, Path(tmp) / "old"], got[name, ROOT]
        rows[name] = b
        same &= a == b and b in (0, 1) and text_of(before) == text_of(now)
    return {"codes": rows, "pass": same and len(rows) == 9}


@shared_runs.once("gate76-as-before")
def as_before() -> dict[str, object]:
    got = gate_phase71.same_as(OLD_COMMIT, ("findings", "margins", "not_checked"))
    rows = got["boards"]
    assert isinstance(rows, dict)
    return got | {"pass": got["pass"] and all(r["changed"] == [0, 0] for r in rows.values())}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(p.relative_to(ROOT)) for p in (*map(_path, BOARDS), gate_phase53.PCB) if not p.is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase76", "times": times()}  # first, alone on the machine
    runs = tier2_runs() | shared_runs.tier2([gate_phase47.FIXTURE, gate_phase53.BOARD])
    gate_phase46.CHAIN = (5, *range(8, 76))
    boards = gate_phase57._loaded()
    result |= {
        "release": gate_phase58.release(VERSION),
        "old_report": gate_phase58.old_report(runs["flyby-fixture"], OLD),
        "exit_codes": exit_codes(),
        "without_options": without_options(),
        "tables": gate_phase75.tables(),
        "both_sides": gate_phase75.both_sides(),
        "asked": gate_phase75.asked(),
        "init_asks": gate_phase75.init_asks(),
        "missing_input": gate_phase74.missing_input(),
        "short_ways": gate_phase74.short_ways(),
        "sheets_of_nets": gate_phase74.sheets(runs),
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
    (ROOT / "evals" / "phase76_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, part in result.items():
        if isinstance(part, dict):
            print(f"{name}: {part}")
    print(f"gate phase76: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
