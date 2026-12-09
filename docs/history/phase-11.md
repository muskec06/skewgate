# Phase 11 history

## Phase 11 table (archived at phase end)

| Step | State | Commit |
| --- | --- | --- |
| 01-t3-budget-per-kind | done | d2ec492 |
| 02-via-stub-resonance | done | 832c403 |
| 03-kicad-loadable-fixtures | done | dd3539e |
| 04-phase11-gate | done (gate PASS) | 0ee2a50 |

### 01-t3-budget-per-kind — done (d2ec492)
- What exists: t3/field_solve.py `choose(sections, n, solvable)`, per-kind note "(diff_impedance 1/20, impedance 4/144); no solver here: via_stub (2)", tests/test_t3_select.py test_budget_per_kind
- Next step will use: t3/field_solve.py `_solvable` + dispatch, sim/select.py via_stub_candidates (Section.detail "stub X mm"), board/delay.StackupDelays (via_length, dielectric_sides), T3Budget.f_max_ghz
- Run: uv run python scripts/gate_phase5.py
- Decision: D-073
- Open/problem: DDR4 T3 now 4 impedance + 1 pair finding (DQS17 pair 70 vs 86 ohm breakout, true); gate 5 PASS 13 true / 0 false
