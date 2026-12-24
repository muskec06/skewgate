# 02 — An LPDDR4 board here

**Goal:** LPDDR4 is checked on a real board in every run, not only on built ones.

**To do**
- antmicro/polarfire-som (Apache-2.0, 1c787f6: MPFS250T, one x32 LPDDR4) into scripts/fetch_boards.sh and boards/README.md under the
  owner's standing rule (D-138). The file has 45 MB: measure load and check times, and fetch only what is needed.
- constraints.yaml from init, corrected by hand with reasons; the board joins the gates' board list where that costs little time.

**Done when:** `skewgate check` tier 2 on it is deterministic and in budget; CI green without the fetched board; pushed.

**Out of scope:** judging findings (03).
