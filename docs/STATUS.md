# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-68/04-release-0240](steps/phase-68/04-release-0240.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-26-phase-67-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67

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
| 65 | Files without a DRC | 4 | done (gate PASS) |
| 66 | Copper where the file has it | 4 | done (gate PASS) |
| 67 | Nothing left unread | 5 | done (gate PASS) |
| 68 | Faster on large boards | 5 | active |

## Phase 68 — Faster on large boards

| Step | State | Commit |
| --- | --- | --- |
| [01-joins-faster](steps/phase-68/01-joins-faster.md) | done | 799785d |
| [02-slowest-checks](steps/phase-68/02-slowest-checks.md) | done | 6ee5ea8 |
| [03-shorter-gate-chain](steps/phase-68/03-shorter-gate-chain.md) | done | a0270ba |
| [04-release-0240](steps/phase-68/04-release-0240.md) | pending | |
| [05-phase68-gate](steps/phase-68/05-phase68-gate.md) | pending | |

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

### 03-shorter-gate-chain — done (a0270ba)
- What exists: scripts/shared_runs.py (`sources`, `source_state`, `project_state`, `_alone`), scripts/run_gates.py `waiting`, gate_phase57.py `Loaded` (reads a board when a part first asks for it), gate_alone.py `reader_and_tier2`
- Next step will use: phase-67/04 as the pattern; tests/data/findings-0.23.0.json by the code of 0.23.0
- Run: python3 scripts/run_gates.py 5 $(seq 8 67)
- Decision: D-289
- Open/problem: wall time of gates 5 and 8-67: 27.1 min before, 24.8 with nothing stored, 21.8 when the files of the openEMS solver did not change (its 208 s are taken again only then). No part, case or limit changed; 10,548 gate values are the same. Never import numpy before skewgate in scripts/: one solve took 13 min instead of 30 s

### 02-slowest-checks — done (6ee5ea8)
- What exists: shorts.py `_Depths`, `_boxes`; planes.py `Planes.over` with sorted points from `MANY` areas on; graph.py `inside`, `nearest_edge` take `Floats | Edges`; tests in tests/test_joints.py
- Next step will use: scripts/run_gates.py, scripts/gate_alone.py, scripts/shared_runs.py; evals/gate_runs.json (alone 700 s, gates 45, 46, 64-67, 19)
- Run: uv run pytest -q tests/test_joints.py
- Decision: D-288
- Open/problem: CPU s before -> after (the machine is noisy): t1.short 4.5 -> 2.5, 3.2 -> 1.3, 2.0 -> 1.0 (testcase1, 5, 6); t1.open_net 4.1 -> 2.1, t1.stale_fill 2.4 -> 1.6 (sdrgen2). Left alone: t2.impedance 4-6 s on flyby-fixture, all in the field solver; loading a file now takes longer than any check (up to 4 s)

### 01-joins-faster — done (799785d)
- What exists: graph.py `Edges` (`near`, `beside`, blocks), `_overlap`, `on_area`, `_zone_joints`, `touching_pairs(items, zones=True)`; track_stub.py `_held`; tests/test_joints.py
- Next step will use: own time per check without kicad.drc: t1.short, t1.stale_fill, t2.reference_plane, t2.impedance take 1-6 s each on the largest; `board/shorts.py` `_parts`, `_overlaps`; `board/foreign.py`; `board/planes.py`
- Run: uv run pytest -q tests/test_joints.py
- Decision: D-287 (edges in blocks, one table per zone)
- Open/problem: CPU time on 224 files, all answers the same: pairs 396 -> 106 s, islands 119 -> 77 s (not halved: thousands of small fills), track stubs 556 -> 189 s, via stubs 393 -> 30 s
