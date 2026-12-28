# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Checks t1.skew (window / relative skew, pair skew, clock lag) and t1.delay_range."""

from __future__ import annotations

import fnmatch
import math
import re
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path

from skewgate.board.delay import StackupDelays
from skewgate.board.length import NetLength, at_speeds, net_lengths
from skewgate.board.model import Board
from skewgate.board.package_delay import PackageDelayError, load_package_delays
from skewgate.checks.registry import CheckResult, SkipCheck, check
from skewgate.constraints.model import Constraints, ConstraintsError
from skewgate.constraints.pairs import complement, find_pair, pair_base, partner
from skewgate.constraints.schema import Group, Limit
from skewgate.report import methods
from skewgate.report.coverage import NO_PACKAGE
from skewgate.report.margins import between, up_to
from skewgate.report.model import Change, DeviceRow, Finding, Margin, Severity, places
from skewgate.sim.outer_speed import SolvedDelays

NOTE = NO_PACKAGE
DIE_NOTE = f"{NOTE}, though the pads store die lengths (set fpga.die_length_ps_per_mm)"
PKG_NOTE = "FPGA package delay included"
LENGTH_NOTE = "package (pad-to-die) length not included"
DIE_LENGTH_NOTE = "die length of the pads included"


@dataclass(frozen=True)
class Member:
    net: str
    delay: float  # routed delay plus FPGA package delay when known
    ps_per_mm: float | None  # of the routed part
    info: NetLength
    package_ps: float | None = None
    pair_mm: float | None = None  # mean length of P and N, where the group's limits are lengths of pairs (D-299)
    microstrip: float | None = None  # what the outer-layer track was divided by (D-302)

    def value(self, unit: str) -> float:
        """Delay, or for "mm" the length: track, via and the pads' die length (D-294)."""
        if unit != "mm":
            return self.delay
        return self.info.length_mm if self.pair_mm is None else self.pair_mm

    def trace(self) -> Member:
        """The part on the board alone: no die length and no package delay."""
        info = replace(self.info, length_mm=self.info.length_mm - self.info.die_mm, die_mm=0.0)
        return replace(self, delay=self.delay - (self.package_ps or 0.0), package_ps=None, info=info, pair_mm=None)

    def note(self, unit: str) -> str:
        if unit == "mm":
            base = DIE_LENGTH_NOTE if self.info.die_mm else LENGTH_NOTE
            base += (
                "" if self.pair_mm is None else f"; the mean of P and N, this net {places(self.info.length_mm, unit)}"
            )
            base += "" if self.microstrip is None else f"; microstrip length divided by {self.microstrip}"
        else:
            base = PKG_NOTE if self.package_ps is not None else DIE_NOTE if self.info.die_mm else NOTE
        series = [t for t in self.info.ties if t.startswith("R")]
        ties = [t for t in self.info.ties if t not in series]
        over = [f"{what} {', '.join(refs)}" for what, refs in (("net ties", ties), ("series", series)) if refs]
        return base + (f"; measured {self.info.path} through {' and '.join(over)}" if over else "")  # D-139, D-172


def package_delays(constraints: Constraints, board: Board) -> dict[str, dict[str, float]]:
    """FPGA refdes -> pin -> package delay (ps), from the fpga entries: the mid of min/max of a
    package_delays file, else the pads' die length times die_length_ps_per_mm (D-045); for other
    footprints whose pads carry a KiCad 10 die_delay, that delay (D-140)."""
    base = Path(constraints.source).parent if constraints.source else Path()
    out: dict[str, dict[str, float]] = {}
    for f in constraints.spec.fpga:
        if not f.package_delays:
            if f.die_length_ps_per_mm is not None:
                per_mm = f.die_length_ps_per_mm
                pads = [p for fp in board.footprints if fp.refdes == f.refdes for p in fp.pads]
                out[f.refdes] = {p.pin: (p.die_length or 0.0) * per_mm for p in pads}
            continue
        if not (base / f.package_delays).exists():
            continue  # user-supplied vendor file absent (D-039, D-096): the note says so
        try:
            table = load_package_delays(base / f.package_delays)
        except (OSError, PackageDelayError) as exc:
            raise ConstraintsError(f"fpga {f.name}: cannot read package delays {f.package_delays}: {exc}") from exc
        delays = {pin: (lo + hi) / 2 for pin, (lo, hi) in table.items()}
        # a maker's table may name the pins by function (TI: DDR0_DQ0); the balls of the board come first
        named = {
            p.pin: delays[p.pin_function]
            for fp in board.footprints
            if fp.refdes == f.refdes
            for p in fp.pads
            if p.pin_function in delays
        }
        out[f.refdes] = {**named, **delays}
    for fp in board.footprints:  # KiCad 10 pad die_delay: the designer's package delays (D-140)
        if fp.refdes not in out and any(p.die_delay is not None for p in fp.pads):
            out[fp.refdes] = {p.pin: p.die_delay or 0.0 for p in fp.pads}
    return out


