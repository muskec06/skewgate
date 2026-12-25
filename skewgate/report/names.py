# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Copper layers in the words of the board file (D-263), places in its coordinates (D-266), names as shown (D-269).

Checks and findings.json name copper layers as KiCad does; a file of another tool has its own names. The reports for
people replace them on the way out, so that findings of a board and of its export still compare."""

from __future__ import annotations

import re
from html import escape

from skewgate.board.model import FileAxes
from skewgate.board.net_names import shown
from skewgate.report.model import Report

_LAYER = re.compile(r"(?<![\w.])(?:F|B|In\d+)\.Cu(?!\w)(?! = )")  # "In1.Cu = GND" is the note that explains them

_PLACE = re.compile(r"\bat (-?\d+\.\d)/(-?\d+\.\d)(?!\d)")  # as the notes of the checks write one
_BRACES = re.compile(r"~?\{[a-z]+\}")
_DIGITS = {"in": 3, "mil": 0}


def place(report: Report, x: float, y: float) -> str:
    """The place of a finding, "x, y", as the file has it; other units than mm are named."""
    axes = report.file_axes
    if axes is None:
        return f"{x:g}, {y:g}"
    x, y = axes.place(x, y)
    return f"{x:g}, {y:g}{'' if axes.unit == 'mm' else ' ' + axes.unit}"


def area(report: Report, box: tuple[float, float, float, float]) -> str:
    axes = report.file_axes or FileAxes(unit="mm", mm_per_unit=1, y_up=False)
    (x0, ya), (x1, yb) = axes.place(*box[:2]), axes.place(*box[2:])
    n = _DIGITS.get(axes.unit, 1)
    return f"x {x0:.{n}f} to {x1:.{n}f}, y {min(ya, yb):.{n}f} to {max(ya, yb):.{n}f} {axes.unit}"


def axes_line(report: Report) -> list[str]:
    axes = report.file_axes
    return [f"places: in the coordinates of the file, y pointing up, {axes.unit}"] if axes else []


def _placed(report: Report, m: re.Match[str]) -> str:
    axes = report.file_axes
    if axes is None:
        return m[0]
    x, y = axes.place(float(m[1]), float(m[2]))
    digits = _DIGITS.get(axes.unit, 1)
    return f"at {x:.{digits}f}/{y:.{digits}f}{'' if axes.unit == 'mm' else ' ' + axes.unit}"


def in_file_words(report: Report, text: str, markup: bool = False) -> str:
    """`text` with the layer names and coordinates of the file that `report` is about, and names as KiCad shows them;
    `markup`: the text is HTML."""
    text = _BRACES.sub(lambda m: escape(shown(m[0])) if markup else shown(m[0]), text)
    text = _PLACE.sub(lambda m: _placed(report, m), text)
    names = {k: escape(v) for k, v in report.layer_names.items()} if markup else report.layer_names
    return _LAYER.sub(lambda m: names.get(m[0], m[0]), text) if names else text
