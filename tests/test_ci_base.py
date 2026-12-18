# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-17/02: the Action compares a run with the pull request base (D-102)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from skewgate.board import kicad_drc
from skewgate.ci import main
from tests.fixtures.boards import FIXTURES

ROOT = Path(__file__).resolve().parent.parent
BUS = ROOT / "tests" / "fixtures" / "constraints" / "bus.yaml"


def _git(repo: Path, *args: str) -> str:
    cmd = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args]
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Two commits: the base has the matched bus, the head the skewed one (DQ7 too long)."""
    monkeypatch.setattr(kicad_drc, "find_kicad_cli", lambda: None)
    r = tmp_path / "repo"
    (r / "hw").mkdir(parents=True)
    _git(r, "init", "-q")
    (r / "hw" / "c.yaml").write_text(BUS.read_text())
    FIXTURES["bus_matched"]().write(r / "hw" / "b.kicad_pcb")
    _git(r, "add", ".")
    _git(r, "commit", "-q", "-m", "base")
    FIXTURES["bus_skewed"]().write(r / "hw" / "b.kicad_pcb")
    _git(r, "commit", "-q", "-am", "head")
    return r


def _run(repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, ref: str) -> tuple[int, str, Path]:
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    out = tmp_path / "out"
    args = ["--board", str(repo / "hw" / "b.kicad_pcb"), "--constraints", str(repo / "hw" / "c.yaml")]
    code = main([*args, "--out", str(out), "--fail-on", "never", "--base-ref", ref])
    return code, summary.read_text(), out


def test_diff_against_base_in_summary(repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    code, text, out = _run(repo, tmp_path, monkeypatch, "HEAD~1")
    assert code == 0
    assert "diff against the earlier run:" in text and "1 new, 0 gone, 0 changed" in text
    assert "  new: t1.skew DQ7" in text and "base run: HEAD~1" in text
    assert json.loads((out / "base" / "findings.json").read_text())["findings"] == []
    assert '<span class="new">new</span>' in (out / "report.html").read_text()
    assert _git(repo, "worktree", "list").count("\n") == 0  # temporary worktree removed


def test_same_commit_gives_no_change(repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _, text, _ = _run(repo, tmp_path, monkeypatch, "HEAD")
    assert "0 new, 0 gone, 0 changed, 1 same" in text


def test_missing_base_is_a_note(repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GIT_TERMINAL_PROMPT", "0")
    code, text, _ = _run(repo, tmp_path, monkeypatch, "0" * 40)
    assert code == 0 and "base run skipped: commit" in text and "diff against" not in text


def test_board_missing_at_base(repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (repo / "hw" / "new.kicad_pcb").write_bytes((repo / "hw" / "b.kicad_pcb").read_bytes())
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "second board")
    summary = tmp_path / "s.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    args = ["--board", str(repo / "hw" / "new.kicad_pcb"), "--out", str(tmp_path / "o"), "--fail-on", "never"]
    assert main([*args, "--base-ref", "HEAD~1"]) == 0
    assert "does not exist at HEAD~1" in summary.read_text()
