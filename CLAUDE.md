# skewgate — Claude Code rules

skewgate is a tiered check pipeline for FPGA + DDR boards designed in KiCad 10.
It turns vendor guidelines into machine-readable constraints, runs checks in
three speed tiers on every board change and prints one short report. Goal:
make development and review of high-speed boards faster, then turn it into a
product. Detail: docs/PROJECT.md (never read top to bottom, see below).

## Scope guard (most important rule)
- skewgate checks boards. It never routes, places or edits copper, and no
  LLM draws traces. Fixes are done by a person or a router outside this repo.
- It is screening, not sign-off. Never write "DDR works" or "signal integrity
  OK" in code, reports or docs; write what was measured against which limit.
- License hygiene (the owner keeps the right to sell commercial licenses):
  - Do not import or link GPL code: no `pcbnew` Python module, no KiCad
    sources, no openEMS bindings. External tools run only as subprocesses
    (`kicad-cli`, `openEMS`). Board files are read by our own parser.
  - Do not copy code from other projects. New dependencies must be
    MIT/BSD/Apache-2.0/PSF; anything else: stop and ask.
  - Third-party board files enter the repo only with a license that allows
    redistribution, recorded in boards/README.md.
  - Every source file starts with the two header lines in "Tools".

## Core rules
- Constraints are data, not code: rules/*.yaml and a per-board
  constraints.yaml. Every limit cites its source (document, revision, section).
- Only skewgate/board/ knows file formats; checks, constraints and reports
  use the board model alone (D-015).
- Units inside: length mm, delay ps, impedance ohm, frequency Hz.
- Every finding carries: rule id, tier, severity, net or refdes, location
  (x, y, layer), measured value, limit, source of the limit.
- Deterministic output: same board and constraints give the same findings in
  the same order.
- Time budgets on the reference board: T1 under 10 s, T2 under 5 min, T3 hours.
- Tests that need `kicad-cli` carry the `kicad` marker and skip when it is
  missing. Tests that need openEMS carry `slow`.
- out/ is never committed. No secrets in the repo.

## Tools
- Python 3.12, uv, single package `skewgate/`, ruff, pytest, pyright (strict
  on skewgate/), pydantic v2, typer, pyyaml.
- KiCad 10 `kicad-cli` (optional at runtime), openEMS (T3 only).
- Header for every source file:
  `# SPDX-License-Identifier: AGPL-3.0-only`
  `# Copyright (C) 2026 Mustafa Keceli`

## Commands (set up in phase 0)
- bash scripts/setup.sh    (container is temporary: run at the START of every session)
- bash scripts/check.sh    (ruff + pyright + fast tests; prints summaries only)
- uv run skewgate check <board.kicad_pcb> --tier 1|2|3 [--constraints c.yaml]
- uv run pytest -q -m slow    (only in the step that needs it and at phase gates)
- python3 scripts/progress.py    (progress summary; raw data for reports)

## Session routine

### Reading order (only these)
1. docs/STATUS.md — next step and the latest handoff notes
2. docs/DECISIONS.md — permanent decisions
3. docs/steps/<phase>/<NN>-*.md — definition of the step
4. Code files named in the handoff note and the files you will touch
Do not read docs/PROJECT.md top to bottom; grep the section you need.
Do not scan the whole repo.

### One step
- Each session does ONE step. Do not touch what the step file lists under
  "Out of scope".
- If a step is too big for one session, split the step file into NNa/NNb,
  add both to STATUS, do only NNa.
- When unsure, take the most reasonable option, write it in the handoff note
  and continue. A choice with lasting effect also goes into DECISIONS.md.
- Stop and ask where a product, cost, external service or license decision is
  needed.

### Token discipline
- Read files in a targeted way (grep, line ranges); never read the same file
  twice.
- `pytest -q`, `ruff check --quiet`; write long logs to /tmp and look only at
  the last lines or the errors. scripts/check.sh already does this.
- Never read large files (.kicad_pcb, lock files, PDFs, simulation output).
  Use a short command that prints counts or a summary.
- Final message to the user: at most 10 lines — what was done, test status,
  commit hash, next step. Do not repeat code or file contents.

### main is always green
- Push to main only when tests, ruff and pyright are clean. No pull requests.
- When a step is finished: check → commit → `git push origin main`.

### Unfinished step
Before stopping because context is nearly full or a problem cannot be solved:
- Tests green: commit + push main; mark the step "partial" in STATUS.
- Tests red: commit + push to branch `wip/<step-name>`; on main update only
  STATUS ("partial, code on wip/<step-name>").
- In both cases write a "Left" list in the handoff note.

### Handoff note (after every step, in STATUS.md, at most 8 lines)
```
### <step-name> — done|partial (<commit-hash>)
- What exists: <file/module> (<key function/class>), ...
- Next step will use: <interface/signature>
- Run: <one command>
- Decision: <if any; if permanent also in DECISIONS.md>
- Open/problem: <if any>
- Left: <only for a partial step>
```

### STATUS.md upkeep (keep it small)
- STATUS.md holds only the current phase table, the LAST 3 handoff notes and
  "Tried and rejected" (at most 5 lines: approach that failed + why).
- Older handoff notes move to docs/history/<phase>.md; so does the phase
  table when the phase ends.
- The last step of each phase (the gate) also writes the step files of the
  next phase from docs/PROJECT.md section 6 and builds its table in STATUS.

### DECISIONS.md
- One line per decision: `D-NNN | date | step | decision | reason (short)`.
- A changed decision is not deleted; append "→ replaced by D-MMM".
- Past 60 lines, move replaced decisions to docs/history/decisions-archive.md.

### Reporting
- At the end of every phase (required), after every 4 finished steps, or when
  the user asks for a "rapor".
- docs/reports/YYYY-MM-DD-<phase>-<interim|phase-end>.md, at most 40 lines,
  in the docs/reports/TEMPLATE.md format. Raw data: `python3 scripts/progress.py`.
- A report is not a separate session; it goes into the same push as the step
  that triggered it.

### Language
- Everything in the repository is English: code, comments, commit messages,
  docs, STATUS, decisions, reports.
- Reply to the user in Turkish.

## Current phase
None active; phase 76 is done and the owner chooses the next one (docs/STATUS.md).
