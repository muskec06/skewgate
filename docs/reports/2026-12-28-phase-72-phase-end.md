# skewgate progress report — 2026-12-28 — phase 72 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase72_gate.json, CHANGELOG.md, docs/triage/pack-sources.md.

## Summary
Phase 72 (Second processor family: TI AM6x) passed its gate: TI's limits are applied as its guides write them, FPGA and STM32MP boards
are judged as before. Version 0.28.0. The owner chooses what is next.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 72/01 to 72/04 | dc2dcfa, 17a9de8, 04bca73, 5a200ac | sources, five packs, public boards, version 0.28.0 (interim report) |
| 72/05 phase72-gate | f0872db | gate PASS |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 1294 fast, green; 45 kicad, last run in 72/03 | 1231 fast + 45 kicad | green |
| Own boards 0.05 ps inside / outside each of TI's limits, judged wrongly | 0 of 111 (53 with a fault) | - | 0 |
| Limits changed by 0.2 ps in the gate, noticed | 28 of 28, and the microstrip factor | - | all |
| Repo boards with other findings, margins or "not checked" than 0.27.0 | 0 of 9 | - | 0 |
| T1 / T2 wall, reference board, in the gate | 3.0 s / 10.7 s | 4.7 s / 12.2 s | < 10 s / < 300 s |
| Gates 5, 8-71, wall time | 17.1 min | 23.1 min | < 30 min |

## What the second family cost
- Five steps, one fewer than the first. The packs took one step; the public boards again found what tests had not: one limit read wrongly
  by us, and nets, vias and fills that file converters lose.

## New decisions
- none since the interim report (D-300 to D-303 are there)

## Risks and open points
- LPDDR4 on AM62x, AM62A and AM64x is tested on boards of our own only; no public board was found. J722S was tried on one, with an assumed stackup.
- LPDDR4 limits that count the package stay undecided (warnings) until the user hands over TI's package delays as a file.
- All findings on public boards were judged by us alone. Nobody outside has used a report yet → a pilot would show it.
- ST's package lengths: terms still unread → owner.

## Next
- Needed from the user: a pilot (which board, who reviews the findings), a third family (NXP i.MX 8M: an account on nxp.com and a look at
  its terms), or a stop.
