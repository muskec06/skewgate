# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""`skewgate constraints init`: a constraints.yaml skeleton from the board (phase-21/01, D-113).

What it decides from the board model alone:
- memory pack (ddr3 or ddr4) and its net-name prefix: the prefix with the most nets that fit the
  pack's DQ lane pattern (at least MIN_DQ); ddr4 when nets of that prefix include BG<n> or ACT;
- FPGA family: a footprint whose value or library id names a part in FAMILIES (Artix-7 XC7A...,
  Lattice ECP5 LFE5U/ECP5U); its family pack where one exists, and its vendor's memory pack in
  place of the generic one (ECP5: ecp5-ddr3 for ddr3) unless --pack forces one (D-121);
- endpoints: the two footprints with the most pads on the pack's lane nets (FPGA first);
- layer roles: an inner layer is a plane where one net's zones cover at least PLANE_COVER of the
  copper's bounding box; "mixed" when PLANE_FOREIGN+1..MAX_FOREIGN other nets have tracks on it.
Everything it guesses is written with `verified: false` and an init source; limits come only from
the packs, which cite their documents. What it cannot decide is returned as notes.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from skewgate.board.model import Board, Point
from skewgate.constraints.packs import derive_groups, find_pack, load_pack, match_net

MIN_DQ = 8
LEFT_SHOWN = 8  # nets named in the "fit no pattern" note
PLANE_COVER = 0.5
NET_COVER = 0.01  # nets whose zones cover less of the board are not listed as plane nets
MAX_FOREIGN = 20
PLANE_FOREIGN = 3  # up to this many other nets' tracks: still a plane (t2.layer_role reports them)
MEMORY_PACKS = ("ddr3", "ddr4", "ecp5-ddr3")


@dataclass(frozen=True)
class Family:
    """An FPGA family init recognises from a footprint (D-121)."""

    label: str
    part: re.Pattern[str]  # searched in footprint value + library id
    pack: str | None  # family pack (io_standards for t2.fpga_pins); None: none yet
    memory: dict[str, str]  # generic memory pack -> this vendor's pack, where one exists
    pin_files: str = "xdc"  # what t2.fpga_pins still needs from the user (named in init's note)


FAMILIES = {
    "artix7": Family("Xilinx Artix-7", re.compile(r"XC7A\d", re.IGNORECASE), "artix7", {}),
    "ecp5": Family(
        "Lattice ECP5", re.compile(r"(?:LFE5|ECP5)U", re.IGNORECASE), "ecp5", {"ddr3": "ecp5-ddr3"}, "lpf and pinout"
    ),
}
IGNORED_NETS = {"", "NC"}


@dataclass
class InitResult:
    text: str
    packs: list[str] = field(default_factory=list[str])
    notes: list[str] = field(default_factory=list[str])


def _area(pts: tuple[Point, ...]) -> float:
    return abs(sum(a.x * b.y - b.x * a.y for a, b in zip(pts, (*pts[1:], pts[0]), strict=True))) / 2


def _box(board: Board) -> float:
    xs = [p.position.x for p in board.pads] + [s.start.x for s in board.segments] + [s.end.x for s in board.segments]
    ys = [p.position.y for p in board.pads] + [s.start.y for s in board.segments] + [s.end.y for s in board.segments]
    return (max(xs) - min(xs)) * (max(ys) - min(ys)) if xs and ys else 0.0


def layer_roles(board: Board) -> list[tuple[str, str, list[str]]]:
    """(layer, role, plane nets) for inner layers that are planes or mixed."""
    box = _box(board)
    if box <= 0:
        return []
    cover: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for z in board.zones:
        for layer in z.layers:
            cover[layer][z.net or ""] += _area(z.outline) / box
    tracks: dict[str, set[str]] = defaultdict(set)
    for s in board.segments:
        if s.net:
            tracks[s.layer].add(s.net)
    out: list[tuple[str, str, list[str]]] = []
    for layer in board.copper_layers[1:-1]:
        nets = {n: c for n, c in cover.get(layer, {}).items() if n not in IGNORED_NETS}
        if not nets or max(nets.values()) < PLANE_COVER:
            continue
        plane = sorted(n for n, c in nets.items() if c >= NET_COVER)
        foreign = tracks.get(layer, set()) - set(plane)
        if len(foreign) > MAX_FOREIGN:
            continue
        out.append((layer, "mixed" if len(foreign) > PLANE_FOREIGN else "plane", plane))
    return out


def _dq_prefixes(pack: str, nets: list[str]) -> Counter[str]:
    p = load_pack(find_pack(pack))
    rx = re.compile(p.derive[0].members[0].regex)
    out: Counter[str] = Counter()
    for n in nets:
        hit = match_net(rx, n)
        if hit:
            out[hit[1]] += 1
    return out


def memory_pack(nets: list[str], forced: str | None = None) -> tuple[str, str] | None:
    """(pack, prefix) of the memory bus, or None when no prefix has MIN_DQ DQ nets."""
    counts = _dq_prefixes(forced or "ddr3", nets)
    if not counts:
        return None
    prefix, n = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[0]
    if n < MIN_DQ:
        return None
    if forced:
        return forced, prefix
    ddr4 = re.compile(re.escape(prefix) + r"(?:~\{)?(?:BG\d|ACT(?:_N)?)\}?.*")
    return ("ddr4" if any(ddr4.fullmatch(x) for x in nets) else "ddr3"), prefix


