# Phase 8 — Field validation (handoff notes moved from STATUS)

### 01-pack-source-check — partial (a1783c4)
- What exists: docs/triage/pack-sources.md (status per pack limit), rules/ddr3.yaml sources for DQ-DQS and addr-CK now UG586 v4.2 "DDR3 SDRAM, Trace Lengths"
- Next step will use: owner's PDF copies of UG586/UG583/UG471 to confirm values
- Run: uv run skewgate constraints validate boards/artix-dc-scm/constraints.yaml
- Decision: D-053 (phase 8 chosen); values only corroborated, `verified` stays false
- Open/problem: docs.amd.com renders by script; DDR3 pair skew 2 ps and impedances not found on the pages read
- Left: verbatim confirmation of every row; UG583 and UG471 not read

### 02-tool-environment — done (2cd59e8)
- What exists: scripts/install_tools.sh (kicad 9.0.9 PPA, openEMS → /opt/openEMS), docs/tooling.md; ipc2581 `_net_renames`
- Next step will use: out/ipc-cache/artix-dc-scm-*.xml (20 min export), tests/test_reader_equivalence.py, scripts/gate_phase5.py/gate_phase6.py
- Run: bash scripts/install_tools.sh && bash scripts/setup.sh
- Decision: D-054 (cloud env tools), D-055 (ButterStick approved), D-056 (KiCad 9 export quirks)
- Open/problem: artix-dc-scm equivalence: IPC reader finds 2404 of 2468 pads; KiCad 9 stack shifted by one
