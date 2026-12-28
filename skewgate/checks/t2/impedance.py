# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Check t2.impedance: Z0 of every trace and Zdiff of every pair that a target applies to, solved (D-192).

One section per layer, cross-section and target (skewgate.sim.select, D-188), each by skewgate's own 2D solve:
traces on outer layers with the solder mask the stackup describes (D-184), inner traces between their planes (D-084),
pairs as Zdiff = 2 Zodd at their longest side-by-side run (phase-10/01, D-190).
A mask range in the constraints (D-155) is solved at its ends too: a finding says whether it holds there (D-196).
Each finding names the trace width that would give the target in this cross-section (D-199), a number for a person.
With `t3.openems` and openEMS on PATH the worst `t3.max_sections` outer-layer traces are left to tier 3.
Each result is a section solve against the target, not sign-off.
"""

from __future__ import annotations

import math
from dataclasses import replace

from skewgate.board.model import Board
from skewgate.checks.registry import CheckResult, SkipCheck, check
from skewgate.constraints.model import Constraints
from skewgate.constraints.pairs import pair_base
from skewgate.constraints.schema import ImpedanceTarget
from skewgate.report import methods
from skewgate.report.margins import between
from skewgate.report.model import Change, Finding, Margin, Severity
from skewgate.sim import select  # the module: it imports checks of this package itself
from skewgate.sim.coupled import Z0_STRIPLINE_SOURCE, ZDIFF_SOURCE, SolveError, solve_extrapolated
from skewgate.sim.microstrip import Z0_OUTER_SOURCE, ZDIFF_OUTER_SOURCE, OuterSection, line_z0, pair_zdiff
from skewgate.sim.openems import find_openems
from skewgate.sim.outer_speed import SolvedDelays

MAX_NAMED = 20  # nets a message lists
WIDTHS = (0.05, 3.0)  # mm, the trace widths the search for the target looks at
WIDTH_ACCURACY = 5e-4  # of the target: 0.025 ohm at 50 ohm
MESH_STEP = 2e-3  # accepted when the search does not settle: a new mesh can move Z by more than WIDTH_ACCURACY
LAST_STEP = 5e-3  # so near after a full solve on an outer layer, the last step is not solved again
MAX_SOLVES = 12
SHORT_MM = 2.0  # of one cross-section on a net, some 14 ps: the way out of a pin field, not a line (D-310)
MAX_HIDDEN = 5  # sections outside only at an end of the mask's range that the note names


def for_openems(sections: list[select.Section], n: int) -> list[select.Section]:
    """The `n` worst outer-layer traces: with `t3.openems` they go to openEMS in tier 3, the rest stays with the own
    solve in tier 2 (D-188, D-192)."""
    return [s for s in sections if s.microstrip is not None][:n]


def subject(s: select.Section) -> str:
    """The net with the layer, width and target its group of nets shares: one net can be in several groups."""
    assert s.target is not None
    pair, gap = (" pair", f"/{s.coupled.gap:g}") if s.kind == "diff_impedance" and s.coupled else ("", "")
    return f"{pair_base(s.net) if pair else s.net}{pair} {s.layer} {s.width:g}{gap} mm ({s.target.name})"


def shared(s: select.Section) -> str:
    """The other nets of the section, and how long the longest piece is."""
    text = f"longest {'run side by side' if s.kind == 'diff_impedance' else 'straight piece'} {s.length:.2f} mm"
    names = [pair_base(n) if s.kind == "diff_impedance" else n for n in s.nets[1:]]
    if not names:
        return text
    more = f" and {len(names) - MAX_NAMED} more" if len(names) > MAX_NAMED else ""
    what = "pair(s)" if s.kind == "diff_impedance" else "net(s)"
    return f"{text}; the same on {len(names)} other {what}: {', '.join(names[:MAX_NAMED])}{more}"


def _outside(section: select.Section, ohm: float) -> bool:
    target = section.target
    assert target is not None
    return abs(ohm - target.target.value) / target.target.value * 100 > target.tolerance.value + 1e-9


def _solve(section: select.Section, outer: OuterSection | None, coarse: bool = False) -> float:
    """Z0 of a trace, Zdiff of a pair; `outer` is the cross-section on an outer layer, with its solder mask."""
    if outer is not None:
        level = 0 if coarse else 1
        return line_z0(outer, level) if outer.gap is None else pair_zdiff(outer, level)
    cl = section.coupled
    assert cl is not None
    solved = solve_extrapolated(cl)  # for a trace, cl is a single_line cross-section (select._stripline)
    return 2 * solved.z_odd if section.kind == "diff_impedance" else solved.z0


def width_for(section: select.Section, ohm: float) -> float | None:
    """Trace width in mm at which this layer gives the target, everything else as drawn (a pair keeps its gap); None
    when no width of WIDTHS does (D-199). Secant steps on log Z over log width, nearly a straight falling line, from
    the drawn width and its impedance `ohm`. On outer layers the steps use the coarse grid, scaled to the full solve
    at the last width it was made for."""
    target = section.target
    assert target is not None
    coarse = section.outer is not None

    def at(x: float, coarse: bool) -> float:
        width = math.exp(x)
        outer = None if section.outer is None else replace(section.outer, width=width)
        coupled = None if section.coupled is None else replace(section.coupled, width=width)
        return math.log(_solve(replace(section, outer=outer, coupled=coupled), outer, coarse) / target.target.value)

    lo, hi = (math.log(w) for w in WIDTHS)
    x0, y0 = math.log(section.width), math.log(ohm / target.target.value)
    shift = y0 - at(x0, True) if coarse else 0.0
    best = (math.inf, x0)  # (|log Z / target|, log width) of the full solves
    slope = -0.5  # per unit of log width, for the first step
    for _ in range(MAX_SOLVES):
        x1 = min(hi, max(lo, x0 - y0 / slope))
        if x1 == x0:
            return None  # at an end of WIDTHS and still off
        y1 = at(x1, coarse) + shift
        slope = min(-0.05, (y1 - y0) / (x1 - x0))
        if not coarse or abs(y1) < WIDTH_ACCURACY / 2:
            full = at(x1, False) if coarse else y1
            if abs(full) < WIDTH_ACCURACY:
                return math.exp(x1)
            if coarse and abs(full) < LAST_STEP:  # the grids differ by a nearly constant factor
                return math.exp(min(hi, max(lo, x1 - full / slope)))
            best = min(best, (abs(full), x1))
            shift, y1 = shift + full - y1, full
        x0, y0 = x1, y1
    if best[0] < MESH_STEP:
        return math.exp(best[1])
    raise SolveError(f"no width found for {target.target.given} on {section.layer}")


def _shape(section: select.Section) -> tuple[object, ...]:
    """What the width search depends on: the layer's cross-section without the drawn width, and the target."""
    outer = None if section.outer is None else replace(section.outer, width=1.0)
    coupled = None if section.coupled is None else replace(section.coupled, width=1.0)
    assert section.target is not None
    return section.kind, outer, coupled, section.target.target.value


