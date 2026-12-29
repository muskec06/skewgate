# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-76/01 (D-316): on request a run with a gap does not end with exit code 0."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from skewgate.ci import main
from skewgate.cli import app
from tests.fixtures.builder import BoardBuilder

SRC = "source: {document: d, revision: '1', section: s}"


def _files(tmp: Path, stackup: bool = True, longer: float = 0.0, nets: str = "D*") -> list[str]:
    b = BoardBuilder(copper=4)
    for i in range(3):
        end = 20 + longer * (i == 0)
        b.pad("U1", f"{i}", f"D{i}", (0, i)).pad("U2", f"{i}", f"D{i}", (end, i)).track(f"D{i}", [(0, i), (end, i)])
    text = b.text()
    if not stackup:
        start = text.index("(stackup")
        depth, end = 0, start
        for end in range(start, len(text)):
            depth += {"(": 1, ")": -1}.get(text[end], 0)
            if depth == 0:
                break
        text = text[:start] + text[end + 1 :]
    (tmp / "b.kicad_pcb").write_text(text)
    (tmp / "c.yaml").write_text(f"version: 1\ngroups: [{{name: G, nets: ['{nets}'], max_skew: 5 ps, {SRC}}}]\n")
    return [str(tmp / "b.kicad_pcb"), "--constraints", str(tmp / "c.yaml"), "--out", str(tmp / "o")]


CASES = [
    ({}, ["--fail-on-missing", "--require", "t1.skew"], 0, ""),
    ({"stackup": False}, [], 0, ""),
    ({"stackup": False}, ["--fail-on-missing"], 3, "missing input: t1.skew did not run on 1 group(s)"),
    ({"stackup": False}, ["--require", "t1.skew"], 3, "t1.skew did not run: skipped"),
    ({"nets": "X*"}, ["--fail-on-missing"], 0, ""),
    ({"nets": "X*"}, ["--require", "t1.skew"], 3, "t1.skew measured nothing for group G"),
    ({}, ["--require", "t2.impedance"], 3, "t2.impedance did not run: tier 2 was not asked for"),
    ({"longer": 9.0}, ["--require", "t2.impedance"], 1, "t2.impedance did not run"),  # an error stays 1
    ({}, ["--require", "t1.skwe"], 2, "no check is called t1.skwe"),
]


@pytest.mark.parametrize(("board", "options", "code", "said"), CASES)
def test_exit_code(board: dict[str, object], options: list[str], code: int, said: str, tmp_path: Path) -> None:
    result = CliRunner().invoke(app, ["check", *_files(tmp_path, **board), *options])  # pyright: ignore[reportArgumentType]
    assert result.exit_code == code, result.output
    assert said in result.output and ("INCOMPLETE" in result.output) == (bool(said) and code != 2)


@pytest.mark.parametrize(
    ("options", "code"),
    [
        ([], 0),
        (["--fail-on-missing", "false", "--require", ""], 0),
        (["--fail-on-missing", "true"], 3),
        (["--require", "t1.skew, t1.short", "--fail-on", "never"], 3),
        (["--require", "nothing"], 2),
    ],
)
def test_action(options: list[str], code: int, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    step = tmp_path / "step.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(step))
    assert main(["--board", *_files(tmp_path, stackup=False), *options]) == code
    assert ("INCOMPLETE: " in step.read_text()) == (code == 3)


def test_baseline_does_not_hide_a_gap(tmp_path: Path) -> None:
    (tmp_path / "t.yaml").write_text("board: b\nfindings: []\n")
    args = ["check", *_files(tmp_path, stackup=False), "--baseline", str(tmp_path / "t.yaml")]
    assert CliRunner().invoke(app, args).exit_code == 0
    assert CliRunner().invoke(app, [*args, "--require", "t1.skew"]).exit_code == 3
