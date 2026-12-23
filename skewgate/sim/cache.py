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
import os
import time
from pathlib import Path
from typing import Any, cast

from skewgate import __version__
from skewgate.report.model import Finding

_cache_dir: Path | None = None
MISS = object()
MAX_AGE_DAYS = 30.0  # a file not read or written for this long is deleted at the next T3 run
REVISION = 3  # bump when a solver's numbers change for the same input (3: direct 2D solve, phase-37/01)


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
        result = None if raw is None else Finding.model_validate(raw)
        os.utime(path)  # a hit counts as use: kept by prune()
        return result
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


def prune(max_age_days: float = MAX_AGE_DAYS, now: float | None = None) -> int:
    """Delete cache files not used for `max_age_days`; returns how many were deleted."""
    if _cache_dir is None or not _cache_dir.is_dir():
        return 0
    limit = (time.time() if now is None else now) - max_age_days * 86400.0
    removed = 0
    for path in sorted(_cache_dir.iterdir()):
        try:
            if path.suffix in (".json", ".tmp") and path.stat().st_mtime < limit:
                path.unlink()
                removed += 1
        except OSError:
            continue
    return removed