def _at_ends(section: select.Section, ends: list[SolvedDelays]) -> list[OuterSection]:
    """The outer cross-section at each end of the mask's range that the constraints give (D-196)."""
    out: list[OuterSection] = []
    if section.outer is None:
        return out
    for end in ends:
        mask = end.solder_mask(section.layer)
        if mask is None or not mask.thickness or not mask.epsilon_r:
            return []
        out.append(replace(section.outer, mask=mask.thickness, mask_eps_r=mask.epsilon_r))
    return out


def _advice(section: select.Section, width: float | None) -> str:
    assert section.target is not None
    value = section.target.target.given
    if width is None:
        return f"; no width from {WIDTHS[0]:g} to {WIDTHS[1]:g} mm gives {value} in this cross-section"
    if math.isnan(width):
        return f"; the search for the width that gives {value} did not settle"
    return f"; {value} at w {width:.3f} mm" + (" with this gap" if section.kind == "diff_impedance" else "")


def _not_judged(section: select.Section, made_up: bool) -> str:
    """Why a value outside the tolerance is only listed (D-310), or nothing."""
    if made_up:
        return "not judged: nobody entered the stackup"
    if section.total <= SHORT_MM:
        return f"not judged: {section.total:.2f} mm of it on a net at most"
    return ""


