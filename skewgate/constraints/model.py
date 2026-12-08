# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Constraints container. Phase 0 keeps only the raw data; phase 2 adds the schema."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, cast

import yaml
from pydantic import BaseModel, ConfigDict, Field


class ConstraintsError(ValueError):
    """The constraints file cannot be read."""


class Constraints(BaseModel):
    model_config = ConfigDict(frozen=True)

    source: str | None = None
    sha256: str | None = None
    data: dict[str, Any] = Field(default_factory=dict[str, Any])


def load_constraints(path: str | Path | None) -> Constraints:
    """Load a constraints YAML file; None gives empty constraints."""
    if path is None:
        return Constraints()
    path = Path(path)
    try:
        raw = path.read_bytes()
        data: object = yaml.safe_load(raw) or {}
    except (OSError, yaml.YAMLError) as exc:
        raise ConstraintsError(f"{path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ConstraintsError(f"{path}: top level must be a mapping")
    return Constraints(source=str(path), sha256=hashlib.sha256(raw).hexdigest(), data=cast(dict[str, Any], data))
