# skewgate progress report — 2026-12-28 — phase 72 interim

At most 40 lines. Raw data: `python3 scripts/progress.py`, docs/triage/pack-sources.md ("Processors, second family").

## Summary
Boards with a TI AM62x, AM62A/P/D, AM64x or J722S are judged by TI's own limits. Three public boards were tried. They showed one wrong
reading of TI's DDR4 limits on our side and three things that file converters lose. The nine boards of the repo give the reports of 0.27.0.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 72/01 processor-sources | dc2dcfa | TI chosen: open guides with numbers, three public boards; NXP asks for an account |
| 72/02 ti-packs | 17a9de8 | five packs, a skew with two sides, package delays for limits in ps |
| 72/03 ti-boards | 04bca73 | DDR4 limits as stripline lengths; lost nets and vias of converted files named |
| 72/04 release-0280 | 5a200ac | version 0.28.0 |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 1293 fast + 45 kicad, green | 1229 fast + 45 kicad (phase 71 interim) | green |
| T1 / T2 wall, reference board | 2.9 s / 9.2 s | 4.7 s / 12.2 s (gate 71) | < 10 s / < 300 s |
| Repo boards with another tier 1 and 2 report | 0 of 9 | - | 0 |
| Public files with other tier 1 findings | 0 of 247 (21 not usable) | - | explained |
| False data-net findings on a built TI board, DDR4 | 0 | 9 | 0 |
| Shorts on the same board from Allegro | 3 | 34 | explained |

## New decisions
- D-300: TI AM6x is the second family
- D-301, D-302: skew with two sides; package for limits in ps; TI's DDR4 ps are lengths, microstrip divided by 1.1
- D-303: what converters lose is taken from the vias or named under "not checked"

## Risks and open points
- TI's LPDDR4 limits count the package. No public AM62x or AM62A board with LPDDR4 was found, so those packs are tested on fixtures only.
- Allegro files come without a stackup: nets with vias are not judged until the user enters one. Shorts at blind vias made into through
  vias stay in the report, with a warning. An Altium file showed 12 open nets where the converter left areas unfilled.
- A family takes about three steps when its guide is open and has numbers.

## Next
- 72/05 gate and phase report
- Needed from the user: nothing now; at the gate a third family (NXP needs an account), a pilot or a stop.
