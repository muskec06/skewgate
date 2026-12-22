# skewgate progress report — 2026-12-22 — phase 29 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase29_gate.json.

## Summary
Phase 29 (outer-layer delay) passed its gate. The delay checks take the speed of outer-layer traces from our own
2D solve with solder mask and pair coupling where the stackup gives the mask data. Main finding: on
zynq7035-som the mask thickness decides most skew verdicts, and the project itself gives two values for it.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 29/01 mask-in-solver | b9a0c3a | outer-layer speed solve with mask, single and pair, 0.01 to 0.1 s per section |
| 29/02 outer-layer-speed | 4af6ae2 | delay checks use it, pair gap measured along the route |
| 29/03 rescreen | 968d6fe | six boards re-screened; designer's speeds explained |
| 29/04 phase29-gate | 371de44 | gate PASS; phase 30 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 443 fast + 13 slow/kicad/package green | 400 fast + 13 | green |
| T1 wall, reference board / same with solver at work | 5.9 s / 6.6 s | 5.0 s / - | < 10 s |
| T2 run time, reference board | 10.5 s wall | 13.9 s (summed per check) | < 5 min |
| Solver vs closed forms, eps_eff (single / pair) | 0.15 % / 0.52 % | - | 0.3 % / 0.6 % |
| Solver vs designer's five profile speeds (0.0254 mm mask) | 0.09 % | - | 0.2 % |
| zynq7035-som verdicts | 10 true, 27 undecided | 6 true, 8 undecided | a reason each |

## New decisions
- D-150 own solver module; D-151 solved speeds in the checks, no default mask eps_r; D-152 verdict rule by
  mask figures; D-153 phase 30.

## Risks and open points
- The mask of the made zynq7035-som is not known: 36 findings at 0.0127 mm, 10 at 0.0254 mm → fab data; phase 30.
- artix-dc-scm, butterstick and the DDR4 tester give no mask eps_r and keep the closed form → 30/01.

## Next
- 30/01 mask from constraints; 30/02 tolerance; 30/03 remaining closed-form users; 30/04 gate.
- Needed from the user: nothing.
