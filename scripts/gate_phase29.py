#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 29 gate: the outer-layer delay model holds on the committed boards.

Parts (all must pass):
1. T1 wall time (D-094): `skewgate check --tier 1` as a fresh process under 10 s on the reference
   board (artix-dc-scm) as it is, on a copy of it with a mask eps_r of 3.5 entered (so that the solver
   runs), and on zynq7035-som. Measured first, one at a time.
2. Solver (phase-29/01, D-150): eps_eff of thin copper without mask against Hammerstad/Jensen 1980
   (single, 0.3 %) and Kirschning/Jansen 1984 (pair modes, 0.6 %); the five tuning-profile speeds of
   zynq7035-som within 0.2 % at a 0.0254 mm mask (phase-29/03).
3. Speed source (phase-29/02, D-151): on every committed board the t1.skew note names the source of
   each outer layer in use: the 2D solve exactly where the stackup gives mask thickness and eps_r,
   the closed form with the missing value elsewhere; at least one board is solved.
4. Verdicts (phase-29/03, D-152): every own T2 finding on the six boards has a true or undecided
   verdict.
5. Gates 5 and 8-28 pass and are fresh (scripts/run_gates.py, D-087).
Writes evals/phase29_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh.
"""

from __future__ import annotations

import json
import re
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
from typing import Any

import shared_runs
import yaml
from gate_phase13 import gates
from gate_phase21 import _sk  # pyright: ignore[reportPrivateUsage]

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skewgate.board import load_board  # noqa: E402
from skewgate.board.delay import StackupDelays  # noqa: E402
from skewgate.sim.microstrip import OuterSection, eps_eff, solve_speed  # noqa: E402
from tests.test_microstrip import ZYNQ, _even, _odd, _single  # noqa: E402  # pyright: ignore[reportPrivateUsage]

OUT = ROOT / "out" / "gate29"
BOARDS = {
    "artix-dc-scm": "artix-dc-scm.kicad_pcb",
    "butterstick": "ButterStick.kicad_pcb",
    "data-center-dram-tester": "data-center-rdimm-ddr4-tester.kicad_pcb",
    "zynq7035-som": "XC7Z035.kicad_pcb",
    "zynq7020-som": "Zynq_SoM.kicad_pcb",  # from phase 35
    "flyby-fixture": "flyby-fixture.kicad_pcb",
    "hdi-fixture": "hdi-fixture.kicad_pcb",
}
REFERENCE = "artix-dc-scm"
BUDGET_S = 10.0
MASK = re.compile(r'(\(type "(?:Top|Bottom) Solder Mask"\)\s*\(thickness [\d.]+\))')
# width, gap, ps/mm of the F.Cu entries in the board's tuning profiles (docs/triage/zynq7035-som.md)
PROFILES = [(0.1493, None, 6.188), (0.1, None, 6.129), (0.1273, 0.15, 5.971), (0.09, 0.3, 6.012), (0.09, 0.18, 5.948)]


def _path(name: str) -> Path:
    return ROOT / "boards" / name / BOARDS[name]


def _run(
    name: str, tier: int, out: Path, board: Path | None = None, constraints: Path | None = None
) -> tuple[float, dict[str, Any]]:
    """(wall seconds, findings.json) of one fresh `skewgate check`."""
    path = out / "findings.json"
    path.unlink(missing_ok=True)  # never judge an earlier run
    constraints = constraints or _path(name).parent / "constraints.yaml"
    start = time.perf_counter()
    _sk(["check", str(board or _path(name)), "--tier", str(tier), "--constraints", str(constraints), "--out", str(out)])
    wall = time.perf_counter() - start
    return wall, json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def within(name: str, out: Path, board: Path | None = None, constraints: Path | None = None) -> tuple[Any, ...]:
    """(seconds, all seconds, findings.json) of a tier-1 run; over the budget it is run again, at most twice (46/03)."""
    walls: list[float] = []
    data: dict[str, Any] = {}
    while not walls or (walls[-1] >= BUDGET_S and len(walls) < 3):
        wall, data = _run(name, 1, out, board, constraints)
        walls.append(round(wall, 1))
    return walls[-1], walls, data


def tier2_runs() -> dict[str, dict[str, Any]]:
    """findings.json of a tier-2 run of every board, shared by the gates on the same code (D-174)."""
    return shared_runs.tier2(BOARDS)


def _source(data: dict[str, Any]) -> str:
    note = next((c.get("note") or "" for c in data.get("checks", []) if c["rule_id"] == "t1.skew"), "")
    return note.partition("outer-layer speed: ")[2].partition("; not measured")[0].partition("; clock lag")[0]


@shared_runs.once("gate29-t1")
def t1_wall() -> dict[str, object]:
    masked = OUT / "masked" / BOARDS[REFERENCE]
    masked.parent.mkdir(parents=True, exist_ok=True)
    text, entered = MASK.subn(r"\1 (epsilon_r 3.5)", _path(REFERENCE).read_text(encoding="utf-8"))
    masked.write_text(text, encoding="utf-8")
    walls: dict[str, float] = {}
    every: dict[str, list[float]] = {}
    solved: dict[str, bool] = {}
    for key, name, board in (
        ("reference", REFERENCE, None),
        ("reference_with_mask_eps_r", REFERENCE, masked),
        ("zynq7035-som", "zynq7035-som", None),
    ):
        walls[key], every[key], data = within(name, OUT / f"t1-{key}", board)
        solved[key] = "2D solve" in _source(data)
    ok = all(w < BUDGET_S for w in walls.values()) and entered == 2
    want = {"reference": False, "reference_with_mask_eps_r": True, "zynq7035-som": True}
    return {"wall_s": walls, "walls_s": every, "solved": solved, "budget_s": BUDGET_S, "pass": ok and solved == want}


def solver() -> dict[str, object]:
    single = pair = profile = 0.0
    for er in (3.0, 4.5):
        for u in (0.5, 1.0, 2.0):
            s = OuterSection(0.1 * u, 0.1, er, 0.0)
            single = max(single, abs(eps_eff(s) / _single(u, er) - 1))
            for g in (0.5, 1.0, 2.0):
                p = replace(s, gap=0.1 * g)
                pair = max(pair, abs(eps_eff(p, odd=True) / _odd(u, g, er) - 1), abs(eps_eff(p) / _even(u, g, er) - 1))
    for width, gap, speed in PROFILES:
        got = solve_speed(replace(ZYNQ, width=width, gap=gap, mask=0.0254))
        value = got.single if gap is None else got.odd
        assert value is not None
        profile = max(profile, abs(value / speed - 1))
    return {
        "single_eps_error": round(single, 4),
        "pair_eps_error": round(pair, 4),
        "profile_speed_error": round(profile, 4),
        "pass": single <= 0.003 and pair <= 0.006 and profile <= 0.002,
    }


def _masks(name: str) -> dict[str, bool]:
    """Outer layer -> its mask has both values, so that the 2D solve is used."""
    delays = StackupDelays(load_board(_path(name)))
    masks = {layer: delays.solder_mask(layer) for layer in ("F.Cu", "B.Cu")}
    return {k: m is not None and bool(m.thickness) and bool(m.epsilon_r) for k, m in masks.items()}


def sources(runs: dict[str, dict[str, Any]]) -> dict[str, object]:
    rows: dict[str, object] = {}
    ok, solved = True, 0
    with ProcessPoolExecutor(4) as pool:
        masks = dict(zip(runs, pool.map(_masks, runs), strict=True))
    for name, data in runs.items():
        text = _source(data)
        entries = [e for e in text.split("; ") if e]
        good = bool(entries)
        for entry in entries:
            layers = re.findall(r"\b[FB]\.Cu\b", entry)
            for layer in layers:
                full = masks[name][layer]
                good = good and full == ("2D solve" in entry) and full != ("Hammerstad" in entry)
            good = good and bool(layers)
            solved += "2D solve" in entry
        rows[name] = text
        ok = ok and good
    return {"boards": rows, "solved_boards": solved, "pass": ok and solved > 0}


def verdicts(runs: dict[str, dict[str, Any]]) -> dict[str, object]:
    rows: dict[str, object] = {}
    open_rows: list[str] = []
    for name, data in runs.items():
        triage = yaml.safe_load((ROOT / "docs" / "triage" / f"{name}.yaml").read_text(encoding="utf-8"))["findings"]
        known = {(r["rule"], r["subject"]): str(r["verdict"]) for r in triage}
        own = [f for f in data.get("findings", []) if not str(f["rule_id"]).startswith("kicad.")]
        got = [known.get((f["rule_id"], f["subject"]), "untriaged") for f in own]
        open_rows += [
            f"{name}: {f['rule_id']} {f['subject']} {v}"
            for f, v in zip(own, got, strict=True)
            if v not in ("true", "undecided")
        ]
        rows[name] = {"findings": len(own), "true": got.count("true"), "undecided": got.count("undecided")}
    ran = all(data.get("checks") for data in runs.values())
    return {"boards": rows, "open_rows": sorted(set(open_rows)), "pass": ran and not open_rows}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    missing = [str(_path(n).relative_to(ROOT)) for n in BOARDS if not _path(n).is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase29", "t1_wall": t1_wall(), "solver": solver()}  # timing first, alone
    runs = tier2_runs()
    result |= {"sources": sources(runs), "verdicts": verdicts(runs), "gates": gates((5, *range(8, 29)))}
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase29_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for key in ("t1_wall", "solver", "sources", "verdicts", "gates"):
        print(f"{key}: {result[key]}")
    print(f"gate phase29: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
