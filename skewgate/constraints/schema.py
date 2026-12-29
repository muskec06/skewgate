# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Typed constraints.yaml schema (D-007: every limit cites its source).

A limit is written as
    max_skew: {value: 10, unit: ps, source: {document: UG586, revision: v1.9, section: "ch. 1"}}
or, inheriting the entry's `source`, as a string:
    max_skew: 10 ps
Units are converted to the internal ones: mm, ps, ohm, Hz, pct (ratio), x (factor).
"""

from __future__ import annotations

import fnmatch
import re
from collections.abc import Iterator
from typing import Annotated, Any, Literal, cast

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

UNITS: dict[str, tuple[str, float]] = {
    "mm": ("length", 1.0),
    "um": ("length", 1e-3),
    "mil": ("length", 0.0254),
    "in": ("length", 25.4),
    "ps": ("delay", 1.0),
    "ns": ("delay", 1e3),
    "ohm": ("impedance", 1.0),
    "hz": ("frequency", 1.0),
    "khz": ("frequency", 1e3),
    "mhz": ("frequency", 1e6),
    "ghz": ("frequency", 1e9),
    "pct": ("ratio", 1.0),
    "%": ("ratio", 1.0),
    "x": ("factor", 1.0),
}
INTERNAL = {"length": "mm", "delay": "ps", "impedance": "ohm", "frequency": "Hz", "ratio": "pct", "factor": "x"}
_TEXT = re.compile(r"^\s*(-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)\s*([A-Za-z%]+)\s*$")


class _Model(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Source(_Model):
    document: str = Field(min_length=1)
    revision: str = Field(min_length=1)
    section: str = Field(min_length=1)

    def __str__(self) -> str:
        return f"{self.document} {self.revision}, {self.section}"


class Limit(_Model):
    """A limit in internal units; `given` keeps the value as written."""

    value: float
    unit: str
    dimension: str
    given: str
    source: Source
    verified: bool = True  # False: value not yet checked against the cited document

    @model_validator(mode="before")
    @classmethod
    def _convert(cls, raw: Any) -> Any:
        if not isinstance(raw, dict):
            return raw
        data = dict(cast(dict[str, Any], raw))
        if "dimension" in data:
            return data
        value, unit = data.get("value"), data.get("unit")
        if isinstance(value, str):
            m = _TEXT.match(value)
            if not m:
                raise ValueError(f"cannot read {value!r}; write e.g. '10 ps'")
            value, unit = float(m.group(1)), m.group(2)
        if unit is None:
            raise ValueError("a limit needs a unit")
        key = str(unit).lower()
        if key not in UNITS:
            raise ValueError(f"unknown unit {unit!r}; known: {', '.join(sorted(UNITS))}")
        if not isinstance(value, int | float) or isinstance(value, bool):
            raise ValueError("limit value must be a number")
        dim, scale = UNITS[key]
        data.update(value=float(value) * scale, unit=INTERNAL[dim], dimension=dim, given=f"{value:g} {unit}")
        return data

    def __str__(self) -> str:
        return f"{self.value:g} {self.unit}"


def _dim(*dimensions: str) -> AfterValidator:
    def check(limit: Limit) -> Limit:
        if limit.dimension not in dimensions:
            wanted = " or ".join(f"a {d} ({INTERNAL[d]})" for d in dimensions)
            raise ValueError(f"expected {wanted}, got {limit.given}")
        return limit

    return AfterValidator(check)


Length = Annotated[Limit, _dim("length")]
Delay = Annotated[Limit, _dim("delay")]
Match = Annotated[Limit, _dim("delay", "length")]  # judged in the unit its document gives (D-294)
Impedance = Annotated[Limit, _dim("impedance")]
Ratio = Annotated[Limit, _dim("ratio")]
Factor = Annotated[Limit, _dim("factor")]


class _Entry(_Model):
    """An entry whose limits may inherit its `source`."""

    name: str = Field(min_length=1)
    source: Source | None = None
    verified: bool = True  # inherited by limits that do not set it

    @model_validator(mode="before")
    @classmethod
    def _inherit(cls, raw: Any) -> Any:
        if not isinstance(raw, dict):
            return raw
        data = dict(cast(dict[str, Any], raw))
        source = data.get("source")
        for key in list(data):
            value = data[key]
            if key in ("source", "verified") or value is None or not _is_limit_field(cls, key):
                continue
            if isinstance(value, str | int | float) and not isinstance(value, bool):
                value = {"value": value}  # a bare number fails later with "needs a unit"
            if isinstance(value, dict) and "source" not in value:
                if source is None:
                    raise ValueError(f"{key}: limit has no source and the entry has none (D-007)")
                value = {**cast(dict[str, Any], value), "source": source}
            if isinstance(value, dict) and "verified" not in value and data.get("verified") is False:
                value = {**cast(dict[str, Any], value), "verified": False}
            data[key] = value
        return data

    def limits(self) -> Iterator[tuple[str, Limit]]:
        for key in type(self).model_fields:
            value = getattr(self, key)
            if isinstance(value, Limit):
                yield key, value


def _is_limit_field(cls: type[BaseModel], key: str) -> bool:
    field = cls.model_fields.get(key)
    return field is not None and "Limit" in str(field.annotation)


Globs = Annotated[tuple[str, ...], Field(min_length=1)]


class ImpedanceTarget(_Entry):
    """Impedance target. The most specific target applies to a trace (phase-9/02):
    `breakout` (within that distance of a pad of an `endpoints` device) counts 2, `nets` 1."""

    layers: Globs
    net_classes: tuple[str, ...] = ()
    nets: tuple[str, ...] = ()  # net-name globs; empty: every net
    breakout: Length | None = None  # only traces whose middle lies this close to an endpoint pad
    target: Impedance
    tolerance: Ratio
    differential: bool = False

    @property
    def specificity(self) -> int:
        return 2 * (self.breakout is not None) + bool(self.nets)


class NetClassSpec(_Entry):
    nets: Globs
    track_width: Length | None = None
    clearance: Length | None = None
    via_diameter: Length | None = None
    via_drill: Length | None = None
    diff_pair_width: Length | None = None
    diff_pair_gap: Length | None = None


class LayerRole(_Entry):
    """Role of a copper layer; `name` is the layer name, e.g. In1.Cu."""

    role: Literal["signal", "plane", "mixed"]
    nets: tuple[str, ...] = ()  # plane nets; their own tracks are allowed on the plane
    max_escape: Length | None = None  # tracks per net up to this length are allowed on a plane


class Group(_Entry):
    nets: Globs
    pairs: bool = False
    reference: tuple[str, ...] = ()  # plane nets this group must run over (t2.reference_plane)
    relative_to: str | None = None
    max_skew: Match | None = None
    min_skew: Match | None = None  # other side of max_skew, net minus relative_to; without it: -max_skew (D-301)
    min_delay: Match | None = None
    max_delay: Match | None = None
    with_package: bool = False  # the document counts the package in these lengths: undecided without it (D-297)
    trace_only: bool = False  # min_delay and max_delay hold for the trace on the board, without the package (D-307)
    max_pair_skew: Match | None = None
    # lengths of this group count as stripline: track on an outer layer is divided by this (TI: 1.1, D-302)
    microstrip_factor: float | None = Field(default=None, ge=1)
    max_stub: Length | None = None  # via stub length (t2.via_stub)
    max_return_via: Length | None = None  # return via distance at reference-plane changes (t2.return_via)
    rise_time: Delay | None = None  # aggressor edge rate; without max_crosstalk the largest noise is only listed
    max_crosstalk: Ratio | None = None  # t2.crosstalk, percent of the aggressor swing
    # t1.clock_lag: delay of `clock` (net or pair base) minus each member's, measured between the
    # group's endpoints, within [min_clock_lag, max_clock_lag] (DDR3 CK after DQS at each DRAM; D-135)
    clock: str | None = None
    min_clock_lag: Match | None = None
    max_clock_lag: Match | None = None

    @model_validator(mode="after")
    def _check(self) -> Group:
        if (self.min_clock_lag is not None or self.max_clock_lag is not None) and self.clock is None:
            raise ValueError("min_clock_lag / max_clock_lag need clock")
        if len({x.unit for x in self._matched()}) > 1:
            raise ValueError(
                "max_skew, min_skew, min_clock_lag and max_clock_lag of a group are all delays or all lengths"
            )
        if self.relative_to is not None and self.max_skew is None:
            raise ValueError("relative_to needs max_skew")
        if self.min_skew is not None and (self.max_skew is None or self.min_skew.value > self.max_skew.value):
            raise ValueError("min_skew needs a max_skew that is not smaller")
        if self.max_pair_skew is not None and not self.pairs:
            raise ValueError("max_pair_skew needs pairs: true")
        if self.min_delay and self.max_delay and self.min_delay.unit != self.max_delay.unit:
            raise ValueError("min_delay and max_delay of a group are both delays or both lengths")
        if self.min_delay and self.max_delay and self.min_delay.value > self.max_delay.value:
            raise ValueError("min_delay is larger than max_delay")
        own = (*self._matched(), self.max_pair_skew, self.min_delay, self.max_delay)
        if self.microstrip_factor is not None and any(x is not None and x.unit != "mm" for x in own):
            raise ValueError("microstrip_factor needs limits given as lengths")
        if self.rise_time is None and self.max_crosstalk is not None:
            raise ValueError("max_crosstalk needs rise_time")
        if self.max_return_via is not None and not self.reference:
            raise ValueError("max_return_via needs reference")
        return self

    def _matched(self) -> list[Limit]:
        every = (self.max_skew, self.min_skew, self.min_clock_lag, self.max_clock_lag)
        return [x for x in every if x is not None]

    @property
    def match_unit(self) -> str | None:
        """ "ps" or "mm": what the group's skew and clock lag are measured in; None without such a limit."""
        return next((x.unit for x in self._matched()), None)


