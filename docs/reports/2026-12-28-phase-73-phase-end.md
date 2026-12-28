# skewgate progress report — 2026-12-28 — phase 73 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase73_gate.json, CHANGELOG.md, docs/triage/pack-sources.md.

## Summary
Phase 73 (The right limits) passed its gate: a memory is judged by the limits of the part that has it, LPDDR5 and DDR5 by AMD's guide for
Versal, and everything else as before. Version 0.29.0. The gate found one fault of the phase's own work, now fixed. The owner chooses
what is next.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 73/01 to 73/03b | 7a4e726, 30244b5, 0f6adee, 74e72ae | owner of the memory, sources, LPDDR5 and DDR5 packs (interim report) |
| 73/04 release-0290 | 8b184e7 | version 0.29.0 |
| 73/05 phase73-gate | 872b7b2 | gate PASS |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 1370 fast + 45 kicad, green | 1294 fast + 45 kicad | green |
| Own boards just inside / outside each UG863 limit, judged wrongly | 0 of 135 (66 with a fault) | - | 0 |
| Limits changed by 0.2 ps or 2 mil in the gate, noticed | 41 of 41 | 28 of 28 (TI) | all |
| Boards with a known part on or beside the memory, wrong limits | 0 of 18 (6 before the fix) | - | 0 |
| Repo boards with other findings, margins or "not checked" than 0.28.0 | 0 of 9 | 0 of 9 | 0 |
| Public files with other tier 1 findings than 0.28.0 | 4 of 247, explained (21 not usable) | 0 | explained |
| T1 / T2 wall, reference board, in the gate | 3.6 s / 12.1 s | 3.0 s / 10.7 s | < 10 s / < 300 s |
| Gates 5, 8-72, wall time | 24.9 min | 17.1 min | < 30 min |

## New decisions
- none since the interim report (D-304 to D-307 are there)

## Risks and open points
- No open board with a Versal part and LPDDR5 or DDR5 was found: the packs are tried on boards of our own and on boards for other parts.
- The chain of gates comes near its limit of 30 min; the next phase should look at it. The machine also stood still once during a run.
- With series resistors between nets whose names have nothing in common, init writes the resistors as end points.
- All findings on public boards were judged by us alone. Nobody outside has used a report yet → a pilot would show it.

## Next
- Needed from the user: a pilot (which board, who reviews the findings), another family (NXP: an account and its terms), or a stop.
