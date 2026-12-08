# skewgate progress report — 2026-12-08 — phase 3 interim

## Summary
Four of six phase-3 steps are done. Tier 2 now has five checks: layer role, reference plane, via stub,
crosstalk screen and decoupling count. Every one is a closed-form or geometric screen with a cited limit
source, and none is a simulation. All results are measured on code-built fixtures, because no real board
is in the repo yet (phase 4).

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 01-layer-role-reference | 544f1f5 | Checks layer roles and that the same-net plane outline is on the adjacent layer, sampled every 0.1 mm. |
| 02-via-stub | 9f47713 | Measures the unused via barrel beyond the outermost layer the net uses and compares it with group `max_stub`. |
| 03-crosstalk-screen | 2860ba7 | Gives an upper-bound coupled-noise estimate K/(1+(D/H)^2) for same-layer and broadside runs, with saturation length from rise time. |
| 04-decoupling-count | bae921d | Counts capacitors per device power net, assigns each to the nearest device and reports those that are too far. |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 153 passed, 3 kicad deselected / green | 120 / green | green |
| T1 on generated 5,000-segment board | 0.19 s | 0.15 s | < 10 s |
| T2 on reference board | not measured (no reference board yet; T2 checks need constraints) | — | < 5 min |
| False alarms on fixtures (tiers 1+2) | 0 | 0 | 0 |
| Seeded faults detected (tier 2) | 4 / 4 (plane split, via stub, decap short, decap far) | — | all |

## New decisions
- D-030: the reference plane is a same-net zone outline on the adjacent layer, sampled every 0.1 mm.
- D-031: via stub is the unused barrel beyond the outermost used layer; backdrill is not modelled.
- D-032: crosstalk screen uses K/(1+(D/H)^2) (Johnson & Graham ch. 5) with K = min(1, L/Lsat).
- D-033: a decoupling capacitor belongs to the nearest device; capacitors that are too far are not counted.

## Risks and open points
- Crosstalk values are upper bounds. Without a field solver they can over-report; phase 5 adds one.
- kicad-cli is still not run in CI or in this container → the owner runs `pytest -m kicad` locally.
- DDR3 pack values are `verified: false` → the owner checks them against UG586.

## Next
- phase-3/05-fpga-pins-xdc, then 06-phase3-gate.
- Needed from the user: nothing now; phase-4/01 needs approval of the reference board license.
