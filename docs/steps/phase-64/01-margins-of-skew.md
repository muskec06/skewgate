# 01 — Margins of skew and delay

**Goal:** a group without a finding says how close it is to its limit.

**To do**
- A lane at 8.2 of 8.3 ps and one at 0.5 ps read the same today: nothing. CheckResult gets `margins`: group, limit field, worst value, limit,
  unit, net. t1.skew, t1.pair_skew, t1.clock_lag and t1.delay_range fill it, for groups with findings too.
- findings.json carries them; the text names the groups within limits that use the most of them.

**Done when:** tests; values equal those of the findings where there are any; reports of older versions still load; pushed.

**Out of scope:** a new limit or severity for being close.
