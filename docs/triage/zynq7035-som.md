# Triage — zynq7035-som (public DDR3L fly-by board, phase 27)

Board: https://github.com/yangbrea/zynq7035-hardware `som/XC7Z035.kicad_pcb` at 793bfe36
(CERN-OHL-W-2.0; fetched by scripts/fetch_boards.sh, not committed; boards/README.md).

## Since phase-29/02 (solved outer-layer speeds, D-151)

37 findings: 6 true, 31 undecided (zynq7035-som.yaml). DQ8, DQ12 (PL) and A10_TAP1 (PS) are within the
limit now. 26 PS address/command findings are new: CK runs on B.Cu, on average 5.74 ps/mm to the
first tie and 5.72 after it (closed form 5.94, designer's profile 5.97), so it arrives 9 to 14 ps
earlier against its address nets. With the designer's speeds these nets are within +/-10 ps; the speed of
the CK pair alone decides them. Judged in phase-29/03.

## Search for a public fly-by board (phase-27/01a, 2026-12-20)

| Candidate | License | Result |
| --- | --- | --- |
| antmicro/kintex-410t-devboard (aeacd840) | Apache-2.0 | rejected: one x8 DDR3L (DQ0-7, one DQS), no fly-by |
| ranzbak/qmtech_minimig | - | rejected: carrier only; the core board has one DDR3 |
| antmicro/sdi-mipi-video-converter-hw | Apache-2.0 | rejected: one x16 DDR3L |
| emard/ulx3s | - | rejected: SDRAM, not DDR3 |
| juliancoy/zynqPCB | MIT (per search, not checked) | not opened: zynq7035-som fits first |
| yangbrea/zynq7035-hardware `som/` | CERN-OHL-W-2.0 | taken: four x16 DDR3L on two fly-by buses |

## What the board holds

- U1 XC7Z035; PS bus: U10 (lanes 2-3) then U9 (lanes 0-1); PL bus: U12 (lanes 0-1) then U13
  (lanes 2-3); termination RN*/R41/R42 at the end of each trunk.
- Address/command and CK are split into segment nets by net-tie footprints: `<net>_S0` (U1 to
  tie 1), `_TAP0` (tie 1 to first DRAM), `_S1` (tie 1 to tie 2), `_TAP1` (tie 2 to second DRAM),
  `_TERM` (tie 2 to termination); 108 ties NT1001-NT1052 (PS) and NT2001-NT2052 (PL).

## Screen (phase-27/01c, D-140)

Run: `uv run skewgate check boards/zynq7035-som/XC7Z035.kicad_pcb --tier 2 --constraints boards/zynq7035-som/constraints.yaml`
Constraints: hand-made in 01c, `constraints init` output since 01d (D-141; 23 groups, same 14
findings then), per DRAM (PL: UG586 values as in rules/ddr3.yaml; PS: UG933
v1.13.1 Table 5-9, p. 65, +/-10 ps including package delay, and CK not shorter than DQS per
lane). Package delay: the board's own KiCad 10 pad `die_delay` on U1 (236 pads, D-140); without
it the run gave 94 findings, with it 14. Machine-readable verdicts: zynq7035-som.yaml.

| Finding | Count | Verdict | Reason |
| --- | --- | --- | --- |
| t1.skew PS CAS_B (U9, U10), CS_B, ODT, WE_B (U10), RAS_B (U9) vs CK | 6 | true | 12.3 to 13.8 ps vs +/-10 ps; over the limit with all three layer speeds below |
| t1.skew PS BA2 (U9, U10), ODT (U9), RAS_B (U10) vs CK | 4 | undecided | 10.3 to 11.4 ps; within the limit with the designer's speeds, over it with the solved ones |
| t1.skew PS A10 (U9) vs CK | 1 | undecided | 12.1 ps short; within the limit with the designer's and the solved speeds |
| t1.skew PL DQ8, DQ12 vs DQS1 (U12) | 2 | undecided | 5.8, 5.9 ps vs +/-5 ps; same as A10 |
| t1.open_net +1V5_DDR_2 (C111.1) | 1 | undecided | no track; the net's via overlaps the pad edge by a nominal 0.003 mm. The phase-27 note named C259.1 by mistake; that pad is connected |

## Where the spread came from (phase-28/03, D-147)

Our delay of the 104 trunk segments (S0/S1, U1 die_delay included) minus the designer's KiCad readings
(source repo som/docs/ddr_rules/ segment CSV, "current_ps"):

| Our model | Mean | S.d. | Within 0.3 ps |
| --- | --- | --- | --- |
| before | -2.5 ps | 4.2 ps | - |
| length fix (overlapping tuning arcs were shortcuts, up to 7.5 ps on one net) | -2.2 ps | 4.2 ps | - |
| length fix and the designer's layer speeds | -0.1 ps | 2.6 ps | 88 of 104 |

- Outer-layer speed is the rest: the board's KiCad 10 tuning profiles use 6.188 ps/mm (DQ, address) and 5.971
  (pairs) on F.Cu/B.Cu; ours are 6.008 and 5.939 (Hammerstad, no solder mask). Inner layers agree (6.836).
- Of the 16 segments still off, WE_B S0/S1 (-13.9/+13.8) cancel out and A2_S1 (-15.2) stands alone; the others are
  within 4 ps. Likely readings older than the last routing (the CSV says so); not proven.
- Check by a 2D electrostatic solve with the 0.0127 mm mask: 6.04 ps/mm for a 0.149 mm trace, about 5.70 for
  the CK pair in odd mode (0.112 mm, 0.100 mm gap). So neither set of speeds is exact for CK.
- Verdict rule: true when over the limit with our speeds, the designer's and the solved ones; else undecided.

Clock lag (CK minus DQS, ps): PS +182.8 to +292.8 (UG933: at least 0), PL +153.4 to +310.5
(UG586: 0 to 1600): no finding. All 16 address/CK chains are measured through their ties.

## What skewgate sees today (before 01b)

`constraints init` takes the PL bus only (one prefix), writes endpoints U1 to U12, and lists 135
PL nets (`A0_S0` ...) as fitting no ddr3 pattern: the split nets hide the fly-by. A T2 run with
that file gives 14 t1.skew errors on DQ lanes 0-1 (+15 to +18 ps vs 5 ps, package delay not
included) and leaves lanes 2-3 "not measured" (they run to U13). Not triaged: 01c triages the
run with per-device constraints. kicad-cli 9 cannot load the KiCad 10 file (DRC not run).

Since 01b (D-139) the tap net reaching each DRAM is measured from U1 through the ties (PS_DDR_A0:
U10 41.6 mm via NT1001, U9 56.9 mm via NT1001+NT1002). Next: 01c writes the board's constraints (both buses, per DRAM)
and triages the T2 run.
