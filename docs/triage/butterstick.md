# Triage — butterstick (ButterStick r1.0, ECP5UM5G-85F + 2x DDR3L)

Run: `uv run skewgate check boards/butterstick/ButterStick.kicad_pcb --tier 3 --constraints boards/butterstick/constraints.yaml`
(T1-T3 6.8 s; kicad.drc 3.7 s, t1.skew 1.3 s, t1.open_net 0.5 s). Machine-readable verdicts:
butterstick.yaml. Limits: Lattice FPGA-TN-02038 Rev 2.1, Table 16.1, items 9.2-9.11, written in
mil and compared as delay at 6.5 ps/mm (Micron TN-41-13 Rev. B); all `verified: false`.
Paths: FPGA U4 to the first DRAM U11; rank-1 groups (`*_R1`) FPGA U4 to the second DRAM U12 (phase 25).

| Finding | Count | Verdict | Reason |
| --- | --- | --- | --- |
| t1.short NT1, JP1-JP3 | 4 | true | warnings: a net tie and three solder jumpers drawn closed by their footprints, not marked as net ties in the file; meant (phase-67/03) |
| t1.skew DQ0-7, LDM vs LDQS | 9 | true | 17-26 ps: DQ run partly on F.Cu/B.Cu microstrip, LDQS only on In2/In5 stripline; lengths are within +/-50 mil except DQ6 (-59) and LDM (-65), so the written length rule is mostly met while delay is not |
| t1.skew DQ9-15, UDM vs UDQS | 8 | true | 9.5-16.7 ps; DQ partly on F.Cu, UDQS inner only; lengths -44 to -77 mil |
| t1.skew A0-15, BA0-2, RAS, CAS, WE vs CK0 | 22 | true | -300 to -470 mil vs CK0 (34 mm on B.Cu); address is T-routed to both ranks; uniform offset looks intended, owner checks against the ECP5 DDR3 IP timing |
| t1.skew ADDR_CMD_R1: A0-15 (not A8), BA0-2, RAS, CAS, WE vs CK1 to U12 | 21 | true | +194 to +357 mil (+32 to +59 ps): to U12 the address is longer than CK1, the opposite sign of rank 0; CS1, CKE1, ODT1 and A8 are within +/-100 mil; owner checks against the ECP5 DDR3 IP timing |

Withdrawn in phase-33/03b (D-167): t1.pair_skew CK0 (2.35 ps) and CK1 (2.61 ps) had the verdict `true`, but were false
alarms. P or N has a vertex inside the pad of its termination resistor (R67, R94), and the length skipped the piece
between that vertex and the next one. KiCad measures CK0_P and CK0_N equal (34.960 mm each) and CK1 0.19 mm apart.

Not run: t3.field_solve (no impedance target: FPGA-TN-02038 gives none), t2.via_stub (Lattice gives
a 600 mil termination stub, not a via stub), t2.crosstalk (spacing rules 2W/3W are not a
crosstalk ratio; search and trial: pack-sources.md, D-158). Fixed while triaging: t1.open_net P_1.35_DRAM was a false alarm (a via ring
overlapping C36.1 and C89.1 was not joined; D-058); KiCad DRC reports 0 unconnected.

phase-23/03 (D-122): the lane, DQS and CK-pair limits now come from the ecp5-ddr3 pack; the
board file keeps rank-0 ADDR_CMD and DDR3_T2. T2 findings are unchanged (tests/test_butterstick_pack.py).

phase-24/03 (D-127): the fpga entry names U4 as `family: ecp5` (rules/ecp5.yaml). t2.fpga_pins
skips ("no fpga entry names an xdc or lpf file"): butterstick-hardware publishes no LPF at the
pinned commit, and an LPF is not written by hand here. With the owner's gateware LPF and the
Lattice ECP5UM5G-85 pinout CSV (user data, D-096) set as `lpf:` and `pinout:`, the check runs.
T2 findings are unchanged (0 t2.fpga_pins rows).

phase-25/01 (D-129): rank 1 is measured U4 to U12 (`endpoints: {"*_R1": [U4, U12], "*": [U4, U11]}`)
with the pack's item 9.10 and 9.11 limits: 22 new findings, all true by the rule. The triage key
is rule + net, so a shared address net's row covers both ranks; its reason gives both values.

phase-25/03 (D-131): t1.skew's note gives the branch delay on the 22 address/command nets that
run to both ranks: U12 minus U11 is +82.8 to +123.3 ps (largest
A7 +123.3, BA1 +101.8, A10 +99.9). No limit is set (none cited), so it is reported, not judged.