class SpacingRule(_Entry):
    nets: Globs
    min_gap: Length | None = None
    gap_factor: Factor | None = None
    min_run: Length | None = None

    @model_validator(mode="after")
    def _check(self) -> SpacingRule:
        if (self.min_gap is None) == (self.gap_factor is None):
            raise ValueError("give exactly one of min_gap and gap_factor")
        return self

    @property
    def min_run_mm(self) -> float:
        return self.min_run.value if self.min_run else 0.0

    @property
    def limit(self) -> Limit:
        found = self.min_gap or self.gap_factor
        assert found is not None
        return found

    def required_gap(self, width_a: float, width_b: float) -> float:
        if self.min_gap is not None:
            return self.min_gap.value
        return (self.gap_factor.value if self.gap_factor else 0.0) * max(width_a, width_b)


class DecouplingRule(_Entry):
    """Per device matching `device` and per power net matching `nets`: at least `min_count`
    capacitors (refdes C*, one pad on the power net, one on a `ground` net, value `value`
    if given) within `max_distance` of a device pin on that net. The entry's source covers
    `min_count`."""

    device: str = Field(min_length=1)  # refdes glob, e.g. "U*"
    nets: Globs
    ground: Globs = ("GND*",)
    value: str | None = None  # e.g. "100nF"; compared as capacitance
    min_count: int = Field(default=1, ge=1)
    max_distance: Length | None = None

    @model_validator(mode="after")
    def _check(self) -> DecouplingRule:
        if self.source is None:
            raise ValueError("decoupling rule needs a source for min_count (D-007)")
        if self.value is not None and farads(self.value) is None:
            raise ValueError(f"cannot read capacitor value {self.value!r}; write e.g. '100nF' or '4u7'")
        return self


