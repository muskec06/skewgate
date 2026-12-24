# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Nets that KiCad makes for pins the schematic leaves open."""

from __future__ import annotations

import re
from collections import Counter

from skewgate.board.model import Board

# KiCad 6 and later: unconnected-(U1-IO_25_13-PadK3); 5 and before: Net-(U1-PadK3)
_MADE = re.compile(r"(?:.*/)?(?:unconnected|Net)-\(")


def open_pin_nets(board: Board) -> set[str]:
    """Nets with one pad and a name that KiCad gave it. A net with one pad and a name of its own is not one of them:
    somebody meant it to go somewhere (D-222)."""
    pads = Counter(p.net for p in board.pads if p.net)
    return {net for net, n in pads.items() if n == 1 and _MADE.match(net)}
