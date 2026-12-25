# Phase 59 — Files from other tools

## Handoff notes

### 04-phase59-gate — done (7905705)
- What exists: scripts/gate_phase59.py -> evals/phase59_gate.json PASS; phase-60 step files; report docs/reports/2026-12-25-phase-59-phase-end.md
- Next step will use: docs/steps/phase-60/01-ipc-speed.md; skewgate/board/ipc2581.py `_Reader`
- Run: python3 scripts/run_gates.py 59
- Decision: D-262 (phase 60)
- Open/problem: none

### 03c-pins-without-functions — done (23766dd)
- What exists: constraints/zynqps.py `on_processor`; init.py notes on lanes without a strobe and on Zynq packages without a table; tests/test_pins_without_functions.py
- Next step will use: scripts/gate_phase58.py as the model of gate_phase59.py, old_report on 0.15.0; `init` on a KiCad file against its export (packs)
- Run: uv run pytest -q tests/test_pins_without_functions.py
- Decision: D-261

### 03b-release-0160 — done (3ed8e90)
- What exists: version 0.16.0; CHANGELOG entry; tests/data/findings-0.15.0.json (flyby-fixture, written by the 0.15.0 code)
- Next step will use: scripts/gate_phase58.py as the model of gate_phase59.py, with old_report on 0.15.0
- Run: uv run pytest -q -m package
- Open/problem: not published (D-093)

### 03-ddr-from-ipc — done (fe827f3)
- What exists: ipc2581.py `_fillet`; pipeline.py note "layers here and in the file"; kicad_drc.py skips other files; BeagleBone Black table in docs/triage/blind-runs.md
- Next step will use: version 0.16.0, CHANGELOG, tests/data/findings-0.15.0.json written by the 0.15.0 code (commit b7d8690)
- Run: uv run pytest -q tests/test_ipc_altium.py
- Decision: a release step 03b before the gate, as findings on IPC-2581 files changed

## Phase 59 — Files from other tools

| Step | State | Commit |
| --- | --- | --- |
| [01-altium](steps/phase-59/01-altium.md) | done | cfe91a7 |
| [02-cadence](steps/phase-59/02-cadence.md) | done | cfe91a7 |
| [03-ddr-from-ipc](steps/phase-59/03-ddr-from-ipc.md) | done | fe827f3 |
| [03b-release-0160](steps/phase-59/03b-release-0160.md) | done | 3ed8e90 |
| [03c-pins-without-functions](steps/phase-59/03c-pins-without-functions.md) | done | 23766dd |
| [04-phase59-gate](steps/phase-59/04-phase59-gate.md) | done | 7905705 |
