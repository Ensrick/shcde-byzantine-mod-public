# Fold002: five saved phases observed

The exact candidate is
`C:/CodexArtBackups/lord-varangian/cape_arms_r38/pattern_fold002_v1/Lord_R38_Tailored_Cape_Walk.blend`,
SHA256 `e19f0566d7da387d71f833be6d0397e2ab82d3190130e52480dd9702efaf5b53`.
The native worker records 481 actual samples, with samples 360–480 selected
for saved scene frames 240–360. The change from mass4 is bending damping
0.02 to 0.002. The certified arm-v2 actor, V5 flat pattern, mass multiplier
and headwind are unchanged. This observer performs no Cloth solve or save.

`FREEZE.json` binds the completed candidate, raw samples, build/setup,
source actor phases, certified source model, pattern and imported helpers
before dispatch. It is a separate copy of the frozen mass4 probe; previous
receipts and recipes are unchanged. All 22 frozen input/helper hashes were
checked again after completion. `FINAL_RECEIPT.json` records that check.

The headless observer exited 0 after 31.515 seconds of work. At frames 240,
270, 300, 330 and 360, it actually tested the full 2 mm Solidify shell,
including both sheets and rim: 2,826 vertices and 5,648 triangles. Each phase
tested all 34 required native collider surfaces and five additional nonempty
visible surfaces. There were zero measured body crossing pairs and zero
sampled self-triangle crossing pairs at these five phases. The local
frame-330 sheet/rim crease recorded for mass4 was not measured here at that
phase; that does not establish all-phase or continuous clearance.

Every phase also matched the 41-ID source actor/rig hash. The original empty
donor IDs `Male_Peasant_Feet` and `Varangian_Armour_Torso` remain explicitly
**NOT CHECKED** physical surfaces. Their inclusion in preservation hashes
does not give them a clearance pass.

Actual shell bounds across only these five phases, in metres:

| Bound | X | Y | Z |
| --- | ---: | ---: | ---: |
| Minimum | -0.377639681 | -0.206599981 | 0.205549225 |
| Maximum | 0.398781031 | 0.508000314 | 1.467985153 |

Every sampled saved scene has `Scene.use_gravity = true` and render frame
mapping 100/100. These observations describe the reopened saved scene;
temporary native-solve controls require their separate producer records.

The exact result is
`D:/CodexArtWork/Lord_Cape_Arms_R38/fold002_audit/saved_v1/RESULTS.json`,
SHA256 `01579f5c54d0e124ee07c8069815614459c1ceba11aa26fc3df2d899fd62c013`.
An exact copy is preserved here. Per-frame receipts at that external path
contain each target's actual evaluated counts, crossing observations and
world bounds. The result hashes all five final per-frame receipts.

This is five-phase observation, not a final cloak-quality verdict. Full 121
integer-phase contacts, 120 replay half phases, complete raw replay and
pin/topology checks, loop position/velocity checks, continuous contacts,
coplanar/inside-volume contacts, excluded shared-vertex self contacts, other
actions and visual acceptance remain separate. These five bounds are not
the full motion bounds. Root decides whether to run the full checks after
inspecting the candidate's actual pixels.
