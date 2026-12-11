# 03 — CI end to end on the HDI fixture

**Goal:** CI runs tiers 1-3 on a real board file on every push, without downloads: the committed HDI fixture.

**To do**
- .github/workflows/ci.yml: after the fast tests, `skewgate check boards/hdi-fixture/hdi-fixture.kicad_pcb --tier 3 --constraints ...` and compare the findings with docs/triage/hdi-fixture.yaml (a small script; exit 1 on a false, untriaged or missed finding).
- Keep CI time small (no openEMS, no kicad-cli needed).

**Done when:** the workflow file is valid and the comparison script passes locally; pushed.

**Out of scope:** running the downloaded boards in CI.
