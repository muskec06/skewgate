# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Check t3.field_solve: via-stub resonance and, on request, openEMS runs.

Via-stub sections (closed form): measured = quarter-wave resonance of a net's longest stub against 2 x f_max
(STUB_MARGIN, D-074).
Impedance is solved in tier 2 (t2.impedance, D-192), crosstalk too (t2.crosstalk, D-185). With `t3.openems` and
openEMS on PATH the worst `t3.max_sections` outer-layer traces go to openEMS here instead: a line long enough for two
|Z_in| swings between 1 GHz and f_max, load at the target impedance, without mask; measured = line Z0 =
sqrt(min * max) of |Z_in| (D-057).
Each result is a section solve against its limit, not sign-off.
"""

from __future__ import annotations

import tempfile
import time
from collections import Counter
from concurrent.futures import Future, ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from pathlib import Path

from skewgate.board.model import Board
from skewgate.checks.registry import CheckResult, SkipCheck, check
from skewgate.checks.t2.impedance import for_openems, shared, subject
from skewgate.constraints.model import Constraints
from skewgate.report import methods
from skewgate.report.model import Finding, Severity
from skewgate.sim import cache
from skewgate.sim.openems import Z0_SOURCE, OpenEmsError, find_openems, run, solved_z0, z0_line
from skewgate.sim.select import Section, impedance_sections, via_stub_sections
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
        subject=subject(section),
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
            f"{shared(section)}; reference {Z0_SOURCE}; section solve, not sign-off"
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


@check("t3.field_solve", 3)
def field_solve(board: Board, constraints: Constraints) -> CheckResult:
    budget = constraints.spec.t3
    openems = budget.openems and find_openems() is not None
    missing = "openEMS not found: outer-layer impedance by the own solve in tier 2"
    stubs = via_stub_sections(board, constraints)
    lines = for_openems(impedance_sections(board, constraints), budget.max_sections) if openems else []
    sections = [*stubs, *lines]
    if not sections:
        note = f"; {missing}" if budget.openems and not openems else ""
        raise SkipCheck(f"no via stub over a limit and no openEMS section{note}")
    chosen = [s for s in sections if s.kind != "via_stub" or s.eps_r > 0]
    if not chosen:
        raise SkipCheck("no dielectric constant for the layers the via stubs pass")
    f_max = budget.f_max_ghz * 1e9
    deadline = time.perf_counter() + budget.max_minutes * 60
    findings: list[Finding] = []
    solved: Counter[str] = Counter()
    left: list[str] = []
    cache.prune()  # files unused for MAX_AGE_DAYS (phase-19/02)
    keys = [
        cache.section_key(s, "own" if s.kind == "via_stub" else "openems", f_max, constraints.sha256) for s in chosen
    ]
    hits = {k: hit for k in range(len(chosen)) if (hit := cache.load(keys[k])) is not cache.MISS}
    ems = [k for k, s in enumerate(chosen) if s.kind != "via_stub" and k not in hits]
    workers = min(budget.workers or 1, len(ems))  # openEMS runs share the machine: opt-in only
    threads = ThreadPoolExecutor(max_workers=workers) if workers > 1 else None
    futures: dict[int, Future[Finding | None]] = {}
    try:
        with tempfile.TemporaryDirectory(prefix="skewgate-t3-") as tmp:
            if threads is not None:  # each openEMS run is its own subprocess and work directory
                futures = {k: threads.submit(_solve, chosen[k], f_max, Path(tmp) / f"s{k}") for k in ems}
            for k, s in enumerate(chosen):  # results gathered in the chosen order: deterministic output
                remaining = deadline - time.perf_counter()
                if k in hits:  # unchanged section: result from the cache (D-104)
                    cached = hits[k]
                    solved[s.kind] += 1
                    if isinstance(cached, Finding):
                        findings.append(cached)
                    continue
                try:
                    if s.kind == "via_stub":
                        f = _solve_stub(s, f_max)
                    elif k in futures:
                        f = futures[k].result(timeout=max(0.0, remaining))
                    elif remaining <= 0:
                        left.append(s.net)
                        continue
                    else:
                        f = _solve(s, f_max, Path(tmp) / f"s{k}")  # openEMS, one run at a time
                except FutureTimeout:
                    left.append(s.net)
                    continue
                except OpenEmsError as exc:
                    raise SkipCheck(f"solve failed on {s.net}: {exc}") from exc
                solved[s.kind] += 1
                cache.store(keys[k], f)
                if f is not None:
                    findings.append(f)
            if threads is not None:  # openEMS runs end before their work directory goes
                threads.shutdown(wait=True, cancel_futures=True)
    finally:
        if threads is not None:
            threads.shutdown(wait=True, cancel_futures=True)  # running openEMS runs finish first
    total = Counter(s.kind for s in sections)
    per_kind = ", ".join(f"{kind} {solved[kind]}/{total[kind]}" for kind in sorted(total))
    note = f"field solve: {sum(solved.values())} section(s) solved of {len(sections)} candidates ({per_kind})"
    if hits:
        note += f"; {len(hits)} from cache"
    if budget.openems and not openems:
        note += f"; {missing}"
    if workers > 1:
        note += f"; {workers} openEMS runs at a time"
    if left:
        note += f"; time budget reached before: {', '.join(left)}"
    gaps = tuple(
        f"t3.field_solve: {total[kind] - solved[kind]} of {total[kind]} {kind} section(s) not solved "
        f"({'no dielectric constant' if kind == 'via_stub' else 'over the T3 time budget'})"
        for kind in sorted(total)
        if total[kind] > solved[kind]
    )
    return CheckResult(findings, note=note, not_checked=gaps)
