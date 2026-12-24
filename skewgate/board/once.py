# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Values worked out once per object, a board or its delays, and kept as long as it lives (D-227).

Boards are frozen, so what follows from one never changes. The values are not kept on the board itself: `model_copy`
would hand them on to a changed copy, and two equal boards would compare as different.
"""

from __future__ import annotations

import weakref
from collections.abc import Callable
from typing import Any

_KEPT: dict[int, tuple[weakref.ref[Any], dict[object, Any]]] = {}


def once[T](of: object, key: object, make: Callable[[], T]) -> T:
    """`make()`, or what it gave for this very object and key before. Callers must not change the value."""
    at = id(of)
    kept = _KEPT.get(at)
    if kept is None or kept[0]() is not of:
        kept = _KEPT[at] = (weakref.ref(of, lambda gone: _drop(at, gone)), {})
    if key not in kept[1]:
        kept[1][key] = make()
    return kept[1][key]


def _drop(at: int, gone: weakref.ref[Any]) -> None:
    if at in _KEPT and _KEPT[at][0] is gone:  # the id may belong to a new object by now
        del _KEPT[at]
