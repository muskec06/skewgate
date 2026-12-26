# skewgate progress report — 2026-12-26 — phase 68 interim

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/gate_runs.json.

## Summary
The slowest checks take less time on large files and find the same. The gate chain is 5 minutes shorter, so new gates fit under its limit
of 30 min. Version 0.24.0 is numbered. Reading a file now takes longer than any check.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 68/01 joins-faster | 799785d | which copper touches: a quarter of the time |
| 68/02 slowest-checks | 6ee5ea8 | t1.short about half the time on the largest files |
| 68/03 shorter-gate-chain | a0270ba | shared parts run once, boards are read only when needed |
| 68/04 release-0240 | 6b6dc39 | version 0.24.0, not published (D-093) |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 1136 fast + 43 kicad, green | 1126 fast + 43 kicad | green |
| Reports of 247 board files against the code of 0.23.0 | all the same (20 not readable by both) | - | the same |
| t1.open_net / t1.short, sum over these files | 93 s / 67 s | 127 s / 90 s | less |
| t1.open_net, plane of 290,000 corners | 3 s | 25 s | less |
| Gates 5 and 8-67, wall time | 21.8 min; 24.8 min with openEMS solved again | 27.1 min | < 24 min |
| T1 / T2 wall, reference board | 5.8 s / 10.8 s | 4.9 s / 8.8 s | < 10 s / < 300 s |

## New decisions
- D-287 joins in blocks; D-288 pairs of parts once; D-289 what a stored gate result depends on.

## Risks and open points
- The gate chain misses 24 min (24.8) when a file of the openEMS solver changed; the limit of 30 min holds.
- Times differ by some 10 to 20 % from run to run: the reference board did not get faster, t1.stale_fill not in general.
- Reading took 214 of 463 s of the comparison above → candidate for phase 69.

## Next
- 68/05 gate, phase report and the plan of phase 69. Needed from the user: nothing.