def missing_package_files(constraints: Constraints) -> list[str]:
    """package_delays files named in the constraints that do not exist (left out of the delay)."""
    base = Path(constraints.source).parent if constraints.source else Path()
    return [
        f.package_delays for f in constraints.spec.fpga if f.package_delays and not (base / f.package_delays).exists()
    ]


def _package_ps(info: NetLength, pkg: dict[str, dict[str, float]]) -> float | None:
    """Sum of package delays at the path ends that sit on an FPGA with a table."""
    total: float | None = None
    for end in info.ends:
        ref, _, pin = end.partition(".")
        if ref in pkg:
            if pin not in pkg[ref]:
                raise ConstraintsError(f"package delays of {ref} have no pin {pin} (net {info.net})")
            total = (total or 0.0) + pkg[ref][pin]
    return total


def _delay(info: NetLength, pkg: dict[str, dict[str, float]]) -> float:
    """Routed delay plus package delay; not a number without a stackup."""
    return math.nan if info.delay_ps is None else info.delay_ps + (_package_ps(info, pkg) or 0.0)


LOST = "\0"  # in place of a net name: the net the group is compared with is not routed through
type _Left = dict[str, set[str]]  # why nets are not judged -> their names
type _Lengths = dict[tuple[str, str] | None, dict[str, NetLength]]  # endpoints -> net -> its length


def matched_nets(board: Board, constraints: Constraints) -> dict[str, list[str]]:
    names = sorted(n.name for n in board.nets)
    out: dict[str, list[str]] = {}
    for g in constraints.spec.groups:
        globs = [p for p in g.nets if set(p) & set("*?[")]
        plain = set(g.nets) - set(globs)
        out[g.name] = [n for n in names if n in plain or any(fnmatch.fnmatchcase(n, p) for p in globs)]
    return out


def _measure(board: Board, constraints: Constraints, delays: SolvedDelays) -> _Lengths:
    """The routed length and delay of every net the groups need."""
    spec = constraints.spec
    groups = list(spec.groups)
    if not groups:
        raise SkipCheck("no delay groups in constraints")
    names = {n.name for n in board.nets}
    matched = matched_nets(board, constraints)
    by_ends: _Lengths = {}
    for ends in {spec.endpoints_for(g.name) for g in groups}:
        mine = [g for g in groups if spec.endpoints_for(g.name) == ends]
        wanted = sorted({n for g in mine for n in matched[g.name]} | reference_nets(mine, names))
        by_ends[ends] = {r.net: r for r in net_lengths(board, wanted, ends, delays)}
    return by_ends


def _members(
    board: Board,
    constraints: Constraints,
    by_ends: _Lengths,
    skipped: list[str] | None = None,
    left: _Left | None = None,
) -> tuple[dict[str, list[Member]], dict[str, float]]:
    """Members per group name, and the relative_to and clock nets' delays or lengths, in the unit of each group.

    Nets left out because they lack a pad on a group's endpoints are added to `skipped`; those that
    the copper does not join between the endpoints, or whose length is not known, to `left` (D-296). A group is left
    out of the result when no net of it can be judged."""
    left = {} if left is None else left
    via_known = StackupDelays(board).via_length(board.copper_layers[0], board.copper_layers[-1]) is not None
    spec = constraints.spec
    names = {n.name for n in board.nets}
    matched = matched_nets(board, constraints)
    pkg = package_delays(constraints, board)
    out: dict[str, list[Member]] = {}
    refs: dict[str, float] = {}
    for g in spec.groups:
        ends = spec.endpoints_for(g.name)
        lengths = by_ends[ends]
        if g.microstrip_factor is not None:
            lengths = {n: _as_stripline(r, board, g.microstrip_factor) for n, r in lengths.items()}
        in_mm, needs_ps = unit_of(g) == "mm", _needs_ps(g)

        def why_left(r: NetLength, ends: tuple[str, str] | None = ends, g: Group = g) -> str | None:
            if ends is not None and not r.through:
                return f"no track path from {ends[0]} to {ends[1]} (open, or through a zone)"
            if r.vias and not via_known and _judges_delay(g):
                return "no stackup, the length of vias is not known"
            return None

        gone: set[str] = set()
        for n in reference_nets([g], names):
            r = lengths.get(n)
            if r is None or (needs_ps and r.delay_ps is None):
                continue
            if why := why_left(r):
                left.setdefault(why, set()).add(n)
                gone.add(n)
                continue
            refs[f"{g.name}\0{n}"] = r.length_mm if in_mm else _delay(r, pkg)
        members: list[Member] = []
        unread = False
        for net in matched[g.name]:
            r = lengths.get(net)
            if r is None:
                if ends is not None and skipped is not None and _judges_delay(g):
                    skipped.append(f"{net} (no pad on {' or '.join(ends)})")
                continue  # net without copper or pads, or without both endpoints
            if needs_ps and r.delay_ps is None:
                raise SkipCheck(f"stackup lacks thickness or epsilon_r for {net}")
            if why := why_left(r):
                left.setdefault(why, set()).add(net)
                unread = True
                continue
            routed = r.length_mm - r.die_mm
            extra = _package_ps(r, pkg)
            delay = _delay(r, pkg)
            per_mm = r.delay_ps / routed if routed > 0 and r.delay_ps is not None else None
            members.append(Member(net, delay, per_mm, r, extra, microstrip=g.microstrip_factor))
        if g.pairs and (in_mm or _range_unit(g) == "mm"):
            whole, alone = _as_pairs(members, matched[g.name])
            # with a limit in ps beside it, half a pair is judged by itself
            members = whole + [m for m in members if m.net in alone] if needs_ps else whole
            if alone and not needs_ps:
                left.setdefault("the other net of the pair is not measured", set()).update(alone)
                unread = True
        if g.relative_to and gone and _named_value(g, g.relative_to, refs) is None:
            refs[f"{g.name}\0{LOST}"] = math.nan  # nothing to compare with; the group's other limits stand
        if members or not unread:
            out[g.name] = members
    return out, refs


