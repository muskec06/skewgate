# Phase 39 — Every section solved

## Handoff notes

### 04-phase39-gate — done (3d192aa)
- What exists: scripts/gate_phase39.py -> evals/phase39_gate.json PASS; run times renewed; phase-40 step files; report docs/reports/2026-12-23-phase-39-phase-end.md
- Next step will use: checks/t3/field_solve.py `field_solve`, `_solve_own`, `_subject`; sim/select.py `select_sections`; checks/registry.py `check`; report/explain.py; docs/triage/*.yaml
- Run: python3 scripts/run_gates.py 39
- Decision: D-191 (phase 40)
- Open/problem: 39 rows of docs/triage/data-center-dram-tester.yaml are history (limit 5 -> 10 ps, D-061); step 40/03

### 03-release-0-7 — done (a19b13d)
- What exists: version 0.7.0 (pyproject, uv.lock, goldens, docs/review.md); CHANGELOG "0.7.0", behaviour changes first; a findings.json of 0.6.0 (hdi-fixture, T3) reads in `diff` and `--previous`
- Next step will use: scripts/gate_phase38.py as model; scripts/runtimes.py; docs/t3.md "Run times"
- Run: uv run pytest -q -m package
- Open/problem: no git tag set and nothing uploaded (D-093)

### 02-pair-impedance-under-mask — done (f210274)
- What exists: sim/microstrip.py `pair_zdiff(OuterSection, level=1)`, `ZDIFF_OUTER_SOURCE`; sim/select.py `mask_note`, `Section.outer` also for pairs; three-way comparison in docs/t3.md
- Next step will use: CHANGELOG "Unreleased"; pyproject, uv.lock, tests/golden, docs/review.md for the version; tests/test_package.py
- Run: uv run pytest -q tests/test_microstrip.py tests/test_diff_impedance.py
- Decision: D-190
- Open/problem: crosstalk is still solved without mask

### 01-solve-every-section — done (c0be29f)
- What exists: sim/select.py `_merge`, `Section.nets/width/length`; checks/t3/field_solve.py `_subject`, `_shared`, `_for_openems`; sim/coupled.py `_grid(refine)`, `_column_width`, `_rows`; new KB_TABLE; verdicts for 43 T3 findings on four boards
- Next step will use: `_solve_differential`, `Section.coupled`/`outer`; sim/microstrip.py `_capacitance(section, odd, air, level)`, `outer_section(..., gap)`
- Run: uv run pytest -q tests/test_coupled.py tests/test_t3_select.py
- Decision: D-188 (every section, one finding per cross-section), D-189 (grid of the 2D solve)
- Open/problem: found on the way: the old grid moved pair impedance by up to 5.9 % and read outer-layer crosstalk too low; fixed here

## Phase 39 — Every section solved

| Step | State | Commit |
| --- | --- | --- |
| [01-solve-every-section](steps/phase-39/01-solve-every-section.md) | done | c0be29f |
| [02-pair-impedance-under-mask](steps/phase-39/02-pair-impedance-under-mask.md) | done | f210274 |
| [03-release-0-7](steps/phase-39/03-release-0-7.md) | done | a19b13d |
| [04-phase39-gate](steps/phase-39/04-phase39-gate.md) | done | 3d192aa |
