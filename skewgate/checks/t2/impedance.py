# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Check t2.impedance: Z0 of every trace and Zdiff of every pair that a target applies to, solved (D-192).

One section per layer, cross-section and target (skewgate.sim.select, D-188), each by skewgate's own 2D solve:
traces on outer layers with the solder mask the stackup describes (D-184), inner traces between their planes (D-084),
pairs as Zdiff = 2 Zodd at their longest side-by-side run (phase-10/01, D-190).
With `t3.openems` and openEMS on PATH the worst `t3.max_sections` outer-layer traces are left to tier 3.
Each result is a section solve against the target, not sign-off.
"""

from __future__ import annotations

from skewgate.board.model import Board
from skewgate.checks.registry import CheckResult, SkipCheck, check
from skewgate.constraints.model import Constraints
from skewgate.report import methods
from skewgate.report.model import Finding, Severity
from skewgate.sim import select  # the module: it imports checks of this package itself
from skewgate.sim.coupled import Z0_STRIPLINE_SOURCE, ZDIFF_SOURCE, SolveError, solve_extrapolated
from skewgate.sim.microstrip import Z0_OUTER_SOURCE, ZDIFF_OUTER_SOURCE, line_z0, pair_zdiff
from skewgate.sim.openems import find_openems

MAX_NAMED = 20  # nets a message lists


def for_openems(sections: list[select.Section], n: int) -> list[select.Section]:
    """The `n` worst outer-layer traces: with `t3.openems` they go to openEMS in tier 3, the rest stays with the own
    solve in tier 2 (D-188, D-192)."""
    return [s for s in sections if s.microstrip is not None][:n]


def subject(s: select.Section) -> str:
    """The net with the layer, width and target its group of nets shares: one net can be in several groups."""
    assert s.target is not None
    pair, gap = (" pair", f"/{s.coupled.gap:g}") if s.kind == "diff_impedance" and s.coupled else ("", "")
    return f"{s.net[:-2] if pair else s.net}{pair} {s.layer} {s.width:g}{gap} mm ({s.target.name})"


def shared(s: select.Section) -> str:
    """The other nets of the section, and how long the longest piece is."""
    text = f"longest {'run side by side' if s.kind == 'diff_impedance' else 'straight piece'} {s.length:.2f} mm"
    names = [n[:-2] if s.kind == "diff_impedance" else n for n in s.nets[1:]]
    if not names:
        return text
    more = f" and {len(names) - MAX_NAMED} more" if len(names) > MAX_NAMED else ""
    what = "pair(s)" if s.kind == "diff_impedance" else "net(s)"
    return f"{text}; the same on {len(names)} other {what}: {', '.join(names[:MAX_NAMED])}{more}"


def _solve_outer(section: select.Section) -> Finding | None:
    outer, target = section.outer, section.target
    assert outer is not None and target is not None
    z0 = line_z0(outer)
    dev = abs(z0 - target.target.value) / target.target.value
    if dev * 100 <= target.tolerance.value + 1e-9:
        return None
    return Finding(
        rule_id="t2.impedance",
        method=methods.SOLVER_2D,
        tier=2,
        severity=Severity.WARNING,
        subject=subject(section),
        x=round(section.x, 3),
        y=round(section.y, 3),
        layer=section.layer,
        measured=round(z0, 2),
        limit=target.target.value,
        unit="ohm",
        source=str(target.source),
        message=(
            f"2D cross-section solve (microstrip w {outer.width:.3f} h {outer.height:.3f} t {outer.copper:.3f} mm, "
            f"eps_r {outer.eps_r:.2f}, {section.detail}): Z0 {z0:.1f} ohm, "
            f"target {target.target.given} +/- {target.tolerance.given}; "
            f"{shared(section)}; reference {Z0_OUTER_SOURCE}; section solve, not sign-off"
        ),
    )


def _solve_stripline(section: select.Section) -> Finding | None:
    cl, target = section.coupled, section.target
    assert cl is not None and target is not None
    z0 = solve_extrapolated(cl).z0  # cl is a single_line cross-section (select._stripline)
    dev = abs(z0 - target.target.value) / target.target.value
    if dev * 100 <= target.tolerance.value + 1e-9:
        return None
    return Finding(
        rule_id="t2.impedance",
        method=methods.SOLVER_2D,
        tier=2,
        severity=Severity.WARNING,
        subject=subject(section),
        x=round(section.x, 3),
        y=round(section.y, 3),
        layer=section.layer,
        measured=round(z0, 2),
        limit=target.target.value,
        unit="ohm",
        source=str(target.source),
        message=(
            f"2D cross-section solve (stripline w {cl.width:.3f} h {cl.height:.3f} / {cl.top or 0:.3f} mm, "
            f"eps_r {cl.eps_r:.2f}): Z0 {z0:.1f} ohm, target {target.target.given} +/- {target.tolerance.given}; "
            f"{shared(section)}; reference {Z0_STRIPLINE_SOURCE}; section solve, not sign-off"
        ),
    )


def _solve_differential(section: select.Section) -> Finding | None:
    cl, target, outer = section.coupled, section.target, section.outer
    assert cl is not None and target is not None
    source = ZDIFF_SOURCE if outer is None else ZDIFF_OUTER_SOURCE
    zd = pair_zdiff(outer) if outer is not None else 2 * solve_extrapolated(cl).z_odd
    dev = abs(zd - target.target.value) / target.target.value
    if dev * 100 <= target.tolerance.value + 1e-9:
        return None
    kind = "edge-coupled stripline" if outer is None else "edge-coupled microstrip"
    mask = f", {select.mask_note(outer)}" if outer is not None else ""
    return Finding(
        rule_id="t2.impedance",
        method=methods.SOLVER_2D_COUPLED,
        tier=2,
        severity=Severity.WARNING,
        subject=subject(section),
        x=round(section.x, 3),
        y=round(section.y, 3),
        layer=section.layer,
        measured=round(zd, 2),
        limit=target.target.value,
        unit="ohm",
        source=str(target.source),
        message=(
            f"2D cross-section solve ({kind} w {cl.width:.3f} gap {cl.gap:.3f} h {cl.height:.3f} mm{mask}): "
            f"Zdiff {zd:.1f} ohm, target {target.target.given} +/- {target.tolerance.given}; "
            f"{shared(section)}; reference {source}; section solve, not sign-off"
        ),
    )


@check("t2.impedance", 2)
def impedance(board: Board, constraints: Constraints) -> CheckResult:
    if not constraints.spec.impedance:
        raise SkipCheck("no impedance target in constraints")
    sections = select.impedance_sections(board, constraints)
    if not sections:
        raise SkipCheck("no impedance target applies to a routed group net")
    budget = constraints.spec.t3
    left = for_openems(sections, budget.max_sections) if budget.openems and find_openems() is not None else []
    findings: list[Finding] = []
    kinds: dict[str, int] = {}
    for s in sections:
        if s in left:
            continue
        try:
            if s.kind == "diff_impedance":
                f = _solve_differential(s)
            else:
                f = _solve_outer(s) if s.outer is not None else _solve_stripline(s)
        except SolveError as exc:
            raise SkipCheck(f"solve failed on {s.net}: {exc}") from exc
        kinds[s.kind] = kinds.get(s.kind, 0) + 1
        if f is not None:
            findings.append(f)
    traces, pairs = kinds.get("impedance", 0), kinds.get("diff_impedance", 0)
    note = f"impedance: {traces} trace and {pairs} pair cross-section(s) solved, {len(findings)} outside the tolerance"
    gaps = (f"t2.impedance: {len(left)} outer-layer section(s) left to openEMS in tier 3",) if left else ()
    return CheckResult(findings, note=note, not_checked=gaps)
