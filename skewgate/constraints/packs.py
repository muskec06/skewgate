# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Rule packs: `includes: [ddr3, artix7]` in constraints.yaml.

Packs live in the repository's rules/ folder (or next to the constraints
file). Entries of later packs replace same-named entries of earlier ones;
the board's own constraints replace pack entries of the same name. Lane
groups are derived from net names when the board is known (`resolve`).
"""

from __future__ import annotations

import fnmatch
import functools
import re
from collections import Counter, defaultdict
from collections.abc import Container, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

from skewgate.board.model import Board
from skewgate.constraints.model import Constraints, ConstraintsError, validate_file
from skewgate.constraints.pairs import complement, find_pair, is_net_or_pair, pair_base, pair_names
from skewgate.constraints.schema import ConstraintSet, Derive, Group, Limit, PackFile
from skewgate.report.model import Finding

# Installed wheel: skewgate/rules; source checkout: <repo>/rules (D-051).
_PACKAGED = Path(__file__).resolve().parents[1] / "rules"
RULES_DIR = _PACKAGED if _PACKAGED.is_dir() else Path(__file__).resolve().parents[2] / "rules"
_NAME = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
_DQ = re.compile(r"DQ\d+")
_STROBE = re.compile(r"[LU]?DQS")
_SECTIONS = ("layers", "impedance", "net_classes", "groups", "spacing", "decoupling", "io_standards", "fpga")


def find_pack(name: str, base: Path | None = None) -> Path:
    if not _NAME.match(name):
        raise ConstraintsError(f"include {name!r}: pack names are lower-case words (e.g. ddr3)")
    for folder in (base, RULES_DIR):
        if folder is not None and (folder / f"{name}.yaml").is_file():
            return folder / f"{name}.yaml"
    raise ConstraintsError(f"include {name!r}: no {name}.yaml next to the constraints or in {RULES_DIR}")


def load_pack(path: Path) -> PackFile:
    pack = validate_file(path, PackFile)
    if pack.derive_from is None:
        return pack
    base = validate_file(find_pack(pack.derive_from, path.parent), PackFile)
    try:
        if not base.derive:
            raise ValueError(f"derive_from: pack {pack.derive_from} has no derive rules of its own")
        pack.check_derive(base.derive)
    except ValueError as exc:
        raise ConstraintsError(f"{path}: {exc}") from exc
    derive = (d.model_copy(update={"relative_to": None}) if d.template in pack.within else d for d in base.derive)
    return pack.model_copy(update={"derive": tuple(derive)})


def data_is_d(nets: Iterable[str], prefix: str) -> bool:
    """The data nets of the bus `prefix` are called D<n>: it has strobes and no DQ<n> (D-225)."""
    local = [n[len(prefix) :] for n in nets if n.startswith(prefix)]
    return any(_STROBE.match(n) for n in local) and not any(_DQ.fullmatch(n) for n in local)


@functools.cache
def _without_prefix(pattern: str) -> re.Pattern[str]:
    """A member regex without its `prefix` group, for names without their bus prefix (else DM_DBI1 has prefix DM_)."""
    start = pattern.find("(?P<prefix>")
    depth = 0
    for i in range(max(start, 0), len(pattern)):
        depth += {"(": 1, ")": -1}.get(pattern[i], 0) if pattern[i - 1 : i] != "\\" else 0
        if start >= 0 and depth == 0:
            return re.compile(pattern[:start] + pattern[i + 1 :])
    return re.compile(pattern)


def match_net(
    rx: re.Pattern[str], net: str, bus: str | None = None, d_is_dq: bool = False
) -> tuple[re.Match[str], str] | None:
    """Match a pack member regex against a net name; (match, prefix). With `bus` only nets of that prefix match,
    whatever it ends with (`/S0S` of /S0SDQ0, D-225); `d_is_dq` reads its D<n> as DQ<n>.

    A KiCad sheet path (`/FPGA-DDR3L/DQ0`) is not part of the pin name the packs describe: the
    regex is matched on the part after the last '/', and the path is put in front of the prefix
    (prefix `/FPGA-DDR3L/`).
    """
    if bus is not None:
        local = net[len(bus) :]
        if d_is_dq and re.fullmatch(r"D\d+", local):
            local = f"DQ{local[1:]}"
        m = _without_prefix(rx.pattern).fullmatch(local) if net.startswith(bus) else None
        return (m, bus) if m else None
    sheet, local = "", net
    if net.startswith("/"):
        cut = net.rindex("/") + 1
        sheet, local = net[:cut], net[cut:]
    m = rx.fullmatch(local)
    if m is None:
        return None
    return m, sheet + (m.groupdict().get("prefix") or "")


def _escape(net: str) -> str:
    return re.sub(r"([*?\[])", r"[\1]", net)


def _unescape(glob: str) -> str:
    return re.sub(r"\[([*?\[])\]", r"\1", glob)


def _bits(nets: Iterable[str], prefix: str) -> int:
    """Data nets per strobe pair of the bus: 4 when it has two strobes for each byte, else 8."""
    local = [n[len(prefix) :] for n in nets if n.startswith(prefix)]
    data = sum(bool(re.fullmatch(r"(?:DQ|CB)\d+", n)) for n in local)
    strobes = {m[1] for n in local if (m := re.fullmatch(r"DQS(\d+)(?:_[PNTC]|[PN]|\+|-)", n))}
    return 4 if strobes and data <= 5 * len(strobes) else 8


def shared_clock(prefix: str, names: Container[str], nets: Iterable[str]) -> str | None:
    """The one clock pair CK of the sheet of `prefix`, whatever stands before CK: a DDR5 RDIMM has one for its two
    halves (D-307). None without a sheet or with several."""
    sheet = prefix[: prefix.rfind("/") + 1]
    bases = {pair_base(n) for n in nets if sheet and n.startswith(sheet) and complement(n, names)}
    fits = [b for b in bases if re.search(r"(?<![A-Za-z])(?:CK|CLK)\d?$", b) and find_pair(b, names)]
    return fits[0] if len(fits) == 1 else None


def derive_groups(
    pack: PackFile, derive: Derive, nets: list[str], only_prefix: str | None = None, bus: str = ""
) -> tuple[list[Group], list[str]]:
    """One group per lane found in the board's net names, from a pack template.

    With `only_prefix`, nets whose `prefix` group differs are left out. `bus` (from `bus_labels`) ends the names.
    """
    template = next(t for t in pack.templates if t.name == derive.template)
    lanes: dict[int, set[str]] = defaultdict(set)
    prefixes: dict[int, set[str]] = defaultdict(set)
    d_is_dq = only_prefix is not None and data_is_d(nets, only_prefix)
    for member in derive.members:
        rx = re.compile(member.regex)
        for net in nets:
            hit = match_net(rx, net, only_prefix, d_is_dq)
            if hit is None:
                continue
            m, pre = hit
            found = m.groupdict().get(member.lane_from) if member.lane_from else None
            if member.lane_names:
                if found not in member.lane_names:
                    continue
                lane = member.lane_names[found]
            else:
                lane = int(found) // member.per if found is not None else 0
            lanes[lane].add(net)
            prefixes[lane].add(pre)
    groups: list[Group] = []
    notes: list[str] = []
    names = set(nets)
    shares = "{shared_clock}" in f"{derive.relative_to}|{derive.clock}"

    def clock_of(prefix: str) -> str:
        return (shares and shared_clock(prefix, names, nets)) or "one clock pair of the sheet"

    def pick(spec: str, fields: Mapping[str, object], lettered: bool) -> tuple[str | None, list[str]]:
        """First `a|b` option that is a net or a pair (_P/_N, _T/_C, +/-) on the board, and all options."""
        every = spec.split("|")
        useful = [o for o in every if lettered or "{lane_name}" not in o] or every
        options = [o.format(**fields) for o in useful]
        return next((o for o in options if is_net_or_pair(o, names)), None), options

    for lane in sorted(lanes):
        name = derive.name.format(lane=lane) + bus
        pre = sorted(prefixes[lane])
        if len(pre) > 1:
            shown = ", ".join(p or "(none)" for p in pre)
            notes.append(f"{pack.pack.name}: {name} mixes net prefixes {shown}; set prefixes.{pack.pack.name}")
        named = {v: k for m in derive.members for k, v in sorted(m.lane_names.items(), reverse=True)}
        lane_name = named.get(lane, str(lane))

        lettered = lane in named
        if derive.bits and derive.bits != _bits(nets, pre[0]):
            continue
        # x4 memories: DQ0 to DQ3 go with DQS0, DQ4 to DQ7 with DQS5 (five bytes in half a DDR5 DIMM)
        fields = {
            "lane": lane,
            "lane_name": lane_name,
            "prefix": pre[0],
            "x4": lane // 2 + 5 * (lane % 2),
            "shared_clock": clock_of(pre[0]),
        }

        rel = None
        if derive.relative_to:
            rel, options = pick(derive.relative_to, fields, lettered)
            if rel is None and derive.only_with_reference:
                continue
            if rel is None and template.max_skew is not None:
                notes.append(f"{pack.pack.name}: {name} has no {' or '.join(options)} on the board; window skew used")
        update: dict[str, object] = {"name": name, "nets": tuple(_escape(n) for n in sorted(lanes[lane]))}
        update["relative_to"] = rel
        # a template that holds its nets behind the clock instead of around it takes the reference as its clock
        behind = template.clock is not None and template.max_skew is None
        if behind:
            update["relative_to"] = None
        if clocks := derive.clock or (derive.relative_to if behind else None):
            clock, options = pick(clocks, fields, lettered)
            update["clock"] = clock
            if clock is None:
                update.update(min_clock_lag=None, max_clock_lag=None)
                notes.append(
                    f"{pack.pack.name}: {name} has no {' or '.join(options)} on the board; clock lag not checked"
                )
        groups.append(template.model_copy(update=update))
    return groups, notes


def own_base(base: str, own: Mapping[str, str], names: Container[str]) -> str:
    """The board's name for the net or pair `base` of the read names; `own`: read name -> the board's name. Two nets
    that are no pair by name: the true one alone."""
    if base in own:
        return own[base]
    pair = next(((p, n) for p, n in pair_names(base) if p in own or n in own), None)
    if pair is None:
        return base
    real = (own.get(pair[0], pair[0]), own.get(pair[1], pair[1]))
    # either way round: the net called X+ may be on the complement ball
    bases = (pair_base(n) for n in real)
    return next((b for b in bases if set(find_pair(b, names) or ()) == set(real)), real[0])


def _own_group(g: Group, own: Mapping[str, str], names: Container[str], notes: list[str]) -> Group:
    """A derived group with the board's own net names."""
    update: dict[str, object] = {"nets": tuple(_escape(own.get(n, n)) for n in (_unescape(x) for x in g.nets))}
    for f in ("relative_to", "clock"):
        base: str | None = getattr(g, f)
        mine = own_base(base, own, names) if base is not None else None
        if mine != base and base not in own and mine and mine in names and find_pair(mine, names) is None:
            notes.append(f"{g.name}: the two nets read as the pair {base} are no pair by name; {f} is {mine} alone")
        update[f] = mine
    return g.model_copy(update=update)


