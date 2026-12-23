# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Net classes and tuning profiles from constraints, as a reviewable patch to a .kicad_pro.

The patch is JSON. `apply_patch` upserts net classes by name (keeping keys
skewgate does not set), puts skewgate's netclass patterns first and keeps a
.bak of the project. Tuning profiles (delay per layer from the stackup, outer
layers solved as in the tier-1 checks, D-156) are written as "skewgate <class>" and named by
their class, so KiCad applies delay rules in ps (D-162, D-165). Not written, with the reason in
the summary: into a project last saved before KiCad 10 (KiCad drops them), where a layer has no
speed (KiCad counts it as 0 ps), and for a class that already names a profile of the user.
"""

from __future__ import annotations

import copy
import fnmatch
import json
import re
import shutil
from collections.abc import Iterable
from pathlib import Path
from typing import Any, cast

from skewgate.board.delay import STRIPLINE_SOURCE
from skewgate.board.model import Board
from skewgate.constraints.kicad_dru import kicad_patterns
from skewgate.constraints.model import Constraints
from skewgate.constraints.schema import NetClassSpec
from skewgate.sim.outer_speed import SolvedDelays

PATCH_FORMAT = "skewgate-kicad-pro-patch/1"
DEFAULT_WIDTH_MM = 0.127  # used for the single-trace profile when a class sets no width
PROFILE_PREFIX = "skewgate "
KICAD10_NET_SETTINGS = 5  # net_settings.meta.version KiCad 10 writes; it drops tuning profiles below that
_PROFILES = "tuning_profiles_impedance_geometric"
_FIELDS = ("clearance", "track_width", "via_diameter", "via_drill", "diff_pair_width", "diff_pair_gap")


def _round(v: float) -> float:
    return round(v, 6)


def _target_ohm(nc: NetClassSpec, constraints: Constraints, pair: bool) -> float | None:
    """Impedance target that names this class; shown in KiCad's profile, not used for the delay."""
    for t in constraints.spec.impedance:
        if nc.name in t.net_classes and t.differential == pair and not t.specificity:
            return _round(t.target.value)
    return None


def _profiles(nc: NetClassSpec, constraints: Constraints, delays: SolvedDelays) -> list[dict[str, Any]]:
    """Tuning profiles of a class: one for single traces and, when the class sets pair width and gap,
    one for the pair (odd mode at that gap). A class with pair values only gets no single profile."""
    lines: list[tuple[str, float, float | None]] = []
    pair = nc.diff_pair_width is not None and nc.diff_pair_gap is not None
    if nc.track_width is not None or not pair:
        lines.append((nc.name, nc.track_width.value if nc.track_width else DEFAULT_WIDTH_MM, None))
    if nc.diff_pair_width is not None and nc.diff_pair_gap is not None:
        lines.append((f"{nc.name} (pair)", nc.diff_pair_width.value, nc.diff_pair_gap.value))
    out: list[dict[str, Any]] = []
    copper = delays.board.copper_layers
    refs = {la: [copper[i - 1] if i else None, *copper[i + 1 : i + 2]] for i, la in enumerate(copper)}
    ends = (copper[0], copper[-1]) if copper else ("", "")
    via, height = delays.via_ps(*ends), delays.via_length(*ends)
    for name, width, gap in lines:
        layers = {la: delays.line_ps_per_mm(la, width, gap) for la in delays.board.copper_layers}
        entry: dict[str, Any] = {
            "name": name,
            "netclass": nc.name,
            "track_width_mm": _round(width),
            "ps_per_mm": {la: None if v is None else _round(v) for la, v in layers.items()},
            "references": refs,
            "via_ps_per_mm": _round(via / height) if via and height else None,
            "target_ohm": _target_ohm(nc, constraints, gap is not None),
            "sources": [*([outer] if (outer := delays.sources()) else []), STRIPLINE_SOURCE],
        }
        if gap is not None:
            entry["pair_gap_mm"] = _round(gap)
        out.append(entry)
    return out


