#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 49 gate: what the blind runs fixed stays fixed.

Parts (all must pass):
1. Names (phase-49/03b): on the boards here with DDR3 x16 memories every net of the bus gets a name that says nothing;
   init must find the same groups as with the real names, from the memory's balls alone (but for TIED).
2. Init: gate 47's part, on the boards as they are.
3. Triage: each board's run compares OK with its file.
4. The tests of this phase pass, none skipped.
5. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
6. Gates 5 and 8-48 pass, are fresh (D-087) and took under 30 min of wall time together.
Writes evals/phase49_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import fnmatch
import json
import sys
from pathlib import Path

import gate_phase46
import gate_phase47
import shared_runs
import yaml
from gate_phase29 import BOARDS, _path, tier2_runs  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]
from gate_phase40 import triage

from skewgate.board.load import load_board
from skewgate.board.model import Board
from skewgate.constraints import constraints_from_data
from skewgate.constraints.balls import drams, renamed
from skewgate.constraints.init import build
from skewgate.constraints.packs import resolve
from skewgate.constraints.pairs import find_pair

ROOT = Path(__file__).resolve().parent.parent
NAMED = ("artix-dc-scm", "butterstick", "zynq7020-som", "zynq7035-som")
# Nets on a command ball that end at a resistor and are left out where the balls are read (D-232); the names keep them.
TIED = {"artix-dc-scm": frozenset({"DDR3_CS"})}  # to its termination R184 only
TESTS = tuple(f"tests/test_{n}.py" for n in ("balls", "bus_names", "pair_signs", "kicad_drc", "board_load"))

type _Groups = set[tuple[frozenset[str], frozenset[str], str, str]]


def _groups(board: Board, real: dict[str, str]) -> tuple[_Groups, int]:
    """(nets, reference nets, skew limit, lag limit) of init's groups in the real names; the nets it had to name."""
    text = build(board, "x.kicad_pcb").text
    spec = resolve(constraints_from_data(yaml.safe_load(text)), board)[0].spec
    names = [n.name for n in board.nets]
    out: _Groups = set()
    for g in spec.groups:
        nets = frozenset(real.get(n, n) for n in names if any(fnmatch.fnmatchcase(n, p) for p in g.nets))
        base = g.relative_to
        ref = (find_pair(base, set(names)) or (base,)) if base else ()
        refs = frozenset(real.get(n, n) for n in ref)
        out.add((nets, refs, str(g.max_skew or g.max_pair_skew), f"{g.min_clock_lag} {g.max_clock_lag}"))
    return out, len(spec.names)


@shared_runs.once("names")
def names() -> dict[str, object]:
    rows: dict[str, object] = {}
    for name in NAMED:
        board = load_board(_path(name))
        new: dict[str, str] = {}
        for chip in drams(board):
            for f, net in sorted(chip.nets.items()):
                if net in new or f in ("ZQ", "RESET") or f.startswith("VREF") or f.endswith("/"):
                    continue
                new[net] = f"/bus/w{len(new)}"
                if f"{f}/" in chip.nets:
                    new[net], new[chip.nets[f"{f}/"]] = f"{new[net]}+", f"{new[net]}-"
        chains = board.tie_chains()
        far = [n for n in sorted(chains) if n not in new and new.keys() & {*chains[n]}]  # behind series parts
        new |= {n: f"/far/w{i}" for i, n in enumerate(far)}
        want, before = _groups(board, {})
        got, named = _groups(renamed(board, new), {v: k for k, v in new.items()})
        tied = TIED.get(name, frozenset[str]())
        want, got = ({(nets - tied, *rest) for nets, *rest in groups} for groups in (want, got))
        ok = got == want and before == 0 and named >= 40
        rows[name] = {
            "nets": len(new),
            "named_by_init": named,
            "groups": len(want),
            "missing": len(want - got),
            "pass": ok,
        }
    return {"boards": rows, "pass": all(isinstance(r, dict) and r["pass"] for r in rows.values())}


def phase_tests() -> dict[str, object]:
    code, last = _pytest(*TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    missing = [str(_path(n).relative_to(ROOT)) for n in BOARDS if not _path(n).is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase49", "times": times()}  # first, alone on the machine
    runs = tier2_runs() | shared_runs.tier2([gate_phase47.FIXTURE])
    gate_phase46.CHAIN = (5, *range(8, 49))
    result |= {"names": names(), "init": gate_phase47.init(), "triage": triage(runs), "phase_tests": phase_tests()}
    result["gates"] = gate_phase46.chain()
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase49_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name in ("times", "names", "init", "triage", "phase_tests", "gates"):
        print(f"{name}: {result[name]}")
    print(f"gate phase49: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
