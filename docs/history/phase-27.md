# Phase 27 history

## Handoff notes

### 01a-public-flyby-board — done (268b7b2)
- What exists: scripts/fetch_boards.sh zynq7035-som (yangbrea/zynq7035-hardware som/ @793bfe36), boards/README.md row, docs/triage/zynq7035-som.md (search record, net-tie layout), tests/test_zynq7035_som.py, step files 01b/01c
- Next step will use: skewgate/board/ KiCad reader (footprint `net_tie_pad_groups`, 108 NT* ties), skewgate/checks/t1/skew.py _members (pad-to-pad delay between endpoints)
- Run: uv run pytest -q tests/test_zynq7035_som.py
- Decision: D-138 (board chosen; step 01 split into 01a/01b/01c)
- Open/problem: kicad-cli 9 cannot load the KiCad 10 file (DRC skipped); PL DQ lanes 0-1 +15..+18 ps vs 5 ps without package delay (untriaged until 01c)

### 01b-net-tie-chains — done (0939c57)
- What exists: model Footprint.net_tie_groups + Board.tie_chains(), load._tie_groups, length._chain_length/_stacked (NetLength.ties), skew Member.note names ties, tests/fixtures/builder.py tie(), tests/test_net_ties.py
- Next step will use: net_lengths(board, nets, (driver, dram)) measures `*_TAP0/_TAP1` through ties; init (_flyby, derive regex) must map `PS_DDR_A0_TAP0` etc. to ADDR_CMD per DRAM, both prefixes PS_/PL_
- Run: uv run pytest -q tests/test_net_ties.py tests/test_zynq7035_som.py
- Decision: D-139; zynq A0: U10 41.6 / U9 56.9 mm (PS), U12 46.0 / U13 61.3 mm (PL)
- Open/problem: data-center-dram-tester has 32 tie-chain nets (supply sense), findings unchanged (231)

### 01c-flyby-board-screen — done (97fec3d)
- What exists: Pad.die_delay (load.py), skew.package_delays uses it, boards/zynq7035-som/constraints.yaml (22 groups, endpoints per DRAM, hand-made), docs/triage/zynq7035-som.md/.yaml (14 findings undecided), tests test_die_delay.py, test_zynq7035_som.py::test_screen_is_triaged, step 01d
- Next step will use: init build/_flyby/derive_groups, Board.tie_chains(), the committed zynq constraints as the compare target
- Run: uv run pytest -q tests/test_zynq7035_som.py tests/test_die_delay.py
- Decision: D-140; model vs designer KiCad segment readings -2.5 ps mean, 4.2 ps s.d.
- Open/problem: no limit or verdict can be firmer than that spread; +1V5_DDR_2 C259.1 open in our model, KiCad 10 DRC not available
