# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""`skewgate constraints init`: a constraints.yaml skeleton from the board (phase-21/01, D-113).

What it decides from the board model alone:
- memory pack (ddr3 or ddr4) and its net-name prefix: the prefix with the most nets that fit the
  pack's DQ lane pattern (at least MIN_DQ); ddr4 when nets of that prefix include BG<n> or ACT;
- FPGA family: a footprint whose value or library id names a part in FAMILIES (7 series XC7A...,
  Lattice ECP5 LFE5U/ECP5U); its family pack where one exists, and its vendor's memory pack in
  place of the generic one (ECP5: ecp5-ddr3 for ddr3) unless --pack forces one (D-121);
- endpoints: the two footprints with the most pads on the pack's lane nets (FPGA first);
- ranks: a third footprint with RANK_SHARE of that DRAM's lane pads whose own nets of a non-lane
  pack group (CS1, CKE1, ODT1, CK1) reach no first DRAM is a second rank: each such group is
  written per rank (`<name>` to the first DRAM, `<name>_R1` to the second, relative_to ...0 -> ...1)
  with the pack template's limits and source, and `endpoints` gets `"*_R1"` (D-130);
- fly-by: when lanes go to different DRAMs that all sit on the address/command bus, each further
  DRAM n gets `<name>_D<n>` copies of the non-lane groups and each lane is measured to its own
  DRAM (D-134);
- several buses / net ties: when a bus is on Zynq PS_DDR pins (pack zynq-ps-ddr3) or its trunk is
  cut by net-tie footprints, every bus gets its pack and prefix, lane groups their own DRAM, and
  each non-lane group `<name>_<refdes>` per DRAM on the chain nets reaching it (D-141);
- layer roles: an inner layer is a plane where the fills in the board file cover at least PLANE_COVER of the
  copper's bounding box (a file without fills: where the outlines of one net's zones do, as outlines of
  several nets may overlap); "mixed" when PLANE_FOREIGN+1..MAX_FOREIGN other nets have tracks on it.
