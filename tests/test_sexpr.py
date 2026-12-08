# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Tests for the s-expression parser."""

import pytest

from skewgate.board.sexpr import SExprError, atoms, child, number, parse, value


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
