# skewgate progress report — 2026-12-28 — phase 73 interim

At most 40 lines. Raw data: `python3 scripts/progress.py`, docs/triage/pack-sources.md ("LPDDR5 and DDR5").

## Summary
A board is judged by the limits of the part that has the memory's data nets, and LPDDR5 and DDR5 have limits for the first time, from
AMD's Versal guide UG863 v1.12. Five public boards with these memories were tried. None has a Versal part, so its limits are a
comparison there, and init says so.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 73/01 memory-owner | 7a4e726 | the limits follow the part with the memory's data nets, per bus |
| 73/02 lpddr5-sources | 30244b5 | UG863 v1.12 chosen: the only open guide found with both tables as text |
| 73/03a lpddr5-pack | 0f6adee | LPDDR5 by its balls or names, two groups per byte |
| 73/03b ddr5-pack | 74e72ae | DDR5 soldered or in a DIMM slot, halves, nibbles and a shared clock |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 1366 fast + 45 kicad, green | 1293 fast + 45 kicad (phase 72 interim) | green |
| T1 / T2 wall, reference board | not measured again; gate 73 does | 2.9 s / 9.2 s | < 10 s / < 300 s |
| Largest DDR5 board, T1 / T2 | about 6 s / 37 s | - | < 10 s / < 300 s |
| Public files where 73/03b changes init | 2 of 247, one DDR5 board in two formats | - | explained |
| Seeded faults detected, DDR5 pack | 14 of 14 | - | all |

## New decisions
- D-304: limits of the part with the memory's data nets
- D-305, D-306: UG863 as source; LPDDR5 bytes against WCK and RDQS, skews count the package
- D-307: DDR5 by names, halves and nibbles; AMD's longest lengths are for the trace alone

## Risks and open points
- No open board with Versal and LPDDR5 or DDR5 was found: the packs are tested on fixtures and on boards for other controllers.
- UG863 asks for blind or back-drilled vias with LPDDR5 and recommends them for DDR5; no check judges that.
- DDR5 is not read by its balls. Nets named after nothing get no groups, and init says so.

## Next
- 73/04 release 0.29.0, 73/05 gate and phase report
- Needed from the user: nothing now; at the gate a pilot board, another family or a stop.
