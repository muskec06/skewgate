# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Package delay reader and its use in t1.skew. The tables here are made-up test data."""

from pathlib import Path

import pytest

from skewgate.board.package_delay import PackageDelayError, parse_package_delays
from skewgate.checks.registry import CheckResult
from skewgate.checks.t1.skew import skew
from skewgate.constraints import load_constraints
from tests.fixtures.builder import BoardBuilder

VIVADO_STYLE = """#Part: test part
#
IO Bank,Pin Number,IOB Alias,Site Type,Min Trace Dly,Max Trace Dly,Prohibit
35,A1,,IOB33,100.5,110.5,
35,A2,,IOB33,150,160,
,VCC1,,,,,
"""


def test_vivado_style_and_plain() -> None:
    assert parse_package_delays(VIVADO_STYLE) == {"A1": (100.5, 110.5), "A2": (150.0, 160.0)}
    assert parse_package_delays("A1,10,20\nA2,30,40\n") == {"A1": (10.0, 20.0), "A2": (30.0, 40.0)}
    assert parse_package_delays("pin,min_delay_ps,max_delay_ps\nB3,1,3\n") == {"B3": (1.0, 3.0)}
    assert parse_package_delays("pin,min_ps,max_ps\nB3,1,3\n") == {"B3": (1.0, 3.0)}  # as init's notes write it
    with pytest.raises(PackageDelayError):
        parse_package_delays("Pin,Name\nA1,IO\n")


def _write(tmp: Path, package: bool) -> Path:
    # DQ0 is 50 ps shorter on the board than DQ1; its FPGA pin has 50 ps more package delay.
    (tmp / "pkg.csv").write_text("A1,150,160\nA2,100,110\n")
    fpga = "    package_delays: pkg.csv\n" if package else ""
    (tmp / "c.yaml").write_text(
        "version: 1\nincludes: [artix7]\n"
        "fpga:\n  - name: F\n    refdes: U14\n    family: artix7\n"
        + fpga
        + "    source: {document: test, revision: '1', section: s}\n"
        "groups:\n  - {name: G, nets: [DQ0], relative_to: DQ1, max_skew: 5 ps,"
        " source: {document: test, revision: '1', section: s}}\n"
    )
    return tmp / "c.yaml"


def _board() -> BoardBuilder:
    b = BoardBuilder()
    b.pad("U14", "A1", "DQ0", (0, 0)).pad("U7", "1", "DQ0", (20, 0)).track("DQ0", [(0, 0), (20, 0)])
    b.pad("U14", "A2", "DQ1", (0, 2)).pad("U7", "2", "DQ1", (30, 2)).track("DQ1", [(0, 2), (30, 2)])
    return b


def test_skew_with_package_delay(tmp_path: Path) -> None:
    from skewgate.constraints.packs import resolve

    board = _board().build()
    without = skew(board, resolve(load_constraints(_write(tmp_path, False)), board)[0])
    assert isinstance(without, CheckResult)
    (f,) = without.findings
    assert "package (pad-to-die) delay not included" in f.message
    routed = f.measured  # 10 mm of microstrip, about 57 ps
    assert routed is not None and 50 < routed < 65
    res = skew(board, resolve(load_constraints(_write(tmp_path, True)), board)[0])
    assert isinstance(res, CheckResult)
    assert res.note is not None and "package delay included for U14" in res.note
    (g,) = res.findings  # DQ0 pin has 155 ps, DQ1 pin 105 ps: 50 ps less skew
    assert g.measured == pytest.approx(routed - 50.0, abs=1e-3) and "FPGA package delay included" in g.message


def test_skew_with_die_length_delay(tmp_path: Path) -> None:
    """D-045: without a package_delays file, pad die length x die_length_ps_per_mm is the package delay."""
    from skewgate.constraints.packs import resolve

    b = BoardBuilder()
    b.pad("U14", "A1", "DQ0", (0, 0), die_length=10.0).pad("U7", "1", "DQ0", (20, 0)).track("DQ0", [(0, 0), (20, 0)])
    b.pad("U14", "A2", "DQ1", (0, 2), die_length=5.0).pad("U7", "2", "DQ1", (30, 2)).track("DQ1", [(0, 2), (30, 2)])
    board = b.build()
    path = _write(tmp_path, False)
    path.write_text(
        path.read_text().replace("    family: artix7\n", "    family: artix7\n    die_length_ps_per_mm: 10\n")
    )
    res = skew(board, resolve(load_constraints(path), board)[0])
    assert isinstance(res, CheckResult) and res.note is not None and "package delay included for U14" in res.note
    (g,) = res.findings  # 100 ps vs 50 ps at the FPGA pins: 50 ps less skew than routed alone
    base = skew(board, resolve(load_constraints(_write(tmp_path, False)), board)[0])
    assert isinstance(base, CheckResult)
    assert g.measured == pytest.approx((base.findings[0].measured or 0) - 50.0, abs=1e-3)


def test_missing_package_file_is_named_in_note(tmp_path: Path) -> None:
    """D-096: a package_delays file that is absent (vendor data kept out of git) leaves the
    package delay out and the note names the file, instead of failing the check."""
    from skewgate.constraints.packs import resolve

    board = _board().build()
    path = _write(tmp_path, True)
    (tmp_path / "pkg.csv").unlink()
    res = skew(board, resolve(load_constraints(path), board)[0])
    assert isinstance(res, CheckResult)
    (f,) = res.findings
    assert "package (pad-to-die) delay not included" in f.message
    assert res.note is not None and "package delay file not found: pkg.csv" in res.note
