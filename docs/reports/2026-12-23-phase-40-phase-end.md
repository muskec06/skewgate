# skewgate progress report — 2026-12-23 — phase 40 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase40_gate.json.

## Summary
Phase 40 (solved on every change) passed its gate. Impedance of every trace and pair is now solved in tier 2, and
outer-layer crosstalk is solved under the solder mask. The mask raises coupling by 4 to 29 %, more than the margin of the
earlier bound table, so 0.7.0 and before read outer-layer crosstalk too low; version 0.8.0 follows in 41/03.
Gates 17 and 26 failed first: they counted commands of the review guide and findings of the fly-by fixture. Both scripts
were corrected and the chain was resumed there; every gate passed on one code state.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 40/01 impedance-in-tier-2 | 280a2d5 | new rule t2.impedance; tier 3 keeps via stubs and openEMS |
| 40/02 crosstalk-under-mask | 389c351 | solved under the mask; bound table covers it |
| 40/03 triage-upkeep | 69bd9f0 | rows retired with a reason, or renamed |
| 40/04 phase40-gate | 5940cf4 | gate PASS; phase 41 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 629 fast + 39 kicad | 622 fast + 39 kicad | green |
| T1 wall, reference board | 5.0 s | 4.8 s | < 10 s |
| T2 wall, reference board | 7.8 s | 9.2 s | < 300 s |
| Impedance in tier 2, slowest board | 2.8 s | in tier 3 | < 10 s |
| Bound table, 3,000 random points, bare and masked | 85 % of the bound at worst | 107 % with the old table | <= 100 % |
| Crosstalk trial, five boards, 244 victims | 76 over 5 % solved | 76 | - |
| Own findings of a tier 2 run, seven boards | 259: 228 true, 31 undecided | 217 before impedance moved | none open |
| Boards whose run matches its triage | 7 of 7 (40 rows retired) | 6 of 7 | all |
| Gate reruns (5, 8-40), run times added up | 24 min | 25 min | < 45 min |

## New decisions
- D-192 impedance in tier 2; D-193 crosstalk under mask; D-194 retired rows; D-195 phase 41.

## Risks and open points
- A user's triage file needs `t2.impedance` in place of `t3.field_solve` on impedance rows (CHANGELOG).
- Outer strips over a strip on the next layer (broadside) are still solved without mask.

## Next
- 41/01 impedance over tolerance; 41/02 crosstalk ranking; 41/03 version 0.8.0; 41/04 gate. From the user: nothing.
