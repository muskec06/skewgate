# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** phase-7/01-html-report
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-08-phase-6-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate open, D-041), 5 (gate open, D-046), 6 (gate open, D-049)

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 5 | done |
| 1 | T1 fast checks | 6 | done |
| 2 | Constraint compiler | 5 | done |
| 3 | T2 checks | 6 | done |
| 4 | Reference board | 5 | done (gate open) |
| 5 | T3 + DDR4 | 5 | done (gate open) |
| 6 | ECAD interop | 5 | done (gate open) |
| 7 | Product | 6 | active |

## Phase 7 — Product

| Step | State | Commit |
| --- | --- | --- |
| [01-html-report](steps/phase-7/01-html-report.md) | pending | |
| [02-github-action](steps/phase-7/02-github-action.md) | pending | |
| [03-user-docs](steps/phase-7/03-user-docs.md) | pending | |
| [04-packaging](steps/phase-7/04-packaging.md) | pending | |
| [05-licensing-decision](steps/phase-7/05-licensing-decision.md) | pending | |
| [06-phase7-gate](steps/phase-7/06-phase7-gate.md) | pending | |

Carried over (gates open): phase 6 (D-049) reader equivalence needs kicad-cli; phase 5 (D-046) T3
needs openEMS (also finish phase-5/01 slow validation); phase 4 (D-041) needs the owner's Vivado
`pkg_delays.csv` for [02b-package-delays](steps/phase-4/02b-package-delays.md).
Owner reminder (asked 2026-12-08): remind the owner about the Vivado `pkg_delays.csv` at each phase gate.

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- none yet

## Handoff notes (last 3)

### 05-phase6-gate — partial (942debf)
- What exists: scripts/gate_phase6.py (equivalence, IPC reader, Altium golden, watch) → evals/phase6_gate.json; phase-7 step files
- Next step will use: skewgate/report (`summary`, `write_report`, Report model) for the HTML report
- Run: uv run python scripts/gate_phase6.py
- Decision: D-049 (phase 6 closed with its gate open: no kicad-cli here)
- Open/problem: FAIL here only on reader equivalence (not run); the other three parts pass
- Left: run the gate where kicad-cli (KiCad 8+) exists

### 04-export-watch-docs — done (b3d35e4)
- What exists: skewgate/watch.py (`watch(board, tier, constraints, out, interval, max_runs, echo, sleep)`), CLI `skewgate watch`, docs/workflows.md
- Next step will use: tests/test_ipc2581.py, tests/test_reader_equivalence.py, tests/test_altium_rul.py, scripts/gate_phase5.py as gate model
- Run: uv run pytest -q tests/test_watch.py
- Decision: none (polling, settle one interval before reading)
- Open/problem: none

### 03-altium-rules — done (8199d60)
- What exists: skewgate/constraints/altium_rul.py (`emit_altium_rul(constraints, ps_per_mm)`, `scope`), CLI `skewgate constraints emit-altium --out x.RUL [--ps-per-mm]`, golden tests/data/golden/*.RUL
- Next step will use: CLI commands `check`, `constraints emit-altium`, `load_board` on IPC-2581 for the export/watch workflow docs
- Run: uv run pytest -q tests/test_altium_rul.py
- Decision: D-048 (.RUL text, experimental; ps converted only with --ps-per-mm)
- Open/problem: record layout from Altium's text form, not a published spec: needs one Altium import to confirm keys and ';' comment lines
