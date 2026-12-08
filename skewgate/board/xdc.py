# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Reader for the pin subset of Xilinx XDC files.

Handles `set_property PACKAGE_PIN|IOSTANDARD <value> [get_ports ...]`,
`set_property -dict {PACKAGE_PIN x IOSTANDARD y} [get_ports ...]` and
`create_clock ... [get_ports ...]`. Port lists may be braced, quoted or bus
bits such as `{dq[3]}`. Other commands are ignored. This is not a Tcl
interpreter: variables and loops are not expanded.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path


class XdcError(ValueError):
    """A line in the XDC file could not be read."""


@dataclass
class XdcPort:
    name: str
    pin: str | None = None
    iostandard: str | None = None
    clock: bool = False
    lines: list[int] = field(default_factory=list[int])


_TOKEN = re.compile(r"\{[^{}]*\}|\[[^\[\]]*(?:\[[^\[\]]*\][^\[\]]*)*\]|\"[^\"]*\"|[^\s;]+|;")


def _tokens(text: str) -> list[str]:
    return _TOKEN.findall(text)


def _unwrap(token: str) -> str:
    if len(token) >= 2 and token[0] + token[-1] in ("{}", '""'):
        return token[1:-1].strip()
    return token


def _ports(token: str, line: int) -> list[str]:
    """Port names of a `[get_ports ...]` token."""
    inner = token[1:-1].strip()
    words = _tokens(inner)
    if not words or words[0] != "get_ports":
        raise XdcError(f"line {line}: expected [get_ports ...], got {token}")
    names: list[str] = []
    for w in words[1:]:
        if w.startswith("-"):
            continue
        names += _unwrap(w).split() if w.startswith("{") else [_unwrap(w)]
    return names


def _statements(text: str) -> list[tuple[int, list[str]]]:
    out: list[tuple[int, list[str]]] = []
    buf, start = "", 0
    for no, raw in enumerate(text.splitlines(), 1):
        line = raw if buf else raw.lstrip()
        if not buf:
            start = no
            if line.startswith("#"):
                continue
        if line.rstrip().endswith("\\"):
            buf += line.rstrip()[:-1] + " "
            continue
        buf += line
        stmt: list[str] = []
        for tok in _tokens(buf):
            if tok == ";":
                if stmt:
                    out.append((start, stmt))
                stmt = []
            elif tok.startswith("#") and not stmt:
                break
            else:
                stmt.append(tok)
        if stmt:
            out.append((start, stmt))
        buf = ""
    return out


def parse_xdc(text: str) -> dict[str, XdcPort]:
    """Ports by name, in order of first appearance."""
    ports: dict[str, XdcPort] = {}

    def port(name: str, line: int) -> XdcPort:
        p = ports.setdefault(name, XdcPort(name))
        if line not in p.lines:
            p.lines.append(line)
        return p

    for line, words in _statements(text):
        target = next((w for w in words if w.startswith("[")), None)
        if words[0] == "set_property":
            if target is None:
                continue
            if words[1] == "-dict":
                pairs = _tokens(_unwrap(words[2]))
                props = dict(zip(pairs[::2], pairs[1::2], strict=False))
            else:
                props = {words[1]: words[2]} if len(words) > 3 else {}
            for name in _ports(target, line):
                p = port(name, line)
                for key, val in props.items():
                    if key.upper() == "PACKAGE_PIN":
                        p.pin = _unwrap(val)
                    elif key.upper() == "IOSTANDARD":
                        p.iostandard = _unwrap(val)
        elif words[0] == "create_clock" and target is not None:
            for name in _ports(target, line):
                port(name, line).clock = True
    return ports


def load_xdc(path: Path) -> dict[str, XdcPort]:
    return parse_xdc(path.read_text(encoding="utf-8"))