_CAP = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*([pnuµm]?)(\d*)\s*F?(?![A-Za-z0-9])", re.IGNORECASE)
_CAP_SCALE = {"": 1.0, "p": 1e-12, "n": 1e-9, "u": 1e-6, "µ": 1e-6, "m": 1e-3}


def farads(text: str) -> float | None:
    """Capacitance of a value field such as '100nF', '0.1u', '4u7', '1 uF 16V'; None if unreadable."""
    m = _CAP.match(text)
    if not m:
        return None
    whole, prefix, frac = m.groups()
    if frac and ("." in whole or not prefix):
        return None
    return float(f"{whole}.{frac}" if frac else whole) * _CAP_SCALE[prefix.lower()]


class IoStandards(_Entry):
    """FPGA family I/O data: VCCO volts per IOSTANDARD and pin-function patterns (regex).
    The entry's source covers the table. Volts are plain numbers (not a limit unit)."""

    vcco: dict[str, float] = Field(min_length=1)  # IOSTANDARD -> required bank VCCO in V
    io_bank: str = r"^IO_.*_(\d+)$"  # pin function of a user I/O; group 1 = bank
    vcco_pin: str = r"^VCCO_(\d+)$"  # pin function of a bank supply pin; group 1 = bank
    clock_pin: str = r"_[MS]RCC_"  # clock-capable pin function
    io_pin: str | None = None  # user I/O whose bank comes from the device pinout (fpga[].pinout; D-126)

    @model_validator(mode="after")
    def _check(self) -> IoStandards:
        if self.source is None:
            raise ValueError("io_standards entry needs a source for its table (D-007)")
        for key in ("io_bank", "vcco_pin", "clock_pin", "io_pin"):
            try:
                re.compile(getattr(self, key) or "")
            except re.error as exc:
                raise ValueError(f"{key}: bad regex: {exc}") from exc
        return self


