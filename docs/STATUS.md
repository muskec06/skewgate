# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** phase-6/04-export-watch-docs (02 partial: run where kicad-cli exists)
**Report counter:** 2/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-08-phase-5-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate open, D-041), 5 (gate open, D-046)

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 5 | done |
| 1 | T1 fast checks | 6 | done |
| 2 | Constraint compiler | 5 | done |
| 3 | T2 checks | 6 | done |
| 4 | Reference board | 5 | done (gate open) |
| 5 | T3 + DDR4 | 5 | done (gate open) |
| 6 | ECAD interop | 5 | active |
| 7 | Product | — | pending |

## Phase 6 — ECAD interop

| Step | State | Commit |
| --- | --- | --- |
| [01-ipc2581-reader](steps/phase-6/01-ipc2581-reader.md) | done | 158e862 |
| [02-reader-equivalence](steps/phase-6/02-reader-equivalence.md) | partial | e16ce95 |
| [03-altium-rules](steps/phase-6/03-altium-rules.md) | done | 8199d60 |
| [04-export-watch-docs](steps/phase-6/04-export-watch-docs.md) | pending | |
| [05-phase6-gate](steps/phase-6/05-phase6-gate.md) | pending | |

Carried over from phase 5 (D-046): where openEMS is installed, finish 01 (`pytest -m slow tests/test_openems.py`)
and re-run `scripts/gate_phase5.py`.
Carried over from phase 4 (D-041): when the owner supplies `pkg_delays.csv`, finish
[02b-package-delays](steps/phase-4/02b-package-delays.md) and re-run `scripts/gate_phase4.py`.
Owner reminder (asked 2026-12-08): remind the owner about the Vivado `pkg_delays.csv` (done at the phase-5 gate; repeat at the phase-6 gate).

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- none yet

## Handoff notes (last 3)

### 03-altium-rules — done (8199d60)
- What exists: skewgate/constraints/altium_rul.py (`emit_altium_rul(constraints, ps_per_mm)`, `scope`), CLI `skewgate constraints emit-altium --out x.RUL [--ps-per-mm]`, golden tests/data/golden/*.RUL
- Next step will use: CLI commands `check`, `constraints emit-altium`, `load_board` on IPC-2581 for the export/watch workflow docs
- Run: uv run pytest -q tests/test_altium_rul.py
- Decision: D-048 (.RUL text, experimental; ps converted only with --ps-per-mm)
- Open/problem: record layout from Altium's text form, not a published spec: needs one Altium import to confirm keys and ';' comment lines

### 02-reader-equivalence — partial (e16ce95)
- What exists: tests/test_reader_equivalence.py (`kicad`: export via kicad-cli, compare pads, vias, routed copper, lengths, T1-2 findings)
- Next step will use: `run_board`, constraints schema (groups, impedance, spacing, net_classes) for the Altium rule export
- Run: uv run pytest -q -m kicad tests/test_reader_equivalence.py
- Decision: none (format limits listed in the step file)
- Open/problem: never ran: no kicad-cli here; the IPC reader has only seen the hand-written file
- Left: run with kicad-cli (KiCad 8+), fix reader details it exposes

### 01-ipc2581-reader — done (158e862)
- What exists: skewgate/board/ipc2581.py (`load_ipc2581`, `is_ipc2581`, `Ipc2581Error`), `load_board` dispatch by content, `Board.layer_aliases`, tests/data/four_layer.xml
- Next step will use: `load_board(<export>.xml)`; tests/test_ipc2581.py `_pads` comparison pattern
- Run: uv run pytest -q tests/test_ipc2581.py
- Decision: D-047 (y negated, copper renamed by stack order, aliases kept)
- Open/problem: format limits: no die length, pin function or net classes; zones are the exported contours; not yet tried on a real KiCad/Altium export
