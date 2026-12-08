# Licensing and offer options — for the owner's decision (phase-7/05)

Today: AGPL-3.0-only, copyright held by one person, commercial licenses sold separately
(README). All runtime dependencies are permissive (docs/licenses.md); kicad-cli and openEMS
(GPL) run only as subprocesses, so the dual license stays possible.

| Option | What users get | What it needs in the repo | Trade-offs |
| --- | --- | --- | --- |
| A. Keep AGPL + commercial (dual license) | free for open use; companies that keep their tooling closed buy a license | a CLA (or copyright assignment) before any outside contribution; LICENSE-COMMERCIAL.md with contact and terms; pricing page outside the repo | simplest; AGPL scares some companies, which is the sales lever; contributions slower because of the CLA |
| B. Open core | core checks AGPL (or Apache-2.0); T3, rule packs for vendors, HTML/CI extras commercial | split the repo or a private package; clear boundary in docs; CLA for the open part | clearer paid features; two code bases to keep; packs are data, easy to copy once seen |
| C. Permissive (Apache-2.0) + paid service | anyone embeds it; money from a hosted check service or support | relicense (owner holds all copyright, so possible now); service is a separate product | widest adoption; no license revenue; service costs (hosting, uptime) |
| D. Proprietary (source-available, paid) | binary or source under a commercial EULA | new license text; remove AGPL notices; private distribution | full control; no community; conflicts with the open board ecosystem the checks are tested on |

Inputs that change the choice: who the first buyers are (board houses, FPGA design service
firms, single engineers); whether rule packs (vendor guidelines as data) are the product;
whether outside contributions are wanted soon (then a CLA is needed for A and B).

Recommendation for discussion: A now (no code change, keeps every later option open because
the owner holds all copyright), add a CLA before the first outside pull request, revisit B
when a paid feature set is clear.

Smaller decisions waiting: publish to PyPI (account, name `skewgate`); publish the GitHub
Action to the Marketplace; confirm the ISC-licensed shellingham dependency.
