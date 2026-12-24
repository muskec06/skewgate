# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** [phase-53/04-phase53-gate](steps/phase-53/04-phase53-gate.md)
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-24-phase-52-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate PASS with pkg_delays.csv, D-096), 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52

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
| 53 | PolarFire and an LPDDR4 board | 4 | active |

## Phase 53 — PolarFire and an LPDDR4 board

| Step | State | Commit |
| --- | --- | --- |
| [01-polarfire-pack](steps/phase-53/01-polarfire-pack.md) | done | a84d159 |
| [02-polarfire-board](steps/phase-53/02-polarfire-board.md) | done | 96156fc |
| [03-triage](steps/phase-53/03-triage.md) | done | 101391e |
| [04-phase53-gate](steps/phase-53/04-phase53-gate.md) | pending | |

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

### 03-triage — done (101391e)
- What exists: `Pad.angle` (model.py, load.py, ipc2581.py), graph.py `pad_gap`, `CORNER`, `OVERLAP_MM`; docs/triage/polarfire-som.md and .yaml
  (no own finding).
- Next step will use: scripts/gate_phase52.py as the model; polarfire-som is not in gate_phase29.BOARDS, so gate 53 runs it itself.
- Run: `uv run pytest -q tests/test_connectivity.py`
- Decision: D-241. The other boards here have the same findings as before.
- Open/problem: none; impedance on this board is judged with a wide band (the guide leaves 40 or 50 ohm open).

### 02-polarfire-board — done (96156fc)
- What exists: boards/polarfire-som (scripts/fetch_boards.sh, constraints.yaml, boards/README.md); fetch downloads only the named files
  (six boards in 19 s instead of whole trees).
- Next step will use: tier 2 with its constraints: 14 s, deterministic; own findings are 34 t1.open_net, all else quiet.
- Run: `uv run skewgate check boards/polarfire-som/polarfire-som.kicad_pcb --tier 2 --constraints boards/polarfire-som/constraints.yaml`
- Open/problem: the 34 open nets look false: KiCad sees one missing connection. `graph.touches` joins a via and a pad only when the via's
  ring meets the pad's inscribed circle (D-058), so a via on the end of a long narrow pad is left out; the model has no pad angle.
  KiCad's one, DQ7 on In2.Cu, is a joint of two arcs 1e-6 mm apart. The board is not in the gates' list yet (53/04).

### 01-polarfire-pack — done (a84d159)
- What exists: rules/polarfire-lpddr4.yaml; `PackFile.derive_from` (packs.py `load_pack`); init.py `FAMILIES["polarfire"]`, `Family.amd`,
  `AMD_PACKS`; tests/test_polarfire_pack.py.
- Next step will use: antmicro/polarfire-som 1c787f6 (Apache-2.0): init gives 11 groups, 54 `names`, endpoints U1, U12; no own finding but
  34 t1.open_net with the new pack.
- Run: `uv run pytest -q tests/test_polarfire_pack.py`
- Decision: D-240. The guide was read in its web edition, not as a PDF.
- Open/problem: DDR3 and DDR4 on PolarFire have limits in the same guide, no pack yet (docs/triage/pack-sources.md).
