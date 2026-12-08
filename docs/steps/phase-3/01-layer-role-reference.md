# 01 — Layer role and reference plane

**Goal:** Tracks only on layers allowed for them, and every high-speed track over unbroken reference copper.

**To do**
- Constraints: `layers: {name: role}` with roles signal | plane | mixed; plane layers name their net(s); `reference` per group (which plane layer/net a group must see).
- Check `t2.layer_role`: track segments on a plane layer (except short escapes up to `max_escape_mm`), one finding per net and layer with total length.
- Check `t2.reference_plane`: for each segment of a group net, find the adjacent reference layer from the stackup and test sample points along the segment against same-net zone outlines on it; a gap crossing gives a finding at the crossing point with the uncovered length.
- Zones are outlines (D-022); state in the summary that fills and antipads are not modelled.
- Fixture `plane_split` gives one finding on CLK near (15, 0); CTRL none.

**Done when:** tests green; check clean; pushed.

**Out of scope:** return-path via stitching, antipad voids from zone fills.
