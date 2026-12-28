# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""findings.json writer and short text summary."""

from __future__ import annotations

import json
from pathlib import Path

from skewgate.report.causes import UNVERIFIED, causes, cosmetic, headline, worst
from skewgate.report.model import DeviceRow, Finding, Margin, Report, places
from skewgate.report.names import axes_line, in_file_words, place

MAX_LINES = 40
NOT_CHECKED_LINES = 8
DEVICE_LINES = 8
MARGINS_SHOWN = 3
NEAR = 0.5  # share of a limit from which a group is named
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
        addr = f"{places(d.addr_cmd_skew, d.unit)} of {d.addr_cmd_limit:g} {d.unit} ({d.addr_cmd_group})"
    elif d.addr_cmd_lag:
        addr = f"CK minus addr/cmd {d.addr_cmd_lag}"
    lag = "-"
    if d.clock_lag_min is not None and d.clock_lag_max is not None:
        lo, hi = places(d.clock_lag_min, d.unit, "+"), places(d.clock_lag_max, d.unit, "+")
        lag = f"{lo} {d.unit}" if lo == hi else f"{lo} to {hi} {d.unit}"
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


def margin_line(report: Report) -> list[str]:
    """How many limits the groups keep, and which are nearly used up (phase-64/01): by share where a limit counts from
    zero, by the room left where a value lies in a window."""
    if not report.margins:
        return []
    kept = [m for m in report.margins if m.room >= 0]
    parts = [f"limits kept: {len(kept)} of {len(report.margins)} (one per group and check)"]
    shares = sorted(
        ((m.share, m) for m in kept if m.share is not None), key=lambda s: (-s[0], s[1].rule_id, s[1].group)
    )
    near = [m for share, m in shares if share >= NEAR]
    if near:
        more = f", +{len(near) - MARGINS_SHOWN} more" if len(near) > MARGINS_SHOWN else ""
        parts.append(f"half used or more: {', '.join(f'{m.group} {used(m)}' for m in near[:MARGINS_SHOWN])}{more}")
    elif shares:
        parts.append(f"none uses more than {100 * shares[0][0]:.0f} % of its limit")
    windows = [m for m in kept if m.share is None]
    if windows:
        by_unit = sorted({m.unit for m in windows}, reverse=True)  # ps, ohm
        least = [min((m for m in windows if m.unit == u), key=lambda m: (m.room, m.rule_id, m.group)) for u in by_unit]
        parts.append(
            f"least room in a window: {', '.join(f'{m.group} {m.room:.4g} {m.unit} ({used(m)})' for m in least)}"
        )
    return ["; ".join(parts)]


def used(m: Margin) -> str:
    """E.g. "7.9 of 8.3 ps, 95 %"; near a lower limit "-140 ps, at least -149"."""
    lower = (m.limit > m.measured) != (m.room > 0)
    value, limit = f"{m.measured:.4g}", f"{m.limit:.4g}"
    text = f"{value} {m.unit}, at least {limit}" if lower else f"{value} of {limit} {m.unit}"
    return text + (f", {100 * m.share:.0f} %" if m.share is not None else "")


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
    lines.extend(cosmetic(report.findings))
    lines.extend(f"MISSING: {m}" for m in report.missing_input)
    lines.extend([*report.notes, *axes_line(report)])
    lines.extend(f"{r.note}" for r in report.checks if r.note)
    lines.extend(margin_line(report))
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
