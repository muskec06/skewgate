# skewgate progress report — 2026-12-23 — phase 39 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase39_gate.json.

## Summary
Phase 39 (every section solved) passed its gate; version 0.7.0. Lifting the budget of five sections showed that the 2D
solve behind inner layers, pairs and crosstalk rounded dimensions to grid cells and read outer-layer crosstalk too low
at wide gaps. Both are fixed and checked against two independent references. Releases 0.6.0 and before have the error.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 39/01 solve-every-section | c0be29f | no budget, one finding per cross-section, corrected grid |
| 39/02 pair-impedance-under-mask | f210274 | outer pairs with the stackup's solder mask |
| 39/03 release-0-7 | a19b13d | version 0.7.0 |
| 39/04 phase39-gate | 3d192aa | gate PASS; phase 40 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 622 fast + 39 kicad | 602 fast + 39 kicad | green |
| T1 wall, reference board | 4.8 s | 4.8 s | < 10 s |
| T2 wall, reference board | 9.2 s | 9.3 s | < 300 s |
| Sections solved, seven boards | 75 of 75 distinct (reference 9 of 9) | reference 5 of 51 nets | all |
| Pair Zdiff against the second solver, 40 random pairs | within 0.41 % | up to 5.9 % (24 pairs) | < 1 % |
| Outer-layer crosstalk coefficient, 24 random pairs | within 3 % | up to 43 % low | - |
| Own T3 findings, four boards | 42: 41 true, 1 undecided | not all triaged | none open |
| Own T2 findings, seven boards | 217: 187 true, 30 undecided | same | none open |
| Gate reruns (5, 8-39) | 25 min | 23 min | < 45 min |

## New decisions
- D-188 every section; D-189 grid of the 2D solve; D-190 pairs under mask; D-191 phase 40.

## Risks and open points
- Subjects of T3 impedance findings changed: a user's own triage file needs its T3 rows written again.
- Artix and the DDR4 tester give no usable mask data; their outer-layer impedance is solved without mask and reads high.

## Next
- 40/01 impedance in tier 2; 40/02 crosstalk under mask; 40/03 triage upkeep; 40/04 gate. From the user: nothing.
