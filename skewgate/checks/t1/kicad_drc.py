# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Check kicad.drc: KiCad's own DRC results as findings (rule ids `kicad.<type>`)."""

from __future__ import annotations

from skewgate.board import kicad_drc
from skewgate.board.model import Board
from skewgate.checks.registry import SkipCheck, check
from skewgate.constraints.model import Constraints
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
                tier=1,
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


@check("kicad.drc", 1)
def kicad_drc_check(board: Board, constraints: Constraints) -> list[Finding]:
    del constraints
    exe = kicad_drc.find_kicad_cli()
    if exe is None:
        raise SkipCheck("kicad-cli not found")
    if not board.source:
        raise SkipCheck("board was not read from a file")
    return to_findings(kicad_drc.run_drc(board.source, exe))
