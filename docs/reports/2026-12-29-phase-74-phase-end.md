# skewgate progress report — 2026-12-29 — phase 74 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase74_gate.json, CHANGELOG.md, docs/triage/pilot-marble.md.

## Summary
Phase 74 (Pilot: Marble) passed its gate. Is the report worth a reviewer's time? On the day after routing, yes: of 85 delay findings the designers
corrected 51 themselves. On the finished board it leads to one question about six nets, and 30 smaller findings cannot be decided without the FPGA's
package delays. The report now says so at its head. Version 0.30.0. The verdict is still ours alone.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 74/01 to 74/04a | c51bd98, 68d3eb1, 068f481, 92ce2b0 | the board, its first report, its history, honest reports (interim report) |
| 74/04b readable-reports | 66f7bf3 | package delays, near misses, renamed sheets, version 0.30.0 |
| 74/05 phase74-gate | daef6eb | gate PASS |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 1395 fast + 45 kicad, green | 1370 fast + 45 kicad | green |
| Own boards with stackup, fills or package delays missing, wrong head | 0 of 18 | - | 0 |
| Marble v1.3 to v1.4, `diff` at tier 2 | 12 new, 3 gone | 60 new, 51 gone | what changed |
| Repo boards with other findings than 0.29.0, D-310 aside | 0 of 9 (D-310: 22 impedance, 1 plane) | 0 of 9 | 0 |
| Public files with other tier 1 findings than 0.29.0 | 3 of 247, by D-309 (21 not usable) | 4 of 247 | explained |
| T1 / T2 wall, reference board, in the gate | 2.9 s / 8.3 s | 3.6 s / 12.1 s | < 10 s / < 300 s |
| Gates 5, 8-73, wall time | 14.7 min | 24.9 min | < 30 min |

## New decisions
- D-311: a finding follows its net to another sheet; D-312: AMD's package delays are asked for once, at the head

## Risks and open points
- Nobody outside has judged a finding. The pilot board's designers could, if the owner agrees to write to them.
- A CI job still passes when a main check did not run (exit code unchanged, D-310).
- The chain of gates took 29.6 min the evening before and 14.7 min now. Reports of old commits are stored now, which saves one to two minutes;
  the rest is the machine, so a slow day can still reach the limit of 30 min.

## Next
- Needed from the user: may the findings go to the designers; Vivado's `write_csv` for xc7k160tffg676-2; or another pilot, another family, a stop.
