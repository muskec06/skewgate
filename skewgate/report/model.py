# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Finding and Report: the one output format every check uses."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class Severity(StrEnum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"

    @property
    def rank(self) -> int:
        return {"error": 0, "warning": 1, "info": 2}[self.value]


class Finding(BaseModel):
    """One measured violation or observation. Units follow the 'unit' field."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    rule_id: str
    tier: int
    severity: Severity
    subject: str
    x: float | None = None
    y: float | None = None
    layer: str | None = None
    measured: float | None = None
    limit: float | None = None
    unit: str | None = None
    source: str
    message: str
    method: str | None = None  # how `measured` was obtained: an id of skewgate.report.methods.METHODS

    def sort_key(self) -> tuple[int, str, str, float, float, str]:
        return (
            self.severity.rank,
            self.rule_id,
            self.subject,
            self.x if self.x is not None else float("-inf"),
            self.y if self.y is not None else float("-inf"),
            self.layer or "",
        )

    def excess(self) -> float:
        """Relative distance past the limit (0 when unknown)."""
        if self.measured is None or self.limit is None:
            return 0.0
        if self.limit == 0:
            return abs(self.measured)
        return abs(self.measured - self.limit) / abs(self.limit)


class CheckRun(BaseModel):
    """What happened to one check: ok, skipped (with reason) or failed (crashed)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    rule_id: str
    tier: int
    status: str
    seconds: float = 0.0
    findings: int = 0
    reason: str | None = None
    note: str | None = None
    not_checked: tuple[str, ...] = ()


class Report(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    board: str
    constraints: str | None = None
    constraints_sha256: str | None = None
    tool_version: str
    tiers: tuple[int, ...]
    checks: tuple[CheckRun, ...] = ()
    findings: tuple[Finding, ...] = ()
    notes: tuple[str, ...] = ()
    not_checked: tuple[str, ...] = ()  # what the run did not look at (skewgate.report.coverage)

    def counts(self) -> dict[Severity, int]:
        out = dict.fromkeys(Severity, 0)
        for finding in self.findings:
            out[finding.severity] += 1
        return out

    def exit_code(self) -> int:
        """0 no errors, 1 errors found, 2 a check could not run."""
        if any(run.status == "failed" for run in self.checks):
            return 2
        return 1 if self.counts()[Severity.ERROR] else 0
