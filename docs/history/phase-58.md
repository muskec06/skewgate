# Phase 58 — What the reader leaves out

## Handoff notes

### 02-cadence — done (cfe91a7)
- What exists: ipc2581.py `etched`, `_on_copper`; `Board.unknown_planes`; open_net.py `_beyond_doubt`; tests/test_ipc_negative.py; the table of files in docs/triage/blind-runs.md
- Next step will use: BeagleBone Black (MT41K256M16 on DDR_* nets, 6 layers) from the IPC-2581 file; constraints/init.py `build`
- Run: uv run pytest -q tests/test_ipc_negative.py tests/test_ipc_shapes.py
- Decision: D-260 (negative planes; turned first, then mirrored)
- Open/problem: findings on IPC-2581 files change, so a release 0.16.0 is due before the gate; same commit as 59/01

### 01-altium — done (cfe91a7)
- What exists: ipc2581.py `_number`, `_function`, pads and holes under PadStack; coverage.py line "no pad has a net"; tests/test_ipc_altium.py
- Next step will use: the same reader on Allegro files
- Run: uv run pytest -q tests/test_ipc_altium.py
- Decision: D-259

### 04-phase58-gate — done (b7d8690)
- What exists: scripts/gate_phase58.py -> evals/phase58_gate.json PASS; phase-59 step files; report docs/reports/2026-12-25-phase-58-phase-end.md
- Next step will use: docs/steps/phase-59/01-altium.md; skewgate/board/ipc2581.py `_Reader.board`; report/coverage.py
- Run: python3 scripts/run_gates.py 58
- Decision: D-258 (phase 59)
- Open/problem: the gate chain is close to its 30 min of wall time

### 03b-release-0150 — done (e1770d0)
- What exists: version 0.15.0; CHANGELOG entry; tests/data/findings-0.14.0.json (flyby-fixture, written by the 0.14.0 code)
- Next step will use: scripts/gate_phase57.py as the model of gate_phase58.py, with old_report on 0.14.0
- Run: uv run pytest -q -m package
- Open/problem: not published (D-093)

### 03-two-readers — done (6441b2a)
- What exists: ipc2581.py `_shapes`, `_rounded`, `_area`; coverage.py `_default_stack`; load.py `_track_layer`; tests/test_ipc_shapes.py
- Next step will use: findings-0.14.0.json written by the 0.14.0 code (e947af7), CHANGELOG, docs/review.md
- Run: uv run pytest -q tests/test_ipc_shapes.py; uv run pytest -q -m kicad tests/test_reader_equivalence.py
- Decision: D-257 (what the IPC-2581 reader takes; a stackup nobody entered is named; an empty board is an error)
- Checked: 88 public boards read twice; every difference in findings comes from the export
- Open/problem: 0.15.0 release step added before the gate (03b), as findings changed in 58/01 and 58/02

### 02-read-them — done (7e7019d)
- What exists: graphics.py `drawn_pad`, `pad_zones`; graph.py `pad_corners`, `zones_overlap` (common edge); `Zone.drawn`
- Next step will use: tests/test_reader_equivalence.py; board/ipc2581.py; `kicad-cli pcb export ipc2581`
- Run: uv run pytest -q tests/test_board_graphics.py tests/test_zone_arrays.py
- Decision: D-256 (custom pads by their shape; joints of pads and fills)
- Checked: open nets of 104 public boards against KiCad: only explained differences left; nine boards here unchanged
- Open/problem: back-drilled vias are named, not subtracted (no board seen has one); findings change: release note needed (0.15.0)

## Phase 58 — What the reader leaves out

| Step | State | Commit |
| --- | --- | --- |
| [01-what-is-not-read](steps/phase-58/01-what-is-not-read.md) | done | 0af9ba5 |
| [02-read-them](steps/phase-58/02-read-them.md) | done | 7e7019d |
| [03-two-readers](steps/phase-58/03-two-readers.md) | done | 6441b2a |
| [03b-release-0150](steps/phase-58/03b-release-0150.md) | done | e1770d0 |
| [04-phase58-gate](steps/phase-58/04-phase58-gate.md) | done | b7d8690 |
