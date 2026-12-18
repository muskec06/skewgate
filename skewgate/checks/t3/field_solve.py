# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Check t3.field_solve: openEMS section solves of the sections ranked by skewgate.sim.select.

Impedance sections on outer layers (openEMS): the section's cross-section (microstrip over its
plane) is solved as a line long enough for two |Z_in| swings between 1 GHz and f_max, load at the
target impedance; measured = line Z0 = sqrt(min * max) of |Z_in| (D-057).
Differential-impedance sections (own 2D solve): measured = Zdiff = 2 Zodd of the pair's
cross-section at its longest side-by-side run against the differential target (phase-10/01).
Crosstalk sections, same-layer and broadside (own 2D electrostatic solve, no openEMS
needed): measured = 100 * Kb * min(1, L / Lsat) against the group's max_crosstalk (D-060, D-066).
Via-stub sections (closed form): measured = quarter-wave resonance of the longest stub against
2 x f_max (STUB_MARGIN, D-074). The budget
(`t3.max_sections`) first takes the best section of each kind with a solver, then the rest by
score (phase-11/01).
Each result is a section solve against the T2 limit, not sign-off.
"""

from __future__ import annotations

import multiprocessing
import os
import tempfile
import time
from collections import Counter
from collections.abc import Callable
from concurrent.futures import Future, ProcessPoolExecutor, ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from functools import lru_cache
from pathlib import Path

from skewgate.board.model import Board
from skewgate.checks.registry import CheckResult, SkipCheck, check
from skewgate.constraints.model import Constraints
from skewgate.report import methods
from skewgate.report.model import Finding, Severity
from skewgate.sim import cache
from skewgate.sim.coupled import (
    NEXT_SOURCE,
    Z0_STRIPLINE_SOURCE,
    ZDIFF_SOURCE,
    CoupledLine,
    SolveError,
    solve_extrapolated,
)
from skewgate.sim.openems import Z0_SOURCE, OpenEmsError, find_openems, run, solved_z0, z0_line
from skewgate.sim.select import Section, select_sections
from skewgate.sim.stub import STUB_MARGIN, STUB_SOURCE, stub_resonance_hz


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
        subject=section.net,
        x=round(section.x, 3),
        y=round(section.y, 3),
        layer=section.layer,
        measured=round(z0, 2),
        limit=target.target.value,
        unit="ohm",
        source=str(target.source),
        message=(
            f"openEMS section solve: line Z0 {z0:.1f} ohm (cross-section of a {ms.length:.2f} mm section), "
            f"target {target.target.given} +/- {target.tolerance.given}; "
            f"{section.detail}; reference {Z0_SOURCE}; section solve, not sign-off"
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
        subject=section.net,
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
            f"{section.detail}; reference {Z0_STRIPLINE_SOURCE}; section solve, not sign-off"
        ),
    )


@lru_cache(maxsize=256)
def _kb(cl: CoupledLine) -> float:
    """Kb of a cross-section; summed victims share aggressor cross-sections (D-085)."""
    return solve_extrapolated(cl).kb


def _solve_crosstalk(section: Section, constraints: Constraints) -> Finding | None:
    cl = section.coupled
    assert cl is not None
    g = next(g for g in constraints.spec.groups if g.name == section.group)
    assert g.max_crosstalk is not None
    kb = _kb(cl)
    main = section.detail.split(",")[0].removeprefix("aggressor ")
    parts = [(main, 100 * kb * section.factor, "solved")]
    for name, other, factor, screen in section.others:  # other summed aggressors (D-085)
        if other is None:
            parts.append((name, screen, "screen"))  # no cross-section: the T2 bound stands in
        else:
            parts.append((name, 100 * _kb(other) * factor, "solved"))
    pct = sum(p for _, p, _ in parts)
    if pct <= g.max_crosstalk.value + 1e-9:
        return None
    planar = "stripline" if cl.top is not None else "microstrip"
    kind = f"broadside {planar}" if cl.sep is not None else planar
    listing = ""
    if len(parts) > 1:
        listing = "; sum over aggressors (D-085): " + ", ".join(f"{n} {p:.2f} % {how}" for n, p, how in parts)
    return Finding(
        rule_id="t3.field_solve",
        method=methods.SOLVER_2D_COUPLED,
        tier=3,
        severity=Severity.WARNING,
        subject=f"{section.net} <- " + " + ".join(n for n, _, _ in parts),
        x=round(section.x, 3),
        y=round(section.y, 3),
        layer=section.layer,
        measured=round(pct, 2),
        limit=g.max_crosstalk.value,
        unit="pct",
        source=str(g.max_crosstalk.source),
        message=(
            f"2D cross-section solve ({kind} w {cl.width:.3f} gap {cl.gap:.3f} h {cl.height:.3f} mm): "
            f"Kb {kb:.4f} x length factor {section.factor:.2f} = {parts[0][1]:.1f} % of the aggressor swing"
            f"{listing}; {section.detail}; reference {NEXT_SOURCE}; section solve, not sign-off"
        ),
    )


def _solve_differential(section: Section) -> Finding | None:
    cl, target = section.coupled, section.target
    assert cl is not None and target is not None
    zd = 2 * solve_extrapolated(cl).z_odd
    dev = abs(zd - target.target.value) / target.target.value
    if dev * 100 <= target.tolerance.value + 1e-9:
        return None
    kind = "edge-coupled stripline" if cl.top is not None else "edge-coupled microstrip"
    return Finding(
        rule_id="t3.field_solve",
        method=methods.SOLVER_2D_COUPLED,
        tier=3,
        severity=Severity.WARNING,
        subject=f"{section.net[:-2]} pair",
        x=round(section.x, 3),
        y=round(section.y, 3),
        layer=section.layer,
        measured=round(zd, 2),
        limit=target.target.value,
        unit="ohm",
        source=str(target.source),
        message=(
            f"2D cross-section solve ({kind} w {cl.width:.3f} gap {cl.gap:.3f} h {cl.height:.3f} mm): "
            f"Zdiff {zd:.1f} ohm, target {target.target.given} +/- {target.tolerance.given}; "
            f"{section.detail}; reference {ZDIFF_SOURCE}; section solve, not sign-off"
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


def _solvable(s: Section, has_openems: bool) -> bool:
    if s.kind == "via_stub":
        return s.stub > 0 and s.eps_r > 0
    if s.kind == "impedance":
        return s.coupled is not None or has_openems
    return s.kind in ("crosstalk", "diff_impedance") and s.coupled is not None


def choose(sections: list[Section], n: int, solvable: Callable[[Section], bool]) -> list[Section]:
    """Up to `n` solvable sections: first the best of each kind (kinds in the order of their best
    score), then the rest by score; returned in the candidates' order (phase-11/01)."""
    ok = [i for i, s in enumerate(sections) if solvable(s)]
    kinds: set[str] = set()
    picked: list[int] = []
    for i in ok:
        if sections[i].kind not in kinds:
            kinds.add(sections[i].kind)
            picked.append(i)
    picked = picked[:n]
    picked += [i for i in ok if i not in picked][: n - len(picked)]
    return [sections[i] for i in sorted(picked)]


