# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""phase-72/02 and 72/03 (D-300 to D-302): TI's limits for AM6x processors, which parts get them,
a skew with two sides, lengths as stripline."""

from __future__ import annotations

from pathlib import Path

import pytest

from skewgate.board.model import Board
from skewgate.checks.t1.kicad_skew import skew_sets
from skewgate.constraints import ConstraintsError, constraints_from_data
from skewgate.constraints.altium_rul import emit_altium_rul
from skewgate.constraints.init import FAMILIES, TI_PACKS, build
from skewgate.constraints.kicad_dru import emit_kicad_dru
from skewgate.constraints.packs import find_pack, load_pack
from skewgate.pipeline import run_board
from skewgate.report.model import Report
from tests.fixtures.builder import BoardBuilder
from tests.test_lpddr4_init import _add, _made  # pyright: ignore[reportPrivateUsage]
from tests.test_polarfire_pack import _ddr  # pyright: ignore[reportPrivateUsage]

PARTS = {
    "AM6254ATCGGAALW": "am62x",
    "AM6232ASGGHAALW": "am62x",
    "AM62x": "am62x",
    "AM62L32": "am62x",
    "XAM62A74": "am62a",
    "AM62P54": "am62a",
    "AM62D24": "am62a",
    "AM6442BSEFHAALV": "am64x",
    "AM2434": "am64x",
    "XJ722S5AAMW": "j722s",
    "AM67A94": "j722s",
    "TDA4VEN": "j722s",
}
PACK = {
    ("am62x", "ddr4"): "ti-am62x-ddr4",
    ("am64x", "ddr4"): "ti-am62x-ddr4",
    ("am62x", "lpddr4"): "ti-am62x-lpddr4",
    ("am62a", "lpddr4"): "ti-am62a-lpddr4",
    ("am64x", "lpddr4"): "ti-am64x-lpddr4",
    ("j722s", "lpddr4"): "ti-j722s-lpddr4",
}
# in ps; DDR4 as TI's lengths, 5 mil per ps:
# DQ to DQS (low, high), address to CK, CK P to N, DQS P to N, least CK minus DQS, longest net; with the package
LIMITS = {
    "ti-am62x-ddr4": (None, 2, 4, 0.8, 0.4, None, 500, False),
    "ti-am62x-lpddr4": (-49, 150, 312.5, 0.75, 1.5, 0, 450, True),
    "ti-am62a-lpddr4": (-50, 150, 75, 0.75, 1.5, 0, 250, True),
    "ti-am64x-lpddr4": (None, 2, 3, 0.4, 0.4, None, 500, False),
    "ti-j722s-lpddr4": (0, 25, 60, 0.75, 0.75, 0, 300, True),
}
NETS = ("DQ0", "DQ1", "DQS0_P", "DQS0_N", *(f"CA{i}" for i in range(4)), "CK_P", "CK_N")


@pytest.mark.parametrize("name", TI_PACKS)
def test_limits(name: str) -> None:
    pack = load_pack(find_pack(name))
    ddr4 = name.endswith("-ddr4")
    scale = 5 * 0.0254 if ddr4 else 1
    t = {g.name: {k: round(v.value / scale, 6) for k, v in g.limits()} for g in pack.templates}
    data, strobe = t["dq_lane"], t["dqs_pair"]
    assert LIMITS[name] == (
        data.get("min_skew"),
        data["max_skew"],
        t["addr_cmd"]["max_skew"],
        t["diff_pair"]["max_pair_skew"],
        strobe["max_pair_skew"],
        strobe.get("min_clock_lag"),
        data["max_delay"],
        all(g.with_package for g in pack.templates),
    )
    assert {v.unit for g in pack.templates for _, v in g.limits()} == {"mm" if ddr4 else "ps"}
    assert {g.microstrip_factor for g in pack.templates} == {1.1 if ddr4 else None}
    ohms = [i.target.value for i in pack.impedance if i.target]
    assert ohms[:2] == [40, 80] and len(ohms) == (4 if name.startswith(("ti-am62a", "ti-j722s")) else 2)


@pytest.mark.parametrize("part", sorted(PARTS))
@pytest.mark.parametrize("kind", ["ddr4", "lpddr4"])
def test_parts(part: str, kind: str) -> None:
    assert [k for k, f in FAMILIES.items() if f.part.search(part)] == [PARTS[part]]
    if kind == "lpddr4":
        b = BoardBuilder()
        _add(b, "LP4_{f}")
        board = b.value("U1", part).build()
    else:
        board = _ddr(kind, part)
    result, groups, _ = _made(board)
    pack = PACK.get((PARTS[part], kind))
    if pack is None:
        assert result.packs == [kind] and any("limits are AMD's" in n for n in result.notes)
        return
    assert result.packs == [pack] and "\nfpga:" not in result.text
    assert not any("limits are AMD's" in n or "family pack" in n or "by hand" in n for n in result.notes)
    assert any("TI's limits for this memory count the package" in n for n in result.notes) == LIMITS[pack][-1]
    lanes = [g for name, (_, g) in groups.items() if name.startswith("DQ_lane")]
    assert lanes and all(g.relative_to for g in lanes)


@pytest.mark.parametrize("value", ["AM3358", "AM5729", "AM6548", "AM62", "TDA4VM", "LAM6254", "RAM6254", "BGA_AM640"])
def test_other_parts(value: str) -> None:
    hits = [k for k, f in FAMILIES.items() if f.part.search(value)]
    assert hits == (["am64x"] if value == "BGA_AM640" else [])  # a library name may come before the part


def _run(tmp_path: Path, ends: dict[str, float], pack: str, more: str = "", named: bool = False) -> Report:
    b = BoardBuilder()
    for i, n in enumerate(NETS):
        x = ends.get(n, 30.0)
        b.pad("U1", str(i), n, (0, i)).pad("U2", str(i), n, (x, i)).track(n, [(0, i), (x, i)])
    board: Board = b.value("U1", "AM6254").build()
    if named:
        parts = tuple(
            fp.model_copy(
                update={"pads": tuple(p.model_copy(update={"pin_function": f"DDR0_{p.net}"}) for p in fp.pads)}
            )
            for fp in board.footprints
        )
        board = board.model_copy(update={"footprints": parts})
    path = tmp_path / "c.yaml"
    path.write_text(f"version: 1\nincludes: [{pack}]\nendpoints: {{'*': [U1, U2]}}\n{more}")
    return run_board(board, "b", 1, path)


FPGA = (
    "fpga: [{name: CPU, refdes: U1, family: am62x, package_delays: pkg.csv, "
    "source: {document: TI guide, revision: C, section: '5'}}]\n"
)


def _skews(report: Report) -> list[tuple[str, str, float | None, float | None]]:
    rows = [f for f in report.findings if f.rule_id == "t1.skew"]
    return [(f.subject or "", f.severity.value, f.limit, f.change.mm if f.change else None) for f in rows]


def test_both_sides_of_a_skew(tmp_path: Path) -> None:
    """A data net may be 25 ps later than its strobe and not earlier; outer copper has some 5.7 to 6.2 ps per mm."""
    assert _skews(_run(tmp_path, {"DQ0": 33.0, "DQ1": 30.0}, "ti-j722s-lpddr4")) == []
    report = _run(tmp_path, {"DQ0": 36.0, "DQ1": 29.0}, "ti-j722s-lpddr4")
    late, early = [f for f in report.findings if f.rule_id == "t1.skew"]
    assert (late.subject, late.limit, early.subject, early.limit) == ("DQ0", 25, "DQ1", 0)
    assert late.measured and late.measured > 25 and early.measured and early.measured < 0
    assert late.change and late.change.action == "shorten" and 0 < late.change.mm < 6
    assert early.change and early.change.action == "lengthen" and early.change.mm == pytest.approx(1.0, abs=0.01)
    assert "limit 0 ps to 25 ps" in early.message
    (room,) = [m.room for m in report.margins if m.rule_id == "t1.skew" and m.group.startswith("DQ_lane0")]
    assert room == pytest.approx(25 - late.measured, abs=0.01)  # the net farthest outside


def test_the_package_decides(tmp_path: Path) -> None:
    """Without package delays a finding is a warning; with them, by ball or by the pin's function, it is decided."""
    ends = {"DQ0": 40.0, "CK_N": 30.5}
    bare = _run(tmp_path, ends, "ti-j722s-lpddr4")
    assert {f.severity.value for f in bare.findings if f.group and f.rule_id != "t1.delay_range"} == {"warning"}
    assert {"t1.skew", "t1.pair_skew"} <= {f.rule_id for f in bare.findings}
    assert any("groups not decided" in x and "whose delays are not given" in x for x in bare.not_checked)
    flat = "".join(f"{i},10,10\n" for i in range(len(NETS)))
    (tmp_path / "pkg.csv").write_text(flat)
    whole = _run(tmp_path, ends, "ti-j722s-lpddr4", FPGA)
    assert _skews(whole)[0][:2] == ("DQ0", "error") and not any("not decided" in x for x in whole.not_checked)
    # the package takes 50 ps back; the table names the pins as TI does
    (tmp_path / "pkg.csv").write_text("".join(f"DDR0_{n},{k},{k}\n" for n in NETS for k in [10 if n == "DQ0" else 60]))
    named = _run(tmp_path, ends, "ti-j722s-lpddr4", FPGA, named=True)
    assert _skews(named) == [] and [f.severity.value for f in named.findings if f.rule_id == "t1.pair_skew"] == [
        "error"
    ]


