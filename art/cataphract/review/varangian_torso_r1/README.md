# Cataphract torso and native cloak review

Separate candidate for the author's Varangian rider-torso and Blender Cloth
requests. Author review is pending. No atlas or game installation was changed.
The previous Cataphract and all earlier preservation checkpoints remain intact.

- [Torso: front, side, rear and three-quarter](cataphract_varangian_torso_r1.jpg)
- [Complete mounted unit: eight angles](cataphract_torso_cloak_all_angles_r1.jpg)
- [Native-cloth resting loop: two rear angles](cataphract_native_cloak_idle_r1.gif)
- [Matched before/after](cataphract_torso_cloak_comparison_r1.jpg)
- [Red and blue team tint](cataphract_torso_team_red_blue_r1.jpg)
- [Native-size inspection](cataphract_native_scale_red_blue_r1.png)

The rider now uses the textured Varangian torso with its original gold fittings
and team-colored padding. Original helmet, horse, weapons, shield, joints,
finger shapes, pants and boots are unchanged. The original forearms remain
visible below the donor's short padded sleeves; separate Varangian vambraces
were not imported. Existing R3 horse armor is retained here, not approved.

The cloak is evaluated by native Blender 4.4 Cloth: fifteen sewn shoulder pins,
gravity, self collision, and enabled animated rider/horse/armor/equipment collision
surfaces. Wind, turbulence and all scene force fields are disabled. Initial
garment fitting is separate from the raw physics result; no output pushout or
loop correction is applied. The raised-sheet trial failed visually despite
clearance tests, and was replaced by a fitted initial garment.

Coverage: twelve complete source mace resting-idle poses, a 1.8-second cycle.
All checked native cloak contact counts are zero against the new torso, helmet,
horse skin, dense horse armor, saddle, original rider hands/legs and shield.
Nonadjacent cloak triangle self-crossings are zero in those samples. Original
protected vertex hashes and all twelve rider pose bases match. These sampled
tests do not certify continuous collision or other actions.

After eight settling cycles, the uncorrected native end-to-start gap is **15.2 mm**
(about **0.87 pixels** at 57.37 px/m). Maximum simulation-frame change is 6.75 mm.
This remaining loop mismatch is recorded for visual review, not hidden. Source
shield/rein-arm target shortfall of 28.7 mm remains outside this correction.
Lance, riding, combat and death cloak bakes are untested.

The private LIVE scene has enabled editable Cloth, its rest pattern and animated
collision meshes. Visible actors there are phase-one fitting references; the
renderer poses them for each review sample. The private PROOF scene freezes
exact native positions and disables simulation to avoid a second solve. Fresh
reopen checks distinguish the two. Neither is an installed game unit.

Recipe, source hashes, attribution and reproduction commands:
[candidate guide](../../candidates/varangian_torso_r1/README.md).
Detailed checks: `native_cloth.json`, `attachment_checks.json`, `preservation.json`,
`live_cloth_checks.json`, `saved_proof_checks.json`, `manifest.json` and
`review_receipt.json`. Private blends/cache are under `_work`; source PNGs under
`frames`. These intermediates are ignored by Git and can be rebuilt locally.
