#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 33 gate: KiCad's DRC and skewgate agree on the skew limits both hold.

Parts (all must pass):
1. Agreement (phase-33/02, 03, 03b; D-165, D-166, D-167). On a copy of each board that gets skew rules:
   `kicad-pro --apply` with net classes of the routed widths, `emit-kicad --board`, then KiCad's DRC.
   a. With the limits set to 0.001 ps KiCad prints every net's delay against the longest net of its rule;
      it agrees with t1's delays within TOLERANCE_PS (strobe pairs PAIR_TOLERANCE_PS: a KiCad profile has
      one speed per pair, t1 follows the gap along the route).
   b. With the real limits KiCad flags the nets t1's delays predict for its method (shorter than the
      longest net by more than the limit), and names each net t1.skew finds in these groups.
   Equal lanes (flyby-fixture) give nothing to compare. Boards without skew rules are recorded with their rule count.
2. The KiCad tests of rules, profiles and pad entries run with KiCad 10, none skipped.
3. Times on the reference board: T1 from gate 30 (under 10 s), T2 measured alone (under 5 min).
4. Verdicts: every own T2 finding on the six boards has a true or undecided verdict.
5. Gates 5 and 8-32 pass and are fresh (scripts/run_gates.py, D-087).
Writes evals/phase33_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh and kicad-cli 10.
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import yaml
from gate_phase13 import gates
from gate_phase21 import _sk  # pyright: ignore[reportPrivateUsage]
from gate_phase29 import BOARDS, _path, tier2_runs, verdicts  # pyright: ignore[reportPrivateUsage]
from gate_phase32 import _pytest, times  # pyright: ignore[reportPrivateUsage]

from skewgate.board import load_board
from skewgate.board.kicad_drc import run_drc
from skewgate.checks.t1.skew import _measure, _members  # pyright: ignore[reportPrivateUsage]
from skewgate.constraints import load_constraints
from skewgate.constraints.packs import resolve
from skewgate.sim.outer_speed import SolvedDelays

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "gate33"
TOLERANCE_PS = 0.25  # KiCad cuts route corners inside pads short (D-167): 0.03 mm, 0.2 ps per pad
PAIR_TOLERANCE_PS = 1.5
MIN_NETS = 85  # compared over all boards; fewer means the rules did not act
RULE_TESTS = ("tests/test_kicad_skew.py", "tests/test_kicad_pro.py", "tests/test_length_delay.py")
RULE_TESTS += ("tests/test_emit_board.py", "tests/test_kicad_dru.py")
RULE = re.compile(r'^\(rule "group (\S+) skew to [^"]*"\n?.*?\(constraint skew \(max ([\d.]+)ps\)\)', re.M | re.S)
ACTUAL = re.compile(r"actual (-?[\d.]+) ps; target net length ([\d.]+) ps \(from ([^)]+)\); actual ([\d.]+) ps")
SOURCE = {"document": "skewgate gate phase33", "revision": "1", "section": "routed width and gap, not a limit"}
# routed (single nets, width mm; pairs, width mm, gap mm) of the boards that get skew rules
ROUTED = {
    "zynq7035-som": (["P?_DDR_D[QM][0-9]*"], 0.1493, ["P?_DDR_DQS*"], 0.1273, 0.15),
    "flyby-fixture": (["DDR3_D[QM][0-9]*"], 0.1, ["DDR3_DQS*"], 0.1, 0.4),
    "hdi-fixture": (["DQ[0-9]*"], 0.1, ["DQS0*"], 0.1, 0.3),
}


def _classes(name: str) -> list[dict[str, object]]:
    single, width, pairs, pair_width, gap = ROUTED[name]
    pair = {"diff_pair_width": f"{pair_width} mm", "diff_pair_gap": f"{gap} mm"}
    return [
        {"name": "GATE_SE", "nets": single, "track_width": f"{width} mm", "source": SOURCE},
        {"name": "GATE_PAIR", "nets": pairs, "source": SOURCE, **pair},
    ]


def _emit(name: str) -> tuple[Path, str]:
    """A copy of the board in OUT with skewgate's profiles in its project; the emitted rules file's text."""
    src, folder = _path(name), OUT / name
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    board = Path(shutil.copy(src, folder))
    shutil.copy(src.with_suffix(".kicad_pro"), folder)
    data: dict[str, Any] = yaml.safe_load((src.parent / "constraints.yaml").read_text(encoding="utf-8"))
    if name in ROUTED:
        data["net_classes"] = _classes(name)
    for fpga in data.get("fpga", []):  # named relative to the constraints file
        if "package_delays" in fpga:
            fpga["package_delays"] = str(src.parent / fpga["package_delays"])
    limits = folder / "constraints.yaml"
    limits.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    rules = board.with_suffix(".kicad_dru")
    for args in (
        ["constraints", "emit-kicad", str(limits), "--board", str(board), "--out", str(rules)],
        *([["constraints", "kicad-pro", str(limits), "--board", str(board), "--apply"]] if name in ROUTED else []),
    ):
        proc = _sk(args)
        if proc.returncode:
            raise RuntimeError(f"{name}: {args[1]}: {proc.stderr or proc.stdout}")
    return board, rules.read_text(encoding="utf-8")


