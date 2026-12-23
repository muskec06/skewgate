# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Docs stay true: every `skewgate` command and option in the docs exists, every YAML example validates."""

import re
import shlex
from pathlib import Path
from typing import Any

import pytest
import yaml
from typer.main import get_command
from typer.testing import CliRunner

from skewgate.cli import app
from skewgate.constraints import constraints_from_data

ROOT = Path(__file__).resolve().parent.parent
DOCS = [
    ROOT / "README.md",
    ROOT / "docs" / "constraints.md",
    ROOT / "docs" / "rules.md",
    ROOT / "docs" / "workflows.md",
    ROOT / "docs" / "quickstart.md",
    ROOT / "docs" / "review.md",
    ROOT / "docs" / "t3.md",
]
FENCE = re.compile(r"```(\w+)\n(.*?)```", re.S)


def _blocks(lang: str) -> list[tuple[str, str]]:
    return [(p.name, body) for p in DOCS for kind, body in FENCE.findall(p.read_text()) if kind == lang]


def _commands() -> list[list[str]]:
    out: list[list[str]] = []
    for _, body in _blocks("bash"):
        for line in body.replace("\\\n", " ").splitlines():
            if line.startswith("uv run skewgate "):
                out.append(shlex.split(line)[3:])
    return out


@pytest.mark.parametrize("words", _commands(), ids=lambda w: " ".join(w)[:60])
def test_commands_and_options_exist(words: list[str]) -> None:
    n = 2 if words[0] in ("constraints", "triage") else 1
    cmd: Any = get_command(app)
    for name in words[:n]:
        assert name in cmd.commands, words
        cmd = cmd.commands[name]
    known = {o for p in cmd.params for o in p.opts + p.secondary_opts}
    assert [w for w in words[n:] if w.startswith("--") and w not in known] == []


@pytest.mark.parametrize("body", [b for name, b in _blocks("yaml") if name == "constraints.md"])
def test_constraint_examples_validate(body: str) -> None:
    constraints_from_data(yaml.safe_load(body))


def test_emit_kicad_limits_as_documented(tmp_path: Path) -> None:
    """workflows.md: without --board the output line names the packs whose limits are missing."""
    cons = ROOT / "boards" / "artix-dc-scm" / "constraints.yaml"
    res = CliRunner().invoke(app, ["constraints", "emit-kicad", str(cons), "--out", str(tmp_path / "b.kicad_dru")])
    assert res.exit_code == 0 and ": 0 rules; limits of packs ddr3, artix7 are missing (add --board)" in res.output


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
