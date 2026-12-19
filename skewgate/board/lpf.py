# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Reader for the pin subset of Lattice LPF (logical preference) files (phase-24/02a, D-125).

Statements end with `;` and may span lines; `#` and `//` start comments. Read:
- `LOCATE COMP "<port>" SITE "<pin>";`
- `IOBUF PORT "<port>" IO_TYPE=<std> ...;` and `IOBUF GROUP "<group>" IO_TYPE=<std> ...;`
- `DEFINE PORT GROUP "<group>" "<port>" "<port>" ...;`
- `FREQUENCY PORT "<port>" <value> <unit>;` (marks a clock port)
Known statements without pin data (BLOCK, SYSCONFIG, BANK, FREQUENCY NET, ...) are ignored;
any other statement is counted as unknown, not fatal. Ports come back in the XDC port model.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from skewgate.board.xdc import XdcPort

# first words of statements that carry no pin data for t2.fpga_pins
IGNORED = frozenset(
    {"BLOCK", "SYSCONFIG", "BANK", "COMMERCIAL", "INDUSTRIAL", "USE", "MAXDELAY", "MULTICYCLE", "INPUT_SETUP",
     "CLOCK_TO_OUT", "PROHIBIT", "VOLTAGE", "TEMPERATURE", "UGROUP", "REGION", "OUTPUT", "INPUT", "PGROUP"}
)  # fmt: skip
_TOKEN = re.compile(r'"[^"]*"|[^\s"=]+=(?:"[^"]*"|[^\s"]+)|[^\s"]+')


@dataclass
class LpfResult:
    ports: dict[str, XdcPort]
    unknown: list[int] = field(default_factory=list[int])  # line numbers of statements not understood


def _strip(text: str) -> str:
    out: list[str] = []
    for line in text.splitlines():
        cut = len(line)
        for mark in ("#", "//"):
            i = _outside_quotes(line, mark)
            if i is not None:
                cut = min(cut, i)
        out.append(line[:cut])
    return "\n".join(out)


def _outside_quotes(line: str, mark: str) -> int | None:
    quoted = False
    for i, ch in enumerate(line):
        if ch == '"':
            quoted = not quoted
        elif not quoted and line.startswith(mark, i):
            return i
    return None


def _statements(text: str) -> list[tuple[int, list[str]]]:
    out: list[tuple[int, list[str]]] = []
    buf, start = "", 1
    for no, line in enumerate(_strip(text).splitlines(), 1):
        parts = line.split(";")
        for k, part in enumerate(parts):
            if not buf.strip():
                start = no
            buf += part + " "
            if k < len(parts) - 1:  # a ';' ended the statement
                words = _TOKEN.findall(buf)
                if words:
                    out.append((start, words))
                buf = ""
    if _TOKEN.findall(buf):
        out.append((start, _TOKEN.findall(buf)))
    return out


def _unq(word: str) -> str:
    return word[1:-1] if len(word) >= 2 and word[0] == word[-1] == '"' else word


def _props(words: list[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for w in words:
        if "=" in w and not w.startswith('"'):
            key, _, val = w.partition("=")
            out[key.upper()] = _unq(val)
    return out


def parse_lpf(text: str) -> LpfResult:
    """Ports by name, in order of first appearance, and the lines not understood."""
    ports: dict[str, XdcPort] = {}
    groups: dict[str, list[str]] = {}
    unknown: list[int] = []

    def port(name: str, line: int) -> XdcPort:
        p = ports.setdefault(name, XdcPort(name))
        if line not in p.lines:
            p.lines.append(line)
        return p

    for line, words in _statements(text):
        head = [w.upper() for w in words[:3]]
        if head[:2] == ["LOCATE", "COMP"] and len(words) >= 5 and words[3].upper() == "SITE":
            port(_unq(words[2]), line).pin = _unq(words[4])
        elif head[:1] == ["IOBUF"] and len(words) >= 3 and head[1] in ("PORT", "GROUP"):
            names = [_unq(words[2])] if head[1] == "PORT" else groups.get(_unq(words[2]), [])
            if head[1] == "GROUP" and _unq(words[2]) not in groups:
                unknown.append(line)  # group used before (or without) its DEFINE
            std = _props(words[3:]).get("IO_TYPE")
            for name in names:
                p = port(name, line)
                if std:
                    p.iostandard = std
        elif head == ["DEFINE", "PORT", "GROUP"] and len(words) >= 4:
            groups[_unq(words[3])] = [_unq(w) for w in words[4:]]
        elif head[:2] == ["FREQUENCY", "PORT"] and len(words) >= 3:
            port(_unq(words[2]), line).clock = True
        elif head[:1] == ["LOCATE"] or head[:2] == ["FREQUENCY", "NET"] or head[0] in IGNORED:
            continue
        else:
            unknown.append(line)
    return LpfResult(ports, unknown)


def load_lpf(path: Path) -> LpfResult:
    return parse_lpf(path.read_text(encoding="utf-8"))