def bus_labels(buses: list[tuple[PackFile, str | None]], nets: list[str]) -> list[str]:
    """What each bus's group names end in: nothing, or `_<prefix>` for buses that would give a name twice (D-215).

    `buses` are packs with a net-name prefix; a pack without one takes any net and keeps its names.
    """
    names = [
        {g.name for d in pack.derive for g in derive_groups(pack, d, nets, pre)[0]} if pre is not None else set[str]()
        for pack, pre in buses
    ]
    out: list[str] = []
    for i, (_, pre) in enumerate(buses):
        clash = any(names[i] & other for k, other in enumerate(names) if k != i)
        text = re.sub(r"[^0-9A-Za-z]+", "_", pre or "").strip("_") or f"BUS{i}"
        label = f"_{text}" if clash else ""
        out.append(f"{label}_{i}" if label and label in out else label)
    return out


def _known_layers(spec: ConstraintSet, board: Board) -> ConstraintSet:
    """The board's own entries may name layers as the file of another tool does (D-263)."""
    ours = {name: model for model, name in board.layer_aliases.items() if name not in board.copper_layers}

    def known(pattern: str) -> tuple[str, ...]:
        if pattern in ours:
            return (ours[pattern],)
        if any(fnmatch.fnmatchcase(layer, pattern) for layer in board.copper_layers):
            return (pattern,)
        return tuple(m for name, m in ours.items() if fnmatch.fnmatchcase(name, pattern)) or (pattern,)

    layers = tuple(r.model_copy(update={"name": ours.get(r.name, r.name)}) for r in spec.layers)
    twice = sorted(n for n, k in Counter(r.name for r in layers).items() if k > 1)
    if twice:
        raise ConstraintsError(f"layers: {', '.join(f'{n} ({board.layer_aliases[n]})' for n in twice)} has two entries")
    targets = tuple(
        t.model_copy(update={"layers": tuple(dict.fromkeys(m for p in t.layers for m in known(p)))})
        for t in spec.impedance
    )
    return spec.model_copy(update={"layers": layers, "impedance": targets}) if ours else spec


