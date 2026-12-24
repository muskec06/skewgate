# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-45/03-broadside-under-mask](steps/phase-45/03-broadside-under-mask.md)
**Report counter:** 2/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-24-phase-44-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44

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
| 45 | Sound input | 4 | active |

## Phase 45 — Sound input

| Step | State | Commit |
| --- | --- | --- |
| [01-stale-fills](steps/phase-45/01-stale-fills.md) | done | 625fd0b |
| [02-planes-in-init](steps/phase-45/02-planes-in-init.md) | done | 8adb37e |
| [03-broadside-under-mask](steps/phase-45/03-broadside-under-mask.md) | pending | |
| [04-phase45-gate](steps/phase-45/04-phase45-gate.md) | pending | |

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

### 02-planes-in-init — done (8adb37e)
- What exists: constraints/init.py `layer_roles` uses the fills when the file has them: all supplies on a layer count together, a net without copper there is not listed. Seven boards: same layers and roles as before; only butterstick In4 drops two nets without copper worth naming (+2V5, VDDAUXA)
- Next step will use: sim/coupled.py `CoupledLine.sep`, `_grid`; sim/noise.py `piece_line`; docs/t3.md "Crosstalk under solder mask"
- Run: uv run pytest -q tests/test_constraints_init.py
- Decision: no comment about tracks over a supply plane in the proposal: each t2.reference_plane finding names that copper since 44/01
- Open/problem: IPC-2581 files still go by outline

### 01-stale-fills — done (625fd0b)
- What exists: checks/t1/stale_fill.py `stale_fill`; board/samples.py `track_points`, `arc_points` (moved from checks/t2/reference.py); none on the five boards; tests/data/four_layer.kicad_pcb had a fill over a foreign via and pad, corrected
- Next step will use: constraints/init.py `layer_roles`, `PLANE_COVER`, `NET_COVER`; board/model.py `Zone.fills`
- Run: uv run pytest -q tests/test_stale_fill.py
- Decision: D-207
- Open/problem: a fill that became too small because copper went away is not seen

### 04-phase44-gate — done (80a72ab)
- What exists: scripts/gate_phase44.py -> evals/phase44_gate.json PASS; phase-45 step files; report docs/reports/2026-12-24-phase-44-phase-end.md
- Next step will use: board/planes.py `Planes(board, nets).over(points, nets, layers)`; checks/t2/reference.py `_tracks(board)`; checks/t1/open_net.py as model of a check
- Run: python3 scripts/run_gates.py 44
- Decision: D-206 (phase 45)
- Open/problem: none
