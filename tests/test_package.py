# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""The built wheel installs into a clean venv and runs (D-051). Marker: package."""

import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.package
def test_wheel_installs_and_runs(tmp_path: Path) -> None:
    uv = shutil.which("uv")
    if uv is None:
        pytest.skip("uv not found")
    dist = tmp_path / "dist"
    subprocess.run([uv, "build", "--wheel", "--out-dir", str(dist)], cwd=ROOT, check=True, capture_output=True)
    (wheel,) = dist.glob("skewgate-*.whl")
    names = zipfile.ZipFile(wheel).namelist()
    assert "skewgate/rules/ddr3.yaml" in names and "skewgate/rules/ddr4.yaml" in names
    assert not any(n.startswith(("tests/", "boards/")) for n in names)
    venv = tmp_path / "venv"
    subprocess.run([uv, "venv", "--python", "3.12", str(venv)], check=True, capture_output=True)
    py = venv / "bin" / "python"
    subprocess.run([uv, "pip", "install", "--python", str(py), str(wheel)], check=True, capture_output=True)
    exe = venv / "bin" / "skewgate"
    ver = subprocess.run([str(exe), "--version"], check=True, capture_output=True, text=True)
    assert ver.stdout.strip().endswith("0.0.1")
    out = tmp_path / "out"
    data = ROOT / "tests" / "data"
    res = subprocess.run(
        [str(exe), "check", str(data / "four_layer.kicad_pcb"), "--tier", "2", "--out", str(out)],
        capture_output=True,
        text=True,
        cwd=tmp_path,
    )
    assert res.returncode in (0, 1), res.stderr
    assert (out / "findings.json").is_file()
    packs = subprocess.run(
        [str(py), "-c", "from skewgate.constraints.packs import RULES_DIR; print(RULES_DIR)"],
        check=True,
        capture_output=True,
        text=True,
        cwd=tmp_path,
    )
    assert str(venv) in packs.stdout  # packs come from the installed package
