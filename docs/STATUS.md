# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** phase-5/01-openems-wrapper
**Report counter:** 0/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-08-phase-4-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate open, D-041)

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 5 | done |
| 1 | T1 fast checks | 6 | done |
| 2 | Constraint compiler | 5 | done |
| 3 | T2 checks | 6 | done |
| 4 | Reference board | 5 | done (gate open) |
| 5 | T3 + DDR4 | 5 | active |
| 6 | ECAD interop | 5 | pending |
| 7 | Product | — | pending |

## Phase 5 — T3 + DDR4

| Step | State | Commit |
| --- | --- | --- |
| [01-openems-wrapper](steps/phase-5/01-openems-wrapper.md) | pending | |
| [02-net-selection](steps/phase-5/02-net-selection.md) | pending | |
| [03-ddr4-rule-pack](steps/phase-5/03-ddr4-rule-pack.md) | pending | |
| [04-ddr4-board](steps/phase-5/04-ddr4-board.md) | pending | |
| [05-phase5-gate](steps/phase-5/05-phase5-gate.md) | pending | |

Carried over from phase 4 (D-041): when the owner supplies `pkg_delays.csv`, finish
[02b-package-delays](steps/phase-4/02b-package-delays.md) and re-run `scripts/gate_phase4.py`.

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- none yet

## Handoff notes (last 3)

### 04-phase4-gate — partial (aafe9f6)
- What exists: scripts/gate_phase4.py (tiers 1+2 on the reference board vs docs/triage/artix-dc-scm.yaml, seeded results; evals/phase4_gate.json)
- Next step will use: docs/triage/artix-dc-scm.yaml verdicts (update after 02b), `python scripts/gate_phase4.py`
- Run: bash scripts/fetch_boards.sh && uv run python scripts/gate_phase4.py
- Decision: undecided findings fail the gate (no false alarm may hide in them)
- Open/problem: FAIL — 0 false, 26 true, 33 undecided (t1.skew/pair_skew need package delays); 10 s of 300 s
- Left: 02b CSV + re-triage; phase report; archive phase 4; phase-5 table; phase-6 step files; CLAUDE.md phase

### 03-seeded-faults — done (7a78363)
- What exists: skewgate/eval/seed.py (`SEEDERS`: lengthen, cut, plane_gap, squeeze, via_stub; `Variant`), skewgate/eval/run.py (`evaluate`), `skewgate eval`, pipeline `run_board(board, name, tier, constraints)`, evals/seeded_artix-dc-scm.json
- Next step will use: `evaluate()` result `per_fault`, docs/triage/artix-dc-scm.md, T1/T2 times
- Run: uv run skewgate eval boards/artix-dc-scm/artix-dc-scm.kicad_pcb --constraints boards/artix-dc-scm/constraints.yaml --seeds 2 --out evals/seeded_artix-dc-scm.json
- Decision: D-040 (model-level seeding, hit = new expected finding)
- Open/problem: 8/8 hits on four fault types; squeeze 0/2 (no spacing rule, crosstalk off); xdc_swap needs an XDC

### 02b-package-delays — partial (50c3e0a)
- What exists: skewgate/board/package_delay.py (`parse_package_delays`, `load_package_delays`), `FpgaSpec.package_delays` (xdc now optional), t1.skew `package_delays()`, `Member.package_ps`, `NetLength.ends`
- Next step will use: boards/artix-dc-scm/constraints.yaml (commented fpga block with the Vivado command)
- Run: uv run pytest -q tests/test_package_delay.py
- Decision: D-039 (user-supplied Vivado CSV, never committed)
- Open/problem: public xc7a100tfgg484pkg.txt has no delays; AMD gives them only via Vivado
- Left: owner runs `link_design -part xc7a100tfgg484-1; write_csv pkg_delays.csv`; re-triage the 33 undecided rows
