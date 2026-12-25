# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Checks t1.skew (window / relative skew, pair skew, clock lag) and t1.delay_range."""

from __future__ import annotations

import fnmatch
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from skewgate.board.length import NetLength, at_speeds, net_lengths
from skewgate.board.model import Board
from skewgate.board.package_delay import PackageDelayError, load_package_delays
from skewgate.checks.registry import CheckResult, SkipCheck, check
from skewgate.constraints.model import Constraints, ConstraintsError
from skewgate.constraints.pairs import complement, find_pair, pair_base
from skewgate.constraints.schema import Group, Limit
from skewgate.report import methods
from skewgate.report.model import Change, DeviceRow, Finding, Margin, Severity
from skewgate.sim.outer_speed import SolvedDelays

NOTE = "package (pad-to-die) delay not included"
DIE_NOTE = f"{NOTE}, though the pads store die lengths (set fpga.die_length_ps_per_mm)"
PKG_NOTE = "FPGA package delay included"


@dataclass(frozen=True)
class Member:
    net: str
    delay: float  # routed delay plus FPGA package delay when known
    ps_per_mm: float | None  # of the routed part
    info: NetLength
    package_ps: float | None = None

    @property
    def note(self) -> str:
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
        out[f.refdes] = {pin: (lo + hi) / 2 for pin, (lo, hi) in table.items()}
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
    board: Board, constraints: Constraints, by_ends: _Lengths, skipped: list[str] | None = None
) -> tuple[dict[str, list[Member]], dict[str, float]]:
    """Members per group name, and delays of the relative_to reference nets (per group).

    Nets left out because they lack a pad on a group's endpoints are added to `skipped`."""
    spec = constraints.spec
    names = {n.name for n in board.nets}
    matched = matched_nets(board, constraints)
    pkg = package_delays(constraints, board)
    out: dict[str, list[Member]] = {}
    refs: dict[str, float] = {}
    for g in spec.groups:
        ends = spec.endpoints_for(g.name)
        lengths = by_ends[ends]
        for n in reference_nets([g], names):
            r = lengths.get(n)
            if r is not None and r.delay_ps is not None:
                refs[f"{g.name}\0{n}"] = r.delay_ps + (_package_ps(r, pkg) or 0.0)
        members: list[Member] = []
        for net in matched[g.name]:
            r = lengths.get(net)
            if r is None:
                if ends is not None and skipped is not None and _judges_delay(g):
                    skipped.append(f"{net} (no pad on {' or '.join(ends)})")
                continue  # net without copper or pads, or without both endpoints
            if r.delay_ps is None:
                raise SkipCheck(f"stackup lacks thickness or epsilon_r for {net}")
            routed = r.length_mm - r.die_mm
            extra = _package_ps(r, pkg)
            per_mm = r.delay_ps / routed if routed > 0 else None
            members.append(Member(net, r.delay_ps + (extra or 0.0), per_mm, r, extra))
        out[g.name] = members
    return out, refs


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


def _named_delay(group: Group, name: str, refs: dict[str, float]) -> float | None:
    """Delay of net or pair `name` between the group's endpoints (pair: mean of P and N)."""
    key = f"{group.name}\0{name}"
    pair = find_pair(key, refs)  # before the net itself: CK is one side of CK/~{CK}
    return (refs[pair[0]] + refs[pair[1]]) / 2 if pair else refs.get(key)


def _ref_delay(group: Group, refs: dict[str, float]) -> float:
    assert group.relative_to is not None
    found = _named_delay(group, group.relative_to, refs)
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
    """t1.clock_lag findings, a note part and the lag range: clock delay minus each member's (D-135).

    A group with a clock and no lag limit is reported in the note only ("no limit").
    """
    if g.clock is None or not ms:
        return [], None, None
    ck = _named_delay(g, g.clock, refs)
    if ck is None:
        return [], f"{g.name} {g.clock} not measured", None
    lags = [ck - m.delay for m in ms]
    span = (min(lags), max(lags))
    lo_text, hi_text = f"{span[0]:+.1f}", f"{span[1]:+.1f}"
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
        what = f"{g.clock} minus {m.net} {lag:+.1f} ps, limit {bound}"
        out.append(_Judged(key, lag, _finding("t1.clock_lag", g, m, lag, limit, offset, what)))
    return out, text, span


