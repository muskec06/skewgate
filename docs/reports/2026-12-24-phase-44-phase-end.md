# skewgate progress report — 2026-12-24 — phase 44 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase44_gate.json.

## Summary
Phase 44 passed its gate; version 0.9.0. A gap in the reference plane now says what lies there: no copper (a slot) or the
plane of another net, which need different fixes. report.html shows on small pictures per layer where the findings lie.
Boards with stored fills get new findings in 0.9.0; the changelog says so first.
Gate 40 failed once on time (impedance check of flyby-fixture 12.0 s, limit 10 s) while other solves ran on the machine;
alone it takes 3.9 s. Gates 40-44 were run again on the idle machine and passed.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 44/01 copper-in-the-gap | 85bb405 | gap findings name the copper above and below |
| 44/02 board-map | 00ef577 | marks per layer in report.html, linked to the rows |
| 44/03 release-0-9 | e4d2ed0 | version 0.9.0 |
| 44/04 phase44-gate | 80a72ab | gate PASS; phase 45 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 649 fast + 39 kicad | 646 fast + 39 kicad | green |
| T1 wall, reference board | 4.8 s | 5.0 s | < 10 s |
| T2 wall, reference board | 7.6 s | 9.8 s | < 300 s |
| Gap texts against the triage reasons | 254 compared, 0 differ | - | 0 |
| Marks on the maps, seven boards | 488 of 488 findings with a place | - | all |
| Largest report.html | 336 kB | - | - |
| Own findings of a tier 2 run, seven boards | 488: 457 true, 31 undecided | same | none open |
| Gate reruns (5, 8-44), run times added up | 38 min | 34 min | < 45 min |

## New decisions
- D-206 phase 45.

## Risks and open points
- A fill older than the routing is not reported yet; a trial shows that it can be (45/01).

## Next
- 45/01 stale fills; 45/02 planes in init; 45/03 broadside under mask; 45/04 gate. From the user: nothing.