Everything it guesses is written with `verified: false` and an init source; limits come only from
the packs, which cite their documents. What it cannot decide is returned as notes.
"""

from __future__ import annotations

import fnmatch
import math
import re
from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path

import yaml

from skewgate.board.delay import StackupDelays
from skewgate.board.model import Board, Footprint
from skewgate.constraints.balls import aliases, renamed
from skewgate.constraints.lanes import strobe_of
from skewgate.constraints.lpballs import lp_aliases, lpddr4s, lpddr5s, memories
from skewgate.constraints.model import constraints_from_data
from skewgate.constraints.packs import (
    bus_labels,
    data_is_d,
    derive_groups,
    find_pack,
    load_pack,
    match_net,
    own_base,
    resolve,
    shared_clock,
)
from skewgate.constraints.pairs import PAIR_SUFFIXES, complement, is_net_or_pair, pair_base, pair_names
from skewgate.constraints.schema import Group, Source, Topology
from skewgate.constraints.zynqps import on_processor

MIN_DQ = 8
MIN_ADDR = 10  # a DDR3 or DDR4 device has at least A0 to A13; a few may be named after their second function
LEFT_SHOWN = 8  # nets named in the "fit no pattern" note
PLANE_COVER = 0.5
NET_COVER = 0.01  # nets whose zones cover less of the board are not listed as plane nets
MAX_FOREIGN = 20
PLANE_FOREIGN = 3  # up to this many other nets' tracks: still a plane (t2.layer_role reports them)
PLANE_TRACKS = 0.003  # or up to this share of the board under them: 22 nets on a ground plane of one board had 0.0019,
# the layers written as mixed have 0.0038 to 0.030 (D-216)
DRAM_PADS = 200  # a part with more is no memory (LPDDR4: 200; the 315 balls of LPDDR5 are known)
RANK_SHARE = 0.9  # a second rank holds at least this share of the first DRAM's lane pads
PS_PACK = "zynq-ps-ddr3"  # a bus whose FPGA pads have PS_DDR pin functions (Zynq-7000 PS controller, D-141)
LP_PACK = "lpddr4"
LP_BITS = frozenset(range(6))  # CA0 to CA5
LP5_PACK = "lpddr5"
LP5_BITS = frozenset(range(7))  # CA0 to CA6, as on one half of a DDR5 RDIMM, which has no WCK
DDR5_PACK = "ddr5"
VERSAL_PACKS = (LP5_PACK, DDR5_PACK)  # limits from UG863
CA_PACKS = (LP_PACK, *VERSAL_PACKS)  # memories with CA<n> for addresses and commands
POLARFIRE = {"ddr3": "polarfire-ddr3", "ddr4": "polarfire-ddr4", LP_PACK: "polarfire-lpddr4"}
STM32MP2 = {k: f"stm32mp2-{k}" for k in ("ddr3", "ddr4", LP_PACK)}
STM32MP21 = {k: f"stm32mp21-{k}" for k in ("ddr3", "ddr4", LP_PACK)}
ST_PACKS = ("stm32mp1-ddr3", *STM32MP2.values(), *STM32MP21.values())
TI_DDR4 = "ti-am62x-ddr4"  # AM62x and AM64x: the same numbers in both guides
TI_PACKS = (TI_DDR4, "ti-am62x-lpddr4", "ti-am62a-lpddr4", "ti-am64x-lpddr4", "ti-j722s-lpddr4")
MAKER_PACKS = (
    *("altera-ddr3", "altera-ddr3-balanced", "efinix-lpddr4", "gowin-ddr3"),
    *POLARFIRE.values(),
    *ST_PACKS,
    *TI_PACKS,
)
MEMORY_PACKS = ("ddr3", "ddr4", "ecp5-ddr3", "ultrascale-ddr3", *CA_PACKS, PS_PACK, *MAKER_PACKS)
AMD_PACKS = ("ddr3", "ddr4", *CA_PACKS)  # taken for a controller of any maker that has no pack of its own


@dataclass(frozen=True)
class Family:
    """An FPGA or processor family init recognises from a footprint (D-121, D-293)."""

    label: str
    part: re.Pattern[str]  # searched in footprint value + library id
    pack: str | None  # family pack (io_standards for t2.fpga_pins); None: none yet
    memory: dict[str, str]  # generic memory pack -> this vendor's pack, where one exists
    pin_files: str = "xdc"  # what t2.fpga_pins still needs from the user (named in init's note)
    ps_pack: str | None = None  # the processor's memory controller, where its limits are not the logic's
    processor: bool = False  # no logic: memory limits alone

    @property
    def amd(self) -> bool:
        return self.label.startswith(("AMD", "Xilinx"))


FAMILIES = {
    "artix7": Family("Xilinx Artix-7", re.compile(r"X[ACQ]7A\d", re.IGNORECASE), "artix7", {}),
    "ecp5": Family(
        "Lattice ECP5", re.compile(r"(?:LFE5|ECP5)U", re.IGNORECASE), "ecp5", {"ddr3": "ecp5-ddr3"}, "lpf and pinout"
    ),
    "kintex7": Family("Xilinx Kintex-7", re.compile(r"X[ACQ]7K\d", re.IGNORECASE), "7series", {}),
    "virtex7": Family("Xilinx Virtex-7", re.compile(r"X[ACQ]7V[XH]?\d", re.IGNORECASE), "7series", {}),
    "spartan7": Family("Xilinx Spartan-7", re.compile(r"X[ACQ]7S\d", re.IGNORECASE), "7series", {}),
    "zynq7": Family("Xilinx Zynq-7000", re.compile(r"X[ACQ]7Z\d", re.IGNORECASE), "zynq7", {}, ps_pack=PS_PACK),
    # Kintex, Virtex, Artix, Spartan UltraScale(+), Zynq UltraScale+ and the K24 and K26 (UG583 covers PL and PS)
    "ultrascale": Family(
        "AMD UltraScale/UltraScale+",
        re.compile(r"X[ACQ](?:[AKSVZ]U\d|K2[46])", re.IGNORECASE),
        "ultrascale",
        {"ddr3": "ultrascale-ddr3"},
    ),
    "versal": Family("AMD Versal", re.compile(r"X[ACQ]V[CEHMNPR]\d{4}", re.IGNORECASE), None, {}),
    "polarfire": Family(
        "Microchip PolarFire",
        re.compile(r"(?<![A-Z0-9])MPFS?\d{3}T", re.IGNORECASE),  # not NXP's power chips MPF5302, MPF0100
        None,
        POLARFIRE,
    ),
    "altera": Family(
        "Altera Stratix V, Arria V GZ, Arria 10 or Cyclone 10 GX",
        re.compile(
            r"(?<![A-Z0-9])(?:5S(?:G[STX]|E)[A-Z]{1,2}\d|5AGZ[A-Z]{1,2}\d|10A[STX]\d{3}|10CX\d{3})", re.IGNORECASE
        ),
        None,
        {"ddr3": "altera-ddr3"},
    ),
    # no write leveling: the maker sends them to its table for balanced trees
    "altera-balanced": Family(
        "Altera Cyclone V or Arria V",
        re.compile(r"(?<![A-Z0-9])(?:5C(?:E|G[TX]|S[ETX])|5A(?:G|S)[TX])[A-Z]{2}\d", re.IGNORECASE),
        None,
        {"ddr3": "altera-ddr3-balanced"},
    ),
    "efinix": Family(
        "Efinix Titanium or Topaz",
        re.compile(r"(?<![A-Z0-9])T[IJZ]\d{2,3}[A-Z]\d{2,4}", re.IGNORECASE),
        None,
        {LP_PACK: "efinix-lpddr4"},
    ),
    "gowin": Family(
        "Gowin GW2A, GW3A or GW5A",
        re.compile(r"(?<![A-Z0-9])GW[235]A[A-Z]{0,2}-", re.IGNORECASE),
        None,
        {"ddr3": "gowin-ddr3"},
    ),
    "stm32mp1": Family(
        "ST STM32MP13x or STM32MP15x",
        re.compile(r"STM32MP1[35]\d", re.IGNORECASE),
        None,
        {"ddr3": "stm32mp1-ddr3"},
        processor=True,
    ),
    "stm32mp2": Family(
        "ST STM32MP23x or STM32MP25x", re.compile(r"STM32MP2[35]\d", re.IGNORECASE), None, STM32MP2, processor=True
    ),
    "stm32mp21": Family("ST STM32MP21x", re.compile(r"STM32MP21\d", re.IGNORECASE), None, STM32MP21, processor=True),
    # TI Sitara AM6x (D-300); a leading X marks a part before release
    "am62x": Family(
        "TI AM62x or AM62Lx",
        re.compile(r"(?<![A-Z0-9])X?AM62[X\dL]", re.IGNORECASE),
        None,
        {"ddr4": TI_DDR4, LP_PACK: "ti-am62x-lpddr4"},
        processor=True,
    ),
    "am62a": Family(
        "TI AM62Ax, AM62Px or AM62Dx",
        re.compile(r"(?<![A-Z0-9])X?AM62[APD]", re.IGNORECASE),
        None,
        {LP_PACK: "ti-am62a-lpddr4"},
        processor=True,
    ),
    "am64x": Family(
        "TI AM64x or AM243x",
        re.compile(r"(?<![A-Z0-9])X?AM(?:64|243)[X\d]", re.IGNORECASE),
        None,
        {"ddr4": TI_DDR4, LP_PACK: "ti-am64x-lpddr4"},
        processor=True,
    ),
    "j722s": Family(
        "TI J722S (AM67x, TDA4VEN, TDA4AEN)",
        re.compile(r"(?<![A-Z0-9])X?(?:J722S|AM67|TDA4[VA]EN)", re.IGNORECASE),
        None,
        {LP_PACK: "ti-j722s-lpddr4"},
        processor=True,
    ),
}
IGNORED_NETS = {"", "NC"}


class ToFill(str):
    """A note on something init may not invent and a check waits for; the rest are choices to look over (D-252)."""


@dataclass
class InitResult:
    text: str
    packs: list[str] = field(default_factory=list[str])
    notes: list[str] = field(default_factory=list[str])

    def lines(self, more: Sequence[str] = ()) -> list[str]:
        """What the CLI prints of the notes and of `more`: what to fill in first, each kind in its own order."""
        fill = [f"fill: {n}" for n in self.notes if isinstance(n, ToFill)]
        return fill + [f"check: {n}" for n in [*self.notes, *more] if not isinstance(n, ToFill)]


def _area(xs: Sequence[float], ys: Sequence[float]) -> float:
    n = len(xs)
    return abs(sum(xs[i] * ys[(i + 1) % n] - xs[(i + 1) % n] * ys[i] for i in range(n))) / 2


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
    filled = any(z.fills for z in board.zones)
    for z in board.zones:
        for fill in z.fills or ():
            cover[fill.layer][z.net or ""] += _area(fill.xy[::2], fill.xy[1::2]) / box
        for layer in () if filled else z.layers:
            cover[layer][z.net or ""] += _area([p.x for p in z.outline], [p.y for p in z.outline]) / box
    tracks: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for s in board.segments:
        if s.net:
            length = math.dist((s.start.x, s.start.y), (s.end.x, s.end.y))
            tracks[s.layer][s.net] += length * s.width / box
    out: list[tuple[str, str, list[str]]] = []
    for layer in board.copper_layers[1:-1]:
        nets = {n: c for n, c in cover.get(layer, {}).items() if n not in IGNORED_NETS}
        if not nets or (sum if filled else max)(nets.values()) < PLANE_COVER:
            continue
        plane = sorted(n for n, c in nets.items() if c >= NET_COVER)
        foreign = [share for net, share in tracks.get(layer, {}).items() if net not in plane]
        whole = len(foreign) <= PLANE_FOREIGN or sum(foreign) <= PLANE_TRACKS
        if whole or len(foreign) <= MAX_FOREIGN:
            out.append((layer, "plane" if whole else "mixed", plane))
    return out


def _dq_prefixes(pack: str, nets: list[str]) -> Counter[str]:
    p = load_pack(find_pack(pack))
    rxs = [re.compile(m.regex) for d in p.derive for m in d.members if m.lane_from == "bit"]
    out: Counter[str] = Counter()
    # a prefix without `_` or `/` at its end, or D<n> for data: only with a DRAM's addresses (D-225)
    loose: Counter[str] = Counter()
    for n in nets:
        hit = next((h for rx in rxs if (h := match_net(rx, n))), None)
        if hit:
            out[hit[1]] += 1
        elif m := re.fullmatch(r"(.*?)DQ?\d+", n):
            loose[m[1]] += 1
    for prefix, count in loose.items():
        if count < MIN_DQ or prefix in out:
            continue
        # LPDDR4 and LPDDR5 with such a prefix are read by their balls
        if not _has_addresses(prefix, nets) and _ca_pack(prefix, nets) != DDR5_PACK:
            continue
        if n := sum(any(match_net(rx, x, prefix, data_is_d(nets, prefix)) for rx in rxs) for x in nets):
            out[prefix] = n
    return out


def memory_pack(nets: list[str], forced: str | None = None) -> tuple[str, str] | None:
    """(pack, prefix) of the memory bus, or None when no prefix has MIN_DQ DQ nets. A bus with address nets goes
    before a larger one without (NAND flash)."""
    counts = _dq_prefixes(forced or "ddr3", nets)
    if not forced:
        counts = {
            p: n for p, n in counts.items() if not _command_bus(p, nets) and (n >= 2 * MIN_DQ or _is_dram(p, nets))
        }
        low = {p: n for p, n in _dq_prefixes(LP_PACK, nets).items() if n >= MIN_DQ and _ca_pack(p, nets)}
        if low and max(counts.values(), default=0) < MIN_DQ:
            prefix = min(low, key=lambda p: (-low[p], p))
            return _ca_pack(prefix, nets) or LP_PACK, prefix
    if not counts:
        return None
    enough = {p: n for p, n in counts.items() if n >= MIN_DQ} or counts
    prefix, n = min(enough.items(), key=lambda kv: (not _has_addresses(kv[0], nets), -kv[1], kv[0]))
    if n < MIN_DQ:
        return None
    if forced:
        return forced, prefix
    ddr4 = re.compile(re.escape(prefix) + r"(?:~\{)?(?:BG\d|ACT(?:_N|#)?)\}?.*")
    return ("ddr4" if any(ddr4.fullmatch(x) for x in nets) else "ddr3"), prefix


def _lane_nets(pack: str, prefix: str, nets: list[str]) -> set[str]:
    p = load_pack(find_pack(pack))
    out: set[str] = set()
    for d in p.derive:
        groups, _ = derive_groups(p, d, nets, prefix)
        out |= {n for g in groups for n in g.nets}
    return out


_QUOTED = re.compile(r'"(?:[^"\\]|\\.)*"')


def _glob(name: str) -> str:
    """A net name as a glob that matches only itself."""
    return re.sub(r"([*?\[])", r"[\1]", name)


def _q(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


LIMITS = (
    "max_skew",
    "min_skew",
    "min_delay",
    "max_delay",
    "max_pair_skew",
    "max_stub",
    "max_return_via",
    "rise_time",
    "max_crosstalk",
    "min_clock_lag",
    "max_clock_lag",
)


def _is_dimm(board: Board, ref: str) -> bool:
    """The footprint is a DIMM socket by its own name or value (the library nickname does not count:
    data-center-dram-tester's is `...-rdimm-...` for every part). A memory known by its balls is none, whatever its
    footprint is called."""
    named = any(
        "DIMM" in f"{fp.lib_id.rsplit(':', 1)[-1]} {fp.value}".upper() for fp in board.footprints if fp.refdes == ref
    )
    return named and ref not in memories(board)


def _wide_part(board: Board, ref: str) -> bool:
    """A part with 32 data nets or more, which no DDR3, DDR4 or DDR5 memory has, and fewer pads than another such part:
    a DIMM socket called by its maker's part number (D-309). The other one is the controller."""
    data: dict[str, set[str]] = defaultdict(set)
    for p in board.pads:
        if p.net and re.search(r"DQ\d+$", p.net):
            data[p.refdes].add(p.net)
    sizes = {f.refdes: len(f.pads) for f in board.footprints}
    wide = {r for r, nets in data.items() if len(nets) >= 32}
    return ref in wide - memories(board) and any(sizes[r] > sizes[ref] for r in wide)


def _is_module(board: Board, ref: str, pack: str) -> bool:
    """A DIMM socket by its name or by its data nets; for DDR5 those of the part alone will do."""
    data = {p.net for p in board.pads if p.refdes == ref and p.net and re.search(r"DQ\d+$", p.net)}
    wide = _wide_part(board, ref) and not pack.startswith("lpddr")
    return _is_dimm(board, ref) or wide or (pack == DDR5_PACK and len(data) >= 32)


def _group_lines(template: Group, name: str, nets: list[str], rel: str | None, clock: str | None = None) -> list[str]:
    """A board group with the pack template's limits as written and the template's source.

    A limit whose source differs from the group's (the first limit's) is written with its own source.
    """
    out = [f"  - name: {name}", f"    nets: [{', '.join(_q(_glob(n)) for n in nets)}]"]
    if template.pairs:
        out.append("    pairs: true")
    if template.reference:
        out.append(f"    reference: [{', '.join(_q(r) for r in template.reference)}]")
    if template.with_package:
        out.append("    with_package: true")
    if template.trace_only:
        out.append("    trace_only: true")
    if template.microstrip_factor is not None:
        out.append(f"    microstrip_factor: {template.microstrip_factor}")
    if rel:
        out.append(f"    relative_to: {_q(rel)}")
    if clock and any(getattr(template, f) is not None for f in ("min_clock_lag", "max_clock_lag")):
        out.append(f"    clock: {_q(clock)}")
    limits = [(f, getattr(template, f)) for f in LIMITS if getattr(template, f) is not None]
    if not clock:
        limits = [(f, lim) for f, lim in limits if f not in ("min_clock_lag", "max_clock_lag")]
    src = limits[0][1].source if limits else template.source
    for f, lim in limits:
        own = lim.source if lim.source and lim.source != src else None
        out.append(f"    {f}: {{value: {_q(lim.given)}, source: {_src(own)}}}" if own else f"    {f}: {_q(lim.given)}")
    out.append(f"    verified: {'true' if template.verified else 'false'}")
    if src:
        out.append(f"    source: {_src(src)}")
    return out


def _src(src: Source) -> str:
    return f"{{document: {_q(src.document)}, revision: {_q(src.revision)}, section: {_q(src.section)}}}"


def _rank1(base: str | None, names: set[str]) -> str | None:
    """The rank-1 partner of a rank-0 net or pair name (`...0` -> `...1`) when it is on the board."""
    if not base or not base.endswith("0"):
        return None
    cand = base[:-1] + "1"
    return cand if is_net_or_pair(cand, names) else None


def _ranks(
    board: Board,
    pack: str,
    prefix: str,
    nets: list[str],
    ends: tuple[str, str],
    pads: Counter[str],
    topology: Topology = "component",
) -> tuple[str, list[str], list[str]] | None:
    """(second DRAM, group lines, notes) when the lane nets reach a second rank, else None."""
    first, dram = ends
    others = [r for r, _ in sorted(pads.items(), key=lambda kv: (-kv[1], kv[0])) if r not in ends]
    rank2 = next((r for r in others if pads[r] >= RANK_SHARE * pads[dram]), None)
    if rank2 is None:
        return None
    refs: dict[str, set[str]] = defaultdict(set)
    for p in board.pads:
        if p.net:
            refs[p.net].add(p.refdes)
    names = set(nets)
    p = load_pack(find_pack(pack)).for_topology(topology)
    lines: list[str] = []
    notes: list[str] = []
    for d in p.derive:
        if any(m.lane_from for m in d.members):
            continue  # lane groups (DQ, DQS) are shared by both ranks
        groups, _ = derive_groups(p, d, nets, prefix)
        if not groups:
            continue
        g = groups[0]
        raw = [n for n in nets if any(fnmatch.fnmatchcase(n, x) for x in g.nets)]
        r0 = [n for n in raw if {first, dram} <= refs[n]]
        r1 = [n for n in raw if {first, rank2} <= refs[n]]
        if not set(r1) - set(r0):
            continue
        template = next(t for t in p.templates if t.name == d.template)
        rel1 = None
        rel1, clock1 = _rank1(g.relative_to, names), _rank1(g.clock, names)
        if g.relative_to and rel1 is None:
            notes.append(f"group {g.name}_R1: no rank-1 partner of {g.relative_to}; window skew used")
        if g.clock and clock1 is None:
            notes.append(f"group {g.name}_R1: no rank-1 partner of {g.clock}; clock lag not checked")
        if r0 != raw:
            lines += _group_lines(template, g.name, r0, g.relative_to, g.clock)
        lines += _group_lines(template, f"{g.name}_R1", r1, rel1, clock1)
    if not lines:
        return None
    return rank2, lines, notes


def _refs_by_net(board: Board) -> dict[str, set[str]]:
    refs: dict[str, set[str]] = defaultdict(set)
    for p in board.pads:
        if p.net:
            refs[p.net].add(p.refdes)
    return refs


def _natural(ref: str) -> tuple[str, int]:
    m = re.fullmatch(r"(\D*)(\d*)", ref)
    return (m.group(1), int(m.group(2) or 0)) if m else (ref, 0)


def _flyby(
    board: Board,
    pack: str,
    prefix: str,
    nets: list[str],
    ends: tuple[str, str],
    lane: set[str],
    topology: Topology = "component",
) -> tuple[dict[str, tuple[str, str]], list[str], list[str]] | None:
    """(endpoints before "*", group lines, notes) when lanes go to different DRAMs that share the
    address/command bus (fly-by), else None. Groups of the pack measure to the first DRAM; each
    further DRAM n gets `<name>_D<n>` copies of the non-lane groups (D-134)."""
    first, dram = ends
    refs = _refs_by_net(board)
    p = load_pack(find_pack(pack)).for_topology(topology)
    shared: list[tuple[Group, list[str], str | None, str | None]] = []  # template, nets, relative_to, clock
    lane_groups: list[tuple[str, list[str]]] = []
    for d in p.derive:
        groups, _ = derive_groups(p, d, nets, prefix)
        for g in groups:
            raw = [n for n in nets if any(fnmatch.fnmatchcase(n, x) for x in g.nets)]
            if any(m.lane_from for m in d.members):
                lane_groups.append((g.name, raw))
            else:
                template = next(t for t in p.templates if t.name == d.template)
                shared.append((template.model_copy(update={"name": g.name}), raw, g.relative_to, g.clock))
    lane_refs = {r for _, raw in lane_groups for n in raw for r in refs[n]}  # DQ/DM/DQS, not the bus
    bus = [n for _, raw, *_ in shared for n in raw]
    if not bus:
        return None
    devices = sorted(
        (r for r in lane_refs - {first} if sum(r in refs[n] for n in bus) >= RANK_SHARE * len(bus)), key=_natural
    )
    if len(devices) < 2 or dram not in devices:
        return None
    owner = {
        name: max(devices, key=lambda r: (sum(r in refs[n] for n in raw), -devices.index(r)))
        for name, raw in lane_groups
    }
    if len(set(owner.values())) < 2:
        return None  # one DRAM holds every lane: ranks or width expansion, not fly-by
    endpoints: dict[str, tuple[str, str]] = {name: (first, ref) for name, ref in owner.items() if ref != dram}
    lines: list[str] = []
    others = [r for r in devices if r != dram]
    for k, ref in enumerate(others, 1):
        endpoints[f"*_D{k}"] = (first, ref)
        for template, raw, rel, clock in shared:
            reach = [n for n in raw if {first, ref} <= refs[n]]
            if reach:
                lines += _group_lines(template, f"{template.name}_D{k}", reach, rel, clock)
    shown = ", ".join([f"{dram} (D0)", *(f"{r} (D{k})" for k, r in enumerate(others, 1))])
    notes = [f"fly-by: {shown} share the address/command bus; *_D<n> groups measure to DRAM n, lanes to their DRAM"]
    return endpoints, lines, notes


def buses(nets: list[str]) -> list[str]:
    """Net-name prefixes with at least MIN_DQ DQ nets, most first (several memory buses, D-141)."""
    counts = _dq_prefixes("ddr3", nets)
    counts |= {p: n for p, n in _dq_prefixes(LP_PACK, nets).items() if _ca_pack(p, nets)}
    return [p for p, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])) if n >= MIN_DQ]


