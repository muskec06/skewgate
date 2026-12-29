# skewgate progress report — 2026-12-29 — phase 75 phase end

Raw data: `python3 scripts/progress.py`, evals/phase75_gate.json, CHANGELOG.md.

## Summary
Phase 75 (The memory's data rate) passed its gate. skewgate judged every AMD memory by the limits for the highest rate. With `data_rate` it takes the
limits of AMD's tables for the rate in use, for four packs. Without it nothing changes but a line at the head that says how many findings the rate could
change. On the pilot board that is every skew finding: 76 delay findings at 1600 Mb/s are 7 at 1333 and 6 at 1066.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 75/01 to 75/04 | 4efac47, d28937b, 7fdf120, e4fa59e | the tables, init and the head of the report, version 0.31.0 (interim report) |
| 75/05 phase75-gate | 59ee432 | gate PASS |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 1440 fast + 45 kicad, green | 1395 fast + 45 kicad | green |
| Numbers of the tables, read a second time from the PDFs, that differ | 0 of 556, 79 dashes refused | - | 0 |
| Limits missed or wrong with nets 0.2 ps to either side | 0 of 348 | - | 0 |
| Repo boards with other findings than 0.30.0 | 0 of 9 | 0 of 9, D-310 aside | 0 |
| Public files with other tier 1 findings than 0.30.0 | 0 of 247 (21 not usable) | 3 of 247 | 0 |
| T1 / T2 wall, reference board, in the gate | 3.2 s / 10.9 s | 2.9 s / 8.3 s | < 10 s / < 300 s |
| Gates 5, 8-74, wall time, fresh container | 24.6 min | 14.7 min | < 30 min |

## New decisions
- D-313: the rate is given, never assumed; D-314: DDR3L tables for the Zynq-7000 PS; D-315: the line at the head, findings stay errors

## Risks and open points
- Nobody outside has judged a finding. A draft letter to the pilot board's designers waits for the owner.
- LPDDR4 and the other makers' packs have one set of limits; no table was found in the guides that were read.
- The chain of gates takes 15 to 30 min depending on the machine; the limit is 30.

## Next
- Needed from the user: may the letter go out; or another pilot, another phase from the list in STATUS, a stop.
