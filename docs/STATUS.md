# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** waiting for the owner — 01 (board-level limits and the DDR3 pair-skew / impedance-tolerance rows; packs now read verbatim, D-061), 03 (Vivado pkg_delays.csv for gate 4), then rerun 05
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-08-phase-8-interim.md
**Finished phases:** 0, 1, 2, 3, 4 (gate open, D-041), 5 (gate PASS 2026-12-08), 6 (gate open, D-049), 7

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 5 | done |
| 1 | T1 fast checks | 6 | done |
| 2 | Constraint compiler | 5 | done |
| 3 | T2 checks | 6 | done |
| 4 | Reference board | 5 | done (gate open) |
| 5 | T3 + DDR4 | 5 | done (gate open) |
| 6 | ECAD interop | 5 | done (gate open) |
| 7 | Product | 6 | done |
| 8 | Field validation | 5 | active |

## Phase 8 — Field validation

| Step | State | Commit |
| --- | --- | --- |
| [01-pack-source-check](steps/phase-8/01-pack-source-check.md) | partial (packs verified from PDFs; board limits wait for the owner) | b06ec1e |
| [02-tool-environment](steps/phase-8/02-tool-environment.md) | done | 2cd59e8 |
| [03-close-open-gates](steps/phase-8/03-close-open-gates.md) | partial (gates 5, 6 PASS; 4 waits for the owner) | c145c24 |
| [03b-coupled-line-solver](steps/phase-8/03b-coupled-line-solver.md) | done | b3031f2 |
| [04a-third-board-add](steps/phase-8/04a-third-board-add.md) | done | 684f2c5 |
| [04b-third-board-triage](steps/phase-8/04b-third-board-triage.md) | done | a68e796 |
| [05-phase8-gate](steps/phase-8/05-phase8-gate.md) | partial (script runs: FAIL, owner items) | ba6970e |

## Open items

Carried over (gates open; 5 and 6 now PASS): phase 4 (D-041) needs the owner's Vivado
`pkg_delays.csv` for [02b-package-delays](steps/phase-4/02b-package-delays.md).
Owner reminder (asked 2026-12-08): remind the owner about the Vivado `pkg_delays.csv` at each phase gate.

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 01-pack-source-check — partial (b06ec1e)
- What exists: docs/triage/pack-sources.md (verbatim reads of UG586 v4.2, UG583 v1.29, UG471 v1.10), rules/{ddr3,ddr4,artix7}.yaml verified/corrected
- Next step will use: owner answers for board limits; `python3 scripts/gate_phase8.py`
- Run: uv run pytest -q tests/test_packs.py
- Decision: D-061 (verbatim PDF read verifies; ddr4 corrected to 10 ps / 2 ps / 39-76 ohm)
- Open/problem: DDR3 2 ps pair limit not in UG586; DDR3 impedance tolerance not on page; 39 DDR4 lane findings (5-10 ps) dropped
- Left: owner: 10 board-level limits, DDR3 pair/tolerance rows

### 03b-coupled-line-solver — done (b3031f2)
- What exists: skewgate/sim/coupled.py (CoupledLine, solve_coupled, solve_extrapolated → CoupledResult.kb/z_even/z_odd), select.coupled_line_from_board, t3.field_solve crosstalk findings, gate 5 part 3
- Next step will use: `solve_extrapolated(CoupledLine(w, gap, h, er, copper, top))`; Section.coupled/factor/group
- Run: uv run pytest -q -m slow tests/test_coupled.py && uv run python scripts/gate_phase5.py
- Decision: D-060 (own 2D solve, not openEMS, for crosstalk)
- Open/problem: T2 screen about 4x above the solve on DDR4 DQ (calibration candidate); gate 5 PASS (T1-T3 381 s, 52 true / 0 false, part 3 3/3); gate 8 FAIL only on owner items (21 limits, gate 4)

### 05-phase8-gate — partial (ba6970e)
- What exists: scripts/gate_phase8.py → evals/phase8_gate.json: FAIL (packs 21 limits unverified; gate 4 open; gate 5 part 3 n/a; gate 6 PASS; ButterStick 40 true / 0 false, 6.4 s)
- Next step will use: owner answers; then `uv run python scripts/gate_phase{4,5,6,8}.py`
- Run: uv run python scripts/gate_phase8.py
- Decision: none
- Open/problem: board-level "skewgate triage screen" limits can only be accepted by the owner, not verified from a document
- Left: owner verifies pack limits (01); Vivado CSV → phase-4/02b; gate 5 part 3 needs a coupled-line solver (new check) or owner acceptance; phase report and phase 9 proposal after the gate