def test_a_board_limit_needs_no_package(tmp_path: Path) -> None:
    report = _run(tmp_path, {"DQ0": 31.0}, "ti-am64x-lpddr4")
    assert [r[:3] for r in _skews(report)] == [("DQ0", "error", 2)]
    assert not any("not decided" in x for x in report.not_checked)


def test_min_skew_needs_a_smaller_side() -> None:
    src = {"document": "d", "revision": "1", "section": "1"}

    def made(**limits: str) -> None:
        group = {"name": "G", "nets": ["DQ*"], "relative_to": "DQS", "source": src, **limits}
        constraints_from_data({"version": 1, "groups": [group]}, "c.yaml")

    made(max_skew="150 ps", min_skew="-49 ps")
    with pytest.raises(ConstraintsError, match="min_skew needs"):
        made(max_skew="10 ps", min_skew="20 ps")
    with pytest.raises(ConstraintsError, match="all delays or all lengths"):
        made(max_skew="10 ps", min_skew="-1 mm")


def test_without_a_strobe_both_sides_make_the_window(tmp_path: Path) -> None:
    """-49 to 150 ps around a strobe that is not there: the nets among themselves may be 199 ps apart."""
    src = "source: {document: d, revision: '1', section: '1'}"
    more = f"groups: [{{name: G, nets: ['DQ[01]'], max_skew: 150 ps, min_skew: -49 ps, {src}}}]\n"
    assert not [s for s in _skews(_run(tmp_path, {"DQ0": 60.0}, "artix7", more)) if s]
    assert _skews(_run(tmp_path, {"DQ0": 70.0}, "artix7", more))


