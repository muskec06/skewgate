# Phase 32 history

## Handoff notes

### 04-phase32-gate — done (88caa3e)
- What exists: scripts/gate_phase32.py (times, model, trial, emitted_rules, verdicts, gates) -> evals/phase32_gate.json PASS; phase-33 step files; report docs/reports/2026-12-23-phase-32-phase-end.md
- Next step will use: scripts/install_tools.sh, skewgate/board/kicad_drc.py, tests/kicad_probe.py, kicad.* rows of the triage files, scripts/gate_phase16.py (time)
- Run: cd scripts && uv run python3 gate_phase32.py
- Decision: D-163 (phase 33 = rules in KiCad)
- Open/problem: t2.crosstalk stays off on the committed boards until a cited or own noise limit exists (D-158, D-161)

### 03-emit-with-board — done (bde0c4c)
- What exists: cli.py `_emit_input`, `--board` for emit-kicad / emit-altium; tests/test_emit_board.py, tests/kicad_probe.py (drc_reads_rules); docs/workflows.md. Altium gets 6-29 rules on the four public boards, KiCad 0 or 1 (the rest is skew against a strobe or pair skew: comments)
- Next step will use: scripts/gate_phase31.py as the model, scripts/run_gates.py 5 8..32, scripts/gate_phase5.py (changed in 32/02), the trial table in docs/triage/pack-sources.md
- Run: uv run pytest -q tests/test_emit_board.py tests/test_kicad_dru.py
- Decision: D-162
- Open/problem: the emitted files were read by kicad-cli 10.0.9 (unpacked by hand outside the repo); with 9.0.9 the files in ps are skipped

### 02-piecewise-solve — done (5715562)
- What exists: checks/t2/crosstalk.py add_up; sim/select.py CrosstalkPart, piece_line, _gap; checks/t3/field_solve.py solve_part, SolvedPart; tests/test_crosstalk_route.py; trial of 172 nets on four boards in docs/triage/pack-sources.md; docs/t3.md
- Next step will use: `constraints emit-kicad` / `emit-altium` in the CLI, constraints/packs.py resolve(constraints, board), docs/workflows.md
- Run: uv run pytest -q tests/test_crosstalk_route.py tests/test_coupled.py
- Decision: D-161
- Open/problem: scripts/gate_phase5.py changed with the solve; the gate itself reruns in 32/04

### 01-piecewise-screen — done (2c1196c)
- What exists: checks/t2/crosstalk.py (Piece, strongest_window, Coupling.settle, _Routes), board/length.py route_times; tests/test_crosstalk_route.py; trial table in docs/triage/pack-sources.md. T2 on the reference board 10.9 s (screen off there)
- Next step will use: Coupling.pieces (width, d, dz, agg_layer, lsat, arrival, same_way), sim/select.py crosstalk_candidates (factor_of still takes the whole coupled length), checks/t3/field_solve.py _solve_crosstalk; settle() must also hand over the weights of the deciding window
- Run: uv run pytest -q tests/test_crosstalk_route.py
- Decision: D-160 (arrival time decides what adds up; aggressors keep their own window, against the step text)
- Open/problem: tracks crossed only in part and nets with other than two pads fall back to "all in one place"

## Phase 32 — Crosstalk along the route

| Step | State | Commit |
| --- | --- | --- |
| [01-piecewise-screen](steps/phase-32/01-piecewise-screen.md) | done | 2c1196c |
| [02-piecewise-solve](steps/phase-32/02-piecewise-solve.md) | done | 5715562 |
| [03-emit-with-board](steps/phase-32/03-emit-with-board.md) | done | bde0c4c |
| [04-phase32-gate](steps/phase-32/04-phase32-gate.md) | done | 88caa3e; gate PASS; gates 5, 8-31 fresh |
