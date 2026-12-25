# skewgate progress report — 2026-12-25 — phase 64 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase64_gate.json, CHANGELOG.md.

## Summary
Phase 64 (How close to the limit) passed its gate. The report gives the worst value of every group against every limit it has, also where
nothing is found, and `skewgate diff` names groups that came closer to a limit they still keep. Version 0.20.0.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 64/01 margins-of-skew | f313e3e | margins of the delay limits in findings.json and the text (D-273) |
| 64/02 margins-tier-2-and-page | 85f9efe | impedance, stubs, return vias, crosstalk; "Limits per group" in the page; diff |
| 64/03 release-0200 | f32c612 | version 0.20.0 with a release note |
| 64/04 phase64-gate | fbb72b7 | gate PASS; phase 65 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 1039 fast + 41 kicad, green | 1027 fast + 41 kicad | green |
| Margins on nine boards / groups over a limit equal to the findings' | 169 / all | - | all |
| T1 / T2 wall, reference board | 4.5 s / 9.3 s | 4.2 s / 11.6 s | < 10 s / < 300 s |
| Own findings of a tier 2 run, nine boards | 461 true, 31 undecided, 0 false | 0 false | none false |
| Gates 5, 8-63, wall time | 18.9 min, openEMS result kept (5 min, D-275) | 27.4 min with it | < 30 min |

## New decisions
- D-273 margins; D-274 scope stays with FPGA boards for now (owner); D-275 openEMS result kept; D-276 phase 65.

## Risks and open points
- A full gate run without a kept openEMS result still takes about 5 min more.
- Processors (STM32MP, Rockchip, i.MX, TI) are looked at again at the end of the work.

## Next
- 65/01 shorts; 65/02 public boards; 65/03 version 0.21.0; 65/04 gate.