def build_patch(constraints: Constraints, board: Board | None = None) -> dict[str, Any]:
    """Patch content: net classes, patterns and (with a board) tuning profiles."""
    classes: list[dict[str, Any]] = []
    patterns: list[dict[str, str]] = []
    profiles: list[dict[str, Any]] = []
    delays = SolvedDelays(board, constraints.spec.solder_mask) if board is not None else None
    for nc in sorted(constraints.spec.net_classes, key=lambda e: e.name):
        entry: dict[str, Any] = {"name": nc.name}
        for field in _FIELDS:
            lim = getattr(nc, field)
            if lim is not None:
                entry[field] = _round(lim.value)
        classes.append(entry)
        for glob in nc.nets:
            patterns += [{"netclass": nc.name, "pattern": p} for p in kicad_patterns(glob)]
        if delays is not None:
            profiles += _profiles(nc, constraints, delays)
    # most specific first: _prioritize ranks the new classes by it
    patterns.sort(key=lambda p: (p["pattern"].count("*") + p["pattern"].count("?"), -len(p["pattern"]), p["pattern"]))
    return {
        "format": PATCH_FORMAT,
        "constraints": Path(constraints.source).name if constraints.source else None,
        "net_settings": {"classes": classes, "netclass_patterns": patterns},
        "tuning_profiles": profiles,
    }


def _settings(project: dict[str, Any]) -> dict[str, Any]:
    raw = project.setdefault("net_settings", {})
    if not isinstance(raw, dict):
        raise ValueError("project net_settings is not an object")
    return cast(dict[str, Any], raw)


def _matches(pattern: str, net: str) -> bool:
    """A netclass pattern is a wildcard (* and ?) or a regular expression for the whole name."""
    if fnmatch.fnmatchcase(net, pattern.replace("[", "[[]")):
        return True
    try:
        return re.fullmatch(pattern, net) is not None
    except re.error:
        return False


def _rows(value: object) -> list[dict[str, Any]]:
    items = cast(list[object], value) if isinstance(value, list) else []
    return [cast(dict[str, Any], x) for x in items if isinstance(x, dict)]


def _table(value: object) -> dict[str, Any]:
    return cast(dict[str, Any], value) if isinstance(value, dict) else {}


def untimed_nets(project: dict[str, Any], nets: Iterable[str]) -> frozenset[str]:
    """The nets of `nets` with no usable tuning profile in the project: KiCad 10 applies no rule in ps to
    them and does not say so (D-162, D-179). A net takes the profile of one of its classes, and
    that of Default when none of them names one (measured with kicad-cli 10.0.9)."""
    settings = _table(project.get("net_settings"))
    timed = {
        str(p.get("profile_name"))
        for p in _rows(_table(project.get("tuning_profiles")).get(_PROFILES))
        if p.get("enable_time_domain_tuning")
    }
    named = {str(c.get("name")): str(c.get("tuning_profile") or "") for c in _rows(settings.get("classes"))}
    assigned = _table(settings.get("netclass_assignments"))
    patterns = [(str(p.get("pattern")), str(p.get("netclass"))) for p in _rows(settings.get("netclass_patterns"))]

    def is_timed(net: str) -> bool:
        own = assigned.get(net)
        names = {own} if isinstance(own, str) else {str(n) for n in cast(list[object], own or [])}
        names |= {c for p, c in patterns if _matches(p, net)}
        profiles = {p for c in names if (p := named.get(c))} or {named.get("Default")}
        return bool(profiles & timed)

    return frozenset(n for n in nets if not is_timed(n))


