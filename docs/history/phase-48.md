# Phase 48 — Release 0.10.0

## Handoff notes

### 01-seven-series — done (6613e0c)
- What exists: rules/7series.yaml (kintex7, virtex7, spartan7; UG471 v1.10 Table 1-55 read again, 79 of 79 equal); init.py `FAMILIES` with XC, XA and XQ forms; data-center-dram-tester includes it; check.sh runs the tests in three groups at once
- Next step will use: CHANGELOG.md "Unreleased"; docs/steps/phase-44/03-release-0-9.md
- Run: uv run pytest -q tests/test_zynq7_family_pack.py
- Decision: D-221
- Open/problem: t2.fpga_pins has nothing to judge on data-center-dram-tester without an XDC

## Phase 48 — Release 0.10.0

| Step | State | Commit |
| --- | --- | --- |
| [01-seven-series](steps/phase-48/01-seven-series.md) | done | 6613e0c |
| [02-release-0-10](steps/phase-48/02-release-0-10.md) | done | 3c222c8 |
| [02b-open-pins](steps/phase-48/02b-open-pins.md) | done | 2cbe12b |
| [03-phase48-gate](steps/phase-48/03-phase48-gate.md) | done | 22d2cac |
