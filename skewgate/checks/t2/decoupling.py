# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Check t2.decoupling: capacitor count and distance per device power net.

A capacitor is a footprint whose refdes starts with C and that has a pad on the
power net and a pad on a ground net. It belongs to the device with the nearest
pin on that power net (other capacitors are not devices). Capacitors beyond
`max_distance` are reported and not counted.
"""

from __future__ import annotations

import fnmatch
import math
from dataclasses import dataclass

from skewgate.board.model import Board, Footprint, Pad
from skewgate.checks.registry import CheckResult, SkipCheck, check
from skewgate.constraints.model import Constraints
from skewgate.constraints.schema import DecouplingRule, farads
from skewgate.report import methods
from skewgate.report.model import Finding, Severity


@dataclass(frozen=True)
class Cap:
    refdes: str
    net: str
    pad: Pad  # the pad on the power net
    device: str  # refdes of the device with the nearest pin on the net
    distance: float  # mm, pad center to that pin's center
    value: str


def _match(name: str | None, patterns: tuple[str, ...]) -> bool:
    return name is not None and any(fnmatch.fnmatchcase(name, p) for p in patterns)


def _is_cap(fp: Footprint) -> bool:
    return fp.refdes.upper().startswith("C") and fp.refdes[1:2].isdigit()


def capacitors(board: Board, rule: DecouplingRule, net: str) -> list[Cap]:
    """Decoupling capacitors on `net` (and a ground net of `rule`), each with its nearest device."""
    pins = [p for fp in board.footprints if not _is_cap(fp) for p in fp.pads if p.net == net]
    want = farads(rule.value) if rule.value else None
    out: list[Cap] = []
    for fp in board.footprints:
        if not _is_cap(fp):
            continue
        power = [p for p in fp.pads if p.net == net]
        if not power or not any(_match(p.net, rule.ground) for p in fp.pads):
            continue
        if want is not None and not _same(farads(fp.value), want):
            continue
        best: tuple[float, str, Pad] | None = None
        for pad in power:
            for pin in pins:
                d = math.hypot(pad.position.x - pin.position.x, pad.position.y - pin.position.y)
                if best is None or (d, pin.refdes) < best[:2]:
                    best = (d, pin.refdes, pad)
        if best is not None:
            out.append(Cap(fp.refdes, net, best[2], best[1], best[0], fp.value))
    return sorted(out, key=lambda c: (c.device, c.refdes))


def _same(a: float | None, b: float) -> bool:
    return a is not None and abs(a - b) <= 1e-6 * b


@check("t2.decoupling", 2)
def decoupling(board: Board, constraints: Constraints) -> CheckResult:
    rules = constraints.spec.decoupling
    if not rules:
        raise SkipCheck("no decoupling rules in the constraints")
    findings: list[Finding] = []
    checked = 0
    for rule in rules:
        assert rule.source is not None
        devices = [fp for fp in board.footprints if fnmatch.fnmatchcase(fp.refdes, rule.device) and not _is_cap(fp)]
        nets: set[str] = {p.net for fp in devices for p in fp.pads if p.net is not None and _match(p.net, rule.nets)}
        for net in sorted(nets):
            caps = capacitors(board, rule, net)
            for dev in sorted(devices, key=lambda f: f.refdes):
                if not any(p.net == net for p in dev.pads):
                    continue
                checked += 1
                mine = [c for c in caps if c.device == dev.refdes]
                near = mine
                if rule.max_distance is not None:
                    limit = rule.max_distance
                    near = [c for c in mine if c.distance <= limit.value + 1e-9]
                    findings += [_far(rule, c, limit.value, str(limit.source)) for c in mine if c not in near]
                if len(near) < rule.min_count:
                    findings.append(_short(rule, dev, net, len(near)))
    return CheckResult(findings, note=f"decoupling: {checked} device/net pairs checked")


def _short(rule: DecouplingRule, dev: Footprint, net: str, count: int) -> Finding:
    value = f" {rule.value}" if rule.value else ""
    within = f" within {rule.max_distance.given}" if rule.max_distance else ""
    return Finding(
        rule_id="t2.decoupling",
        method=methods.DECOUPLING_COUNT,
        tier=2,
        severity=Severity.ERROR,
        subject=f"{dev.refdes} {net}",
        x=round(dev.position.x, 3),
        y=round(dev.position.y, 3),
        layer=dev.layer,
        measured=float(count),
        limit=float(rule.min_count),
        unit="count",
        source=str(rule.source),
        message=f"rule {rule.name}: {count} of {rule.min_count}{value} capacitors{within} on {net}",
    )


def _far(rule: DecouplingRule, cap: Cap, limit: float, source: str) -> Finding:
    return Finding(
        rule_id="t2.decoupling",
        method=methods.DECOUPLING_DISTANCE,
        tier=2,
        severity=Severity.WARNING,
        subject=f"{cap.refdes} {cap.net}",
        x=round(cap.pad.position.x, 3),
        y=round(cap.pad.position.y, 3),
        layer=cap.pad.layers[0] if cap.pad.layers else "",
        measured=round(cap.distance, 3),
        limit=limit,
        unit="mm",
        source=source,
        message=f"rule {rule.name}: {cap.refdes} ({cap.value}) is {cap.distance:.2f} mm from {cap.device} on {cap.net}",
    )
