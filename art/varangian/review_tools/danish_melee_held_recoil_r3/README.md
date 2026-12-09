# Danish greataxe melee fall with held-axe recoil

Proposed for author review on December 9, 2026. This pass responds to the
opening arm stiffness reported on R2.

- [Game angle](C:/CodexArtReviews/byzantine-varangian-danish-melee-held-recoil-r3/melee_fall_game.mp4)
- [Side angle](C:/CodexArtReviews/byzantine-varangian-danish-melee-held-recoil-r3/melee_fall_side.mp4)
- [Opening close-up](C:/CodexArtReviews/byzantine-varangian-danish-melee-held-recoil-r3/held_axe_opening.png)

The elbows yield in the hit reaction while both hands keep their two-handed
grip. The axe rises briefly, dips at about 0.2 seconds and gives a smaller
second sag. The change rejoins the R2 motion at frame 24 (0.8 seconds) before
the original release at frame 30. The shared dip peaks at 9 cm at the grip
midpoint. Finger poses and the original native joint guards are retained.

The saved readback compares 325 half-frame poses to the exact R2 scene.
The body, finger bases, shield, cloak keys and blood match the source, and
the arms and axe match from the join through the full landing. Both
axe-relative hand positions match within 0.003 mm on the sampled poses.
Across 25 opening mesh samples, maximum axe and shield overlap counts
match R2. The weighted surfaces report additional right sleeve and chest
intersections while the elbow compresses, plus brief left sleeve and cloak
contact at frames 2–3. The counts measure triangle pairs. They do not
establish penetration depth or visual acceptance. The cloth is the source bake.

The first recoil fit lost much of its motion against the joint guards.
Its source, saved scene, contact check and log are archived under
`_work/varangian/danish_melee_held_recoil_r3/failed_guard_damped_motion`.
Probing the motion direction allowed the final profile to fit at full
strength within the same guards.

The [receipt](REVIEW_RECEIPT.json) pins the editable candidate, sampled
checks, visual evidence and temporary media hashes. The videos use every
other source frame at the original timing and cover the entire fall and hold.
