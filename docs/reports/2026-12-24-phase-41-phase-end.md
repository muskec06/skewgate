# skewgate progress report — 2026-12-24 — phase 41 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase41_gate.json.

## Summary
Phase 41 (tolerance and ranking) passed its gate; version 0.8.0. An impedance finding now says whether the solder mask's
range decides it, and a board without a noise limit gets a list of its most coupled nets instead of nothing.
0.8.0 also carries the fix of phase 40: earlier versions read outer-layer crosstalk under solder mask too low.
Gate 31 failed first, on the old wording of a skip reason; its script was corrected and the chain resumed there. Some
gate times are high because other work ran on the machine.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 41/01 impedance-over-tolerance | 4c04d55 | outer sections solved at the ends of the mask's range |
| 41/02 crosstalk-ranking | 51c6f8b | five largest solved noises listed, not judged |
| 41/03 release-0-8 | d246647 | version 0.8.0 |
| 41/04 phase41-gate | 29932a0 | gate PASS; phase 42 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 631 fast + 39 kicad | 629 fast + 39 kicad | green |
| T1 wall, reference board | 4.7 s | 5.0 s | < 10 s |
| T2 wall, reference board | 8.3 s | 7.8 s | < 300 s |
| Trial mask range 0.0127 to 0.0254 mm, 37 impedance findings on three boards | 37 hold over all of it | - | - |
| Crosstalk list, five trial boards, slowest | 17.0 s, no finding | check skipped | < 60 s |
| Own findings of a tier 2 run, seven boards | 259: 228 true, 31 undecided | same | none open |
| Gate reruns (5, 8-41), run times added up | 30 min | 24 min | < 45 min |

## New decisions
- D-196 impedance over the mask's range; D-197 crosstalk list; D-198 phase 42.

## Risks and open points
- Outer strips over a strip on the next layer (broadside) are still solved without mask.

## Next
- 42/01 width and 42/02 gap that meet the limit; 42/03 one line per cause; 42/04 gate. From the user: nothing.
