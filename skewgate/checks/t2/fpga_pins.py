# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Check t2.fpga_pins: board nets on the FPGA footprint agree with its XDC (Xilinx) or LPF
(Lattice) pin file (D-125).

Ports and nets are matched by a normalized name (case, separators and bus
brackets ignored; hierarchical net paths use their last part): `ddr_dq[3]`
matches net `/DDR_DQ3`. Banks and clock-capable pins come from the footprint's
pin functions, read with the family's io_standards patterns.
"""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

from skewgate.board.lpf import load_lpf
from skewgate.board.model import Board, Footprint, Pad
from skewgate.board.open_pins import open_pin_nets
from skewgate.board.package_delay import parse_pin_functions
from skewgate.board.pinout import PinoutError, load_pinout, parse_pinout
from skewgate.board.xdc import XdcError, XdcPort, load_xdc
from skewgate.checks.registry import CheckResult, SkipCheck, check
from skewgate.constraints.model import Constraints
from skewgate.constraints.schema import FpgaSpec, IoStandards
from skewgate.report import methods
from skewgate.report.model import Finding, Severity

_VOLTS = (
    re.compile(r"(?<![0-9.])(\d+)V(\d+)", re.IGNORECASE),
    re.compile(r"(?<![0-9.])(\d+(?:\.\d+)?)V(?![0-9A-Za-z])"),
)

_SIGNS = {"+": "p", "-": "n", "#": "n"}


def norm(name: str) -> str:
    """Comparable form of a port or net name; a net CK+, CK- or CS# is the port ck_p, ck_n or cs_n."""
    name = name.rsplit("/", 1)[-1].lower()
    name = name[:-1] + _SIGNS.get(name[-1:], name[-1:])
    return re.sub(r"[^0-9a-z]", "", name)


def net_volts(net: str, overrides: dict[str, float]) -> float | None:
    """Voltage from `overrides` or from the net name (+1V8, VCC_3V3, 1.5V)."""
    if net in overrides:
        return overrides[net]
    m = _VOLTS[0].search(net)
    if m:
        return float(f"{m.group(1)}.{m.group(2)}")
    m = _VOLTS[1].search(net)
    return float(m.group(1)) if m else None


MIN_PINOUT_COVER = 0.9  # share of the footprint's pads a pinout package column must name


@dataclass
class _Ctx:
    board: Board
    fpga: FpgaSpec
    fam: IoStandards
    fp: Footprint
    ports: dict[str, XdcPort]
    xdc: str  # the pin file (XDC or LPF) as named in the constraints
    kind: str = "XDC"
    pin_banks: dict[str, str] = field(default_factory=dict[str, str])  # ball -> bank from the pinout
    functions: bool = True  # whether the pins have functions; without them only ports and nets are compared

    def bank(self, pad: Pad) -> str | None:
        func = pad.pin_function or ""
        m = re.search(self.fam.io_bank, func)
        if m:
            return m.group(1)
        if self.fam.io_pin and re.search(self.fam.io_pin, func):
            return self.pin_banks.get(pad.pin)
        return None

    def is_io(self, pad: Pad) -> bool:
        func = pad.pin_function or ""
        return bool(re.search(self.fam.io_bank, func) or (self.fam.io_pin and re.search(self.fam.io_pin, func)))

    def finding(
        self,
        subject: str,
        pad: Pad | None,
        message: str,
        measured: float | None = None,
        limit: float | None = None,
        unit: str | None = None,
    ) -> Finding:
        at = pad.position if pad else self.fp.position
        return Finding(
            rule_id="t2.fpga_pins",
            method=methods.XDC_PINS,
            tier=2,
            severity=Severity.ERROR,
            subject=subject,
            x=round(at.x, 3),
            y=round(at.y, 3),
            layer=self.fp.layer,
            source=f"{self.xdc}; {self.fam.source}",
            message=f"{self.fpga.refdes}: {message}",
            measured=measured,
            limit=limit,
            unit=unit,
        )


def _banks(ctx: _Ctx) -> dict[str, str]:
    """Bank number -> VCCO net."""
    out: dict[str, str] = {}
    for pad in ctx.fp.pads:
        m = re.search(ctx.fam.vcco_pin, pad.pin_function or "")
        if m and pad.net:
            out.setdefault(m.group(1), pad.net)
    return out


