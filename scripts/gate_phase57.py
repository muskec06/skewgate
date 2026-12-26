#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 57 gate: measured without a limit, and version 0.14.0.

Parts (all must pass):
1. Release (phase-57/03b): pyproject and `skewgate --version` agree, are 0.14.0 or later, CHANGELOG.md has the 0.14.0
   entry, and the wheel installs, runs and loads every pack.
2. Old report: tests/data/findings-0.13.0.json, written by the code of 0.13.0 on flyby-fixture, is read and compared
   with today's run: nothing new, gone or changed.
3. Via stubs: on every board here the longest stub of each group net equals the count of a reader in this script that
   uses nothing of skewgate's (0.0015 mm); without `max_stub` the check is not run and its note starts with the longest
   (D-251). The counts are not empty: nets with a stub on at least 5 boards.
4. Return vias: the note without a limit names the nets and distances that the check finds with a trial limit of 1 um.
5. Sheets: a board with a dielectric of two sheets gives the thickness of both; no stackup is no result (D-253).
6. init: on every board what to fill in comes before init's choices, and no note is lost (D-252).
7. Gate 56's report_first, gate 55's packs, parts and no_pack, gate 53's pack and lpddr4 (polarfire-som), gate 49's
   names, gate 51's memories, gate 50's series, gate 47's init.
8. Triage: each board's run compares OK with its file.
9. The tests of this phase pass, none skipped.
10. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
11. Gates 5 and 8-56 pass, are fresh (D-087) and took under 30 min of wall time together (D-243).
Writes evals/phase57_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import fnmatch
import json
import math
import re
import sys
import tempfile
from collections import Counter
from collections.abc import Iterator, Mapping
from itertools import pairwise
from pathlib import Path
from typing import Any

import gate_phase34
import gate_phase46
import gate_phase47
import gate_phase49
import gate_phase50
import gate_phase51
import gate_phase53
import gate_phase55
import gate_phase56
import shared_runs
from gate_phase29 import BOARDS, _path, tier2_runs  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]
from gate_phase40 import triage

from skewgate.board import load_board
from skewgate.board.delay import StackupDelays
from skewgate.board.graph import net_items
from skewgate.board.model import Board
from skewgate.checks.registry import REGISTRY, run_checks
from skewgate.checks.t2.return_via import return_via
from skewgate.checks.t2.via_stub import via_stubs
from skewgate.constraints import Constraints, load_constraints
from skewgate.constraints.init import build
from skewgate.constraints.packs import resolve
from skewgate.constraints.schema import Group
from skewgate.report.diff import diff_reports
from skewgate.report.model import Report

ROOT = Path(__file__).resolve().parent.parent

VERSION = "0.14.0"
OLD = "0.13.0"
NAMES = ("via_stub", "return_via", "board_load", "constraints_init", "findings_diff")
TESTS = tuple(f"tests/test_{n}.py" for n in NAMES)
TOKEN = re.compile(r'"((?:[^"\\]|\\.)*)"|([()])|([^\s()"]+)')
SAME_MM = 0.0015
TRIAL = {"document": "skewgate gate phase57", "revision": "1", "section": "trial value, not a board limit"}


def release() -> dict[str, object]:
    row = gate_phase34.release()
    later = tuple(int(x) for x in str(row["pyproject"]).split(".")) >= tuple(int(x) for x in VERSION.split("."))
    entry = f"## {VERSION}" in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    return row | {"entry_0_14_0": entry, "pass": bool(row["pass"]) and later and entry}


def old_report(run: dict[str, Any]) -> dict[str, object]:
    text = (ROOT / "tests" / "data" / f"findings-{OLD}.json").read_text(encoding="utf-8")
    old = Report.model_validate_json(text)
    got = diff_reports(old, Report.model_validate(run)).counts()
    ok = got["new"] == got["gone"] == got["changed"] == 0 and got["same"] > 0 and old.tool_version == OLD
    return {**got, "written_by": old.tool_version, "pass": ok}


