# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Emit Altium Designer design rules (.RUL text) from constraints (own writer, D-048).

Public Altium documentation used:
- "Defining, Scoping & Managing PCB Design Rules" (rules are exported to and imported from
  *.RUL files through Export Rules / Import Rules in the PCB Rules and Constraints Editor);
- "Design Rule Types" (Clearance, Width, Matched Lengths, Differential Pairs Routing);
- "Query Language" (scope expressions: InNet, InNetClass, Net Like '...', Or).
The record layout (one rule per line, KEY=VALUE pairs separated by '|') is the text form
Altium writes for its rules; the exact key set has not been checked against an Altium
import yet (EXPERIMENTAL, see the header). Each rule is preceded by a comment record that
names the source of its limit. Limits Altium rules do not express (skew relative to one
net, pair skew, impedance, via stubs, crosstalk) are listed in the header and stay checked
by skewgate. Output is deterministic: fixed order, no timestamps or unique ids.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

from skewgate import __version__
from skewgate.constraints.kicad_dru import SkewSet, kicad_patterns
from skewgate.constraints.model import Constraints
from skewgate.constraints.schema import Group, Limit, NetClassSpec, SpacingRule

_COMMON = "SELECTION=FALSE|LAYER=UNKNOWN|LOCKED=FALSE|POLYGONOUTLINE=FALSE|USERROUTED=TRUE|UNIONINDEX=0"


def _q(text: str) -> str:
    return text.replace("'", "").replace("|", "/")


def _mm(value: float) -> str:
    return f"{value:.6f}".rstrip("0").rstrip(".") + "mm"


def scope(nets: tuple[str, ...]) -> str:
    """Altium query for a set of net globs: exact names as InNet, wildcards as Net Like."""
    parts: list[str] = []
    for glob in nets:
        for p in kicad_patterns(glob):
            part = f"Net Like '{_q(p)}'" if any(c in p for c in "*?") else f"InNet('{_q(p)}')"
            if part not in parts:
                parts.append(part)
    return parts[0] if len(parts) == 1 else " Or ".join(f"({p})" for p in parts)


