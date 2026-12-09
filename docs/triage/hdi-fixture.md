# Triage: synthetic HDI fixture (phase-10/03)

Board: boards/hdi-fixture/hdi-fixture.kicad_pcb, written by `scripts/make_hdi_fixture.py`
(own work; D-067: no open KiCad HDI board with DDR was found). 8 copper layers, 0.1 mm
dielectrics; 18 blind (F.Cu-In2.Cu), 6 buried (In2.Cu-In5.Cu), 2 micro (F.Cu-In1.Cu) and
2 through vias. Constraints: boards/hdi-fixture/constraints.yaml (fixture targets only).

Run: `uv run skewgate check boards/hdi-fixture/hdi-fixture.kicad_pcb --tier 3 --constraints boards/hdi-fixture/constraints.yaml`

Result (2026-12-09): exactly the three seeded faults, 0 false, 0 untriaged.
- t1.skew DQ3: 20.1 ps vs 10 ps (seeded meander).
- t2.via_stub DQ7 (both ends): 0.675 mm vs 0.25 mm (seeded through vias).
- t2.reference_plane DQ5: 2 mm over the seeded In6.Cu slot.
- Clean as designed: blind and buried vias give no stub; micro GND vias do not count as stubs;
  DQ4-DQ6 on In5.Cu keep In6.Cu GND outside the slot; DQS0 pair skew 0 ps.
- t3.field_solve: DQS0 pair on In2.Cu solved, Zdiff within 81 ohm +/- 10 % (no finding);
  via_stub DQ7 solved since phase-11/02: quarter-wave resonance 53.5 GHz (0.68 mm, eps_r 4.3)
  above 2 x f_max = 10 GHz (no finding).

Not run: kicad.drc. kicad-cli 9 fails to load the file ("Failed to load board"): the test
builder writes a minimal subset of the format that our reader accepts and KiCad does not. The
own checks are unaffected; making the builder output KiCad-loadable is left open.