def lag_window(g: Group) -> str:
    """The clock-lag limits of a group as text: "a to b ps", "at least a ps", ... or "no limit"."""
    lo, hi = g.min_clock_lag, g.max_clock_lag
    if lo is not None and hi is not None:
        return f"{lo.value:g} to {hi.value:g} ps"
    if lo is not None:
        return f"at least {lo.value:g} ps"
    return f"at most {hi.value:g} ps" if hi is not None else "no limit"


def _natural(ref: str) -> tuple[str, int, str]:
    m = re.fullmatch(r"([A-Za-z_]*)(\d+)(.*)", ref)
    return (m.group(1), int(m.group(2)), m.group(3)) if m else (ref, -1, "")


@dataclass
class _GroupResult:
    """What t1.skew measured for one group, for the per-device rows."""

    worst: float | None = None  # largest skew (relative) or spread (window), ps
    lags: tuple[float, float] | None = None
    findings: int = 0


ADDR_MARK = "ADDR"  # address/command groups as the packs and init name them (ADDR_CMD, PS_ADDR_CMD_D1, ...)


def device_rows(constraints: Constraints, results: dict[str, _GroupResult]) -> tuple[DeviceRow, ...]:
    """One row per receiving device (second endpoint) of the measured groups, ordered by refdes."""
    spec = constraints.spec
    by_dev: dict[tuple[str, str], list[Group]] = {}
    for g in spec.groups:
        ends = spec.endpoints_for(g.name)
        if ends is not None and g.name in results:
            by_dev.setdefault((ends[1], ends[0]), []).append(g)
    rows: list[DeviceRow] = []
    for (dev, driver), groups in sorted(by_dev.items(), key=lambda kv: (_natural(kv[0][0]), kv[0][1])):
        addr = [
            (w / g.max_skew.value if g.max_skew.value else w, g.name, w, g.max_skew.value)
            for g in groups
            if ADDR_MARK in g.name.upper() and g.max_skew is not None and (w := results[g.name].worst) is not None
        ]
        worst = max(addr, default=None)  # by fraction of the limit, then name
        spans = [s for g in groups if (s := results[g.name].lags) is not None]
        windows = sorted({lag_window(g) for g in groups if g.clock is not None and results[g.name].lags is not None})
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
                findings=sum(results[g.name].findings for g in groups),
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


def _finding(rule: str, group: Group, m: Member, measured: float, limit: Limit, offset_ps: float, text: str) -> Finding:
    action = "shorten" if offset_ps > 0 else "lengthen"
    mm = f" ({abs(offset_ps) / m.ps_per_mm:.2f} mm)" if m.ps_per_mm else ""
    at = m.info.at
    return Finding(
        rule_id=rule,
        method=methods.ROUTED_DELAY,
        tier=1,
        severity=Severity.ERROR,
        subject=m.net,
        x=at[0] if at else None,
        y=at[1] if at else None,
        layer=m.info.layers[0] if m.info.layers else None,
        measured=round(measured, 3),
        limit=round(limit.value, 3),
        unit="ps",
        source=str(limit.source),
        message=f"group {group.name}: {text}; {action} by {abs(offset_ps):.1f} ps{mm}; {m.note}{_unverified(limit)}",
        group=group.name,
        change=Change(action=action, mm=round(abs(offset_ps) / m.ps_per_mm, 3)) if m.ps_per_mm else None,
    )


def _unverified(limit: Limit) -> str:
    return "" if limit.verified else "; limit not verified against its source"


@dataclass
class _Verdicts:
    """What the delay limits give for one set of delays."""

    judged: list[_Judged]
    empty: list[Finding]  # groups without a routed net
    lags: list[str]
    results: dict[str, _GroupResult]
    margins: list[Margin]


