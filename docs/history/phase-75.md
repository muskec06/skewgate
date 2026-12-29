# Phase 75 — The memory's data rate

| Step | State | Commit |
| --- | --- | --- |
| [01-ddr3-rate](../steps/phase-75/01-ddr3-rate.md) | done | 4efac47 |
| [02-ultrascale-rate](../steps/phase-75/02-ultrascale-rate.md) | done | d28937b |
| [03-ask-for-the-rate](../steps/phase-75/03-ask-for-the-rate.md) | done | 7fdf120 |
| [04-release-0310](../steps/phase-75/04-release-0310.md) | done | e4fa59e |
| [05-phase75-gate](../steps/phase-75/05-phase75-gate.md) | done | 59ee432 |

## Handoff notes

### 04-release-0310 — done (e4fa59e)
- What exists: version 0.31.0 (not published), CHANGELOG, tests/data/findings-0.30.0.json written by the code of 0.30.0.
- Next step will use: scripts/gate_phase74.py as the pattern; OLD_COMMIT 258ded1 (0.30.0); `gate_phase71.same_as`; the rates' numbers written again from UG586, UG583 and UG933; add 74 to `EARLY` in scripts/run_gates.py (at most 9 entries).
- Run: uv run skewgate --version
- Result: 247 public files (tier 1, 21 not usable) and nine boards (tier 2): no finding, margin or "not checked" line differs from 0.30.0.
- Open/problem: gates 5 and 8 to 74 have to run again, the code changed.

### 03-ask-for-the-rate — done (7fdf120)
- What exists: `rates_open`, `RateOpen.could_pass` (constraints/packs.py), used by `missing_input` (report/coverage.py, now takes the findings); init's commented `data_rate` line and its "fill:" note.
- Next step will use: version 0.31.0; the comparison of files against 0.30.0 is done for tier 1 (below).
- Run: uv run pytest -q tests/test_data_rate.py
- Decision: D-315. Found on the way: init's groups per fly-by device kept the pack's old limit under `data_rate`; fixed.
- 247 public files and nine boards: no finding differs from 0.30.0. 64 files get the line, 28 the comment from init. The pilot board: 70 of 70.
- Open/problem: init gives no comment where it knows no AMD part, though it may take AMD's ddr3 pack; the report still asks.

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
