# skewgate progress report — 2026-12-23 — phase-33 interim

## Summary
Limits now act inside KiCad 10: tuning profiles, delay windows and, where KiCad measures the same quantity, skew against
a strobe. Comparing both tools net by net found an error in our own length: track between two vertices inside one pad
was not counted. It is fixed; two findings that triage had called real were false alarms.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 33/01 kicad-10 | c5bbef3 | KiCad 10.0.9 in the container, DRC compared with 9.0.9 |
| 33/02 tuning-profiles | 4dce5ee | `kicad-pro --apply` writes profiles and class priorities |
| 33/03 skew-rules | 5eb8cbd | strobe and pair skew as KiCad rules, or a comment with the reason |
| 33/03b pad-entry | d76d580 | track between vertices inside a pad counts |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 522 fast + 22 kicad | 510 fast + 12 kicad | green |
| Own T2 findings on six boards | 193: 165 true, 28 undecided | 195: 167 / 28 | none open |
| zynq lane nets, KiCad against t1 (80) | median 0.004 ps, max 1.4 ps | max 2.9 ps | recorded |
| Tester nets more than 0.1 mm from KiCad (138) | 5 | 35 | recorded |
| T1 / T2 on the reference board | not measured in this period; gate 33/04 | 6.4 s / 10.0 s | < 10 s / < 300 s |

## New decisions
- D-164 KiCad 10; D-165 profiles and priorities; D-166 skew rules; D-167 vertices inside pads.

## Risks and open points
- Two of our `true` verdicts were wrong: triage had repeated the tool's own number. A second tool's value is the better
  proof → the gate compares with KiCad.
- Gates 5 and 8-32 are stale → rerun in 33/04.
- KiCad gets no skew rule on artix, tester (package delay not on the pads) and butterstick (three pads).

## Next
- 33/04 gate, about 80 minutes of reruns; then a proposal for phase 34. Needed from the user: nothing.
