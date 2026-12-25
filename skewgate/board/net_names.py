# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Names as KiCad shows them (D-269).

KiCad stores some characters of a name as a word in braces: Net-(U3-EN{slash}PWRON) is EN/PWRON on the screen. The board
model keeps the stored form, as KiCad's design rules need it and as "/" separates sheets there. The words were read off
the messages of kicad-cli 10 for a board with one net per word. ~{RST} is no such word: it draws a bar over RST."""

from __future__ import annotations

import re

_WORDS = {
    "slash": "/",
    "dblquote": '"',
    "quote": "'",
    "lt": "<",
    "gt": ">",
    "backslash": "\\",
    "bar": "|",
    "comma": ",",
    "colon": ":",
    "space": " ",
    "dollar": "$",
    "brace": "{",
    "tab": " ",
    "return": " ",
}
_WORD = re.compile(rf"(?<!~)\{{({'|'.join(_WORDS)})\}}")


def shown(text: str) -> str:
    return _WORD.sub(lambda m: _WORDS[m[1]], text) if "{" in text else text
