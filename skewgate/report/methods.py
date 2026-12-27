# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""How a finding's value was measured (phase-20/02, D-111): a fixed vocabulary.

Every check sets Finding.method to one of these ids; docs/rules.md lists the same table.
"""

from __future__ import annotations

KICAD_DRC = "kicad-cli-drc"
CONNECTIVITY = "connectivity"
CUT_LAYER = "back-drilled-layer"
IN_FOREIGN_FILL = "in-foreign-fill"
COPPER_OVERLAP = "copper-overlap"
ROUTED_DELAY = "routed-delay"
ROUTED_LENGTH = "routed-length"
SEGMENT_GAP = "segment-gap"
LAYER_ROLE = "layer-role"
ZONE_UNDER_TRACK = "zone-under-track"
VIA_STUB = "via-stub-length"
TRACK_STUB = "track-stub-length"
CROSSTALK_SCREEN = "crosstalk-screen"
DECOUPLING_COUNT = "decoupling-count"
DECOUPLING_DISTANCE = "decoupling-distance"
XDC_PINS = "xdc-pins"
RETURN_VIA = "return-via-distance"
OPENEMS = "openems-fdtd"
SOLVER_2D = "2d-solver"
SOLVER_2D_COUPLED = "2d-solver-coupled"
STUB_RESONANCE = "stub-quarter-wave"

METHODS: dict[str, str] = {
    KICAD_DRC: "KiCad's own DRC, run as `kicad-cli pcb drc` (subprocess); value as KiCad reports it",
    CUT_LAYER: "copper layers that a back drill cuts while a track or pad of the net joins the barrel there",
    CONNECTIVITY: "pads, tracks, vias and zones joined by touching copper per net; open = more than one island",
    IN_FOREIGN_FILL: "tracks, arcs (points at most 0.1 mm apart), via and pad centres of other nets inside a zone fill",
    COPPER_OVERLAP: "how far tracks, arcs, vias and pads of two nets lie over each other on a layer; fills left out",
    ROUTED_DELAY: "routed length per layer x stackup delay per mm, plus via, die and package delay where given",
    ROUTED_LENGTH: "routed track plus via length, plus the pads' die length where the board stores it (D-294)",
    SEGMENT_GAP: "edge-to-edge gap of parallel track segments of two nets over the overlap length",
    LAYER_ROLE: "tracks found on a layer whose role in the constraints is plane",
    ZONE_UNDER_TRACK: "track points at most 0.1 mm apart tested against the reference nets' copper on adjacent layers: "
    "the fills in the board file, else zone outlines; longest gap",
    VIA_STUB: "via barrel length beyond the last copper layer the net uses at that via, up to the end of a back drill",
    TRACK_STUB: "track length from a free end back to the last pad, area, junction or via that leads on",
    CROSSTALK_SCREEN: "closed-form bound from gap, height and coupled length; calibrated on the 2D solve in range",
    DECOUPLING_COUNT: "capacitors (C*, power and ground pad) per device, each given to the nearest power pin",
    DECOUPLING_DISTANCE: "centre distance from a capacitor to the nearest rail pin of the device",
    XDC_PINS: "XDC or LPF ports matched by normalised name to nets on the FPGA pads; banks, clocks from pin functions",
    RETURN_VIA: "centre distance from a layer-change via to the nearest via of a shared reference net",
    OPENEMS: "openEMS FDTD line with lumped port and load; probes cut where the signal has settled (D-106)",
    SOLVER_2D: "own 2D electrostatic cross-section solve (single line)",
    SOLVER_2D_COUPLED: "own 2D electrostatic cross-section solve of coupled lines (even/odd modes)",
    STUB_RESONANCE: "quarter-wave resonance of the via stub length with the stackup's effective permittivity",
}
