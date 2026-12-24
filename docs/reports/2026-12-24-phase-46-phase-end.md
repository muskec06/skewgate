# skewgate progress report — 2026-12-24 — phase 46 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py` and evals/phase46_gate.json.

## Summary
Phase 46 (planes to act on) passed its gate. A slot in a ground plane now comes with its cause, two vias whose clearance holes
meet, and the clearance at which copper stays between them. KiCad confirms it: refilled with that value, zynq7035-som has
no slot left. IPC-2581 files (Altium, Allegro) get the same plane checks as KiCad files; tried on exports of KiCad only.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 46/01 what-forms-the-slot | 3a6d188 | the two holes, their clearance and the one that is needed |
| 46/02 ipc2581-planes | bebb357 | contours and cutouts read as filled copper |
| 46/03 gate-chain-time | ac19c98 | times measured once and shared; more gates side by side |
| 46/04 phase46-gate | a8c5bb7 | gate PASS; phase 47 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 658 fast + 39 kicad | 654 fast + 39 kicad | green |
| T1 / T2 wall, reference board | 5.1 s / 8.1 s | 4.8 s / 7.4 s | < 10 s / < 300 s |
| Named slots confirmed in the raw file | 61 of 61 | - | all |
| Refilled at 0.111 mm: slots; plane errors | 61 -> 0; 64 -> 0 | - | no slot left |
| KiCad file against IPC-2581, three boards | 197 plane, 105 return via findings (1 mm trial limit), 0 differ | - | 0 |
| Own findings of a tier 2 run, seven boards | 488: 457 true, 31 undecided | same | none open |
| Gates 5, 8-45, wall time | 26.9 min | 27.9 min | < 30 min |

## New decisions
- D-210 slots; D-211 IPC-2581 fills; D-212 phase 47. 43 plane errors of zynq7035-som became warnings (one hole, not a slot).

## Risks and open points
- kicad-cli does not finish the IPC-2581 export of two boards; no Altium or Allegro export was at hand.

## Next
- 47/01 I/O standards; 47/02 init; 47/03 a board; 47/04 gate. From the user: an IPC-2581 export from Altium would help, not needed.
