# Phase 75 — The memory's data rate

## Handoff notes

### 01-ddr3-rate — done (4efac47)
- What exists: `DataRate`, `Derating`, `PackFile.for_rate` (constraints/schema.py), used in packs.py `resolve`; `derating` with Tables 68 and 69 in rules/ddr3.yaml.
- Next step will use: `derating:` in a pack (templates, memory columns, FPGA rating -> actual rate -> row); UG583 v1.29 Appendix B, Tables 157 to 160.
- Run: uv run pytest -q tests/test_data_rate.py
- Decision: D-313.
- Open/problem: UG583 also has the 2133 rating for DDR3; its 1600/1600 value is 10 ps, UG586's 5 ps. The 30 rows of UG586 were compared by a program.
