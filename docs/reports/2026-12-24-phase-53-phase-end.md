# skewgate progress report — 2026-12-24 — phase 53 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase53_gate.json, docs/triage/polarfire-som.md.

## Summary
Phase 53 (PolarFire and an LPDDR4 board) passed its gate. LPDDR4 on PolarFire is checked against Microchip's own limits, and a public
LPDDR4 board is part of every gate run. It showed one false kind of finding, 34 open nets, which is fixed.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 53/01 polarfire-pack | a84d159 | limits from the memory controller guide, rev. H; packs can share lane rules |
| 53/02 polarfire-board | 96156fc | antmicro/polarfire-som fetched; only the named files are downloaded |
| 53/03 triage | 101391e | a via on the end of a long pad joins it; no own finding left |
| 53/04 phase53-gate | 0e343ee | gate PASS; phase 54 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 870 fast + 40 kicad, green | 847 fast + 40 kicad | green |
| polarfire-som, own findings with AMD's / Microchip's limits | 58 / 0 | - | none false |
| Its groups found again with meaningless net names | 11 of 11 | - | all |
| Seeded faults on it found | 2 of 2 | - | all |
| T1 / T2 wall, reference board | 6.1 s / 11.3 s | 7.3 s / 11.5 s | < 10 s / < 300 s |
| Own findings of a tier 2 run, nine boards | 461 true, 31 undecided, 0 false | 0 false | none false |
| Gates 5, 8-52, wall time | 28.4 min | 27.8 min | < 30 min |

## New decisions
- D-239 phase 53; D-240 polarfire-lpddr4 pack, `derive_from`; D-241 vias beside long pads; D-242 phase 54.

## Risks and open points
- Of the 58 findings with AMD's limits, 24 came from judging by another maker's numbers with die lengths left out, 34 were false open
  nets. On boards with other controllers init still writes AMD's limits, with a note.
- The guide was read in its web edition; no PDF of revision H was at hand. It leaves 40 or 50 ohm open, so the impedance band is wide.
- DDR3 and DDR4 on PolarFire still get AMD's limits and a note. The gate chain has 1.6 min left to its limit.

## Next
- 54/01 PolarFire DDR3 and DDR4; 54/02 gate time; 54/03 release 0.12.0; 54/04 gate. Needed from the user: nothing.
