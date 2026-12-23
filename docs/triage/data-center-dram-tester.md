# Triage: antmicro/data-center-dram-tester (phase-5/04)

Board: Kintex-7 XC7K160T-FFG676 (U15) to a DDR4 RDIMM slot (U14), 12 copper layers,
KiCad 7 file (version 20221018), commit e7c85eb. Constraints: boards/data-center-dram-tester/constraints.yaml
(ddr4 pack, unverified UG583 limits; triage screens marked as such). Machine-readable: data-center-dram-tester.yaml.

Run times (this container, no kicad-cli, no openEMS): T1 6.5 s, T1+T2 30 s, T1-T3 51 s
(T3 skipped: lists the five impedance sections it would solve). Budgets: 10 s, 5 min, hours.

Package delay: the board stores die lengths on 459 of 676 FPGA pads (all DDR4 pins). With
`die_length_ps_per_mm: 6.5` (substrate er 3.8 assumed, D-045) the 17 P/N pair-skew findings of the
plain run disappear: the designer matched total length including the die. Sweep 5.5 / 6.5 / 7.5 ps/mm:
74 / 44 / 43 skew findings; at 5.5 and 7.5 pair findings return (up to 2.7 ps), so 6.5 is the most
consistent with the routing. A Vivado package delay file would replace the assumption.

| Rule | Count | Verdict | Why |
| --- | --- | --- | --- |
| t1.skew DQ_lane0-3, CB_lane | 39 | true | each DQS is 1.06 mm (about 7 ps) shorter than its DQ nets in total length; uniform per lane, looks intended; above the 5 ps unverified limit |
| t1.skew ADDR_CMD | 5 | true | all ADDR_CMD nets match CK0 in total length (60.585 mm) but BA0, ~{ACT}, ~{CS0}, ~{CS3}, ODT1 run on In5.Cu with a different microstrip share: 19-23 ps by delay (24-29 ps before D-167) |
| t2.via_stub CKE0, ODT0 | 2 | true | F.Cu-B.Cu through via used to In2.Cu: 1.43 mm stub against the 1 mm triage screen (not a vendor limit; no backdrill data) |
| t2.layer_role 3V3_SYS | 1 | true | 21.9 mm of 3V3_SYS track on In3.Cu, a GND plane layer by its zones |
| t1.open_net 1V0_SYS | 1 | false | fixed in phase-8/03: via on the In2.Cu zone edge was not joined; KiCad DRC: 0 unconnected |
| t3.field_solve CB3, CB7, CK0_N, CK0_P, CK1_N | 5 | true | 0.1 mm F.Cu breakout sections (CB under U15, CK in the U14 DIMM socket field): solved Z0 about 56 ohm vs the 50 ohm breakout target since phase-9/02 (was 40 ohm); about 4 ps |
| t3.field_solve DQS17 pair | 1 | true | In7.Cu 2.5 mm run in the U14 pin field at the main-route geometry (w 0.166, gap 0.22): solved Zdiff 70 ohm vs the 86 ohm breakout target; meets 76 ohm +/-10 % of the main route. Since phase-11/01 the T3 budget takes one pair section, so CK1_N is no longer solved |
| t3.field_solve via_stub CKE0, ODT0 | 0 | - | Since phase-11/02 one T3 slot solves a stub: 1.43 mm In2.Cu-B.Cu stubs (eps_r 4.2) resonate at 25.6 GHz, above 2 x f_max = 10 GHz; no finding. The impedance slots drop to 3 (CB3, CB7, CK0_N or CK0_P by score) |

Notes
- DDR4 names use KiCad overbars and alternate names (`~{CS0}`, `A10\AP`, `CKE1\NC`); rules/ddr4.yaml accepts them.
- x4 RDIMM: lanes are checked against DQS<n> only; DQS<n+9> (upper nibble strobe) only gets its pair check (D-044).
- The RDIMM register re-drives address/command, so ADDR_CMD is measured FPGA to slot only.
- Lanes 4-7 pass: there DQS and DQ match in total length.

## CK to DQS (2026-12-21, phase-27/02, D-142)
The ddr4 pack now checks CK0 minus DQS delay (t1.clock_lag), -149 to +1796 ps (UG583 Table 26,
component window). Lanes 0, 1, 6, 7, 9, 10, 15 and 16 measure -168 to -236 ps FPGA to slot: 16
findings (P and N), triaged true. They also miss the DIMM window of UG583 Table 43 (+/-150 ps,
device to DIMM, p. 68). The other 10 lanes measure -48 to -107 ps.

## DIMM topology (2026-12-22, phase-28/02, D-146)
The board is now judged with `topology: {ddr4: dimm}`: CK to DQS +/-150 ps, FPGA to socket (UG583
Table 43, p. 68), instead of the component window. The same 16 findings remain (re-triaged true) and
nothing else changes: data +/-10 ps, address +/-8 ps and pairs 2 ps are equal in both table sets.
Not swapped: impedance. UG583 Table 38 (p. 66) gives DQS 66 ohm differential on DIMM boards; the pack
still judges against the component 76 ohm. UG583 covers UltraScale; the board's FPGA is a Kintex-7.

## Pack correction (2026-12-09, D-061)
The ddr4 pack now follows UG583 v1.29 verbatim: data to DQS +/-10 ps (was 5), pairs 2 ps (was 1),
impedance 39 / 76 ohm (was 40 / 80). The 39 DQ/CB lane findings measured between 5 and 10 ps are
no longer raised; their entries stay in the yaml as history. No new finding appeared (T1+T2).