def _kicad_profile(prof: dict[str, Any]) -> dict[str, Any]:
    """A patch profile in the KiCad 10 project format: nm, and as/mm for speeds."""
    refs = cast(dict[str, list[str | None]], prof["references"])
    gap = float(prof.get("pair_gap_mm", 0.0))
    entries: list[dict[str, Any]] = []
    for layer, speed in cast(dict[str, float], prof["ps_per_mm"]).items():
        above, below = (*refs[layer], None)[:2]
        entries.append(
            {
                "signal_layer": layer,
                "top_reference_layer": above or "UNDEFINED",
                "bottom_reference_layer": below or "UNDEFINED",
                "width": round(float(prof["track_width_mm"]) * 1e6),
                "diff_pair_gap": round(gap * 1e6),
                "delay": round(speed * 1e6),
            }
        )
    return {
        "profile_name": PROFILE_PREFIX + str(prof["name"]),
        "type": 1 if "pair_gap_mm" in prof else 0,
        "target_impedance": float(prof["target_ohm"] or 0.0),
        "enable_time_domain_tuning": True,
        "via_prop_delay": round(float(prof["via_ps_per_mm"]) * 1e6),
        "layer_entries": entries,
    }


def _blocked(prof: dict[str, Any], entry: dict[str, Any], taken: set[str], old_project: bool) -> str | None:
    """Why this profile is not written, or None."""
    current = str(entry.get("tuning_profile") or "")
    if old_project:
        return "the project was last saved before KiCad 10, which drops it: save it once in KiCad 10 and run this again"
    if current and not current.startswith(PROFILE_PREFIX):
        return f"the class keeps its own profile {current}"
    if prof["via_ps_per_mm"] is None or None in cast(dict[str, float | None], prof["ps_per_mm"]).values():
        return "the stackup gives no speed for every layer, and KiCad counts a missing one as 0 ps"
    if prof["netclass"] in taken:
        return (
            f"a class has one profile, {prof['netclass']} takes the one for single traces; give pairs their own class"
        )
    return None


def _prioritize(
    classes: list[Any], created: list[str], patterns: list[dict[str, str]], by_name: dict[str, dict[str, Any]]
) -> list[str]:
    """Priorities of the new classes. Where several patterns match a net, KiCad takes the class with the
    lowest priority number and, when they are equal, the first by name (measured, D-165). New classes go in
    front, in the order of their most specific pattern; the project's own classes keep their order. One of
    them without a priority counts before 0, and before net_settings version 4 the order of the list counts
    (D-169), so the new ones also go in front in `classes`."""
    first = {p["netclass"]: i for i, p in reversed(list(enumerate(patterns)))}
    ranked = sorted(created, key=lambda name: (first.get(name, len(patterns)), name))
    own = [entry for name, entry in by_name.items() if name != "Default" and name not in created]
    unset = [entry for entry in own if not isinstance(entry.get("priority"), int)]
    for entry in own if ranked else []:
        entry["priority"] = len(ranked) + (0 if entry in unset else entry["priority"] + bool(unset))
    new = [by_name[name] for name in ranked]
    rest = [c for c in classes if not any(c is n for n in new)]
    at = 1 if rest and isinstance(rest[0], dict) and cast(dict[str, Any], rest[0]).get("name") == "Default" else 0
    classes[:] = [*rest[:at], *new, *rest[at:]]
    for i, name in enumerate(ranked):
        by_name[name]["priority"] = i
    order = " > ".join(ranked)
    return [f"+ class priority {order}" + (f" > {len(own)} existing classes" if own else "")] if ranked else []


