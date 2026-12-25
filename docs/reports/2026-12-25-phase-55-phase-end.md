# skewgate progress report — 2026-12-25 — phase 55 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase55_gate.json, CHANGELOG.md.

## Summary
Phase 55 (Other FPGA makers) passed its gate. DDR3 on Altera and Gowin and LPDDR4 on Efinix are checked against the maker's own numbers.
The sixth blind round found that SDR SDRAM and PSRAM got DDR3 limits; they no longer do.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 55/01 maker-sources | 876c713 | documents of Altera, Efinix and Gowin read; Lattice Nexus and Efinix Trion have no usable numbers |
| 55/02 maker-packs | 2b811df | altera-ddr3, altera-ddr3-balanced, efinix-lpddr4, gowin-ddr3 |
| 55/03 maker-boards | ba19080 | six public boards; no DDR pack without strobes (D-246) |
| 55/04 phase55-gate | b533d8f | gate PASS; phase 56 written |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 918 fast + 40 kicad, green | 879 fast + 40 kicad | green |
| Limits of the four new packs that differ from the source table | 0 | - | 0 |
| Boards of all blind rounds whose constraints changed with D-246 | 1 of 105, a HyperRAM board | - | explained |
| T1 / T2 wall, reference board | 5.0 s / 8.5 s | 6.0 s / 9.9 s | < 10 s / < 300 s |
| Own findings of a tier 2 run, nine boards | 461 true, 31 undecided, 0 false | 0 false | none false |
| Gates 5, 8-54, wall time | 21.6 min | 20.2 min | < 30 min |

## New decisions
- D-245 packs of the makers; D-246 no DDR pack without strobes; D-247 phase 56.

## Risks and open points
- No public KiCad board with DDR3 beside an Altera or Gowin part was found; those packs are tested on built boards only.
- Altera and Efinix call their numbers recommendations or reference values; the packs say so.
- DDR4 on Arria 10 still gets AMD's limits, with a note.

## Next
- 56/01 own findings first; 56/02 cited before guessed; 56/03 release 0.13.0; 56/04 gate. Needed from the user: nothing.
