# skewgate progress report — 2026-12-23 — phase 32 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase32_gate.json.

## Summary
Phase 32 (crosstalk along the route) passed its gate. The screen and the tier-3 solve now add coupled noise up piece
by piece. The solved figures fell where a short neck used to count for the whole length. The screen stays off on the
committed boards: no DDR noise limit could be cited, and it flags 96 of 172 trial nets that solve under 5 %.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 32/01 piecewise-screen | 2c1196c | each piece at its own gap, summed over one rise time of arrival |
| 32/02 piecewise-solve | 5715562 | the same sum with solved coupling; trial of 172 nets on four boards |
| 32/03 emit-with-board | bde0c4c | pack limits in the emitted rules; ps rules found to need a tuning profile |
| 32/04 phase32-gate | 88caa3e | gate PASS; phase 33 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 510 fast + 12 kicad (2 skip) + 5 slow/package, all green | 491 fast + 14 | green |
| T1 wall, reference board / with a mask range | 6.4 s / 6.5 s | 6.0 s / 7.1 s | < 10 s |
| T2 wall, reference board | 10.0 s | 18.2 s | < 300 s |
| Own T2 findings on six boards | 195: 167 true, 28 undecided | 195: 167 / 28 | none open |
| Nets over a 5 % trial limit, solve | artix 8, butterstick 18, tester 5, zynq 13 | 15 / 18 / 13 / 48 | recorded |
| Gate trial on artix-dc-scm, screen / solve | 18 / 8 of 18 nets | - | screen >= solve |

## New decisions
- D-160, D-161 noise along the route; D-162 KiCad rules in ps; D-163 phase 33.

## Risks and open points
- Emitted KiCad rules in ps do nothing without a tuning profile; two kicad tests skip with KiCad 9 → 33/01, 33/02.
- Nets with three pads (butterstick DQ) still count all pieces as if in one place.

## Next
- 33/01 KiCad 10; 33/02 tuning profiles; 33/03 skew rules; 33/04 gate. Needed from the user: nothing.
