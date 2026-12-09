# Danish greataxe melee fall with looser arms

Proposed for 3D review on December 9, 2026. The author reported, “His arms are
too stiff,” on the R1 blood preview. The source R1 scene and the approved R4
fall remain available. The next review covers the arm revision on the melee
variant.

- [Game angle](C:/CodexArtReviews/byzantine-varangian-danish-melee-soft-arms-r2/melee_fall_game.mp4)
- [Side angle](C:/CodexArtReviews/byzantine-varangian-danish-melee-soft-arms-r2/melee_fall_side.mp4)

Both hands follow the source through the two-handed grip and the axe release.
After release the elbows bend on different beats and the wrists follow with a
short delay. The arm poses blend back to the original ground contacts. The
fall, drops and blood pool use the source timing. This is a fitting pass on the
baked ragdoll, with the original native limits and finger shapes.

The baseline right elbow approached 5 degrees of flex after release. The
comparison uses the exact R1 saved motion. The first wider revision drove the
arms through the floor during the roll. The second narrowed the change to
airborne or clear poses and exposed two early clusters of additional axe contact.
The final timing eases out before those contacts. Both trials and the inventory
check that initially assumed too many protected bones are preserved under
`_work/varangian/danish_melee_soft_arms_r2` with their logs.

The saved comparison covers 325 half-frame poses and sampled actual selected
arm surfaces through the full fall. Body motion outside the arms, both hands
through release, finger bases, axe, shield, cloth keys, and blood transforms are
compared to the source. This verifies sampled surfaces and retains the baked
cloak. Existing contacts and final garment fitting remain documented. Review
videos use every other source image at the original timing and cover the full
fall and final hold.
