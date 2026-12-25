# skewgate progress report — 2026-12-25 — phase 56 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase56_gate.json, CHANGELOG.md.

## Summary
Phase 56 (What the report says first) passed its gate. The summary starts with skewgate's own findings, KiCad's DRC is counted apart, and
findings against a cited limit come before those against a value init guessed. Version 0.13.0 holds phases 55 and 56.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 56/01 own-first | c316f8a | two count lines; "499 or more" where KiCad stops listing (D-248) |
| 56/02 cited-before-guessed | 92cb453 | "limit not verified" and its place in the order (D-249) |
| 56/03 release-0130 | 6db8a9f | version 0.13.0; reports of 0.12.0 are read |
| 56/04 phase56-gate | ad94443 | gate PASS; phase 57 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 930 fast + 40 kicad, green | 918 fast + 40 kicad | green |
| Public boards whose five worst were all guesses, of 51 | 0 | 15 | 0 |
| Different causes in the five worst, 54 public boards | 151 | 98 | more |
| Own findings of nine boards, 0.13.0 against 0.12.0 | the same | - | the same |
| T1 / T2 wall, reference board | 5.7 s / 12.3 s | 5.0 s / 8.5 s | < 10 s / < 300 s |
| Own findings of a tier 2 run, nine boards | 461 true, 31 undecided, 0 false | 0 false | none false |
| Gates 5, 8-55, wall time | 22.7 min | 21.6 min | < 30 min |

## New decisions
- D-248 counts apart; D-249 cited before guessed; D-250 phase 57.

## Risks and open points
- KiCad's listing limits (499, 199) are measured with kicad-cli 10.0.9, not documented; a later version may change them.
- 53 of 86 public boards have no controller init knows and get AMD's limits with a note; at least 15 of them have a processor (STM32MP,
  Rockchip, i.MX). Packs for processors would widen the product beyond FPGA boards: the owner's decision.

## Next
- 57/01 stubs without a limit; 57/02 init's to-do; 57/03 second look; 57/04 gate. Wanted from the user: processors in scope or not (no hurry).
