# skewgate progress report — 2026-12-26 — phase 67 interim

At most 40 lines. Raw data: `python3 scripts/progress.py` and docs/triage/blind-runs.md.

## Summary
The three things that the readers still named as unread or left out are read: copper per layer, back drills, copper without a net. Two of
them occur in no public file at hand, so what they mean was read off kicad-cli 10 with files written by hand. Version 0.23.0 is numbered.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 67/01 padstacks | 8530092 | vias and pads have their own copper on each layer |
| 67/02 back-drills | 23ff4d2 | a drill ends the barrel; new check t1.back_drill |
| 67/03 copper-without-a-net | 73950ce | t1.short names two nets on one piece of it |
| 67/04 release-0230 | 341cd78 | version 0.23.0, not published (D-093) |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 1126 fast + 43 kicad, green | 1098 fast + 41 kicad | green |
| Points on KiCad's plots of padstacks against the reader | 72,000, the same but for trapezoids and holes without a ring | - | the same |
| Pieces without a net that KiCad sees on two nets | 8 of 8 found | 0 of 8 | all |
| T1 / T2 wall, reference board | 4.9 s / 8.8 s | 4.3 s / 10.9 s | < 10 s / < 300 s |
| Findings of nine boards against the code before the phase | the same, and 4 warnings on butterstick | - | explained |

## New decisions
- D-283 copper per layer; D-284 back drills; D-285 copper without a net.

## Risks and open points
- The comparisons "nine boards unchanged" of 66/01, 67/01 and 67/02 had run the new code twice; repeated with the old code, phase 66: all
  2253 the same, phase 67: as above → the gate should compare with stored results, not with a second checkout.
- No real file with padstacks or back drills was seen. Still unread: text and curves on copper; trapezoid pads in t1.short.

## Next
- 67/05 gate, phase report and the plan of phase 68. Needed from the user: nothing.