def _same(a: Limit | None, b: Limit | None) -> bool:
    return a is not None and b is not None and (a.value, a.unit, a.source) == (b.value, b.unit, b.source)


def _derated(pack: PackFile) -> list[tuple[str, Limit]]:
    """Templates of the pack whose skew limit follows the data rate, with the limit they have now."""
    skews = {t.name: t.max_skew for t in pack.templates}
    return [(t, lim) for d in pack.derating for t in d.templates if (lim := skews[t]) is not None]


@dataclass(frozen=True)
class RateOpen:
    """A pack that has limits for lower rates, and constraints that do not say the rate."""

    pack: str
    limits: tuple[tuple[Limit, float], ...]  # the limit in force, the widest one of its table
    document: str

    def could_pass(self, f: Finding) -> bool:
        """The finding is on a limit of the pack and within the widest one."""
        return f.rule_id == "t1.skew" and any(
            f.source == str(lim.source) and f.limit == round(lim.value, 3) and (f.measured or 0) <= widest
            for lim, widest in self.limits
        )


def rates_open(constraints: Constraints) -> list[RateOpen]:
    spec = constraints.spec
    base = Path(constraints.source).parent if constraints.source else None
    out: list[RateOpen] = []
    for name in spec.includes:
        pack = load_pack(find_pack(name, base))
        if name in spec.data_rate or not pack.derating:
            continue
        now = dict(_derated(pack.for_topology(spec.topology.get(name, "component"))))
        limits = tuple((now[t], d.widest()) for d in pack.derating for t in d.templates if t in now)
        out.append(RateOpen(name, limits, pack.derating[0].source.document))
    return out


