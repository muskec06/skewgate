# skewgate progress report — 2026-12-27 — phase 71 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase71_gate.json, CHANGELOG.md, docs/triage/pack-sources.md.

## Summary
Phase 71 (First processor family: STM32MP) passed its gate: ST's limits are applied as its guides write them, FPGA boards are judged as
before. Version 0.27.0. What a second family costs is below; the owner chooses what is next.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 71/01 to 71/04 | 1a315fe, 3eb4c8b, 2cb86ce, ef9f122 | sources, limits in length, seven packs, public boards (interim report) |
| 71/05 release-0270 | 702daeb | version 0.27.0, not published (D-093) |
| 71/06 phase71-gate | 48550db | gate PASS; a pair counts as the mean of P and N |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 1231 fast + 45 kicad, green | 1175 fast + 43 kicad | green |
| Own boards 0.02 mm inside / outside each of ST's limits, judged wrongly | 0 of 101 (47 with a fault) | 38, net by net | 0 |
| Repo boards with other findings than 0.26.0 | 0 of 9 | - | 0 |
| Public files with other findings than 0.26.0 | 25 of 247: 14 STM32MP, 11 not fully routed | - | explained |
| T1 / T2 wall, reference board, in the gate | 4.7 s / 12.2 s (3.3 / 10.7 repeated later) | 3.1 s / 9.2 s | < 10 s / < 300 s |
| Gates 5, 8-70, wall time | 23.1 min | 20.1 min | < 30 min |

## What one family cost
- Six steps. Two of them (lengths as limits, nets not routed through) serve every later family and FPGA boards too.
- A second family with an open guide would take about three steps: sources and packs, public boards, release and gate.
- Worth it only with boards: four causes of wrong findings showed on public boards, one while the gate was written. TI AM62x has a guide, no board.

## New decisions
- D-299: in groups with limits given as lengths a pair counts as the mean of P and N, as ST says

## Risks and open points
- Without package lengths ST's skew limits stay undecided (warnings). ST has them in zips; st.com did not answer, terms unread → owner.
- No STM32MP board of a user has been looked at; the findings of the public boards were judged by us alone → a pilot would show it.

## Next
- Needed from the user: a pilot (which board, who reviews the findings), a second family, or a stop.
