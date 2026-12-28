# Phase 72 — Second processor family: TI AM6x

| Step | State | Commit |
| --- | --- | --- |
| [01-processor-sources](../steps/phase-72/01-processor-sources.md) | done | dc2dcfa |
| [02-ti-packs](../steps/phase-72/02-ti-packs.md) | done | 17a9de8 |
| [03-ti-boards](../steps/phase-72/03-ti-boards.md) | done | 04bca73 |
| [04-release-0280](../steps/phase-72/04-release-0280.md) | done | 5a200ac |
| [05-phase72-gate](../steps/phase-72/05-phase72-gate.md) | done | f0872db |

## Handoff notes

### 05-phase72-gate — done (f0872db)
- What exists: scripts/gate_phase72.py (`limits`, `package`, `parts`, `as_before`) -> evals/phase72_gate.json PASS; gate_phase71.py `same_as(commit, fields)`; phase report
- Next step will use: the owner's choice; `same_as` to hold the repo's boards against an older version
- Run: python3 scripts/run_gates.py 72
- Decision: none
- Open/problem: no phase 73 is written. Both sides of every limit of a pack in delays are tried with track in stripline alone, where the gate can work the delay out itself

### 04-release-0280 — done (5a200ac)
- What exists: version 0.28.0, CHANGELOG, tests/data/findings-0.27.0.json (flyby-fixture, written by the code of 48550db), interim report
- Next step will use: scripts/gate_phase71.py `limits`, `as_before` (OLD_COMMIT = 48550db), gate_phase58 `release`, `old_report`
- Run: uv run pytest -q -m package
- Decision: none
- Open/problem: tier 1 and 2 reports of the 9 repo boards equal those of 0.27.0 (findings, margins, not_checked); of the 247 public files only tier 1 was compared

### 03-ti-boards — done (04bca73)
- What exists: `Group.microstrip_factor`, `max_pair_skew` as a length (constraints/schema.py, checks/t1/skew.py `_as_stripline`); board/adopt.py `with_nets`, `Board.adopted`; board/shorts.py `drilled`; rules/ti-am62x-ddr4.yaml in mil
- Next step will use: the counts in docs/triage/pack-sources.md "Seen on the three boards"; changes since 0.27.0 are D-300 to D-303
- Run: uv run pytest -q tests/test_ti_packs.py tests/test_adopt.py
- Decision: D-302 (replaces part of D-301), D-303
- Open/problem: 247 public files give the same tier-1 findings as before. An Altium import leaves areas without a fill where another area lies over them: t1.open_net reports them, true for the file. No public AM62x/AM62A LPDDR4 board

### 02-ti-packs — done (17a9de8)
- What exists: rules/ti-{am62x-ddr4,am62x-lpddr4,am62a-lpddr4,am64x-lpddr4,j722s-lpddr4}.yaml, constraints/init.py `TI_PACKS` and 4 families, `Group.min_skew` (schema, t1.skew, exports), `_undecided` for ps, package delay file by pin function
- Next step will use: `skewgate constraints init` on the 3 boards; `fpga:` entry with `package_delays` (pin,min_ps,max_ps)
- Run: uv run pytest -q tests/test_ti_packs.py
- Decision: D-301
- Open/problem: 247 public files give the same tier-1 findings as before (21 fail to load, as before); boards from Allegro have no stackup, so t1.skew skips there until one is entered; BeaglePlay from Altium has 16 skew findings against 2 and 4 ps, not looked at yet

### 01-processor-sources — done (dc2dcfa)
- What exists: docs/triage/pack-sources.md "Processors, second family (phase-72/01)" with TI's numbers and pages; step files of phase 72
- Next step will use: rules/stm32mp1-ddr3.yaml (`clock` and lag window), constraints/init.py `FAMILIES`, `Family.processor`, `ST_PACKS`; `Group.with_package` (lengths only today, checks/t1/skew.py `_undecided`)
- Run: grep -n "Processors, second family" -A 45 docs/triage/pack-sources.md
- Decision: D-300 (TI AM6x)
- Open/problem: boards by `kicad-cli pcb import` from openbeagle.org (beagleplay, pocketbeagle-2, beagley-ai; LFS files); from Allegro no stackup and many shorts