def _tree(text: str) -> list[Any]:
    """The s-expression of a board file: a reader of its own, so that it can disagree with skewgate's."""
    stack: list[list[Any]] = [[]]
    for quoted, bracket, atom in TOKEN.findall(text):
        if bracket == "(":
            stack.append([])
        elif bracket:
            done = stack.pop()
            stack[-1].append(done)
        else:
            stack[-1].append(atom or re.sub(r"\\(.)", r"\1", quoted))
    return stack[0][0]


def _all(node: list[Any], key: str) -> list[list[Any]]:
    return [c for c in node if isinstance(c, list) and c and c[0] == key]


def _xy(node: list[Any], key: str) -> tuple[float, float]:
    got = _all(node, key)[0]
    return float(got[1]), float(got[2])


def _off(p: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    length2 = dx * dx + dy * dy
    t = 0.0 if length2 == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / length2))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def _heights(root: list[Any]) -> dict[str, float]:
    """Copper layer -> depth of its middle, every sheet of a dielectric counted."""
    depth, out = 0.0, dict[str, float]()
    for layer in _all(_all(_all(root, "setup")[0], "stackup")[0], "layer"):
        thick = sum(float(x[1]) for x in _all(layer, "thickness"))
        copper = layer[1].endswith(".Cu")
        if copper:
            out[layer[1]] = depth + thick / 2
        if copper or "ielectric" in layer[1]:
            depth += thick
    return out


def own_stubs(path: Path, wanted: set[str]) -> dict[str, float]:
    """Net -> its longest via stub in mm, from the text of the file. Pads count as their bounding rectangle."""
    root = _tree(path.read_text(encoding="utf-8"))
    codes = {c[1]: c[2] for c in _all(root, "net") if len(c) > 2}

    def net(node: list[Any]) -> str | None:
        got = _all(node, "net")
        return None if not got else got[0][2] if len(got[0]) > 2 else codes.get(got[0][1], got[0][1])

    depth = _heights(root)
    order = list(depth)
    copper: dict[str, list[tuple[set[str], Any]]] = {}
    for kind in ("segment", "arc"):
        for s in _all(root, kind):
            if (n := net(s)) in wanted and n:
                points = [_xy(s, k) for k in ("start", "mid", "end") if _all(s, k)]
                half = float(_all(s, "width")[0][1]) / 2
                copper.setdefault(n, []).append(({_all(s, "layer")[0][1]}, (points, half)))
    pads: dict[str, list[tuple[set[str], tuple[float, float], float, float, float]]] = {}
    for foot in _all(root, "footprint"):
        at = [float(x) for x in _all(foot, "at")[0][1:]]
        turn = math.radians(at[2] if len(at) > 2 else 0.0)
        for p in _all(foot, "pad"):
            if (n := net(p)) not in wanted or not n:
                continue
            q = [float(x) for x in _all(p, "at")[0][1:]]
            x = at[0] + q[0] * math.cos(turn) + q[1] * math.sin(turn)
            y = at[1] - q[0] * math.sin(turn) + q[1] * math.cos(turn)
            names = _all(p, "layers")[0][1:]
            on = set(order) if "*.Cu" in names or p[2] == "thru_hole" else {la for la in names if la in depth}
            w, h = (float(v) / 2 for v in _all(p, "size")[0][1:3])
            pads.setdefault(n, []).append((on, (x, y), math.radians(q[2] if len(q) > 2 else 0.0), w, h))
    out: dict[str, float] = {}
    for via in _all(root, "via"):
        if (n := net(via)) not in wanted or not n:
            continue
        c, r = _xy(via, "at"), float(_all(via, "size")[0][1]) / 2
        first, last = sorted(order.index(x) for x in _all(via, "layers")[0][1:3])
        used = set[str]()
        for on, (points, half) in copper.get(n, []):
            if min(_off(c, a, b) for a, b in pairwise(points)) <= r + half:
                used |= on
        for on, (x, y), angle, w, h in pads.get(n, []):
            dx, dy = c[0] - x, c[1] - y
            along = abs(dx * math.cos(angle) - dy * math.sin(angle)) - w
            across = abs(dx * math.sin(angle) + dy * math.cos(angle)) - h
            if math.hypot(max(0.0, along), max(0.0, across)) <= r:
                used |= on
        rows = sorted(i for i in (order.index(x) for x in used) if first <= i <= last)
        if rows:
            ends = (depth[order[rows[0]]] - depth[order[first]], depth[order[last]] - depth[order[rows[-1]]])
            out[n] = max(out.get(n, 0.0), *ends)
    return out


