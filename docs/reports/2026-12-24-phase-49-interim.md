# skewgate progress report — 2026-12-24 — phase 49 interim

At most 40 lines. Raw data: `python3 scripts/progress.py` and docs/triage/blind-runs.md.

## Summary
Sixteen boards that nobody had run through skewgate were run as they are. No crash, but on the first seven init found no strobe at
all. Three fixes helped those boards; on the boards of the second round they helped little. The next step reads the memory's
balls instead of net names.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 49/01 first-round | ffb9019 | seven boards, five problems |
| 49/02a pair-names | 178fe69 | DQS_P0 and DQS0P are pairs |
| 49/02b bus-names | 68eeebe | buses without `_`, D<n> data, lettered strobes |
| 49/02c old-files | afd94bd | the report says what a run lacked |
| 49/03 second-round | db9f004 | nine boards more, counted against the DRAM's balls |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 759 fast | 731 | green |
| First-round boards: strobes / commands found | 14 of 16 / 101 of 128 | 0 / 24 | all |
| Second-round boards: strobes / commands found | 10 of 14 / 96 of 124 | 10 / 73 | all |
| Boards here: init output and own findings of tier 2 | unchanged on 8 of 8 | - | unchanged |
| T1 / T2 wall, reference board | not measured in this period | 7.4 s / 10.3 s | < 10 s / < 300 s |

## New decisions
- D-224 pair names; D-225 bus names.

## Risks and open points
- A net name can point to the wrong byte (OrangeCrab): 49/02b made that board's lanes wrong instead of missing → 49/03b.
- For controllers of other makers no pack has limits; init says so since 49/02c.

## Next
- 49/03b lanes from the memory's balls; 49/04 gate. Needed from the user: nothing.
