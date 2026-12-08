# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Check t3.field_solve: openEMS section solves of the sections ranked by skewgate.sim.select.

Solved now: impedance sections on outer layers (microstrip over its plane, load
at the target impedance; measured = mean |Z_in| over 1 GHz .. f_max). Selected
crosstalk and via-stub sections are listed in the note; their solvers come later.
Each result is a section solve against the T2 limit, not sign-off.
"""

from __future__ import annotations

import tempfile
import time
from pathlib import Path

from skewgate.board.model import Board
from skewgate.checks.registry import CheckResult, SkipCheck, check
from skewgate.constraints.model import Constraints
from skewgate.report.model import Finding, Severity
from skewgate.sim.openems import Z0_SOURCE, OpenEmsError, find_openems, run
from skewgate.sim.select import Section, select_sections


def _solve(section: Section, f_max: float, work: Path) -> Finding | None:
    ms, target = section.microstrip, section.target
    assert ms is not None and target is not None
    res = run(ms, f_max, target.target.value, work)
    band = [abs(z) for f, z in zip(res.freqs, res.z_in, strict=True) if f >= 1e9]
    mean = sum(band) / len(band) if band else float("nan")
    dev = abs(mean - target.target.value) / target.target.value
    if dev * 100 <= target.tolerance.value + 1e-9:
        return None
    return Finding(
        rule_id="t3.field_solve",
        tier=3,
        severity=Severity.WARNING,
        subject=section.net,
        x=round(section.x, 3),
        y=round(section.y, 3),
        layer=section.layer,
        measured=round(mean, 2),
        limit=target.target.value,
        unit="ohm",
        source=str(target.source),
        message=(
            f"openEMS section solve: mean |Z_in| {mean:.1f} ohm, "
            f"target {target.target.given} +/- {target.tolerance.given}; "
            f"{section.detail}; reference {Z0_SOURCE}; section solve, not sign-off"
        ),
    )


@check("t3.field_solve", 3)
def field_solve(board: Board, constraints: Constraints) -> CheckResult:
    sections = select_sections(board, constraints)
    if not sections:
        raise SkipCheck("no section selected (no impedance target, crosstalk group or stub limit applies)")
    budget = constraints.spec.t3
    chosen = sections[: budget.max_sections]
    listing = ", ".join(f"{s.kind} {s.net} ({s.layer})" for s in chosen)
    if find_openems() is None:
        raise SkipCheck(f"openEMS not found; would solve: {listing}")
    deadline = time.perf_counter() + budget.max_minutes * 60
    findings: list[Finding] = []
    solved = 0
    unsupported: list[str] = []
    left: list[str] = []
    with tempfile.TemporaryDirectory(prefix="skewgate-t3-") as tmp:
        for k, s in enumerate(chosen):
            if s.kind != "impedance":
                unsupported.append(f"{s.kind} {s.net}")
                continue
            if time.perf_counter() > deadline:
                left.append(s.net)
                continue
            try:
                f = _solve(s, budget.f_max_ghz * 1e9, Path(tmp) / f"s{k}")
            except OpenEmsError as exc:
                raise SkipCheck(f"openEMS failed on {s.net}: {exc}") from exc
            solved += 1
            if f is not None:
                findings.append(f)
    note = f"field solve: {solved} section(s) solved of {len(sections)} candidates"
    if unsupported:
        note += f"; selected but no solver yet: {', '.join(unsupported)}"
    if left:
        note += f"; time budget reached before: {', '.join(left)}"
    return CheckResult(findings, note=note)
