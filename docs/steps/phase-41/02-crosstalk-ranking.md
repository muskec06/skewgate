# 02 — Crosstalk without a limit

**Goal:** t2.crosstalk runs on no committed board, because no vendor gives a noise limit (D-158). A reviewer still wants to
know which nets are coupled most.

**To do**
- A group with `rise_time` and no `max_crosstalk`: the victims with the largest solved noise are listed in the report as
  information (net, aggressors, percent, place), never as findings and never against a limit.
- `skewgate init` writes the commented `rise_time` line with what it does.
- Cost on the seven boards; the list is bounded (a few rows) and deterministic.
- docs/t3.md, docs/rules.md, docs/constraints.md.

**Done when:** the reference board with a rise time shows the list and no new finding; tests; pushed.

**Out of scope:** a default limit or a default rise time.
