# skewgate progress report — 2026-12-22 — phase 30 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase30_gate.json.

## Summary
Phase 30 (stackup tolerance) passed its gate. Solder mask data can come from constraints.yaml, with a
tolerance; findings that depend on where the mask lies in it are warnings with their value range. Every
output now uses the same outer-layer speed. Main finding: on zynq7035-som 26 of 36 skew findings hang on the mask.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 30/01 mask-from-constraints | 9b2ea3c | `solder_mask` key with source, replaces the stackup value by value |
| 30/02 stackup-tolerance | 5a76ef8 | delay checks judged at the ends of the mask range |
| 30/03 remaining-closed-form | d3e8340 | lengths, tuning profiles and crosstalk saturation use the solved speed |
| 30/04 phase30-gate | 3bc870a | gate PASS; phase 31 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 474 fast + 13 slow/kicad/package green | 443 fast + 13 | green |
| T1 wall, reference board / with a mask range (4 ends) | 6.4 s / 8.0 s | 5.9 s / - | < 10 s |
| T2 run time, reference board | 13.0 s wall | 10.5 s | < 5 min |
| Mask value by key vs in the stackup, artix-dc-scm | 34 = 34 findings | - | equal |
| zynq7035-som, mask 0.0127 to 0.0254 mm (trial range) | 10 errors, 26 warnings | - | as triaged |
| zynq7035-som verdicts | 10 true, 27 undecided | 10 / 27 | a reason each |

## New decisions
- D-154 solder_mask key; D-155 flipping finding = warning; D-156 one speed everywhere; D-157 phase 31.

## Risks and open points
- T1 wall time varies between containers (same code: 6.4 to 8.0 s) → watch the 10 s budget at each gate.
- No committed board has fab mask data; ranges were tried with values that are not fab tolerances.
- t2.crosstalk runs on no committed board (no cited rise time) → 31/01.

## Next
- 31/01 crosstalk in use; 31/02 documents; 31/03 version 0.4.0; 31/04 gate.
- Needed from the user: nothing.
