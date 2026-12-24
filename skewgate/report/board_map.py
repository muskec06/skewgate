# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Where the findings lie: one small inline SVG per layer for report.html (phase-44/02).

Marks only, no copper. Every layer shows the same part of the board, the one with findings; the first picture shows
where that part lies on the board (the extent of its pads and tracks). Coordinates are KiCad's, y down. Findings of
KiCad's DRC are left out, KiCad shows those itself.
"""

from __future__ import annotations

import re
from html import escape

from skewgate.report.model import Finding, Report, Severity

type Box = tuple[float, float, float, float]  # x0, y0, x1, y1

MARK = 0.009  # half size of a mark, share of the longer side shown
MARGIN_MM = 2.0  # around the findings
STEPS = (1, 2, 5, 10, 20, 50, 100, 200)  # mm, lengths of the scale bar


def _layer_key(layer: str) -> tuple[int, int, str]:
    inner = re.fullmatch(r"In(\d+)\.Cu", layer)
    if inner:
        return 1, int(inner[1]), layer
    return {"F.Cu": 0, "B.Cu": 2}.get(layer, 3), 0, layer


def _mark(f: Finding, row: str, size: float) -> str:
    x, y = f.x or 0.0, f.y or 0.0
    if f.severity is Severity.ERROR:
        shape = f'<rect x="{x - size:.2f}" y="{y - size:.2f}" width="{2 * size:.2f}" height="{2 * size:.2f}"/>'
    else:
        shape = f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{size:.2f}"/>'
    measured = "" if f.measured is None else f" {f.measured:g} {f.unit or ''}".rstrip()
    title = escape(f"{f.severity.value} {f.rule_id} {f.subject}{measured}", quote=True)
    return f'<a href="#{row}" class="{f.severity.value}"><title>{title}</title>{shape}</a>'


def _rect(name: str, box: Box) -> str:
    x0, y0, x1, y1 = box
    return f'<rect class="{name}" x="{x0:.2f}" y="{y0:.2f}" width="{x1 - x0:.2f}" height="{y1 - y0:.2f}"/>'


def _figure(name: str, text: str, box: Box, shapes: list[str]) -> list[str]:
    x0, y0, x1, y1 = box
    edge = 0.01 * max(x1 - x0, y1 - y0)
    view = f"{x0 - edge:.2f} {y0 - edge:.2f} {x1 - x0 + 2 * edge:.2f} {y1 - y0 + 2 * edge:.2f}"
    return [
        f"<figure><figcaption>{name}: {text}</figcaption>",
        f'<svg viewBox="{view}" role="img" aria-label="{name}, {text}">',
        *shapes,
        "</svg></figure>",
    ]


def board_map(report: Report, rows: dict[int, str]) -> list[str]:
    """HTML lines; `rows` maps id(finding) to the id of its table row."""
    own = [f for f in report.findings if not f.rule_id.startswith("kicad.")]
    placed = [f for f in own if f.x is not None and f.y is not None]
    if report.extent is None or not placed:
        return []
    board = report.extent
    xs, ys = [f.x or 0.0 for f in placed], [f.y or 0.0 for f in placed]
    margin = max(MARGIN_MM, 0.05 * (max(xs) - min(xs)), 0.05 * (max(ys) - min(ys)))
    view = (min(xs) - margin, min(ys) - margin, max(xs) + margin, max(ys) + margin)
    side = max(view[2] - view[0], view[3] - view[1])
    bar = max((s for s in STEPS if s <= side / 3), default=STEPS[0])
    by_layer: dict[str, list[Finding]] = {}
    for f in placed:
        by_layer.setdefault(f.layer or "no layer", []).append(f)
    text = f"One mark per finding: square error, circle warning or info; a click goes to its row. The bar is {bar} mm."
    left = len(own) - len(placed)
    if left:
        text += f" {left} finding{'' if left == 1 else 's'} without a place."
    if len(own) < len(report.findings):
        text += f" Not drawn: {len(report.findings) - len(own)} of KiCad's DRC."
    where = f"x {view[0]:.1f} to {view[2]:.1f}, y {view[1]:.1f} to {view[3]:.1f} mm"
    out = ["<h2>Where the findings lie</h2>", f"<p>{text}</p>", '<div class="maps">']
    out += _figure("the part of the board shown", where, board, [_rect("board", board), _rect("part", view)])
    for layer in sorted(by_layer, key=_layer_key):
        found = sorted(by_layer[layer], key=lambda f: -f.severity.rank)  # errors drawn last, on top
        x, y = view[0] + MARK * side, view[3] - MARK * side
        marks = [_rect("board", board), *(_mark(f, rows[id(f)], MARK * side) for f in found)]
        marks.append(f'<path class="bar" d="M{x:.2f} {y:.2f}h{bar}"/>')
        out += _figure(escape(layer), f"{len(found)} finding{'' if len(found) == 1 else 's'}", view, marks)
    out.append("</div>")
    return out
