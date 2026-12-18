# 02 — T3 cache in `watch` and cache cleanup

**Goal:** `skewgate watch --tier 3` solves only changed sections, and the cache does not grow without bound.

**To do**
- skewgate watch sets the T3 cache dir to `<out>/cache/t3` like `check` (D-104), with `--no-cache`.
- A cache hit touches the file; at the start of a run files not used for 30 days are deleted.
- Tests: watch second run reports "from cache"; an old file is removed, a fresh one kept.

**Done when:** tests pass; docs/t3.md cache paragraph updated; pushed.

**Out of scope:** a shared cache across machines; caching T1/T2.