def _as_stripline(r: NetLength, board: Board, factor: float) -> NetLength:
    """`r` with its track on the outer layers divided by `factor`; vias and die length stay (D-302)."""
    outer = {board.copper_layers[0], board.copper_layers[-1]}
    track = math.fsum(length for _, it, length in r.runs if outer & it.layers)
    return replace(r, length_mm=r.length_mm - track * (1 - 1 / factor))


def _as_pairs(members: list[Member], nets: list[str]) -> tuple[list[Member], set[str]]:
    """Each member with the mean length of its pair, and the nets whose partner has none."""
    by_net = {m.net: m for m in members}
    out: list[Member] = []
    alone: set[str] = set()
    for m in members:
        other = partner(m.net, set(nets))
        if other is None:
            out.append(m)
        elif other in by_net:
            out.append(replace(m, pair_mm=(m.info.length_mm + by_net[other].info.length_mm) / 2))
        else:
            alone.add(m.net)
    return out, alone


def unit_of(g: Group) -> str:
    """What the skew and the clock lag of a group are measured in."""
    return g.match_unit or "ps"


def _needs_ps(g: Group) -> bool:
    """A limit of the group is a delay, or its clock lag is listed without a limit and there is no limit in mm."""
    limits = (g.max_skew, g.max_pair_skew, g.min_delay, g.max_delay, g.min_clock_lag, g.max_clock_lag)
    units = {x.unit for x in limits if x is not None}
    return "ps" in units or (g.clock is not None and not units)


def _judges_delay(g: Group) -> bool:
    """The group has a delay limit; a group for the T2 checks alone does not need its nets measured."""
    limits = (g.max_skew, g.max_pair_skew, g.min_delay, g.max_delay, g.min_clock_lag, g.max_clock_lag)
    return any(x is not None for x in limits)


def reference_nets(groups: list[Group], names: set[str]) -> set[str]:
    refs: set[str] = set()
    for g in groups:
        for base in (g.relative_to, g.clock):
            if base:
                refs |= {n for n in (base, *(find_pair(base, names) or ())) if n in names}
    return refs


def _named_value(group: Group, name: str, refs: dict[str, float]) -> float | None:
    """Delay or length of net or pair `name` between the group's endpoints (pair: mean of P and N)."""
    key = f"{group.name}\0{name}"
    pair = find_pair(key, refs)  # before the net itself: CK is one side of CK/~{CK}
    return (refs[pair[0]] + refs[pair[1]]) / 2 if pair else refs.get(key)


def _ref_value(group: Group, refs: dict[str, float]) -> float:
    assert group.relative_to is not None
    found = _named_value(group, group.relative_to, refs)
    if found is None:
        raise ConstraintsError(f"group {group.name}: relative_to {group.relative_to} is not a routed net or pair")
    return found


type _Key = tuple[str, str, str]  # rule, group, net (pair: its first net)


@dataclass(frozen=True)
class _Judged:
    """One measured value and, when it is over its limit, the finding."""

    key: _Key
    measured: float
    finding: Finding | None


type _Lag = tuple[list[_Judged], str | None, tuple[float, float] | None]


