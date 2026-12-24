# Phase 46 — Planes to act on

## Handoff notes

### 04-phase46-gate — done (a8c5bb7)
- What exists: scripts/gate_phase46.py -> evals/phase46_gate.json PASS; phase-47 step files; report docs/reports/2026-12-24-phase-46-phase-end.md
- Next step will use: rules/zynq7.yaml as model; checks/t2/fpga_pins.py; UG571 v1.16 Table 1-77 (docs.amd.com/api/khub/documents/kFbaUC5HGcXyGNauhgU6Gw/content, pdftotext -layout)
- Run: python3 scripts/run_gates.py 46
- Decision: D-212 (phase 47)
- Open/problem: none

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

## Phase 46 — Planes to act on

| Step | State | Commit |
| --- | --- | --- |
| [01-what-forms-the-slot](steps/phase-46/01-what-forms-the-slot.md) | done | 3a6d188 |
| [02-ipc2581-planes](steps/phase-46/02-ipc2581-planes.md) | done | bebb357 |
| [03-gate-chain-time](steps/phase-46/03-gate-chain-time.md) | done | ac19c98 |
| [04-phase46-gate](steps/phase-46/04-phase46-gate.md) | done | a8c5bb7 |