@dataclass
class _PinLanes:
    """Lanes whose strobe the net names do not give, written from the memory's pins (D-217)."""

    endpoints: dict[str, tuple[str, str]] = field(default_factory=dict[str, tuple[str, str]])
    lines: list[str] = field(default_factory=list[str])
    notes: list[str] = field(default_factory=list[str])
    nets: set[str] = field(default_factory=set[str])  # the strobe and mask nets


def _pin_lanes(board: Board, packs: list[tuple[str, str]], first: str, dimms: set[str]) -> _PinLanes:
    out = _PinLanes()
    nets = sorted(n.name for n in board.nets)
    names = set(nets)
    files = [load_pack(find_pack(pk)).for_topology("dimm" if pk in dimms else "component") for pk, _ in packs]
    labels = bus_labels([(p, x) for p, (_, x) in zip(files, packs, strict=True)], nets)
    for (pack, prefix), p, label in zip(packs, files, labels, strict=True):
        own = _bus_controller(board, pack, prefix, first)
        templates = {t.name: t for t in p.templates}
        found: list[str] = []
        missed: list[str] = []
        pairs: dict[str, tuple[Group, str | None, set[str], tuple[str, str]]] = {}
        for d in (d for d in p.derive if d.relative_to and "{lane}" in d.name and any(m.per for m in d.members)):
            for g in derive_groups(p, d, nets, prefix, label)[0]:
                data = {n for n in nets if any(fnmatch.fnmatchcase(n, x) for x in g.nets)}
                strobe = strobe_of(board, data, own) if g.relative_to is None else None
                if strobe is None:
                    if g.relative_to is None:
                        missed.append(g.name)
                    continue
                lane = next(k for k in range(len(nets)) if d.name.format(lane=k) + label == g.name)
                more = {*strobe.pair, *([strobe.mask] if strobe.mask else [])}
                out.nets |= more
                out.endpoints[g.name] = (own, strobe.device)
                members = sorted(data | (more - set(strobe.pair)))
                out.lines += _group_lines(templates[d.template], g.name, members, strobe.base)
                found.append(f"{g.name} {strobe.base}")
                for q in p.derive:
                    if templates[q.template].pairs and any(re.fullmatch(m.regex, f"DQS{lane}_P") for m in q.members):
                        options = (o.format(lane=lane, prefix=prefix) for o in (q.clock or "").split("|"))
                        clock = next((o for o in options if o and is_net_or_pair(o, names)), None)
                        name = q.name.format(lane=lane) + label
                        old = pairs.get(name)
                        both = {*strobe.pair, *(old[2] if old else ())}
                        pairs[name] = (templates[q.template], clock, both, (own, strobe.device))
        for name, (template, clock, both, ends) in pairs.items():
            out.endpoints[name] = ends
            out.lines += _group_lines(template, name, sorted(both), None, clock)
        if missed:
            what = "lane " + missed[0] if len(missed) == 1 else "lanes " + ", ".join(missed)
            out.notes.append(
                ToFill(f"{what}: neither net names nor the memory's pins give a strobe; write this group by hand")
            )
        if found:
            out.notes.append(f"strobes and masks taken from the memory's pins, not from net names: {', '.join(found)}")
    return out


