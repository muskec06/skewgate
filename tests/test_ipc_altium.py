# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""IPC-2581 as Altium writes it: pads and vias in `PadStack`, holes named twice (phase-59/01, D-259)."""

import xml.etree.ElementTree as ET
from collections.abc import Callable
from pathlib import Path

import pytest

from skewgate.board import load_board
from skewgate.board.model import Board
from skewgate.constraints import constraints_from_data
from skewgate.pipeline import run_pipeline
from skewgate.report.coverage import not_checked

IPC = Path(__file__).parent / "data" / "four_layer.xml"


def _tag(el: ET.Element) -> str:
    return el.tag.rsplit("}", 1)[-1]


def _as_altium(root: ET.Element) -> None:
    """Move every pad, with the hole at its place, out of the layer features into a stack of its own."""
    step = next(e for e in root.iter() if _tag(e) == "Step")
    spans = {la.get("name"): span for la in root.iter() if _tag(la) == "Layer" for span in la if _tag(span) == "Span"}
    ns = root.tag[: root.tag.index("}") + 1] if "}" in root.tag else ""
    stacks: dict[tuple[str | None, str | None, str | None], ET.Element] = {}
    features = [f for f in step if _tag(f) == "LayerFeature"]
    for feature in features:
        for st in list(feature):
            for el in list(st):
                kind = _tag(el)
                if kind not in ("Pad", "Hole"):
                    continue
                at = el if kind == "Hole" else next(e for e in el if _tag(e) == "Location")
                key = (st.get("net"), at.get("x"), at.get("y"))
                if key not in stacks:
                    stacks[key] = ET.SubElement(step, f"{ns}PadStack", {"net": st.get("net") or "No Net"})
                if kind == "Pad":
                    st.remove(el)
                    el.tag = f"{ns}LayerPad"
                    el.set("layerRef", feature.get("layerRef", ""))
                    stacks[key].append(el)
                else:
                    hole = ET.Element(f"{ns}LayerHole", dict(el.attrib))
                    hole.append(spans[feature.get("layerRef")])
                    stacks[key].insert(0, hole)
            if st.get("net") and feature.get("layerRef") in spans:
                del st.attrib["net"]  # the drill layer names the hole again, without its net


def _load(tmp_path: Path, change: Callable[[ET.Element], None]) -> Board:
    root = ET.fromstring(IPC.read_text())
    change(root)
    path = tmp_path / "b.cvg"
    path.write_text(ET.tostring(root, encoding="unicode"))
    return load_board(path)


def test_same_board_as_from_layer_features(tmp_path: Path) -> None:
    a, b = load_board(IPC), _load(tmp_path, _as_altium)
    assert sorted(p.model_dump_json() for p in b.pads) == sorted(p.model_dump_json() for p in a.pads) != []
    assert sorted(v.model_dump_json() for v in b.vias) == sorted(v.model_dump_json() for v in a.vias) != []
    assert b.segments == a.segments and {n.name for n in b.nets} == {n.name for n in a.nets}


def test_conductor_on_no_side_is_a_dielectric(tmp_path: Path) -> None:
    def rev_a(root: ET.Element) -> None:
        for la in root.iter():
            if _tag(la) == "Layer" and (la.get("layerFunction") or "").startswith("DIEL"):
                la.set("layerFunction", "CONDUCTOR")
                la.set("side", "NONE")

    board = _load(tmp_path, rev_a)
    assert board.copper_layers == ("F.Cu", "In1.Cu", "In2.Cu", "B.Cu")
    assert board.stackup is not None and sum(s.type != "copper" for s in board.stackup.layers) == 3


def test_a_word_for_a_dielectric_constant_is_unknown(tmp_path: Path) -> None:
    def word(root: ET.Element) -> None:
        for d in root.iter():
            if _tag(d) == "Dielectric" and d.get("type") == "DIELECTRIC_CONSTANT":
                d[0].set("value", "null")

    stackup = _load(tmp_path, word).stackup
    assert stackup is not None and {s.epsilon_r for s in stackup.layers} == {None}


def test_a_board_whose_pads_were_not_understood_says_so(tmp_path: Path) -> None:
    def bare(root: ET.Element) -> None:
        for el in list(root.iter()):
            for child in list(el):
                if _tag(child) == "Pad":
                    el.remove(child)

    none = constraints_from_data({"version": 1})
    (line,) = [x for x in not_checked(_load(tmp_path, bare), none, (1, 2, 3), ()) if x.startswith("board file")]
    assert "no pad has a net" in line
    assert not [x for x in not_checked(load_board(IPC), none, (1, 2, 3), ()) if x.startswith("board file")]


@pytest.mark.parametrize("unit", ["MM", "FURLONG"])
def test_unknown_units_stop_the_reader(tmp_path: Path, unit: str) -> None:
    def units(root: ET.Element) -> None:
        next(e for e in root.iter() if _tag(e) == "CadHeader").set("units", unit)

    with pytest.raises(ValueError, match="unknown units"):
        _load(tmp_path, units)


def test_a_run_names_the_layers_and_leaves_the_drc_to_the_other_tool() -> None:
    report = run_pipeline(IPC, 2)
    assert "layers here and in the file: F.Cu = TOP, In1.Cu = GND1, In2.Cu = SIG2, B.Cu = BOTTOM" in report.notes
    (drc,) = [c for c in report.checks if c.rule_id == "kicad.drc"]
    assert drc.status == "skipped" and "not a KiCad file" in (drc.reason or "")
