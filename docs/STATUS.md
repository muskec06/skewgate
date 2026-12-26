# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-67/04-release-0230](steps/phase-67/04-release-0230.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-26-phase-66-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66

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
| 67 | Nothing left unread | 5 | active |

## Phase 67 — Nothing left unread

| Step | State | Commit |
| --- | --- | --- |
| [01-padstacks](steps/phase-67/01-padstacks.md) | done | 8530092 |
| [02-back-drills](steps/phase-67/02-back-drills.md) | done | 23ff4d2 |
| [03-copper-without-a-net](steps/phase-67/03-copper-without-a-net.md) | done | 73950ce |
| [04-release-0230](steps/phase-67/04-release-0230.md) | pending | |
| [05-phase67-gate](steps/phase-67/05-phase67-gate.md) | pending | |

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

### 03-copper-without-a-net — done (73950ce)
- What exists: model.py `Drawing`, `Board.drawings`; graphics.py `part_graphics`; shorts.py `_loose_board`, `_through`, `Short.through`, `Short.jumper`; tests/test_loose_copper.py
- Next step will use: pyproject version, CHANGELOG, tests/data/findings-0.22.0.json (code of 0.22.0 is commit 5fa863f)
- Run: uv run pytest -q tests/test_loose_copper.py
- Decision: D-285 (copper without a net in t1.short)
- Open/problem: text and curves on copper are not read. The old/new tier 2 comparisons of 66/01, 67/01 and 67/02 ran new code twice (`python -c` in the repository takes its own package first); done again against 0afb32c: the nine boards are the same but for four via_stub messages and butterstick's four new warnings

### 02-back-drills — done (23ff4d2)
- What exists: model.py `Via.cut`, `Pad.cut`; rings.py `bored`; graphics.py `back_drills`; ipc2581.py `_back_specs`, `_back_drills`; graph.py `Item.cut`; checks/t1/back_drill.py; tests/test_back_drill.py
- Next step will use: graph.py `net_items`, `touches`; shorts.py `_parts`; graphics.py `copper_graphics`, `unread`
- Run: uv run pytest -q tests/test_back_drill.py
- Decision: D-284 (what a back drill cuts; new check t1.back_drill)
- Open/problem: an IPC-2581 back drill on a drill layer of its own is read by its span, not seen in a real file; no depth tolerance

### 01-padstacks — done (8530092)
- What exists: model.py `PadShape`, `Pad.stack`, `Pad.on(layer)`; graph.py `_pad_item`, `Item.stack`; load.py `_per_layer`, `_pad_shape`; ipc2581.py `_pad` (stack per layer); tests/test_padstacks.py
- Next step will use: load.py `_via`; graphics.py `unread` (backdrill note); checks/t2/via_stub.py; `Via.rings`, `Via.diameter`. kicad-cli 10 keeps `(backdrill (size d) (layers "B.Cu" "In2.Cu"))` and `(tertiary_drill ...)` in a via
- Run: uv run pytest -q tests/test_padstacks.py
- Decision: D-283 (copper per layer)
- Open/problem: trapezoid pads are of unknown shape (counted in the note of t1.short); the plots show a back-drilled via with its full ring
