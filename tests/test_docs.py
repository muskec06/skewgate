# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Docs stay true: every `skewgate` command in the docs exists, every YAML example validates."""

import re
import shlex
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from skewgate.cli import app
from skewgate.constraints import constraints_from_data

ROOT = Path(__file__).resolve().parent.parent
DOCS = [
    ROOT / "README.md",
    ROOT / "docs" / "constraints.md",
    ROOT / "docs" / "rules.md",
    ROOT / "docs" / "workflows.md",
]
FENCE = re.compile(r"```(\w+)\n(.*?)```", re.S)


def _blocks(lang: str) -> list[tuple[str, str]]:
    return [(p.name, body) for p in DOCS for kind, body in FENCE.findall(p.read_text()) if kind == lang]


def _commands() -> list[list[str]]:
    out: list[list[str]] = []
    for _, body in _blocks("bash"):
        for line in body.splitlines():
            if line.startswith("uv run skewgate "):
                words = shlex.split(line)[3:]
                out.append([w for w in words if not w.startswith("-")][:2])
    return out


@pytest.mark.parametrize("words", _commands(), ids=lambda w: " ".join(w))
def test_commands_exist(words: list[str]) -> None:
    path = words[:2] if words[0] == "constraints" else words[:1]
    res = CliRunner().invoke(app, [*path, "--help"])
    assert res.exit_code == 0, res.output


@pytest.mark.parametrize("body", [b for name, b in _blocks("yaml") if name == "constraints.md"])
def test_constraint_examples_validate(body: str) -> None:
    constraints_from_data(yaml.safe_load(body))


def test_rules_table_covers_every_rule() -> None:
    ids = set(
        re.findall(
            r'"((?:t[123])\.[a-z_]+|kicad\.drc)"',
            "".join(p.read_text() for p in (ROOT / "skewgate" / "checks").rglob("*.py")),
        )
    )
    documented = set(
        re.findall(r"^\| ((?:t[123])\.[a-z_]+|kicad\.drc) \|", (ROOT / "docs" / "rules.md").read_text(), re.M)
    )
    assert ids == documented