class FpgaSpec(_Entry):
    """An FPGA on the board, its pin constraints file and its package delays (paths relative to
    the constraints file; both user supplied, both optional)."""

    refdes: str = Field(min_length=1)
    xdc: str | None = None  # t2.fpga_pins (Xilinx)
    lpf: str | None = None  # t2.fpga_pins (Lattice); at most one of xdc and lpf (D-125)
    pinout: str | None = None  # device pinout CSV: bank per ball where pin functions give none (D-126)
    pinout_package: str | None = None  # its package column; default: the one matching the footprint
    package_delays: str | None = None  # Vivado write_csv output or pin,min_ps,max_ps; used by t1.skew
    # Without a package_delays file: package delay = pad die length on the board x this (D-045).
    die_length_ps_per_mm: float | None = Field(default=None, gt=0)
    family: str = Field(min_length=1)  # name of an io_standards entry (may come from a pack)
    net_voltages: dict[str, float] = {}  # VCCO net -> V, when the net name does not say it

    @model_validator(mode="after")
    def _one_pin_file(self) -> FpgaSpec:
        if self.xdc is not None and self.lpf is not None:
            raise ValueError("give either xdc or lpf, not both")
        return self


class SolderMask(_Entry):
    """The board's solder mask, both sides (phase-30/01): each value given replaces the stackup's in the
    outer-layer speed solve. The entry's source covers `eps_r`, a plain number as in the stackup.
    A min/max pair is the tolerance: the delay checks also judge at its ends (phase-30/02)."""

    name: str = "solder_mask"
    thickness: Length | None = None  # over the copper
    eps_r: float | None = Field(default=None, ge=1)
    min_thickness: Length | None = None
    max_thickness: Length | None = None
    min_eps_r: float | None = Field(default=None, ge=1)
    max_eps_r: float | None = Field(default=None, ge=1)

    @model_validator(mode="after")
    def _check(self) -> SolderMask:
        values = (self.thickness, self.eps_r, self.min_thickness, self.max_thickness, self.min_eps_r, self.max_eps_r)
        if all(v is None for v in values):
            raise ValueError("solder_mask needs thickness or eps_r, or a range of one")
        if any(v is not None and v.value <= 0 for v in (self.thickness, self.min_thickness, self.max_thickness)):
            raise ValueError("solder_mask thickness must be above 0")
        if (self.min_thickness is None) != (self.max_thickness is None):
            raise ValueError("min_thickness and max_thickness go together")
        if (self.min_eps_r is None) != (self.max_eps_r is None):
            raise ValueError("min_eps_r and max_eps_r go together")
        if (self.eps_r is not None or self.min_eps_r is not None) and self.source is None:
            raise ValueError("solder_mask eps_r needs a source (D-007)")
        nominal = {"thickness": self.thickness.value if self.thickness else None, "eps_r": self.eps_r}
        for what, span in (("thickness", self.thickness_range), ("eps_r", self.eps_r_range)):
            value = nominal[what]
            if span is not None and span[0] > span[1]:
                raise ValueError(f"min_{what} is larger than max_{what}")
            if span is not None and value is not None and not span[0] <= value <= span[1]:
                raise ValueError(f"solder_mask {what} lies outside its range")
        return self

    @property
    def thickness_range(self) -> tuple[float, float] | None:
        """(min, max) in mm."""
        lo, hi = self.min_thickness, self.max_thickness
        return None if lo is None or hi is None else (lo.value, hi.value)

    @property
    def eps_r_range(self) -> tuple[float, float] | None:
        lo, hi = self.min_eps_r, self.max_eps_r
        return None if lo is None or hi is None else (lo, hi)