def _controller(board: Board, pads: Counter[str]) -> str:
    """The part with most pads on the lane nets; a memory or a socket only when no other part has half as many."""
    known = {*memories(board), *(r for r in pads if _is_dimm(board, r) or _wide_part(board, r))}
    most = max(pads.values())
    return max(pads, key=lambda r: (r not in known and 2 * pads[r] >= most, pads[r]))


def _bus_controller(board: Board, pack: str, prefix: str, first: str) -> str:
    """`first`, or the part that has this bus where `first` has only others (D-304)."""
    part = next((f for f in board.footprints if f.refdes == first), None)
    nets = sorted(n.name for n in board.nets)
    other = _other_controller(board, part, _lane_nets(pack, prefix, nets)) if part else None
    return other.refdes if other else first


def _supply_plane(
    board: Board, lane: set[str], roles: list[tuple[str, str, list[str]]]
) -> tuple[str, list[str]] | None:
    """The memory's supply and the layers where it has a plane. AMD's guide references these nets to ground on the
    board (UG583 v1.29, Ch. 2, item 22 of the general routing list, p. 38); another controller's guide may allow the
    supply (phase 49), and ST's do (AN5122 6.5.1, AN5692 7.4.1, AN5724 7.5.1; D-298)."""
    on = Counter(p.refdes for p in board.pads if p.net in lane)
    supplies: Counter[str] = Counter()
    known = memories(board)
    for ref in (r for r, _ in on.most_common(3)):
        pads = [p.net for p in board.pads if p.refdes == ref and p.net]
        if len(pads) <= DRAM_PADS or ref in known:  # a DRAM, not the controller
            supplies.update(n for n in pads if n not in lane and "GND" not in n.upper())
    net = min(supplies, key=lambda n: (-supplies[n], n), default=None)
    layers = [layer for layer, _, plane in roles if net in plane]
    return (net, layers) if net and layers else None


def _has_addresses(prefix: str, nets: list[str]) -> bool:
    """The bus has a DRAM's address nets; NAND flash, eMMC and HyperRAM have DQ nets without them."""
    rx = re.compile(re.escape(prefix) + r"A(\d+)")
    return len({m[1] for n in nets if (m := rx.match(n))}) >= MIN_ADDR


def _strobed(nets: list[str]) -> bool:
    """Some net is called DQS (or DQ_S): every DDR memory has strobes, SDR SDRAM has none (sixth blind round)."""
    return any(re.search(r"DQ_?S", n, re.IGNORECASE) for n in nets)


def _is_dram(prefix: str, nets: list[str]) -> bool:
    """A strobe pair or addresses beside the data nets: a HyperRAM or parallel flash has neither (fifth blind round), a
    PSRAM has one strobe net (sixth)."""
    strobes = {n for n in nets if re.match(re.escape(prefix) + r"\w*DQS", n)}
    return _has_addresses(prefix, nets) or len(strobes) > 1


def _command_bus(prefix: str, nets: list[str]) -> frozenset[int]:
    """The CA<n> of a bus without address nets that has at least CA0 to CA5: LPDDR2 and later or DDR5, else none. LPDDR4
    has these six (LP_BITS), LPDDR5 seven, LPDDR3 ten, DDR5 more."""
    rx = re.compile(re.escape(prefix) + r"CA(?:_?[A-D])?(\d+)(?:_[A-D])?")
    bits = frozenset(int(m[1]) for n in nets if (m := rx.fullmatch(n)))
    return bits if bits >= LP_BITS and not _has_addresses(prefix, nets) else frozenset()


def _ca_pack(prefix: str, nets: list[str]) -> str | None:
    """The pack of an LPDDR4, LPDDR5 or DDR5 bus by its command nets. LPDDR5 has WCK too; DDR5 has CA0 to CA12 or CA13,
    half an RDIMM CA0 to CA6 with 32 data nets (LPDDR3: CA0 to CA9)."""
    bits = _command_bus(prefix, nets)
    if bits == LP5_BITS and any(n.startswith(f"{prefix}WCK") for n in nets):
        return LP5_PACK
    local = [n[len(prefix) :] for n in nets if n.startswith(prefix)]
    strobed = any(re.match(r"[LU]?DQS", n) for n in local)
    wide = sum(bool(re.fullmatch(r"DQ\d+", n)) for n in local) >= 32
    if strobed and (bits >= frozenset(range(13)) or (bits == LP5_BITS and wide)):
        return DDR5_PACK
    return LP_PACK if bits == LP_BITS else None


def _lp_by_balls(board: Board, prefix: str, nets: list[str]) -> str | None:
    """The pack of the LPDDR memory that has the data nets of the prefix, by its balls (they may have A0 to A15, as at
    AMD's PS)."""
    for pack, chips in ((LP_PACK, lpddr4s(board)), (LP5_PACK, lpddr5s(board))):
        data = {n for c in chips for b in c.bytes for n in c.data(b)}
        if sum(n in data and n.startswith(prefix) for n in nets) >= MIN_DQ:
            return pack
    return None


def _common(names: list[str]) -> str:
    """Longest common leading characters of `names`."""
    lo, hi = min(names), max(names)
    k = next((i for i, (a, b) in enumerate(zip(lo, hi, strict=False)) if a != b), min(len(lo), len(hi)))
    return lo[:k]


