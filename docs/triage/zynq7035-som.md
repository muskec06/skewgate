# Triage — zynq7035-som (public DDR3L fly-by board, phase 27)

Board: https://github.com/yangbrea/zynq7035-hardware `som/XC7Z035.kicad_pcb` at 793bfe36
(CERN-OHL-W-2.0; fetched by scripts/fetch_boards.sh, not committed; boards/README.md).

## Ground plane as filled (phase-43/02, D-204)

196 findings of t2.reference_plane (0 by the zone outlines before): 107 errors, 89 warnings, all true by geometry. The
clearance holes of the vias under the DRAMs and at the terminations run into each other and leave slots in GND In1, In4 and
In6, up to 5 mm long; address and data tracks cross them, PL_DDR_A12_S0 with 3.18 mm in one piece. KiCad's own plot of
In4.Cu at (95.2, 73.9) shows the slot. Smaller clearance holes for these vias would close most of them; whether the board
suffers is not something this check says.

t1.open_net over the fills finds the same single place as before (C111.1); KiCad 10 counts 0 unconnected items there, it
joins the 0.003 mm overlap. On the other four boards with fills both count 0.

## Verdicts with solved outer-layer speeds (phase-29/03, D-151, D-152)

37 findings (14 before): 10 true, 27 undecided (zynq7035-som.yaml). 26 are new, 3 gone (PL DQ8, DQ12; PS
A10_TAP1). All new ones are PS address/command against CK, limit +/-10 ps (UG933): CK runs beside its
partner on B.Cu and is 3 to 4 % faster than the closed form.

**Why the designer's tuning-profile speeds differ from ours.** Two causes, both found by solving the
profiles' own cross-sections (width, gap) with our solver:

| Profile (F.Cu/B.Cu) | Width / gap, mm | Profile, ps/mm | Ours, 0.0127 mm mask | Ours, 0.0254 mm mask |
| --- | --- | --- | --- | --- |
| DDR_SE40 | 0.1493 | 6.188 | 6.057 | 6.191 |
| 50 ohm single (STORAGE_SE50, FREE_IO_SE50) | 0.1000 | 6.129 | 5.966 | 6.130 |
| DDR_DIFF80 (CK, DQS) | 0.1273 / 0.150 | 5.971 | 5.795 | 5.976 |
| DDR_REF100 | 0.0900 / 0.300 | 6.012 | 5.837 | 6.014 |
| FREE_IO_DIFF100 | 0.0900 / 0.180 | 5.948 | 5.752 | 5.950 |

1. Mask: all five match within 0.1 % at 0.0254 mm (1 mil), eps_r 3.5. The board's stackup says 0.0127 mm
   (0.5 mil), eps_r 3.5. The two figures in the same project disagree; which one the made board has is not known.
2. CK geometry: the profile is for 0.1273 mm traces 0.150 mm apart. CK is routed 0.1121 mm wide, 0.100 mm apart on
   57 % (S0) and 85 % (S1) of its length, which is faster again (5.70 against 5.80 ps/mm at the same mask).

**Findings against the mask assumption** (t1.skew only, CK solved as routed):

| Mask, mm / eps_r | 0.0127 / 3.3 | 0.0127 / 3.5 (stackup) | 0.0254 / 3.5 (profiles) | 0.0254 / 4.3 |
| --- | --- | --- | --- | --- |
| Findings | 39 | 36 | 10 | 0 |

- True: over the limit with both mask figures of the project: CAS_B, CS_B, ODT, WE_B (U10 and U9), BA2 and RAS_B (U9);
  10.3 to 12.9 ps with the thicker mask. This holds for eps_r 3.5 as the project states it, not for 4.3.
- Undecided (26): within the limit with the thicker mask. The mask of the made board decides (fab data or a cross-section).
- The profile speeds themselves no longer count in the verdict rule: they belong to a CK geometry that is not on the board.
- The board's README reports error-free runs at 1333 MT/s (PS) and 1866 MT/s (PL). That does not contradict a
  +/-10 ps guideline exceeded by 0 to 16 ps, and it does not settle the verdicts either.

## Re-screen of the committed boards (phase-29/03)

Own checks, tier 2, code of phase 28 (3a95256) against phase 29/02:

| Board | Before | After | New | Gone | Changed value |
| --- | --- | --- | --- | --- | --- |
| zynq7035-som | 14 | 37 | 26 | 3 | 10 |
| artix-dc-scm | 63 | 63 | 0 | 0 | 0 |
| butterstick | 62 | 62 | 0 | 0 | 0 |
| data-center-dram-tester | 24 | 24 | 0 | 0 | 0 |
| flyby-fixture | 3 | 3 | 0 | 0 | 0 |
| hdi-fixture | 4 | 4 | 0 | 0 | 0 |

Only zynq7035-som gives a mask eps_r; the others keep the closed form.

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

## Screen (phase-27/01c, D-140; verdicts of phase-28/03, replaced above)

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
