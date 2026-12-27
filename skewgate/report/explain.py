# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""`skewgate explain <rule-id>`: what a check measures and reads, and when it is skipped
(phase-21/02, D-114). The "measures / against / limits of the model" text is docs/rules.md;
this table adds the methods (D-111), the constraint fields read and the skip reasons.
"""

from __future__ import annotations

from dataclasses import dataclass

from skewgate.report import methods as m
from skewgate.report.methods import METHODS


@dataclass(frozen=True)
class Explanation:
    tier: int
    summary: str
    methods: tuple[str, ...]
    reads: tuple[str, ...]  # constraints fields (docs/constraints.md); empty: board only
    skipped_when: tuple[str, ...]
    docs: str
    check: str | None = None  # the registered check that emits this rule id, when it differs


_FPGA = ("fpga[].package_delays", "fpga[].die_length_ps_per_mm")

EXPLAIN: dict[str, Explanation] = {
    "kicad.drc": Explanation(
        2,
        "KiCad's own DRC on the board file, run as kicad-cli (subprocess)",
        (m.KICAD_DRC,),
        (),
        ("kicad-cli not found", "board was not read from a file"),
        "docs/rules.md",
    ),
    "t1.back_drill": Explanation(
        1,
        "back drills that cut a layer where a track or pad of the net joins the via or pad",
        (m.CUT_LAYER,),
        (),
        (),
        "docs/rules.md",
    ),
    "t1.open_net": Explanation(
        1,
        "nets whose pads fall into more than one connected copper island",
        (m.CONNECTIVITY,),
        (),
        (),
        "docs/rules.md",
    ),
    "t1.short": Explanation(
        1,
        "tracks, vias and pads of two nets that touch or overlap on a layer; no clearances, no fills",
        (m.COPPER_OVERLAP,),
        (),
        (),
        "docs/rules.md",
    ),
    "t1.stale_fill": Explanation(
        1,
        "copper of one net inside the zone fill of another: the fills are older than the routing",
        (m.IN_FOREIGN_FILL,),
        (),
        ("no zone fills in the board file",),
        "docs/rules.md",
    ),
    "t1.skew": Explanation(
        1,
        "delay spread in a group, or each member's offset from relative_to; length for a limit given as a length",
        (m.ROUTED_DELAY, m.ROUTED_LENGTH),
        (
            "groups[].nets",
            "groups[].relative_to",
            "groups[].max_skew",
            "groups[].min_skew",
            "endpoints",
            "solder_mask",
            *_FPGA,
        ),
        ("no delay groups in constraints", "stackup lacks thickness or epsilon_r for a net"),
        "docs/rules.md",
    ),
    "t1.pair_skew": Explanation(
        1,
        "P to N delay difference of a pair group (_P/_N, _T/_C or +/- names)",
        (m.ROUTED_DELAY,),
        ("groups[].pairs", "groups[].max_pair_skew", "endpoints", "solder_mask", *_FPGA),
        ("no delay groups in constraints",),
        "docs/rules.md",
        check="t1.skew",
    ),
    "t1.clock_lag": Explanation(
        1,
        "CK/CK# delay minus a strobe pair's delay at the same DRAM, against a window (write leveling); length likewise",
        (m.ROUTED_DELAY, m.ROUTED_LENGTH),
        ("groups[].clock", "groups[].min_clock_lag", "groups[].max_clock_lag", "endpoints", "solder_mask", *_FPGA),
        ("no delay groups in constraints", "group clock not on the board"),
        "docs/rules.md",
        check="t1.skew",
    ),
    "t1.delay_range": Explanation(
        1,
        "routed delay of each group net against a minimum and maximum",
        (m.ROUTED_DELAY,),
        ("groups[].min_delay", "groups[].max_delay", "endpoints", "solder_mask", *_FPGA),
        ("no group has min_delay or max_delay",),
        "docs/rules.md",
    ),
    "t1.parallel_spacing": Explanation(
        1,
        "gap of parallel runs of different nets on one layer",
        (m.SEGMENT_GAP,),
        ("spacing[].nets", "spacing[].min_gap", "spacing[].gap_factor", "spacing[].min_run"),
        ("no spacing rules in constraints",),
        "docs/rules.md",
    ),
    "t2.layer_role": Explanation(
        2,
        "tracks of other nets on a layer declared as plane",
        (m.LAYER_ROLE,),
        ("layers[].role", "layers[].nets", "layers[].max_escape"),
        ("no plane layers in constraints",),
        "docs/rules.md",
    ),
    "t2.reference_plane": Explanation(
        2,
        "longest piece of group track without copper of the reference net above or below",
        (m.ZONE_UNDER_TRACK,),
        ("groups[].reference",),
        ("no group names a reference",),
        "docs/rules.md",
    ),
    "t2.return_via": Explanation(
        2,
        "distance from a reference-plane-changing via to the nearest shared return via",
        (m.RETURN_VIA,),
        ("groups[].max_return_via", "groups[].reference"),
        ("no group has max_return_via",),
        "docs/rules.md",
    ),
    "t2.via_stub": Explanation(
        2,
        "unused via barrel below the last layer a group net uses",
        (m.VIA_STUB,),
        ("groups[].max_stub",),
        ("no group has max_stub",),
        "docs/rules.md",
    ),
    "t2.track_stub": Explanation(
        2,
        "tracks of group nets that lead nowhere",
        (m.TRACK_STUB,),
        ("groups[].nets",),
        ("no groups in constraints",),
        "docs/rules.md",
    ),
    "t2.crosstalk": Explanation(
        2,
        "coupled-noise screen of group nets against their neighbours",
        (m.SOLVER_2D_COUPLED, m.CROSSTALK_SCREEN),
        ("groups[].rise_time", "groups[].max_crosstalk", "solder_mask"),
        ("no group has rise_time (needs a cited edge rate, docs/constraints.md)",),
        "docs/rules.md",
    ),
    "t2.decoupling": Explanation(
        2,
        "capacitor count and distance per device power net",
        (m.DECOUPLING_COUNT, m.DECOUPLING_DISTANCE),
        (
            "decoupling[].device",
            "decoupling[].nets",
            "decoupling[].ground",
            "decoupling[].value",
            "decoupling[].min_count",
            "decoupling[].max_distance",
        ),
        ("no decoupling rules in the constraints",),
        "docs/rules.md",
    ),
    "t2.fpga_pins": Explanation(
        2,
        "XDC or LPF pins and I/O standards against the board's nets, banks and clock-capable pins",
        (m.XDC_PINS,),
        (
            "fpga[].refdes",
            "fpga[].xdc",
            "fpga[].lpf",
            "fpga[].pinout",
            "fpga[].family",
            "fpga[].net_voltages",
            "io_standards",
        ),
        (
            "no fpga entry in the constraints",
            "no fpga entry names an xdc or lpf file",
            "unknown family (include its pack)",
            "no footprint with the fpga refdes on the board",
            "the xdc or lpf file cannot be read",
        ),
        "docs/rules.md",
    ),
    "t2.impedance": Explanation(
        2,
        "solved Z0 of traces and Zdiff of pairs against the targets, one finding per cross-section",
        (m.SOLVER_2D, m.SOLVER_2D_COUPLED),
        ("impedance[]", "t3.openems", "t3.max_sections"),
        ("no impedance target in constraints", "no impedance target applies to a routed group net", "a solve failed"),
        "docs/t3.md",
    ),
    "t3.field_solve": Explanation(
        3,
        "via-stub resonance; with `t3.openems` the worst outer-layer traces by openEMS",
        (m.STUB_RESONANCE, m.OPENEMS),
        (
            "groups[].max_stub",
            "impedance[]",
            "t3.openems",
            "t3.max_sections",
            "t3.max_minutes",
            "t3.f_max_ghz",
            "t3.workers",
        ),
        ("no via stub over a limit and no openEMS section", "no dielectric constant for the layers", "a solve failed"),
        "docs/t3.md",
    ),
}


def lines(rule_id: str) -> list[str]:
    """Text for `skewgate explain RULE`; KeyError for an unknown rule id."""
    e = EXPLAIN[rule_id]
    out = [f"{rule_id} (tier {e.tier}): {e.summary}"]
    if e.check:
        out.append(f"  emitted by check: {e.check}")
    out.append("  measured by:")
    out += [f"    {k}: {METHODS[k]}" for k in e.methods]
    out.append("  reads from constraints: " + (", ".join(e.reads) if e.reads else "nothing (board file only)"))
    if e.skipped_when:
        out.append("  skipped when:")
        out += [f"    {s}" for s in e.skipped_when]
    else:
        out.append("  skipped when: never (runs on every board)")
    out.append(f"  more: {e.docs}, docs/constraints.md; screening, not sign-off")
    return out


def index() -> list[str]:
    return [
        f"{rule_id:<20} T{e.tier}  {e.summary}"
        for rule_id, e in sorted(EXPLAIN.items(), key=lambda kv: (kv[1].tier, kv[0]))
    ]
