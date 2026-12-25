# skewgate progress report — 2026-12-25 — phase 57 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase57_gate.json, CHANGELOG.md.

## Summary
Phase 57 (Measured without a limit) passed its gate. Boards without limits for vias now get their longest stubs and farthest return vias
listed. Checking those numbers with a second reader uncovered two old errors, both fixed: dielectrics of several sheets were read as one
sheet, and a board without a stackup looked free of stubs. Version 0.14.0.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 57/01 stubs-without-limit | d972844 | longest stubs and farthest return vias in the note (D-251) |
| 57/02 init-to-do | a3938a2 | what to fill in comes before init's choices (D-252) |
| 57/03 second-look | 8d0c543 | own count on 46 public boards; `addsublayer`, missing stackup (D-253) |
| 57/03b release-0140 | e947af7 | version 0.14.0 with a release note |
| 57/04 phase57-gate | 4101d20 | gate PASS; phase 58 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 938 fast + 40 kicad, green | 930 fast + 40 kicad | green |
| Longest stub per net against an own count, 2701 nets of 46 public boards | all equal | 2 boards differed | all equal |
| Public boards with a dielectric of several sheets, of 105 | 5 | read wrong | read right |
| Findings of the nine boards here, 0.14.0 against 0.13.0 | the same | - | the same |
| T1 / T2 wall, reference board | 6.4 s / 12.4 s | 5.7 s / 12.3 s | < 10 s / < 300 s |
| Own findings of a tier 2 run, nine boards | 461 true, 31 undecided, 0 false | 0 false | none false |
| Gates 5, 8-56, wall time | 24.9 min | 22.7 min | < 30 min |

## New decisions
- D-251 notes without a limit; D-252 `fill:` and `check:`; D-253 sheets of a dielectric; D-254 phase 58.

## Risks and open points
- The KiCad reader still leaves out copper graphics with a net, custom pad shapes, drill offsets and back-drilling without saying so
  (phase 58).
- 53 of 86 public boards have no controller init knows and get AMD's limits with a note; at least 15 of them have a processor (STM32MP,
  Rockchip, i.MX). Packs for processors would widen the product beyond FPGA boards: the owner's decision.

## Next
- 58/01 what is not read; 58/02 read it; 58/03 two readers; 58/04 gate. Wanted from the user: processors in scope or not (no hurry).
