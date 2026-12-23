# 01 — A board the tool has not seen

**Goal:** know what a new user gets on the first run, before anything is tuned for the board.

**To do**
- Add github.com/pinguz97/Zynq-SoM (Zynq-7020 module with DDR3, KiCad 9, CERN-OHL-S-2.0, commit ad96951a) as
  boards/zynq7020-som to scripts/fetch_boards.sh, after reading its license file; entry in boards/README.md (D-138 rule).
  Looked at and not taken: orangecrab and juliancoy/zynqPCB are KiCad 5 files without a stackup (the reader starts at
  KiCad 6).
- First run with today's code, nothing changed: `init`, `check --tier 1` and `--tier 2`. Record in
  docs/triage/zynq7020-som.md: run times, what `init` guessed and left open, findings per rule, crashes, every edit
  constraints.yaml needed.
- boards/zynq7020-som/constraints.yaml from `init` plus those edits, each limit with its source.

**Done when:** the first-run record and constraints are committed; T1 and T2 end without a crash; pushed.

**Out of scope:** verdicts and code changes other than a crash fix (02).