def _skew(src: Path, rules: str, name: str) -> dict[str, tuple[float, str]]:
    """net -> (ps against the longest net of its rule, that net), from KiCad's skew violations. Each run has a copy of
    the board, so that two can run side by side."""
    folder = src.parent / name
    folder.mkdir()
    board = Path(shutil.copy(src, folder))
    shutil.copy(src.with_suffix(".kicad_pro"), folder)
    board.with_suffix(".kicad_dru").write_text(rules, encoding="utf-8")
    out: dict[str, tuple[float, str]] = {}
    for v in run_drc(board).violations:
        if v.type == "skew_out_of_range":
            m = ACTUAL.search(v.description)
            net = v.items[0].net
            if m is None or net is None:
                raise RuntimeError(f"cannot read: {v.description}")
            out[net] = (float(m[1]), m[3])
    return out


def agreement(name: str, findings: list[dict[str, Any]]) -> dict[str, object]:
    board, text = _emit(name)
    limits = {g: float(ps) for g, ps in RULE.findall(text)}
    if len(limits) != len(re.findall(r"\(constraint skew", text)):
        raise RuntimeError(f"{name}: skew rules without a known name")
    if not limits:
        return {"rules": 0, "pass": name not in ROUTED}
    pool = ThreadPoolExecutor(2)
    strict = pool.submit(_skew, board, re.sub(r"(\(constraint skew \(max )[\d.]+ps", r"\g<1>0.001ps", text), "strict")
    as_is = pool.submit(_skew, board, text, "as_is")
    pool.shutdown(wait=False)
    model = load_board(_path(name))
    c, _ = resolve(load_constraints(_path(name).parent / "constraints.yaml"), model)
    members, _ = _members(model, c, _measure(model, c, SolvedDelays(model, c.spec.solder_mask)))
    refs = {g.name: str(g.relative_to) for g in c.spec.groups}
    own = {m.net: m.delay for group in members.values() for m in group}
    sets = {
        g: {m.net for m in members[g]} | {n for n in own if re.fullmatch(re.escape(refs[g]) + "(_[PN])?", n)}
        for g in limits
    }
    pairs = {n for g in limits for n in sets[g] if re.search(r"_[PN]$", n)}

    def tolerance(*nets: str) -> float:
        return PAIR_TOLERANCE_PS if pairs & {*nets} else TOLERANCE_PS

    exact = strict.result()
    off = {n: abs(ps - (own[n] - own[target])) for n, (ps, target) in exact.items()}
    apart = sorted(n for n, d in off.items() if d > tolerance(n, exact[n][1]))
    silent = sorted(  # a net KiCad does not list has to be the longest of its rule, or as long
        n for g in limits for n in sets[g] - set(exact) if max(own[x] for x in sets[g]) - own[n] > PAIR_TOLERANCE_PS
    )
    spread = max(max(own[n] for n in sets[g]) - min(own[n] for n in sets[g]) for g in limits)

    real = as_is.result()
    unexplained: list[str] = []
    for g, limit in limits.items():
        longest = max(sets[g], key=lambda n: own[n])
        for n in sorted(sets[g]):
            over = own[longest] - own[n] - limit
            if (over > 0) != (n in real) and abs(over) > tolerance(n, longest):
                unexplained.append(n)
    ours = {
        f["subject"]: g
        for f in findings
        if f["rule_id"] == "t1.skew" and (g := f["message"].split(":")[0].removeprefix("group ")) in limits
    }
    named = set(real) | {target for _, target in real.values()}
    missed = sorted(set(ours) - named)
    singles = [d for n, d in off.items() if not pairs & {n, exact[n][1]}]
    return {
        "rules": len(limits),
        "nets_compared": len(off),
        "median_ps": round(sorted(off.values())[len(off) // 2], 4) if off else None,
        "max_single_ps": round(max(singles, default=0.0), 3),
        "max_pair_ps": round(max((d for n, d in off.items() if pairs & {n, exact[n][1]}), default=0.0), 3),
        "apart": apart,
        "silent": silent,
        "flagged_by_kicad": sorted(real),
        "found_by_t1": sorted(ours),
        "unexplained": unexplained,
        "missed_by_kicad": missed,
        "largest_spread_ps": round(spread, 3),
        "pass": (bool(off) or spread < TOLERANCE_PS) and not (apart or silent or unexplained or missed),
    }


def agreements(runs: dict[str, dict[str, Any]]) -> dict[str, object]:
    with ThreadPoolExecutor(3) as pool:
        futures = {n: pool.submit(agreement, n, runs[n]["findings"]) for n in BOARDS}
    boards = {n: f.result() for n, f in futures.items()}
    total = sum(int(str(b.get("nets_compared", 0))) for b in boards.values())
    return {
        "boards": boards,
        "nets": total,
        "pass": total >= MIN_NETS and all(bool(b["pass"]) for b in boards.values()),
    }


def rule_tests() -> dict[str, object]:
    code, last = _pytest("-m", "kicad", *RULE_TESTS)
    return {"pytest": last, "pass": code == 0 and "skipped" not in last}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    missing = [str(_path(n).relative_to(ROOT)) for n in BOARDS if not _path(n).is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    result: dict[str, object] = {"gate": "phase33", "times": times()}  # first, alone on the machine
    runs = tier2_runs()
    result |= {
        "agreement": agreements(runs),
        "rule_tests": rule_tests(),
        "verdicts": verdicts(runs),
        "gates": gates((5, *range(8, 33))),
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase33_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name in ("times", "agreement", "rule_tests", "verdicts", "gates"):
        print(f"{name}: {result[name]}")
    print(f"gate phase33: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
