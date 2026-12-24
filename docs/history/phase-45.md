# Phase 45 — Sound input

## Handoff notes

### 04-phase45-gate — done (ef096be)
- What exists: scripts/gate_phase45.py -> evals/phase45_gate.json PASS; phase-46 step files; report docs/reports/2026-12-24-phase-45-phase-end.md
- Next step will use: checks/t2/reference.py `_gaps`, `_holes`; board/planes.py `voids`, `Hole`; report/model.py `Change`
- Run: python3 scripts/run_gates.py 45
- Decision: D-209 (phase 46)
- Open/problem: nothing else may run on the machine while gates run (times)

### 03-broadside-under-mask — done (fefb3c3)
- What exists: sim/coupled.py `_grid` takes `mask` for broadside outer pairs; sim/noise.py `_masked`; tables in docs/t3.md. None of the seven boards has such a pair, their results stay the same
- Next step will use: scripts/gate_phase44.py as model; checks/t1/stale_fill.py; constraints/init.py `layer_roles`
- Run: uv run pytest -q tests/test_coupled.py
- Decision: D-208
- Open/problem: none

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

## Phase 45 — Sound input

| Step | State | Commit |
| --- | --- | --- |
| [01-stale-fills](steps/phase-45/01-stale-fills.md) | done | 625fd0b |
| [02-planes-in-init](steps/phase-45/02-planes-in-init.md) | done | 8adb37e |
| [03-broadside-under-mask](steps/phase-45/03-broadside-under-mask.md) | done | fefb3c3 |
| [04-phase45-gate](steps/phase-45/04-phase45-gate.md) | done | ef096be |
