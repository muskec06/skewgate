# Status

Each session does the first "pending" or "partial" step in the table below.
Rules: CLAUDE.md → "Session routine".

**Next step:** phase-8/04-third-board (ButterStick approved); 03 partial: owner accepts gate 5 part 3 and sends the Vivado CSV; 01 partial: owner confirms pack values
**Report counter:** 1/4 finished steps (interim report at 4; phase report at phase end)
**Last report:** docs/reports/2026-12-08-phase-7-phase-end.md
**Finished phases:** 0, 1, 2, 3, 4 (gate open, D-041), 5 (gate open, D-046), 6 (gate open, D-049), 7

## Phases

| Phase | Name | Steps | State |
| --- | --- | --- | --- |
| 0 | Foundation | 5 | done |
| 1 | T1 fast checks | 6 | done |
| 2 | Constraint compiler | 5 | done |
| 3 | T2 checks | 6 | done |
| 4 | Reference board | 5 | done (gate open) |
| 5 | T3 + DDR4 | 5 | done (gate open) |
| 6 | ECAD interop | 5 | done (gate open) |
| 7 | Product | 6 | done |
| 8 | Field validation | 5 | active |

## Phase 8 — Field validation

| Step | State | Commit |
| --- | --- | --- |
| [01-pack-source-check](steps/phase-8/01-pack-source-check.md) | partial | a1783c4 |
| [02-tool-environment](steps/phase-8/02-tool-environment.md) | done | 2cd59e8 |
| [03-close-open-gates](steps/phase-8/03-close-open-gates.md) | partial (gate 6 PASS; 5 and 4 wait for the owner) | c145c24 |
| [04-third-board](steps/phase-8/04-third-board.md) | pending (owner approved ButterStick, D-055) | |
| [05-phase8-gate](steps/phase-8/05-phase8-gate.md) | pending | |

## Open items

Carried over (gates open): phase 6 (D-049) reader equivalence needs kicad-cli; phase 5 (D-046) T3
needs openEMS (also finish phase-5/01 slow validation); phase 4 (D-041) needs the owner's Vivado
`pkg_delays.csv` for [02b-package-delays](steps/phase-4/02b-package-delays.md).
Owner reminder (asked 2026-12-08): remind the owner about the Vivado `pkg_delays.csv` at each phase gate.

States: pending · partial · done · skipped · deferred

## Tried and rejected (at most 5 lines; older ones go to history)

- none yet

## Handoff notes (last 3)

### 03-close-open-gates — partial (c145c24)
- What exists: gate 6 PASS; gate 5 parts 1-2 pass (Z0 0.65 % off, 52 true / 0 false, T1-T3 379 s); sim/openems.py `z0_line`, `solved_z0`, graded `mesh`; graph `_in_zone`; IPC refdes/pin suffix undo
- Next step will use: scripts/fetch_boards.sh pattern, docs/triage/*.yaml format, rules/ddr3.yaml (ButterStick has DDR3L)
- Run: uv run python scripts/gate_phase5.py && uv run python scripts/gate_phase6.py
- Decision: D-057 (T3 Z0 method), D-058 (zone reach; kicad.* filters)
- Open/problem: closed-form Z0 ignores copper thickness (t/h 0.47 on DDR4 board: 64 vs ~56 ohm)
- Left: gate 5 part 3 needs a coupled-line solver (new check, owner to accept or schedule); gate 4 needs pkg_delays.csv; seeded squeeze 0/2 (unchanged)

### 02-tool-environment — done (2cd59e8)
- What exists: scripts/install_tools.sh (kicad 9.0.9 PPA, openEMS → /opt/openEMS), docs/tooling.md; ipc2581 `_net_renames`
- Next step will use: out/ipc-cache/artix-dc-scm-*.xml (20 min export), tests/test_reader_equivalence.py, scripts/gate_phase5.py/gate_phase6.py
- Run: bash scripts/install_tools.sh && bash scripts/setup.sh
- Decision: D-054 (cloud env tools), D-055 (ButterStick approved), D-056 (KiCad 9 export quirks)
- Open/problem: artix-dc-scm equivalence: IPC reader finds 2404 of 2468 pads; KiCad 9 stack shifted by one

### 01-pack-source-check — partial (a1783c4)
- What exists: docs/triage/pack-sources.md (status per pack limit), rules/ddr3.yaml sources for DQ-DQS and addr-CK now UG586 v4.2 "DDR3 SDRAM, Trace Lengths"
- Next step will use: owner's PDF copies of UG586/UG583/UG471 to confirm values
- Run: uv run skewgate constraints validate boards/artix-dc-scm/constraints.yaml
- Decision: D-053 (phase 8 chosen); values only corroborated, `verified` stays false
- Open/problem: docs.amd.com renders by script; DDR3 pair skew 2 ps and impedances not found on the pages read
- Left: verbatim confirmation of every row; UG583 and UG471 not read
