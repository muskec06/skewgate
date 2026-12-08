# skewgate progress report — 2026-12-08 — phase 8 interim

At most 40 lines. Raw data: `python3 scripts/progress.py` and the last eval result.

## Summary
Phase 8 has its tool environment, a third board (ButterStick, 40 true / 0 false findings) and,
new since the last report, a coupled-line solver: same-layer crosstalk sections are now solved,
so gate 5 part 3 (T2 screen >= solved coupling) runs. On three DQ sections of the DDR4 board the
screen gives 30–36 % and the 2D solve 6.7–8.7 %: the screen stays an upper bound, about 4x high.

## Finished steps (this period)
| Step | Commit | One sentence |
| --- | --- | --- |
| 02-tool-environment | 2cd59e8 | kicad-cli and openEMS in the cloud environment; IPC-2581 reader name fixes |
| 04a-third-board-add | 684f2c5 | ButterStick (CERN-OHL-1.2) fetched and read; KiCad 6 files accepted |
| 04b-third-board-triage | a68e796 | Lattice-sourced constraints, all tiers run, every finding triaged |
| 03b-coupled-line-solver | (this push) | 2D electrostatic coupled-line solve, within 0.5 % of Cohn's closed form |

## Measurements
| Metric | Value | Previous | Target |
| --- | --- | --- | --- |
| Test count / state | 235 passed + 11 slow/kicad / green | 226 / green | green |
| Coupled solve vs Cohn (3 stripline cases) | within 0.5 % (Kb) | — | < 1 % |
| Gate 5 part 3 (DDR4, top 3 DQ sections) | PASS: screen 30–36 % >= solved 6.7–8.7 % | not available | PASS |
| Gate 5 overall | rerun in progress (parts 1–2 unchanged) | FAIL | PASS |
| ButterStick tiers 1–3 | 6.4 s, 40 true / 0 false | — | 0 false |

## New decisions
- D-055: ButterStick as third board (owner approved).
- D-056: IPC-2581 reader undoes exporter name suffixes.
- D-057: T3 impedance solve: graded mesh, long-line Z0 = sqrt(min·max) of |Z_in|.
- D-058: zone contact counts copper reach; via ring overlapping a pad joins it.
- D-059: KiCad 6 board files accepted.
- D-060: crosstalk sections solved by our own 2D electrostatic solve, not openEMS.

## Risks and open points
- The T2 crosstalk screen is about 4x conservative on DDR4 DQ → a later step can calibrate K
  from the 2D solve (owner decides whether the screen may be less conservative).
- Pack and board limits are still `verified: false` → owner checks the 21 limits (step 01).
- Gate 4 needs the Vivado `pkg_delays.csv` → owner.

## Next
- Rerun gates 4, 5, 6 and 8 once the owner items arrive; phase 8 report and phase 9 proposal.
- Needed from the user: confirm the 21 pack/board limits; send the Vivado `pkg_delays.csv`.
