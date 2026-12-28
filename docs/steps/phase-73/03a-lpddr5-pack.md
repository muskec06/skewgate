# 03a — An LPDDR5 pack

**Goal:** a board with LPDDR5 is judged by the limits of UG863 v1.12 (docs/triage/pack-sources.md, "LPDDR5 and DDR5").

**To do**
- UG863's two LPDDR5 tables read once more on their pages, the sign of "Data to RDQS 0 to +80" first.
- The 315-ball table in constraints/lpballs.py; lanes with two references (WCK and RDQS), CA and CS with limits of their own.
- rules/lpddr5.yaml; `constraints init` takes it for the package or for CA0 to CA6 with WCK; Versal part numbers; for another maker's
  controller the note says whose limits these are.
- The pack says that no check looks at via stubs.
- The public board (RK3576, 14 layers) from `init` to the report: every finding looked at; findings stay outside the repo.

**Done when:** tests, with a seeded fault per limit; no false finding left without a known cause; other boards' `init` unchanged; pushed.

**Out of scope:** DDR5; via stubs; UG863's DDR4 and LPDDR4 tables.
