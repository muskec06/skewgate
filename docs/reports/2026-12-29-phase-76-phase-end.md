# skewgate progress report — 2026-12-29 — phase 76 phase end

Raw data: `python3 scripts/progress.py`, evals/phase76_gate.json, CHANGELOG.md.

## Summary
Phase 76 (A pass that means something) passed its gate. A CI job could pass a board on which the main check had not run, or had measured nothing
because nets were renamed. Two options now end such a run with exit code 3. Without them nothing changes.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 76/01 exit-code | e01daf9 | `--fail-on-missing` and `--require`, also in the GitHub Action |
| 76/02 release-and-gate | 7aa5cdc | version 0.32.0, gate PASS |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 1457 fast + 45 kicad, green | 1440 fast + 45 kicad | green |
| Runs with a wrong exit code, five boards with every choice of options | 0 of 80 | - | 0 |
| Repo boards with another exit code or text than 0.31.0, no option given | 0 of 9 | - | 0 |
| Repo boards with other tier 1 and 2 findings than 0.31.0 | 0 of 9 | 0 of 9 | 0 |
| T1 / T2 wall, reference board, in the gate | 3.3 s / 10.0 s | 3.2 s / 10.9 s | < 10 s / < 300 s |
| Gates 5, 8-75, wall time, fresh container | 21.3 min | 24.6 min | < 30 min |

## New decisions
- D-316: exit code 3 on request alone; errors stay 1, a failed run 2

## Risks and open points
- `--require` notices a group without nets for t1.skew alone.
- Nobody outside has judged a finding. The letter to the pilot board's designers is with the owner.

## Next
- No further phase is proposed before an answer from outside: from the pilot board's designers, or a second pilot with known data rate and package
  delays.