class T3Budget(_Model):
    """Tier-3 run budget (D-043): sections solved per run and wall time."""

    max_sections: int = Field(default=5, ge=1)  # openEMS runs at most; own solves have no limit (D-188)
    max_minutes: float = Field(default=60.0, gt=0)
    f_max_ghz: float = Field(default=5.0, gt=0)  # highest solved frequency
    openems: bool = False  # solve outer-layer impedance with openEMS instead of the own solve (D-184)
    workers: int | None = Field(default=None, ge=1)  # processes for own-solver sections; None: CPU count (D-091)


class BoardInfo(_Model):
    name: str = Field(min_length=1)
    notes: str | None = None


def _unique[T: _Entry](entries: tuple[T, ...], what: str) -> tuple[T, ...]:
    names = [e.name for e in entries]
    dup = sorted({n for n in names if names.count(n) > 1})
    if dup:
        raise ValueError(f"duplicate {what} name(s): {', '.join(dup)}")
    return entries


Topology = Literal["component", "dimm"]
SAME_RATE = 1  # Mb/s: 1067 is written for 1066, 1867 for 1866


class DataRate(_Model):
    """How fast a memory runs, and how fast it and its controller may (D-313); all in Mb/s per data line."""

    fpga: int = Field(gt=0)  # the highest rate of the FPGA's speed grade in its package
    memory: int = Field(gt=0)  # the speed bin of the memory, 1600 for DDR3-1600
    actual: int = Field(gt=0)

    def __str__(self) -> str:
        return f"{self.actual} Mb/s (FPGA rated {self.fpga}, memory rated {self.memory})"


class Derating(_Model):
    """A maker's table of the skew allowed below the highest rate, for some templates of a pack."""

    templates: tuple[str, ...] = Field(min_length=1)
    memory: tuple[int, ...] = Field(min_length=1)  # rated Mb/s of each column
    fpga: dict[int, dict[int, tuple[float | None, ...]]]  # rated Mb/s -> actual Mb/s -> ps per column; None: not given
    source: Source
    verified: bool = False

    @model_validator(mode="after")
    def _rows(self) -> Derating:
        if any(len(row) != len(self.memory) for rows in self.fpga.values() for row in rows.values()):
            raise ValueError("every row needs one value per memory rating")
        return self

    def widest(self) -> float:
        return max(v for rows in self.fpga.values() for row in rows.values() for v in row if v is not None)

    def limit(self, rate: DataRate) -> Limit:
        """Between two rates of the table the tighter side counts: a lower rating, a higher actual rate."""
        fpga = max((r for r in self.fpga if r <= rate.fpga + SAME_RATE), default=None)
        memory = max((r for r in self.memory if r <= rate.memory + SAME_RATE), default=None)
        value = None
        if fpga is not None and memory is not None:
            actual = min((r for r in self.fpga[fpga] if r >= rate.actual - SAME_RATE), default=None)
            value = None if actual is None else self.fpga[fpga][actual][self.memory.index(memory)]
        if value is None:
            raise ValueError(f"no limit for {rate} in {self.source.document}, {self.source.section}")
        source = self.source.model_dump()
        return Limit.model_validate({"value": f"{value:g} ps", "source": source, "verified": self.verified})


