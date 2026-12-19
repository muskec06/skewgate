# skewgate progress report — 2026-12-19 — phase 22 phase end

At most 40 lines. Raw data: `python3 scripts/progress.py`, evals/phase22_gate.json, evals/gate_runs.json.

## Summary
Phase 22 (Onboarding II) passed its gate. Rule packs now match nets on KiCad sub-sheets, so
`constraints init` finds the ddr3 pack on butterstick; `init --compare` shows how a hand-written
file differs from the board's skeleton; `skewgate doctor` says which tiers this machine can run
and what a missing tool leaves out.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 01-hierarchical-nets | 92f5c09 | sheet path goes into the pack prefix; butterstick gets ddr3 + /FPGA-DDR3L/ (D-116) |
| 02-init-compare | 2d8cec7 | compare on matched nets, references, layers, endpoints; not limits (D-117) |
| 03-doctor | 4f182f1 | one line per tool with its effect; exit 1 when a tier cannot fully run (D-118) |
| 04-phase22-gate | see STATUS | Gate 22 PASS; gates 5, 8-21 rerun fresh; phase 23 defined |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 348 fast + 12 slow/kicad/package green | 334 + 12 | green |
| Boards where init finds a memory pack | 4 of 4 | 3 of 4 | all |
| `--compare` group lines, DDR4 / artix | 0 / 1 (DDR3_CS, deliberate) | n/a | documented only |
| `doctor` in the container | exit 0, every tier can run | n/a | 0 |
| Quick-start commands with the stated exit | 6 of 6 | 5 of 5 | all |

## New decisions
- D-116: pack regexes match after the sheet path; the path joins the prefix.
- D-117: what `init --compare` compares (not limits).
- D-118: `skewgate doctor` items, effects and exit code.
- D-119: phase 23 = Second FPGA vendor (Lattice ECP5 pack).

## Risks and open points
- butterstick: LDQS/UDQS and LDM/UDM fit no ddr3 pattern, and ddr3 values are Xilinx MIG → phase 23.
- DDR4 tester: init sees more plane nets on In3/In8/In10 than the file lists (reported, not changed).
- Container kicad-cli is 9.0.9; the project targets KiCad 10 (doctor prints the version only).
- T1 margin on the reference board stays small; gate 19 took about 33 min.

## Next
- phase-23: 01 ecp5-ddr3 pack (L/U lanes), 02 init picks it, 03 butterstick from the pack, 04 gate.
- Needed from the user: nothing.
