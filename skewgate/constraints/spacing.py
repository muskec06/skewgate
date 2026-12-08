# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Minimal parallel-spacing constraints for phase 1 (replaced by the phase 2 schema).

constraints.yaml:
    spacing:
      - name: DQ_to_other
        nets: ["DDR_DQ*"]        # a net pair is covered when either net matches
        min_gap_mm: 0.2          # edge-to-edge; or gap_factor: 2 (x the wider trace width)
        min_run_mm: 2            # report only coupled runs at least this long
        source: "document, revision, section"   # required (D-007)
"""

from __future__ import annotations

from typing import Any, cast

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from skewgate.constraints.model import Constraints, ConstraintsError


class SpacingRule(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str
    nets: tuple[str, ...] = Field(min_length=1)
    source: str = Field(min_length=1)
    min_gap_mm: float | None = Field(default=None, gt=0)
    gap_factor: float | None = Field(default=None, gt=0)
    min_run_mm: float = Field(default=0.0, ge=0)

    @model_validator(mode="after")
    def _check(self) -> SpacingRule:
        if (self.min_gap_mm is None) == (self.gap_factor is None):
            raise ValueError("give exactly one of min_gap_mm and gap_factor")
        return self

    def required_gap(self, width_a: float, width_b: float) -> float:
        if self.min_gap_mm is not None:
            return self.min_gap_mm
        return (self.gap_factor or 0.0) * max(width_a, width_b)


def spacing_rules(constraints: Constraints) -> list[SpacingRule]:
    raw: object = constraints.data.get("spacing") or []
    if not isinstance(raw, list):
        raise ConstraintsError("'spacing' must be a list")
    rules: list[SpacingRule] = []
    for i, entry in enumerate(cast(list[Any], raw)):
        try:
            rules.append(SpacingRule.model_validate(entry))
        except ValidationError as exc:
            first = exc.errors()[0]
            where = ".".join(str(p) for p in first["loc"])
            raise ConstraintsError(f"spacing[{i}].{where}: {first['msg']}") from exc
    return rules