def resolve(constraints: Constraints, board: Board) -> tuple[Constraints, list[str]]:
    """Merge included packs (and their derived lane groups) under the board's constraints."""
    spec = _known_layers(constraints.spec, board)
    if not spec.includes:
        return constraints.model_copy(update={"spec": spec}), []
    base = Path(constraints.source).parent if constraints.source else None
    merged: dict[str, dict[str, object]] = {section: {} for section in _SECTIONS}
    notes: list[str] = []
    nets = sorted(n.name for n in board.nets)
    packs: list[PackFile] = []
    for name in spec.includes:
        pack = load_pack(find_pack(name, base))
        topology = spec.topology.get(name, "component")
        try:
            pack = pack.for_topology(topology)
        except ValueError as exc:
            raise ConstraintsError(f"topology: {exc}") from exc
        if topology != "component":
            notes.append(f"{name}: topology {topology}, the pack's limits for an FPGA routed to a DIMM socket")
        if rate := spec.data_rate.get(name):
            before = _derated(pack)
            try:
                pack = pack.for_rate(rate)
            except ValueError as exc:
                raise ConstraintsError(f"data_rate: {exc}") from exc
            now = dict(_derated(pack))
            # init writes the pack's limit into the groups of each fly-by device or rank: they follow the rate too
            taken = {g.name: now[t] for g in spec.groups for t, lim in before if _same(g.max_skew, lim)}
            groups = (g.model_copy(update={"max_skew": taken.get(g.name, g.max_skew)}) for g in spec.groups)
            spec = spec.model_copy(update={"groups": tuple(groups)})
            too = f"; also in {len(taken)} group(s) of the board that have the pack's limit" if taken else ""
            limits = ", ".join(f"{t} +/-{lim}" for t, lim in now.items())
            notes.append(f"{name}: skew limits for {rate}: {limits}{too}")
        elif pack.derating:
            tables = "; ".join(d.source.section for d in pack.derating)
            notes.append(
                f"{name}: skew limits for the highest rate; more is allowed below it: set data_rate ({tables})"
            )
        packs.append(pack)
        for section in _SECTIONS:
            for entry in getattr(pack, section):
                merged[section][entry.name] = entry
    own = {read: net for net, read in spec.names.items() if net in nets}
    read = sorted(spec.names.get(n, n) for n in nets)
    if len(set(read)) < len(read):
        twice = ", ".join(sorted(n for n, k in Counter(read).items() if k > 1))
        raise ConstraintsError(f"names: {twice} would stand for two nets")
    unknown = sorted(spec.names.keys() - set(nets))
    if unknown:
        notes.append(f"names: {len(unknown)} net(s) not on the board: {', '.join(unknown[:5])}")
    buses = [(pack, prefix) for pack in packs for prefix in spec.prefixes_of(pack.pack.name)]
    for (pack, prefix), label in zip(buses, bus_labels(buses, read), strict=True):
        for derive in pack.derive:
            groups, derive_notes = derive_groups(pack, derive, read, prefix, label)
            notes += derive_notes
            for g in (_own_group(g, own, set(nets), notes) for g in groups) if own else groups:
                merged["groups"][g.name] = g
    for section in _SECTIONS:
        for entry in getattr(spec, section):
            merged[section][entry.name] = entry
    related = {g.name for g in spec.groups if g.relative_to}
    clocked = {g.name for g in spec.groups if g.clock}  # a board group with its own clock (D-141)
    notes = [
        n
        for n in notes
        if not (n.endswith("clock lag not checked") and any(f": {g} has no " in n for g in clocked))
        and not (n.endswith("window skew used") and any(f": {g} has no " in n for g in related))
    ]
    try:
        new = ConstraintSet.model_validate(
            {
                "version": spec.version,
                "board": spec.board,
                "includes": spec.includes,
                "prefixes": spec.prefixes,
                "names": spec.names,
                "topology": spec.topology,
                "data_rate": spec.data_rate,
                "endpoints": spec.endpoints,
                "solder_mask": spec.solder_mask,
                "t3": spec.t3,
                **{section: tuple(merged[section].values()) for section in _SECTIONS},
            }
        )
    except ValueError as exc:
        raise ConstraintsError(f"merging packs {', '.join(spec.includes)}: {exc}") from exc
    return constraints.model_copy(update={"spec": new}), notes


def unverified_sources(constraints: Constraints) -> list[str]:
    """Sources, as findings name them, that stand only behind entries and limits marked verified: false: init's guesses
    and values nobody compared with the document."""
    seen: dict[str, bool] = {}
    for _, entry in constraints.spec.entries():
        for item in (entry, *(lim for _, lim in entry.limits())):
            if item.source is not None:
                seen[str(item.source)] = seen.get(str(item.source), False) or item.verified
    return sorted(source for source, verified in seen.items() if not verified)


def unverified(constraints: Constraints) -> list[str]:
    """Paths of limits, and of the solder mask's eps_r, marked verified: false."""
    out = [path for path, lim in constraints.spec.limits() if not lim.verified]
    mask = constraints.spec.solder_mask
    return [*out, "solder_mask.eps_r"] if mask and (mask.eps_r or mask.max_eps_r) and not mask.verified else out
