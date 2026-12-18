# skewgate progress report — 2026-12-18 — phase 16 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase16_gate.json, evals/gate_runs.json.

## Summary
Phase 16 passed its gate: kicad-cli DRC runs next to the own checks (reference T1 8.9 s, was
14.2 s); `skewgate diff` and an HTML report with verdicts speed up review. The owner's Vivado
package delays turned the 33 undecided reference-board rows into 36 true findings (gate 4 PASS).

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| phase-4/02b (owner file) | 1769861 | pkg_delays.csv applied; 33 undecided -> 36 true; missing file is a note |
| 01-concurrent-kicad-drc | 61bd7fb | `@file_check` threads; t1_wall in runtimes.json |
| 02-findings-diff | 4d1c017 | `skewgate diff` with text and markdown output |
| 03-html-verdicts | 179db53 | verdict/change columns; `--previous` on check and the Action |
| 04-phase16-gate | see git log | Gate 16 PASS; gates 5, 8-15 rerun fresh; phase 17 defined |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 299 fast + 12 slow/kicad green | 284 + 5 | green |
| Reference board T1 (wall, with kicad-cli DRC) | 8.9 s | 14.2 s (sequential) | < 10 s |
| diff, HDI fixture + one seeded fault (DRC threaded = sequential: 247 identical) | 1 new, 0 gone, 19 same | n/a | fault new |
| Reference board triage (gate 4) | 36 + 26 true, 0 false, 0 undecided | 33 undecided | 0 false |

## New decisions
- D-096: owner's pkg_delays.csv used, kept out of git; absent file -> note; gate 4 requires it.
- D-097: file checks (kicad.drc) in a background thread; t1_wall is the T1 budget measure.
- D-098: `skewgate diff` matching and the 1 % change threshold.
- D-099: HTML verdict/change columns; `--previous`; unquoted YAML verdicts accepted.

## Risks and open points
- Reference DDR3: DQ 6.7-45 ps vs +/-5 ps, ADDR 27-84 ps vs +/-25 ps; DRAM package delay not included.
- pkg_delays.csv lives outside git (D-039); gate 4 needs the owner's file again in a new container.
- DDR4 tester T1 wall 25.8 s (kicad-cli DRC alone 23.9 s); the budget is for the reference board.

## Next
- phase-17: 01 version 0.2.0 + review guide, 02 Action diff vs PR base, 03 faster via_stub, 04 gate.
- Needed from the user: nothing.
