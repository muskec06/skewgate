# 02 — Tuning profiles in the project file

**Goal:** `constraints kicad-pro --apply` writes the tuning profiles, so emitted rules in ps act (D-162).
Until now they are in the patch only, because the project key was not verified (D-028).

**To do**
- Key as KiCad 10 writes it (seen in XC7Z035.kicad_pro): tuning_profiles.tuning_profiles_impedance_geometric[] with
  profile_name, type, target_impedance, enable_time_domain_tuning, via_prop_delay and layer_entries[] (signal_layer,
  reference layers, width and gap in nm, delay in as/mm), and net_settings.classes[].tuning_profile.
- Profiles upserted by name; profiles of the user stay; dry run by default, .bak kept (D-028).
- Test with kicad-cli 10: a rule in ps on a net of the class fires only after the patch, and the delay KiCad prints
  agrees with skewgate's own for that net.

- Real example: zynq7035-som has profiles and 263 length/skew rules in ps (its .kicad_dru is fetched since 33/01).

**Done when:** the test passes; docs/workflows.md updated; pushed.

**Out of scope:** profiles for nets without a net class in constraints.yaml.
