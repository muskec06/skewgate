# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Minimal delay-group constraints for phase 1 (replaced by the phase 2 schema).

constraints.yaml:
    groups:
      - name: DQ_lane0
        nets: ["DDR_DQ[0-7]", "DDR_DM0"]   # globs
        max_skew_ps: 10                      # window width; optional
        relative_to: DDR_DQS0               # optional net, or pair base name (_P/_N)
        min_ps: 100                          # optional absolute range
        max_ps: 400
        pairs: false                         # true: nets ending _P/_N form pairs
        max_pair_skew_ps: 2                  # optional, with pairs
        source: "document, revision, section"   # required (D-007)
"""

from __future__ import annotations

from typing import Any, cast

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from skewgate.constraints.model import Constraints, ConstraintsError


class DelayGroup(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str
    nets: tuple[str, ...] = Field(min_length=1)
    source: str = Field(min_length=1)
    max_skew_ps: float | None = Field(default=None, ge=0)
    relative_to: str | None = None
    min_ps: float | None = None
    max_ps: float | None = None
    pairs: bool = False
    max_pair_skew_ps: float | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def _check(self) -> DelayGroup:
        if self.relative_to is not None and self.max_skew_ps is None:
            raise ValueError("relative_to needs max_skew_ps")
        if self.max_pair_skew_ps is not None and not self.pairs:
            raise ValueError("max_pair_skew_ps needs pairs: true")
        if self.min_ps is not None and self.max_ps is not None and self.min_ps > self.max_ps:
            raise ValueError("min_ps is larger than max_ps")
        return self


def delay_groups(constraints: Constraints) -> list[DelayGroup]:
    raw: object = constraints.data.get("groups") or []
    if not isinstance(raw, list):
        raise ConstraintsError("'groups' must be a list")
    groups: list[DelayGroup] = []
    for i, entry in enumerate(cast(list[Any], raw)):
        try:
            groups.append(DelayGroup.model_validate(entry))
        except ValidationError as exc:
            first = exc.errors()[0]
            where = ".".join(str(p) for p in first["loc"])
            raise ConstraintsError(f"groups[{i}].{where}: {first['msg']}") from exc
    names = [g.name for g in groups]
    if len(set(names)) != len(names):
        raise ConstraintsError("group names must be unique")
    return groups
