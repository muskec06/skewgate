# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Reader for FPGA device pinout tables in CSV form (phase-24/02b, D-126).

Expected layout (the Lattice ECP5 pinout CSV from a device's product page): optional comment or
title lines, then a header row with a `Bank` column, a function column (`Pin/Ball Function` or
`Function`) and one column per package (e.g. `CABGA381`) holding that package's ball name; one
row per pad. Columns are found by name, not by position. The file is user data (D-096): it is
read from the path the constraints give and never shipped.
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field
from pathlib import Path


class PinoutError(ValueError):
    """The pinout file has no header row with the expected columns."""


_FUNCTION = ("pin/ball function", "ball function", "pin function", "function")
_NOT_PACKAGE = {"pad", "bank", "dual function", "differential", "high speed", "dqs", "lvds", "io_type"}
_BALL = re.compile(r"^[A-Z]{1,2}\d{1,2}$")


@dataclass
class Pinout:
    packages: list[str]  # package column names, in file order
    rows: list[dict[str, str]] = field(default_factory=list[dict[str, str]])  # header -> cell
    bank_col: str = "Bank"
    function_col: str = ""

    def banks(self, package: str) -> dict[str, str]:
        """Ball name -> bank for one package column; rows without a ball or bank are left out."""
        out: dict[str, str] = {}
        for row in self.rows:
            ball, bank = row.get(package, "").strip(), row.get(self.bank_col, "").strip()
            if ball and bank and bank not in ("-", "NA"):
                out.setdefault(ball, bank)
        return out

    def functions(self, package: str) -> dict[str, str]:
        """Ball name -> function, its second one behind a slash as footprints write it (PL44A/PCLKT7_1)."""
        second = next((k for k in (self.rows[0] if self.rows else ()) if k.lower() == "dual function"), "")
        out: dict[str, str] = {}
        for row in self.rows:
            parts = [v for k in (self.function_col, second) if (v := row.get(k, "").strip()) not in ("", "-")]
            if (ball := row.get(package, "").strip()) and parts:
                out.setdefault(ball, "/".join(parts))
        return out

    def best_package(self, balls: set[str]) -> tuple[str, float]:
        """The package column whose balls cover most of `balls`, and that share (0..1)."""
        scored = [(len(balls & set(self.banks(p))) / max(1, len(balls)), p) for p in self.packages]
        share, package = max(scored, key=lambda sp: (sp[0], -self.packages.index(sp[1])))
        return package, share


def parse_pinout(text: str) -> Pinout:
    lines = list(csv.reader(io.StringIO(text)))
    for k, row in enumerate(lines):
        cells = [c.strip() for c in row]
        lower = [c.lower() for c in cells]
        if "bank" not in lower:
            continue
        func = next((cells[lower.index(f)] for f in _FUNCTION if f in lower), "")
        if not func:
            continue
        packages: list[str] = []
        body = [dict(zip(cells, (c.strip() for c in r), strict=False)) for r in lines[k + 1 :] if any(r)]
        for name, low in zip(cells, lower, strict=True):
            if not name or low in _NOT_PACKAGE or name == func:
                continue
            values = [r.get(name, "") for r in body]
            if sum(1 for v in values if _BALL.match(v)) >= max(1, len([v for v in values if v]) // 2):
                packages.append(name)
        if not packages:
            raise PinoutError("pinout header has no package column with ball names")
        return Pinout(packages, body, cells[lower.index("bank")], func)
    raise PinoutError("no header row with Bank and Pin/Ball Function columns")


def load_pinout(path: Path) -> Pinout:
    return parse_pinout(path.read_text(encoding="utf-8-sig"))
