#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Calibration grid for the t2.crosstalk screen (phase-9/01, D-064).

Solves same-layer coupled cross-sections with the 2D solver (D-060) over
w/h 0.5-3, s/h 0.25-4, eps_r 3.5-4.5, copper 0.175-0.7 h, microstrip and stripline
(top/h 0.6-1.5) and records c = Kb * (1 + (S/H)^2), S = edge gap, H = the screen's
height (nearest plane). The screen constant KB_MAX in skewgate/checks/t2/crosstalk.py
must stay above max(c) with a margin; tests/test_crosstalk.py checks the recorded file.
Writes evals/crosstalk_calibration.json. Takes about 30 minutes.
"""

from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from skewgate.sim.coupled import CoupledLine, solve_extrapolated  # noqa: E402

H = 0.1  # mm; the grid is in ratios to h
CELLS = 4


def points() -> list[tuple[str, float, float, float, float, float | None]]:
    out: list[tuple[str, float, float, float, float, float | None]] = []
    widths, gaps, coppers = (0.5, 1.0, 2.0, 3.0), (0.25, 0.5, 1.0, 2.0, 4.0), (0.175, 0.7)
    for wh, sh, er, cu in itertools.product(widths, gaps, (3.5, 4.5), coppers):
        out.append(("microstrip", wh, sh, er, cu, None))
    for wh, sh, cu, th in itertools.product(widths, gaps, coppers, (0.6, 1.0, 1.5)):
        out.append(("stripline", wh, sh, 4.0, cu, th))  # homogeneous: Kb does not depend on eps_r
    return out


def main() -> int:
    rows: list[dict[str, object]] = []
    for kind, wh, sh, er, cu, th in points():
        top = None if th is None else th * H
        res = solve_extrapolated(CoupledLine(wh * H, sh * H, H, er, cu * H, top), CELLS)
        height = H if top is None else min(H, top)
        c = res.kb * (1 + (sh * H / height) ** 2)
        row = {"kind": kind, "w_h": wh, "s_h": sh, "eps_r": er, "t_h": cu, "top_h": th}
        rows.append({**row, "kb": round(res.kb, 5), "c": round(c, 4)})
        print(f"{kind} w/h {wh} s/h {sh} er {er} t/h {cu} top/h {th}: Kb {res.kb:.4f} c {c:.3f}", flush=True)
    result = {
        "cells": CELLS,
        "points": len(rows),
        "max_c": {k: max(float(str(r["c"])) for r in rows if r["kind"] == k) for k in ("microstrip", "stripline")},
        "rows": rows,
    }
    (ROOT / "evals" / "crosstalk_calibration.json").write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    print(f"max c: {result['max_c']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
