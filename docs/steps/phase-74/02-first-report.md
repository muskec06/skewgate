# 02 — The first report, finding by finding

**Goal:** the report on Marble v1.4.4 is one that a reviewer could use, and each finding in it has a verdict.

**To do**
- A memory whose nets lie on two sheets (`/FPGA/DDR3_DQ0`, `/SDRAM/DDR3_DQS0_P`) is one bus for init: strobes, clock and commands too.
- The stackup from the project's own table (design/marble-stack.txt) in a copy of the board; say what changes against KiCad's default one.
- Each finding of T1 and T2 that is not from KiCad's DRC: right, wrong (our fault) or not decidable, checked by a separate calculation.
- KiCad's DRC findings: what of them is of use in the report, by kind.

**Done when:** docs/triage/pilot-marble.md has the counts by verdict; faults of ours are fixed with a test, or written into step 04; pushed.

**Out of scope:** the older layouts (step 03).
