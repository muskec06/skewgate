# skewgate progress report — 2026-12-27 — phase 71 interim

At most 40 lines. Raw data: `python3 scripts/progress.py`, docs/triage/pack-sources.md ("Processors").

## Summary
Boards with an ST STM32MP13x, 15x, 21x, 23x or 25x are judged by ST's own limits, as lengths. The trial on public boards found two faults
of skewgate that touch every maker's boards when they are partly routed. FPGA boards of the repo give the same findings as 0.26.0.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 71/01 processor-sources | 1a315fe | STM32MP chosen: open guides with numbers, public boards to try them on |
| 71/02 limits-in-length | 3eb4c8b | a limit given as a length is judged on lengths |
| 71/03 stm32mp-packs | 2cb86ce | seven packs, parts known to init |
| 71/04 stm32mp-boards | ef9f122 | findings of the public boards looked at, four causes of wrong ones removed or named |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 1229 fast + 45 kicad, green | 1175 fast + 43 kicad | green |
| T1 / T2 wall, reference board | 3.2 s / 9.5 s | 3.1 s / 9.2 s | < 10 s / < 300 s |
| Repo boards with other findings | 0 of 9 | - | 0 |
| Public files with other t1.skew or t1.delay_range findings since 71/03 | 23 of 247 | - | explained |
| Nets now named as not routed through, ten boards | all open for t1.open_net too | judged by their pieces | - |
| Reference-plane findings on one ST board | 1 | 25 | - |

## New decisions
- D-293 to D-295: scope with one processor family; lengths stay lengths; addresses behind the clock
- D-296 to D-298: nets not routed through; limits that count the package; the supply plane as a reference

## Risks and open points
- Most KiCad files store no package lengths. Without them ST's limits cannot be decided: one trial changed 8 of 18 verdicts. ST has the
  lengths in zips whose terms could not be read (site down) → the owner decides at the gate.
- One maker's family took four steps; another needs an open guide with numbers and boards to try it on (TI has the guide, no board).

## Next
- 71/05 version 0.27.0, 71/06 gate
- Needed from the user: nothing now; at the gate the choice of a second family, a pilot or a stop.