def _clock_lag(g: Group, ms: list[Member], refs: dict[str, float]) -> _Lag:
    """t1.clock_lag findings, a note part and the lag range: clock delay (or length) minus each member's (D-135).

    A group with a clock and no lag limit is reported in the note only ("no limit").
    """
    if g.clock is None or not ms:
        return [], None, None
    unit = unit_of(g)
    ck = _named_value(g, g.clock, refs)
    if ck is None:
        return [], f"{g.name} {g.clock} not measured", None
    lags = [ck - m.value(unit) for m in ms]
    if any(math.isnan(lag) for lag in lags):
        return [], f"{g.name} not known without a stackup", None
    span = (min(lags), max(lags))
    lo_text, hi_text = places(span[0], unit, "+"), places(span[1], unit, "+")
    text = f"{g.name} {lo_text}" if lo_text == hi_text else f"{g.name} {lo_text} to {hi_text}"
    lo, hi = g.min_clock_lag, g.max_clock_lag
    if lo is None and hi is None:
        return [], f"{text} (no limit)", span
    out: list[_Judged] = []
    for m, lag in zip(ms, lags, strict=True):
        key = ("t1.clock_lag", g.name, m.net)
        if lo is not None and lag < lo.value - 1e-9:
            limit, offset, bound = lo, lo.value - lag, f"at least {lo.given}"
        elif hi is not None and lag > hi.value + 1e-9:
            limit, offset, bound = hi, -(lag - hi.value), f"at most {hi.given}"
        else:
            out.append(_Judged(key, lag, None))
            continue
        what = f"{g.clock} minus {m.net} {places(lag, unit, '+')} {unit}, limit {bound}"
        out.append(_Judged(key, lag, _finding("t1.clock_lag", g, m, lag, limit, offset, what)))
    return out, text, span


def lag_window(g: Group) -> str:
    """The clock-lag limits of a group as text: "a to b ps", "at least a ps", ... or "no limit"."""
    unit = unit_of(g)
    lo, hi = g.min_clock_lag, g.max_clock_lag
    if lo is not None and hi is not None:
        return f"{lo.value:g} to {hi.value:g} {unit}"
    if lo is not None:
        return f"at least {lo.value:g} {unit}"
    return f"at most {hi.value:g} {unit}" if hi is not None else "no limit"


def _natural(ref: str) -> tuple[str, int, str]:
    m = re.fullmatch(r"([A-Za-z_]*)(\d+)(.*)", ref)
    return (m.group(1), int(m.group(2)), m.group(3)) if m else (ref, -1, "")


@dataclass
class _GroupResult:
    """What t1.skew measured for one group, for the per-device rows."""

    worst: float | None = None  # largest skew (relative) or spread (window), in the unit of the group
    lags: tuple[float, float] | None = None
    findings: int = 0


ADDR_MARK = "ADDR"  # address/command groups as the packs and init name them (ADDR_CMD, PS_ADDR_CMD_D1, ...)


def device_rows(constraints: Constraints, results: dict[str, _GroupResult]) -> tuple[DeviceRow, ...]:
    """One row per receiving device (second endpoint) of the measured groups, ordered by refdes; two where its
    groups have limits in ps and in mm. A group with neither goes to the first of them."""
    spec = constraints.spec
    by_dev: dict[tuple[str, str], list[Group]] = {}
    for g in spec.groups:
        ends = spec.endpoints_for(g.name)
        if ends is not None and g.name in results:
            by_dev.setdefault((ends[1], ends[0]), []).append(g)
    rows: list[DeviceRow] = []
    split: list[tuple[str, str, str, list[Group]]] = []
    for (dev, driver), groups in sorted(by_dev.items(), key=lambda kv: (_natural(kv[0][0]), kv[0][1])):
        own = {g.name: g.match_unit or ("ps" if g.clock is not None else None) for g in groups}
        units = sorted({u for u in own.values() if u}, reverse=True) or ["ps"]  # ps, mm
        split += [(dev, driver, u, [g for g in groups if (own[g.name] or units[0]) == u]) for u in units]
    for dev, driver, unit, groups in split:
        addr = [
            (w / g.max_skew.value if g.max_skew.value else w, g.name, w, g.max_skew.value)
            for g in groups
            if ADDR_MARK in g.name.upper() and g.max_skew is not None and (w := results[g.name].worst) is not None
        ]
        worst = max(addr, default=None)  # by fraction of the limit, then name
        lags = [(g, s) for g in groups if (s := results[g.name].lags) is not None]
        behind = [(g, s) for g, s in lags if ADDR_MARK in g.name.upper()]  # held behind the clock (ST), no strobes
        strobes = [(g, s) for g, s in lags if ADDR_MARK not in g.name.upper()]
        spans = [s for _, s in strobes]
        windows = sorted({lag_window(g) for g, _ in strobes})
        rows.append(
            DeviceRow(
                refdes=dev,
                driver=driver,
                groups=tuple(sorted(g.name for g in groups)),
                addr_cmd_group=worst[1] if worst else None,
                addr_cmd_skew=round(worst[2], 3) if worst else None,
                addr_cmd_limit=worst[3] if worst else None,
                clock_lag_min=round(min(s[0] for s in spans), 3) if spans else None,
                clock_lag_max=round(max(s[1] for s in spans), 3) if spans else None,
                clock_lag_window=", ".join(windows) if windows else None,
                addr_cmd_lag=", ".join(
                    f"{places(lo, unit, '+')} to {places(hi, unit, '+')} {unit}, window {lag_window(g)}"
                    for g, (lo, hi) in behind
                )
                or None,
                findings=sum(results[g.name].findings for g in groups),
                unit=unit,
            )
        )
    return tuple(rows)


