# Phase 51 — DDR4 and x8 by the balls

## Handoff notes

### 04-phase51-gate — done (1e19eb9)
- What exists: scripts/gate_phase51.py -> evals/phase51_gate.json PASS; phase-52 step files; report docs/reports/2026-12-24-phase-51-phase-end.md
- Next step will use: rules/ddr4.yaml as the model; AMD UG583 v1.29 pp. 69-78 (outside the repo)
- Run: python3 scripts/run_gates.py 51
- Decision: D-234 (phase 52)
- Open/problem: none

### 03-fourth-round — done (ce29d1b)
- What exists: docs/triage/blind-runs.md "Fourth round": ten boards with DDR4 x16, DDR4 x8, DDR3 x8 and x16, all complete; init.py `_has_command_bus`, `_is_dimm`
- Next step will use: gate_phase50.py `series`, gate_phase49.py `names` (`NAMED`, `_groups`), balls.py `PACKAGES`
- Run: uv run pytest -q tests/test_third_round.py tests/test_ball_packages.py
- Decision: D-233
- Open/problem: x4 memories have no table; LPDDR4 has no pack

### 02-ddr4-balls — done (3870a08)
- What exists: constraints/balls.py `PACKAGES` (four tables), `Dram.letters/bytes/strobe/mask`, `_without_straps`; steps 01 and 02 done together, the code is the same; tests/test_ball_packages.py
- Next step will use: `drams`, `PACKAGES` for the count by balls; docs/triage/blind-runs.md
- Run: uv run pytest -q tests/test_ball_packages.py
- Decision: D-232
- Open/problem: the x8 tables rest on symbols alone, no board with x8 memories seen yet

### 04-phase50-gate — done (23c1569)
- What exists: scripts/gate_phase50.py -> evals/phase50_gate.json PASS; phase-51 step files; check.sh `fresh`; report docs/reports/2026-12-24-phase-50-phase-end.md
- Next step will use: constraints/balls.py `_X16`, `drams`, `aliases`
- Run: python3 scripts/run_gates.py 50
- Decision: D-231 (phase 51)
- Open/problem: none

## Phase 51 — DDR4 and x8 by the balls

| Step | State | Commit |
| --- | --- | --- |
| [01-ddr3-x8-balls](steps/phase-51/01-ddr3-x8-balls.md) | done with 02 | 3870a08 |
| [02-ddr4-balls](steps/phase-51/02-ddr4-balls.md) | done | 3870a08 |
| [03-fourth-round](steps/phase-51/03-fourth-round.md) | done | ce29d1b |
| [04-phase51-gate](steps/phase-51/04-phase51-gate.md) | done | 1e19eb9 |