def _own_solver(s: Section) -> bool:
    """Solved in-process by skewgate's own code (2D solve or closed form), not by openEMS."""
    return s.kind != "impedance" or s.coupled is not None


def _solve_own(s: Section, constraints: Constraints, f_max: float) -> Finding | None:
    if s.kind == "crosstalk":
        return _solve_crosstalk(s, constraints)
    if s.kind == "diff_impedance":
        return _solve_differential(s)
    if s.kind == "via_stub":
        return _solve_stub(s, f_max)
    return _solve_stripline(s)


def _pool(workers: int) -> ProcessPoolExecutor:
    # fork where the platform has it: workers start fast and share the parent's loaded modules
    methods = multiprocessing.get_all_start_methods()
    ctx = multiprocessing.get_context("fork" if "fork" in methods else None)
    return ProcessPoolExecutor(max_workers=workers, mp_context=ctx)


@check("t3.field_solve", 3)
def field_solve(board: Board, constraints: Constraints) -> CheckResult:
    sections = select_sections(board, constraints)
    if not sections:
        raise SkipCheck("no section selected (no impedance target, crosstalk group or stub limit applies)")
    budget = constraints.spec.t3
    has_openems = find_openems() is not None
    chosen = choose(sections, budget.max_sections, lambda s: _solvable(s, has_openems))
    if not chosen:
        listing = ", ".join(f"{s.kind} {s.net} ({s.layer})" for s in sections[: budget.max_sections])
        reason = "openEMS not found" if not has_openems else "no selected section has a solver yet"
        raise SkipCheck(f"{reason}; would solve: {listing}")
    f_max = budget.f_max_ghz * 1e9
    deadline = time.perf_counter() + budget.max_minutes * 60
    findings: list[Finding] = []
    solved: Counter[str] = Counter()
    left: list[str] = []
    cache.prune()  # files unused for MAX_AGE_DAYS (phase-19/02)
    keys = [cache.section_key(s, "own" if _own_solver(s) else "openems", f_max, constraints.sha256) for s in chosen]
    hits = {k: hit for k in range(len(chosen)) if (hit := cache.load(keys[k])) is not cache.MISS}
    own = [k for k, s in enumerate(chosen) if _own_solver(s) and k not in hits]
    ems = [k for k in range(len(chosen)) if k not in own and k not in hits]
    workers = min(budget.workers or os.cpu_count() or 1, len(own))
    ems_workers = min(budget.workers or 1, len(ems))  # openEMS runs share the machine: opt-in only
    pool = _pool(workers) if workers > 1 else None  # own-solver sections in parallel (D-091)
    threads = ThreadPoolExecutor(max_workers=ems_workers) if ems_workers > 1 else None
    futures: dict[int, Future[Finding | None]] = {}
    try:
        if pool is not None:
            futures = {k: pool.submit(_solve_own, chosen[k], constraints, f_max) for k in own}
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
                    elif _own_solver(s):
                        f = _solve_own(s, constraints, f_max)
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
            pool.shutdown(wait=False, cancel_futures=True)
        if threads is not None:
            threads.shutdown(wait=True, cancel_futures=True)  # running openEMS runs finish first
    total = Counter(s.kind for s in sections)
    can = Counter(s.kind for s in sections if _solvable(s, has_openems))
    per_kind = ", ".join(f"{kind} {solved[kind]}/{total[kind]}" for kind in sorted(can))
    note = f"field solve: {sum(solved.values())} section(s) solved of {len(sections)} candidates ({per_kind})"
    if hits:
        note += f"; {len(hits)} from cache"
    if workers > 1:
        note += f"; {workers} worker processes"
    if ems_workers > 1:
        note += f"; {ems_workers} openEMS runs at a time"
    unsupported = sorted(kind for kind in total if kind not in can)
    if unsupported:
        note += "; no solver here: " + ", ".join(f"{kind} ({total[kind]})" for kind in unsupported)
    if left:
        note += f"; time budget reached before: {', '.join(left)}"
    gaps = tuple(
        f"t3.field_solve: {total[kind] - solved[kind]} of {total[kind]} {kind} section(s) not solved "
        f"({'over the T3 budget' if kind in can else 'no solver here'})"
        for kind in sorted(total)
        if total[kind] > solved[kind]
    )
    return CheckResult(findings, note=note, not_checked=gaps)
