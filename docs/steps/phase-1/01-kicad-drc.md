# 01 — KiCad DRC wrapper

**Goal:** KiCad's own DRC results as skewgate findings.

**To do**
- `skewgate/checks/t1/kicad_drc.py`: run `kicad-cli pcb drc --format json --severity-all` as a subprocess with a timeout, map violations and unconnected items to Finding (rule_id `kicad.<type>`).
- When `kicad-cli` is missing: the check is listed under "skipped" in the report with the reason; not an error.
- Unit tests on a stored sample DRC JSON; one `kicad`-marked test that runs the real tool.

**Done when:** tests green; check clean; pushed.

**Out of scope:** custom rule generation (phase 2).
