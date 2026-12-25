# Triage — antmicro/artix-dc-scm (b9856f7)

Run: `bash scripts/fetch_boards.sh`, then `uv run skewgate check boards/artix-dc-scm/artix-dc-scm.kicad_pcb --tier 2
--constraints boards/artix-dc-scm/constraints.yaml`. Board: 8 copper layers, 701 nets, 12,682 segments, 1,558 vias.
Times (wall, this container): T1 5.5 s (budget 10 s), T2 9.5 s (budget 5 min). Load is about 3.8 s of each run.

## First run (packs only) → fixed in skewgate (false alarms)
| Finding | Verdict | Fix |
| --- | --- | --- |
| 14 × t1.open_net (VCC3V3 32 islands, JTAG_*, GND, RGMII_TXD1, VCC1V2, ...) | false alarm | Tracks that cross a pad without ending in it, track ends whose copper overlaps, and overlapping same-net zones now connect (D-036; test_connectivity.py). Result: 0 open. |
| length tool crash on DDR3_DM0 | bug | T-junction split nodes carry the track layer (test_length_delay.py). |
| t1.skew on ROT_QSPI_DQ0..3 in DQ_lane0 | false alarm | `prefixes: {ddr3: DDR3_}` limits pack derivation (D-037; test_packs.py). |
| t1.skew on ESPI/QSPI/SPI *_CS_N in ADDR_CMD | false alarm | same prefix filter. |
| ADDR_CMD had no CK reference | rule gap | ddr3 pack accepts CLK and RAS/CAS/WE/CS without _N; `relative_to` takes alternatives. |
| ADDR/CLK nets measured as routed totals (VTT termination tails included) | false alarm | `endpoints: {"*": [U14, U7]}` measures FPGA to DRAM (D-037). |
| DDR3_CS -170 ps | false alarm | DDR3_CS has no FPGA pin (strapped by R184); now left out with a note. |

## Final run: 65 findings (with pkg_delays.csv, D-096; 62 before D-147, 63 before D-277)
| Finding | Count | Verdict | Reason |
| --- | --- | --- | --- |
| t1.skew DQ/DM vs DQS (lanes 0, 1), with Vivado package delays | 16 | true | 6.7–45.4 ps against the ±5 ps limit. The package delay does not offset the board lengths (DQ3: longest trace 31.8 mm and 108 ps package, 40 ps over DQS0), so the earlier "compensated package" guess is wrong (D-096). |
| t1.skew DDR3_DQ15 vs DQS1 | 1 | undecided | 5.1 ps against ±5 ps. The outer-layer speed does not matter: DQ15 and DQS1 both have 1.31 mm on F.Cu, so 5.1 to 5.3 ps with any mask. The Vivado min/max range of the two pins alone is about ±1 ps, more than the 0.1 ps over; new since the length fix of D-147, looked at again in phase-29/03. |
| t1.skew ADDR/CMD vs CLK, with Vivado package delays | 18 | true | 26.7–84.3 ps short of CLK against ±25 ps. |
| t1.pair_skew DDR3_CLK P−N 19.5 ps, DDR3_DQS0 P−N 3.4 ps | 2 | true | Board P/N difference plus the package P/N difference, against 2 ps. |
| t2.reference_plane over the filled copper (phase-43/02, D-204): 23 errors, 11 warnings | 34 | true | 25 on B.Cu as before (next row), RAS longest with 4.33 mm; 9 data nets pass the edge of another via's clearance hole, 0.18 to 0.38 mm. |
| of these on B.Cu (25 DDR3 nets) | 25 | true (by rule) | B.Cu tails to the VTT resistors run over the VTT/VCC3V3 areas of In6, not GND. Owner: allow VTT as reference for termination tails? |
| t1.short D2.11 with D2.4, D2.12 with D2.3 (phase-65/01, D-277) | 2 | true | Tracks run through the unused channels of D2 and join pads of two net names; KiCad's shorting_items names the same two. |
| t2.layer_role VCC3V3 3.55 mm on In1.Cu (GND plane) | 1 | true | A real track on the plane layer; may be an intended escape (set `max_escape`). |

## Rule gaps for the owner
- Package delay: supported since 02b (`fpga.package_delays`, Vivado `write_csv` or pin,min,max CSV). The public
  xc7a100tfgg484pkg.txt has no delay columns; AMD gives per-pin delays only through Vivado (UG899, Package Trace
  Length). The owner ran Vivado 2026.1 on 2026-12-17; the file stays out of git (D-039) and the 33
  "undecided" rows became 36 true findings (D-096). DRAM-side package delay is still not included.
- t2.crosstalk with K = 1 gave 7–49 % for 0.1 mm gaps, far above typical field-solver values: off for this board
  until K is calibrated (D-038). This is a screen limit, not a board fault.
- Screen values in constraints.yaml (`max_stub` 1 mm, reference GND) are triage choices, `verified: false`.

## Seeded faults (step 03; `uv run skewgate eval ... --seeds 2`, evals/seeded_artix-dc-scm.json, about 1 min)
| Fault | Seeded | Hit | Extra findings | Note |
| --- | --- | --- | --- | --- |
| lengthen (+10 mm detour) | 2 | 2 | 0 | |
| cut (segment removed) | 2 | 2 | 0 | |
| plane_gap (1 mm slot in GND under a DDR3 net) | 2 | 2 | 26 | other DDR3 nets crossing the slot: true findings of the seeded board |
| via_stub (blind via made through, stub 1.10 mm) | 2 | 2 | 0 | |
| squeeze (0.05 mm edge gap) | 2 | 0 | 0 | rule gap: no spacing rule in this board's constraints (t1.parallel_spacing skipped), crosstalk off (D-038) |
| xdc_swap | 0 | — | — | no XDC for this board |
