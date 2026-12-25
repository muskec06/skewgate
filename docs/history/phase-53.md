# Phase 53 — PolarFire and an LPDDR4 board

## Handoff notes

### 04-phase53-gate — done (0e343ee)
- What exists: scripts/gate_phase53.py -> evals/phase53_gate.json PASS; phase-54 step files; report docs/reports/2026-12-24-phase-53-phase-end.md
- Next step will use: rules/polarfire-lpddr4.yaml as the model; the same guide, 7.1.1.2 and 7.3.2.1 (docs/triage/pack-sources.md)
- Run: python3 scripts/run_gates.py 53
- Decision: D-242 (phase 54)
- Open/problem: none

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

## Phase 53 — PolarFire and an LPDDR4 board

| Step | State | Commit |
| --- | --- | --- |
| [01-polarfire-pack](steps/phase-53/01-polarfire-pack.md) | done | a84d159 |
| [02-polarfire-board](steps/phase-53/02-polarfire-board.md) | done | 96156fc |
| [03-triage](steps/phase-53/03-triage.md) | done | 101391e |
| [04-phase53-gate](steps/phase-53/04-phase53-gate.md) | done | 0e343ee |
