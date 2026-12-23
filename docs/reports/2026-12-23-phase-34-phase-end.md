# skewgate progress report — 2026-12-23 — phase 34 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase34_gate.json.

## Summary
Phase 34 (release 0.5.0) passed its gate. Emitted KiCad and Altium rules no longer judge a net whose package delay they
cannot see, net classes follow KiCad's priority, and coupled noise is placed in time on nets with up to eight pads.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 34/01 package-data-in-rules | 1d9d91a | no rule without the package delay; class by priority |
| 34/02 three-pad-nets | 5a7b2f4 | arrival times from every pad; trial of 172 nets |
| 34/03 release-0-5 | cf8ad7c | version 0.5.0, behaviour changes first |
| 34/04 phase34-gate | 7d66ec6 | gate PASS; phase 35 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 537 fast + 38 kicad | 522 fast + 22 kicad | green |
| T1 wall, reference board / with a mask range | 5.5 s / 6.8 s | 5.3 s / 6.6 s | < 10 s |
| T2 wall, reference board | 9.9 s | 9.2 s | < 300 s |
| Own T2 findings on six boards | 193: 165 true, 28 undecided | 193: 165 / 28 | none open |
| Crosstalk trial, median solve, artix / butterstick | 4.3 / 17.9 % | 4.3 / 24.5 % | recorded |
| Aggressors placed in time, artix / butterstick | 34 of 36 / 35 of 41 | - / 0 | >= 80 % |

## New decisions
- D-169 missing package data and class priority; D-170 crosstalk with several pads; D-171 phase 35.

## Risks and open points
- All six boards were in use while the code was written; an unseen board is the honest test → 35/01.
- t2.crosstalk stays off: no cited DDR noise limit (D-158).
- Gate reruns take about 110 minutes per phase → 35/03.

## Next
- 35/01 unseen board; 35/02 triage; 35/03 shorter gates; 35/04 gate. Needed from the user: nothing.
