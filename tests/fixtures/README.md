# Fixture boards

Small synthetic boards built by code (`builder.py`, `boards.py`); no board
files are committed. `BoardBuilder.build()` gives the Board model,
`BoardBuilder.write(path)` the matching `.kicad_pcb`, and
`load_board(write(path)) == build()` holds exactly (tests/test_fixtures.py).
All are 4-layer boards unless the row says otherwise (F.Cu, In1.Cu, In2.Cu, B.Cu), 0.5 mm FR4 dielectrics,
epsilon_r 4.3. Limits below are fixture targets, not vendor limits.
`t1.open_net` must give no finding on any fixture except open_net.

| Fixture | Content | Must produce | Must not produce |
| --- | --- | --- | --- |
| bus_matched | DQ0..DQ7 U1→U2 on F.Cu, 0.8 mm pitch, pad-to-pad lengths 30.0..30.7 mm; GND plane on In1.Cu | nothing | `t1.skew` finding with constraints/bus.yaml (6 ps window, about 1.05 mm) |
| bus_skewed | as bus_matched, DQ7 has a 10 mm detour (40.7 mm) | one `t1.skew` finding on DQ7 with constraints/bus.yaml | findings on DQ0..DQ6 |
| plane_split | CLK on F.Cu crosses a 1 mm gap (x 14.5..15.5) between two GND zones on In1.Cu; CTRL stays over solid copper (F.Cu, via to B.Cu, via back to F.Cu) | one `t2.reference_plane` finding on CLK at (14.5, 0, F.Cu), 1 mm uncovered, with constraints/plane.yaml | finding on CTRL |
| open_net | RST joins U1.1, R1.1, C1.1; C1.1 has no track | one `t1.open_net` finding on RST at C1.1 (10, 5), 2 islands | finding on VCC (fully routed); GND has a single pad |
| tight_parallel | A/B: 10 mm side by side, width 0.1 mm, edge gap 0.1 mm; C/D: edge gap 0.5 mm | one `t1.parallel_spacing` finding for A/B with constraints/base.yaml (0.15 mm, min run 2 mm) | finding for C/D |
| via_stub | 6 layers; HS changes F.Cu→In1.Cu with a through via (stub In1.Cu→B.Cu 2.14 mm), LS with a blind via | one `t2.via_stub` finding on HS with constraints/stub.yaml (0.5 mm) | finding on LS |
| decoupling | VCC (y 0) and GND (y 2) zone strips on F.Cu; U1 at x 0 with C1/C2 100nF 2 mm away and C5 10uF; U2 at x 30 with C3 0.1uF 2 mm away and C4 100nF 15 mm away | with constraints/decoupling.yaml (2 x 100nF within 5 mm): `t2.decoupling` on C4 (15 mm) and on U2 (1 of 2) | finding on U1; C5 counted |
| fpga_pins | FPGA U1 with pin functions; DQ0/DQ1 swapped on A1/A2, LED in bank 15 on +1V8, CLK on a regular pin, CLK2 on an MRCC pin | with constraints/fpga.yaml + fpga.xdc (artix7 pack): `t2.fpga_pins` on dq[0], dq[1], led (3.3 V vs 1.8 V), clk | finding on clk2 |

Constraint files for fixtures live in `constraints/` (bus.yaml for the bus
fixtures, plane.yaml for plane_split, stub.yaml, decoupling.yaml, fpga.yaml for their fixtures, base.yaml for the rest,
xtalk.yaml for the crosstalk unit tests; mapping and tier-1/tier-2 expectations in expected.py) (phase-1 minimal group format,
skewgate/constraints/groups.py).
