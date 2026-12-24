# Phase 49 — Blind runs

## Handoff notes

### 01-resistor-arrays — done (9e8a2a9)
- What exists: board/model.py `_elements` (resistors of an array), `Zone.teardrop`; balls.py `_at_dram`; init writes lane groups on the nets at the DRAM
- Next step will use: `skewgate constraints init`, tier 2; boards not run before (search: `gh api -X GET search/code`)
- Run: uv run pytest -q tests/test_resistor_arrays.py
- Decision: D-229
- Open/problem: none

### 04-phase49-gate — done (dda0eeb)
- What exists: scripts/gate_phase49.py -> evals/phase49_gate.json PASS; phase-50 step files; report docs/reports/2026-12-24-phase-49-phase-end.md
- Next step will use: board/graph.py tie chains (`Board.tie_chains`), constraints/balls.py
- Run: python3 scripts/run_gates.py 49
- Decision: D-228 (phase 50)
- Open/problem: none

### 03d-faster-t1 — done (8983571)
- What exists: board/once.py `once(of, key, make)`; `Board.pads`, `Board.joins`, `net_items`, `build_length_graph` use it
- Next step will use: python3 scripts/run_gates.py 5 and 8-49 after rm -rf out/shared-runs, with nothing else running
- Run: uv run pytest -q tests/test_once.py
- Decision: D-227
- Open/problem: a tier 2 run is almost only KiCad's own DRC (80 of 81 s on zynq7035-som)

### 03c-series-parts — done (898ce3b)
- What exists: balls.py takes nets joined by series parts as one signal (`_signals`, `_command_names`), one prefix per bus; scripts/gate_phase49.py written, not run in the chain
- Next step will use: python3 scripts/run_gates.py 5 and 8-49 after rm -rf out/shared-runs
- Run: uv run pytest -q tests/test_balls.py
- Decision: none (part of D-226)
- Open/problem: resistor arrays are still not joined

### 03b-memory-balls — done (e7ecfa4)
- What exists: constraints/balls.py (`BALLS`, `drams`, `aliases`, `renamed`); constraints field `names`; init.py `build` compares `_build`'s groups with the balls; `CK`/`~{CK}` is a pair (pairs.py `_overbar`)
- Next step will use: docs/triage/blind-runs.md (both rounds, six rows), tests of 02a-03b for gate 49
- Run: uv run pytest -q tests/test_balls.py
- Decision: D-226
- Open/problem: only DDR3 x16 (96 balls); resistor arrays (RN) between memory and controller are not joined, such a bus gets no groups

## Phase 49 — Blind runs

| Step | State | Commit |
| --- | --- | --- |
| [01-first-round](steps/phase-49/01-first-round.md) | done | e3031e1 |
| [02a-pair-names](steps/phase-49/02a-pair-names.md) | done | b17f040 |
| [02b-bus-names](steps/phase-49/02b-bus-names.md) | done | 5648c96 |
| [02c-old-files](steps/phase-49/02c-old-files.md) | done | 5963d90 |
| [03-second-round](steps/phase-49/03-second-round.md) | done | db9f004 |
| [03b-memory-balls](steps/phase-49/03b-memory-balls.md) | done | e7ecfa4 |
| [03c-series-parts](steps/phase-49/03c-series-parts.md) | done | 898ce3b |
| [03d-faster-t1](steps/phase-49/03d-faster-t1.md) | done | 8983571 |
| [04-phase49-gate](steps/phase-49/04-phase49-gate.md) | done | dda0eeb |
