# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Finding and Report: the one output format every check uses."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from skewgate.board.model import FileAxes


class Severity(StrEnum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"

    @property
    def rank(self) -> int:
        return {"error": 0, "warning": 1, "info": 2}[self.value]


class Change(BaseModel):
    """What would bring a finding within its limit, in mm; a number for a person, nothing is edited (D-201)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    action: Literal["lengthen", "shorten", "width", "move away", "clearance"]
    mm: float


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
    group: str | None = None  # group of the constraints, for t2.impedance the target's name
    change: Change | None = None
    over: tuple[str, ...] | None = None  # t2.reference_plane: nets whose copper lies in the gap; empty: no copper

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


def places(value: float, unit: str, sign: str = "") -> str:
    """A delay with one decimal, a length in mm with two."""
    if unit == "mm":
        return f"{round(value, 2) + 0.0:{sign}.2f}"  # + 0.0: no "-0.00"
    return f"{value:{sign}.1f}"


class DeviceRow(BaseModel):
    """Per-DRAM summary of the delay groups measured to it (phase-27/03): no new check, only what
    t1.skew measured. Delays in ps, or lengths in mm
    where the limits are lengths (`unit`); `findings` counts t1.skew/t1.pair_skew/t1.clock_lag findings."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    refdes: str
    driver: str
    groups: tuple[str, ...]
    addr_cmd_group: str | None = None  # the address/command group with the worst skew
    addr_cmd_skew: float | None = None
    addr_cmd_limit: float | None = None
    addr_cmd_lag: str | None = Field(default=None, exclude_if=lambda x: x is None)  # clock minus address, where
    # the address group has a window behind the clock instead of a skew (ST, D-295)
    clock_lag_min: float | None = None  # clock minus strobe/member delay
    clock_lag_max: float | None = None
    clock_lag_window: str | None = None  # e.g. "-149 to 1796 ps", "no limit"
    findings: int = 0
    unit: str = Field(default="ps", exclude_if=lambda u: u == "ps")  # "mm" for limits given as lengths (D-294)


class Margin(BaseModel):
    """The worst value of a group against one of its limits, over the limit or not (phase-64/01, D-273)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    rule_id: str
    group: str
    net: str  # where it is
    measured: float
    limit: float  # the nearer one of two
    unit: str
    room: float  # left up to the limit, below 0 when over it
    share: float | None = None  # of the limit that is used, where it counts from zero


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
    devices: tuple[DeviceRow, ...] = Field(default=(), exclude=True)  # moved to Report.devices
    margins: tuple[Margin, ...] = Field(default=(), exclude=True)  # moved to Report.margins


class Report(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    board: str
    constraints: str | None = None
    constraints_sha256: str | None = None
    tool_version: str
    tiers: tuple[int, ...]
    checks: tuple[CheckRun, ...] = ()
    findings: tuple[Finding, ...] = ()
    extent: tuple[float, float, float, float] | None = None  # x0, y0, x1, y1 of the board's pads and tracks, mm
    notes: tuple[str, ...] = ()
    not_checked: tuple[str, ...] = ()  # what the run did not look at (skewgate.report.coverage)
    missing_input: tuple[str, ...] = Field(default=(), exclude_if=lambda v: not v)  # e.g. no stackup (D-310)
    devices: tuple[DeviceRow, ...] = ()  # per-DRAM rows of t1.skew (phase-27/03)
    margins: tuple[Margin, ...] = Field(default=(), exclude_if=lambda v: not v)  # every group against its limits
    layer_names: dict[str, str] = Field(default={}, exclude_if=lambda v: not v)  # the file's own, where they differ
    file_axes: FileAxes | None = Field(default=None, exclude_if=lambda v: v is None)  # x, y here are the model's
    unverified: tuple[str, ...] = ()  # sources of findings that are marked verified: false in the constraints (D-249)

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
