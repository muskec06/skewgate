# skewgate progress report — 2026-12-20 — phase 26 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase26_gate.json.

## Summary
Phase 26 (Fly-by) passed its gate. A synthetic fly-by board (FPGA + 4 DRAMs) is in the repo;
`constraints init` writes one address/command and CK group per DRAM with endpoints to it; the new
t1.clock_lag checks CK minus DQS at each DRAM against UG586's 0 to 1600 ps window. Both seeded
faults are found and triaged true.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 26/01 flyby-fixture | a1ad162 | generated 4-layer board, 4 DRAMs, long stub and DQS outlier seeded |
| 26/02 per-device-endpoints | ad68f7b | init `*_D1`-`*_D3` groups and lane endpoints; U4 stub flagged |
| 26/03 ck-to-dqs | fa71434 | t1.clock_lag (UG586 p. 178); U5 DQS3 flagged, ecp5-ddr3 note only |
| 26/04 phase26-gate | see STATUS | gate PASS; gates 5 and 8-25 rerun and fresh; phase 27 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 381 fast + 13 slow/kicad/package green | 373 + 12 | green |
| flyby-fixture own findings | 3 (A2 stub at U4; DQS3 P/N lag at U5), all true | none | seeded only |
| CK minus DQS, fixture U2-U5 | +37.2 / +37.2 / +37.2 / -32.0 ps, window 0 to 1600 ps | not measured | cited window |
| CK minus DQS, artix-dc-scm | +17.3 / +34.1 ps (no finding) | not measured | cited window |
| CK0 minus DQS, butterstick U11 | -28.9 to -13.3 ps (no cited limit, reported) | not measured | report |
| butterstick T2 findings | 384 (unchanged) | 384 | all triaged |

## New decisions
- D-133: own fly-by fixture board, generated and committed.
- D-134: init per-device groups and lane endpoints on a fly-by bus.
- D-135: group `clock` + lag window (t1.clock_lag); ddr3 judged, ecp5-ddr3 note only.
- D-136: phase 27 = fly-by II. D-137: fixture guesses verified against its script (gate 8).

## Risks and open points
- Fly-by is proven on a synthetic board only → 27/01 looks for a public board with a license.
- butterstick CK0 reaches U11 before its DQS pairs → owner checks against the Lattice DDR3 IP notes.

## Next
- 27/01 public fly-by board; 27/02 ddr4 CK-to-DQS; 27/03 per-device summary; 27/04 gate. Needed from the user: nothing.
