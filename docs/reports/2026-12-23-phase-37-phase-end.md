# skewgate progress report — 2026-12-23 — phase 37 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase37_gate.json.

## Summary
Phase 37 (release 0.6.0) passed its gate. The crosstalk solve of a memory bus takes seconds instead of minutes, pins that
hold a bank's references are no longer reported as missing ports, and version 0.6.0 is what the documents describe.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 37/01 faster-crosstalk-solve | 754c50f | direct solve of the same grid; one BLAS thread per process |
| 37/02 reference-resistor-pins | c941993 | VREF, VRN and VRP pins told by their connections |
| 37/03 release-0-6 | 9d4f124 | version 0.6.0, changelog, goldens, documents |
| 37/04 phase37-gate | c7e5225 | gate PASS; phase 38 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 592 fast + 39 kicad | 580 fast + 39 kicad | green |
| T1 wall, reference board | 5.3 s | 7.4 s | < 10 s |
| T2 wall, reference board | 8.4 s | 9.7 s | < 300 s |
| Own T2 findings, seven boards | 217: 187 true, 30 undecided | 217: 187 true, 30 undecided | none open |
| Crosstalk solves, 24 nets of zynq7020-som | 1 s | 783 s | < 240 s |
| Crosstalk trial of both Zynq boards, with reading | 29.0 s, 72 of 72 nets | 30 of 72 nets | < 60 s |
| Gate reruns (5, 8-37) | 36 min | 43 min (5, 8-34) | < 45 min |

## New decisions
- D-181 direct solve and BLAS threads; D-182 reference pins; D-183 phase 38.

## Risks and open points
- openEMS now takes nearly all of tier 3 (about 85 s per outer-layer section) -> 38/01.
- The crosstalk screen flags nets that solve under the limit -> 38/02; a DDR noise limit is still not cited (D-158).
- 0.6.0 has no git tag and is not on a package index (D-093).

## Next
- 38/01 own outer-layer impedance; 38/02 solved crosstalk in T2; 38/03 branched nets; 38/04 gate. From the user: nothing.