class ConstraintSet(_Model):
    version: Literal[1] = 1
    board: BoardInfo | None = None
    includes: tuple[str, ...] = ()
    # pack name -> the only net-name prefix its derivation accepts, e.g. "DDR3_"; several for several buses (D-215)
    prefixes: dict[str, str | tuple[str, ...]] = {}
    # net -> the name the packs shall read instead, where a net's own name does not tell what it is (D-226)
    names: dict[str, str] = {}
    # pack name -> what the FPGA is routed to: memory devices on the board (default) or a DIMM socket (D-146)
    topology: dict[str, Topology] = {}
    data_rate: dict[str, DataRate] = {}  # pack name -> the rates that choose its skew limits; default: the highest
    # group-name glob -> (driver, receiver) refdes globs: delay-group nets are measured pad to pad
    # between them (other pads, e.g. terminations, are stubs); nets without both are not checked
    endpoints: dict[str, tuple[str, str]] = {}

    def endpoints_for(self, group: str) -> tuple[str, str] | None:
        for pattern, ends in self.endpoints.items():
            if fnmatch.fnmatchcase(group, pattern):
                return ends
        return None

    def prefixes_of(self, pack: str) -> tuple[str | None, ...]:
        """The net-name prefix of each bus of `pack`; (None,) takes any prefix."""
        given = self.prefixes.get(pack)
        return (given,) if given is None or isinstance(given, str) else given

    layers: tuple[LayerRole, ...] = ()
    impedance: tuple[ImpedanceTarget, ...] = ()
    net_classes: tuple[NetClassSpec, ...] = ()
    groups: tuple[Group, ...] = ()
    spacing: tuple[SpacingRule, ...] = ()
    decoupling: tuple[DecouplingRule, ...] = ()
    io_standards: tuple[IoStandards, ...] = ()
    fpga: tuple[FpgaSpec, ...] = ()
    solder_mask: SolderMask | None = None
    t3: T3Budget = T3Budget()

    @model_validator(mode="after")
    def _names(self) -> ConstraintSet:
        _unique(self.layers, "layer")
        _unique(self.impedance, "impedance")
        _unique(self.net_classes, "net class")
        _unique(self.groups, "group")
        _unique(self.spacing, "spacing")
        _unique(self.decoupling, "decoupling")
        _unique(self.io_standards, "io_standards")
        _unique(self.fpga, "fpga")
        stray = sorted(set(self.topology) - set(self.includes))
        if stray:
            raise ValueError(f"topology names pack(s) not in includes: {', '.join(stray)}")
        if stray := sorted(set(self.data_rate) - set(self.includes)):
            raise ValueError(f"data_rate names pack(s) not in includes: {', '.join(stray)}")
        return self

    def entries(self) -> Iterator[tuple[str, _Entry]]:
        for section in (
            "layers",
            "impedance",
            "net_classes",
            "groups",
            "spacing",
            "decoupling",
            "io_standards",
            "fpga",
        ):
            for entry in getattr(self, section):
                yield section, entry

    def limits(self) -> Iterator[tuple[str, Limit]]:
        """(path, limit) for every limit, e.g. ("groups.DQ.max_skew", Limit)."""
        for section, entry in self.entries():
            for key, limit in entry.limits():
                yield f"{section}.{entry.name}.{key}", limit
        if self.solder_mask is not None:
            for key, limit in self.solder_mask.limits():
                yield f"solder_mask.{key}", limit


class PackInfo(_Model):
    name: str = Field(min_length=1)
    title: str = Field(min_length=1)
    notes: tuple[str, ...] = ()


