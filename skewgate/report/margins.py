# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""How close a group is to a limit: its worst value, over the limit or not (D-273)."""

from __future__ import annotations

from collections.abc import Sequence

from skewgate.report.model import Margin


def up_to(rule: str, group: str, rows: Sequence[tuple[float, str]], limit: float, unit: str) -> Margin:
    """The largest of (value, net) against a limit that counts from zero."""
    worst, net = max(rows, key=lambda r: r[0])
    return Margin(
        rule_id=rule,
        group=group,
        net=net,
        measured=round(worst, 3),
        limit=round(limit, 3),
        unit=unit,
        room=round(limit - worst, 3),
        share=round(worst / limit, 4) if limit > 0 else None,
    )


def between(
    rule: str, group: str, rows: Sequence[tuple[float, str]], lo: float | None, hi: float | None, unit: str
) -> Margin:
    """The one of (value, net) with the least room to a lower or an upper limit; a window has no share."""

    def room(value: float) -> tuple[float, float]:
        ends = [(value - lo, lo)] if lo is not None else []
        return min(ends + ([(hi - value, hi)] if hi is not None else []))

    left, limit, value, net = min((*room(v), v, n) for v, n in rows)
    return Margin(
        rule_id=rule,
        group=group,
        net=net,
        measured=round(value, 3),
        limit=round(limit, 3),
        unit=unit,
        room=round(left, 3),
    )
