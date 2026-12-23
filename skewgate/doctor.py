# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""`skewgate doctor`: which tiers can run on this machine, and what is left out when not (D-118).

One item per line: name, ok or missing, a short detail and the effect on the run. External tools
are only looked up and asked for their version (subprocess); nothing is installed. Output names
tools and relative paths only, never the user's home directory.
"""

from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from skewgate import __version__
from skewgate.board.kicad_drc import find_kicad_cli
from skewgate.constraints import ConstraintsError, load_constraints
from skewgate.sim.openems import find_openems

MIN_PYTHON = (3, 12)
VERSION_TIMEOUT_S = 10.0


@dataclass(frozen=True)
class Item:
    name: str
    ok: bool
    detail: str
    effect: str = ""  # what a missing item leaves out
    bad: str = "missing"  # state word when not ok

    def line(self) -> str:
        state = "ok" if self.ok else self.bad
        tail = f" -> {self.effect}" if self.effect and not self.ok else ""
        return f"{self.name}: {state} ({self.detail}){tail}"


def kicad_version(exe: str) -> str:
    try:
        out = subprocess.run([exe, "version"], capture_output=True, text=True, timeout=VERSION_TIMEOUT_S)
    except (OSError, subprocess.TimeoutExpired):
        return "version unknown"
    text = out.stdout.strip().splitlines()
    return f"version {text[0]}" if out.returncode == 0 and text else "version unknown"


def _cache(out: Path) -> Item:
    folder = out / "cache" / "t3"
    files = sorted(folder.glob("*.json")) if folder.is_dir() else []
    size = sum(f.stat().st_size for f in files)
    return Item("t3 cache", True, f"{folder.as_posix()}: {len(files)} section(s), {size / 1e6:.1f} MB")


def _wants_openems(constraints: Path | None) -> bool:
    try:
        return constraints is not None and load_constraints(constraints).spec.t3.openems
    except ConstraintsError:  # reported by its own item
        return False


def diagnose(constraints: Path | None = None, out: Path = Path("out")) -> list[Item]:
    py = sys.version_info
    items = [
        Item(
            "python",
            (py.major, py.minor) >= MIN_PYTHON,
            f"{py.major}.{py.minor}.{py.micro}",
            f"skewgate needs {MIN_PYTHON[0]}.{MIN_PYTHON[1]} or later",
        ),
        Item("skewgate", True, f"version {__version__}"),
    ]
    exe = find_kicad_cli()
    ems = find_openems()
    items.append(
        Item(
            "kicad-cli",
            exe is not None,
            kicad_version(exe) if exe else "not on PATH",
            "T2 and T3 run without kicad.drc (KiCad's own DRC); the report lists it as not checked",
        )
    )
    items.append(
        Item(
            "openEMS",
            ems is not None or not _wants_openems(constraints),
            "found" if ems is not None else "not on PATH, not needed (only `t3: {openems: true}` uses it)",
            "constraints ask for it (`t3.openems`); t3.field_solve uses the own 2D solve instead",
        )
    )
    items.append(_cache(out))
    if constraints is not None:
        try:
            spec = load_constraints(constraints).spec
            detail = f"{constraints.name}: valid, {len(spec.groups)} group(s), includes {list(spec.includes)}"
            items.append(Item("constraints", True, detail))
        except ConstraintsError as exc:
            first = (exc.errors[0] if exc.errors else str(exc)).replace(str(constraints), constraints.name)
            detail = f"{constraints.name}: {first.removeprefix(constraints.name + ':').strip()}"
            items.append(Item("constraints", False, detail, "no check runs with this file", "invalid"))
    return items
