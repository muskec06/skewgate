# skewgate progress report — 2026-12-23 — phase 38 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase38_gate.json.

## Summary
Phase 38 (solve instead of screen) passed its gate. Outer-layer impedance and crosstalk come from skewgate's own 2D
solve; tier 3 needs no external tool and takes seconds. The first gate run failed on two gate scripts that described the
old behaviour; it also led to a real fault at program end, now fixed.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 38/01 own-outer-impedance | bad3d3f | outer-layer Z0 with solder mask; openEMS on request |
| 38/02 solved-crosstalk-in-tier-2 | 6a0cc21 | victims over their bound are solved, one finding each |
| 38/03 crosstalk-on-branched-nets | f25209c | counted: 6 of 70 findings at most depend on it; no code |
| 38/04 phase38-gate | 9c47a1d | gate PASS; phase 39 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 602 fast + 39 kicad | 592 fast + 39 kicad | green |
| T1 wall, reference board | 4.8 s | 5.3 s | < 10 s |
| T2 wall, reference board | 9.3 s | 8.4 s | < 300 s |
| Tiers 1-3 added up, reference board | 12.9 s | 622.6 s (phase 31) | hours |
| Own solve against openEMS, two sections | 83.03 / 80.98 ohm, 50.72 / 51.02 ohm | - | within 4 % |
| Crosstalk trial, five boards, 244 victims | 70 over 5 % solved | 195 by the bound | - |
| Own T2 findings, seven boards | 217: 187 true, 30 undecided | same | none open |
| Gate reruns (5, 8-38) | 23 min | 36 min | < 45 min |

## New decisions
- D-184 own outer-layer Z0; D-185 solved crosstalk; D-186 branched nets; D-187 phase 39.

## Risks and open points
- openEMS reads 2.4 to 3.0 % below the own solve and the closed form; the cause was not isolated.
- t2.crosstalk still runs on no committed board: no cited DDR noise limit (D-158).

## Next
- 39/01 all sections; 39/02 pair impedance under mask; 39/03 version 0.7.0; 39/04 gate. From the user: nothing.
