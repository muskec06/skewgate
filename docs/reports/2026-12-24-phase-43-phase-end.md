# skewgate progress report — 2026-12-24 — phase 43 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase43_gate.json.

## Summary
Phase 43 (planes as filled) passed its gate. The plane checks now use the copper that KiCad filled, not the outline of
each zone. That was a blind spot: zynq7035-som had no reference plane finding and has 196 now, 107 of them errors, because
clearance holes of its vias run into each other and leave slots in the ground planes. KiCad's own plot shows them.
Earlier versions could not see such gaps on any board. Files without stored fills are still checked by outline, and say so.
## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 43/01 read-zone-fills | 10bd3a7 | fills in the board model |
| 43/02 reference-over-fills | b4b62bc | gaps in one piece over the filled copper |
| 43/03 connectivity-over-fills | a230e2e | open nets and return vias use the fills |
| 43/04 phase43-gate | cf9b3cd | gate PASS; phase 44 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 646 fast + 39 kicad | 639 fast + 39 kicad | green |
| T1 wall, reference board | 5.0 s | 5.4 s | < 10 s |
| T2 wall, reference board | 9.8 s | 9.1 s | < 300 s |
| Point test against a second reader, 680000 points | 0 differ | - | 0 |
| Reference plane findings, five boards with fills | 254, 130 errors | 25 | each confirmed in the raw file |
| Open nets, skewgate / KiCad 10, five boards | 1 (explained) / 0 | same | none unexplained |
| Own findings of a tier 2 run, seven boards | 488: 457 true, 31 undecided | 259 | none open |
| Gate reruns (5, 8-43), run times added up | 34 min | 34 min | < 45 min |

## New decisions
- D-203 fills; D-204 what a gap is; D-205 phase 44.

## Risks and open points
- A fill older than the last routing cannot be seen from the file. Tracks over a supply plane count as gaps when only GND is named.

## Next
- 44/01 name the copper in the gap; 44/02 board map; 44/03 version 0.9.0; 44/04 gate. From the user: nothing.