def test_exports_name_the_other_side() -> None:
    src = {"document": "d", "revision": "1", "section": "1"}
    group = {
        "name": "G",
        "nets": ["DQ*"],
        "relative_to": "DQS0",
        "max_skew": "4 mm",
        "min_skew": "-1 mm",
        "source": src,
    }
    c = constraints_from_data({"version": 1, "groups": [group]}, "c.yaml")
    b = BoardBuilder()
    for i, n in enumerate(NETS):
        b.pad("U1", str(i), n, (0, i)).pad("U2", str(i), n, (30, i)).track(n, [(0, i), (30, i)])
    assert "lower side of the window, -1 mm" in emit_kicad_dru(c, None, skew_sets(b.build(), c))
    assert "lower side of the skew, -1 mm" in emit_altium_rul(c)


def test_init_reads_back(tmp_path: Path) -> None:
    b = BoardBuilder()
    _add(b, "LP4_{f}")
    text = build(b.value("U1", "AM67A94").build(), "b.kicad_pcb").text
    assert "ti-j722s-lpddr4" in text and "min_skew" not in text  # the limits stay in the pack


def _stripline(
    tmp_path: Path, dq0: float, dq1: float, factor: str = "microstrip_factor: 1.1, ", stack: bool = True
) -> Report:
    """DQ0 of `dq0` mm on the top; DQ1 of `dq1` mm on an inner layer between short tracks; the strobe 30 mm."""
    b = BoardBuilder()
    for i, (n, x) in enumerate((("DQ0", dq0), ("DQS0_P", 30.0), ("DQS0_N", 30.0), ("DQ1", dq1))):
        y = 3 * i
        b.pad("U1", str(i), n, (0, y)).pad("U2", str(i), n, (x, y))
        if n != "DQ1":
            b.track(n, [(0, y), (x, y)])
            continue
        b.track(n, [(0, y), (1, y)]).via(n, (1, y)).track(n, [(1, y), (x - 1, y)], layer="In1.Cu")
        b.via(n, (x - 1, y)).track(n, [(x - 1, y), (x, y)])
    src = "source: {document: d, revision: '1', section: '1'}"
    path = tmp_path / "s.yaml"
    path.write_text(
        "version: 1\nendpoints: {'*': [U1, U2]}\ngroups:\n"
        f"  - {{name: DQ, nets: ['DQ[01]'], relative_to: DQS0, {factor}max_skew: 0.2 mm, {src}}}\n"
        f"  - {{name: PAIR, nets: ['DQS0_*'], pairs: true, clock: DQ0, {factor}max_pair_skew: 0.2 mm, {src}}}\n"
    )
    board = b.build()
    return run_board(board if stack else board.model_copy(update={"stackup": None}), "b", 1, path)


