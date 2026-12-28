# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Self-contained HTML report (own writer, stdlib only, D-050).

One file: inline CSS, no scripts, no external URLs, all text escaped. Deterministic: same
report gives the same bytes (check run times are left out on purpose).
"""

from __future__ import annotations

from collections import Counter
from html import escape

from skewgate.report.baseline import compare, follow
from skewgate.report.board_map import board_map
from skewgate.report.causes import UNVERIFIED, by_kicad, capped, causes, headline
from skewgate.report.diff import diff_reports
from skewgate.report.methods import METHODS
from skewgate.report.model import Finding, Report, Severity
from skewgate.report.names import axes_line, in_file_words, place
from skewgate.report.write import device_parts, margin_line, sort_findings, used

type Triage = dict[tuple[str, str], str]

_CSS = """
body{font:14px/1.45 system-ui,sans-serif;margin:2rem auto;max-width:72rem;padding:0 1rem;color:#1b1f24}
h1{font-size:1.4rem;margin:0}h2{font-size:1.1rem;margin-top:2rem;border-bottom:1px solid #d0d7de}
.banner{background:#fff8c5;border:1px solid #d4a72c;padding:.5rem .75rem;margin:1rem 0}
table{border-collapse:collapse;width:100%;margin:.5rem 0}th,td{border:1px solid #d0d7de;padding:.25rem .5rem;
text-align:left;vertical-align:top}th{background:#f6f8fa}td.n{text-align:right;font-variant-numeric:tabular-nums}
.error{color:#cf222e;font-weight:600}.new{color:#8250df;font-weight:600}.false,.untriaged{color:#cf222e}.warning{color:#9a6700;font-weight:600}.info{color:#0969da}
ul{margin:.25rem 0}code{background:#f6f8fa;padding:0 .2rem}
.maps{display:grid;grid-template-columns:repeat(auto-fill,minmax(20rem,1fr));gap:1rem}.maps figure{margin:0}
.maps svg{box-sizing:border-box;width:100%;max-height:24rem;border:1px solid #d0d7de}
.maps svg *{vector-effect:non-scaling-stroke}
.maps .board{fill:#f6f8fa;stroke:#8c959f}.maps .part{fill:#0969da;fill-opacity:.2;stroke:#0969da}
.maps .bar{stroke:#1b1f24;stroke-width:3}.maps .error rect{fill:#cf222e;fill-opacity:.75}
.maps circle{fill:#fff;fill-opacity:.4;stroke-width:1.5}.maps .warning circle{stroke:#9a6700}
.maps .info circle{stroke:#0969da}tr:target{background:#fff8c5}
""".strip()


def _e(text: object) -> str:
    return escape(str(text), quote=True)


def _num(value: float | None) -> str:
    return "-" if value is None else f"{value:g}"


def _loc(f: Finding, report: Report) -> str:
    if f.x is None or f.y is None:
        return _e(f.layer or "-")
    return _e(f"({place(report, f.x, f.y)})" + (f" {f.layer}" if f.layer else ""))


def _margins(report: Report) -> list[str]:
    """A row per group and check: a column per check would be empty for the most part (phase-64/02)."""
    rows: list[list[str]] = []
    for m in report.margins:
        text = f'<span class="error">{_e(used(m))}</span>' if m.room < 0 else _e(used(m))
        rows.append([_e(m.group), _e(m.rule_id), text, _e(m.net)])
    out = ["<h2>Limits per group</h2>", "<p>The worst value of each group against each of its limits.</p>"]
    return [*out, *_table(["group", "check", "worst value", "where"], rows)]


def _table(
    head: list[str], rows: list[list[str]], numeric: set[int] | None = None, ids: list[str] | None = None
) -> list[str]:
    numeric = numeric or set()
    out = ["<table>", "<tr>" + "".join(f"<th>{_e(h)}</th>" for h in head) + "</tr>"]
    for k, row in enumerate(rows):
        cells = "".join(f'<td class="n">{c}</td>' if i in numeric else f"<td>{c}</td>" for i, c in enumerate(row))
        out.append(f'<tr id="{ids[k]}">{cells}</tr>' if ids else f"<tr>{cells}</tr>")
    out.append("</table>")
    return out


def _verdict(f: Finding, triage: Triage) -> str:
    if by_kicad(f.rule_id):
        return "-"  # KiCad DRC findings are not triaged (D-086)
    v = triage.get((f.rule_id, f.subject), "untriaged")
    return f'<span class="{v}">{_e(v)}</span>'


def render_html(report: Report, triage: Triage | None = None, previous: Report | None = None) -> str:
    """The report; with a triage file each finding shows its verdict, with an earlier run whether
    it is new or changed (D-099)."""
    keys = [(f.rule_id, f.subject) for f in report.findings]
    review: list[str] = []
    if triage is not None:
        triage = follow(triage, [k for k in keys if not by_kicad(k[0])])
        result = compare(keys, triage)
        summary = ", ".join(f"{k} {result.counts[k]}" for k in sorted(result.counts)) or "no findings"
        state = "OK" if result.ok else f"FAIL ({len(result.problems)} problem(s))"
        review.append(f"<li>baseline: {_e(summary)}; {_e(state)}</li>")
        review += [f"<li>{_e(p)}</li>" for p in result.problems if p.startswith("missed:")]
    mark: dict[int, str] = {}
    if previous is not None:
        d = diff_reports(previous, report)
        mark = {id(f): "new" for f in d.new} | {id(n): "changed" for _, n in d.changed}
        c = d.counts()
        review.append(
            f"<li>against <code>{_e(previous.board)}</code> (earlier run): "
            f"{c['new']} new, {c['gone']} gone, {c['changed']} changed, {c['same']} same</li>"
        )
        review += [f"<li>gone: {_e(f.rule_id)} {_e(f.subject)}</li>" for f in d.gone]
    title = f"skewgate report: {report.board}"
    out = [
        "<!DOCTYPE html>",
        '<html lang="en">',
        '<head><meta charset="utf-8">',
        f"<title>{_e(title)}</title>",
        f"<style>{_CSS}</style></head>",
        "<body>",
        f"<h1>{_e(title)}</h1>",
        f'<p class="banner">skewgate {_e(report.tool_version)}: screening against the limits in the constraints, '
        "not sign-off. Each finding names the measured value, the limit and the source of the limit.</p>",
        "<ul>",
        f"<li>board: <code>{_e(report.board)}</code></li>",
        f"<li>tiers: {_e(', '.join(map(str, report.tiers)))}</li>",
        f"<li>constraints: <code>{_e(report.constraints or 'none')}</code>"
        + (f" (sha256 {_e(report.constraints_sha256[:12])})" if report.constraints_sha256 else "")
        + "</li>",
        *(
            f"<li>{_e(who)}: "
            + ", ".join(f'<span class="{s.value}">{n} {s.value}</span>' for s, n in row.items())
            + "</li>"
            for who, row in headline(report.findings)
        ),
        *(f"<li><strong>MISSING: {_e(m)}</strong></li>" for m in report.missing_input),
        *review,
        "</ul>",
    ]
    notes = [*report.notes, *axes_line(report), *(r.note for r in report.checks if r.note), *margin_line(report)]
    if notes:
        out += ["<h2>Notes</h2>", "<ul>", *(f"<li>{_e(n)}</li>" for n in notes), "</ul>"]
    if report.devices:
        out += ["<h2>Per device</h2>", "<p>From what t1.skew measured to each device; no extra check.</p>"]
        head = ["device", "groups", "worst address/command skew", "clock minus DQS lag", "findings"]
        out += _table(head, [[_e(c) for c in device_parts(d)] for d in report.devices], {1, 4})
    if report.margins:
        out += _margins(report)
    if report.findings:
        out += ["<h2>Findings by cause</h2>", "<ul>"]
        for cause in causes(report.findings, report.unverified):
            level = cause.severity.value
            out.append(f'<li><span class="{level}">{level}</span> {_e(cause.text())}</li>')
        out.append("</ul>")
    row_ids = {id(f): f"f{i}" for i, f in enumerate(sort_findings(list(report.findings)), start=1)}
    out += board_map(report, row_ids)
    by_rule: dict[str, list[Finding]] = {}
    for f in sort_findings(list(report.findings)):
        by_rule.setdefault(f.rule_id, []).append(f)
    out.append("<h2>Findings by rule</h2>")
    if not by_rule:
        out.append("<p>No findings.</p>")
    for rule_id in sorted(by_rule, key=lambda r: (by_kicad(r), r)):
        items = by_rule[rule_id]
        sev = Counter(f.severity for f in items)
        counts = (f"{sev[s]}{' or more' if capped(rule_id, sev[s]) else ''} {s.value}" for s in Severity if sev[s])
        out.append(f"<h3>{_e(rule_id)} ({', '.join(counts)})</h3>")
        rows = [
            [
                *([_verdict(f, triage)] if triage is not None else []),
                *([f'<span class="new">{mark[id(f)]}</span>' if id(f) in mark else ""] if previous is not None else []),
                f'<span class="{f.severity.value}">{_e(f.severity.value)}</span>',
                _e(f.subject),
                _loc(f, report),
                _e(_num(f.measured)),
                _e(_num(f.limit)),
                _e(f.unit or ""),
                _e(f.method or ""),
                _e(f.source) + (f" ({UNVERIFIED})" if f.source in report.unverified else ""),
                _e(f.message),
            ]
            for f in items
        ]
        lead = [*(["verdict"] if triage is not None else []), *(["change"] if previous is not None else [])]
        head = [
            *lead,
            "severity",
            "net / refdes",
            "location",
            "measured",
            "limit",
            "unit",
            "method",
            "source",
            "message",
        ]
        out += _table(head, rows, {3 + len(lead), 4 + len(lead)}, [row_ids[id(f)] for f in items])
    out.append("<h2>Checks</h2>")
    checks = sorted(report.checks, key=lambda c: (c.tier, c.rule_id))
    rows = [[_e(c.rule_id), _e(c.tier), _e(c.status), _e(c.findings), _e(c.reason or "")] for c in checks]
    out += _table(["check", "tier", "status", "findings", "reason"], rows, {1, 3})
    if report.not_checked:
        out += ["<h2>Not checked</h2>", "<p>Screening covers only what the checks above measured.</p>", "<ul>"]
        out += [*(f"<li>{_e(g)}</li>" for g in report.not_checked), "</ul>"]
    sources = sorted({f.source for f in report.findings})
    if sources:
        out += ["<h2>Sources of the limits</h2>", "<ul>", *(f"<li>{_e(s)}</li>" for s in sources), "</ul>"]
    used = sorted({f.method for f in report.findings if f.method})
    if used:
        rows = [f"<li>{_e(m)}: {_e(METHODS.get(m, 'not in this version of skewgate'))}</li>" for m in used]
        out += ["<h2>Measurement methods</h2>", "<ul>", *rows, "</ul>"]
    out += ["</body>", "</html>"]
    return in_file_words(report, "\n".join(out) + "\n", markup=True)
