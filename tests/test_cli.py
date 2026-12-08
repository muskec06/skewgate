# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""CLI smoke tests."""

from typer.testing import CliRunner

from skewgate import __version__
from skewgate.cli import app

runner = CliRunner()


def test_help() -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "check" in result.output


def test_version() -> None:
    result = runner.invoke(app, ["--version"])
    assert result.exit_code == 0
    assert __version__ in result.output


def test_check_not_implemented() -> None:
    result = runner.invoke(app, ["check", "board.kicad_pcb", "--tier", "2"])
    assert result.exit_code == 0
    assert "not implemented yet" in result.output
