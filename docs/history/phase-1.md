# Phase 1 — T1 fast checks (archived)

## Step table

| Step | State | Commit |
| --- | --- | --- |
| [01-kicad-drc](steps/phase-1/01-kicad-drc.md) | done | 8fcef96 |
| [02-connectivity](steps/phase-1/02-connectivity.md) | done | 46fa5df |
| [03-length-delay](steps/phase-1/03-length-delay.md) | done | c36bd6e |
| [04-skew-groups](steps/phase-1/04-skew-groups.md) | done | 6d5df3f |
| [05-spacing](steps/phase-1/05-spacing.md) | done | 2f85c9e |
| [06-phase1-gate](steps/phase-1/06-phase1-gate.md) | done | 99d6867 |


## Old handoff notes

### 01-kicad-drc — done (8fcef96)
- What exists: skewgate/board/kicad_drc.py (`run_drc`, `parse_drc`, `find_kicad_cli`, `DrcViolation` with parsed limit/measured), skewgate/checks/t1/kicad_drc.py (`@check("kicad.drc", 1)`, `to_findings`), `Board.source`, tests/data/drc_sample.json, tests/test_kicad_drc.py (fake kicad-cli scripts)
- Next step will use: register new t1 checks by importing them in skewgate/checks/t1/__init__.py; `Board.pads`, `Board.segments`, `Board.vias`, `Board.zones`
- Run: uv run pytest -q tests/test_kicad_drc.py
- Decision: D-020 (tool + DRC JSON live in board/), D-021 (missing tool = skipped, broken run = failed)
- Open/problem: DRC JSON sample is hand-written from the KiCad schema; real-tool test is `kicad`-marked and has not run here

### 02-connectivity — done (46fa5df)
- What exists: skewgate/board/graph.py (`connectivity(board) -> list[NetGraph]`, `net_items`, `build_graph`, `touches`, `NetGraph.pad_islands`), skewgate/checks/t1/open_net.py (`t1.open_net`), registry `CheckResult(findings, note)` + `CheckRun.note` shown in summary
- Next step will use: `net_items(board)[net]` items (kind/index/layers/ends/path) and `touches()` to walk pad-to-pad paths; arcs are track items with index len(segments)+i
- Run: uv run pytest -q tests/test_connectivity.py
- Decision: D-022 (zone outline = filled, pad rectangle either orientation, CheckResult notes)
- Open/problem: plane_split fixture CTRL now returns to F.Cu by a via; four_layer test board fixed to be fully connected; 50k segments: 0.3 s

### 03-length-delay — done (c36bd6e)
- What exists: skewgate/board/delay.py (`StackupDelays.track_ps_per_mm/via_length/via_ps`, `microstrip_eps_eff`, `ps_per_mm`), skewgate/board/length.py (`pad_to_pad(board, net, (ref, pin), (ref, pin)) -> PathResult`, `net_lengths(board, nets) -> list[NetLength]`, `build_length_graph`, `arc_length`), `skewgate lengths`
- Next step will use: `net_lengths(board, nets)` (`.delay_ps`, `.length_mm`, `.path`), `StackupDelays(board).track_ps_per_mm(layer, width)` to convert ps offsets to mm
- Run: uv run skewgate lengths tests/data/four_layer.kicad_pcb
- Decision: D-023 (length/delay conventions; die delay excluded)
- Open/problem: multi-pad nets report "total" routed length only; 50k segments / 100 nets: 1.7 s

### 04-skew-groups — done (6d5df3f)
- What exists: skewgate/constraints/groups.py (`DelayGroup`, `delay_groups(constraints)`), skewgate/checks/t1/skew.py (`t1.skew` incl. `t1.pair_skew` findings, `t1.delay_range`, `best_window`), tests/fixtures/constraints/bus.yaml, `check[F]` decorator keeps the function type
- Next step will use: constraints read from `constraints.data[...]` with a pydantic model and `ConstraintsError` (same pattern as groups.py); `Finding.source` from the constraint entry
- Run: uv run skewgate check <board> --tier 1 --constraints tests/fixtures/constraints/bus.yaml
- Decision: D-024 (best-window skew, _P/_N pairs)
- Open/problem: package delay not included (noted in each message); multi-pad nets use total routed delay

### 05-spacing — done (2f85c9e)
- What exists: skewgate/constraints/spacing.py (`SpacingRule`, `spacing_rules`), skewgate/checks/t1/spacing.py (`t1.parallel_spacing`, `parallel_overlap`, `same_diff_pair`), spacing rule added to tests/fixtures/constraints/bus.yaml
- Next step will use: tests/fixtures/constraints/bus.yaml for every fixture; all tier-1 checks register via skewgate/checks/t1/__init__.py
- Run: uv run pytest -q tests/test_spacing.py
- Decision: D-025 (rule covers pair if either net matches; strictest wins; _P/_N exempt)
- Open/problem: arcs not screened; 5,000 segments in 0.16 s

### 06-phase1-gate — done (99d6867)
- What exists: scripts/gate_phase1.py (tier 1 on all fixtures vs expectations, T1 timing, evals/phase1_gate.json), tests/fixtures/expected.py (`TIER1`, `CONSTRAINTS` per fixture), tests/fixtures/constraints/base.yaml, tests/test_gate_phase1.py, docs/steps/phase-3/*
- Next step will use: skewgate/constraints/groups.py and spacing.py are the phase-1 formats to replace; fixtures' YAML in tests/fixtures/constraints/ must keep giving TIER1
- Run: uv run python scripts/gate_phase1.py
- Decision: gate compares only skewgate's own t1.* findings; kicad.* depend on the installed KiCad
- Open/problem: T1 on the 5,000-segment board 0.2 s without kicad-cli; DRC time unknown

### 01-constraints-schema — done (908895a)
- What exists: skewgate/constraints/schema.py (`ConstraintSet`, `Limit`, `Source`, `Group`, `SpacingRule`, `NetClassSpec`, `ImpedanceTarget`, `.limits()`), constraints/model.py (`load_constraints`, `constraints_from_data`, `Constraints.spec`, `ConstraintsError.errors` with file:line), `skewgate constraints validate`
- Next step will use: `constraints.spec.net_classes / groups / spacing`, `Limit.value` (internal units) and `str(Limit.source)` for rule comments
- Run: uv run skewgate constraints validate tests/fixtures/constraints/bus.yaml
- Decision: D-026 (limit format, unit conversion, phase-1 formats removed)
- Open/problem: `includes` is parsed but not resolved yet (step 04)
