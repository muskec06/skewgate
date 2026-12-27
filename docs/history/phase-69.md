# Phase 69 — Pads that meet, files read faster

## Handoff notes

### 04-phase69-gate — done (fde8828)
- What exists: scripts/gate_phase69.py (`pads`, `moved`, `read_alike`, `reading`) -> evals/phase69_gate.json PASS; phase-70 step files; phase report
- Next step will use: docs/steps/phase-70/01-corner-radii-of-ipc-2581.md; board/ipc2581.py `_shape`, model.py `Pad.corner_ratio`, `PadShape`
- Run: python3 scripts/run_gates.py 69
- Decision: D-292 (phase 70)
- Open/problem: the IPC-2581 reader drops the corner radius of round-cornered pads (older than this phase); gate 69 `moved` counts pairs with such corners apart

### 03-release-0250 — done (c12a680)
- What exists: version 0.25.0 in pyproject.toml, CHANGELOG, review.md, golden files; tests/data/findings-0.24.0.json (run with the code of cda3779)
- Next step will use: scripts/gate_phase68.py as the pattern (`joins`, `pairs`, `speed`; `_plain` can drop its rule for the order of two pads), scripts/gate_alone.py PARTS, scripts/run_gates.py `EARLY` (9 entries at most: add 69, drop 65); board/graph.py `pads_meet`; reading times of 69/02
- Run: uv run pytest -q tests/test_findings_diff.py
- Open/problem: none; the numbers in the release note are those of 69/01 and 69/02

### 02-files-read-faster — done (c4e8a48)
- What exists: board/sexpr.py `parse` takes a list of atoms, with or without a string at its end, as one token; load.py `_OFF_COPPER` drops graphics on layers that are no copper before parsing; ipc2581.py `_NAMELESS`, `_DRAWN`, ElementTree's own `find`/`findall`/`iter`, nets in a dict
- Next step will use: pyproject version, CHANGELOG, tests/data/findings-0.24.0.json by the code of 0.24.0 (cda3779), docs/steps/phase-68/04 as the pattern
- Run: uv run pytest -q tests/test_sexpr.py tests/test_board_load.py tests/test_ipc2581.py
- Open/problem: CPU time, one process per core: the five slowest KiCad files 15.7 -> 4.9 s, the five slowest IPC-2581 files 22.6 -> 12.6 s, all 248 files 214 -> 147 s; every board model and error message is the same. A reader of graphics off copper (a board outline, say) must first take that layer out of `_OFF_COPPER`

### 01-pads-that-meet — done (70e6c45)
- What exists: board/graph.py `pads_meet`, `_cores`, `_core_gap`; `_pad_item` gives round pads their `corner` and turned pads a box as wide as they are; tests in tests/test_connectivity.py
- Next step will use: board/sexpr.py, load.py, ipc2581.py; 247 public files with 5 s and more for the slowest (testcase1-revc-full.xml, data-center-rdimm-ddr4-tester)
- Run: uv run pytest -q tests/test_connectivity.py
- Decision: D-291 (pads by their shapes, edge on edge counts)
- Open/problem: 55 of 247 public files name more open places in t1.open_net (419 nets, 10 of them named for the first time), no other check changes, no file without an open net gets one. On the files that KiCad lists in full 38 of 42 changed nets have KiCad's count (0 before); the other 4 are nearer: KiCad counts loose vias and tracks, and one thermal pad edge on edge with round corners. The release note (69/03) must say this. gate_phase68.py `_plain` can drop its rule for the order of two pads

## Phase 69 — Pads that meet, files read faster

| Step | State | Commit |
| --- | --- | --- |
| [01-pads-that-meet](steps/phase-69/01-pads-that-meet.md) | done | 70e6c45 |
| [02-files-read-faster](steps/phase-69/02-files-read-faster.md) | done | c4e8a48 |
| [03-release-0250](steps/phase-69/03-release-0250.md) | done | c12a680 |
| [04-phase69-gate](steps/phase-69/04-phase69-gate.md) | done | fde8828 |
