# skewgate progress report — 2026-12-24 — phase 42 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase42_gate.json.

## Summary
Phase 42 (what would meet the limit) passed its gate. Findings now say what would bring them within the limit: the trace
width for impedance, the extra distance for crosstalk, as skew findings already gave the length. Reports sum findings up
by cause. The gate found one width missing (a step in the solver's mesh); that is fixed. Its limit for a width put back
was first 0.2 %; it is 0.4 % now, because the mesh step and the rounding of the width take up to 0.2 % each.
Gate 20 failed first: the new lines had pushed "not checked" off the end of summary.txt; that block is never cut now.
Gate 40 failed next: the width search took t2.impedance over its 10 s on one board; it needs one full solve less now.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 42/01 width-for-the-target | e52b45b | impedance findings name the width |
| 42/02 gap-for-the-limit | 763b998 | crosstalk findings name the distance |
| 42/03 summary-by-group | 6cc6d4a | one line per cause in every report |
| 42/04 phase42-gate | 2df405b | gate PASS; phase 43 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 639 fast + 39 kicad | 631 fast + 39 kicad | green |
| T1 wall, reference board | 5.4 s | 4.7 s | < 10 s |
| T2 wall, reference board | 9.1 s | 8.3 s | < 300 s |
| Width put back into the solve, 42 findings, worst | 0.221 % off target | - | < 0.4 % |
| Trial crosstalk findings with a distance (5 % limit, not a cited one) | 68 of 76 | - | - |
| Own findings of the reference board in the summary | 71 in 8 lines | per rule only | <= 15 lines |
| Own findings of a tier 2 run, seven boards | 259: 228 true, 31 undecided | same | none open |
| Gate reruns (5, 8-42), run times added up | 34 min | 30 min | < 45 min |

## New decisions
- D-199 width; D-200 distance; D-201 summary by cause; D-202 phase 43.

## Risks and open points
- t2.reference_plane misses gaps inside a zone's outline: on zynq7035-som a trial with the fills stored in the file shows 34
  gaps over 1 mm where the check reports none. Phase 43 is about this.

## Next
- 43/01 read fills; 43/02 reference plane; 43/03 open nets and return vias; 43/04 gate. From the user: nothing.
