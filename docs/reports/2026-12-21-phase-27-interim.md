# skewgate progress report — 2026-12-21 — phase 27 interim

At most 40 lines. Raw data: `python3 scripts/progress.py`.

## Summary
Fly-by screening now runs on a real public board: zynq7035-som (XC7Z035, four DDR3L on a PS and a
PL fly-by bus, CERN-OHL-W-2.0). Its trunks are cut by 108 net ties, so delay is now measured through
tie chains, the board's KiCad 10 pad die_delay is used as package delay, and `constraints init`
writes per-DRAM groups for both buses (PS from UG933, PL from UG586).

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 27/01a public-flyby-board | 268b7b2 | board found and fetched; search record; step split |
| 27/01b net-tie-chains | 0939c57 | delay through KiCad net_tie_pad_groups chains |
| 27/01c flyby-board-screen | 97fec3d | die_delay read; 22 per-DRAM groups; 94 -> 14 findings, all triaged |
| 27/01d init-tie-chains | see STATUS | zynq-ps-ddr3 pack; init writes the board file (compare: 0 differences) |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 388 fast + 13 slow/kicad/package green | 381 + 13 | green |
| zynq7035-som findings | 14 (13 t1.skew, 1 t1.open_net), all undecided | not screened | all triaged |
| Excess over limit | +0.3 to +3.8 ps | | |
| Model vs designer KiCad delay, 104 trunk segments | -2.5 ps mean, 4.2 ps s.d. | | |
| CK minus DQS, zynq | PS +182.8..+292.8, PL +153.4..+310.5 ps | | in window |
| Other boards' findings | unchanged (DDR4 tester 231) | | unchanged |

## New decisions
- D-138: public fly-by board zynq7035-som; step 01 split.
- D-139: delay through net-tie chains.
- D-140: KiCad 10 pad die_delay as package delay; hand-made per-DRAM constraints.
- D-141: zynq-ps-ddr3 pack and init for several buses / tie-cut trunks.

## Risks and open points
- Every zynq finding is within the model-vs-KiCad spread → re-measure in KiCad 10 (owner/designer).
- kicad-cli 9 here cannot load KiCad 10 files → KiCad DRC not run on this board.

## Next
- 27/02 ddr4 CK-to-DQS; 27/03 per-device summary; 27/04 gate. Needed from the user: nothing.
