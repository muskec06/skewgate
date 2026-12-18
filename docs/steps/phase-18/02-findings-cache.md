# 02 — Reuse T3 results for unchanged sections

**Goal:** A tier-3 rerun after a small board change solves only the sections whose geometry or stackup changed.

**To do**
- skewgate/sim cache: key = hash of a section's solver input (geometry, stackup, solver, grid, version); value = its result; stored under out/cache (never committed), `--no-cache` to bypass.
- `skewgate check --tier 3` reads/writes it; the summary says "N sections from cache".
- Tests: second run on the HDI fixture solves 0 sections and gives identical findings; changing one segment invalidates only its sections.

**Done when:** tests pass; reference board second T3 run under 30 s; pushed.

**Out of scope:** remote or shared caches.
