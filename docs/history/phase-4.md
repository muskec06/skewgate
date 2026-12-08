# Phase 4 — Reference board (archived; gate open, D-041)

## Step table

| Step | State | Commit |
| --- | --- | --- |
| [01-choose-reference-board](steps/phase-4/01-choose-reference-board.md) | done | b9a064b |
| [02-run-and-triage](steps/phase-4/02-run-and-triage.md) | done | 128cd61 |
| [02b-package-delays](steps/phase-4/02b-package-delays.md) | partial | 50c3e0a |
| [03-seeded-faults](steps/phase-4/03-seeded-faults.md) | done | 7a78363 |
| [04-phase4-gate](steps/phase-4/04-phase4-gate.md) | partial | aafe9f6 |

## Old handoff notes

### 01-choose-reference-board — done (b9a064b)
- What exists: scripts/fetch_boards.sh (pinned b9856f7 of antmicro/artix-dc-scm → boards/artix-dc-scm/, git-ignored), boards/README.md record (Apache-2.0, counts, times); fix in board/length.py (split nodes carry the track layer)
- Next step will use: `bash scripts/fetch_boards.sh`, then `uv run skewgate check boards/artix-dc-scm/artix-dc-scm.kicad_pcb --tier 2 --constraints <new constraints.yaml>` (ddr3 + artix7 packs; DDR3_* net names, FPGA U14, DRAM U7)
- Run: bash scripts/fetch_boards.sh && uv run skewgate info boards/artix-dc-scm/artix-dc-scm.kicad_pcb
- Decision: D-035 (pinned fetch, not committed); owner: Kintex-410T board may be the second board (noted in phase-5/04)
- Open/problem: 8 layers, KiCad 9 file; info 3.8 s, DDR3 lengths 4.3 s

### 02-run-and-triage — done (128cd61)
- What exists: boards/artix-dc-scm/constraints.yaml (prefixes, endpoints, layer roles, T2 screen group), docs/triage/artix-dc-scm.md (every finding triaged), graph.py copper-overlap rules (`path_gap`, `track_in_pad`, `zones_overlap`), `net_lengths(..., endpoints)`, `ConstraintSet.prefixes/endpoints`
- Next step will use: `net_lengths` endpoints (FPGA pad = first endpoint), `skew._finding` messages, triage table rows "undecided"
- Run: uv run skewgate check boards/artix-dc-scm/artix-dc-scm.kicad_pcb --tier 2 --constraints boards/artix-dc-scm/constraints.yaml
- Decision: D-036 (copper overlap), D-037 (prefixes/endpoints), D-038 (crosstalk off until calibrated)
- Open/problem: 33 skew findings undecided without package delay; T1 5.5 s, T2 9.5 s on the board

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

### 04-phase4-gate — partial (aafe9f6)
- What exists: scripts/gate_phase4.py (tiers 1+2 on the reference board vs docs/triage/artix-dc-scm.yaml, seeded results; evals/phase4_gate.json)
- Next step will use: docs/triage/artix-dc-scm.yaml verdicts (update after 02b), `python scripts/gate_phase4.py`
- Run: bash scripts/fetch_boards.sh && uv run python scripts/gate_phase4.py
- Decision: undecided findings fail the gate (no false alarm may hide in them)
- Open/problem: FAIL — 0 false, 26 true, 33 undecided (t1.skew/pair_skew need package delays); 10 s of 300 s
- Left: 02b CSV + re-triage; phase report; archive phase 4; phase-5 table; phase-6 step files; CLAUDE.md phase
