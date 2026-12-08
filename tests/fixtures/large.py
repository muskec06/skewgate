# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""A generated board with a given number of segments, for load-time budgets."""

from __future__ import annotations

from tests.fixtures.builder import BoardBuilder


def large_board(segments: int = 5000, nets: int = 100) -> BoardBuilder:
    """`nets` fully routed nets of parallel tracks, `segments` segments in total, 6 layers."""
    b = BoardBuilder(copper=6, planes=("In1.Cu", "In4.Cu"))
    per_net = max(1, segments // nets)
    layers = ("F.Cu", "In2.Cu", "In3.Cu", "B.Cu")
    for n in range(nets):
        net, y = f"N{n:03d}", n * 0.5
        b.pad("U1", str(n + 1), net, (0, y)).pad("U2", str(n + 1), net, (per_net * 1.0, y))
        layer = layers[n % len(layers)]
        b.track(net, [(float(i), y) for i in range(per_net + 1)], layer=layer)
        if layer != "F.Cu":  # reach the F.Cu pads through vias at both ends
            b.via(net, (0, y)).via(net, (per_net * 1.0, y))
    b.zone("GND", "In1.Cu", [(-2, -2), (per_net + 2.0, -2), (per_net + 2.0, nets * 0.5 + 2), (-2, nets * 0.5 + 2)])
    return b
