# Phase 74 — Pilot: Marble

| Step | State | Commit |
| --- | --- | --- |
| [01-pilot-board](../steps/phase-74/01-pilot-board.md) | done | c51bd98 |
| [02-first-report](../steps/phase-74/02-first-report.md) | done | 68d3eb1 |
| [03-design-history](../steps/phase-74/03-design-history.md) | done | 068f481 |
| [04a-honest-reports](../steps/phase-74/04a-honest-reports.md) | done | 92ce2b0 |
| [04b-readable-reports](../steps/phase-74/04b-readable-reports.md) | done | 66f7bf3 |
| [05-phase74-gate](../steps/phase-74/05-phase74-gate.md) | done | daef6eb |

## Handoff notes

### 05-phase74-gate — done (daef6eb)
- What exists: scripts/gate_phase74.py (`missing_input`, `short_ways`, `sheets`, `as_before`) -> evals/phase74_gate.json PASS; `gate_phase71.same_as` allows
  for D-310; phase report; a page in Turkish for the owner, outside the repo.
- Next step will use: the owner's choice; add 74 to `EARLY` in scripts/run_gates.py (at most 9 entries, now 19, 5, 12, 46, 45, 70 to 73).
  gate 71's `same_as` stores the reports of an old commit, so a later chain does not make them again.
- Run: python3 scripts/run_gates.py 74
- Decision: none
- Open/problem: the chain took 29.6 min the evening before and 14.7 min in this run; most of that is the speed of the machine.

### 04b-readable-reports — done (66f7bf3)
- What exists: version 0.30.0 (not published). A line on AMD's package delays at the head; `other_sheet` and `follow` (report/baseline.py) keep findings and
  verdicts when a net's sheet changes, also in `diff` and the HTML page; causes count findings less than 0.1 mm over; `cosmetic` for KiCad's own.
- Next step will use: `gate_phase71.same_as("872b7b2", fields)` for the nine boards; impedance and layer_role differ on purpose (D-310).
- Run: uv run pytest -q tests/test_findings_diff.py tests/test_missing_input.py
- Decision: D-311, D-312.
- Open/problem: findings a hair over the limit stay errors, as the limit is AMD's. A net renamed in any other way is still new and gone.

### 04a-honest-reports — done (92ce2b0)
- What exists: skewgate/report/coverage.py (`missing_input`), Report.missing_input, `MISSING:` lines at the head of the summary and the HTML page; Stackup.made_up;
  impedance on a made-up stackup or on 2 mm in all is listed as info; no layer_role finding for a track inside a via; excluded DRC violations counted.
- Next step will use: `missing_input(board, constraints, runs)` for the package delays; report/causes.py, report/diff.py, report/baseline.py.
- Run: uv run pytest -q tests/test_missing_input.py
- Decision: D-310.
- Open/problem: T3's field solve still warns about impedance on a made-up stackup. The exit code stays 0 when a main check did not run.

### 03-design-history — done (068f481)
- What exists: the table of 13 layouts and the list of 8 points for step 04 in docs/triage/pilot-marble.md; no code changed
- Next step will use: points 1 to 8 there; report/summary head and exit code, init notes, checks/t2/impedance.py, board/kicad_drc.py (`--severity-all` brings exclusions), report/baseline.py. Split into 04a (1 to 4) and 04b (5 to 8, release 0.30.0)
- Run: kicad-cli pcb upgrade <file of KiCad 5>, then init and check --tier 1
- Decision: none
- Open/problem: a file without a stackup gives "0 error" while the skew check did not run, so an old board looks clean

### 02-first-report — done (68d3eb1)
- What exists: constraints/init.py `_other_sheets` (one bus over several sheets, through `names`), `_wide_part` (DIMM socket by its data nets); verdicts in docs/triage/pilot-marble.md
- Next step will use: the layouts of 2020-05-22 to 2020-06-26 and the tags v1.0 to v1.4.4 of the Marble repository; `--baseline`
- Run: uv run pytest -q tests/test_split_sheets.py
- Decision: D-309
- Open/problem: 38 skew findings on Marble need Vivado's package file for xc7k160tffg676-2, asked from the owner; six points for step 04 in the triage page

### 01-pilot-board — done (c51bd98)
- What exists: docs/triage/pilot-marble.md with the choice and the first run of 0.29.0; the steps of phase 74
- Next step will use: init on a bus over two sheets (constraints/init.py `buses`, `_dq_prefixes`; packs.py `derive_groups`), `_is_module` for DDR3
- Run: git clone https://github.com/BerkeleyLab/Marble (tag v1.4.4), then `skewgate constraints init design/Marble.kicad_pcb --out <file>`
- Decision: D-308
- Open/problem: no byte was compared with its strobe, because the bus lies on two sheets; the findings of the first run are not judged yet
