# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""t2.return_via: a return via where a group net changes its reference plane (phase-15/01, D-089)."""

from __future__ import annotations

import pytest

from skewgate.checks.registry import CheckResult, SkipCheck
from skewgate.checks.t2.return_via import return_via
from skewgate.constraints import constraints_from_data
from tests.fixtures.builder import BoardBuilder

SRC = {"document": "test", "revision": "1", "section": "s"}
PLANE = [(-5, -5), (25, -5), (25, 15), (-5, 15)]


def _board(gnd_via: tuple[float, float] | None, b_plane: str = "GND") -> BoardBuilder:
    """4 layers: F.Cu over In1.Cu GND, B.Cu under In2.Cu (`b_plane`). S1 and S2 go F.Cu -> B.Cu
    through a signal via at (5, 0) and (5, 10)."""
    b = BoardBuilder()
    b.zone("GND", "In1.Cu", PLANE).zone(b_plane, "In2.Cu", PLANE)
    for net, y in (("S1", 0.0), ("S2", 10.0)):
        b.track(net, [(0, y), (5, y)]).via(net, (5, y)).track(net, [(5, y), (10, y)], layer="B.Cu")
    if gnd_via is not None:
        b.via("GND", gnd_via)
    return b


def _c(limit: str = "1 mm") -> dict[str, object]:
    group = {"name": "G", "nets": ["S*"], "reference": ["GND", "VDD"], "max_return_via": limit, "source": SRC}
    return {"version": 1, "groups": [group]}


def test_missing_and_present_return_via() -> None:
    res = return_via(_board(gnd_via=(5.5, 0.0)).build(), constraints_from_data(_c()))
    assert isinstance(res, CheckResult)
    assert [f.subject for f in res.findings] == ["S2"]  # S1 has a GND via 0.5 mm away
    f = res.findings[0]
    assert f.measured == pytest.approx(10.012, abs=1e-3) and f.limit == 1.0 and f.unit == "mm"
    assert (f.x, f.y, f.layer) == (5.0, 10.0, "F.Cu") and "In1.Cu to In2.Cu" in f.message
    assert res.note is not None and "2 reference changes checked" in res.note


def test_no_gnd_via_at_all() -> None:
    res = return_via(_board(gnd_via=None).build(), constraints_from_data(_c()))
    assert isinstance(res, CheckResult)
    assert [(f.subject, f.measured) for f in res.findings] == [("S1", None), ("S2", None)]
    assert all("not found" in f.message for f in res.findings)


def test_different_plane_nets_are_counted_not_checked() -> None:
    res = return_via(_board(gnd_via=None, b_plane="VDD").build(), constraints_from_data(_c()))
    assert isinstance(res, CheckResult)
    assert not res.findings
    assert res.note is not None and "2 between different plane nets" in res.note


def test_skip_and_schema() -> None:
    with pytest.raises(SkipCheck):
        return_via(_board(gnd_via=None).build(), constraints_from_data({"version": 1}))
    bad = _c()
    del bad["groups"][0]["reference"]  # type: ignore[index]
    with pytest.raises(ValueError, match="reference"):
        constraints_from_data(bad)


def _unlimited(gnd_via: tuple[float, float] | None) -> str:
    data = _c()
    del data["groups"][0]["max_return_via"]  # type: ignore[index]
    with pytest.raises(SkipCheck, match="no group has max_return_via") as got:
        return_via(_board(gnd_via=gnd_via).build(), constraints_from_data(data))
    assert got.value.note is not None
    return got.value.note


def test_without_a_limit_the_farthest_are_named() -> None:
    """phase-57/01 (D-251)."""
    note = _unlimited((5.5, 0.0))
    assert "2 reference changes without a limit, not judged" in note
    assert "S2 10.01 mm at 5.0/10.0 (F.Cu to " in note and note.index("S2 10.01") < note.index("S1 0.50 mm")
    assert "S1 none found" in _unlimited(None)
