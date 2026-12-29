# 01 — A pass that means something

**Goal:** a CI job can be made to fail when skewgate found no error because it could not look.

**To do**
- `--fail-on-missing` and `--require <check>` for `skewgate check` and the Action; exit code 3 in place of 0, nothing changes without them.
- A group of the constraints that meets no net counts for `--require t1.skew`.
- docs/workflows.md.

**Done when:** tests pass; pushed.

**Out of scope:** what `MISSING:` lines say; the version (02).