def test_microstrip_counts_as_stripline(tmp_path: Path) -> None:
    """30 mm on the top count as 27.27 mm; 33 mm there are 2.73 mm longer, not 3."""
    (late, _) = [f for f in _stripline(tmp_path, 33.0, 30.0).findings if f.rule_id == "t1.skew"]
    assert late.subject == "DQ0" and late.measured == pytest.approx(3 / 1.1, abs=0.001) and late.unit == "mm"
    assert "microstrip length divided by 1.1" in late.message
    raw = [f for f in _stripline(tmp_path, 33.0, 30.0, "").findings if f.subject == "DQ0"]
    assert raw[0].measured == pytest.approx(3.0) and "microstrip" not in raw[0].message
    inner = [f for f in _stripline(tmp_path, 30.0, 30.0).findings if f.subject == "DQ1"]
    plain = [f for f in _stripline(tmp_path, 30.0, 30.0, "").findings if f.subject == "DQ1"]
    # 28 mm of 30 on the inner layer are not divided; the vias count as they are in both
    assert inner[0].measured and plain[0].measured
    assert inner[0].measured - plain[0].measured == pytest.approx(28 * (1 - 1 / 1.1), abs=0.001)


def test_lengths_need_no_stackup(tmp_path: Path) -> None:
    """The lag of a clock without a limit is a delay: without a stackup it is left out, not the whole check."""
    report = _stripline(tmp_path, 33.0, 30.0, stack=False)
    assert [f.subject for f in report.findings if f.rule_id == "t1.skew"] == ["DQ0"]
    (run,) = [c for c in report.checks if c.rule_id == "t1.skew"]
    assert "PAIR not known without a stackup" in (run.note or "")
    assert any("no stackup, the length of vias is not known: DQ1" in x for x in report.not_checked)


def test_pair_skew_in_mm(tmp_path: Path) -> None:
    report = _run(tmp_path, {"CK_N": 30.5}, "ti-am62x-ddr4")
    (found,) = [f for f in report.findings if f.rule_id == "t1.pair_skew"]
    assert (found.subject, found.unit, found.measured) == ("CK_N", "mm", pytest.approx(0.5 / 1.1, abs=0.001))
    assert "P-N -0.45 mm, limit 0.1016 mm (4 mil)" in found.message


def test_microstrip_factor_wants_lengths() -> None:
    src = {"document": "d", "revision": "1", "section": "1"}
    group = {"name": "G", "nets": ["DQ*"], "microstrip_factor": 1.1, "max_skew": "2 ps", "source": src}
    with pytest.raises(ConstraintsError, match="microstrip_factor needs limits given as lengths"):
        constraints_from_data({"version": 1, "groups": [group]}, "c.yaml")
    group["max_skew"] = "10 mil"
    c = constraints_from_data({"version": 1, "groups": [group]}, "c.yaml")
    b = BoardBuilder().pad("U1", "1", "DQ0", (0, 0)).pad("U2", "1", "DQ0", (9, 0)).track("DQ0", [(0, 0), (9, 0)])
    assert "count track on outer layers as shorter" in emit_kicad_dru(c, None, skew_sets(b.build(), c))
    assert "microstrip length divided by 1.1" in emit_altium_rul(c)


@pytest.mark.parametrize(("vias", "doubted"), [(9, False), (10, True)])
def test_lost_blind_vias_are_named(tmp_path: Path, vias: int, doubted: bool) -> None:
    """Tracks of another net through the holes of ten vias: the file is doubted, the findings stay."""
    b = BoardBuilder()
    for i in range(vias):
        b.via("GND", (i, 0)).track(f"N{i}", [(i, -0.4), (i, 0.4)], layer="In1.Cu")
    path = tmp_path / "c.yaml"
    path.write_text("version: 1\n")
    report = run_board(b.build(), "b", 1, path)
    assert sum(f.rule_id == "t1.short" for f in report.findings) == vias
    assert (
        any(f"{vias} through vias have a track of another net in their hole" in x for x in report.not_checked)
        == doubted
    )


def test_a_near_miss_of_the_hole_is_no_doubt(tmp_path: Path) -> None:
    """Tracks that touch the ring alone are shorts like any other."""
    b = BoardBuilder()
    for i in range(12):
        v = b.via("GND", (i, 0))
        v.track(f"N{i}", [(i + 0.27, -0.4), (i + 0.27, 0.4)], layer="In1.Cu")
    path = tmp_path / "c.yaml"
    path.write_text("version: 1\n")
    board = b.build()
    size, hole = board.vias[0].size, board.vias[0].drill or 0
    assert hole / 2 + board.segments[0].width / 2 < 0.27 < size / 2 + board.segments[0].width / 2
    report = run_board(board, "b", 1, path)
    assert sum(f.rule_id == "t1.short" for f in report.findings) == 12
    assert not any("in their hole" in x for x in report.not_checked)