def _finding(section: select.Section, ohm: float, extra: str, width: float | None, not_judged: str) -> Finding:
    outer, cl, target = section.outer, section.coupled, section.target
    assert target is not None
    pair = section.kind == "diff_impedance"
    if pair:
        assert cl is not None
        what = f"edge-coupled {'stripline' if outer is None else 'microstrip'} w {cl.width:.3f} gap {cl.gap:.3f} "
        what += f"h {cl.height:.3f} mm" + (f", {select.mask_note(outer)}" if outer is not None else "")
        source = ZDIFF_SOURCE if outer is None else ZDIFF_OUTER_SOURCE
    elif outer is not None:
        what = f"microstrip w {outer.width:.3f} h {outer.height:.3f} t {outer.copper:.3f} mm, "
        what += f"eps_r {outer.eps_r:.2f}, {section.detail}"
        source = Z0_OUTER_SOURCE
    else:
        assert cl is not None
        what = f"stripline w {cl.width:.3f} h {cl.height:.3f} / {cl.top or 0:.3f} mm, eps_r {cl.eps_r:.2f}"
        source = Z0_STRIPLINE_SOURCE
    return Finding(
        rule_id="t2.impedance",
        method=methods.SOLVER_2D_COUPLED if pair else methods.SOLVER_2D,
        tier=2,
        severity=Severity.INFO if not_judged else Severity.WARNING,
        subject=subject(section),
        group=target.name,
        change=Change(action="width", mm=round(width, 3)) if width and not math.isnan(width) else None,
        x=round(section.x, 3),
        y=round(section.y, 3),
        layer=section.layer,
        measured=round(ohm, 2),
        limit=target.target.value,
        unit="ohm",
        source=str(target.source),
        message=(
            f"2D cross-section solve ({what}): {'Zdiff' if pair else 'Z0'} {ohm:.1f} ohm, "
            f"target {target.target.given} +/- {target.tolerance.given}{extra}; "
            f"{shared(section)}; {f'{not_judged}; ' if not_judged else ''}reference {source}; "
            "section solve, not sign-off"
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
    delays = SolvedDelays(board, constraints.spec.solder_mask)
    ends = delays.corners(always=True)
    findings: list[Finding] = []
    hidden: list[str] = []  # inside the tolerance with the nominal mask, outside at an end of its range
    kinds: dict[str, int] = {}
    widths: dict[tuple[object, ...], float | None] = {}  # findings of one layer and target share the search
    solved: dict[str, tuple[ImpedanceTarget, list[tuple[float, str]]]] = {}
    ranged = parted = listed = 0
    made_up = board.stackup is not None and board.stackup.made_up is not None
    for s in sections:
        if s in left:
            continue
        try:
            ohm = _solve(s, s.outer)
            values = [_solve(s, o) for o in _at_ends(s, ends)]
        except SolveError as exc:
            raise SkipCheck(f"solve failed on {s.net}: {exc}") from exc
        kinds[s.kind] = kinds.get(s.kind, 0) + 1
        if s.target is not None:
            solved.setdefault(s.target.name, (s.target, []))[1].append((ohm, subject(s)))
        span = f"{min([ohm, *values]):.1f} to {max([ohm, *values]):.1f} ohm"
        outside = [_outside(s, v) for v in values]
        ranged += bool(values)
        if not _outside(s, ohm):
            if any(outside):
                hidden.append(f"{subject(s)} {span}")
            continue
        extra = ""
        if values:
            extra = f"; {span} over the mask's range" + (
                "" if all(outside) else ", within the tolerance for part of it"
            )
            parted += not all(outside)
        if (shape := _shape(s)) not in widths:
            try:
                widths[shape] = width_for(s, ohm)
            except SolveError:
                widths[shape] = math.nan
        why = _not_judged(s, made_up)
        listed += bool(why)
        findings.append(_finding(s, ohm, extra + _advice(s, widths[shape]), widths[shape], why))
    traces, pairs = kinds.get("impedance", 0), kinds.get("diff_impedance", 0)
    note = f"impedance: {traces} trace and {pairs} pair cross-section(s) solved, {len(findings)} outside the tolerance"
    if listed:
        note += f", {listed} of them listed without a verdict"
    if ranged:
        note += f"; mask {delays.tolerance()} on {ranged} of them: {parted} finding(s) do not hold over all of it"
    if hidden:
        more = f", +{len(hidden) - MAX_HIDDEN} more" if len(hidden) > MAX_HIDDEN else ""
        note += f", {len(hidden)} more outside only at an end: {', '.join(hidden[:MAX_HIDDEN])}{more}"
    gaps = (f"t2.impedance: {len(left)} outer-layer section(s) left to openEMS in tier 3",) if left else ()
    margins: list[Margin] = []
    for name, (target, rows) in sorted(solved.items()):
        middle, off = target.target.value, target.target.value * target.tolerance.value / 100
        margins.append(between("t2.impedance", name, rows, middle - off, middle + off, "ohm"))
    return CheckResult(findings, note=note, not_checked=gaps, margins=tuple(margins))
