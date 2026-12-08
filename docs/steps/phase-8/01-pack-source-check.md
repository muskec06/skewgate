# 01 — Pack source check

**Goal:** Every rule-pack limit is checked against its cited document, or the gap is recorded.

**To do**
- Read the cited sections (UG586 DDR3 Trace Lengths / PCB, UG583 DDR4, UG471 VCCO) and record per limit: value on the page, exact section title, revision/date, how it was read.
- Update `section` and `revision` in rules/*.yaml; set `verified: true` only for values the owner (or a verbatim read of the page) confirmed.
- docs/triage/pack-sources.md: table of limits, status, open questions.

**Done when:** table committed; packs updated; check clean; pushed.

**Out of scope:** new checks (e.g. CK-to-DQS window); new packs.
