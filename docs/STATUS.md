# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-65/03-release-0210](steps/phase-65/03-release-0210.md)
**Report counter:** 2/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-25-phase-64-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 5 | done |
| 1 | T1 fast checks | 6 | done |
| 2 | Constraint compiler | 5 | done |
| 3 | T2 checks | 6 | done |
| 4 | Reference board | 5 | done (gate PASS with the owner's pkg_delays.csv, D-096) |
| 5 | T3 + DDR4 | 5 | done (gate PASS) |
| 6 | ECAD interop | 5 | done (gate PASS) |
| 7 | Product | 6 | done |
| 8 | Field validation | 7 | done (gate PASS) |
| 9 | Accuracy | 5 | done (gate PASS; HDI deferred, D-067) |
| 10 | Coverage | 4 | done (gate PASS) |
| 11 | Solver reach | 4 | done (gate PASS) |
| 12 | Hardening | 4 | done (gate PASS) |
| 13 | Release readiness | 4 | done (gate PASS) |
| 14 | Coverage II | 4 | done (gate PASS) |
| 15 | Workflow | 4 | done (gate PASS) |
| 16 | Review speed | 4 | done (gate PASS) |
| 17 | Review in CI | 4 | done (gate PASS) |
| 18 | Speed II | 4 | done (gate PASS) |
| 19 | Repeatability | 4 | done (gate PASS) |
| 20 | Transparency | 4 | done (gate PASS) |
| 21 | Onboarding | 4 | done (gate PASS) |
| 22 | Onboarding II | 4 | done (gate PASS) |
| 23 | Second FPGA vendor | 4 | done (gate PASS) |
| 24 | ECP5 pins | 5 | done (gate PASS) |
| 25 | Two ranks | 4 | done (gate PASS) |
| 26 | Fly-by | 4 | done (gate PASS) |
| 27 | Fly-by II | 7 | done (gate PASS) |
| 28 | DIMM and naming | 4 | done (gate PASS) |
| 29 | Outer-layer delay | 4 | done (gate PASS) |
| 30 | Stackup tolerance | 4 | done (gate PASS) |
| 31 | Release 0.4.0 | 4 | done (gate PASS) |
| 32 | Crosstalk along the route | 4 | done (gate PASS) |
| 33 | Rules in KiCad | 5 | done (gate PASS) |
| 34 | Release 0.5.0 | 4 | done (gate PASS) |
| 35 | Field validation II | 4 | done (gate PASS) |
| 36 | One signal, Zynq pins | 4 | done (gate PASS) |
| 37 | Release 0.6.0 | 4 | done (gate PASS) |
| 38 | Solve instead of screen | 4 | done (gate PASS) |
| 39 | Every section solved | 4 | done (gate PASS) |
| 40 | Solved on every change | 4 | done (gate PASS) |
| 41 | Tolerance and ranking | 4 | done (gate PASS) |
| 42 | What would meet the limit | 4 | done (gate PASS) |
| 43 | Planes as filled | 4 | done (gate PASS) |
| 44 | Release 0.9.0 | 4 | done (gate PASS) |
| 45 | Sound input | 4 | done (gate PASS) |
| 46 | Planes to act on | 4 | done (gate PASS) |
| 47 | UltraScale+ | 7 | done (gate PASS) |
| 48 | Release 0.10.0 | 4 | done (gate PASS) |
| 49 | Blind runs | 9 | done (gate PASS) |
| 50 | Third round, release 0.11.0 | 5 | done (gate PASS) |
| 51 | DDR4 and x8 by the balls | 4 | done (gate PASS) |
| 52 | LPDDR4 | 4 | done (gate PASS) |
| 53 | PolarFire and an LPDDR4 board | 4 | done (gate PASS) |
| 54 | PolarFire DDR and 0.12.0 | 4 | done (gate PASS) |
| 55 | Other FPGA makers | 4 | done (gate PASS) |
| 56 | What the report says first | 4 | done (gate PASS) |
| 57 | Measured without a limit | 5 | done (gate PASS) |
| 58 | What the reader leaves out | 5 | done (gate PASS) |
| 59 | Files from other tools | 6 | done (gate PASS) |
| 60 | Everyday use with other tools | 4 | done (gate PASS) |
| 61 | Places, sizes, release | 4 | done (gate PASS) |
| 62 | Honest connections | 4 | done (gate PASS) |
| 63 | Copper that leads nowhere | 4 | done (gate PASS) |
| 64 | How close to the limit | 4 | done (gate PASS) |
| 65 | Files without a DRC | 4 | active |

## Phase 65 — Files without a DRC

| Step | State | Commit |
| --- | --- | --- |
| [01-shorts](steps/phase-65/01-shorts.md) | done | 632b860 |
| [02-shorts-on-public-boards](steps/phase-65/02-shorts-on-public-boards.md) | done | 9cba863 |
| [03-release-0210](steps/phase-65/03-release-0210.md) | pending | |
| [04-phase65-gate](steps/phase-65/04-phase65-gate.md) | pending | |

## Open items

- T1 budget: met; reference board 7.4 s, 6.9 s with a mask range in both values (gate 30 rerun in 35/03).
- Phase 4: Vivado `pkg_delays.csv` is user data outside git; a fresh container needs it again for gate 4 (D-096).
- t2.crosstalk judges no committed board (D-158, D-161): no cited DDR noise limit; with a rise time alone it lists the largest noise (D-197). Stubs, loops and nets with over 8 pads still count all pieces as if in one place.
- The environment setup script was refreshed for KiCad 10; not yet seen in a fresh container.
- Decided (owner delegated): no package-index release for now (D-093).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- openEMS lumped-port coupled-line runs (NEXT probes, then even/odd mode Z_in): Z_even = Z_odd even at a 0.05 mm gap; replaced by the 2D electrostatic solve (D-060)

## Handoff notes (last 3)

### 02-shorts-on-public-boards — done (9cba863)
- What exists: board/rings.py `with_rings`; Via.rings, Pad.rings, Pad.offset, Pad.corner_ratio, Board.marks_net_ties; table and items 50-53 in docs/triage/blind-runs.md
- Next step will use: CHANGELOG "Unreleased"; phase-64/03 as the pattern; code of 0.20.0 (fbb72b7) for the old report
- Run: uv run pytest -q tests/test_short.py tests/test_ipc_shapes.py
- Decision: D-278 (edge on edge counts; free pads on which two nets meet; pads of one part on each other are a tie where the file has no word for it)
- Open/problem: pads of a drawn shape are not looked at (6517 of 8111 on testcase 1, the note counts them); the other checks still take a shifted pad at its hole
- Open/problem: kicad-cli did not finish the IPC-2581 export of artix-dc-scm and data-center-dram-tester in 20 min

### 01-shorts — done (632b860)
- What exists: board/shorts.py `shorts(board) -> (list[Short], pads of unknown shape)`; checks/t1/short.py; Pad.free (KiCad pin type free)
- Next step will use: scratchpad list of public boards or a new crawl; kicad-cli pcb drc `shorting_items` and `tracks_crossing` (the latter also counts tracks of zero length, false on zynq7020-som)
- Run: uv run pytest -q tests/test_short.py
- Decision: D-277 (0.01 mm, warning where a net has one pad, net ties and free pins left out)
- Open/problem: copper without a net is not looked at (KiCad names two solder-jumper bridges on butterstick); IPC-2581 marks no net ties

### 04-phase64-gate — done (fbb72b7)
- What exists: scripts/gate_phase64.py -> evals/phase64_gate.json PASS; shared_runs.py `source_state`; phase-65 step files; phase report
- Next step will use: docs/steps/phase-65/01-shorts.md; board/graph.py `touches`, `net_items`, `_near_pairs`; checks/t1/stale_fill.py; Board.joins
- Run: python3 scripts/run_gates.py 64
- Decision: D-275 (openEMS result kept), D-276 (phase 65)
- Open/problem: do not delete out/shared-runs before a gate run, stale results are not used and the openEMS one saves 5 min
