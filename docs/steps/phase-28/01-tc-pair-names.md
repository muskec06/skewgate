# 01 — `_T`/`_C` pair names in skew checks

**Goal:** DDR4 boards that name pairs `CK_T`/`CK_C`, `DQS0_T`/`DQS0_C` get the same pair skew and
clock lag as `_P`/`_N` boards (today: "clock lag not checked" note, no t1.pair_skew).

**To do**
- One place that knows pair suffixes (`_P`/`_N`, `_T`/`_C`) used by packs.resolve `pick`,
  skew `_refs`/`_named_delay` and `_pair_findings`; keep the board model free of it.
- Tests: a builder board with `_T`/`_C` names gets t1.pair_skew and t1.clock_lag; existing boards
  give the same findings.

**Done when:** tests pass; findings on all committed boards unchanged; pushed.

**Out of scope:** new limits; other suffixes (`#`, `+/-`) unless a committed board uses them.
