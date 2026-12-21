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

## Screen (phase-27/01c, D-140)

Run: `uv run skewgate check boards/zynq7035-som/XC7Z035.kicad_pcb --tier 2 --constraints boards/zynq7035-som/constraints.yaml`
Constraints: hand-made in 01c, `constraints init` output since 01d (D-141; 23 groups, same 14
findings), per DRAM (PL: UG586 values as in rules/ddr3.yaml; PS: UG933
v1.13.1 Table 5-9, p. 65, +/-10 ps including package delay, and CK not shorter than DQS per
lane). Package delay: the board's own KiCad 10 pad `die_delay` on U1 (236 pads, D-140); without
it the run gave 94 findings, with it 14. Machine-readable verdicts: zynq7035-som.yaml.

| Finding | Count | Verdict | Reason |
| --- | --- | --- | --- |
| t1.skew PS address/control vs CK (U9, U10) | 10 | undecided | +0.3 to +3.8 ps over +/-10 ps; below the model-vs-KiCad spread |
| t1.skew PL_DQ_lane1 vs DQS1 (U12) | 3 | undecided | +0.7 to +1.6 ps over +/-5 ps; same |
| t1.open_net +1V5_DDR_2 (C259.1) | 1 | undecided | no track or zone outline reaches it in our model; KiCad DRC not run |

Model check: skewgate's delay of the 104 trunk segments (S0/S1, with U1 die_delay) against the
designer's KiCad readings in the source repo (som/docs/ddr_rules/ segment CSV, "current_ps"):
-2.5 ps mean, 4.2 ps s.d. (-18.3 to +13.8 ps; the CSV says readings may predate the last routing).
Every finding exceeds its limit by less than that spread, so none is called true or false here.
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
