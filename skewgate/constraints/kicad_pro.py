# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Net classes and tuning profiles from constraints, as a reviewable patch to a .kicad_pro.

The patch is JSON. `apply_patch` upserts net classes by name (keeping keys
skewgate does not set), puts skewgate's netclass patterns first and keeps a
.bak of the project. Tuning profiles (delay per layer from the stackup, outer
layers solved as in the tier-1 checks, D-156) are in the patch and the summary but are not
written into the project: the KiCad 10 project key for them is not verified yet (D-028).
"""

from __future__ import annotations

import copy
import json
import shutil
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
_FIELDS = ("clearance", "track_width", "via_diameter", "via_drill", "diff_pair_width", "diff_pair_gap")


def _round(v: float) -> float:
    return round(v, 6)


def _profiles(nc: NetClassSpec, delays: SolvedDelays) -> list[dict[str, Any]]:
    """Tuning profiles of a class: one for single traces and, when the class sets pair width and gap,
    one for the pair (odd mode at that gap). A class with pair values only gets no single profile."""
    lines: list[tuple[str, float, float | None]] = []
    pair = nc.diff_pair_width is not None and nc.diff_pair_gap is not None
    if nc.track_width is not None or not pair:
        lines.append((nc.name, nc.track_width.value if nc.track_width else DEFAULT_WIDTH_MM, None))
    if nc.diff_pair_width is not None and nc.diff_pair_gap is not None:
        lines.append((f"{nc.name} (pair)", nc.diff_pair_width.value, nc.diff_pair_gap.value))
    out: list[dict[str, Any]] = []
    for name, width, gap in lines:
        layers = {la: delays.line_ps_per_mm(la, width, gap) for la in delays.board.copper_layers}
        entry: dict[str, Any] = {
            "name": name,
            "track_width_mm": _round(width),
            "ps_per_mm": {la: None if v is None else _round(v) for la, v in layers.items()},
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
            profiles += _profiles(nc, delays)
    # most specific first: KiCad and the board reader take the first matching pattern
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
    for new in cast(list[dict[str, Any]], patch["net_settings"]["classes"]):
        name = str(new["name"])
        old = by_name.get(name)
        if old is None:
            created = {**copy.deepcopy(template), **new}
            classes.append(created)
            by_name[name] = created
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
    for prof in cast(list[dict[str, Any]], patch.get("tuning_profiles") or []):
        layers = cast(dict[str, float | None], prof["ps_per_mm"])
        text = ", ".join(f"{k} {v:.3f}" if v is not None else f"{k} -" for k, v in layers.items())
        size = f"width {prof['track_width_mm']:g}" + (f" gap {prof['pair_gap_mm']:g}" if "pair_gap_mm" in prof else "")
        diff.append(f"  tuning profile {prof['name']} (not applied, enter in KiCad): {size} mm, ps/mm {text}")
        for source in cast(list[str], prof["sources"]):
            if source.startswith("outer-layer") and f"  {source}" not in diff:
                diff.append(f"  {source}")
    return out, diff


def apply_patch(project_path: Path, patch: dict[str, Any]) -> list[str]:
    """Patch a .kicad_pro in place, keeping project_path + '.bak'."""
    project = cast(dict[str, Any], json.loads(project_path.read_text(encoding="utf-8")))
    patched, diff = patch_project(project, patch)
    shutil.copyfile(project_path, project_path.with_name(project_path.name + ".bak"))
    project_path.write_text(json.dumps(patched, indent=2) + "\n", encoding="utf-8")
    return diff
