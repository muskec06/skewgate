# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Minimal s-expression tokenizer and parser for KiCad files (own code, D-003).

A node is either an atom (``str``) or a list of nodes. Quoted strings are
unquoted and unescaped; numbers stay strings until a reader converts them.
The parser is iterative (no recursion limit) and tokenizes with one ``re``
pass. Most lists of a board file hold atoms alone, or atoms and one string at
the end: each of these is one token, split by ``str.split`` (phase-69/02).
"""

from __future__ import annotations

import re
from collections.abc import Iterator

type Node = str | list[Node]

_FAST = re.compile(r'\([^()"]*(?:"[^"\\]*")?\)|\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+|"', re.DOTALL)
_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", '"': '"'}
_ESCAPE = re.compile(r"\\(.)", re.DOTALL)


class SExprError(ValueError):
    """Malformed s-expression text."""


def _unescape(text: str) -> str:
    if "\\" not in text:
        return text
    return _ESCAPE.sub(lambda m: _ESCAPES.get(m.group(1), m.group(1)), text)


def parse(text: str) -> list[Node]:
    """Parse text holding exactly one top-level list and return it."""
    stack: list[list[Node]] = []
    current: list[Node] = []  # sentinel holding the top-level expressions
    for tok in _FAST.findall(text):
        first = tok[0]
        if first == "(":
            new: list[Node]
            if len(tok) == 1:
                new = []
                current.append(new)
                stack.append(current)
                current = new
            elif tok[-2] == '"':  # (layer "F.Cu")
                plain, string, _ = tok.split('"')
                new = [*plain[1:].split(), string]
                current.append(new)
            else:  # (xy 1.5 2)
                new = [*tok[1:-1].split()]
                current.append(new)
        elif first == ")":
            if not stack:
                raise SExprError("unbalanced ')'")
            current = stack.pop()
        elif first == '"':
            if len(tok) == 1:
                raise SExprError("unterminated string")
            current.append(_unescape(tok[1:-1]))
        else:
            current.append(tok)
    if stack:
        raise SExprError("unbalanced '(': file ends inside a list")
    if len(current) != 1 or not isinstance(current[0], list):
        raise SExprError("expected exactly one top-level list")
    return current[0]


def head(node: Node) -> str | None:
    """Return the first atom of a list node (its keyword), else None."""
    if isinstance(node, list) and node and isinstance(node[0], str):
        return node[0]
    return None


def children(node: list[Node], name: str) -> Iterator[list[Node]]:
    """Yield direct child lists whose keyword is ``name``."""
    for item in node:
        if isinstance(item, list) and item and item[0] == name:
            yield item


def child(node: list[Node], name: str) -> list[Node] | None:
    """Return the first direct child list named ``name``, or None."""
    for item in node:  # not by `children`: this is asked a million times per file
        if isinstance(item, list) and item and item[0] == name:
            return item
    return None


def atoms(node: list[Node]) -> list[str]:
    """Return the atom arguments of a list node (keyword excluded)."""
    return [item for item in node[1:] if isinstance(item, str)]


def value(node: list[Node], name: str) -> str | None:
    """Return the first atom of child ``name`` (``(name value ...)``), or None."""
    found = child(node, name)
    if found is None:
        return None
    args = atoms(found)
    return args[0] if args else None


def number(node: list[Node], name: str) -> float | None:
    """Return the first atom of child ``name`` as float, or None."""
    text = value(node, name)
    return None if text is None else float(text)
