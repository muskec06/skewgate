# Phase 6 — ECAD interop (archived; gate open, D-049)

## Step table

| Step | State | Commit |
| --- | --- | --- |
| [01-ipc2581-reader](../steps/phase-6/01-ipc2581-reader.md) | done | 158e862 |
| [02-reader-equivalence](../steps/phase-6/02-reader-equivalence.md) | partial | e16ce95 |
| [03-altium-rules](../steps/phase-6/03-altium-rules.md) | done | 8199d60 |
| [04-export-watch-docs](../steps/phase-6/04-export-watch-docs.md) | done | b3d35e4 |
| [05-phase6-gate](../steps/phase-6/05-phase6-gate.md) | partial | 942debf |

Carried over from phase 5 (D-046): where openEMS is installed, finish 01 (`pytest -m slow tests/test_openems.py`)
and re-run `scripts/gate_phase5.py`.
Carried over from phase 4 (D-041): when the owner supplies `pkg_delays.csv`, finish
[02b-package-delays](../steps/phase-4/02b-package-delays.md) and re-run `scripts/gate_phase4.py`.

## Handoff notes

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

### 03-altium-rules — done (8199d60)
- What exists: skewgate/constraints/altium_rul.py (`emit_altium_rul(constraints, ps_per_mm)`, `scope`), CLI `skewgate constraints emit-altium --out x.RUL [--ps-per-mm]`, golden tests/data/golden/*.RUL
- Next step will use: CLI commands `check`, `constraints emit-altium`, `load_board` on IPC-2581 for the export/watch workflow docs
- Run: uv run pytest -q tests/test_altium_rul.py
- Decision: D-048 (.RUL text, experimental; ps converted only with --ps-per-mm)
- Open/problem: record layout from Altium's text form, not a published spec: needs one Altium import to confirm keys and ';' comment lines

### 04-export-watch-docs — done (b3d35e4)
- What exists: skewgate/watch.py (`watch(board, tier, constraints, out, interval, max_runs, echo, sleep)`), CLI `skewgate watch`, docs/workflows.md
- Next step will use: tests/test_ipc2581.py, tests/test_reader_equivalence.py, tests/test_altium_rul.py, scripts/gate_phase5.py as gate model
- Run: uv run pytest -q tests/test_watch.py
- Decision: none (polling, settle one interval before reading)
- Open/problem: none

### 05-phase6-gate — partial (942debf)
- What exists: scripts/gate_phase6.py (equivalence, IPC reader, Altium golden, watch) → evals/phase6_gate.json; phase-7 step files
- Next step will use: skewgate/report (`summary`, `write_report`, Report model) for the HTML report
- Run: uv run python scripts/gate_phase6.py
- Decision: D-049 (phase 6 closed with its gate open: no kicad-cli here)
- Open/problem: FAIL here only on reader equivalence (not run); the other three parts pass
- Left: run the gate where kicad-cli (KiCad 8+) exists