def best_window(delays: list[float], width: float) -> tuple[float, float]:
    """Window [lo, lo + width] holding the most delays; ties go to the one nearest the median."""
    ds = sorted(delays)
    median = ds[len(ds) // 2]
    best: tuple[int, float, float] = (-1, 0.0, 0.0)
    for lo in ds:
        count = sum(1 for d in ds if lo - 1e-9 <= d <= lo + width + 1e-9)
        dist = abs(lo + width / 2 - median)
        if count > best[0] or (count == best[0] and dist < best[2]):
            best = (count, lo, dist)
    return best[1], best[1] + width


def _finding(rule: str, group: Group, m: Member, measured: float, limit: Limit, offset: float, text: str) -> Finding:
    """`measured` and `offset` (how far over the limit) are in the unit of the limit: ps or mm."""
    unit = limit.unit
    action = "shorten" if offset > 0 else "lengthen"
    change_mm = abs(offset) if unit == "mm" else abs(offset) / m.ps_per_mm if m.ps_per_mm else None
    mm = f" ({change_mm:.2f} mm)" if change_mm is not None and unit != "mm" else ""
    undecided = _undecided(group, m, unit) and rule != "t1.delay_range"  # the package only adds to a length
    why = "; not decided: the limit counts the package" if undecided else ""
    at = m.info.at
    return Finding(
        rule_id=rule,
        method=methods.ROUTED_LENGTH if unit == "mm" else methods.ROUTED_DELAY,
        tier=1,
        severity=Severity.WARNING if undecided else Severity.ERROR,
        subject=m.net,
        x=at[0] if at else None,
        y=at[1] if at else None,
        layer=m.info.layers[0] if m.info.layers else None,
        measured=round(measured, 3),
        limit=round(limit.value, 3),
        unit=unit,
        source=str(limit.source),
        message=f"group {group.name}: {text}; {action} by {places(abs(offset), unit)} {unit}{mm}; "
        f"{m.note(unit)}{why}{_unverified(limit)}",
        group=group.name,
        change=Change(action=action, mm=round(change_mm, 3)) if change_mm is not None else None,
    )


def _undecided(g: Group, m: Member, unit: str) -> bool:
    """The limit counts the package (D-297, D-301), and its part of the net is not known: no die length on the pads
    for a limit in mm, no package delay for one in ps."""
    return g.with_package and (not m.info.die_mm if unit == "mm" else m.package_ps is None)


def _bare(constraints: Constraints, members: dict[str, list[Member]], unit: str) -> list[str]:
    """Names of the groups with a skew or lag limit in `unit` that _undecided leaves open for one of their nets."""
    out: set[str] = set()
    for g in constraints.spec.groups:
        units = {g.match_unit, g.max_pair_skew.unit if g.max_pair_skew is not None else None}
        if unit in units and any(_undecided(g, m, unit) for m in members.get(g.name, [])):
            out.add(g.name)
    return sorted(out)


def _unverified(limit: Limit) -> str:
    return "" if limit.verified else "; limit not verified against its source"


@dataclass
class _Verdicts:
    """What the delay limits give for one set of delays."""

    judged: list[_Judged]
    empty: list[Finding]  # groups without a routed net
    lags: dict[str, list[str]]  # by unit
    results: dict[str, _GroupResult]
    margins: list[Margin]


def _value(limit: Limit | None) -> float | None:
    return None if limit is None else limit.value


def _skew_margin(g: Group, ms: list[Member], refs: dict[str, float], limit: Limit) -> Margin:
    """Against the group's reference, or longest minus shortest at the one farther from the middle net."""
    unit = limit.unit
    if g.relative_to is not None:
        ref = _ref_value(g, refs)
        if g.min_skew is not None:
            return between(
                "t1.skew", g.name, [(m.value(unit) - ref, m.net) for m in ms], g.min_skew.value, limit.value, unit
            )
        return up_to("t1.skew", g.name, [(abs(m.value(unit) - ref), m.net) for m in ms], limit.value, unit)
    row = sorted(((m.value(unit), m.net) for m in ms), key=lambda r: r[0])
    lo, mid, hi = row[0], row[len(row) // 2], row[-1]
    end = hi if hi[0] - mid[0] >= mid[0] - lo[0] else lo
    return up_to("t1.skew", g.name, [(hi[0] - lo[0], end[1])], limit.value, unit)


def _judge(constraints: Constraints, members: dict[str, list[Member]], refs: dict[str, float]) -> _Verdicts:
    out = _Verdicts([], [], {}, {}, [])
    for g in constraints.spec.groups:
        ms = members.get(g.name)
        if ms is None:
            continue
        if not ms:
            out.empty.append(_empty(g))
            continue
        res = out.results[g.name] = _GroupResult()
        mine: list[_Judged] = []
        lim, low, unit = g.max_skew, g.min_skew, unit_of(g)
        if f"{g.name}\0{LOST}" in refs:
            lim = None
        if lim is not None and g.relative_to is not None:
            ref = _ref_value(g, refs)
            res.worst = max(abs(m.value(unit) - ref) for m in ms)
            for m in ms:
                diff = m.value(unit) - ref
                found = None
                if low is not None:
                    if not low.value - 1e-9 <= diff <= lim.value + 1e-9:
                        end = lim if diff > lim.value else low
                        window = f"limit {low.given} to {lim.given}"
                        text = f"{places(diff, unit, '+')} {unit} against {g.relative_to}, {window}"
                        found = _finding("t1.skew", g, m, diff, end, diff - end.value, text)
                    mine.append(_Judged(("t1.skew", g.name, m.net), diff, found))
                    continue
                if abs(diff) > lim.value + 1e-9:
                    offset = diff - lim.value if diff > 0 else diff + lim.value
                    text = f"{places(diff, unit, '+')} {unit} against {g.relative_to}, limit +/-{lim} ({lim.given})"
                    found = _finding("t1.skew", g, m, abs(diff), lim, offset, text)
                mine.append(_Judged(("t1.skew", g.name, m.net), abs(diff), found))
        elif lim is not None:
            values = [m.value(unit) for m in ms]
            lo, hi = best_window(values, lim.value - (low.value if low is not None else 0.0))
            res.worst = max(values) - min(values)
            for m, at in zip(ms, values, strict=True):
                spread = max(at - lo, hi - at)
                found = None
                if at > hi + 1e-9 or at < lo - 1e-9:
                    offset = at - hi if at > hi else at - lo
                    window = f"[{places(lo, unit)}, {places(hi, unit)}] {unit}"
                    what = "length" if unit == "mm" else "delay"
                    text = f"{what} {places(at, unit)} {unit} outside window {window} (limit {lim.given})"
                    found = _finding("t1.skew", g, m, spread, lim, offset, text)
                mine.append(_Judged(("t1.skew", g.name, m.net), spread, found))
        if lim is not None and len(ms) > (g.relative_to is None):  # one net alone has no skew
            out.margins.append(_skew_margin(g, ms, refs, lim))
        if g.pairs:
            pairs = _pair_findings(g, ms)
            mine.extend(pairs)
            if pairs and g.max_pair_skew is not None:
                rows = [(j.measured, j.key[2]) for j in pairs]
                out.margins.append(up_to("t1.pair_skew", g.name, rows, g.max_pair_skew.value, g.max_pair_skew.unit))
        lag_found, lag_text, res.lags = _clock_lag(g, ms, refs)
        mine.extend(lag_found)
        if lag_found:
            rows = [(j.measured, j.key[2]) for j in lag_found]
            out.margins.append(
                between("t1.clock_lag", g.name, rows, _value(g.min_clock_lag), _value(g.max_clock_lag), unit)
            )
        if lag_text:
            out.lags.setdefault(unit, []).append(lag_text)
        res.findings = sum(j.finding is not None for j in mine)
        out.judged += mine
    return out


CORNER_SHOWN = 5


def _with_tolerance(
    nominal: list[_Judged], lengths: _Lengths, delays: SolvedDelays, judge: Callable[[_Lengths], list[_Judged]]
) -> tuple[list[Finding], str | None]:
    """Findings, judged at the ends of the solder mask's tolerance as well (D-155), and a note part.

    A finding that holds at every end stays as it is; one that does not becomes a warning with its
    value range; a net over the limit only at an end is named in the note."""
    corners = delays.corners()
    if not corners:
        return [j.finding for j in nominal if j.finding is not None], None
    runs = [
        {
            j.key: j
            for j in judge({e: {n: at_speeds(r, delays, c) for n, r in rows.items()} for e, rows in lengths.items()})
        }
        for c in corners
    ]
    findings: list[Finding] = []
    flips = 0
    hidden: list[str] = []
    for j in nominal:
        others = [run[j.key] for run in runs]
        values = [j.measured, *(o.measured for o in others)]
        span = f"{min(values):.1f} to {max(values):.1f} ps"
        if j.finding is None:
            if any(o.finding is not None for o in others):
                hidden.append(f"{j.key[2]} {span}")
        elif all(o.finding is not None for o in others):
            findings.append(j.finding)
        else:
            flips += 1
            text = f"{j.finding.message}; within the limit for part of the mask tolerance ({span})"
            findings.append(j.finding.model_copy(update={"severity": Severity.WARNING, "message": text}))
    note = (
        f"mask tolerance {delays.tolerance()}: {len(findings) - flips} findings hold at every end, "
        f"{flips} do not (warnings)"
    )
    if hidden:
        more = f", +{len(hidden) - CORNER_SHOWN} more" if len(hidden) > CORNER_SHOWN else ""
        note += f", {len(hidden)} more over the limit only at an end: {', '.join(hidden[:CORNER_SHOWN])}{more}"
    return findings, note


@check("t1.skew", 1)
def skew(board: Board, constraints: Constraints) -> CheckResult:
    skipped: list[str] = []
    left: _Left = {}
    delays = SolvedDelays(board, constraints.spec.solder_mask)
    lengths = _measure(board, constraints, delays)
    members, refs = _members(board, constraints, lengths, skipped, left)
    verdicts = _judge(constraints, members, refs)
    findings, tolerance = _with_tolerance(
        verdicts.judged, lengths, delays, lambda at: _judge(constraints, *_members(board, constraints, at)).judged
    )
    findings += verdicts.empty
    groups = sum(_judges_delay(g) for g in constraints.spec.groups)
    used = any(m.package_ps is not None for ms in members.values() for m in ms)
    pkg_text = (
        f"FPGA package delay included for {', '.join(sorted(package_delays(constraints, board)))}" if used else NOTE
    )
    missing = missing_package_files(constraints)
    if missing:
        pkg_text += f"; package delay file not found: {', '.join(missing)}"
    note = f"delay groups: {groups} checked ({pkg_text})"
    if sources := delays.sources():
        note += f"; {sources}"
    if tolerance:
        note += f"; {tolerance}"
    if skipped:
        note += f"; not measured: {', '.join(sorted(set(skipped)))}"
    if factors := sorted({g.microstrip_factor for g in constraints.spec.groups if g.microstrip_factor is not None}):
        shown = ", ".join(str(f) for f in factors)
        note += f"; track on outer layers counts as its length divided by {shown} where the maker's limits do so"
    if in_mm := sum(g.match_unit == "mm" for g in constraints.spec.groups):
        note += f"; {in_mm} with limits given as lengths, judged on track, via and stored die length"
    for unit, lags in sorted(verdicts.lags.items(), reverse=True):  # ps, mm
        note += f"; clock lag (clock minus group, {unit}): {', '.join(lags)}"
    branches = rank_branches(constraints, members)
    if branches:
        note += "; " + "; ".join(branches)
    unlimited = tuple(f"{line.split(':')[0]}: no limit (branch delay reported, not judged)" for line in branches)
    unlimited += tuple(f"{len(nets)} nets not judged, {why}: {_some(nets)}" for why, nets in sorted(left.items()))
    for unit, lack in (("mm", "for which the pads store no die length"), ("ps", "whose delays are not given")):
        if bare := _bare(constraints, members, unit):
            unlimited += (
                f"{len(bare)} groups not decided: their limits count the package, {lack} "
                f"(findings are warnings): {_some(set(bare))}",
            )
    devices = device_rows(constraints, verdicts.results)
    return CheckResult(findings, note=note, not_checked=unlimited, devices=devices, margins=tuple(verdicts.margins))


def _some(nets: set[str]) -> str:
    row = sorted(nets)
    return ", ".join(row[:CORNER_SHOWN]) + (f", +{len(row) - CORNER_SHOWN} more" if len(row) > CORNER_SHOWN else "")


RANK_SUFFIX = "_R1"  # second-rank groups as init writes them (D-130)
BRANCH_SHOWN = 3


def rank_branches(constraints: Constraints, members: dict[str, list[Member]]) -> list[str]:
    """For each group G with a second-rank group G_R1: delay to rank 1 minus delay to rank 0 on the
    nets both measure (shared address nets with a branch to each DRAM; D-131)."""
    out: list[str] = []
    spec = constraints.spec
    for g in spec.groups:
        if not g.name.endswith(RANK_SUFFIX) or not {g.name, g.name[: -len(RANK_SUFFIX)]} <= members.keys():
            continue
        base = g.name[: -len(RANK_SUFFIX)]
        r0 = {m.net: m.delay for m in members[base]}
        diffs = sorted(
            (
                (m.delay - r0[m.net], m.net)
                for m in members[g.name]
                if m.net in r0 and not math.isnan(m.delay - r0[m.net])
            ),
            key=lambda dn: (-abs(dn[0]), dn[1]),
        )
        if not diffs:
            continue
        ends0, ends1 = spec.endpoints_for(base), spec.endpoints_for(g.name)
        to = f"{ends1[1]} - {ends0[1]}" if ends0 and ends1 else "rank 1 - rank 0"
        lo, hi = min(d for d, _ in diffs), max(d for d, _ in diffs)
        top = ", ".join(f"{n} {d:+.1f}" for d, n in diffs[:BRANCH_SHOWN])
        out.append(f"branch {base}/{g.name}: {len(diffs)} shared nets, delay {to} {lo:+.1f} to {hi:+.1f} ps ({top})")
    return out


def _pair_findings(g: Group, ms: list[Member]) -> list[_Judged]:
    by_net = {m.net: m for m in ms}
    out: list[_Judged] = []
    for net in sorted(by_net):
        lim = g.max_pair_skew
        other = complement(net, by_net)
        if other is None or other not in by_net or lim is None:
            continue
        p, n = by_net[net], by_net[other]
        diff = p.delay - n.delay if lim.unit == "ps" else p.info.length_mm - n.info.length_mm
        found = None
        if abs(diff) > lim.value + 1e-9:
            longer = p if diff > 0 else n
            offset = abs(diff) - lim.value
            sides = f"{net[-1]}-{other[-1]}" if net[-1].isalpha() else "(+ minus -)"
            text = f"pair {pair_base(net)} {sides} {diff:+.1f} ps, limit {lim} ({lim.given})"
            if lim.unit != "ps":
                text = (
                    f"pair {pair_base(net)} {sides} {places(diff, lim.unit, '+')} {lim.unit}, limit {lim} ({lim.given})"
                )
            found = _finding("t1.pair_skew", g, replace(longer, pair_mm=None), abs(diff), lim, offset, text)
        out.append(_Judged(("t1.pair_skew", g.name, net), abs(diff), found))
    return out


def _empty(g: Group) -> Finding:
    return Finding(
        rule_id="t1.skew",
        method=methods.ROUTED_DELAY,
        tier=1,
        severity=Severity.WARNING,
        subject=g.name,
        source=next((str(lim.source) for _, lim in g.limits()), "constraints file"),
        message=f"group {g.name} matches no routed net ({', '.join(g.nets)})",
        group=g.name,
    )


@check("t1.delay_range", 1)
def delay_range(board: Board, constraints: Constraints) -> CheckResult:
    if not any(g.min_delay is not None or g.max_delay is not None for g in constraints.spec.groups):
        raise SkipCheck("no group has min_delay or max_delay")
    delays = SolvedDelays(board, constraints.spec.solder_mask)
    lengths = _measure(board, constraints, delays)
    nominal = _judge_range(board, constraints, lengths)
    findings, tolerance = _with_tolerance(nominal, lengths, delays, lambda at: _judge_range(board, constraints, at))
    margins: list[Margin] = []
    for g in constraints.spec.groups:
        rows = [(j.measured, j.key[2]) for j in nominal if j.key[1] == g.name]
        if rows:
            margins.append(
                between(
                    "t1.delay_range", g.name, rows, _value(g.min_delay), _value(g.max_delay), _range_unit(g) or "ps"
                )
            )
    return CheckResult(findings, note=tolerance, margins=tuple(margins))


def _range_unit(g: Group) -> str | None:
    return next((x.unit for x in (g.max_delay, g.min_delay) if x is not None), None)


def _judge_range(board: Board, constraints: Constraints, lengths: _Lengths) -> list[_Judged]:
    members, _ = _members(board, constraints, lengths)
    out: list[_Judged] = []
    for g in constraints.spec.groups:
        hi, lo = g.max_delay, g.min_delay
        if (unit := _range_unit(g)) is None:
            continue
        for m in members.get(g.name, []):
            found = None
            m = m.trace() if g.trace_only else m
            at = m.value(unit)
            text = f"{'length' if unit == 'mm' else 'delay'} {places(at, unit)} {unit}"
            if hi is not None and at > hi.value + 1e-9:
                found = _finding("t1.delay_range", g, m, at, hi, at - hi.value, f"{text} above max {hi} ({hi.given})")
            elif lo is not None and at < lo.value - 1e-9:
                found = _finding("t1.delay_range", g, m, at, lo, at - lo.value, f"{text} below min {lo} ({lo.given})")
            out.append(_Judged(("t1.delay_range", g.name, m.net), at, found))
    return out