def _changed(constraints: Constraints, **fields: object) -> Constraints:
    """The constraints with these fields of every group that has a reference set, or taken away (None)."""
    groups: list[Group] = []
    for g in constraints.spec.groups:
        data = {k: v for k, v in g.model_dump(exclude_none=True).items() if k not in fields}
        given = {k: v for k, v in fields.items() if v is not None}
        groups.append(Group.model_validate(data | given | ({"source": TRIAL} if given else {})) if g.reference else g)
    return constraints.model_copy(update={"spec": constraints.spec.model_copy(update={"groups": tuple(groups)})})


class Loaded(Mapping[str, tuple[Path, Board, Constraints]]):
    """The boards with constraints by name, each read when a part first asks for it: a gate that takes all its
    parts from earlier ones reads none."""

    def __init__(self) -> None:
        folders = [d for d in sorted((ROOT / "boards").iterdir()) if (d / "constraints.yaml").is_file()]
        self._files = {d.name: files[0] for d in folders if (files := sorted(d.glob("*.kicad_pcb")))}
        self._read: dict[str, tuple[Path, Board, Constraints]] = {}

    def __getitem__(self, name: str) -> tuple[Path, Board, Constraints]:
        if name not in self._read:
            path = self._files[name]
            board = load_board(path)
            self._read[name] = path, board, resolve(load_constraints(path.parent / "constraints.yaml"), board)[0]
        return self._read[name]

    def __iter__(self) -> Iterator[str]:
        return iter(self._files)

    def __len__(self) -> int:
        return len(self._files)


def _loaded() -> Loaded:
    return Loaded()


def _note(board: Board, constraints: Constraints, rule: str) -> tuple[str, str]:
    _, (run,) = run_checks(board, constraints, [REGISTRY[rule]])
    return run.status, run.note or ""


@shared_runs.once("gate57-stubs")
def stubs(boards: Loaded) -> dict[str, object]:
    rows: dict[str, object] = {}
    ok, with_stub = True, 0
    for name, (path, board, constraints) in boards.items():
        patterns = [p for g in constraints.spec.groups for p in g.nets]
        nets = [n.name for n in board.nets if any(fnmatch.fnmatchcase(n.name, p) for p in patterns)]
        items, delays = net_items(board), StackupDelays(board)
        ours = {n: max((s[3] for s in via_stubs(board, n, items, delays)), default=0.0) for n in nets}
        count = own_stubs(path, set(nets))
        differ = [n for n in nets if abs(ours[n] - count.get(n, 0.0)) > SAME_MM]
        longest = max(count.values(), default=0.0)
        with_stub += longest > SAME_MM
        said = ""
        if longest > SAME_MM and all(g.max_stub is None for g in constraints.spec.groups):
            status, note = _note(board, constraints, "t2.via_stub")
            said = note.split("longest per net: ")[-1].split(" (")[0]
            ok = ok and status == "skipped" and said == f"{longest:.2f} mm"
        ok = ok and not differ
        rows[name] = {"nets": len(nets), "differ": differ[:5], "longest_mm": round(longest, 3), "note": said}
    return {"boards": rows, "with_stub": with_stub, "pass": ok and with_stub >= 5}


def _says(text: str, distance: float) -> bool:
    if not math.isfinite(distance):
        return text == "none found"
    return text.endswith(" mm") and abs(float(text[:-3]) - distance) <= 0.0055 + 1e-9  # two decimals of three


