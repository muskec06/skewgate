# skewgate progress report — 2026-12-23 — phase 33 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase33_gate.json.

## Summary
Phase 33 (rules in KiCad) passed its gate. Delay windows and skew limits now act in KiCad 10, and its DRC agrees with
our delays on 89 nets. That comparison exposed an error in our own length (track inside a pad), now fixed.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 33/01-33/03b | c5bbef3, 4dce5ee, 5eb8cbd, d76d580 | KiCad 10, profiles, skew rules, pad entries (interim report) |
| 33/04 phase33-gate | 011d8e0 | gate PASS; phase 34 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 522 fast + 22 kicad | 510 fast + 12 kicad | green |
| T1 wall, reference board / with a mask range | 5.3 s / 6.6 s | 6.4 s / 6.5 s | < 10 s |
| T2 wall, reference board | 9.2 s | 10.0 s | < 300 s |
| Own T2 findings on six boards | 193: 165 true, 28 undecided | 195: 167 / 28 | none open |
| Nets compared with KiCad | 89 | - | >= 85 |
| Largest difference on zynq7035-som, single / pair nets | 0.205 / 1.362 ps | 2.9 ps | 0.25 / 1.5 ps |

## New decisions
- D-164 to D-167 (interim report); D-168 phase 34 = release 0.5.0.

## Risks and open points
- `emit-kicad --board` with a missing package_delays file writes rules as if the package had no delay → 34/01.
- Three of six boards get no KiCad skew rule (package delay not on the pads, or three pads); t1 still checks them.
- KiCad has one speed per pair, so pair nets differ from t1 by up to 1.362 ps.

## Next
- 34/01 package data in rules; 34/02 three-pad nets; 34/03 version 0.5.0; 34/04 gate. Needed from the user: nothing.
