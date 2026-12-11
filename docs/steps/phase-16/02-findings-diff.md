# 02 — `skewgate diff old.json new.json`

**Goal:** A reviewer sees what a board change did: findings that are new, gone, or changed in measured value.

**To do**
- skewgate/report/diff.py: key (rule id, subject, layer); new / gone / changed (measured value moved more than 1 % or the severity changed) / same; deterministic order.
- `skewgate diff old.json new.json [--out diff.md]`: text summary (counts and lines), exit 0; markdown file optional for PR comments.
- Tests on two runs of a BoardBuilder board (one fault fixed, one added, one changed).

**Done when:** tests pass; docs/workflows.md has a review paragraph; pushed.

**Out of scope:** posting comments to GitHub.