def _apply_profiles(
    out: dict[str, Any], profiles: list[dict[str, Any]], by_name: dict[str, dict[str, Any]], diff: list[str]
) -> None:
    """Upsert the profiles by name, name them in their classes and extend the summary."""
    version = cast(dict[str, Any], _settings(out).get("meta") or {}).get("version", KICAD10_NET_SETTINGS)
    taken: set[str] = set()
    for prof in profiles:
        layers = cast(dict[str, float | None], prof["ps_per_mm"])
        text = ", ".join(f"{k} {v:.3f}" if v is not None else f"{k} -" for k, v in layers.items())
        size = f"width {prof['track_width_mm']:g}" + (f" gap {prof['pair_gap_mm']:g}" if "pair_gap_mm" in prof else "")
        name = str(prof["name"])
        entry = by_name[str(prof["netclass"])]
        reason = _blocked(prof, entry, taken, int(version) < KICAD10_NET_SETTINGS)
        if reason is not None:
            diff.append(f"  tuning profile {name} not written ({reason}): {size} mm, ps/mm {text}")
        else:
            taken.add(str(prof["netclass"]))
            new = _kicad_profile(prof)
            section = cast(dict[str, Any], out.setdefault("tuning_profiles", {"meta": {"version": 0}}))
            rows = cast(list[dict[str, Any]], section.setdefault(_PROFILES, []))
            old = next((r for r in rows if r.get("profile_name") == new["profile_name"]), None)
            if old is None:
                rows.append({**new, "via_overrides": []})
            changed = old is None or any(old.get(k) != v for k, v in new.items())
            if old is not None:
                old.update(new)
            if changed or entry.get("tuning_profile") != new["profile_name"]:
                mark = "+" if old is None else "~"
                diff.append(f"{mark} tuning profile {new['profile_name']}: {size} mm, ps/mm {text}")
            else:
                continue
            entry["tuning_profile"] = new["profile_name"]
        for source in cast(list[str], prof["sources"]):
            if source.startswith("outer-layer") and f"  {source}" not in diff:
                diff.append(f"  {source}")


def patch_project(project: dict[str, Any], patch: dict[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """Return the patched project (input untouched) and a diff summary."""
    if patch.get("format") != PATCH_FORMAT:
        raise ValueError(f"not a {PATCH_FORMAT} patch")
    out = copy.deepcopy(project)
    settings = _settings(out)
    classes = cast(list[Any], settings.setdefault("classes", []))
    by_name = {str(c.get("name")): c for c in cast(list[dict[str, Any]], [c for c in classes if isinstance(c, dict)])}
    template = by_name.get("Default", {})
    diff: list[str] = []
    created_names: list[str] = []
    for new in cast(list[dict[str, Any]], patch["net_settings"]["classes"]):
        name = str(new["name"])
        old = by_name.get(name)
        if old is None:
            created = {**copy.deepcopy(template), **new}
            if "tuning_profile" in created:  # the Default class's profile is not meant for this class
                created["tuning_profile"] = ""
            classes.append(created)
            by_name[name] = created
            created_names.append(name)
            diff.append(f"+ class {name}: " + ", ".join(f"{k} {v:g}" for k, v in new.items() if k != "name"))
            continue
        for key, value in new.items():
            if key != "name" and old.get(key) != value:
                diff.append(f"~ class {name}: {key} {old.get(key)} -> {value:g}")
                old[key] = value
    ours = cast(list[dict[str, str]], patch["net_settings"]["netclass_patterns"])
    existing = cast(list[dict[str, Any]], settings.get("netclass_patterns") or [])
    kept = [p for p in existing if p not in ours]
    for p in ours:
        if p not in existing:
            diff.append(f"+ pattern {p['pattern']} -> {p['netclass']}")
    settings["netclass_patterns"] = [*ours, *kept]
    diff += _prioritize(classes, created_names, ours, by_name)
    _apply_profiles(out, cast(list[dict[str, Any]], patch.get("tuning_profiles") or []), by_name, diff)
    return out, diff


def apply_patch(project_path: Path, patch: dict[str, Any]) -> list[str]:
    """Patch a .kicad_pro in place, keeping project_path + '.bak'."""
    project = cast(dict[str, Any], json.loads(project_path.read_text(encoding="utf-8")))
    patched, diff = patch_project(project, patch)
    shutil.copyfile(project_path, project_path.with_name(project_path.name + ".bak"))
    project_path.write_text(json.dumps(patched, indent=2) + "\n", encoding="utf-8")
    return diff
