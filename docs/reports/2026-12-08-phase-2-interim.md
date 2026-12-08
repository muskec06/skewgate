# skewgate progress report — 2026-12-08 — phase 2 interim

## Summary
Four of five phase-2 steps are done: typed constraints schema with units and
cited sources, .kicad_dru emitter, .kicad_pro net-class patch and the first
rule packs (DDR3, Artix-7). The DDR3 pack's values are all marked
`verified: false`: they need the owner's check against UG586 before use.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 01-constraints-schema | 908895a | constraints.yaml v1: every limit has value, unit and source; errors with file:line |
| 02-dru-emitter | 898f9cd | KiCad custom rules with a source comment per rule; golden-file tests |
| 03-netclasses-tuning | 26cbb84 | Dry-run/apply JSON patch for .kicad_pro net classes; tuning profiles reported, not written |
| 04-rule-packs | 9b76ba6 | ddr3/artix7 packs, lane groups derived from net names, unverified limits counted |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 120 passed, 3 kicad skipped / green | 84 / green | green |
| T1 on generated 5,000-segment board | 0.15 s | 0.19 s | < 10 s |
| False alarms on fixtures (tier 1) | 0 | 0 | 0 |
| Pack limits verified by the owner | 0 of 10 (ddr3) | — | all used limits |

## New decisions
- D-026: limit format {value, unit, source}, units converted on load
- D-027: .kicad_dru layout, ps units, glob expansion, inexpressible limits as comments
- D-028: .kicad_pro patch workflow; tuning profiles not written until the KiCad 10 key is verified
- D-029: rule-pack format, override order, `verified` flag

## Risks and open points
- DDR3 values come from memory of UG586 with an unconfirmed revision → owner verification needed before relying on findings
- KiCad 10 syntax for ps units, '#' comments in .kicad_dru and the tuning-profile project key are unverified (no kicad-cli here)
- Package flight time still excluded from skew

## Next
- 05-phase2-gate, then phase 3 (T2 checks)
- Needed from the user: check the ddr3.yaml values against UG586 (or send the document); run `uv run pytest -q -m kicad` on a KiCad 10 machine; confirm D-016
