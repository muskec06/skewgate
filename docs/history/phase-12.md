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
