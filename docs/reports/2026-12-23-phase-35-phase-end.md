# skewgate progress report — 2026-12-23 — phase 35 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase35_gate.json.

## Summary
Phase 35 (field validation II) passed its gate. On a board it had never seen, release 0.5.0 gave 32 skew findings that
were all wrong or had a wrong value. Three causes are fixed; 24 findings remain, 22 true and 2 undecided.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 35/01 unseen-board | 98020f4 | zynq7020-som added; blind first run recorded |
| 35/02 first-run-triage | 98020f4 | nets measured through series resistors; overbar names; die lengths named |
| 35/03 shorter-gates | f0b98e3 | gates share equal runs; IPC-2581 boards checked in seconds |
| 35/04 phase35-gate | f0b98e3 | gate PASS; phase 36 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 580 fast + 39 kicad | 537 fast + 38 kicad | green |
| T1 wall, reference board / with a mask range | 7.4 s / 6.9 s | 5.5 s / 6.8 s | < 10 s |
| T2 wall, reference board | 10.6 s | 9.9 s | < 300 s |
| Own T2 findings, now seven boards | 217: 187 true, 30 undecided | 193: 165 / 28 | none open |
| Length against KiCad, 48 nets of the new board | 0.07 mm at most | - | <= 0.1 mm |
| Gate reruns | 43 min | 110 min | < 45 min |
| Reader equivalence test | 89.9 s | 540 s | < 180 s |

## New decisions
- D-172 series resistors; D-173 die lengths; D-174 shared gate runs; D-175 zone tests on arrays; D-176 phase 36.

## Risks and open points
- One new board showed three gaps, so the next one will likely show more.
- CK_E and WE of the new board need the maker's package delays; crosstalk still stops at the resistor → 36/01.

## Next
- 36/01 joined nets in T2; 36/02 Zynq-7000 pack; 36/03 older projects; 36/04 gate. Needed from the user: nothing.