def _chain_bases(board: Board) -> dict[str, tuple[str, ...]]:
    """Base name -> nets of each net-tie chain (D-139): the chain's common name, e.g. PS_DDR_A0 for
    PS_DDR_A0_S0/_TAP0/_S1/_TAP1/_TERM, PS_DDR_CLK_P for PS_DDR_CLK_S0_P/... (a common pair suffix kept)."""
    out: dict[str, tuple[str, ...]] = {}
    names = {n.name for n in board.nets}
    for chain in sorted(set(board.tie_chains().values())):
        tail = next((s for pair in PAIR_SUFFIXES for s in pair if all(n.endswith(s) for n in chain)), "")
        stems = [n[: len(n) - len(tail)] for n in chain]
        base = _common(stems).rstrip("_") + tail
        if len({n.rpartition("/")[0] for n in chain}) > 1:  # parts on other sheets: the one the others are named after
            local = _common([n.rpartition("/")[2] for n in stems]).rstrip("_") + tail
            base = next((n for n in chain if n.rpartition("/")[2] == local), base)
        if base and (base not in names or base in chain) and base not in out:
            out[base] = chain
    return out


def _tap(base: str | None, ref: str, chains: dict[str, tuple[str, ...]], refs: dict[str, set[str]]) -> str | None:
    """The net of `base` that reaches `ref`: the chain net with a pad on it, or `base` itself; for a
    pair base X (chains X_P, X_N; X_T, X_C; X+, X-) the tap pair's base."""
    if base is None:
        return None
    if base in chains:
        return next((n for n in chains[base] if ref in refs[n]), None)
    for true, _ in pair_names(base):
        if true in chains:
            p = _tap(true, ref, chains, refs)
            return pair_base(p) if p and complement(p) else None
    return base


def _bus_pack(board: Board, prefix: str, nets: list[str], fpga_ref: str | None, ddr3: str, ps_pack: str | None) -> str:
    """`ps_pack` (Zynq-7000: zynq-ps-ddr3) when the bus's DQ nets are on the FPGA's PS_DDR pins, lpddr4 or
    lpddr5 for such a memory or its command nets, else ddr4 when the bus has BG<n>/ACT nets, else `ddr3` (the vendor's
    DDR3 pack)."""
    if low := _ca_pack(prefix, nets) or _lp_by_balls(board, prefix, nets):
        return low
    rx = re.compile(re.escape(prefix) + r"DQ\d+")
    fpga = next((f for f in board.footprints if f.refdes == fpga_ref), None) if ps_pack else None
    if ps_pack and fpga and on_processor(fpga, {n for n in nets if rx.fullmatch(n)}):
        return ps_pack
    ddr4 = re.compile(re.escape(prefix) + r"(?:~\{)?(?:BG\d|ACT(?:_N|#)?)\}?.*")
    return "ddr4" if any(ddr4.fullmatch(x) for x in nets) else ddr3


def _clock_buses(packs: list[tuple[str, str]], nets: list[str]) -> list[tuple[str, str]]:
    """The prefix of a clock that serves several DDR5 buses, as the two halves of an RDIMM (D-307), as a bus of its
    own: its pair is checked too."""
    names = set(nets)
    out: list[tuple[str, str]] = []
    for pack, prefix in packs:
        own = any(is_net_or_pair(prefix + x, names) for x in ("CK", "CK0", "CLK", "CLK0"))
        base = shared_clock(prefix, names, nets) if pack == DDR5_PACK and not own else None
        if base and (bus := (pack, re.sub(r"(?:CK|CLK)\d?$", "", base))) not in [*packs, *out]:
            out.append(bus)
    return out


def _dimm_packs(board: Board, packs: list[tuple[str, str]], first: str) -> tuple[set[str], list[str]]:
    """Packs whose DIMM limits apply: every bus of the pack ends at a DIMM socket. And notes for the rest."""
    names = sorted({n.name for n in board.nets})
    sockets: dict[str, list[bool]] = defaultdict(list)
    for pack, prefix in packs:
        mine = _lane_nets(pack, prefix, names)
        own = _bus_controller(board, pack, prefix, first)
        pads = Counter(p.refdes for p in board.pads if p.net in mine and p.refdes != own)
        most = min(pads, key=lambda r: (-pads[r], r), default="")
        sockets[pack].append(_is_module(board, most, pack))
    dimms = {k for k, v in sockets.items() if all(v) and "dimm" in load_pack(find_pack(k)).topologies}
    notes = [f"topology: {k} is routed to a DIMM socket; the pack's DIMM limits are used" for k in sorted(dimms)]
    notes += [
        f"topology: a bus of {k} ends at a DIMM socket, but the component limits are used for all its buses"
        for k, v in sorted(sockets.items())
        if any(v) and k not in dimms
    ]
    return dimms, notes


def _tied_buses(
    board: Board, packs: list[tuple[str, str]], first: str, dimms: set[str]
) -> tuple[dict[str, tuple[str, str]], list[str], list[str]]:
    """(endpoints by group name, group lines, notes) for several buses and/or fly-by trunks cut by
    net ties (D-141): lane groups come from the packs at load and are measured to their own DRAM;
    every non-lane group is written per DRAM as `<name>_<refdes>` on the chain nets reaching that
    DRAM; strobe groups with a clock are written with the clock net reaching their DRAM. `dimms`: packs whose
    DIMM limits are used. Group names end in the bus's prefix where two buses would share them (D-215)."""
    chains = _chain_bases(board)
    known = memories(board)  # a second controller on the nets is none (phase-50/03a)
    in_chain = {n for c in chains.values() for n in c}
    refs, own = _refs_by_net(board), _refs_by_net(board)  # with every part of a chain under its base; per net
    for base, chain in chains.items():
        refs[base] = set().union(*(refs[n] for n in chain))
    names = sorted({n.name for n in board.nets if n.name not in in_chain} | set(chains))
    endpoints: dict[str, tuple[str, str]] = {}
    lines: list[str] = []
    notes: list[str] = []
    board_nets = [n.name for n in board.nets]
    files = [load_pack(find_pack(pack)).for_topology("dimm" if pack in dimms else "component") for pack, _ in packs]
    labels = bus_labels([(p, prefix) for p, (_, prefix) in zip(files, packs, strict=True)], sorted(board_nets))
    for (pack, prefix), p, label in zip(packs, files, labels, strict=True):
        cpu = _bus_controller(board, pack, prefix, first)
        lane_groups: list[tuple[Group, Group, list[str]]] = []  # template, derived, nets
        shared: list[tuple[Group, Group, list[str]]] = []
        for d in p.derive:
            template = next(t for t in p.templates if t.name == d.template)
            groups, _ = derive_groups(p, d, names, prefix, label)
            for g in groups:
                raw = [n for n in names if any(fnmatch.fnmatchcase(n, x) for x in g.nets)]
                (lane_groups if any(m.lane_from for m in d.members) else shared).append((template, g, raw))
        lane_refs = {r for _, _, raw in lane_groups for n in raw for r in refs[n]} - {cpu}
        lane_refs = lane_refs & known or lane_refs
        owner = {
            g.name: max(sorted(lane_refs), key=lambda r: sum(r in refs[n] for n in raw)) for _, g, raw in lane_groups
        }
        ends = sorted(set(owner.values()), key=_natural)
        if not lane_groups:  # a clock alone: the memory is the part with most of its nets
            on = Counter(r for _, _, raw in shared for n in raw for r in refs[n] - {cpu})
            ends = sorted(on, key=lambda r: (r not in known, -on[r], r))[:1]
        for _, g, _ in lane_groups:
            endpoints[g.name] = (cpu, owner[g.name])
        for template, g, raw in lane_groups:
            ref = owner[g.name]
            here = [_tap(n, ref, chains, own) or n for n in raw]  # a cut data net: its part at the DRAM (D-229)
            clock, base = _tap(g.clock, ref, chains, own), _tap(g.relative_to, ref, chains, own)
            if here != raw or (g.clock and clock != g.clock):
                lines += _group_lines(template, g.name, here, base or g.relative_to, clock)
        at_load = {g.name for d in p.derive for g in derive_groups(p, d, board_nets, prefix, label)[0]}
        for template, g, raw in shared:
            written: set[str] = set()
            for ref in ends:
                reach = [m for m in (_tap(n, ref, chains, own) for n in raw) if m and ref in own[m]]
                if not reach:
                    continue
                written |= {n for n in raw if _tap(n, ref, chains, own) in reach}
                # the pack also derives g.name when nets on the FPGA side have pin names: one DRAM takes its place
                name = g.name if len(ends) == 1 and g.name in at_load else f"{g.name}_{ref}"
                endpoints[name] = (cpu, ref)
                rel, clock = _tap(g.relative_to, ref, chains, own), _tap(g.clock, ref, chains, own)
                lines += _group_lines(template, name, sorted(reach), rel, clock)
            if lost := [n for n in raw if n not in written]:
                notes.append(f"group {g.name}: {', '.join(lost)} reach no DRAM pad and are not checked")
        shown = ", ".join(ends)
        notes.append(f"bus {prefix} ({pack}): DRAMs {shown}; non-lane groups written per DRAM as <name>_<refdes>")
    if chains:
        notes.append(
            f"net ties and series resistors: {len(chains)} chains named by their common name; "
            "each DRAM's group lists the net reaching it"
        )
    return endpoints, lines, notes


