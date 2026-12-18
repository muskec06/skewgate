# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Local cache of T3 section results (D-104).

Key: SHA-256 of the tool version, REVISION, the solver, f_max, the constraints' SHA-256 and the section
itself (kind, net, location, cross-section, target, summed aggressors: everything the solve reads).
Value: the section's finding, or none. One JSON file per key under the cache directory; a changed
board segment changes only the sections built from it. Off unless a caller sets a directory
(`skewgate check` uses <out>/cache/t3; `--no-cache` turns it off). Never committed (out/).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, cast

from skewgate import __version__
from skewgate.report.model import Finding

_cache_dir: Path | None = None
MISS = object()
REVISION = 2  # bump when a solver's numbers change for the same input (2: openEMS cut, phase-19/01)


def set_cache_dir(path: Path | None) -> None:
    """Directory for cached section results; None turns the cache off."""
    global _cache_dir
    _cache_dir = path


def cache_dir() -> Path | None:
    return _cache_dir


def section_key(section: object, solver: str, f_max: float, constraints_sha: str | None) -> str:
    text = "\n".join((__version__, str(REVISION), solver, repr(f_max), constraints_sha or "", repr(section)))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load(key: str) -> Finding | object | None:
    """The cached result (a Finding or None), or MISS."""
    if _cache_dir is None:
        return MISS
    path = _cache_dir / f"{key}.json"
    try:
        data: Any = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or "finding" not in data:
            return MISS
        raw: Any = cast(dict[str, Any], data)["finding"]
        return None if raw is None else Finding.model_validate(raw)
    except (OSError, ValueError):
        return MISS


def store(key: str, finding: Finding | None) -> None:
    if _cache_dir is None:
        return
    _cache_dir.mkdir(parents=True, exist_ok=True)
    data = {"finding": None if finding is None else finding.model_dump(mode="json")}
    tmp = _cache_dir / f"{key}.tmp"
    tmp.write_text(json.dumps(data, sort_keys=True), encoding="utf-8")
    tmp.replace(_cache_dir / f"{key}.json")
