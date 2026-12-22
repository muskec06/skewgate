# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""`constraints init --compare`: how a constraints file differs from the board's skeleton (D-117).

Both sides are compared after the packs are resolved, on what the board decides: group names,
the board nets their globs match, pairs, reference and relative_to; layer names, roles and plane nets; endpoints. Limits
(max_skew, max_stub, ...), `verified` and `source` are not compared: the skeleton has no limits of
its own (they come from the packs or a person with a cited document).
"""

from __future__ import annotations

import fnmatch
from collections.abc import Sequence
from typing import cast

from skewgate.constraints.schema import ConstraintSet, Group, LayerRole

GROUP_FIELDS = ("pairs", "reference", "relative_to")
LAYER_FIELDS = ("role", "nets")
SHOWN = 4  # values shown per differing field


def _show(value: object) -> str:
    if isinstance(value, tuple):
        items = [str(v) for v in cast(tuple[object, ...], value)]
        more = f", +{len(items) - SHOWN} more" if len(items) > SHOWN else ""
        return "[" + ", ".join(items[:SHOWN]) + more + "]"
    return str(value)


def _matched(globs: tuple[str, ...], nets: Sequence[str]) -> set[str]:
    return {n for n in nets if any(fnmatch.fnmatchcase(n, g) for g in globs)}


def _norm(value: object) -> object:
    if isinstance(value, tuple):
        items = cast(tuple[object, ...], value)
        return tuple(sorted(str(v) for v in items))
    return value


def _entries[E: Group | LayerRole](
    kind: str, ours: Sequence[E], theirs: Sequence[E], fields: tuple[str, ...], nets: Sequence[str] = ()
) -> list[str]:
    a = {e.name: e for e in ours}
    b = {e.name: e for e in theirs}
    out = [f"{kind} {n}: only in the skeleton" for n in sorted(a.keys() - b.keys())]
    out += [f"{kind} {n}: only in the file" for n in sorted(b.keys() - a.keys())]
    for n in sorted(a.keys() & b.keys()):
        ea, eb = a[n], b[n]
        if isinstance(ea, Group) and isinstance(eb, Group):
            x, y = _matched(ea.nets, nets), _matched(eb.nets, nets)
            if x != y:
                only_a, only_b = tuple(sorted(x - y)), tuple(sorted(y - x))
                out.append(f"{kind} {n}: nets only in the skeleton {_show(only_a)}, only in the file {_show(only_b)}")
        for f in fields:
            va, vb = _norm(getattr(ea, f)), _norm(getattr(eb, f))
            if va != vb:
                out.append(f"{kind} {n}: {f} skeleton {_show(va)}, file {_show(vb)}")
    return out


def compare(ours: ConstraintSet, theirs: ConstraintSet, nets: Sequence[str]) -> list[str]:
    """Differences, one line each, in a fixed order (groups, layers, topology, endpoints); empty when equal.

    `nets` are the board's net names: group net globs are compared by the nets they match.
    """
    out = _entries("group", ours.groups, theirs.groups, GROUP_FIELDS, sorted(nets))
    out += _entries("layer", ours.layers, theirs.layers, LAYER_FIELDS)
    for key in sorted(ours.topology.keys() | theirs.topology.keys()):
        a, b = ours.topology.get(key, "component"), theirs.topology.get(key, "component")
        if a != b:
            out.append(f"topology {key}: skeleton {a}, file {b}")
    for key in sorted(ours.endpoints.keys() | theirs.endpoints.keys()):
        x, y = ours.endpoints.get(key), theirs.endpoints.get(key)
        if x != y:
            out.append(f"endpoints {key}: skeleton {_show(x) if x else '-'}, file {_show(y) if y else '-'}")
    return out
