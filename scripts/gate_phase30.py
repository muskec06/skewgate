#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Phase 30 gate: mask data and their tolerance are handled the same way in every delay output.

Parts (all must pass):
1. T1 wall time (D-094): `skewgate check --tier 1` as a fresh process under 10 s on the reference
   board (artix-dc-scm) as it is and with a mask range in both values (four ends), and on
   zynq7035-som with a thickness range. Measured first, one at a time.
2. Key (phase-30/01, D-154): `solder_mask: {eps_r: 3.5}` in the constraints of artix-dc-scm gives
   the same T1 findings as the same value written into the board's stackup, and other findings than
   the board without mask data.
3. Tolerance (phase-30/02, D-155): zynq7035-som with a mask of 0.0127 to 0.0254 mm gives the same
   t1.skew findings as without the range; the errors are exactly the `true` rows of its triage
   file and the warnings exactly the `undecided` ones (D-152).
4. One speed (phase-30/03, D-156): on zynq7035-som the tuning profiles of `constraints kicad-pro`
   equal the speed the T1 checks use for a straight track of that width (single) and for a
   straight pair at that gap; the crosstalk saturation length comes from the same speed.
5. Verdicts: every own T2 finding on the six boards has a true or undecided verdict.
6. Gates 5 and 8-29 pass and are fresh (scripts/run_gates.py, D-087).
The mask values of parts 1-3 are trial values, not fab data; no committed board carries them.
Writes evals/phase30_gate.json; exit 0 on pass. Needs bash scripts/fetch_boards.sh.
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import shared_runs
import yaml
from gate_phase13 import gates
from gate_phase29 import BOARDS, BUDGET_S, MASK, REFERENCE, _path, _run, _source, tier2_runs, verdicts, within  # pyright: ignore[reportPrivateUsage]

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skewgate.board import load_board  # noqa: E402
from skewgate.board.model import Point, Segment  # noqa: E402
from skewgate.checks.t2.crosstalk import crosstalk_pairs  # noqa: E402
from skewgate.constraints import constraints_from_data  # noqa: E402
from skewgate.constraints.kicad_pro import build_patch  # noqa: E402
from skewgate.sim.outer_speed import SolvedDelays  # noqa: E402

OUT = ROOT / "out" / "gate30"
ZYNQ = "zynq7035-som"
TRIAL = {"document": "gate trial value", "revision": "1", "section": "not fab data"}
WIDTH, PAIR_WIDTH, PAIR_GAP = 0.1493, 0.1273, 0.15  # mm, the board's own DDR profiles
RISE_PS = 100.0


def _with_mask(name: str, label: str, mask: dict[str, object]) -> Path:
    """The board's constraints with a solder_mask entry, beside copies of the files they name."""
    folder = OUT / "constraints" / label
    folder.mkdir(parents=True, exist_ok=True)
    source = _path(name).parent
    for extra in source.iterdir():
        if extra.is_file() and extra.suffix in (".csv", ".xdc", ".lpf", ".yaml"):
            (folder / extra.name).write_bytes(extra.read_bytes())
    data = yaml.safe_load((source / "constraints.yaml").read_text(encoding="utf-8"))
    data["solder_mask"] = {**mask, "source": TRIAL}
    path = folder / "constraints.yaml"
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    return path


@shared_runs.once("gate30-t1")
def t1_stored() -> dict[str, object]:
    """Wall times (one run at a time), and the findings of each run."""
    both = {"thickness": "0.018 mm", "min_thickness": "0.01 mm", "max_thickness": "0.0254 mm"}
    both |= {"eps_r": 3.8, "min_eps_r": 3.3, "max_eps_r": 4.3}
    span = {"min_thickness": "0.0127 mm", "max_thickness": "0.0254 mm"}
    jobs = {
        "reference": (REFERENCE, None),
        "reference_mask_range": (REFERENCE, _with_mask(REFERENCE, "artix-range", both)),
        "zynq7035-som_mask_range": (ZYNQ, _with_mask(ZYNQ, "zynq-range", span)),
    }
    walls: dict[str, float] = {}
    every: dict[str, list[float]] = {}
    data: dict[str, dict[str, Any]] = {}
    for key, (name, constraints) in jobs.items():
        walls[key], every[key], data[key] = within(name, OUT / f"t1-{key}", constraints=constraints)
    ranged = all("mask tolerance" in _skew_note(data[k]) for k in jobs if k.endswith("range"))
    ok = ranged and all(w < BUDGET_S for w in walls.values())
    wall = {"wall_s": walls, "walls_s": every, "budget_s": BUDGET_S, "ranges_judged": ranged, "pass": ok}
    return {"wall": wall, "data": data, "pass": ok}


def t1_runs() -> tuple[dict[str, object], dict[str, dict[str, Any]]]:
    row: dict[str, Any] = t1_stored()
    return row["wall"], row["data"]


def _skew_note(data: dict[str, Any]) -> str:
    return next((c.get("note") or "" for c in data.get("checks", []) if c["rule_id"] == "t1.skew"), "")


def key(plain: dict[str, Any]) -> dict[str, object]:
    board = OUT / "stackup" / BOARDS[REFERENCE]
    board.parent.mkdir(parents=True, exist_ok=True)
    text, entered = MASK.subn(r"\1 (epsilon_r 3.5)", _path(REFERENCE).read_text(encoding="utf-8"))
    board.write_text(text, encoding="utf-8")
    constraints = _with_mask(REFERENCE, "artix-key", {"eps_r": 3.5})
    with ThreadPoolExecutor(2) as pool:
        by_key = pool.submit(_run, REFERENCE, 1, OUT / "t1-key", constraints=constraints)
        by_stack = pool.submit(_run, REFERENCE, 1, OUT / "t1-stackup", board)
    a, b = by_key.result()[1], by_stack.result()[1]
    same = bool(a.get("findings")) and a["findings"] == b.get("findings")
    moved = a.get("findings") != plain.get("findings")
    named = "from constraints" in _source(a) and "2D solve" in _source(b)
    return {
        "findings_key": len(a.get("findings", [])),
        "findings_stackup": len(b.get("findings", [])),
        "findings_without": len(plain.get("findings", [])),
        "pass": entered == 2 and same and moved and named,
    }


