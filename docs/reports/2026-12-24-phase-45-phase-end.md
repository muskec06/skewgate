# skewgate progress report — 2026-12-24 — phase 45 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase45_gate.json.

## Summary
Phase 45 (sound input) passed its gate. The plane checks rest on the zone fills stored in the board file; a new check now says
when the board was changed after the last fill. `constraints init` finds plane layers from the filled copper. The last
crosstalk case solved without its solder mask has it now.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 45/01 stale-fills | 625fd0b | t1.stale_fill: copper of one net inside the fill of another |
| 45/02 planes-in-init | 8adb37e | plane layers from the fills, split supplies counted together |
| 45/03 broadside-under-mask | fefb3c3 | mask on outer strips over an inner strip |
| 45/04 phase45-gate | ef096be | gate PASS; phase 46 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 654 fast + 39 kicad | 649 fast + 39 kicad | green |
| T1 wall, reference board | 4.8 s | 4.8 s | < 10 s |
| T2 wall, reference board | 7.4 s | 7.6 s | < 300 s |
| Via written into a ground fill, boards with fills | found on 5 of 5 | - | all |
| Stale fills on the committed boards | 0 | - | 0 |
| KiCad's DRC on the same via (zynq7020-som) | clearance and hole_clearance | - | reported |
| Mask on broadside pairs, 24 cross-sections | Kb +2.5 to +15.0 % | not modelled | - |
| Own findings of a tier 2 run, seven boards | 488: 457 true, 31 undecided | same | none open |
| Gate reruns (5, 8-45), run times added up | 31 min | 38 min | < 45 min |

## New decisions
- D-207 stale fills; D-208 flat mask; D-209 phase 46.

## Risks and open points
- A fill that became too small because copper went away is not seen. No board here has a broadside outer pair.

## Next
- 46/01 what forms a slot; 46/02 IPC-2581 planes; 46/03 shorter gate chain; 46/04 gate. From the user: nothing.
