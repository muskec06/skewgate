# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-58/03b-release-0150](steps/phase-58/03b-release-0150.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-25-phase-57-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57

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
| 58 | What the reader leaves out | 5 | active |

## Phase 58 — What the reader leaves out

| Step | State | Commit |
| --- | --- | --- |
| [01-what-is-not-read](steps/phase-58/01-what-is-not-read.md) | done | 0af9ba5 |
| [02-read-them](steps/phase-58/02-read-them.md) | done | 7e7019d |
| [03-two-readers](steps/phase-58/03-two-readers.md) | done | 6441b2a |
| [03b-release-0150](steps/phase-58/03b-release-0150.md) | pending | |
| [04-phase58-gate](steps/phase-58/04-phase58-gate.md) | pending | |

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

### 03-two-readers — done (6441b2a)
- What exists: ipc2581.py `_shapes`, `_rounded`, `_area`; coverage.py `_default_stack`; load.py `_track_layer`; tests/test_ipc_shapes.py
- Next step will use: findings-0.14.0.json written by the 0.14.0 code (e947af7), CHANGELOG, docs/review.md
- Run: uv run pytest -q tests/test_ipc_shapes.py; uv run pytest -q -m kicad tests/test_reader_equivalence.py
- Decision: D-257 (what the IPC-2581 reader takes; a stackup nobody entered is named; an empty board is an error)
- Checked: 88 public boards read twice; every difference in findings comes from the export
- Open/problem: 0.15.0 release step added before the gate (03b), as findings changed in 58/01 and 58/02

### 02-read-them — done (7e7019d)
- What exists: graphics.py `drawn_pad`, `pad_zones`; graph.py `pad_corners`, `zones_overlap` (common edge); `Zone.drawn`
- Next step will use: tests/test_reader_equivalence.py; board/ipc2581.py; `kicad-cli pcb export ipc2581`
- Run: uv run pytest -q tests/test_board_graphics.py tests/test_zone_arrays.py
- Decision: D-256 (custom pads by their shape; joints of pads and fills)
- Checked: open nets of 104 public boards against KiCad: only explained differences left; nine boards here unchanged
- Open/problem: back-drilled vias are named, not subtracted (no board seen has one); findings change: release note needed (0.15.0)

### 01-what-is-not-read — done (0af9ba5)
- What exists: board/graphics.py `copper_graphics`, `unread`; `Board.unread`; the line in report/coverage.py; tests/test_board_graphics.py
- Next step will use: `unread` (kinds to read next: custom pads, drill offset, backdrill); docs/triage/blind-runs.md problem 30
- Run: uv run pytest -q tests/test_board_graphics.py
- Decision: D-255 (drawn copper with a net is copper)
- Checked: findings of the nine boards here unchanged; open nets on 104 public boards against KiCad's unconnected items: 2757 the same
- Open/problem: about 24 nets open for skewgate alone, about 30 for KiCad alone (some on DDR nets): step 02
