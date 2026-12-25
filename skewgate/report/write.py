# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""findings.json writer and short text summary."""

from __future__ import annotations

import json
from pathlib import Path

from skewgate.report.causes import UNVERIFIED, causes, headline, worst
from skewgate.report.model import DeviceRow, Finding, Report
from skewgate.report.names import axes_line, in_file_words, place

MAX_LINES = 40
NOT_CHECKED_LINES = 8
DEVICE_LINES = 8
CAUSE_LINES = 12


def sort_findings(findings: list[Finding]) -> tuple[Finding, ...]:
    """Stable order: severity, rule_id, subject, location."""
    return tuple(sorted(findings, key=Finding.sort_key))


def to_json(report: Report) -> str:
    return json.dumps(report.model_dump(mode="json"), indent=2, sort_keys=True) + "\n"


def write_report(report: Report, out_dir: Path) -> tuple[Path, Path]:
    """Write findings.json and summary.txt into out_dir."""
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "findings.json"
    text_path = out_dir / "summary.txt"
    json_path.write_text(to_json(report), encoding="utf-8")
    text_path.write_text(summary(report) + "\n", encoding="utf-8")
    return json_path, text_path


def _num(value: float | None, unit: str | None) -> str:
    if value is None:
        return "-"
    return f"{value:g}{' ' + unit if unit else ''}"


def describe(f: Finding, report: Report) -> str:
    loc = ""
    if f.x is not None and f.y is not None:
        loc = f" at ({place(report, f.x, f.y)}{', ' + f.layer if f.layer else ''})"
    elif f.layer:
        loc = f" on {f.layer}"
    measured = ""
    if f.measured is not None or f.limit is not None:
        measured = f": measured {_num(f.measured, f.unit)}, limit {_num(f.limit, f.unit)}"
    method = f" ({f.method})" if f.method else ""
    return f"{f.severity.value} {f.rule_id} {f.subject}{loc}{measured}{method} [{f.source}]"


def device_parts(d: DeviceRow) -> list[str]:
    """The cells of one per-device row as text: device, groups, address/command, clock lag, findings."""
    addr = "-"
    if d.addr_cmd_skew is not None and d.addr_cmd_limit is not None:
        addr = f"{d.addr_cmd_skew:.1f} of {d.addr_cmd_limit:g} ps ({d.addr_cmd_group})"
    lag = "-"
    if d.clock_lag_min is not None and d.clock_lag_max is not None:
        lo, hi = f"{d.clock_lag_min:+.1f}", f"{d.clock_lag_max:+.1f}"
        lag = f"{lo} ps" if lo == hi else f"{lo} to {hi} ps"
        lag += f" ({d.clock_lag_window})" if d.clock_lag_window == "no limit" else f", window {d.clock_lag_window}"
    return [f"{d.refdes} from {d.driver}", str(len(d.groups)), addr, lag, str(d.findings)]


def device_lines(report: Report) -> list[str]:
    """Per-device block of the summary (phase-27/03): at most DEVICE_LINES rows."""
    if not report.devices:
        return []
    lines = ["per device (t1.skew; groups, worst address/command skew, CK minus DQS lag, findings):"]
    for d in report.devices[:DEVICE_LINES]:
        dev, groups, addr, lag, count = device_parts(d)
        lines.append(
            f"  {dev}: {groups} groups, addr/cmd {addr}, lag {lag}, {count} finding{'' if count == '1' else 's'}"
        )
    if len(report.devices) > DEVICE_LINES:
        lines.append(f"  ... {len(report.devices) - DEVICE_LINES} more in findings.json")
    return lines


def summary(report: Report) -> str:
    """Text summary of at most MAX_LINES lines; what was not checked is never the part that is cut."""
    ok = sum(1 for r in report.checks if r.status == "ok")
    skipped = [r for r in report.checks if r.status != "ok"]
    lines = [
        f"skewgate {report.tool_version}: screening, not sign-off",
        f"board: {report.board}  tiers: {','.join(map(str, report.tiers))}"
        f"  constraints: {report.constraints or 'none'}",
        f"checks: {ok} run, {len(skipped)} not run",
        *(f"{who}: " + ", ".join(f"{n} {s.value}" for s, n in row.items()) for who, row in headline(report.findings)),
    ]
    lines.extend([*report.notes, *axes_line(report)])
    lines.extend(f"{r.note}" for r in report.checks if r.note)
    found = causes(report.findings, report.unverified)
    if found:
        lines.append("per cause:")
        shown = found[:CAUSE_LINES] if len(found) <= CAUSE_LINES else found[: CAUSE_LINES - 1]
        lines.extend(f"  {c.severity.value} {c.text()}" for c in shown)
        if len(shown) < len(found):
            lines.append(f"  ... {len(found) - len(shown)} more causes")
    lines.extend(device_lines(report))
    if report.findings:
        lines.append("worst:")
        for f in worst(report.findings, report.unverified):
            lines.append(f"  {describe(f, report)}{f' {UNVERIFIED}' if f.source in report.unverified else ''}")
    gaps = list(report.not_checked)
    tail: list[str] = []
    if gaps:
        tail.append("not checked (screening covers only what is listed above):")
        some = gaps[:NOT_CHECKED_LINES] if len(gaps) <= NOT_CHECKED_LINES else gaps[: NOT_CHECKED_LINES - 1]
        tail.extend(f"  {g}" for g in some)
        if len(some) < len(gaps):
            tail.append(f"  ... {len(gaps) - len(some)} more in findings.json")
    room = MAX_LINES - len(tail)
    if len(lines) > room:
        lines = [*lines[: room - 1], f"... {len(lines) - (room - 1)} more lines in findings.json"]
    return in_file_words(report, "\n".join([*lines, *tail]))