def _valued(board: Board, refs: Sequence[str]) -> str:
    """The parts of `refs` in that order with their Value, those of one value together."""
    values = {fp.refdes: fp.value for fp in board.footprints}
    alike: dict[str, list[str]] = defaultdict(list)
    for r in dict.fromkeys(refs):
        if r in values:
            alike[values[r] or "(no value)"].append(r)
    return "; ".join(f"{', '.join(rs)} {v}" for v, rs in alike.items())


def _die_hint(board: Board, ref: str | None, family: str, lane: set[str]) -> list[str]:
    """A commented fpga value when the FPGA's pads on lane nets store die lengths (D-173) and no delays, which count
    as they are (D-140)."""
    if any(p.die_delay is not None for fp in board.footprints if fp.refdes == ref for p in fp.pads):
        return []
    pads = [p for fp in board.footprints if ref and fp.refdes == ref for p in fp.pads if p.net in lane]
    stored = sum(bool(p.die_length) for p in pads)
    if not stored:
        return []
    return [
        f"# {stored} of {len(pads)} {ref} pads on lane nets store a die length. The package's speed is not in the",
        "# board file; with it (cited) t1.skew counts the package. In the fpga entry of this part:",
        f"# fpga: [{{name: FPGA, refdes: {ref}, family: {family}, die_length_ps_per_mm: ...,",
        "#   source: {document: ..., revision: ..., section: ...}}]",
    ]


def _mask_hint(board: Board) -> list[str]:
    """A commented solder_mask entry with the values an outer layer's stackup rows lack."""
    delays = StackupDelays(board)
    masks = [delays.solder_mask(la) for la in board.copper_layers if delays.is_outer(la)]
    keys: list[str] = []
    if any(m is None or not m.thickness for m in masks):
        keys.append("thickness: ... mm")
    if any(m is None or not m.epsilon_r for m in masks):
        keys.append("eps_r: ...")
    if not keys:
        return []
    return [
        "# The board file lacks these solder mask values; with them (cited) outer-layer speeds are solved in 2D.",
        f"# solder_mask: {{{', '.join(keys)}, source: {{document: ..., revision: ..., section: ...}}}}",
    ]


