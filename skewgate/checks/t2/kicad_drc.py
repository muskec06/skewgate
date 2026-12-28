# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Check kicad.drc: KiCad's own DRC results as findings (rule ids `kicad.<type>`)."""

from __future__ import annotations

from pathlib import Path

from skewgate.board import kicad_drc
from skewgate.checks.registry import CheckResult, SkipCheck, file_check
from skewgate.report import methods
from skewgate.report.model import Finding, Severity

_SEVERITY = {"error": Severity.ERROR, "warning": Severity.WARNING}


def to_findings(report: kicad_drc.DrcReport) -> list[Finding]:
    source = f"KiCad DRC, board rules (kicad-cli {report.kicad_version or 'unknown version'})"
    findings: list[Finding] = []
    for v in report.violations:
        first = v.items[0] if v.items else None
        nets = sorted({i.net for i in v.items if i.net})
        subject = ", ".join(nets) if nets else (first.description if first else v.type)
        layer = next((i.layer for i in v.items if i.layer), None)
        findings.append(
            Finding(
                rule_id=f"kicad.{v.type}",
                method=methods.KICAD_DRC,
                tier=2,
                severity=_SEVERITY.get(v.severity, Severity.INFO),
                subject=subject,
                x=first.position.x if first and first.position else None,
                y=first.position.y if first and first.position else None,
                layer=layer,
                measured=v.measured,
                limit=v.limit,
                unit=v.unit,
                source=f"{source}: {v.rule}" if v.rule else source,
                message=v.description,
            )
        )
    return findings


@file_check("kicad.drc", 2)
def kicad_drc_check(path: Path) -> CheckResult:
    """KiCad DRC on the board file; runs in a background thread next to the own checks (D-097).

    Tier 2: on a large board the DRC alone takes longer than the T1 budget (D-148)."""
    if path.suffix != ".kicad_pcb":
        raise SkipCheck("not a KiCad file; run the DRC of the tool that wrote it (t1.short sees shorts, no clearances)")
    exe = kicad_drc.find_kicad_cli()
    if exe is None:
        raise SkipCheck("kicad-cli not found")
    project = path.with_suffix(".kicad_pro")
    notes: list[str] = []
    if not project.is_file():
        notes.append(
            f"kicad.drc: no {project.name} next to the board, so KiCad judged by its default rules, not the design's"
        )
    report = kicad_drc.run_drc(path, exe)
    if report.excluded:
        notes.append(f"kicad.drc: {report.excluded} violation(s) left out that the project excludes")
    return CheckResult(to_findings(report), "; ".join(notes) or None)
