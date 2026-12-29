# Phase 75 — The memory's data rate

| Step | State | Commit |
| --- | --- | --- |
| [01-ddr3-rate](../steps/phase-75/01-ddr3-rate.md) | done | 4efac47 |
| [02-ultrascale-rate](../steps/phase-75/02-ultrascale-rate.md) | done | d28937b |
| [03-ask-for-the-rate](../steps/phase-75/03-ask-for-the-rate.md) | done | 7fdf120 |
| [04-release-0310](../steps/phase-75/04-release-0310.md) | done | e4fa59e |
| [05-phase75-gate](../steps/phase-75/05-phase75-gate.md) | done | 59ee432 |

## Handoff notes

### 02-ultrascale-rate — done (d28937b)
- What exists: `derating` in rules/ddr4.yaml, ultrascale-ddr3.yaml (UG583 Appendix B) and zynq-ps-ddr3.yaml (UG933 Appendix A); docs/triage/pack-sources.md "Limits per data rate".
- Next step will use: `PackFile.derating` (non-empty: the pack can take `data_rate`); the note "skew limits for the highest rate" in packs.py `resolve`.
- Run: uv run pytest -q tests/test_data_rate.py
- Decision: D-314 (Zynq-7000 PS: the DDR3L tables).
- Open/problem: UG583 Appendix B does not name Spartan UltraScale+ or plain UltraScale; the ddr4 pack says so. No table for LPDDR4.

### 01-ddr3-rate — done (4efac47)
- What exists: `DataRate`, `Derating`, `PackFile.for_rate` (constraints/schema.py), used in packs.py `resolve`; `derating` with Tables 68 and 69 in rules/ddr3.yaml.
- Next step will use: `derating:` in a pack (templates, memory columns, FPGA rating -> actual rate -> row); UG583 v1.29 Appendix B, Tables 157 to 160.
- Run: uv run pytest -q tests/test_data_rate.py
- Decision: D-313.
- Open/problem: UG583 also has the 2133 rating for DDR3; its 1600/1600 value is 10 ps, UG586's 5 ps. The 30 rows of UG586 were compared by a program.