def _up_to(rule: str, group: str, rows: list[tuple[float, str]], limit: Limit) -> Margin:
    """The worst of (value, net) against a limit that counts from zero."""
    worst, net = max(rows, key=lambda r: r[0])
    return Margin(
        rule_id=rule,
        group=group,
        net=net,
        measured=round(worst, 3),
        limit=round(limit.value, 3),
        unit="ps",
        room=round(limit.value - worst, 3),
        share=round(worst / limit.value, 4) if limit.value > 0 else None,
    )


def _between(rule: str, group: str, rows: list[tuple[float, str]], lo: Limit | None, hi: Limit | None) -> Margin:
    """The one of (value, net) with the least room to a lower or an upper limit; a window has no share."""

    def room(value: float) -> tuple[float, float]:
        """(room left, the nearer limit)."""
        ends = [(value - lo.value, lo.value)] if lo is not None else []
        ends += [(hi.value - value, hi.value)] if hi is not None else []
        return min(ends)

    left, limit, value, net = min((*room(v), v, n) for v, n in rows)
    return Margin(
        rule_id=rule,
        group=group,
        net=net,
        measured=round(value, 3),
        limit=round(limit, 3),
        unit="ps",
        room=round(left, 3),
    )


def _skew_margin(g: Group, ms: list[Member], refs: dict[str, float], limit: Limit) -> Margin:
    """Against the group's reference, or longest minus shortest at the one farther from the middle net."""
    if g.relative_to is not None:
        ref = _ref_delay(g, refs)
        return _up_to("t1.skew", g.name, [(abs(m.delay - ref), m.net) for m in ms], limit)
    row = sorted(ms, key=lambda m: m.delay)
    lo, mid, hi = row[0], row[len(row) // 2], row[-1]
    end = hi if hi.delay - mid.delay >= mid.delay - lo.delay else lo
    return _up_to("t1.skew", g.name, [(hi.delay - lo.delay, end.net)], limit)


def _judge(constraints: Constraints, members: dict[str, list[Member]], refs: dict[str, float]) -> _Verdicts:
    out = _Verdicts([], [], [], {}, [])
    for g in constraints.spec.groups:
        ms = members[g.name]
        if not ms:
            out.empty.append(_empty(g))
            continue
        res = out.results[g.name] = _GroupResult()
        mine: list[_Judged] = []
        lim = g.max_skew
        if lim is not None and g.relative_to is not None:
            ref = _ref_delay(g, refs)
            res.worst = max(abs(m.delay - ref) for m in ms)
            for m in ms:
                diff = m.delay - ref
                found = None
                if abs(diff) > lim.value + 1e-9:
                    offset = diff - lim.value if diff > 0 else diff + lim.value
                    text = f"{diff:+.1f} ps against {g.relative_to}, limit +/-{lim} ({lim.given})"
                    found = _finding("t1.skew", g, m, abs(diff), lim, offset, text)
                mine.append(_Judged(("t1.skew", g.name, m.net), abs(diff), found))
        elif lim is not None:
            lo, hi = best_window([m.delay for m in ms], lim.value)
            res.worst = max(m.delay for m in ms) - min(m.delay for m in ms)
            for m in ms:
                spread = max(m.delay - lo, hi - m.delay)
                found = None
                if m.delay > hi + 1e-9 or m.delay < lo - 1e-9:
                    offset = m.delay - hi if m.delay > hi else m.delay - lo
                    text = f"delay {m.delay:.1f} ps outside window [{lo:.1f}, {hi:.1f}] ps (limit {lim.given})"
                    found = _finding("t1.skew", g, m, spread, lim, offset, text)
                mine.append(_Judged(("t1.skew", g.name, m.net), spread, found))
        if lim is not None and len(ms) > (g.relative_to is None):  # one net alone has no skew
            out.margins.append(_skew_margin(g, ms, refs, lim))
        if g.pairs:
            pairs = _pair_findings(g, ms)
            mine.extend(pairs)
            if pairs and g.max_pair_skew is not None:
                rows = [(j.measured, j.key[2]) for j in pairs]
                out.margins.append(_up_to("t1.pair_skew", g.name, rows, g.max_pair_skew))
        lag_found, lag_text, res.lags = _clock_lag(g, ms, refs)
        mine.extend(lag_found)
        if lag_found:
            rows = [(j.measured, j.key[2]) for j in lag_found]
            out.margins.append(_between("t1.clock_lag", g.name, rows, g.min_clock_lag, g.max_clock_lag))
        if lag_text:
            out.lags.append(lag_text)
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
    delays = SolvedDelays(board, constraints.spec.solder_mask)
    lengths = _measure(board, constraints, delays)
    members, refs = _members(board, constraints, lengths, skipped)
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
    if verdicts.lags:
        note += f"; clock lag (clock minus group, ps): {', '.join(verdicts.lags)}"
    branches = rank_branches(constraints, members)
    if branches:
        note += "; " + "; ".join(branches)
    unlimited = tuple(f"{line.split(':')[0]}: no limit (branch delay reported, not judged)" for line in branches)
    devices = device_rows(constraints, verdicts.results)
    return CheckResult(findings, note=note, not_checked=unlimited, devices=devices, margins=tuple(verdicts.margins))


RANK_SUFFIX = "_R1"  # second-rank groups as init writes them (D-130)
BRANCH_SHOWN = 3


def rank_branches(constraints: Constraints, members: dict[str, list[Member]]) -> list[str]:
    """For each group G with a second-rank group G_R1: delay to rank 1 minus delay to rank 0 on the
    nets both measure (shared address nets with a branch to each DRAM; D-131)."""
    out: list[str] = []
    spec = constraints.spec
    for g in spec.groups:
        if not g.name.endswith(RANK_SUFFIX) or g.name[: -len(RANK_SUFFIX)] not in members:
            continue
        base = g.name[: -len(RANK_SUFFIX)]
        r0 = {m.net: m.delay for m in members[base]}
        diffs = sorted(
            ((m.delay - r0[m.net], m.net) for m in members[g.name] if m.net in r0), key=lambda dn: (-abs(dn[0]), dn[1])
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
        diff = p.delay - n.delay
        found = None
        if abs(diff) > lim.value + 1e-9:
            longer = p if diff > 0 else n
            offset = abs(diff) - lim.value
            sides = f"{net[-1]}-{other[-1]}" if net[-1].isalpha() else "(+ minus -)"
            text = f"pair {pair_base(net)} {sides} {diff:+.1f} ps, limit {lim} ({lim.given})"
            found = _finding("t1.pair_skew", g, longer, abs(diff), lim, offset, text)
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
            margins.append(_between("t1.delay_range", g.name, rows, g.min_delay, g.max_delay))
    return CheckResult(findings, note=tolerance, margins=tuple(margins))


def _judge_range(board: Board, constraints: Constraints, lengths: _Lengths) -> list[_Judged]:
    members, _ = _members(board, constraints, lengths)
    out: list[_Judged] = []
    for g in constraints.spec.groups:
        hi, lo = g.max_delay, g.min_delay
        if hi is None and lo is None:
            continue
        for m in members[g.name]:
            found = None
            if hi is not None and m.delay > hi.value + 1e-9:
                text = f"delay {m.delay:.1f} ps above max {hi} ({hi.given})"
                found = _finding("t1.delay_range", g, m, m.delay, hi, m.delay - hi.value, text)
            elif lo is not None and m.delay < lo.value - 1e-9:
                text = f"delay {m.delay:.1f} ps below min {lo} ({lo.given})"
                found = _finding("t1.delay_range", g, m, m.delay, lo, m.delay - lo.value, text)
            out.append(_Judged(("t1.delay_range", g.name, m.net), m.delay, found))
    return out
