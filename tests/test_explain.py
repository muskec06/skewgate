# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-21/02: `skewgate explain` covers every check (D-114)."""

from __future__ import annotations

import ast
import re
from pathlib import Path

from typer.testing import CliRunner

from skewgate.checks.registry import load_builtin_checks, select
from skewgate.cli import app
from skewgate.report.coverage import GROUP_LIMITS
from skewgate.report.explain import EXPLAIN, lines
from skewgate.report.methods import METHODS

ROOT = Path(__file__).resolve().parent.parent


def test_every_check_has_an_entry() -> None:
    load_builtin_checks()
    registered = {s.rule_id for s in select(3)}
    assert registered <= set(EXPLAIN)
    for rule_id, e in EXPLAIN.items():
        assert (e.check or rule_id) in registered, rule_id
        assert e.tier == next(s.tier for s in select(3) if s.rule_id == (e.check or rule_id))
        assert e.methods and all(k in METHODS for k in e.methods)
        assert (ROOT / e.docs).is_file()


def test_rules_doc_lists_every_rule() -> None:
    table = (ROOT / "docs" / "rules.md").read_text()
    for rule_id in EXPLAIN:
        assert f"| {rule_id} |" in table, rule_id


def test_skip_reasons_match_the_code() -> None:
    """Every fixed SkipCheck text in a check appears in its entry (formatted ones by their start)."""
    files = {
        "kicad.drc": "t2/kicad_drc.py",
        "t1.parallel_spacing": "t1/spacing.py",
        "t2.layer_role": "t2/reference.py",
        "t2.via_stub": "t2/via_stub.py",
        "t2.crosstalk": "t2/crosstalk.py",
        "t2.decoupling": "t2/decoupling.py",
        "t2.return_via": "t2/return_via.py",
        "t1.delay_range": "t1/skew.py",
    }
    for rule_id, rel in files.items():
        tree = ast.parse((ROOT / "skewgate" / "checks" / rel).read_text())
        texts = [
            n.args[0].value
            for n in ast.walk(tree)
            if isinstance(n, ast.Call)
            and isinstance(n.func, ast.Name)
            and n.func.id == "SkipCheck"
            and n.args
            and isinstance(n.args[0], ast.Constant)
        ]
        assert set(texts) & set(EXPLAIN[rule_id].skipped_when), rule_id


def test_group_limits_are_read() -> None:
    for rule_id, fields in GROUP_LIMITS.items():
        assert any(f"groups[].{f}" in EXPLAIN[rule_id].reads for f in fields), rule_id


def test_cli() -> None:
    runner = CliRunner()
    res = runner.invoke(app, ["explain"])
    assert res.exit_code == 0 and len(res.output.splitlines()) == len(EXPLAIN)
    res = runner.invoke(app, ["explain", "t2.via_stub"])
    assert res.exit_code == 0 and res.output.splitlines() == lines("t2.via_stub")
    assert "via-stub-length" in res.output and "groups[].max_stub" in res.output
    assert "no group has max_stub" in res.output and "not sign-off" in res.output
    res = runner.invoke(app, ["explain", "t9.nothing"])
    assert res.exit_code == 2 and re.search(r"unknown rule id", res.output)
