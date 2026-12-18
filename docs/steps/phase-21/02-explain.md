# 02 — `skewgate explain <rule-id>`

**Goal:** A reviewer can ask what a check measures, which constraint fields it reads and when it is skipped, without reading code.

**To do**
- `skewgate explain t2.via_stub` prints: tier, methods (D-111) with descriptions, constraint fields it reads (from coverage.GROUP_LIMITS and a small per-check table), skip reasons, the docs page.
- `skewgate explain` without an argument lists all rule ids with one line each.
- Test: every registered check has an entry; the docs page names exist.

**Done when:** tests pass; README mentions it; pushed.

**Out of scope:** changing checks.
