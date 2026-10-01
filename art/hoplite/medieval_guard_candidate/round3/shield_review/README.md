# Equipped shield review of the exact R3 fit

Author, 2026-10-01: "That's better but we have to make sure it doesn't clip with
the shield, let me see with the shield on". This is conditional acceptance of
the fitting direction, not completed clearance approval. The source remains
`../hoplite_guard_refit_r3.blend`, SHA-256
`213c62fcc11755897e1d5debafb8f0831d3d18a2a19b8c5af9f37ff04cf7f118`.
No model, animation, mount, wrist or finger changes in this preview.

`check.py` opens the saved candidate and checks every actual shield part against
the entire guard armor and cloth core. All 16 run and walk poses and their cyclic
halfway poses, plus relaxed rest 20, give 65 discrete samples. The rest's keyed
shield transform is applied. Source scene preservation is checked after restoring
the pose and prop transform. Shader/tint review uses the existing atlas recipe.

**Shield clearance fails.** Shield board maximum intersections: run 114 triangle
pairs, walk 172, rest 0. Running board contacts lower left pauldron source
components 110/111. The forearm leather band also intersects armor: maximum run
769, walk 806, rest 0. Rivets have no armor contacts in these samples. Arm/strap
contact alone is expected, but was not used to excuse armor/board intersections.
These are diagnostic pairs, not counts of visible flaws. All-animation and
continuous clearance remain unverified; adjustment is still required.

`render.ps1 -Proof` renders four equipped views at run phase 0; default renders
all 16 run phases from front and rear quarters. Two-thread headless Blender 4.4,
BelowNormal priority. `package.py` verifies candidate hashes and that the shield
was visible, applies the approved team tint, and reads back the encoded GIF into
an all-phase sheet. Loop duration is verified at 900 ms; each file is below 5 MB.
`../../../review/medieval_guard_round3_shield_2026-10-01/` contains the preview.
No full sprite atlas, game launch or installation.
