# 01 — Via stubs and return vias without a limit

**Goal:** a board fresh from `constraints init` shows its longest via stubs and farthest return vias, though nobody gave a limit.

**To do**
- On 57 of 86 public boards with a memory pack `t2.via_stub` is skipped because no group has `max_stub`; `t2.return_via` the same for
  `max_return_via`. As t2.crosstalk does since D-197: when no group has the limit, measure the groups with a memory pack's or init's nets and put
  the largest five in the check's note (net, place, value); no finding, no judgement, and the "not checked" list says so.
- The stub's quarter-wave resonance (D-074's formula) stands beside its length as a number, without a margin.
- A group with a limit is judged as before.

**Done when:** tests; triage of all boards OK; run time of tier 2 on the reference board not above 1 s more; pushed.

**Out of scope:** a default limit.
