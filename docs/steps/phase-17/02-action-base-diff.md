# 02 — Action: diff against the pull request base

**Goal:** On a pull request the Action shows what the board change did, without the reviewer running anything.

**To do**
- action.yml input `compare-base` (default false): when set on a pull_request event, check out the base commit into a temporary git worktree, run the same tier there, then pass that findings.json as `--previous` and append `skewgate diff` output to the job summary.
- skewgate/ci.py `--previous` already renders report.html; add the diff lines to the summary text.
- Tests: ci.main with a previous findings.json writes the diff counts into the step summary; action.yml keeps inputs going through env.
- Own CI: compare against the previous commit of the HDI fixture (no-change diff = 0 new, 0 gone).

**Done when:** tests pass; own CI green; docs/workflows.md updated; pushed.

**Out of scope:** posting PR comments (no write token needed by the Action).
