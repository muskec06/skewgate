# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-46/04-phase46-gate](steps/phase-46/04-phase46-gate.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-24-phase-45-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45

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
| 46 | Planes to act on | 4 | active |

## Phase 46 — Planes to act on

| Step | State | Commit |
| --- | --- | --- |
| [01-what-forms-the-slot](steps/phase-46/01-what-forms-the-slot.md) | done | 3a6d188 |
| [02-ipc2581-planes](steps/phase-46/02-ipc2581-planes.md) | done | bebb357 |
| [03-gate-chain-time](steps/phase-46/03-gate-chain-time.md) | done | ac19c98 |
| [04-phase46-gate](steps/phase-46/04-phase46-gate.md) | pending | |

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

### 03-gate-chain-time — done (ac19c98)
- What exists: scripts/shared_runs.py (`timed`), scripts/gate_phase29.py (`within`), run_gates.py `TOGETHER`; chain 5, 8-45 in 27.0 min
- Moved: T2 time of the reference board from gates 33-46 to gate 32 (once per code); a missed T1 (gates 29, 30), T2 or t2.impedance time (gate 40) is taken again alone, at most twice, all values in the JSON; gates 42 and later run three at once
- Next step will use: scripts/gate_phase46.py `chain`, `ipc2581`
- Run: python3 scripts/run_gates.py 5 $(seq 8 46)
- Open/problem: gates 37, 38, 41 time in-process work against 60 s without a second try (about 20 s here); t2.return_via was skipped in the 46/02 comparison (no board sets its limit): repeated with a 1 mm trial limit, 47, 39 and 19 findings, same in both files

### 02-ipc2581-planes — done (bebb357)
- What exists: board/ipc2581.py reads contours and `Cutout` as fills (`_ring`, `_one_contour`, `_drawn_outlines`); board/foreign.py `foreign_copper`, `items_by_layer` (moved from t1.stale_fill). Same findings of the four plane checks from the .kicad_pcb and its export on butterstick, zynq7020-som, zynq7035-som (196 of 196 on the last)
- Next step will use: scripts/run_gates.py, scripts/shared_runs.py, evals/gate_runs.json
- Run: uv run pytest -q tests/test_ipc2581.py
- Decision: D-211
- Open/problem: kicad-cli 10.0.9 does not finish the export of artix-dc-scm and data-center-dram-tester (stopped after 500 s), so gate 46 compares three boards; no export from Altium or Allegro was at hand

### 01-what-forms-the-slot — done (3a6d188)
- What exists: checks/t2/slots.py `Slots(board, planes, nets)`, `.at`, `.hole_at`, `signal_holes`; `Change.action` "clearance"; `Zone.min_thickness`; scripts/gate_phase46.py `slots` (61 of 61 confirmed in the raw file), `refill` (KiCad refilled with the named 0.111 mm: 61 slots -> 0, 64 errors -> 0)
- Next step will use: board/ipc2581.py `Contour` branch, `_outline`; board/model.py `Fill`; the export of a KiCad board has one Contour per island, no Cutout
- Run: uv run pytest -q tests/test_slots.py
- Decision: D-210 (43 errors of zynq7035-som are warnings now)
- Open/problem: 3 errors of zynq7035-som name no pair; 0.111 mm may be below what the board maker holds, skewgate does not judge it
