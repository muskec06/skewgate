# Phase 52 — LPDDR4

## Handoff notes

### 01-lpddr4-pack — done (fb055c3)
- What exists: rules/lpddr4.yaml (UG583 v1.29 Tables 48 to 54), groups per channel `DQ_lane{n}_A`, `DQS{n}_A_pair`, `ADDR_CMD_A`, or
  without a channel for names numbered through; pairs.py `_CHANNEL` (`DQS0_T_A`); tests/test_lpddr4_pack.py.
- Next step will use: `includes: [lpddr4]`, `prefixes: {lpddr4: ...}`; canonical names `DQ0_A`, `DMI0_A`, `DQS0_A_P`, `CA0_A`, `CK_A_P`.
- Run: `uv run pytest -q tests/test_lpddr4_pack.py`
- Decision: D-236. Findings of the eight boards here are unchanged.
- Open/problem: init still says that no pack has LPDDR4 limits (D-233) until 52/02.

## Phase 52 — LPDDR4

| Step | State | Commit |
| --- | --- | --- |
| [01-lpddr4-pack](steps/phase-52/01-lpddr4-pack.md) | done | fb055c3 |
| [02-lpddr4-init](steps/phase-52/02-lpddr4-init.md) | done | 028ea2b |
| [03-fifth-round](steps/phase-52/03-fifth-round.md) | done | 611f349 |
| [04-phase52-gate](steps/phase-52/04-phase52-gate.md) | done | a728da4 |
