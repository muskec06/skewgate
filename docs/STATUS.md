# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-69/03-release-0250](steps/phase-69/03-release-0250.md)
**Report counter:** 2/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-27-phase-68-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68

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
| 68 | Faster on large boards | 5 | done (gate PASS) |
| 69 | Pads that meet, files read faster | 4 | active |

## Phase 69 — Pads that meet, files read faster

| Step | State | Commit |
| --- | --- | --- |
| [01-pads-that-meet](steps/phase-69/01-pads-that-meet.md) | done | 70e6c45 |
| [02-files-read-faster](steps/phase-69/02-files-read-faster.md) | done | c4e8a48 |
| [03-release-0250](steps/phase-69/03-release-0250.md) | pending | |
| [04-phase69-gate](steps/phase-69/04-phase69-gate.md) | pending | |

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

### 02-files-read-faster — done (c4e8a48)
- What exists: board/sexpr.py `parse` takes a list of atoms, with or without a string at its end, as one token; load.py `_OFF_COPPER` drops graphics on layers that are no copper before parsing; ipc2581.py `_NAMELESS`, `_DRAWN`, ElementTree's own `find`/`findall`/`iter`, nets in a dict
- Next step will use: pyproject version, CHANGELOG, tests/data/findings-0.24.0.json by the code of 0.24.0 (cda3779), docs/steps/phase-68/04 as the pattern
- Run: uv run pytest -q tests/test_sexpr.py tests/test_board_load.py tests/test_ipc2581.py
- Open/problem: CPU time, one process per core: the five slowest KiCad files 15.7 -> 4.9 s, the five slowest IPC-2581 files 22.6 -> 12.6 s, all 248 files 214 -> 147 s; every board model and error message is the same. A reader of graphics off copper (a board outline, say) must first take that layer out of `_OFF_COPPER`

### 01-pads-that-meet — done (70e6c45)
- What exists: board/graph.py `pads_meet`, `_cores`, `_core_gap`; `_pad_item` gives round pads their `corner` and turned pads a box as wide as they are; tests in tests/test_connectivity.py
- Next step will use: board/sexpr.py, load.py, ipc2581.py; 247 public files with 5 s and more for the slowest (testcase1-revc-full.xml, data-center-rdimm-ddr4-tester)
- Run: uv run pytest -q tests/test_connectivity.py
- Decision: D-291 (pads by their shapes, edge on edge counts)
- Open/problem: 55 of 247 public files name more open places in t1.open_net (419 nets, 10 of them named for the first time), no other check changes, no file without an open net gets one. On the files that KiCad lists in full 38 of 42 changed nets have KiCad's count (0 before); the other 4 are nearer: KiCad counts loose vias and tracks, and one thermal pad edge on edge with round corners. The release note (69/03) must say this. gate_phase68.py `_plain` can drop its rule for the order of two pads

### 05-phase68-gate — done (cda3779)
- What exists: scripts/gate_phase68.py (`joins`, `pairs`, `speed`) -> evals/phase68_gate.json PASS; phase-69 step files; phase report
- Next step will use: docs/steps/phase-69/01-pads-that-meet.md; board/graph.py `_touch`, `in_pad`, `pad_corners`, `_overlap`; gate_phase68.py `_plain` keeps the order of two pads and can lose that afterwards
- Run: python3 scripts/run_gates.py 68
- Decision: D-290 (phase 69)
- Open/problem: `touches` of two pads depends on their order and can join pads 0.46 mm apart (older than this phase); no net of the nine boards depends on it, nets of 15 public files do
