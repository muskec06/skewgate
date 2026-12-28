# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Reader for per-pin FPGA package delays (min/max trace delay in ps).

Accepts the CSV that Vivado writes with `link_design -part <part>; write_csv <file>`
(a header row with a pin column and min/max trace delay columns; `#` lines are
comments) and a plain CSV `pin,min_ps,max_ps`. Columns are found by name: a pin
column ("Pin Number", "Package Pin", "Pin"), and columns whose names hold "min"
and "max" together with "delay" or "dly". The user supplies the file; vendor data
is not shipped with skewgate.
"""

from __future__ import annotations

import csv
import io
import re
from pathlib import Path

_PIN = ("pinnumber", "packagepin", "pin")


class PackageDelayError(ValueError):
    """The file has no recognisable pin / min delay / max delay columns."""


def _norm(name: str) -> str:
    return "".join(ch for ch in name.lower() if ch.isalnum())


def _columns(header: list[str]) -> tuple[int, int, int] | None:
    names = [_norm(h) for h in header]
    pin = next((i for i, n in enumerate(names) if n in _PIN), None)

    def find(word: str) -> int | None:
        return next(
            (i for i, n in enumerate(names) if n == f"{word}ps" or (word in n and ("delay" in n or "dly" in n))), None
        )

    lo, hi = find("min"), find("max")
    if pin is None or lo is None or hi is None:
        return None
    return pin, lo, hi


def parse_package_delays(text: str) -> dict[str, tuple[float, float]]:
    """Pin name -> (min ps, max ps)."""
    rows = [r for r in csv.reader(io.StringIO(text)) if r and not r[0].lstrip().startswith("#")]
    if rows and len(rows[0]) == 3 and _columns(rows[0]) is None:
        try:
            float(rows[0][1])
            rows.insert(0, ["pin", "min_delay", "max_delay"])  # plain pin,min,max without header
        except ValueError:
            pass
    for at, row in enumerate(rows):
        cols = _columns([c.strip() for c in row])
        if cols is None:
            continue
        pin, lo, hi = cols
        out: dict[str, tuple[float, float]] = {}
        for r in rows[at + 1 :]:
            if len(r) <= max(cols) or not r[pin].strip():
                continue
            try:
                out[r[pin].strip()] = (float(r[lo]), float(r[hi]))
            except ValueError:
                continue  # rows without delays (power pins)
        if not out:
            raise PackageDelayError("no pin rows with numeric min/max delays")
        return out
    raise PackageDelayError("no header with pin, min delay and max delay columns")


_BALL = re.compile(r"[A-Z]{0,2}\d{1,4}")
_FUNCTION = ("sitetype", "pinname", "pinfunction")


def parse_pin_functions(text: str) -> dict[str, str]:
    """Pin name -> function (IO_L1P_T0_34, VCCO_34) from Vivado's CSV or the package file of AMD (.csv, .txt); empty
    when the file names none (phase-60/03)."""
    rows = [[c.strip() for c in r] for r in csv.reader(io.StringIO(text)) if r and not r[0].lstrip().startswith("#")]
    # AMD's .txt sets its columns with blanks: "Pin   Pin Name   Memory Byte Group ..."
    rows = [r if len(r) > 1 else re.split(r"\s{2,}", r[0]) for r in rows]
    for at, row in enumerate(rows):
        names = [_norm(c) for c in row]
        pin = next((i for i, n in enumerate(names) if n in _PIN), None)
        function = next((i for i, n in enumerate(names) if n in _FUNCTION), None)
        if pin is not None and function is not None:
            body = [r for r in rows[at + 1 :] if len(r) > max(pin, function)]
            return {r[pin]: r[function] for r in body if _BALL.fullmatch(r[pin]) and r[function]}
    return {}


def load_package_delays(path: Path) -> dict[str, tuple[float, float]]:
    return parse_package_delays(path.read_text(encoding="utf-8"))