def tolerance(ranged: dict[str, Any], plain: dict[str, Any]) -> dict[str, object]:
    rows = yaml.safe_load((ROOT / "docs" / "triage" / f"{ZYNQ}.yaml").read_text(encoding="utf-8"))["findings"]
    want = {
        v: {r["subject"] for r in rows if r["rule"] == "t1.skew" and r["verdict"] == v} for v in ("true", "undecided")
    }

    def subjects(data: dict[str, Any], *severity: str) -> set[str]:
        return {
            f["subject"] for f in data.get("findings", []) if f["rule_id"] == "t1.skew" and f["severity"] in severity
        }

    errors, warnings = subjects(ranged, "error"), subjects(ranged, "warning")
    same = errors | warnings == subjects(plain, "error", "warning")
    ok = same and bool(errors) and bool(warnings) and errors == want["true"] and warnings == want["undecided"]
    return {
        "errors": len(errors),
        "warnings": len(warnings),
        "not_as_triaged": sorted((errors ^ want["true"]) | (warnings ^ want["undecided"])),
        "pass": ok,
    }


def one_speed() -> dict[str, object]:
    board = load_board(_path(ZYNQ))
    nets = [{"name": "SE", "nets": ["A*"], "track_width": f"{WIDTH} mm", "source": TRIAL}]
    pair = {"diff_pair_width": f"{PAIR_WIDTH} mm", "diff_pair_gap": f"{PAIR_GAP} mm"}
    nets.append({"name": "DIFF", "nets": ["C*"], "source": TRIAL, **pair})
    patch = build_patch(constraints_from_data({"version": 1, "net_classes": nets}), board)
    profile = {p["name"]: p["ps_per_mm"]["F.Cu"] for p in patch["tuning_profiles"]}

    def track(net: str, y: float, width: float) -> Segment:
        at = {"start": Point(x=0.0, y=y), "end": Point(x=20.0, y=y)}
        return board.segments[0].model_copy(update={"net": net, "layer": "F.Cu", "width": width, **at})

    # straight tracks on the board's stackup, under names of nets it has
    se, near, p, n = "PS_DDR_A0_S0", "PS_DDR_A1_S0", "PS_DDR_CLK_S0_P", "PS_DDR_CLK_S0_N"
    known = {x.name for x in board.nets} >= {se, near, p, n}
    segments = (
        track(se, 0.0, WIDTH),
        track(near, 0.4, WIDTH),
        track(p, 50.0, PAIR_WIDTH),
        track(n, 50.0 + PAIR_WIDTH + PAIR_GAP, PAIR_WIDTH),
    )
    bare = board.model_copy(update={"segments": segments, "arcs": (), "vias": (), "zones": ()})
    delays = SolvedDelays(bare)
    routed = {
        "SE": delays.segment_ps_per_mm(se, "F.Cu", WIDTH, ((0.0, 0.0), (20.0, 0.0))),
        "DIFF (pair)": delays.segment_ps_per_mm(p, "F.Cu", PAIR_WIDTH, ((0.0, 50.0), (20.0, 50.0))),
    }
    group = {"name": "X", "nets": [se], "rise_time": f"{RISE_PS} ps", "max_crosstalk": "5 %", "source": TRIAL}
    screen = crosstalk_pairs(bare, constraints_from_data({"version": 1, "groups": [group]}))
    speeds = {round(RISE_PS / 2 / c.lsat, 4) for c in screen}
    error = (
        max(abs(profile[k] / v - 1) if v else 1.0 for k, v in routed.items())
        if profile.keys() == routed.keys()
        else 1.0
    )
    ok = known and error < 1e-5 and speeds == {round(routed["SE"] or 0.0, 4)}
    return {
        "profile_ps_per_mm": profile,
        "t1_ps_per_mm": {k: None if v is None else round(v, 6) for k, v in routed.items()},
        "crosstalk_ps_per_mm": sorted(speeds),
        "pass": ok,
    }


def reference_tier2() -> None:
    from gate_phase32 import t2_walls  # imports this gate's neighbours

    t2_walls()


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    missing = [str(_path(n).relative_to(ROOT)) for n in BOARDS if not _path(n).is_file()]
    if missing:
        print(f"missing: {missing}; run bash scripts/fetch_boards.sh")
        return 1
    wall, t1 = t1_runs()  # timing first, alone
    reference_tier2()  # kept for the later gates, which run side by side
    result: dict[str, object] = {
        "gate": "phase30",
        "t1_wall": wall,
        "key": key(t1["reference"]),
        "one_speed": one_speed(),
    }
    runs = tier2_runs()
    result |= {
        "tolerance": tolerance(t1["zynq7035-som_mask_range"], runs[ZYNQ]),
        "verdicts": verdicts(runs),
        "gates": gates((5, *range(8, 30))),
    }
    ok = all(bool(v["pass"]) for v in result.values() if isinstance(v, dict))
    result["pass"] = ok
    (ROOT / "evals" / "phase30_gate.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    for name in ("t1_wall", "key", "tolerance", "one_speed", "verdicts", "gates"):
        print(f"{name}: {result[name]}")
    print(f"gate phase30: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
