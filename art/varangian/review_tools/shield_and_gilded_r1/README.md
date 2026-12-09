# Varangian shield and armor finish review

December 9, 2026. Static review using the approved Danish greataxe melee
scene. The author's shield list from September 28 retained the petal wheel
and equal-armed cross and dropped the concentric rings. The current melee
scene carries a baked red petal wheel. The existing Varangian art recipes
have masks, with production integration and the appearance selector pending.

- [Shield designs in red and blue](C:/CodexArtReviews/byzantine-varangian-shield-and-gilded-r1/shield_designs.jpg)
- [Steel and fire-gilded finish](C:/CodexArtReviews/byzantine-varangian-shield-and-gilded-r1/armor_finishes.jpg)

The petal and equal-armed cross reuse the approved motif selection.
Chi-Rho and the four-disc cross reuse shared Byzantine icons as additional
proposals for the round shield. Their shapes are preserved. The deeper
red example uses sRGB (141, 27, 36). Each design retains the original wood
grain, fixed gold pigment, iron boss and rim. The texture recipe also
produces a neutral field and an explicit UV team mask. This preview checks
the rendered red and blue examples and the UV mask values.

The alternate armor uses the Cataphract R114 gilding graph on the Varangian
plates and helmet steel. The helmet trim and clasp go silver. The existing
torso trim UV mask applies silver to the belt plates and strap buttons.
The regular steel appearance remains the common choice. The requested
uncommon gilded finish is a production appearance option independent of
the shield design. The Cataphract's one-in-seven finish pool is a precedent.
The Varangian frequency and per-recruit persistence are pending runtime work.

The render only creates temporary shader copies. It checks the original
scene hash before and after and records the material roles and output
hashes. The first attempt needed the actual saved slot names, and the
first visible gilded version turned the existing belt trim gold. Both
attempts are preserved under `_work/varangian/shield_and_gilded_r1`.
Static material appearance, the additional pattern choices, the final
team-mask atlas and in-game selection are pending review.
