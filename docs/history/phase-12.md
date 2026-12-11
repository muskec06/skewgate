# Phase 12 history

## Phase 12 table (archived at phase end)

| Step | State | Commit |
| --- | --- | --- |
| 01-via-kind-from-span | done | 91ad7ae |
| 02-screen-calibration-bands | done | 25a42f0 |
| 03-tier-runtime-record | done | 1d0a308 |
| 04-phase12-gate | done (gate PASS) | a9e71a3 |

### 01-via-kind-from-span — done (91ad7ae)
- What exists: board/load.py `_via_kind(keyword, span)`, tests (test_via_kind_from_span, kind equality in test_ipc2581), four_layer.kicad_pcb via keyword fixed
- Next step will use: scripts/calibrate_crosstalk.py, evals/crosstalk_calibration.json, t2/crosstalk.py KB_MAX / Coupling.calibrated, scripts/gate_phase5.py part 3, gate_phase9.py calibration()
- Run: uv run pytest -q tests/test_board_load.py tests/test_ipc2581.py
- Decision: D-077
- Open/problem: readers equal on via kinds for four_layer, ButterStick, artix-dc-scm (out/ipc-cache exports; IPC has no micro kind)

### 02-screen-calibration-bands — done (25a42f0)
- What exists: scripts/calibrate_crosstalk.py (672-point grid in screen ratios, 4 processes, --check), skewgate/checks/t2/crosstalk_table.py (generated KB_TABLE), crosstalk.kb_bound / Coupling.outer, evals/crosstalk_calibration.json (table + rows)
- Next step will use: skewgate.pipeline.run_pipeline (report.checks with seconds?), scripts/gate_phase5.py tier timing, boards/* paths, kicad-cli presence
- Run: uv run python scripts/calibrate_crosstalk.py --check
- Decision: D-078
- Open/problem: DDR4 DQ screen/solve ratio 3.4x (was 3.1-3.5x): their cell stays at 0.39; wide traces gain 30-40 %; code went through wip/12-02-screen-calibration-bands (remote branch left, delete needs the owner)

### 03-tier-runtime-record — done (1d0a308)
- What exists: scripts/runtimes.py -> evals/runtimes.json (per board: load, kicad.drc, T1/T2/T3 with and without kicad-cli, slowest checks)
- Next step will use: evals/runtimes.json reference_within_budget, evals/phase{5,8,9,10,11}_gate.json, out/ipc-cache exports for the via-kind comparison, crosstalk calibration --check
- Run: uv run python scripts/runtimes.py (about 9 min)
- Decision: D-079
- Open/problem: artix T1 6.1 s own + 15.2 s kicad-cli DRC; DDR4 T2 via_stub 25.7 s (slowest own T2 check); T3 artix 249 s field solve

### 04-phase12-gate — done (a9e71a3)
- What exists: scripts/gate_phase12.py -> evals/phase12_gate.json (via kinds equal on 3 boards, table interior check 0.84, screen/solve 3.4-8.9x, artix T1 own 6.1 s, gates 5/8-11), tests/test_reader_equivalence.py via-kind check, report docs/reports/2026-12-11-phase-12-phase-end.md, docs/steps/phase-13/01-04
- Next step will use: docs/workflows.md, README.md, decisions D-057..D-079, skewgate/checks/t3/field_solve.py docstring, evals/runtimes.json
- Run: uv run python scripts/gate_phase12.py (after gates 5, 8-11 and scripts/runtimes.py)
- Decision: D-080 (phase 13 = Release readiness)
- Open/problem: Vivado pkg_delays.csv still missing (D-062); remote branch wip/12-02-screen-calibration-bands can be deleted by the owner
