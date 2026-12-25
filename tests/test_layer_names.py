# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Reports in the layer names of the board file; constraints in either (phase-60/02, D-263)."""

from pathlib import Path
from typing import Any

import pytest

from skewgate.board import load_board
from skewgate.constraints import ConstraintsError, constraints_from_data
from skewgate.constraints.packs import resolve
from skewgate.report import summary
from skewgate.report.diff import diff_reports, lines, markdown
from skewgate.report.html import render_html
from skewgate.report.model import Finding, Report, Severity
from skewgate.report.write import to_json

DATA = Path(__file__).parent / "data"
SOURCE = {"document": "test", "revision": "1", "section": "1"}
NAMES = {"F.Cu": "TOP", "In1.Cu": "GND<1>", "In10.Cu": "L11"}


def _report(names: dict[str, str], layer: str = "In1.Cu", measured: float = 2.0) -> Report:
    f = Finding(
        rule_id="t2.via_stub",
        tier=2,
        severity=Severity.ERROR,
        subject="DQ0",
        x=1,
        y=2,
        layer=layer,
        measured=measured,
        limit=1,
        unit="mm",
        source="test",
        message=f"leaves {layer} and reaches In10.Cu.",
    )
    note = "layers here and in the file: In1.Cu = GND<1>"
    return Report(
        board="b", tool_version="0", tiers=(1, 2), findings=(f,), layer_names=names, notes=(note,), extent=(0, 0, 9, 9)
    )


def test_reports_for_people_use_the_names_of_the_file() -> None:
    report = _report(NAMES)
    text = summary(report)
    assert "(1, 2, GND<1>)" in text
    assert "layers here and in the file: In1.Cu = GND<1>" in text  # the note that explains the names stays
    page = render_html(report)
    assert "GND&lt;1&gt;" in page and "GND<1>" not in page and "leaves GND&lt;1&gt; and reaches L11." in page
    assert '"layer": "In1.Cu"' in to_json(report)
    assert Report.model_validate_json(to_json(report)) == report


def test_a_board_without_other_names_keeps_its_report() -> None:
    report = _report({})
    assert "layer_names" not in to_json(report)
    assert "In1.Cu" in summary(report) and "leaves In1.Cu and reaches In10.Cu." in render_html(report)


def test_a_board_and_its_export_compare() -> None:
    """Matched by the names of KiCad, written in those of each file."""
    assert diff_reports(_report({}), _report(NAMES)).counts()["same"] == 1
    changed = diff_reports(_report({}), _report(NAMES, measured=3))
    assert "changed: t2.via_stub DQ0 [GND<1>]" in lines(changed)[1] and "| DQ0 | GND<1> |" in markdown(changed)
    moved = "\n".join(lines(diff_reports(_report(NAMES), _report({}, layer="F.Cu"))))
    assert "gone: t2.via_stub DQ0 [GND<1>]" in moved and "new: t2.via_stub DQ0 [F.Cu]" in moved


def _spec(**data: Any) -> Any:
    return resolve(constraints_from_data({"version": 1, **data}), load_board(DATA / "four_layer.xml"))[0].spec


def test_constraints_may_name_layers_as_the_file_does() -> None:
    def target(name: str, *layers: str) -> dict[str, Any]:
        limits = {"target": "50 ohm", "tolerance": "10 %", "source": SOURCE}
        return {"name": name, "layers": list(layers), **limits}

    spec = _spec(
        layers=[
            {"name": "GND1", "role": "plane", "source": SOURCE},
            {"name": "F.Cu", "role": "signal", "source": SOURCE},
        ],
        impedance=[target("a", "TOP", "SIG*"), target("b", "In*.Cu", "NONE"), target("c", "TOP", "F.Cu")],
    )
    assert [r.name for r in spec.layers] == ["In1.Cu", "F.Cu"]
    assert [t.layers for t in spec.impedance] == [("F.Cu", "In2.Cu"), ("In*.Cu", "NONE"), ("F.Cu",)]


def test_one_layer_under_both_names_is_an_error() -> None:
    roles = [{"name": n, "role": "plane", "source": SOURCE} for n in ("GND1", "In1.Cu")]
    with pytest.raises(ConstraintsError, match=r"In1\.Cu \(GND1\) has two entries"):
        _spec(layers=roles)
