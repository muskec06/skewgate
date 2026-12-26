# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Back-drilled vias and pads (phase-67/02, D-284). kicad-cli 10 writes these files back unchanged; which layers a drill
cuts was read off its IPC-2581 export and its DRC."""

import shutil
import subprocess
from pathlib import Path

import pytest

from skewgate.board import load_board
from skewgate.board.model import Board
from skewgate.checks.t1.back_drill import back_drill
from skewgate.checks.t1.open_net import open_net
from skewgate.checks.t2.return_via import return_via
from skewgate.checks.t2.slots import signal_holes
from skewgate.checks.t2.via_stub import via_stub, via_stubs
from skewgate.constraints import Constraints, constraints_from_data
from tests.fixtures.builder import BoardBuilder

BACK = '(backdrill (size 0.5) (layers "B.Cu" "{}"))'
FRONT = '(tertiary_drill (size 0.55) (layers "F.Cu" "{}"))'
SOURCE = {"document": "test", "revision": "1", "section": "1"}
STEP = 0.5 + 0.035  # from a copper layer to the next, center to center


def _write(tmp_path: Path, builder: BoardBuilder, *extra: str) -> Path:
    path = builder.write(tmp_path / "drilled.kicad_pcb")
    path.write_text(path.read_text().rstrip()[:-1] + "\n".join(extra) + "\n)\n")
    return path


def _via(drills: str, *, x: float = 10, net: int = 1, size: float = 0.8) -> str:
    return f'(via (at {x} 0) (size {size}) (drill 0.3) {drills} (layers "F.Cu" "B.Cu") (net {net}))'


def _routed(*layers: str) -> BoardBuilder:
    """A net with a pad at x = 0 and, on the last layer, a pad at x = 20; the via at x = 10 joins the layers."""
    b = BoardBuilder().net("A", "GND").pad("U1", "1", "A", (0, 0), layer=layers[0])
    b.track("A", [(0, 0), (10, 0)], layer=layers[0]).track("A", [(10, 0), (20, 0)], layer=layers[-1])
    return b.pad("U2", "1", "A", (20, 0), size=(1, 1), drill=0.4)


def _stub(board: Board) -> float:
    ((_, _, _, stub),) = via_stubs(board, "A")
    return stub


def _constraints(**group: object) -> Constraints:
    return constraints_from_data({"version": 1, "groups": [{"name": "G", "nets": ["A"], "source": SOURCE, **group}]})


def test_stub_before_and_after(tmp_path: Path) -> None:
    limit = _constraints(max_stub="0.6 mm")
    before = load_board(_write(tmp_path, _routed("F.Cu", "In1.Cu"), _via("")))
    assert _stub(before) == pytest.approx(2 * STEP)
    (f,) = via_stub(before, limit).findings
    assert f.message.startswith("group G: via F.Cu-B.Cu used on F.Cu, In1.Cu; stub 1.070 mm")
    after = load_board(_write(tmp_path, _routed("F.Cu", "In1.Cu"), _via(BACK.format("In2.Cu"))))
    assert after.vias[0].cut == ("In2.Cu", "B.Cu") and after.unread == {}
    assert _stub(after) == pytest.approx(STEP)  # as deep as the drill files of KiCad go: to In2.Cu
    assert not via_stub(after, limit).findings and not back_drill(after, limit).findings
    assert not open_net(after, limit).findings
    (f,) = via_stub(after, _constraints(max_stub="0.5 mm")).findings
    assert "via F.Cu-B.Cu back-drilled on In2.Cu, B.Cu used on F.Cu, In1.Cu; stub 0.535 mm" in f.message


def test_drilled_from_the_front_and_from_both_sides(tmp_path: Path) -> None:
    front = load_board(_write(tmp_path, _routed("In2.Cu", "B.Cu"), _via(FRONT.format("F.Cu"))))
    assert front.vias[0].cut == ("F.Cu",) and _stub(front) == pytest.approx(2 * STEP)
    both = load_board(_write(tmp_path, _routed("In1.Cu", "In2.Cu"), _via(BACK.format("B.Cu") + FRONT.format("F.Cu"))))
    assert both.vias[0].cut == ("F.Cu", "B.Cu") and _stub(both) == pytest.approx(STEP)


def test_a_layer_in_use_is_cut(tmp_path: Path) -> None:
    board = load_board(_write(tmp_path, _routed("F.Cu", "In2.Cu"), _via(BACK.format("In2.Cu"))))
    result = back_drill(board, Constraints())
    (f,) = result.findings
    assert (f.subject, f.x, f.y, f.layer, f.measured, f.limit) == ("A", 10.0, 0.0, "In2.Cu", 1.0, 0.0)
    assert f.message == "the back drill of a via cuts In2.Cu, where a track or pad joins it"
    assert result.note == "back-drilled vias and pads: 1, 1 cut in use"
    assert [o.subject for o in open_net(board, Constraints()).findings] == ["A"]  # the two pads are apart


def test_a_through_pad(tmp_path: Path) -> None:
    pad = '(pad "1" thru_hole circle (at 0 0) (size {}) (drill 0.6) {} (layers "*.Cu" "*.Mask") (net 1 "A"))'
    name = '(property "Reference" "J1" (at 0 0 0) (layer "F.SilkS"))'
    drill = '(backdrill (size 1.0) (layers "B.Cu" "In2.Cu"))'

    def load(size: str, layer: str) -> Board:
        part = f'(footprint "x:Y" (layer "F.Cu") (at 5 0) {name} {pad.format(size, drill)})'
        b = BoardBuilder().net("A").track("A", [(5, 0), (9, 0)], layer=layer).pad("U1", "1", "A", (9, 0), layer=layer)
        return load_board(_write(tmp_path, b, part))

    fine, broken = load("1.6 1.6", "In1.Cu"), load("0.9 0.9", "B.Cu")
    assert fine.pads[-1].cut == ("In2.Cu", "B.Cu") and fine.pads[-1].rings == ()
    assert not back_drill(fine, Constraints()).findings and not open_net(fine, Constraints()).findings
    assert broken.pads[-1].rings == (("In2.Cu", 1.0), ("B.Cu", 1.0))  # the hole is wider than the copper
    (f,) = back_drill(broken, Constraints()).findings
    assert "pad J1.1 cuts B.Cu" in f.message


def test_the_hole_in_the_planes(tmp_path: Path) -> None:
    """The bore counts where it is wider than the copper, also on layers whose ring is removed."""
    drill = '(backdrill (size 0.9) (layers "B.Cu" "In2.Cu"))'
    trim = "(remove_unused_layers yes) (keep_end_layers yes) (zone_layer_connections)"
    for more, inner in (("", 0.4), (trim, 0.15)):
        board = load_board(_write(tmp_path, _routed("F.Cu"), _via(drill + more)))
        at = {la: h.radius for h in signal_holes(board, {"A"}) if h.at == (10.0, 0.0) for la in h.layers}
        assert at == {"F.Cu": 0.4, "In1.Cu": inner, "In2.Cu": 0.45, "B.Cu": 0.45}


def test_no_wider_than_the_hole(tmp_path: Path) -> None:
    drill = '(backdrill (size 0.3) (layers "B.Cu" "In2.Cu"))'
    board = load_board(_write(tmp_path, _routed("F.Cu", "In1.Cu"), _via(drill)))
    assert board.vias[0].cut == () and _stub(board) == pytest.approx(2 * STEP)
    assert board.unread == {"a back drill no wider than the hole or without its layers (read as not drilled)": ["A"]}


def test_a_drilled_return_via_joins_one_plane_alone(tmp_path: Path) -> None:
    square = [(-5, -5), (25, -5), (25, 5), (-5, 5)]
    limit = _constraints(max_return_via="1 mm", reference=["GND"])

    def judge(drills: str) -> int:
        b = _routed("F.Cu", "B.Cu").zone("GND", "In1.Cu", square).zone("GND", "In2.Cu", square)
        return len(return_via(load_board(_write(tmp_path, b, _via(""), _via(drills, x=10.9, net=2))), limit).findings)

    assert judge("") == 0 and judge(BACK.format("In2.Cu")) == 1 and judge(BACK.format("B.Cu")) == 0


SPEC = """<Spec name="BD"><Backdrill type="START_LAYER"><Property layerOrGroupRef="B.Cu"/></Backdrill>
<Backdrill type="MUST_NOT_CUT_LAYER"><Property layerOrGroupRef="In1.Cu"/></Backdrill></Spec>"""


def _ipc(spec: str, layer: str, holes: str) -> str:
    copper = "".join(
        f'<Layer name="{la}" layerFunction="CONDUCTOR" side="{side}" polarity="POSITIVE"/>'
        for la, side in (("F.Cu", "TOP"), ("In1.Cu", "INTERNAL"), ("In2.Cu", "INTERNAL"), ("B.Cu", "BOTTOM"))
    )
    return f"""<?xml version="1.0"?><IPC-2581 revision="C" xmlns="http://webstds.ipc.org/2581">
