# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** phase-1/04-skew-groups
**Report counter:** 3/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-08-phase-0-phase-end.md
**Finished phases:** 0

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 5 | done |
| 1 | T1 fast checks | 6 | active |
| 2 | Constraint compiler | 5 | pending |
| 3 | T2 checks | 6 | pending |
| 4 | Reference board | 4 | pending |
| 5 | T3 + DDR4 | 5 | pending |
| 6 | ECAD interop | 5 | pending |
| 7 | Product | — | pending |

## Phase 1 — T1 fast checks

| Step | State | Commit |
| --- | --- | --- |
| [01-kicad-drc](steps/phase-1/01-kicad-drc.md) | done | 8fcef96 |
| [02-connectivity](steps/phase-1/02-connectivity.md) | done | 46fa5df |
| [03-length-delay](steps/phase-1/03-length-delay.md) | done | c36bd6e |
| [04-skew-groups](steps/phase-1/04-skew-groups.md) | pending | |
| [05-spacing](steps/phase-1/05-spacing.md) | pending | |
| [06-phase1-gate](steps/phase-1/06-phase1-gate.md) | pending | |

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- none yet

## Handoff notes (last 3)

### 03-length-delay — done (c36bd6e)
- What exists: skewgate/board/delay.py (`StackupDelays.track_ps_per_mm/via_length/via_ps`, `microstrip_eps_eff`, `ps_per_mm`), skewgate/board/length.py (`pad_to_pad(board, net, (ref, pin), (ref, pin)) -> PathResult`, `net_lengths(board, nets) -> list[NetLength]`, `build_length_graph`, `arc_length`), `skewgate lengths`
- Next step will use: `net_lengths(board, nets)` (`.delay_ps`, `.length_mm`, `.path`), `StackupDelays(board).track_ps_per_mm(layer, width)` to convert ps offsets to mm
- Run: uv run skewgate lengths tests/data/four_layer.kicad_pcb
- Decision: D-023 (length/delay conventions; die delay excluded)
- Open/problem: multi-pad nets report "total" routed length only; 50k segments / 100 nets: 1.7 s

### 02-connectivity — done (46fa5df)
- What exists: skewgate/board/graph.py (`connectivity(board) -> list[NetGraph]`, `net_items`, `build_graph`, `touches`, `NetGraph.pad_islands`), skewgate/checks/t1/open_net.py (`t1.open_net`), registry `CheckResult(findings, note)` + `CheckRun.note` shown in summary
- Next step will use: `net_items(board)[net]` items (kind/index/layers/ends/path) and `touches()` to walk pad-to-pad paths; arcs are track items with index len(segments)+i
- Run: uv run pytest -q tests/test_connectivity.py
- Decision: D-022 (zone outline = filled, pad rectangle either orientation, CheckResult notes)
- Open/problem: plane_split fixture CTRL now returns to F.Cu by a via; four_layer test board fixed to be fully connected; 50k segments: 0.3 s

### 01-kicad-drc — done (8fcef96)
- What exists: skewgate/board/kicad_drc.py (`run_drc`, `parse_drc`, `find_kicad_cli`, `DrcViolation` with parsed limit/measured), skewgate/checks/t1/kicad_drc.py (`@check("kicad.drc", 1)`, `to_findings`), `Board.source`, tests/data/drc_sample.json, tests/test_kicad_drc.py (fake kicad-cli scripts)
- Next step will use: register new t1 checks by importing them in skewgate/checks/t1/__init__.py; `Board.pads`, `Board.segments`, `Board.vias`, `Board.zones`
- Run: uv run pytest -q tests/test_kicad_drc.py
- Decision: D-020 (tool + DRC JSON live in board/), D-021 (missing tool = skipped, broken run = failed)
- Open/problem: DRC JSON sample is hand-written from the KiCad schema; real-tool test is `kicad`-marked and has not run here
