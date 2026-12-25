# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""The built wheel installs into a clean venv and runs (D-051, phase-13/02). Markers: package, slow."""

import json
import shutil
import subprocess
import tomllib
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]


@pytest.mark.package
@pytest.mark.slow
def test_wheel_installs_and_runs(tmp_path: Path) -> None:
    uv = shutil.which("uv")
    if uv is None:
        pytest.skip("uv not found")
    dist = tmp_path / "dist"
    subprocess.run([uv, "build", "--wheel", "--out-dir", str(dist)], cwd=ROOT, check=True, capture_output=True)
    (wheel,) = dist.glob("skewgate-*.whl")
    names = zipfile.ZipFile(wheel).namelist()
    packs = sorted(p.stem for p in (ROOT / "rules").glob("*.yaml"))
    assert {n for n in names if n.startswith("skewgate/rules/") and n.endswith(".yaml")} == {
        f"skewgate/rules/{p}.yaml" for p in packs
    }
    assert "skewgate/sim/crosstalk_table.py" in names  # calibrated screen (D-078)
    assert not any(n.startswith(("tests/", "boards/")) for n in names)
    venv = tmp_path / "venv"
    subprocess.run([uv, "venv", "--python", "3.12", str(venv)], check=True, capture_output=True)
    py = venv / "bin" / "python"
    subprocess.run([uv, "pip", "install", "--python", str(py), str(wheel)], check=True, capture_output=True)
    exe = venv / "bin" / "skewgate"
    ver = subprocess.run([str(exe), "--version"], check=True, capture_output=True, text=True)
    assert ver.stdout.strip() == f"skewgate {VERSION}"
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
    code = (
        "import sys; from skewgate.constraints.packs import RULES_DIR, find_pack, load_pack; print(RULES_DIR); "
        "print(*(load_pack(find_pack(p)).pack.name for p in sys.argv[1:]))"
    )
    loaded = subprocess.run(
        [str(py), "-c", code, *packs],
        check=True,
        capture_output=True,
        text=True,
        cwd=tmp_path,
    )
    folder, found = loaded.stdout.splitlines()
    assert str(venv) in folder and found.split() == packs  # every pack loads from the installed package
    # the committed HDI fixture, copied outside the repo, through all three tiers (no openEMS needed)
    board = tmp_path / "hdi"
    shutil.copytree(ROOT / "boards" / "hdi-fixture", board)
    out3 = tmp_path / "out3"
    res = subprocess.run(
        [
            *(str(exe), "check", str(board / "hdi-fixture.kicad_pcb"), "--tier", "3"),
            *("--constraints", str(board / "constraints.yaml"), "--out", str(out3)),
        ],
        capture_output=True,
        text=True,
        cwd=tmp_path,
    )
    assert res.returncode in (0, 1), res.stderr
    rules = {f["rule_id"] for f in json.loads((out3 / "findings.json").read_text())["findings"]}
    assert {"t1.skew", "t2.via_stub", "t2.reference_plane"} <= rules  # the seeded faults (triage)
