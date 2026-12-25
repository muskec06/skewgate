# Phase 54 — PolarFire DDR and 0.12.0

## Handoff notes

### 04-phase54-gate — done (2cece27)
- What exists: scripts/gate_phase54.py -> evals/phase54_gate.json PASS; phase-55 step files; report docs/reports/2026-12-25-phase-54-phase-end.md
- Next step will use: docs/triage/pack-sources.md (format of its tables)
- Run: python3 scripts/run_gates.py 54
- Decision: D-244 (phase 55)
- Open/problem: none

### 03-release-0120 — done (e8ca422)
- What exists: version 0.12.0 (CHANGELOG, README, goldens); tests/data/findings-0.11.0.json, written by the code of the 0.11.0 release;
  tests/test_package.py checks that every pack is in the wheel and loads from it.
- Next step will use: scripts/gate_phase50.py as the model for the release part, gate_phase53.py `lpddr4`, gate_alone.py `PARTS`.
- Run: `uv run pytest -q -m package tests/test_package.py`
- Decision: none. Not published to a package index (D-093).
- Open/problem: none; own findings of the eight older boards are those of 0.11.0.

### 02-gate-time — done (7065b6c)
- What exists: scripts/gate_alone.py (`PARTS`), run_gates.py (`wait`, `wall`, one batch, `JOBS`, `MOST`), shared_runs.py (`cold`,
  `reader_equivalence`). Chain of gates 5, 8-52: 1370.2 s of 1800 s (1718.2 s before); all gates pass, no part lost.
- Next step will use: pyproject version, CHANGELOG "Unreleased", tests/data/findings-0.11.0.json as in b7562e4 (phase-50/03b).
- Run: `python3 scripts/run_gates.py 5 $(seq 8 53)`
- Decision: D-243. A new part with a tight limit, or one that fills all cores, goes into `PARTS`.
- Open/problem: gate_alone.py runs only with more than one gate; a single gate measures its own times, so nothing else may run then.

### 01-polarfire-ddr — done (95d8e10)
- What exists: rules/polarfire-ddr3.yaml, rules/polarfire-ddr4.yaml; init.py `POLARFIRE`; tests/test_polarfire_pack.py.
- Next step will use: evals/gate_runs.json (seconds and start of each gate); scripts/run_gates.py `BATCHES`, scripts/shared_runs.py. The
  chain of gates 5, 8-52 took 1704.6 s of 1800 s.
- Run: `uv run pytest -q tests/test_polarfire_pack.py`
- Open/problem: no public PolarFire board with DDR3 or DDR4 was run; the packs are tested on built boards only.

## Phase 54 — PolarFire DDR and 0.12.0

| Step | State | Commit |
| --- | --- | --- |
| [01-polarfire-ddr](steps/phase-54/01-polarfire-ddr.md) | done | 95d8e10 |
| [02-gate-time](steps/phase-54/02-gate-time.md) | done | 7065b6c |
| [03-release-0120](steps/phase-54/03-release-0120.md) | done | e8ca422 |
| [04-phase54-gate](steps/phase-54/04-phase54-gate.md) | done | 2cece27 |
