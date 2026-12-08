# 01 — Choose the reference board

**Goal:** One open Artix-7 + DDR3 board in KiCad, with a license that allows redistribution.

**To do**
- Search for open-hardware Artix-7 + DDR3 boards with KiCad sources (6–8 layers preferred, D-009); list candidates with layer count, KiCad version, license, last commit.
- License check: only licenses that allow redistribution of the board files (e.g. CERN-OHL-P/W/S, CC-BY, MIT, BSD). This is a license decision: present the shortlist to the owner and stop until the owner picks one (CLAUDE.md "Stop and ask").
- After approval: add the board under boards/<name>/ (or as a pinned download script if large), record source URL, commit and license in boards/README.md.
- `skewgate info` and `skewgate lengths` run on it; record counts and load time.

**Done when:** owner has approved the board; files and license record committed; info/lengths run; pushed.

**Out of scope:** running checks and triage (next step).