def _other_sheets(board: Board) -> dict[str, str]:
    """Net -> its name on the sheet of the data nets, for a memory bus whose nets lie on several sheets of the
    schematic, as /FPGA/DDR3_DQ0 and /SDRAM/DDR3_DQS0_P do (D-309). Only nets that reach a memory of the bus, fit its
    pack and have no namesake on the first sheet. A memory known by its balls needs no names."""
    if memories(board):
        return {}
    pads_on = Counter(p.net for p in board.pads)
    wired = [n.name for n in board.nets if pads_on[n.name] > 1]
    sizes = {f.refdes: len(f.pads) for f in board.footprints}
    out: dict[str, str] = {}
    for prefix in buses(wired):
        sheet, slash, local = prefix.rpartition("/")
        if not slash or any(n.startswith(prefix) for n in out):
            continue
        data = {n for n in wired if re.fullmatch(re.escape(prefix) + r"DQ?\d+", n)}
        parts = Counter(p.refdes for p in board.pads if p.net in data)
        ends = [ref for ref, n in parts.items() if n >= MIN_DQ // 2]
        chips = {*ends} - {max(ends, key=lambda ref: (sizes[ref], ref), default="")}
        near = {p.net for p in board.pads if p.refdes in chips and p.net}
        new = {
            n: f"{sheet}/{n.rpartition('/')[2]}"
            for n in wired
            if n in near and not n.startswith(f"{sheet}/") and "/" in n and n.rpartition("/")[2].startswith(local)
        }
        taken = {*wired} & {*new.values()}
        if not new or taken or len({*new.values()}) < len(new):
            continue
        names = [new.get(n, n) for n in wired]
        ddr4 = any(re.match(re.escape(prefix) + r"(?:~\{)?(?:BG\d|ACT)", n) for n in names)
        fits = _lane_nets(_ca_pack(prefix, names) or ("ddr4" if ddr4 else "ddr3"), prefix, names)
        out |= {n: a for n, a in new.items() if a in fits}
    return dict(sorted(out.items()))


def build(board: Board, board_name: str, packs: tuple[str, ...] = ()) -> InitResult:
    """The constraints that the board's net names give; where a memory's balls differ, those count (D-226)."""
    if names := _other_sheets(board):
        read = _build(renamed(board, names), board_name, packs)
        sheets = ", ".join(sorted({n.rpartition("/")[0] + "/" for n in names}))
        note = f"the memory's nets lie on several sheets: {len(names)} nets of {sheets} listed in `names`"
        return _with_names(board, read, names, "the same bus on another sheet of the schematic", [note])
    result = _build(board, board_name, packs)
    if any(p in MEMORY_PACKS for p in packs) or not memories(board):
        return result
    spec = resolve(constraints_from_data(yaml.safe_load(result.text)), board)[0].spec
    given = tuple(p for v in spec.prefixes.values() for p in ((v,) if isinstance(v, str) else v))
    names, notes = aliases(board, spec.groups, given)
    more, low_notes = lp_aliases(board, spec.groups, given)
    if {*names.values()} & {*more.values()}:  # DDR_ for both: a DDR3 or DDR4 bus beside an LPDDR4 one
        more = {n: re.sub(r"([^/]*)$", r"LP\1", a, count=1) for n, a in more.items()}
    names, notes = names | more, [*notes, *low_notes]
    if not names:
        return replace(result, notes=[*result.notes, *notes])
    read = _build(renamed(board, names), board_name, packs)
    return _with_names(
        board, read, names, "what these nets are on the memory's balls, in the words of the packs", notes
    )


def _with_names(board: Board, read: InitResult, names: dict[str, str], why: str, notes: Sequence[str]) -> InitResult:
    """`read`, written for the board under other names, with these `names` listed and the board's own elsewhere."""
    own = {a: n for n, a in names.items()}
    real = {n.name for n in board.nets}
    out: list[str] = []
    for line in read.text.split("\n"):
        if line.startswith("prefixes:"):
            out += [line, f"names:  # {why}"]
            out += [f"  {_q(n)}: {_q(a)}" for n, a in names.items()]
        else:
            out.append(_QUOTED.sub(lambda m: _own_text(m[0], own, real), line))
    return InitResult("\n".join(out), read.packs, [*read.notes, *notes])


def _memory_owner(parts: list[tuple[str, Footprint]], lane: set[str]) -> tuple[str, Footprint] | None:
    """The first FPGA; a processor (D-293) where there is none, or where it has the memory and the FPGA has not."""
    logic = next((p for p in parts if not FAMILIES[p[0]].processor), None)
    cpus = [p for p in parts if FAMILIES[p[0]].processor]
    if logic and any(pad.net in lane for pad in logic[1].pads):
        return logic
    return next((p for p in cpus if any(pad.net in lane for pad in p[1].pads)), logic or next(iter(cpus), None))


def _reach(board: Board, lane: set[str]) -> set[str]:
    """`lane` and the nets behind its series resistors, whatever they are called."""
    return lane | {n for chain in set(board.tie_chains().values()) if lane & {*chain} for n in chain}


def _other_controller(board: Board, part: Footprint, lane: set[str]) -> Footprint | None:
    """The part that has the data nets `lane` when `part`, which init knows, is not on them, not behind a series
    resistor either (D-304). A memory is no controller: by its balls, as a DIMM socket or by its size."""
    reach = _reach(board, lane)
    on = Counter(p.refdes for p in board.pads if p.net in reach)
    if any(p.net in reach for p in part.pads):
        return None
    known = memories(board)
    others = [
        fp
        for fp in board.footprints
        if on[fp.refdes] >= MIN_DQ
        and len(fp.pads) > DRAM_PADS
        and fp.refdes not in known
        and not _is_dimm(board, fp.refdes)
    ]
    return max(others, key=lambda fp: (on[fp.refdes], fp.refdes), default=None)


def _bus_maker(board: Board, parts: list[tuple[str, Footprint]], lane: set[str]) -> tuple[str, Footprint] | None:
    """The known part whose limits the bus with the nets `lane` gets."""
    own = _memory_owner(parts, _reach(board, lane))
    return None if own and _other_controller(board, own[1], lane) else own


def _own_text(quoted: str, own: dict[str, str], real: set[str]) -> str:
    """A quoted net, glob of one net or pair base of the read names -> the board's own."""
    text = re.sub(r"\[([*?\[])\]", r"\1", quoted[1:-1].replace('\\"', '"').replace("\\\\", "\\"))
    if text in own:
        return _q(_glob(own[text]))
    mine = own_base(text, own, real)
    return quoted if mine == text else _q(mine)


def _build(board: Board, board_name: str, packs: tuple[str, ...] = ()) -> InitResult:
    nets = sorted(n.name for n in board.nets)
    notes: list[str] = []
    forced = next((p for p in packs if p in MEMORY_PACKS), None)
    pads_on = Counter(p.net for p in board.pads)
    wired = [n for n in nets if pads_on[n] > 1]  # a controller's unused DQ16 is no bus
    mem = memory_pack(wired, forced)
    sdr = mem is not None and not forced and mem[0] not in CA_PACKS and not _strobed(wired) and not memories(board)
    if sdr:
        mem = None
    if mem and not forced and (low := _lp_by_balls(board, mem[1], wired)):
        mem = (low, mem[1])
    parts = [(k, fp) for fp in board.footprints for k, f in FAMILIES.items() if f.part.search(fp.value + fp.lib_id)]
    fpga = _memory_owner(parts, _reach(board, _lane_nets(*mem, wired)) if mem else set())
    family = FAMILIES[fpga[0]] if fpga else None
    other = _other_controller(board, fpga[1], _lane_nets(*mem, wired)) if mem and fpga and not forced else None
    if other and family and family.processor:
        fpga = family = None
    maker = None if other else family  # whose limits the memory gets
    kind = "T2"  # memory type for the T2 group name
    if mem:
        kind = f"{mem[0].split('-')[-1].upper()}_T2"
        vendor = maker.memory.get(mem[0]) if maker and not forced else None
        if vendor and fpga and maker:
            notes.append(
                f"memory pack {vendor}: {maker.label} {fpga[1].refdes} found ({mem[0]} holds other vendors' values)"
            )
            mem = (vendor, mem[1])
    bus_packs: list[tuple[str, str]] = []  # several buses or tie-cut trunks (D-141)
    if mem and not forced:
        prefixes = buses(wired)
        tied = {n for n in board.tie_chains() if any(x and n.startswith(x) for x in prefixes)}
        makers: dict[str, tuple[str, Footprint] | None] = {}
        packs_of: list[tuple[str, str]] = []
        for x in prefixes:
            data = _lane_nets(_ca_pack(x, wired) or (LP_PACK if _command_bus(x, wired) else "ddr3"), x, wired)
            own = makers[x] = _bus_maker(board, parts, data)
            f = FAMILIES[own[0]] if own else None
            ddr3, ps_pack = (f.memory.get("ddr3", "ddr3"), f.ps_pack) if f else ("ddr3", None)
            pk = _bus_pack(board, x, nets, own[1].refdes if own else None, ddr3, ps_pack)
            if x == mem[1] or tied or pk in (PS_PACK, *CA_PACKS) or _has_addresses(x, nets):
                packs_of.append((f.memory.get(pk, pk) if f else pk, x))
        for pk, x in packs_of:
            data = {n for n in nets if re.fullmatch(re.escape(x) + r"DQ\d+", n)}
            own = makers[x]
            ps_pack = FAMILIES[own[0]].ps_pack if own else None
            if ps_pack and own and pk == "ddr3" and data and on_processor(own[1], data) is None:
                notes.append(
                    ToFill(
                        f"bus {x or 'DQ'}: {own[1].refdes} has no pin functions and a package not known here: its "
                        f"processor and logic sides look alike, {pk} is used. Give --pack {ps_pack} if the memory is "
                        "the processor's"
                    )
                )
        clock_buses = _clock_buses(packs_of, wired)
        packs_of += clock_buses
        notes += [
            f"bus {x} ({pk}): the clock of the other buses on this sheet, taken for them all" for pk, x in clock_buses
        ]
        if tied or len(packs_of) > 1 or any(pk == PS_PACK for pk, _ in packs_of):  # else one bus, as before (D-141)
            bus_packs = packs_of
    includes: list[str] = []
    if bus_packs:
        includes += list(dict.fromkeys(pk for pk, _ in bus_packs))
    elif mem:
        includes.append(mem[0])
    else:
        starts = sorted({m[1] for n in wired if (m := re.fullmatch(r"(.*?)CA(?:_?[A-D])?0(?:_[A-D])?", n))})
        if buses_of := [p for p in starts if _command_bus(p, wired)]:
            shown = ", ".join(f"{p}CA0 to CA{max(_command_bus(p, wired))}" for p in buses_of)
            notes.append(
                ToFill(
                    f"no memory pack: {shown} are the command nets of an LPDDR or DDR5 memory for which no pack has "
                    "limits; write groups by hand"
                )
            )
        elif sdr:
            notes.append(
                ToFill(
                    "no memory pack: DQ<n> nets but no net called DQS on the board: SDR SDRAM, HyperRAM or flash, for "
                    "which no pack has limits; for a DDR memory whose strobes have other names give --pack"
                )
            )
        else:
            notes.append(
                ToFill(
                    f"no memory pack: no {MIN_DQ} nets that fit the DQ<n> lane pattern have a strobe pair or addresses "
                    "beside them; write groups by hand"
                )
            )
    if fpga and family and family.pack:
        includes.append(family.pack)
    elif fpga and family and not family.processor:
        notes.append(
            f"fpga {fpga[1].refdes}: no {family.label} family pack (I/O standards) yet; t2.fpga_pins needs one"
        )
    elif not family:
        known = ", ".join(f.label for f in FAMILIES.values() if not f.processor)
        notes.append(
            ToFill(
                f"no FPGA family pack: no footprint names a known part ({known}); add an fpga entry by hand for "
                "t1.skew die delay and t2.fpga_pins"
            )
        )
        if mem and not forced and not other:
            notes.append(
                f"memory pack {mem[0]}: its limits are AMD's for its own memory controllers, and no such part was "
                "found; compare them with the guide of your controller's maker"
            )
    if mem and other:
        notes.append(
            f"memory pack {mem[0]}: the memory is on {other.refdes} ({other.value}), for which no pack has limits; "
            "these are AMD's for its own memory controllers, compare them with the guide of its maker"
        )
    elif fpga and family and family.amd and fpga[0] != "ultrascale" and LP_PACK in includes and not forced:
        notes.append(
            f"memory pack {LP_PACK}: its limits are AMD's for the processor side of Zynq UltraScale+; compare them "
            f"with the guide for {fpga[1].refdes}"
        )
    elif (
        fpga
        and fpga[0] != "versal"
        and family
        and family.amd
        and not forced
        and (new := [p for p in includes if p in VERSAL_PACKS])
    ):
        notes.append(
            f"memory pack {', '.join(new)}: its limits are AMD's for Versal; compare them with the guide for "
            f"{fpga[1].refdes}"
        )
    elif fpga and fpga[0] == "versal" and not forced and (older := [p for p in includes if p in ("ddr3", "ddr4")]):
        notes.append(
            f"memory pack {', '.join(older)}: its limits are those of UG583 for older parts; UG863, the guide for "
            f"{fpga[1].refdes}, has its own for this memory"
        )
    elif fpga and family and not family.amd and not forced and (ours := [p for p in includes if p in AMD_PACKS]):
        notes.append(
            f"memory pack {', '.join(ours)}: its limits are AMD's for its own memory controllers; compare them with "
            f"the guide for {fpga[1].refdes}"
        )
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
    rank_lines: list[str] = []
    if mem:
        each = bus_packs or [mem]
        of: dict[str, list[str]] = defaultdict(list)
        for pk, x in each:
            of[pk].append(_q(x))
        given = (f"{pk}: {xs[0] if len(xs) == 1 else '[' + ', '.join(xs) + ']'}" for pk, xs in of.items())
        lines.append(f"prefixes: {{{', '.join(given)}}}")
        bases = _chain_bases(board) if bus_packs else {}
        in_chain = {n for c in bases.values() for n in c}
        named = sorted({*bases, *(n for n in nets if n not in in_chain)})  # a chain counts once, by its base
        for pk, x in each:
            mine = _lane_nets(pk, x, nets)
            lane |= mine
            for base in _lane_nets(pk, x, named) if bases else ():
                lane |= set(bases.get(base, ()))  # every part of a cut net, for the T2 checks (D-177)
            fits = _lane_nets(pk, x, named) if bases else mine
            left = [n[len(x) :] for n in named if x and n.startswith(x) and n not in fits]
            if left:
                shown = ", ".join(left[:LEFT_SHOWN]) + (
                    f", +{len(left) - LEFT_SHOWN} more" if len(left) > LEFT_SHOWN else ""
                )
                notes.append(f"{len(left)} nets under prefix {x} fit no {pk} pattern ({shown}); group them by hand")
    pads = Counter(p.refdes for p in board.pads if p.net in lane)
    second = ""  # the memory at the other end
    if len(pads) >= 2:
        first = fpga[1].refdes if fpga and fpga[1].refdes in pads else _controller(board, pads)
        known = memories(board)  # before a second controller on the same nets
        second = next(
            r for r, _ in sorted(pads.items(), key=lambda kv: (kv[0] not in known, -kv[1], kv[0])) if r != first
        )
        topology: Topology = "component"
        if mem and not bus_packs and _is_module(board, second, mem[0]):
            if "dimm" in load_pack(find_pack(mem[0])).topologies:
                topology = "dimm"
                lines.append(f"topology: {{{mem[0]}: dimm}}")
                notes.append(f"topology: {second} is a DIMM socket; {mem[0]} limits for FPGA to DIMM used")
            else:
                notes.append(f"topology: {second} is a DIMM socket, but {mem[0]} has only component limits")
        each = bus_packs or ([mem] if mem else [])
        dimms = _dimm_packs(board, bus_packs, first)[0] if bus_packs else {pk for pk, _ in each if topology == "dimm"}
        pins = _pin_lanes(board, each, first, dimms)
        lane |= pins.nets
        notes += pins.notes
        ends = "".join(f"{_q(k)}: [{a}, {b}], " for k, (a, b) in pins.endpoints.items() if b != second or bus_packs)
        ranks = _ranks(board, mem[0], mem[1], nets, (first, second), pads, topology) if mem and not bus_packs else None
        if bus_packs:
            dimms, dimm_notes = _dimm_packs(board, bus_packs, first)
            notes += dimm_notes
            if dimms:
                lines.append(f"topology: {{{', '.join(f'{pk}: dimm' for pk in sorted(dimms))}}}")
            tied_ends, rank_lines, tied_notes = _tied_buses(board, bus_packs, first, dimms)
            notes += tied_notes
            shown = ", ".join(f"{_q(k)}: [{a}, {b}]" for k, (a, b) in tied_ends.items() if k not in pins.endpoints)
            lines.append(f"endpoints: {{{ends}{shown}}}")
        elif ranks:
            rank_lines = ranks[1]
            notes += ranks[2]
            lines.append(f'endpoints: {{{ends}"*_R1": [{first}, {ranks[0]}], "*": [{first}, {second}]}}')
            notes.append(f"ranks: {second} (rank 0) and {ranks[0]} (rank 1, groups *_R1) share the lane nets")
        else:
            flyby = _flyby(board, mem[0], mem[1], nets, (first, second), lane, topology) if mem else None
            extra = ""
            if flyby:
                rank_lines = flyby[1]
                notes += flyby[2]
                extra = "".join(f'"{k}": [{a}, {b}], ' for k, (a, b) in flyby[0].items() if k not in pins.endpoints)
            lines.append(f'endpoints: {{{ends}{extra}"*": [{first}, {second}]}}')
        rank_lines += pins.lines
    elif mem:
        notes.append(ToFill("endpoints: lane nets reach fewer than two footprints; set endpoints by hand"))
    limits: list[ToFill] = []  # said last: the board can be checked without them
    rated = [p for p in includes if load_pack(find_pack(p)).derating] if fpga and family and family.amd else []
    if rated and fpga:
        blank = ", ".join(f"{p}: {{fpga: , memory: , actual: }}" for p in rated)
        lines.append(f"# data_rate: {{{blank}}}  # Mb/s; without it the limits of the highest rate count")
        parts_seen = _valued(board, (fpga[1].refdes, *sorted(memories(board), key=_natural), second))
        limits.append(
            ToFill(
                f"data_rate: the {' and '.join(rated)} limits are those for the highest rate; more is allowed below "
                "it. Fill the commented line with the highest rate of the FPGA's speed grade (data sheet), the rating "
                f"of the memory (1600 for DDR3-1600) and the rate used; on the board: {parts_seen}"
            )
        )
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
        notes.append(
            ToFill("no plane layer found from zones; t2.layer_role and t2.reference_plane will skip without `layers`")
        )
    gnd = next((p for _, role, plane in roles if role == "plane" for p in plane if "GND" in p.upper()), None)
    if lane and gnd:
        name = kind
        over = [gnd]
        supply = _supply_plane(board, lane, roles) if not maker or maker.processor else None
        if supply and family and any(p in ST_PACKS for p in includes):
            over.append(supply[0])
            notes.append(
                f"group {name}: {supply[0]}, the memory's supply, is a reference beside {gnd}: ST's guides put its "
                f"plane under the memory nets (power plane rules); here on {', '.join(supply[1])}"
            )
        elif supply and any(p in TI_PACKS for p in includes):
            over.append(supply[0])
            notes.append(
                f"group {name}: {supply[0]}, the memory's supply, is a reference beside {gnd}: TI's guides allow it "
                f"under the memory nets but prefer ground (Table 1-1, PS4 and note 1); here on {', '.join(supply[1])}"
            )
        elif supply:
            notes.append(
                f"group {name}: reference is {gnd} alone; {supply[0]}, the memory's supply, has a plane on "
                f"{', '.join(supply[1])}: add it to `reference` if your controller's guide lets memory nets run over it"
            )
        lines += [
            "",
            "groups:",
            f"  - name: {name}",
            f"    nets: [{', '.join(_q(_glob(n)) for n in sorted(lane))}]",
            f"    reference: [{', '.join(_q(n) for n in over)}]",
            "    verified: false",
            f"    source: {src}{_q('lane nets over the largest ground plane (guess: check)')}}}",
        ]
        limits += [
            ToFill(
                f"group {name}: no max_stub and max_return_via (limits from your guideline); without them t2.via_stub "
                "and t2.return_via only list the longest stubs and the farthest return vias"
            ),
            ToFill(
                f"group {name}: no rise_time and max_crosstalk; t2.crosstalk skips without rise_time (fastest edge "
                "from the memory data sheet's output slew rate) and only lists the largest noise without "
                "max_crosstalk, a limit from your guideline (docs/constraints.md)"
            ),
        ]
    if rank_lines:
        if "groups:" not in lines:
            lines += ["", "groups:"]
        lines += rank_lines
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
            ToFill(
                f"fpga {fp.refdes}: no package_delays or {family.pin_files}; "
                "add them for t1.skew die delay and t2.fpga_pins"
            )
        )
    if fpga and family and family.processor:
        if any(p in ST_PACKS for p in includes) and not any(p.die_length for p in fpga[1].pads if p.net in lane):
            limits.append(
                ToFill(
                    f"{fpga[1].refdes}: its pads store no die length; ST's limits count the package (the tables in its "
                    "routing examples), so enter them as pad to die length in KiCad; until then only the board counts"
                )
            )
        cpu, counted = (
            fpga[1],
            [p for p in includes if p in TI_PACKS and load_pack(find_pack(p)).templates[0].with_package],
        )
        if counted and not any(p.die_delay for p in cpu.pads if p.net in lane):
            limits.append(
                ToFill(
                    f"{cpu.refdes}: no package delays; TI's limits for this memory count the package. For AM62x and "
                    "AM62A/P/D the last section of TI's guide lists them, for J722S the IBIS model has them: write "
                    f"`pin,min_ps,max_ps` lines to a file and add `fpga: [{{name: CPU, refdes: {cpu.refdes}, family: "
                    f"{fpga[0]}, package_delays: <file>, source: ...}}]`; until then the findings are warnings"
                )
            )
    elif die_lines := _die_hint(board, fpga[1].refdes if fpga else None, fpga[0] if fpga else "", lane):
        lines += ["", *die_lines]
        notes.append(
            ToFill(
                f"fpga {fpga[1].refdes if fpga else ''}: its pads store die lengths, which count in ps only with "
                "die_length_ps_per_mm (the commented entry at the end); without it t1.skew judges the board part alone"
            )
        )
    if fpga and fpga[0] == "versal" and any(p in VERSAL_PACKS for p in includes):
        limits.append(
            ToFill(
                f"{fpga[1].refdes}: no package delays; AMD's limits for this memory count the package (UG863). Export "
                "them from Vivado (File > Export > Export I/O Ports, CSV) and add `fpga: [{name: FPGA, refdes: "
                f"{fpga[1].refdes}, "
                "family: versal, package_delays: <file>, source: ...}]`; until then the findings are warnings"
            )
        )
    if includes and (board.stackup is None or board.stackup.made_up is not None):
        what = "the stackup is the one KiCad fills in itself" if board.stackup else "the board has no stackup"
        limits.append(
            ToFill(
                f"{what}: enter yours (KiCad: Board Setup > Physical Stackup); delays, impedance and via stubs "
                "rest on it"
            )
        )
    if includes and board.zones and all(z.fills is None for z in board.zones):
        limits.append(ToFill("no zone is filled: fill them (KiCad: key B) and save, or no gap in a plane is seen"))
    if mask_lines := _mask_hint(board):
        lines += ["", *mask_lines]
        limits.append(
            ToFill("solder mask: the board gives no thickness or no eps_r; fill solder_mask for solved outer speeds")
        )
    return InitResult("\n".join(lines) + "\n", includes, [*notes, *limits])
