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
