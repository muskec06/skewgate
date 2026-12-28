# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Run `kicad-cli pcb drc` as a subprocess (D-003) and read its JSON report.

The JSON layout is KiCad's, so it is read here (D-015); checks only see
`DrcViolation` objects.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, cast

from pydantic import BaseModel, ConfigDict

from skewgate.board.model import Point

DEFAULT_TIMEOUT_S = 300.0  # the T2 budget; zynq7035-som needs about 110 s with KiCad 10 (D-164)
_NET = re.compile(r"\[([^\]]+)\]")
_LAYER = re.compile(r"\bon ([A-Za-z0-9_.]+\.(?:Cu|Cuts|SilkS|Mask|Paste|Fab|CrtYd))\b")
# "(netclass 'Default' clearance 0.2000 mm; actual 0.1000 mm)", "(board setup min width 0.1 mm; actual 0.05 mm)"
_MEASURE = re.compile(
    r"(?P<rule>[^(;]*?)\s(?P<limit>-?\d+(?:\.\d+)?)\s*(?P<unit>mm|ps|deg|°)?;\s*actual\s+(?P<actual>-?\d+(?:\.\d+)?)"
)


class DrcError(RuntimeError):
    """kicad-cli failed or wrote an unreadable report."""


class DrcItem(BaseModel):
    model_config = ConfigDict(frozen=True)

    description: str
    position: Point | None = None
    net: str | None = None
    layer: str | None = None


class DrcViolation(BaseModel):
    model_config = ConfigDict(frozen=True)

    type: str
    severity: str
    description: str
    items: tuple[DrcItem, ...] = ()
    rule: str | None = None
    limit: float | None = None
    measured: float | None = None
    unit: str | None = None


class DrcReport(BaseModel):
    model_config = ConfigDict(frozen=True)

    kicad_version: str | None = None
    violations: tuple[DrcViolation, ...] = ()
    excluded: int = 0  # violations that the project excludes, not among `violations`


def find_kicad_cli() -> str | None:
    return shutil.which("kicad-cli")


def _item(raw: dict[str, Any]) -> DrcItem:
    text = str(raw.get("description", ""))
    pos = raw.get("pos")
    point = None
    if isinstance(pos, dict):
        p = cast(dict[str, Any], pos)
        point = Point(x=float(p.get("x", 0.0)), y=float(p.get("y", 0.0)))
    net = _NET.search(text)
    layer = _LAYER.search(text)
    return DrcItem(
        description=text,
        position=point,
        net=net.group(1) if net else None,
        layer=layer.group(1) if layer else None,
    )


def _violation(raw: dict[str, Any]) -> DrcViolation:
    text = str(raw.get("description", ""))
    items = tuple(
        _item(cast(dict[str, Any], i)) for i in cast(list[Any], raw.get("items") or []) if isinstance(i, dict)
    )
    m = _MEASURE.search(text[text.find("(") + 1 :] if "(" in text else text)
    return DrcViolation(
        type=str(raw.get("type", "unknown")),
        severity=str(raw.get("severity", "error")),
        description=text,
        items=items,
        rule=m.group("rule").strip() if m else None,
        limit=float(m.group("limit")) if m else None,
        measured=float(m.group("actual")) if m else None,
        unit=(m.group("unit") or None) if m else None,
    )


def parse_drc(text: str) -> DrcReport:
    """Parse the JSON written by `kicad-cli pcb drc --format json`."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise DrcError(f"unreadable DRC report: {exc}") from exc
    if not isinstance(data, dict):
        raise DrcError("DRC report is not a JSON object")
    doc = cast(dict[str, Any], data)
    units = doc.get("coordinate_units", "mm")
    if units != "mm":
        raise DrcError(f"DRC report uses {units}, expected mm")
    found: list[DrcViolation] = []
    excluded = 0
    for key in ("violations", "unconnected_items"):
        for raw in cast(list[Any], doc.get(key) or []):
            if isinstance(raw, dict):
                item = cast(dict[str, Any], raw)
                if item.get("excluded") is True:
                    excluded += 1
                else:
                    found.append(_violation(item))
    version = doc.get("kicad_version")
    return DrcReport(kicad_version=str(version) if version else None, violations=tuple(found), excluded=excluded)


def run_drc(board_path: str | Path, exe: str = "kicad-cli", timeout: float = DEFAULT_TIMEOUT_S) -> DrcReport:
    """Run KiCad DRC on a board file and return the parsed report."""
    with tempfile.TemporaryDirectory(prefix="skewgate-drc-") as tmp:
        out = Path(tmp) / "drc.json"
        cmd = [exe, "pcb", "drc", "--format", "json", "--severity-all", "--units", "mm"]  # all: excluded ones too
        cmd += ["--output", str(out), str(board_path)]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)
        except subprocess.TimeoutExpired as exc:
            raise DrcError(f"kicad-cli drc timed out after {timeout:g} s") from exc
        if not out.is_file():
            tail = (proc.stderr or proc.stdout).strip()[-300:]
            raise DrcError(f"kicad-cli drc exited {proc.returncode} without a report: {tail}")
        return parse_drc(out.read_text(encoding="utf-8"))
