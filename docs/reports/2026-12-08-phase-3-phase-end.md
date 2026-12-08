# skewgate progress report — 2026-12-08 — phase 3 phase end

## Summary
Phase 3 is closed: tier 2 has six checks (layer role, reference plane, via stub, crosstalk screen,
decoupling, FPGA pins from XDC), and the phase-3 gate passes. Every fixture gives exactly its expected
findings. T2 on the generated 5,000-segment board runs in 5.2 s against a 5 min budget. No real board
has been checked yet; that is phase 4, which first needs the owner's license approval.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 05-fpga-pins-xdc | 3bbe160 | Own XDC reader; reports swapped pins, unported I/O pins, bank VCCO vs IOSTANDARD and clocks on pins that are not clock-capable. |
| 06-phase3-gate | (this push) | Gate script, crosstalk grid speed-up (14 s → 2.7 s on the large board), phase-5 step files. |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 165 passed, 3 kicad deselected / green | 153 / green | green |
| T1 on generated 5,000-segment board | 0.19 s | 0.19 s | < 10 s |
| T2 (tiers 1+2) on generated 5,000-segment board | 5.2 s (crosstalk 2.7 s, via stub 2.2 s) | — | < 5 min |
| False alarms on fixtures (tiers 1+2) | 0 extra findings on 8 fixtures | 0 | 0 |
| Seeded faults detected (tier 2) | 8 / 8 (plane split, stub, 2 decap, 4 FPGA) | 4 / 4 | all |

## New decisions
- D-034: own XDC reader; bank and clock pins come from footprint pin functions plus family regexes (artix7 pack).

## Risks and open points
- The generated board is not a real one; real T2 times are only known after phase 4.
- The artix7 VCCO table (UG471) and the DDR3 pack are unverified → the owner checks them.
- kicad-cli has never run here → the owner runs `pytest -m kicad` locally once.

## Next
- phase-4/01-choose-reference-board: search for open Artix-7 + DDR3 KiCad boards and shortlist them.
- Then 02 run and triage, 03 seeded faults, 04 gate.
- Needed from the user: approval of the reference board and its license (phase-4/01 stops for it).