def _lane_nets(pack: str, prefix: str, nets: list[str]) -> set[str]:
    p = load_pack(find_pack(pack))
    out: set[str] = set()
    for d in p.derive:
        groups, _ = derive_groups(p, d, nets, prefix)
        out |= {n for g in groups for n in g.nets}
    return out


def _glob(name: str) -> str:
    """A net name as a glob that matches only itself."""
    return re.sub(r"([*?\[])", r"[\1]", name)


def _q(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def build(board: Board, board_name: str, packs: tuple[str, ...] = ()) -> InitResult:
    nets = sorted(n.name for n in board.nets)
    notes: list[str] = []
    forced = next((p for p in packs if p in MEMORY_PACKS), None)
    mem = memory_pack(nets, forced)
    fpga = next(
        ((fam, fp) for fp in board.footprints for fam, f in FAMILIES.items() if f.part.search(fp.value + fp.lib_id)),
        None,
    )
    family = FAMILIES[fpga[0]] if fpga else None
    kind = "T2"  # memory type for the T2 group name
    if mem:
        kind = f"{mem[0].split('-')[-1].upper()}_T2"
        vendor = family.memory.get(mem[0]) if family and not forced else None
        if vendor and fpga and family:
            notes.append(
                f"memory pack {vendor}: {family.label} {fpga[1].refdes} found ({mem[0]} holds other vendors' values)"
            )
            mem = (vendor, mem[1])
    includes: list[str] = []
    if mem:
        includes.append(mem[0])
    else:
        notes.append(f"no memory pack: fewer than {MIN_DQ} nets fit the DQ<n> lane pattern; write groups by hand")
    if fpga and family and family.pack:
        includes.append(family.pack)
    elif fpga and family:
        notes.append(
            f"fpga {fpga[1].refdes}: no {family.label} family pack (I/O standards) yet; t2.fpga_pins needs one"
        )
    else:
        known = ", ".join(f.label for f in FAMILIES.values())
        notes.append(f"no FPGA family pack: no footprint names a known part ({known}); add an fpga entry by hand")
    includes += [p for p in packs if p not in includes]
    src = f"{{document: {_q(board_name)}, revision: skewgate constraints init, section: "
    lines = [
        f"# Generated by `skewgate constraints init` from {board_name}: a starting point, not a review.",
        "# Values guessed from the board carry verified: false; limits come only from the included packs.",
        "version: 1",
        f"board: {{name: {_q(Path(board_name).stem)}}}",
    ]
    if includes:
        lines.append(f"includes: [{', '.join(includes)}]")
    lane: set[str] = set()
    if mem:
        lines.append(f"prefixes: {{{mem[0]}: {_q(mem[1])}}}")
        lane = _lane_nets(mem[0], mem[1], nets)
        left = [n[len(mem[1]) :] for n in nets if mem[1] and n.startswith(mem[1]) and n not in lane]
        if left:
            shown = ", ".join(left[:LEFT_SHOWN]) + (
                f", +{len(left) - LEFT_SHOWN} more" if len(left) > LEFT_SHOWN else ""
            )
            notes.append(
                f"{len(left)} nets under prefix {mem[1]} fit no {mem[0]} pattern ({shown}); group them by hand"
            )
    pads = Counter(p.refdes for p in board.pads if p.net in lane)
    if len(pads) >= 2:
        first = fpga[1].refdes if fpga and fpga[1].refdes in pads else pads.most_common(1)[0][0]
        second = next(r for r, _ in sorted(pads.items(), key=lambda kv: (-kv[1], kv[0])) if r != first)
        lines.append(f'endpoints: {{"*": [{first}, {second}]}}')
    elif mem:
        notes.append("endpoints: lane nets reach fewer than two footprints; set endpoints by hand")
    roles = layer_roles(board)
    if roles:
        lines += ["", "layers:"]
        for name, role, plane in roles:
            section = _q(f"zones per layer, {role} (guess: check)")
            lines.append(
                f"  - {{name: {name}, role: {role}, nets: [{', '.join(_q(n) for n in plane)}], "
                f"verified: false, source: {src}{section}}}}}"
            )
        mixed = [name for name, role, _ in roles if role == "mixed"]
        if mixed:
            notes.append(f"layers {', '.join(mixed)}: plane with other nets' tracks, written as mixed")
    else:
        notes.append("no plane layer found from zones; t2.layer_role and t2.reference_plane will skip")
    gnd = next((p for _, role, plane in roles if role == "plane" for p in plane if "GND" in p.upper()), None)
    if lane and gnd:
        name = kind
        lines += [
            "",
            "groups:",
            f"  - name: {name}",
            f"    nets: [{', '.join(_q(_glob(n)) for n in sorted(lane))}]",
            f"    reference: [{_q(gnd)}]",
            "    verified: false",
            f"    source: {src}{_q('lane nets over the largest ground plane (guess: check)')}}}",
        ]
        notes.append(f"group {name}: no max_stub or max_crosstalk (need a cited value); t2.via_stub may skip")
    if fpga and family and family.pack:
        fp = fpga[1]
        lines += [
            "",
            "fpga:",
            "  - name: FPGA",
            f"    refdes: {fp.refdes}",
            f"    family: {fpga[0]}",
            "    verified: false",
            f"    source: {src}{_q(f'footprint {fp.refdes} value {fp.value}')}}}",
        ]
        notes.append(
            f"fpga {fp.refdes}: no package_delays or {family.pin_files}; "
            "add them for t1.skew die delay and t2.fpga_pins"
        )
    return InitResult("\n".join(lines) + "\n", includes, notes)
