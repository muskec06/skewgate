#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 71 gate: ST's limits are applied as written, and FPGA boards are judged as before.

Parts (all must pass):
1. Limits. A board of our own per STM32MP pack, with a die length, bends and two vias on every net. The gate works the
   lengths out itself and holds them against ST's numbers, written here in mil from the guides: each limit is tried on
   both sides, 0.02 mm inside (no finding) and 0.02 mm outside (just the seeded nets), pairs as the mean of P and N.
2. Package. The same faults without die lengths are warnings, and the groups are named as not decided.
3. Parts: init picks the pack by the part name, none for a memory that ST does not name for the part.
4. FPGA boards as before: the code of 0.26.0, taken from git, gives the same tier 1 and 2 findings on the nine boards of
   the repo (KiCad's own DRC left out).
5. Release 0.27.0 and the report of 0.26.0 (gate 58's release and old_report).
6. Gate 70's corners and moved, and the parts of gates 47 to 69 that gate 70 repeats.
7. Triage: each board's run compares OK with its file.
8. The tests of this phase pass, none skipped.
9. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
10. Gates 5 and 8-70 pass, are fresh (D-087) and took under 30 min of wall time together (D-243).
Writes evals/phase71_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh, kicad-cli 10 and the git history.
"""

# pyright: reportPrivateUsage=false
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, cast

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
import shared_runs
from gate_phase29 import BOARDS, _path, tier2_runs
from gate_phase32 import _pytest, times
from gate_phase40 import triage

from skewgate.board.model import Board
from skewgate.constraints.init import build
from skewgate.pipeline import run_board
from skewgate.report.model import Report

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tests.fixtures.builder import BoardBuilder  # noqa: E402

VERSION = "0.27.0"
OLD = "0.26.0"
OLD_COMMIT = "1b1f0a520c401f42e3794e1fe9a2ed27f64ff950"  # phase-70/02, version 0.26.0
NAMES = ("length_limits", "stm32mp_packs", "constraints_schema", "findings_diff")
TESTS = tuple(f"tests/test_{n}.py" for n in NAMES)

MIL = 0.0254
STEP = 0.02  # mm inside or outside a limit
CLOCK = 100.0  # mm, die and vias included
# ST's numbers in mil: AN5122 Rev 3, 6.1 to 6.3; AN5692 Rev 1, 7.1 and 7.2; AN5724 Rev 4, 7.1 to 7.3. "dqs" and "addr":
# how much shorter than the clock, least and most.
MP1 = {"dq": (-40.0, 40.0), "dqs": (0.0, 590.0), "addr": (0.0, 40.0), "clock_mm": 120.0}
MP2 = {"dq": (-56.0, 56.0), "dqs": (-475.0, 475.0), "addr": (-140.0, 140.0)}
MP21 = MP2 | {"dqs": (-872.0, 872.0)}
CHANNELS = 570.0  # LPDDR4, clock of channel A against channel B
LIMITS: dict[str, dict[str, Any]] = {
    "stm32mp1-ddr3": MP1,
    **{f"stm32mp2-{kind}": MP2 for kind in ("ddr3", "ddr4", "lpddr4")},
    **{f"stm32mp21-{kind}": MP21 for kind in ("ddr3", "ddr4", "lpddr4")},
}
PARTS = {
    "STM32MP157CAA3": ("stm32mp1", ("ddr3",)),
    "STM32MP135DAE7": ("stm32mp1", ("ddr3",)),
    "STM32MP255DAI3": ("stm32mp2", ("ddr3", "ddr4", "lpddr4")),
    "STM32MP235AAK3": ("stm32mp2", ("ddr3", "ddr4", "lpddr4")),
    "STM32MP215FAN3": ("stm32mp21", ("ddr3", "ddr4", "lpddr4")),
}
VIA_MM = 3 * 0.5 + 2 * 0.035 + 0.035  # the builder's stackup, middle of the top copper to middle of the bottom copper
FPGA_BOARDS = (*BOARDS, gate_phase47.FIXTURE, gate_phase53.BOARD)


def _nets(pack: str) -> dict[str, list[str]]:
    """Nets of one byte, addresses and the clock; of LPDDR4 the other channel's clock too."""
    if pack.endswith("lpddr4"):
        return {
            "dq": ["DQ0_A", "DQ7_A", "DMI0_A"],
            "dqs": ["DQS0_A_P", "DQS0_A_N"],
            "addr": ["CA0_A", "CA5_A", "CKE0_A"],
            "clock": ["CK_A_P", "CK_A_N"],
            "clock_b": ["CK_B_P", "CK_B_N"],
        }
    return {
        "dq": ["DQ0", "DQ7", "DM0"],
        "dqs": ["DQS0_P", "DQS0_N"],
        "addr": ["A0", "A9", "WE_N"],
        "clock": ["CK_P", "CK_N"],
    }


def _board(lengths: dict[str, float], die: bool) -> Board:
    """Every net `lengths` long: die, F.Cu with a bend, via, B.Cu, via, F.Cu to the memory."""
    b = BoardBuilder()
    for i, (net, length) in enumerate(lengths.items()):
        y, inside = 3.0 * i, 3.0 + 0.7 * i if die else 0.0
        x = length - inside - 2 * VIA_MM - 1.0
        b.pad("U1", str(i), net, (0, y), die_length=inside or None).pad("U2", str(i), net, (x, y + 1))
        b.track(net, [(0, y), (10, y), (10, y + 1), (20, y + 1)]).via(net, (20, y + 1))
        b.track(net, [(20, y + 1), (x - 5, y + 1)], layer="B.Cu").via(net, (x - 5, y + 1))
        b.track(net, [(x - 5, y + 1), (x, y + 1)])
    return b.build()


def _found(pack: str, board: Board, folder: Path) -> Report:
    path = folder / "own.yaml"
    path.write_text(f"version: 1\nincludes: [{pack}]\nendpoints: {{'*': [U1, U2]}}\n")
    return run_board(board, "b", 1, path)


def _cases(pack: str) -> dict[str, tuple[dict[str, float], set[str]]]:
    """Case -> lengths of all nets, and the nets that must be found."""
    limits, nets = LIMITS[pack], _nets(pack)
    lag = {k: (limits[k][0] + limits[k][1]) / 2 * MIL for k in ("dqs", "addr")}  # the middle of each window
    base = {n: CLOCK for part in ("clock", "clock_b") for n in nets.get(part, [])}
    base |= {n: CLOCK - lag["addr"] for n in nets["addr"]}
    base |= {n: CLOCK - lag["dqs"] for part in ("dq", "dqs") for n in nets[part]}
    p, n = nets["dqs"]
    base |= {p: base[p] + 0.6, n: base[n] - 0.6}  # the mean stays (ST: (N + P) / 2)
    out: dict[str, tuple[dict[str, float], set[str]]] = {"base": (base, set())}
    for side, sign in ((0, -1), (1, 1)):
        for where, by in (("inside", -STEP), ("outside", STEP)):
            name = f"{'high' if side else 'low'} {where}"
            seed = where == "outside"
            dq, addr = nets["dq"][1], nets["addr"][1]
            out[f"dq {name}"] = (base | {dq: base[dq] + limits["dq"][side] * MIL + sign * by}, {dq} if seed else set())
            at = CLOCK - limits["addr"][side] * MIL - sign * by
            out[f"addr {name}"] = (base | {addr: at}, {addr} if seed else set())
            shift = CLOCK - limits["dqs"][side] * MIL - sign * by - (CLOCK - lag["dqs"])
            byte = {x: base[x] + shift for x in (*nets["dq"], *nets["dqs"])}
            out[f"dqs {name}"] = (base | byte, set(nets["dqs"]) if seed else set())
            if "clock_b" in nets:
                b = {
                    x: CLOCK + (0.6 if x.endswith("P") else -0.6) + sign * (CHANNELS * MIL + by)
                    for x in nets["clock_b"]
                }
                out[f"channels {name}"] = (base | b, set(nets["clock_b"]) if seed else set())
    if "clock_mm" in limits:
        for where, by in (("inside", -STEP), ("outside", STEP)):
            more = limits["clock_mm"] - CLOCK + by
            longer = {x: v + more for x, v in base.items()}
            p, n = nets["clock"]
            longer |= {p: longer[p] - 0.4, n: longer[n] + 0.4}
            out[f"clock {where}"] = (longer, {p, n} if where == "outside" else set())
    return out


def limits() -> dict[str, object]:
    wrong = list[str]()
    tried = seeded = 0
    with tempfile.TemporaryDirectory() as tmp:
        for pack in LIMITS:
            for name, (lengths, want) in _cases(pack).items():
                report = _found(pack, _board(lengths, True), Path(tmp))
                found = {f.subject for f in report.findings if f.unit == "mm"}
                errors = all(f.severity.value == "error" for f in report.findings if f.unit == "mm")
                tried, seeded = tried + 1, seeded + bool(want)
                # two clocks in one group: the window holds one pair, and either may be the one named
                other = set(_nets(pack)["clock"]) if name.startswith("channels") and want else want
                undecided = any("not decided" in x or "not judged" in x for x in report.not_checked)
                if found not in (want, other) or not errors or undecided:
                    wrong.append(f"{pack} {name}: found {sorted(found)}, seeded {sorted(want)}")
    return {"packs": len(LIMITS), "boards": tried, "with_a_fault": seeded, "wrong": wrong, "pass": not wrong}


def package() -> dict[str, object]:
    wrong = list[str]()
    with tempfile.TemporaryDirectory() as tmp:
        for pack in LIMITS:
            lengths, want = _cases(pack)["dq high outside"]
            report = _found(pack, _board(lengths, False), Path(tmp))
            found = {(f.subject, f.severity.value) for f in report.findings if f.unit == "mm"}
            if found != {(n, "warning") for n in want} or not any("not decided" in x for x in report.not_checked):
                wrong.append(f"{pack}: {sorted(found)}")
    return {"packs": len(LIMITS), "wrong": wrong, "pass": not wrong}


def _packs_of(part: str, kind: str) -> list[str]:
    b = BoardBuilder()
    names = gate_phase55.LPDDR4 if kind == "lpddr4" else [*gate_phase55.DDR3]
    names += ["BG0", "BG1", "ACT_N", "DBI0_N", "DBI1_N"] if kind == "ddr4" else []
    for i, n in enumerate(names):
        b.pad("U1", str(i), f"M_{n}", (0, i)).pad("U2", str(i), f"M_{n}", (20, i))
    return build(b.value("U1", part).build(), "b.kicad_pcb").packs


def parts() -> dict[str, object]:
    got = {f"{part} {kind}": _packs_of(part, kind) for part in PARTS for kind in ("ddr3", "ddr4", "lpddr4")}
    want = {
        f"{part} {kind}": [f"{family}-{kind}" if kind in kinds else kind]
        for part, (family, kinds) in PARTS.items()
        for kind in ("ddr3", "ddr4", "lpddr4")
    }
    return {"packs": got, "wrong": sorted(k for k in want if got[k] != want[k]), "pass": got == want}


FINDINGS = """
import json, sys
from pathlib import Path
import skewgate.pipeline as pl
from skewgate.board import load_board
pl.load_builtin_checks()
specs = [s for s in pl.select(2, None) if not s.rule_id.startswith("kicad")]
path = Path(sys.argv[1])
report = pl.run_board(load_board(path), path.name, 2, path.parent / "constraints.yaml", specs)
print(json.dumps([Path(pl.__file__).parent.parent.as_posix(), json.loads(report.model_dump_json())]))
"""


def _run_of(code: Path, name: str) -> dict[str, Any]:
    (board,) = (ROOT / "boards" / name).glob("*.kicad_pcb")
    env = {**os.environ, "PYTHONPATH": str(code)}
    cmd = [sys.executable, "-P", "-c", FINDINGS, str(board)]
    done = subprocess.run(cmd, cwd=code, env=env, capture_output=True, text=True, check=True, timeout=600)
    where, report = json.loads(done.stdout.splitlines()[-1])
    assert Path(where).resolve() == code.resolve(), where
    return report


NOT_JUDGED = re.compile(r"; not judged: [^;]*")


def _without_310(report: dict[str, Any]) -> dict[str, Any]:
    """The report as it was before D-310 (phase-74/04a): impedance without a verdict is a warning again, and a net on a
    plane layer counts without its length, as tracks inside a via no longer add to it."""
    found = list[dict[str, Any]]()
    for f in report["findings"]:
        if f["rule_id"] == "t2.impedance" and NOT_JUDGED.search(f["message"]):
            f = f | {"severity": "warning", "message": NOT_JUDGED.sub("", f["message"])}
        if f["rule_id"] == "t2.layer_role":
            f = {k: f[k] for k in ("rule_id", "severity", "subject", "layer")}
        found.append(f)
    return report | {"findings": sorted(found, key=lambda f: json.dumps(f, sort_keys=True))}


def _changed(old: dict[str, Any], new: dict[str, Any]) -> list[int]:
    """How many findings D-310 changes: impedance, tracks on a plane layer."""
    before = [json.dumps(f, sort_keys=True) for f in old["findings"]]
    more = [f for f in new["findings"] if json.dumps(f, sort_keys=True) not in before]
    return [sum(f["rule_id"] == rule for f in more) for rule in ("t2.impedance", "t2.layer_role")]


def _reports(code: Path) -> dict[str, object]:
    with ThreadPoolExecutor(3) as pool:
        runs = dict(zip(FPGA_BOARDS, pool.map(lambda name: _run_of(code, name), FPGA_BOARDS), strict=True))
    return {"reports": runs, "pass": True}


def _needs(**more: object) -> dict[str, Any]:
    """What the reports of a fixed commit depend on besides it: the boards, the tools and how the gate runs them."""
    lock = hashlib.sha256((ROOT / "uv.lock").read_bytes()).hexdigest()
    return {**shared_runs.state(), "lock": lock, "run": FINDINGS, **more}


def _of_commit(commit: str) -> dict[str, Any]:
    """The reports by the code of `commit`: made once, as that code never changes."""

    @shared_runs.once(f"reports-{commit}", key=lambda: _needs(code=commit))
    def made() -> dict[str, object]:
        with tempfile.TemporaryDirectory() as tmp:
            cmd = ["git", "archive", commit, "skewgate", "rules", "pyproject.toml"]
            data = subprocess.run(cmd, cwd=ROOT, capture_output=True, check=True).stdout
            with tarfile.open(fileobj=io.BytesIO(data)) as tar:
                tar.extractall(tmp, filter="data")
            return _reports(Path(tmp))

    return cast(dict[str, Any], made()["reports"])


@shared_runs.once("reports-now", key=_needs)
def _now() -> dict[str, object]:
    return _reports(ROOT)


def same_as(commit: str, fields: tuple[str, ...] = ("findings",)) -> dict[str, object]:
    """The nine boards of the repo by the code of `commit` and by this one: `fields` of the reports must be equal
    but for D-310."""
    old, new = _of_commit(commit), cast(dict[str, Any], _now()["reports"])
    rows = {
        name: {
            "findings": len(new[name]["findings"]),
            "same": all(_without_310(old[name])[f] == _without_310(new[name])[f] for f in fields),
            "changed": _changed(old[name], new[name]),
        }
        for name in FPGA_BOARDS
    }
    return {
        "boards": rows,
        "pass": all(r["same"] for r in rows.values()) and sum(r["findings"] for r in rows.values()) > 100,
    }


@shared_runs.once("gate71-as-before")
def as_before() -> dict[str, object]:
    return same_as(OLD_COMMIT)


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(p.relative_to(ROOT)) for p in (*map(_path, BOARDS), gate_phase53.PCB) if not p.is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase71", "times": times()}  # first, alone on the machine
    runs = tier2_runs() | shared_runs.tier2([gate_phase47.FIXTURE, gate_phase53.BOARD])
    gate_phase46.CHAIN = (5, *range(8, 71))
    boards = gate_phase57._loaded()
    result |= {
        "release": gate_phase58.release(VERSION),
        "old_report": gate_phase58.old_report(runs["flyby-fixture"], OLD),
        "limits": limits(),
        "package": package(),
        "stm32mp_parts": parts(),
        "as_before": as_before(),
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
    (ROOT / "evals" / "phase71_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name, part in result.items():
        if isinstance(part, dict):
            print(f"{name}: {part}")
    print(f"gate phase71: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
