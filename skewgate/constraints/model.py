# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Load and validate constraints.yaml into the typed schema."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, cast

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from skewgate.constraints.schema import ConstraintSet

MAX_ERRORS = 10


class ConstraintsError(ValueError):
    """The constraints file cannot be read or is invalid; `errors` lists each problem."""

    def __init__(self, message: str, errors: list[str] | None = None) -> None:
        super().__init__(message)
        self.errors = errors or [message]


class Constraints(BaseModel):
    model_config = ConfigDict(frozen=True)

    source: str | None = None
    sha256: str | None = None
    data: dict[str, Any] = Field(default_factory=dict[str, Any])
    spec: ConstraintSet = Field(default_factory=ConstraintSet)


def _line(node: yaml.Node | None, loc: tuple[int | str, ...]) -> int | None:
    """1-based line of the YAML node at a pydantic error location."""
    if node is None:
        return None
    line: int = node.start_mark.line + 1
    for part in loc:
        nxt: yaml.Node | None = None
        if isinstance(node, yaml.MappingNode):
            pairs = cast(list[tuple[yaml.Node, yaml.Node]], node.value)
            nxt = next((v for k, v in pairs if isinstance(k, yaml.ScalarNode) and k.value == part), None)
        elif isinstance(node, yaml.SequenceNode) and isinstance(part, int):
            items = cast(list[yaml.Node], node.value)
            nxt = items[part] if part < len(items) else None
        if nxt is None:
            break
        node = nxt
        line = node.start_mark.line + 1
    return line


def _validate[M: BaseModel](
    data: dict[str, Any], where: str, node: yaml.Node | None, model: type[M] = ConstraintSet
) -> M:
    try:
        return model.model_validate(data)
    except ValidationError as exc:
        errors: list[str] = []
        for err in exc.errors()[:MAX_ERRORS]:
            loc = tuple(err["loc"])
            line = _line(node, loc)
            path = ".".join(str(p) for p in loc) or "(top)"
            msg = str(err["msg"]).removeprefix("Value error, ")
            errors.append(f"{where}:{line or '?'}: {path}: {msg}")
        raise ConstraintsError(errors[0], errors) from exc


def constraints_from_data(data: dict[str, Any], source: str | None = None) -> Constraints:
    """Validate an already-parsed mapping (tests, rule packs)."""
    spec = _validate(data, source or "<data>", None)
    return Constraints(source=source, data=data, spec=spec)


def read_yaml(path: Path) -> tuple[bytes, dict[str, Any], yaml.Node | None]:
    """Raw bytes, mapping and node tree (for line numbers) of a YAML file."""
    try:
        raw = path.read_bytes()
        text = raw.decode("utf-8")
        node = yaml.compose(text, Loader=yaml.SafeLoader)
        data: object = yaml.safe_load(text) or {}
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as exc:
        raise ConstraintsError(f"{path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ConstraintsError(f"{path}: top level must be a mapping")
    return raw, cast(dict[str, Any], data), node


def validate_file[M: BaseModel](path: Path, model: type[M]) -> M:
    _, data, node = read_yaml(path)
    return _validate(data, str(path), node, model)


def load_constraints(path: str | Path | None) -> Constraints:
    """Load and validate a constraints YAML file; `None` gives empty constraints."""
    if path is None:
        return Constraints()
    path = Path(path)
    raw, mapping, node = read_yaml(path)
    spec = _validate(mapping, str(path), node)
    return Constraints(source=str(path), sha256=hashlib.sha256(raw).hexdigest(), data=mapping, spec=spec)
