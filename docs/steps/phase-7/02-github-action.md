# 02 — GitHub Action

**Goal:** Board repositories run skewgate on every push and see the result in the pull request.

**To do**
- `action.yml` (composite action): install uv, run `skewgate check` on given board and constraints, upload out/ as an artifact, write the summary to the job summary, fail on exit code 1/2 per input.
- Example workflow in docs/workflows.md; test the action's script part locally (no network in tests).

**Done when:** action files and docs committed; script part tested; check clean; pushed.

**Out of scope:** publishing to the Marketplace (owner decision); other CI systems.
