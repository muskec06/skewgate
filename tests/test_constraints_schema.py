# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""constraints.yaml schema: units, source inheritance, errors with line numbers, CLI."""

from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from skewgate.cli import app
from skewgate.constraints import ConstraintsError, constraints_from_data, load_constraints

SRC = {"document": "UG586", "revision": "v1.9", "section": "ch. 1"}
FIXTURE_YAML = Path(__file__).parent / "fixtures" / "constraints" / "bus.yaml"


def _group(**fields: Any) -> dict[str, Any]:
    return {"groups": [{"name": "G", "nets": ["N*"], "source": SRC, **fields}]}


@pytest.mark.parametrize(
    ("text", "value", "unit"),
    [("10 ps", 10.0, "ps"), ("0.1 ns", 100.0, "ps"), ("1e1 ps", 10.0, "ps")],
)
def test_delay_units(text: str, value: float, unit: str) -> None:
    lim = constraints_from_data(_group(max_skew=text)).spec.groups[0].max_skew
    assert lim is not None and lim.value == pytest.approx(value) and lim.unit == unit


def test_length_units_and_explicit_source() -> None:
    other = {"document": "JESD79-3F", "revision": "F", "section": "4.1"}
    data = {
        "spacing": [
            {"name": "a", "nets": ["*"], "source": SRC, "min_gap": "5 mil", "min_run": {"value": 2, "unit": "mm"}},
            {"name": "b", "nets": ["*"], "gap_factor": {"value": 3, "unit": "x", "source": other}},
        ],
        "net_classes": [{"name": "DDR", "nets": ["DDR_*"], "source": SRC, "track_width": "100 um"}],
        "impedance": [{"name": "se", "layers": ["F.Cu"], "source": SRC, "target": "40 ohm", "tolerance": "10 %"}],
    }
    spec = constraints_from_data(data).spec
    a, b = spec.spacing
    assert a.min_gap is not None and a.min_gap.value == pytest.approx(0.127) and a.min_gap.given == "5 mil"
    assert a.min_run_mm == 2.0 and a.required_gap(0.1, 0.2) == pytest.approx(0.127)
    assert b.required_gap(0.1, 0.2) == pytest.approx(0.6) and str(b.limit.source) == "JESD79-3F F, 4.1"
    assert spec.net_classes[0].track_width is not None and spec.net_classes[0].track_width.value == pytest.approx(0.1)
    assert spec.impedance[0].target.value == 40.0 and spec.impedance[0].tolerance.unit == "pct"
    paths = [p for p, _ in spec.limits()]
    assert paths == [
        "impedance.se.target", "impedance.se.tolerance", "net_classes.DDR.track_width",
        "spacing.a.min_gap", "spacing.a.min_run", "spacing.b.gap_factor",
    ]  # fmt: skip


@pytest.mark.parametrize(
    ("data", "message"),
    [
        ({"groups": [{"name": "G", "nets": ["N"], "max_skew": "6 ps"}]}, "no source"),
        (_group(max_skew="6 ohm"), "expected a delay"),
        (_group(pairs=True, max_pair_skew="6 ohm"), "expected a delay"),
        (_group(max_skew=6), "needs a unit"),
        (_group(max_skew="6 parsecs"), "unknown unit"),
        (_group(max_skew="six ps"), "cannot read"),
        (_group(relative_to="X"), "relative_to needs max_skew"),
        (_group(max_pair_skew="1 ps"), "pairs: true"),
        (_group(min_delay="2 ps", max_delay="1 ps"), "larger than"),
        ({"groups": [{"name": "G", "nets": []}]}, "at least 1"),
        ({"groups": [{"name": "G", "nets": ["a"]}, {"name": "G", "nets": ["b"]}]}, "duplicate group"),
        ({"grups": []}, "Extra inputs"),
        ({"version": 2}, "version"),
        ({"groups": [{"name": "G", "nets": ["N"], "source": {"document": "x"}}]}, "revision"),
    ],
)
def test_invalid(data: dict[str, Any], message: str) -> None:
    with pytest.raises(ConstraintsError, match=message):
        constraints_from_data(data)


def test_error_has_file_and_line(tmp_path: Path) -> None:
    path = tmp_path / "c.yaml"
    path.write_text(
        "version: 1\n"
        "groups:\n"
        "  - name: ok\n"
        "    nets: [A]\n"
        "  - name: bad\n"
        "    nets: [B]\n"
        "    source: {document: d, revision: r, section: s}\n"
        "    max_skew: 6 ohm\n"
    )
    with pytest.raises(ConstraintsError) as info:
        load_constraints(path)
    assert info.value.errors[0].startswith(f"{path}:8: groups.1.max_skew:")


def test_fixture_file_and_cli(tmp_path: Path) -> None:
    c = load_constraints(FIXTURE_YAML)
    assert c.sha256 is not None and len(list(c.spec.limits())) == 3
    runner = CliRunner()
    ok = runner.invoke(app, ["constraints", "validate", str(FIXTURE_YAML)])
    assert ok.exit_code == 0, ok.output
    assert "groups: 1, spacing: 1" in ok.output and "limits: 3, all with a source" in ok.output
    bad = tmp_path / "bad.yaml"
    bad.write_text("groups:\n  - name: G\n    nets: [A]\n    max_skew: 1 ps\n")
    result = runner.invoke(app, ["constraints", "validate", str(bad)])
    assert result.exit_code == 2 and "no source" in result.output
