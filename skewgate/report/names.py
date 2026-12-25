# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Copper layers in the words of the board file (D-263).

Checks and findings.json name copper layers as KiCad does; a file of another tool has its own names. The reports for
people replace them on the way out, so that findings of a board and of its export still compare."""

from __future__ import annotations

import re
from html import escape

from skewgate.report.model import Report

_LAYER = re.compile(r"(?<![\w.])(?:F|B|In\d+)\.Cu(?!\w)(?! = )")  # "In1.Cu = GND" is the note that explains them


def in_file_words(report: Report, text: str, markup: bool = False) -> str:
    """`text` with the layer names of the file that `report` is about; `markup`: the text is HTML."""
    names = {k: escape(v) for k, v in report.layer_names.items()} if markup else report.layer_names
    return _LAYER.sub(lambda m: names.get(m[0], m[0]), text) if names else text