class _Writer:
    def __init__(self, ps_per_mm: float | None) -> None:
        self.ps_per_mm = ps_per_mm
        self.lines: list[str] = []
        self.unsupported: list[str] = []
        self.notes: list[str] = []
        self.priority: dict[str, int] = {}

    def rule(self, kind: str, name: str, scope1: str, fields: list[str], limits: list[Limit]) -> None:
        prio = self.priority.get(kind, 0) + 1
        self.priority[kind] = prio
        comment = "; ".join(f"{lim.given} from {lim.source}" for lim in limits)
        head = f"{_COMMON}|RULEKIND={kind}|NETSCOPE=DifferentNets|LAYERKIND=SameLayer"
        self.lines.append(
            f"{head}|SCOPE1EXPRESSION={scope1}|SCOPE2EXPRESSION=All|NAME={_q(name)[:31]}|ENABLED=TRUE"
            f"|PRIORITY={prio}|COMMENT={_q(comment)}|DEFINEDBYLOGICALDOCUMENT=FALSE|" + "|".join(fields)
        )

    def length(self, limit: Limit) -> float | None:
        if limit.unit == "mm":
            return limit.value
        if limit.unit == "ps" and self.ps_per_mm:
            return limit.value / self.ps_per_mm
        return None

    def net_class(self, nc: NetClassSpec) -> None:
        s = scope(nc.nets)
        if nc.track_width is not None:
            w = _mm(nc.track_width.value)
            fields = [f"MAXLIMIT={w}", f"MINLIMIT={w}", f"PREFEREDWIDTH={w}"]
            self.rule("Width", f"{nc.name} width", s, fields, [nc.track_width])
        if nc.clearance is not None:
            gap = _mm(nc.clearance.value)
            self.rule("Clearance", f"{nc.name} clearance", s, [f"GAP={gap}", f"GENERICCLEARANCE={gap}"], [nc.clearance])
        if nc.diff_pair_gap is not None or nc.diff_pair_width is not None:
            fields: list[str] = []
            limits: list[Limit] = []
            if nc.diff_pair_width is not None:
                w = _mm(nc.diff_pair_width.value)
                fields += [f"MAXWIDTH={w}", f"MINWIDTH={w}", f"PREFEREDWIDTH={w}"]
                limits.append(nc.diff_pair_width)
            if nc.diff_pair_gap is not None:
                g = _mm(nc.diff_pair_gap.value)
                fields += [f"MAXGAP={g}", f"MINGAP={g}", f"PREFEREDGAP={g}"]
                limits.append(nc.diff_pair_gap)
            self.rule("DiffPairsRouting", f"{nc.name} pairs", s, fields, limits)
        if nc.via_diameter is not None or nc.via_drill is not None:
            self.unsupported.append(f"net class {nc.name}: via size (set a RoutingVias rule by hand)")

    def group(self, g: Group, package: str | None) -> None:
        if g.microstrip_factor is not None:
            package = f"limits for microstrip length divided by {g.microstrip_factor}"
        if package is not None:  # a matched-length rule would count the routed track alone (D-169)
            limits = (("skew", g.max_skew), ("min", g.min_delay), ("max", g.max_delay), ("pair skew", g.max_pair_skew))
            left = ", ".join(f"{what} {lim.given}" for what, lim in limits if lim is not None)
            if left:
                self.unsupported.append(f"group {g.name}: {left}: {package} (skewgate T1)")
            g = g.model_copy(update=dict.fromkeys(("max_skew", "min_skew", "min_delay", "max_delay", "max_pair_skew")))
        nets = g.nets + ((g.relative_to,) if g.relative_to else ())
        if g.max_skew is not None:
            tol = self.length(g.max_skew)
            if tol is None:
                self.unsupported.append(f"group {g.name}: skew {g.max_skew.given} (give --ps-per-mm to convert)")
            else:
                if g.relative_to:
                    self.notes.append(
                        f"group {g.name}: skew against {g.relative_to} written as matched lengths including it "
                        "(Altium matches to the longest net)"
                    )
                fields = [f"TOLERANCE={_mm(tol)}", "CHECKNETS=TRUE", "CHECKFROMTOS=FALSE", "CHECKDIFFPAIRS=FALSE"]
                self.rule("MatchedLengths", f"{g.name} skew", scope(nets), fields, [g.max_skew])
            if g.min_skew is not None:
                self.unsupported.append(
                    f"group {g.name}: lower side of the skew, {g.min_skew.given} (skewgate t1.skew)"
                )
        if g.max_skew is None and not g.pairs and (g.min_clock_lag or g.max_clock_lag):
            self.unsupported.append(f"group {g.name}: window behind {g.clock} (skewgate t1.clock_lag)")
        window = [(k, lim) for k, lim in (("MINLIMIT", g.min_delay), ("MAXLIMIT", g.max_delay)) if lim is not None]
        if window:
            sizes = [(k, self.length(lim)) for k, lim in window]
            if all(v is not None for _, v in sizes):
                fields = [f"{k}={_mm(v)}" for k, v in sizes if v is not None]
                self.rule("Length", f"{g.name} length", scope(g.nets), fields, [lim for _, lim in window])
            else:
                self.unsupported.append(f"group {g.name}: delay window (give --ps-per-mm to convert)")
        if g.max_pair_skew is not None:
            tol = self.length(g.max_pair_skew)
            if tol is None:
                self.unsupported.append(f"group {g.name}: pair skew {g.max_pair_skew.given} (give --ps-per-mm)")
            else:
                fields = [f"TOLERANCE={_mm(tol)}", "CHECKNETS=FALSE", "CHECKFROMTOS=FALSE", "CHECKDIFFPAIRS=TRUE"]
                self.rule("MatchedLengths", f"{g.name} pair skew", scope(g.nets), fields, [g.max_pair_skew])
        for what, lim in (("via stub", g.max_stub), ("crosstalk", g.max_crosstalk), ("return via", g.max_return_via)):
            if lim is not None:
                self.unsupported.append(f"group {g.name}: {what} {lim.given} (skewgate T2)")

    def spacing(self, r: SpacingRule) -> None:
        if r.min_gap is not None:
            gap = _mm(r.min_gap.value)
            self.rule(
                "Clearance", f"{r.name} spacing", scope(r.nets), [f"GAP={gap}", f"GENERICCLEARANCE={gap}"], [r.min_gap]
            )
        else:
            self.unsupported.append(f"spacing {r.name}: gap as a factor of trace width (skewgate t1.parallel_spacing)")


def emit_altium_rul(
    constraints: Constraints,
    ps_per_mm: float | None = None,
    board: str | None = None,
    sets: Mapping[str, SkewSet] | None = None,
) -> str:
    """Rule text; `ps_per_mm` converts delay limits into lengths (Altium rules take lengths), `board`
    names the board file the packs were resolved against, `sets` says for which groups the package delay
    is missing from the routed length (checks/t1/kicad_skew.py skew_sets)."""
    spec = constraints.spec
    w = _Writer(ps_per_mm)
    for nc in sorted(spec.net_classes, key=lambda e: e.name):
        w.net_class(nc)
    for g in sorted(spec.groups, key=lambda e: e.name):
        w.group(g, sets[g.name].package if sets and g.name in sets else None)
    for r in sorted(spec.spacing, key=lambda e: e.name):
        w.spacing(r)
    for imp in sorted(spec.impedance, key=lambda e: e.name):
        w.unsupported.append(f"impedance {imp.name}: {imp.target.given} +/- {imp.tolerance.given} (stackup / T3)")
    src = Path(constraints.source).name if constraints.source else "data"
    sha = f" (sha256 {constraints.sha256[:12]})" if constraints.sha256 else ""
    conv = f"{ps_per_mm:g} ps/mm" if ps_per_mm else "none"
    header = [
        f"; Generated by skewgate {__version__} from {src}{sha}. EXPERIMENTAL: not yet checked by an Altium import.",
        f"; Screening rules derived from constraints.yaml; edit the YAML, not this file. Delay to length: {conv}.",
        *(
            [f"; Packs {', '.join(spec.includes)} resolved against the nets of {board}."]
            if board and spec.includes
            else []
        ),
        *(f"; note: {n}" for n in w.notes),
        *(f"; not written: {u}" for u in w.unsupported),
    ]
    return "\n".join(header + w.lines) + "\n"
