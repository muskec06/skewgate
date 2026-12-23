# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Check t3.field_solve: solves of the sections ranked by skewgate.sim.select.

Impedance sections (own 2D solve): measured = Z0 of the trace over its plane, with the solder mask the stackup
describes (outer layers, D-184), or between its planes (inner layers, D-084). With `t3.openems` and openEMS on PATH,
outer layers go there instead: a line long enough for two |Z_in| swings between 1 GHz and f_max, load at the
target impedance, without mask; measured = line Z0 = sqrt(min * max) of |Z_in| (D-057).
Differential-impedance sections (own 2D solve, outer layers with their solder mask): measured = Zdiff = 2 Zodd of the
pair's cross-section at its longest side-by-side run against the differential target (phase-10/01).
Crosstalk is solved in tier 2 (t2.crosstalk, D-185).
Via-stub sections (closed form): measured = quarter-wave resonance of the longest stub against
2 x f_max (STUB_MARGIN, D-074). Every section is solved; `t3.max_sections` limits openEMS runs, the
rest of the outer layers then stays with the own solve (D-188). Nets that share layer, cross-section and target are one
section with one finding.
Each result is a section solve against the T2 limit, not sign-off.
"""

from __future__ import annotations

import multiprocessing
import os
import tempfile
import time
from collections import Counter
from concurrent.futures import Future, ProcessPoolExecutor, ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from pathlib import Path

from skewgate.board.model import Board
from skewgate.checks.registry import CheckResult, SkipCheck, check
from skewgate.constraints.model import Constraints
from skewgate.report import methods
from skewgate.report.model import Finding, Severity
from skewgate.sim import cache
from skewgate.sim.coupled import (
    Z0_STRIPLINE_SOURCE,
    ZDIFF_SOURCE,
    SolveError,
    solve_extrapolated,
)
from skewgate.sim.microstrip import Z0_OUTER_SOURCE, ZDIFF_OUTER_SOURCE, line_z0, pair_zdiff
from skewgate.sim.openems import Z0_SOURCE, OpenEmsError, find_openems, run, solved_z0, z0_line
from skewgate.sim.select import Section, mask_note, select_sections
from skewgate.sim.stub import STUB_MARGIN, STUB_SOURCE, stub_resonance_hz

MAX_NAMED = 20  # nets a message lists


def _solve(section: Section, f_max: float, work: Path) -> Finding | None:
    ms, target = section.microstrip, section.target
    assert ms is not None and target is not None
    res = run(z0_line(ms, f_max), f_max, target.target.value, work)
    z0 = solved_z0(res)
    dev = abs(z0 - target.target.value) / target.target.value
    if dev * 100 <= target.tolerance.value + 1e-9:
        return None
    return Finding(
        rule_id="t3.field_solve",
        method=methods.OPENEMS,
        tier=3,
        severity=Severity.WARNING,
        subject=_subject(section),
        x=round(section.x, 3),
        y=round(section.y, 3),
        layer=section.layer,
        measured=round(z0, 2),
        limit=target.target.value,
        unit="ohm",
        source=str(target.source),
        message=(
            f"openEMS section solve: line Z0 {z0:.1f} ohm (w {ms.width:.3f} h {ms.height:.3f} mm), "
            f"target {target.target.given} +/- {target.tolerance.given}; "
            f"{_shared(section)}; reference {Z0_SOURCE}; section solve, not sign-off"
        ),
    )


def _solve_outer(section: Section) -> Finding | None:
    outer, target = section.outer, section.target
    assert outer is not None and target is not None
    z0 = line_z0(outer)
    dev = abs(z0 - target.target.value) / target.target.value
    if dev * 100 <= target.tolerance.value + 1e-9:
        return None
    return Finding(
        rule_id="t3.field_solve",
        method=methods.SOLVER_2D,
        tier=3,
        severity=Severity.WARNING,
        subject=_subject(section),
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
            f"{_shared(section)}; reference {Z0_OUTER_SOURCE}; section solve, not sign-off"
        ),
    )


def _solve_stripline(section: Section) -> Finding | None:
    cl, target = section.coupled, section.target
    assert cl is not None and target is not None
    z0 = solve_extrapolated(cl).z0  # cl is a single_line cross-section (select._stripline)
    dev = abs(z0 - target.target.value) / target.target.value
    if dev * 100 <= target.tolerance.value + 1e-9:
        return None
    return Finding(
        rule_id="t3.field_solve",
        method=methods.SOLVER_2D,
        tier=3,
        severity=Severity.WARNING,
        subject=_subject(section),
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
            f"{_shared(section)}; reference {Z0_STRIPLINE_SOURCE}; section solve, not sign-off"
        ),
    )


def _solve_differential(section: Section) -> Finding | None:
    cl, target, outer = section.coupled, section.target, section.outer
    assert cl is not None and target is not None
    source = ZDIFF_SOURCE if outer is None else ZDIFF_OUTER_SOURCE
    zd = pair_zdiff(outer) if outer is not None else 2 * solve_extrapolated(cl).z_odd
    dev = abs(zd - target.target.value) / target.target.value
    if dev * 100 <= target.tolerance.value + 1e-9:
        return None
    kind = "edge-coupled stripline" if outer is None else "edge-coupled microstrip"
    mask = f", {mask_note(outer)}" if outer is not None else ""
    return Finding(
        rule_id="t3.field_solve",
        method=methods.SOLVER_2D_COUPLED,
        tier=3,
        severity=Severity.WARNING,
        subject=_subject(section),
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
            f"{_shared(section)}; reference {source}; section solve, not sign-off"
        ),
    )


def _solve_stub(section: Section, f_max: float) -> Finding | None:
    f_res = stub_resonance_hz(section.stub, section.eps_r)
    limit = STUB_MARGIN * f_max
    if f_res >= limit:
        return None
    return Finding(
        rule_id="t3.field_solve",
        method=methods.STUB_RESONANCE,
        tier=3,
        severity=Severity.WARNING,
        subject=section.net,
        x=round(section.x, 3),
        y=round(section.y, 3),
        layer=section.layer,
        measured=round(f_res, -6),
        limit=limit,
        unit="Hz",
        source=f"{STUB_SOURCE}; margin {STUB_MARGIN:g} x T3 f_max (skewgate screening value, D-074)",
        message=(
            f"via stub quarter-wave resonance {f_res / 1e9:.1f} GHz ({section.detail}, eps_r {section.eps_r:.2f}) "
            f"below {STUB_MARGIN:g} x f_max = {limit / 1e9:.1f} GHz; pad capacitance ignored (real resonance "
            "lower); section solve, not sign-off"
        ),
    )


def _solvable(s: Section) -> bool:
    if s.kind == "via_stub":
        return s.stub > 0 and s.eps_r > 0
    if s.kind == "impedance":
        return s.coupled is not None or s.outer is not None
    return s.kind in ("crosstalk", "diff_impedance") and s.coupled is not None


def _for_openems(sections: list[Section], n: int) -> set[int]:
    """The `n` worst outer-layer sections, by index: with `t3.openems` they go to openEMS, the rest stays with
    the own solve (D-188)."""
    return set([i for i, s in enumerate(sections) if s.microstrip is not None][:n])


def _subject(s: Section) -> str:
    """The net with the layer, width and target its group of nets shares: one net can be in several groups."""
    assert s.target is not None
    pair, gap = (" pair", f"/{s.coupled.gap:g}") if s.kind == "diff_impedance" and s.coupled else ("", "")
    return f"{s.net[:-2] if pair else s.net}{pair} {s.layer} {s.width:g}{gap} mm ({s.target.name})"


def _shared(s: Section) -> str:
    """The other nets of the section, and how long the longest piece is."""
    text = f"longest {'run side by side' if s.kind == 'diff_impedance' else 'straight piece'} {s.length:.2f} mm"
    names = [n[:-2] if s.kind == "diff_impedance" else n for n in s.nets[1:]]
    if not names:
        return text
    more = f" and {len(names) - MAX_NAMED} more" if len(names) > MAX_NAMED else ""
    what = "pair(s)" if s.kind == "diff_impedance" else "net(s)"
    return f"{text}; the same on {len(names)} other {what}: {', '.join(names[:MAX_NAMED])}{more}"


def _solve_own(s: Section, f_max: float) -> Finding | None:
    if s.kind == "diff_impedance":
        return _solve_differential(s)
    if s.kind == "via_stub":
        return _solve_stub(s, f_max)
    return _solve_outer(s) if s.outer is not None else _solve_stripline(s)


def _pool(workers: int) -> ProcessPoolExecutor:
    # fork where the platform has it: workers start fast and share the parent's loaded modules
    methods = multiprocessing.get_all_start_methods()
    ctx = multiprocessing.get_context("fork" if "fork" in methods else None)
    return ProcessPoolExecutor(max_workers=workers, mp_context=ctx)


@check("t3.field_solve", 3)
def field_solve(board: Board, constraints: Constraints) -> CheckResult:
    sections = select_sections(board, constraints)
    if not sections:
        raise SkipCheck("no section selected (no impedance target or stub limit applies)")
    budget = constraints.spec.t3
    openems = budget.openems and find_openems() is not None
    chosen = [x for x in sections if _solvable(x)]
    if not chosen:
        listing = ", ".join(f"{x.kind} {x.net} ({x.layer})" for x in sections[:MAX_NAMED])
        raise SkipCheck(f"no selected section has a solver yet; would solve: {listing}")
    to_openems = _for_openems(chosen, budget.max_sections) if openems else set[int]()
    f_max = budget.f_max_ghz * 1e9
    deadline = time.perf_counter() + budget.max_minutes * 60
    findings: list[Finding] = []
    solved: Counter[str] = Counter()
    left: list[str] = []
    cache.prune()  # files unused for MAX_AGE_DAYS (phase-19/02)
    keys = [
        cache.section_key(x, "openems" if k in to_openems else "own", f_max, constraints.sha256)
        for k, x in enumerate(chosen)
    ]
    hits = {k: hit for k in range(len(chosen)) if (hit := cache.load(keys[k])) is not cache.MISS}
    own = [k for k in range(len(chosen)) if k not in to_openems and k not in hits]
    ems = [k for k in sorted(to_openems) if k not in hits]
    workers = min(budget.workers or os.cpu_count() or 1, len(own))
    ems_workers = min(budget.workers or 1, len(ems))  # openEMS runs share the machine: opt-in only
    pool = _pool(workers) if workers > 1 else None  # own-solver sections in parallel (D-091)
    threads = ThreadPoolExecutor(max_workers=ems_workers) if ems_workers > 1 else None
    futures: dict[int, Future[Finding | None]] = {}
    try:
        if pool is not None:
            futures = {k: pool.submit(_solve_own, chosen[k], f_max) for k in own}
        with tempfile.TemporaryDirectory(prefix="skewgate-t3-") as tmp:
            if threads is not None:  # each openEMS run is its own subprocess and work directory
                futures |= {k: threads.submit(_solve, chosen[k], f_max, Path(tmp) / f"s{k}") for k in ems}
            for k, s in enumerate(chosen):  # results gathered in the chosen order: deterministic output
                remaining = deadline - time.perf_counter()
                if k in hits:  # unchanged section: result from the cache (D-104)
                    cached = hits[k]
                    solved[s.kind] += 1
                    if isinstance(cached, Finding):
                        findings.append(cached)
                    continue
                try:
                    if k in futures:
                        f = futures[k].result(timeout=max(0.0, remaining))
                    elif remaining <= 0:
                        left.append(s.net)
                        continue
                    elif k not in to_openems:
                        f = _solve_own(s, f_max)
                    else:
                        f = _solve(s, f_max, Path(tmp) / f"s{k}")  # openEMS, one run at a time
                except FutureTimeout:
                    left.append(s.net)
                    continue
                except (OpenEmsError, SolveError) as exc:
                    raise SkipCheck(f"solve failed on {s.net}: {exc}") from exc
                solved[s.kind] += 1
                cache.store(keys[k], f)
                if f is not None:
                    findings.append(f)
            if threads is not None:  # openEMS runs end before their work directory goes
                threads.shutdown(wait=True, cancel_futures=True)
    finally:
        if pool is not None:
            # wait, or the interpreter may exit while the pool closes; not on solves the time budget gave up
            pool.shutdown(wait=not left, cancel_futures=True)
        if threads is not None:
            threads.shutdown(wait=True, cancel_futures=True)  # running openEMS runs finish first
    total = Counter(s.kind for s in sections)
    can = Counter(s.kind for s in sections if _solvable(s))
    per_kind = ", ".join(f"{kind} {solved[kind]}/{total[kind]}" for kind in sorted(can))
    note = f"field solve: {sum(solved.values())} section(s) solved of {len(sections)} candidates ({per_kind})"
    if hits:
        note += f"; {len(hits)} from cache"
    if workers > 1:
        note += f"; {workers} worker processes"
    if budget.openems and not openems:
        note += "; openEMS not found: outer-layer impedance by the own solve"
    if ems_workers > 1:
        note += f"; {ems_workers} openEMS runs at a time"
    unsupported = sorted(kind for kind in total if kind not in can)
    if unsupported:
        note += "; no solver here: " + ", ".join(f"{kind} ({total[kind]})" for kind in unsupported)
    if left:
        note += f"; time budget reached before: {', '.join(left)}"
    gaps = tuple(
        f"t3.field_solve: {total[kind] - solved[kind]} of {total[kind]} {kind} section(s) not solved "
        f"({'over the T3 time budget' if kind in can else 'no solver here'})"
        for kind in sorted(total)
        if total[kind] > solved[kind]
    )
    return CheckResult(findings, note=note, not_checked=gaps)
