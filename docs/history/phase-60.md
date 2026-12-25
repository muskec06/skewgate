# Phase 60 — Everyday use with other tools

## Handoff notes

### 04-phase60-gate — done (598ea0a)
- What exists: scripts/gate_phase60.py -> evals/phase60_gate.json PASS; phase-61 step files; report docs/reports/2026-12-25-phase-60-phase-end.md
- Next step will use: docs/steps/phase-61/01-places-of-the-file.md; report/names.py `in_file_words`; report/write.py `describe`, html.py `_loc`
- Run: python3 scripts/run_gates.py 60
- Decision: D-265 (phase 61)
- Open/problem: gates 21 and 22 shared a folder and one deleted the file of the other; fixed (shared_runs.once), chain run again

### 03-functions-from-the-package-file — done (7333cfc)
- What exists: package_delay.py `parse_pin_functions(text)`, pinout.py `Pinout.functions(package)`, fpga_pins.py `with_functions(board, fpga, fam, base)`
- Next step will use: scripts/gate_phase59.py as the pattern, tests/test_layer_names.py, tests/test_pin_functions_from_file.py
- Run: uv run pytest -q tests/test_pin_functions_from_file.py
- Decision: D-264; `init` has no such file yet at hand, so its Zynq-7000 balls stay (D-261)

### 02-names-of-the-file — done (b13d91b)
- What exists: report/names.py `in_file_words(report, text)`; `Report.layer_names`; packs.py `_known_layers`; diff.py `old_names`/`new_names`
- Next step will use: checks/t2/fpga_pins.py, constraints/zynqps.py `on_processor`, the readers of `fpga.package_delays`
- Run: uv run pytest -q tests/test_layer_names.py
- Decision: D-263

### 01-ipc-speed — done (4061cad)
- What exists: load.py `load_board` rests the garbage collector; ipc2581.py corners as pairs (`xy`, `_arc_mid`, `_curve`), pads and holes by index; foreign.py `Places`
- Next step will use: `Board.layer_aliases`; report/text, page and pull request writers; pipeline.py note "layers here and in the file"
- Run: uv run pytest -q tests/test_ipc_shapes.py
- Decision: none; models equal on 36 public files, times in docs/triage/blind-runs.md

## Phase 60 — Everyday use with other tools

| Step | State | Commit |
| --- | --- | --- |
| [01-ipc-speed](steps/phase-60/01-ipc-speed.md) | done | 4061cad |
| [02-names-of-the-file](steps/phase-60/02-names-of-the-file.md) | done | b13d91b |
| [03-functions-from-the-package-file](steps/phase-60/03-functions-from-the-package-file.md) | done | 7333cfc |
| [04-phase60-gate](steps/phase-60/04-phase60-gate.md) | done | 598ea0a |