class DeriveMember(_Model):
    """Net-name regex; the lane is regex group `lane_from` divided by `per`, or, with `lane_names`,
    the lane that group's text names (x16 parts: `L` -> 0, `U` -> 1 for LDQS/UDQS, LDM/UDM)."""

    regex: str = Field(min_length=1)
    lane_from: str | None = "lane"  # None (or a regex without that group): lane 0
    per: int = Field(default=1, ge=1)
    lane_names: dict[str, int] = {}  # text of `lane_from` -> lane; other text: the net is not taken


class Derive(_Model):
    """Make one group per lane from a template group of the pack."""

    template: str
    name: str = Field(min_length=1)  # may use {lane}
    members: tuple[DeriveMember, ...] = Field(min_length=1)
    relative_to: str | None = None  # may use {lane}, {lane_name} and {prefix}; "a|b": first on the board; else dropped
    clock: str | None = None  # as relative_to; when none is on the board, clock and its lag limits are dropped
    bits: Literal[4, 8] | None = None  # only for a bus with so many data nets per strobe (DDR5 with x4 or x8 memories)
    only_with_reference: bool = False  # no group when relative_to is not on the board (LPDDR5 without RDQS)


class PackFile(ConstraintSet):
    """A rule pack: constraints plus lane templates and derivation rules."""

    pack: PackInfo
    templates: tuple[Group, ...] = ()
    derive: tuple[Derive, ...] = ()
    derive_from: str | None = None  # a pack whose derive rules this one uses with its own templates (D-240)
    within: tuple[str, ...] = ()  # templates whose max_skew is between the nets of the group, whatever derive refers to
    topologies: dict[Topology, tuple[Group, ...]] = {}  # templates that replace the same-named ones (D-146)
    derating: tuple[Derating, ...] = ()  # max_skew of templates below the highest rate (D-313)

    @model_validator(mode="after")
    def _templates(self) -> PackFile:
        if self.derive and self.derive_from:
            raise ValueError("give derive or derive_from, not both")
        if self.within and not self.derive_from:
            raise ValueError("within needs derive_from")
        self.check_derive(self.derive)
        names = {t.name for t in self.templates}
        for topology, templates in self.topologies.items():
            _unique(templates, f"topology {topology} template")
            unknown = sorted({t.name for t in templates} - names)
            if unknown:
                raise ValueError(f"topology {topology} replaces unknown template(s): {', '.join(unknown)}")
        if unknown := sorted({t for d in self.derating for t in d.templates} - names):
            raise ValueError(f"derating of unknown template(s): {', '.join(unknown)}")
        return self

    def check_derive(self, derive: tuple[Derive, ...]) -> None:
        missing = sorted({d.template for d in derive} - {t.name for t in self.templates})
        if missing:
            raise ValueError(f"derive uses unknown template(s): {', '.join(missing)}")
        if unknown := sorted(set(self.within) - {d.template for d in derive}) if derive else []:
            raise ValueError(f"within names template(s) derive does not use: {', '.join(unknown)}")

    def for_topology(self, topology: Topology) -> PackFile:
        """The pack with the templates of `topology`; ValueError when it has none for it."""
        if topology == "component":
            return self
        if topology not in self.topologies:
            raise ValueError(f"pack {self.pack.name} has no limits for topology {topology}")
        new = {t.name: t for t in self.topologies[topology]}
        return self.model_copy(update={"templates": tuple(new.get(t.name, t) for t in self.templates)})

    def for_rate(self, rate: DataRate) -> PackFile:
        """The pack with the skew limits of `rate`; ValueError when its document gives none."""
        if not self.derating:
            raise ValueError(f"pack {self.pack.name} has no limits for lower rates")
        new = {name: d.limit(rate) for d in self.derating for name in d.templates}
        templates = (t.model_copy(update={"max_skew": new[t.name]}) if t.name in new else t for t in self.templates)
        return self.model_copy(update={"templates": tuple(templates)})