@shared_runs.once("gate57-returns")
def returns(boards: Loaded) -> dict[str, object]:
    rows: dict[str, object] = {}
    ok, named = True, 0
    for name, (_, board, constraints) in boards.items():
        status, note = _note(board, _changed(constraints, max_return_via=None), "t2.return_via")
        got = return_via(board, _changed(constraints, max_return_via="0.001 mm")).findings if note else []
        far: dict[str, float] = {}
        for f in got:
            far[f.subject] = max(far.get(f.subject, 0.0), math.inf if f.measured is None else f.measured)
        want = sorted(far.items(), key=lambda kv: (-kv[1], kv[0]))[:5]
        said = dict(re.findall(r"(?:^|, )(.+?) (none found|[\d.]+ mm) at ", note.split("farthest per net: ")[-1]))
        lost = [n for n, d in want if not _says(said.get(n, ""), d)]
        named += len(want)
        ok = ok and status == "skipped" and not lost
        rows[name] = {"named": len(want), "lost": lost}
    return {"boards": rows, "named": named, "pass": ok and named >= 20}


@shared_runs.once("gate57-sheets")
def sheets(boards: Loaded) -> dict[str, object]:
    path, board, _ = boards["flyby-fixture"]
    text = path.read_text(encoding="utf-8")
    second = text.index('(layer "dielectric 2"')
    end, level = second, 0
    while True:  # to the bracket that closes the layer
        level += {"(": 1, ")": -1}.get(text[end], 0)
        if level == 0:
            break
        end += 1
    with tempfile.TemporaryDirectory() as tmp:
        more = Path(tmp) / "sheets.kicad_pcb"
        more.write_text(f"{text[:end]} addsublayer (thickness 0.1) (epsilon_r 3.9) {text[end:]}", encoding="utf-8")
        thicker = load_board(more)
        own = _heights(_tree(more.read_text(encoding="utf-8")))
    a, b = board.copper_layers[0], board.copper_layers[-1]
    grown = (StackupDelays(thicker).via_length(a, b) or 0.0) - (StackupDelays(board).via_length(a, b) or 0.0)
    same = abs((StackupDelays(thicker).via_length(a, b) or 0.0) - (own[b] - own[a])) < 1e-6
    _, bare, constraints = boards["butterstick"]
    limit = _changed(constraints, max_stub="1 mm")
    status, _ = _note(bare.model_copy(update={"stackup": None}), limit, "t2.via_stub")
    ok = abs(grown - 0.1) < 1e-6 and same and status == "skipped"
    return {"grown_mm": round(grown, 6), "as_own_reader": same, "no_stackup": status, "pass": ok}


@shared_runs.once("gate57-to_fill")
def to_fill(boards: Loaded) -> dict[str, object]:
    rows: dict[str, object] = {}
    ok = True
    for name, (path, board, _) in boards.items():
        result = build(board, path.name)
        kinds = [line.split(": ", 1)[0] for line in result.lines()]
        ok = ok and kinds == sorted(kinds, reverse=True) and len(kinds) == len(result.notes) and "fill" in kinds
        rows[name] = dict(Counter(kinds))
    return {"boards": rows, "pass": ok and len(rows) >= 9}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(p.relative_to(ROOT)) for p in (*map(_path, BOARDS), gate_phase53.PCB) if not p.is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase57", "times": times()}  # first, alone on the machine
    runs = tier2_runs() | shared_runs.tier2([gate_phase47.FIXTURE, gate_phase53.BOARD])
    gate_phase46.CHAIN = (5, *range(8, 57))
    boards = _loaded()
    result |= {
        "release": release(),
        "old_report": old_report(runs["flyby-fixture"]),
        "stubs": stubs(boards),
        "returns": returns(boards),
        "sheets": sheets(boards),
        "to_fill": to_fill(boards),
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
    (ROOT / "evals" / "phase57_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, part in result.items():
        if isinstance(part, dict):
            print(f"{name}: {part}")
    print(f"gate phase57: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
