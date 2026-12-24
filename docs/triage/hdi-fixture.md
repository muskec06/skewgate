# Triage: synthetic HDI fixture (phase-10/03)

Board: boards/hdi-fixture/hdi-fixture.kicad_pcb, written by `scripts/make_hdi_fixture.py`
(own work; D-067: no open KiCad HDI board with DDR was found). 8 copper layers, 0.1 mm
dielectrics; 18 blind (F.Cu-In2.Cu), 6 buried (In2.Cu-In5.Cu), 2 micro (F.Cu-In1.Cu) and
2 through vias. Constraints: boards/hdi-fixture/constraints.yaml (fixture targets only).

Run: `uv run skewgate check boards/hdi-fixture/hdi-fixture.kicad_pcb --tier 3 --constraints boards/hdi-fixture/constraints.yaml`

Result (2026-12-09, fault 4 added 2026-12-11): exactly the four seeded faults, 0 false, 0 untriaged.
- t1.skew DQ3: 20.1 ps vs 10 ps (seeded meander).
- t2.via_stub DQ7 (both ends): 0.675 mm vs 0.25 mm (seeded through vias).
- t2.reference_plane DQ5: 2 mm over the seeded In6.Cu slot.
- t2.return_via DQ5 (both ends, since phase-15/01): no In1-In6 GND via within 1 mm of its buried
  vias (seeded fault 4); DQ4 and DQ6 have one 0.5 mm away (no finding).
- Clean as designed: blind and buried vias give no stub; micro GND vias do not count as stubs;
  DQ4-DQ6 on In5.Cu keep In6.Cu GND outside the slot; DQS0 pair skew 0 ps.
- t3.field_solve: DQS0 pair on In2.Cu solved, Zdiff within 81 ohm +/- 10 % (no finding);
  via_stub DQ7 solved since phase-11/02: quarter-wave resonance 53.5 GHz (0.68 mm, eps_r 4.3)
  above 2 x f_max = 10 GHz (no finding).

kicad.drc (since phase-11/03; kicad-cli 9.0.9, the same with 10.0.9; rules from boards/hdi-fixture/hdi-fixture.kicad_pro:
min hole 0.1, via 0.25, annular 0.05, track and clearance 0.075 mm): four fixture artefacts, no
board fault.
- kicad.lib_footprint_issues U1, U2 (warning): the "fixture" footprint library is not installed.
- kicad.unconnected_items GND and kicad.via_dangling GND (two micro vias, four buried GND
  return vias since phase-15/01): the file carries zone
  outlines without fill (BoardBuilder writes no filled_polygon) and the check runs without
  --refill-zones (new in KiCad 10), so the In1.Cu GND plane is empty for KiCad; the file holds no fills, so skewgate takes the outlines as filled (D-203).
Fixed for KiCad: buried vias are written with the "blind" keyword of file version 20241229
(kicad-cli 9 rejects "buried"), an Edge.Cuts rectangle and priorities on the touching In6.Cu zones.