def reference_pins(board: Board, fp: Footprint, vcco: dict[str, str], io_bank: str) -> set[str]:
    """Pins of `fp` that carry a bank's reference and no signal, so the design has no port for them (UG471
    v1.10 Ch. 1, "VREF" and "DCI"; FPGA-TN-02032 4.5, VREF1): a VREF pin whose net is named after it (VREF_DDR,
    DDR_VREF) or joins several VREF pins, and a VRN or VRP pin whose net only holds a resistor to the bank's
    supply (VRN) or to ground (VRP). `vcco`: bank -> supply net."""
    on: dict[str, list[tuple[Footprint, Pad]]] = defaultdict(list)
    for other in board.footprints:
        for p in other.pads:
            if p.net:
                on[p.net].append((other, p))
    out: set[str] = set()
    for pad in fp.pads:
        func, net = (pad.pin_function or "").upper(), norm(pad.net or "")
        if not pad.net:
            continue
        if "VREF" in func:
            several = sum("VREF" in (p.pin_function or "").upper() for _, p in on[pad.net]) > 1
            if several or net.startswith("vref") or net.endswith("vref"):
                out.add(pad.pin)
        elif m := re.search(r"_VR([NP])_", func):
            others = [f for f, p in on[pad.net] if p is not pad]
            far = {p.net for f in others for p in f.pads if p.net != pad.net}
            bank = re.search(io_bank, pad.pin_function or "")
            supply = vcco.get(bank.group(1)) if bank else None
            fits = far == {supply} if m[1] == "N" else len(far) == 1 and "gnd" in norm(str(*far))
            if len(others) == 1 and others[0].refdes.startswith("R") and len(others[0].pads) == 2 and fits:
                out.add(pad.pin)
    return out


def _check_fpga(ctx: _Ctx) -> list[Finding]:
    fam = ctx.fam
    pads = {p.pin: p for p in ctx.fp.pads}
    by_net = {norm(p.net): p for p in ctx.fp.pads if p.net}
    banks = _banks(ctx)
    references = reference_pins(ctx.board, ctx.fp, banks, fam.io_bank)
    out: list[Finding] = []
    used: set[str] = set()
    for port in ctx.ports.values():
        if port.pin is None:
            continue
        used.add(port.pin)
        pad = pads.get(port.pin)
        if pad is None:
            out.append(ctx.finding(port.name, None, f"port {port.name} on pin {port.pin}: footprint has no such pin"))
            continue
        if pad.net is None or norm(pad.net) != norm(port.name):
            other = by_net.get(norm(port.name))
            where = f"; net for {port.name} is on pin {other.pin}" if other else ""
            out.append(
                ctx.finding(
                    port.name,
                    pad,
                    f"port {port.name} on pin {port.pin}, board pin carries {pad.net or 'no net'}{where}",
                )
            )
        func = pad.pin_function or ""
        bank = ctx.bank(pad)
        if port.iostandard and bank:
            need = fam.vcco.get(port.iostandard.upper())
            vnet = banks.get(bank)
            have = net_volts(vnet, ctx.fpga.net_voltages) if vnet else None
            if need is not None and have is not None and abs(need - have) > 1e-6:
                out.append(
                    ctx.finding(
                        port.name,
                        pad,
                        f"{port.iostandard} needs VCCO {need:g} V, bank {bank} is on {vnet} ({have:g} V)",
                        measured=have,
                        limit=need,
                        unit="V",
                    )
                )
        if ctx.functions and port.clock and not re.search(fam.clock_pin, func):
            out.append(
                ctx.finding(
                    port.name,
                    pad,
                    f"clock port {port.name} on pin {port.pin} ({func or 'no pin function'}) is not clock-capable",
                )
            )
    unused = open_pin_nets(ctx.board)
    for pad in sorted(ctx.fp.pads, key=lambda p: p.pin):
        if pad.net and pad.net not in unused and pad.pin not in used and ctx.is_io(pad) and pad.pin not in references:
            out.append(ctx.finding(pad.net, pad, f"net {pad.net} on I/O pin {pad.pin} has no port in the {ctx.kind}"))
    return out


def _notes(ctx: _Ctx) -> list[str]:
    notes: list[str] = []
    banks = _banks(ctx)
    for bank, net in sorted(banks.items()):
        if net_volts(net, ctx.fpga.net_voltages) is None:
            notes.append(f"{ctx.fpga.refdes} bank {bank}: voltage of {net} unknown (add fpga net_voltages)")
    unknown = sorted(
        {p.iostandard for p in ctx.ports.values() if p.iostandard and p.iostandard.upper() not in ctx.fam.vcco}
    )
    if unknown:
        notes.append(f"{ctx.fpga.refdes}: IOSTANDARD not in {ctx.fam.name} table: {', '.join(unknown)}")
    return notes


def _pin_banks(fpga: FpgaSpec, fp: Footprint, base: Path) -> tuple[dict[str, str], str]:
    """Ball -> bank from fpga.pinout, and a note saying what was used (D-126)."""
    if not fpga.pinout:
        return {}, f"{fpga.refdes}: bank VCCIO not checked (pin functions carry no bank; set fpga pinout)"
    try:
        table = load_pinout(base / fpga.pinout)
    except (OSError, UnicodeDecodeError, PinoutError) as exc:
        return {}, f"{fpga.refdes}: bank VCCIO not checked (cannot read pinout {fpga.pinout}: {exc})"
    balls = {p.pin for p in fp.pads}
    if fpga.pinout_package:
        if fpga.pinout_package not in table.packages:
            known = ", ".join(table.packages)
            return (
                {},
                f"{fpga.refdes}: bank VCCIO not checked (no column {fpga.pinout_package} in {fpga.pinout}: {known})",
            )
        package = fpga.pinout_package
        share = len(balls & set(table.banks(package))) / max(1, len(balls))
    else:
        package, share = table.best_package(balls)
    if share < MIN_PINOUT_COVER:
        return {}, f"{fpga.refdes}: bank VCCIO not checked ({fpga.pinout} {package} covers {share:.0%} of its pins)"
    return table.banks(package), f"{fpga.refdes}: banks from {fpga.pinout} column {package} ({share:.0%} of pins)"


