# 02b — FPGA package delays

**Goal:** Add per-pin FPGA package delay to pad-to-pad delay, so DDR skew on the reference board can be decided.

**To do**
- Reader in skewgate/board/ for the Xilinx package text file (pin, pin name, bank, min/max trace delay in ps), own parser.
- Constraints: `fpga.package_file` (path, user supplied, not committed; licence of the file is the owner's decision: ask before downloading or committing any vendor file).
- t1.skew / t1.pair_skew add the package delay of the FPGA pin (mid of min/max, stated in the message) when the file is given; the note says when it is not.
- Re-run docs/triage/artix-dc-scm.md: the 33 "undecided" skew findings become true or false alarm.
- Test with a small hand-written package file in tests/data (our own data, not a vendor copy).

**Done when:** tests green; triage table updated; pushed.

**Out of scope:** DRAM package delays (not published per pin for this part), seeded faults.
