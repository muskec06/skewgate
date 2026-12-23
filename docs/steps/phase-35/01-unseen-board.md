# 01 — A board the tool has not seen

**Goal:** know what a new user gets on the first run, before anything is tuned for the board.

**To do**
- Add orangecrab (Lattice ECP5 + one DDR3L x16, CERN-OHL-1.2, docs/triage/third-board-shortlist.md) to
  scripts/fetch_boards.sh at a pinned commit, after reading its license file; entry in boards/README.md (D-138 rule).
  If the board file or license does not fit, take the next candidate and say why.
- First run with today's code, nothing changed: `init`, `check --tier 1` and `--tier 2`. Record in
  docs/triage/orangecrab.md: run times, what `init` guessed and left open, findings per rule, crashes, every edit
  constraints.yaml needed.
- boards/orangecrab/constraints.yaml from `init` plus those edits, each limit with its source.

**Done when:** the first-run record and constraints are committed; T1 and T2 end without a crash; pushed.

**Out of scope:** verdicts and code changes other than a crash fix (02).