def _has_functions(fam: IoStandards, functions: Iterable[str]) -> bool:
    return any(re.search(fam.io_bank, f) or (fam.io_pin and re.search(fam.io_pin, f)) for f in functions)


def _read_functions(path: Path, fpga: FpgaSpec, balls: set[str]) -> dict[str, str]:
    text = path.read_text(encoding="utf-8-sig")
    if found := parse_pin_functions(text):
        return found
    table = parse_pinout(text)
    return table.functions(fpga.pinout_package or table.best_package(balls)[0])


def with_functions(board: Board, fpga: FpgaSpec, fam: IoStandards, base: Path) -> tuple[Board, str | None, bool]:
    """The board with the pin functions of the FPGA, taken from the maker's file where the board has none; a note, and
    whether there are functions now (phase-60/03)."""
    fp = next(f for f in board.footprints if f.refdes == fpga.refdes)
    if _has_functions(fam, (p.pin_function or "" for p in fp.pads)):
        return board, None, True
    balls = {p.pin for p in fp.pads if p.pin}
    why: list[str] = []
    for name in (n for n in (fpga.package_delays, fpga.pinout) if n):
        try:
            found = _read_functions(base / name, fpga, balls)
        except (OSError, UnicodeDecodeError, PinoutError):
            why.append(f"{name} cannot be read for them")
            continue
        share = len(balls & found.keys()) / max(1, len(balls))
        if not _has_functions(fam, found.values()):
            why.append(f"{name} names none")
        elif share < MIN_PINOUT_COVER:
            why.append(f"{name} covers {share:.0%} of its pins")
        else:
            pads = tuple(p.model_copy(update={"pin_function": found.get(p.pin)}) for p in fp.pads)
            full = fp.model_copy(update={"pads": pads})
            footprints = tuple(full if f is fp else f for f in board.footprints)
            note = f"{fpga.refdes}: the board names no pin functions, read from {name} ({share:.0%} of pins)"
            return board.model_copy(update={"footprints": footprints}), note, True
    reason = "; ".join(why) or "give the maker's package file as fpga package_delays or pinout"
    note = f"{fpga.refdes}: ports compared with nets only, no bank voltage, clock pin or net without a port: "
    return board, f"{note}the board names no pin functions ({reason})", False


@check("t2.fpga_pins", 2)
def fpga_pins(board: Board, constraints: Constraints) -> CheckResult:
    spec = constraints.spec
    if not spec.fpga:
        raise SkipCheck("no fpga entry in the constraints")
    families = {f.name: f for f in spec.io_standards}
    base = Path(constraints.source).parent if constraints.source else Path()
    findings: list[Finding] = []
    notes: list[str] = []
    with_file = [f for f in spec.fpga if f.xdc or f.lpf]
    if not with_file:
        raise SkipCheck("no fpga entry names an xdc or lpf file")
    for fpga in with_file:
        pin_file = fpga.xdc or fpga.lpf
        assert pin_file is not None
        fam = families.get(fpga.family)
        if fam is None:
            raise SkipCheck(f"fpga {fpga.name}: unknown family {fpga.family!r} (include its pack)")
        fp = next((f for f in board.footprints if f.refdes == fpga.refdes), None)
        if fp is None:
            raise SkipCheck(f"fpga {fpga.name}: no footprint {fpga.refdes} on the board")
        path = base / pin_file
        try:
            if fpga.xdc:
                ports = load_xdc(path)
            else:
                read = load_lpf(path)
                ports = read.ports
                if read.unknown:
                    lines = ", ".join(str(n) for n in read.unknown[:5])
                    notes.append(f"{fpga.refdes}: {len(read.unknown)} LPF statement(s) not read (lines {lines})")
        except (OSError, UnicodeDecodeError, XdcError) as exc:
            raise SkipCheck(f"fpga {fpga.name}: cannot read {path}: {exc}") from exc
        named, source, functions = with_functions(board, fpga, fam, base)
        if source:
            notes.append(source)
        fp = next(f for f in named.footprints if f.refdes == fpga.refdes)
        ctx = _Ctx(named, fpga, fam, fp, ports, pin_file, "XDC" if fpga.xdc else "LPF", functions=functions)
        if fam.io_pin and functions:
            ctx.pin_banks, note = _pin_banks(fpga, fp, base)
            notes.append(note)
        findings += _check_fpga(ctx)
        notes += _notes(ctx)
    note = "; ".join(notes) if notes else f"fpga pins: {len(with_file)} device(s) checked"
    return CheckResult(findings, note=note)
