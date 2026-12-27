# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Tests for the s-expression parser."""

import random
import re

import pytest

from skewgate.board.sexpr import Node, SExprError, atoms, child, number, parse, value


def test_parse_nested_and_strings() -> None:
    root = parse('(a (b 1 2) (c "x y" "q\\"z") (d))')
    assert root[0] == "a"
    b = child(root, "b")
    assert b is not None and atoms(b) == ["1", "2"]
    assert value(root, "c") == "x y"
    c = child(root, "c")
    assert c is not None and atoms(c)[1] == 'q"z'
    assert child(root, "d") == ["d"]
    assert number(root, "b") == 1.0
    assert value(root, "missing") is None


@pytest.mark.parametrize("text", ["(a", "a)", "(a))", "(a) (b)", "", "x"])
def test_parse_errors(text: str) -> None:
    with pytest.raises(SExprError):
        parse(text)


def test_parse_large_input_is_iterative() -> None:
    depth = 5000
    root = parse("(" * depth + "x" + ")" * depth)
    assert isinstance(root, list)
    many = parse("(r " + " ".join(f"(s {i} {i})" for i in range(100_000)) + ")")
    assert len(many) == 100_001


def test_unterminated_string() -> None:
    with pytest.raises(SExprError, match="unterminated"):
        parse('(a "b)')


def _plain(text: str) -> list[Node]:
    """One token per bracket, atom and string."""
    top: list[Node] = []
    stack = [top]
    for tok in re.findall(r'[()]|"(?:[^"\\]|\\.)*"|[^\s()"]+', text, re.DOTALL):
        if tok == "(":
            new: list[Node] = []
            stack[-1].append(new)
            stack.append(new)
        elif tok == ")":
            stack.pop()
        else:
            stack[-1].append(tok[1:-1].replace('\\"', '"').replace("\\\\", "\\") if tok[0] == '"' else tok)
    assert len(stack) == 1 and isinstance(top[0], list)
    return top[0]


def test_short_lists_are_read_like_any_other() -> None:
    """A list of atoms, with or without a string at its end, is one token (phase-69/02)."""
    rng = random.Random(69)
    words = ["a", "-1.5", "F.Cu", '"F.Cu"', '""', '"a (b) c"', '"say \\"hi\\""', '" x "', "\n\t", " "]

    def some(depth: int) -> str:
        inner = [some(depth + 1) if depth < 4 and rng.random() < 0.4 else rng.choice(words) for _ in range(6)]
        return "(" + rng.choice(["", " "]).join(inner[: rng.randrange(7)]) + ")"

    for _ in range(500):
        text = some(0)
        assert parse(text) == _plain(text), text


@pytest.mark.parametrize("text", ['(a (b "c)', '(a (b "c" d)', "(a (b c)", "(a b))", '(a "b" "c)'])
def test_an_open_end_is_an_error(text: str) -> None:
    with pytest.raises(SExprError):
        parse(text)
