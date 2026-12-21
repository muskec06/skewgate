# Triage — zynq7035-som (public DDR3L fly-by board, phase 27)

Board: https://github.com/yangbrea/zynq7035-hardware `som/XC7Z035.kicad_pcb` at 793bfe36
(CERN-OHL-W-2.0; fetched by scripts/fetch_boards.sh, not committed; boards/README.md).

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

## What skewgate sees today (before 01b)

`constraints init` takes the PL bus only (one prefix), writes endpoints U1 to U12, and lists 135
PL nets (`A0_S0` ...) as fitting no ddr3 pattern: the split nets hide the fly-by. A T2 run with
that file gives 14 t1.skew errors on DQ lanes 0-1 (+15 to +18 ps vs 5 ps, package delay not
included) and leaves lanes 2-3 "not measured" (they run to U13). Not triaged: 01c triages the
run with per-device constraints. kicad-cli 9 cannot load the KiCad 10 file (DRC not run).

Since 01b (D-139) the tap net reaching each DRAM is measured from U1 through the ties (PS_DDR_A0:
U10 41.6 mm via NT1001, U9 56.9 mm via NT1001+NT1002). Next: 01c writes the board's constraints (both buses, per DRAM)
and triages the T2 run.
