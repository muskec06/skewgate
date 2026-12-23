# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-22/03: `skewgate doctor` says which tiers can run here (D-118)."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from skewgate import doctor
from skewgate.cli import app

ROOT = Path(__file__).resolve().parent.parent
FAKE = "/home/someone/bin/tool"  # must never be printed


def _found(monkeypatch: pytest.MonkeyPatch, kicad: bool, openems: bool) -> None:
    monkeypatch.setattr(doctor, "find_kicad_cli", lambda: FAKE if kicad else None)
    monkeypatch.setattr(doctor, "find_openems", lambda: FAKE if openems else None)
    monkeypatch.setattr(doctor, "kicad_version", lambda exe: "version 10.0.1")


def _run(*args: str) -> tuple[int, list[str]]:
    res = CliRunner().invoke(app, ["doctor", *args])
    return res.exit_code, res.output.splitlines()


def test_all_found(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _found(monkeypatch, True, True)
    cache = tmp_path / "cache" / "t3"
    cache.mkdir(parents=True)
    (cache / "a.json").write_text("x" * 2000)
    code, lines = _run("--out", str(tmp_path), "--constraints", str(ROOT / "boards/hdi-fixture/constraints.yaml"))
    assert code == 0, lines
    assert [line.split(":")[0] for line in lines] == [
        "python",
        "skewgate",
        "kicad-cli",
        "openEMS",
        "t3 cache",
        "constraints",
        "doctor",
    ]
    assert "kicad-cli: ok (version 10.0.1)" in lines
    assert any(line.startswith("t3 cache: ok (") and "1 section(s)" in line for line in lines)
    assert lines[-1] == "doctor: every tier can run"
    assert not any(FAKE in line for line in lines)


@pytest.mark.parametrize(("kicad", "openems"), [(False, True), (True, False), (False, False)])
def test_missing(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, kicad: bool, openems: bool) -> None:
    _found(monkeypatch, kicad, openems)
    asks = tmp_path / "c.yaml"
    asks.write_text("version: 1\nt3: {openems: true}\n")
    code, lines = _run("--constraints", str(asks))
    assert code == 1
    if not kicad:
        assert any(line.startswith("kicad-cli: missing") and "without kicad.drc" in line for line in lines)
    if not openems:
        assert any(line.startswith("openEMS: missing") and "t3.field_solve" in line for line in lines)
    names = [n for n, ok in (("kicad-cli", kicad), ("openEMS", openems)) if not ok]
    assert lines[-1] == f"doctor: not ready: {', '.join(names)}"


def test_openems_is_needed_only_when_asked_for(monkeypatch: pytest.MonkeyPatch) -> None:
    _found(monkeypatch, True, False)
    code, lines = _run()
    assert code == 0 and any(line.startswith("openEMS: ok (not on PATH, not needed") for line in lines)


def test_bad_constraints(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _found(monkeypatch, True, True)
    bad = tmp_path / "c.yaml"
    bad.write_text("version: 1\ngroups: [{name: G}]\n")
    code, lines = _run("--constraints", str(bad), "--out", str(tmp_path))
    assert code == 1 and any(line.startswith("constraints: invalid (c.yaml: 2: groups.0.nets") for line in lines)
    assert not any(str(tmp_path) in line for line in lines if not line.startswith("t3 cache"))


def test_version_of_a_missing_tool() -> None:
    assert doctor.kicad_version("/nonexistent/kicad-cli") == "version unknown"