<Content roleRef="Owner"><StepRef name="b"/></Content>
<Ecad name="b"><CadHeader units="MILLIMETER">{spec}</CadHeader><CadData>{copper}
<Layer name="D" layerFunction="DRILL" side="ALL"><Span fromLayer="F.Cu" toLayer="B.Cu"/></Layer>{layer}
<Step name="b">{holes}</Step></CadData></Ecad></IPC-2581>"""


def _hole(layer: str, size: float, plating: str, more: str = "") -> str:
    hole = f'<Hole name="H" diameter="{size}" platingStatus="{plating}" x="1" y="-1">{more}</Hole>'
    return f'<LayerFeature layerRef="{layer}"><Set net="A">{hole}</Set></LayerFeature>'


def test_ipc2581(tmp_path: Path) -> None:
    """A back drill as a spec of the hole (as KiCad writes it), and as a wider unplated hole on a layer of its own."""
    path = tmp_path / "b.xml"
    path.write_text(_ipc(SPEC, "", _hole("D", 0.3, "VIA", '<SpecRef id="BD"/>')))
    (via,) = load_board(path).vias
    assert (via.cut, via.rings, via.layers) == (("In2.Cu", "B.Cu"), (), ("F.Cu", "B.Cu"))
    own = '<Layer name="E" layerFunction="DRILL" side="ALL"><Span fromLayer="B.Cu" toLayer="In2.Cu"/></Layer>'
    path.write_text(_ipc("", own, _hole("D", 0.3, "VIA") + _hole("E", 0.5, "NONPLATED")))
    (via,) = load_board(path).vias
    assert via.cut == ("In2.Cu", "B.Cu") and dict(via.rings)["In2.Cu"] == 0.5
    path.write_text(_ipc("", own, _hole("D", 0.3, "VIA") + _hole("E", 0.2, "NONPLATED")))
    assert load_board(path).vias[0].cut == ()


@pytest.mark.kicad
@pytest.mark.skipif(shutil.which("kicad-cli") is None, reason="kicad-cli not installed")
def test_as_kicad_exports_it(tmp_path: Path) -> None:
    vias = [
        _via(d, x=10 + 3 * k)
        for k, d in enumerate(("", BACK.format("In2.Cu"), FRONT.format("In1.Cu"), BACK.format("In1.Cu")))
    ]
    path = _write(tmp_path, BoardBuilder().net("A").track("A", [(0, 5), (20, 5)]), *vias)
    out = tmp_path / "out.xml"
    command = ["kicad-cli", "pcb", "export", "ipc2581", "--units", "mm", "-o", str(out), str(path)]
    subprocess.run(command, check=True, capture_output=True)
    ours, theirs = ({v.position.x: v.cut for v in load_board(p).vias} for p in (path, out))
    assert ours == theirs and sorted(map(len, ours.values())) == [0, 2, 2, 3]
