# Phase 21 history

## Phase 21 table (archived at phase end)

| Step | State | Commit |
| --- | --- | --- |
| [01-constraints-init](steps/phase-21/01-constraints-init.md) | done | artix 7/7, DDR4 30/30 groups as committed |
| [02-explain](steps/phase-21/02-explain.md) | done | 14 rule ids |
| [03-quickstart](steps/phase-21/03-quickstart.md) | done | tested page on the HDI fixture |
| [04-phase21-gate](steps/phase-21/04-phase21-gate.md) | done | gate PASS |

## Handoff notes

### 01-constraints-init — done (9440315)
- What exists: skewgate/constraints/init.py (build -> InitResult(text, packs, notes), layer_roles, memory_pack), cli `constraints init BOARD --out --pack --force`, tests/test_constraints_init.py, docs/constraints.md "Start from the board"
- Next step will use: skewgate/checks/registry.py (registered CheckSpec list), skewgate/report/methods.py (METHODS), skewgate/report/coverage.py (GROUP_LIMITS), skewgate/cli.py (app commands), docs/rules.md
- Run: uv run pytest -q tests/test_constraints_init.py
- Decision: D-113
- Open/problem: butterstick (/FPGA-DDR3L/DQ0) does not fit the pack regexes; init writes layers only and says so

### 02-explain — done (25630e1)
- What exists: skewgate/report/explain.py (EXPLAIN, Explanation, lines, index), cli `explain [RULE]`, tests/test_explain.py (registry, rules.md, skip texts, GROUP_LIMITS, CLI), README "First run" mention
- Next step will use: scripts/gate_phase17.py review_guide() (runs bash blocks of a doc), boards/butterstick, cli `constraints init`, `constraints validate`, `check --html`, `explain`
- Run: uv run pytest -q tests/test_explain.py
- Decision: D-114
- Open/problem: none

### 03-quickstart — done (f80d717)
- What exists: docs/quickstart.md (setup, constraints init, validate, check --tier 1/2 --html, explain; each block states `# exit N`), tests/test_quickstart.py (runs every `uv run skewgate` block via CliRunner, README links it first)
- Next step will use: tests/test_quickstart.py blocks(), skewgate/constraints/init.py build(), skewgate/report/explain.py EXPLAIN, scripts/gate_phase20.py (pattern), scripts/run_gates.py
- Run: uv run pytest -q tests/test_quickstart.py
- Decision: page uses the committed boards/hdi-fixture, not butterstick (its board file is fetched, not committed)
- Open/problem: none

### 04-phase21-gate — done (403f81c)
- What exists: scripts/gate_phase21.py -> evals/phase21_gate.json (init validates 4/4, groups equal on artix + DDR4, 13/13 checks explained, quick start 5/5 exits with kicad-cli, gates 5/8-20 fresh), report docs/reports/2026-12-18-phase-21-phase-end.md, docs/steps/phase-22/
- Next step will use: skewgate/constraints/init.py (_dq_prefixes, memory_pack, _lane_nets, _glob), tests/test_constraints_init.py PACKED, boards/butterstick/constraints.yaml
- Run: uv run python scripts/run_gates.py 21
- Decision: D-115 (phase 22 = Onboarding II); gate compares init groups only where the committed file is built from packs
- Open/problem: none
