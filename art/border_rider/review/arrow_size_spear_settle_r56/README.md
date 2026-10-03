# Border Rider arrow size and dropped-spear correction — R56

Author: "the arrows need to be about 10% bigger"; then "the spear never settles
on these animations" and "it's up in the air on both ... it needs to come to
rest on the ground". Scope: enlarge both embedded arrows uniformly 1.1x about
their unchanged skin-entry origins; fix the dropped spear in both ordinary and
arrow-death scenes. Do not regenerate the accepted horse/rider fall.

The R55 scene is immutable. Arrow geometry is scaled in local space, including
shaft, head and feathers; placement and transform curves remain unchanged.
Total length is now 0.682 m, exposed length 0.5885 m, shaft diameter 13.2 mm.
Blood, horse/rider actions, equipment, original fists and materials are preserved.

The old spear proxy met the floor with one end, then continued rotating upward
and froze there. R56 preserves the exact held grip/release and fall through frame
35. From there, it continues measured downward velocity plus gravity to contact
with its evaluated mesh at frame 38.25. It rolls the remaining small inclination
flat over seven frames with a small damped rebound and lateral settling travel.
Axial roll lets the wide spearhead rest on its flat rather than balance on edge.
From frame 60 onward, the entire mesh lies within 7.5 cm of the ground, with its
lowest surface 3 mm above ground. The final pose is held to frame 113. This is a
scoped keyed prop correction, not a rerun physics simulation or contact certificate.

Reproduce with Blender 4.4 and `art/varangian/gear/run_blender.ps1`:
`art/border_rider/candidates/shared_mount/arrow_size_spear_settle_r56.py`.
Run `build` against the saved R55 source, then `check`, `proof` and `render` with
the new saved candidate. Reopen between stages. Run `compose_death_settle_r56.py`
with Python/Pillow. Ordinary counterpart: `../death_spear_settle_r56/README.md`.

Checks retain inherited 449 quarter-frame source preservation, fist, original
held-grip, corpse, host floor and arrow attachment/ground samples. Additional
checks compare the new arrow vertices with exactly 1.1x the source; fingerprint
all protected actions (the spear transform is the sole motion exception); and
sample 213 poses from frames 60–113 for supported spear contact, horizontal shaft,
whole-mesh height and static final transform. Full-body self-contact and continuous
collisions remain outside this coverage.

Author accepted the shown R56 three-angle ordinary and arrow-death clips on
2026-10-02: "That will do." Nothing exported or installed. Acceptance covers
the displayed motion, not an unreviewed eight-facing production export.

Fresh saved-scene checks pass: all 19 protected source actions remain unchanged,
both arrows match 1.1x source geometry, and inherited 449-pose checks pass. Across
213 final-hold samples the spear's maximum world height is 0.03415 m (ground is
at -0.004 m); its lowest surface is 3 mm above ground. Maximum shaft vertical
component is 0.000000034. Its final world transform is stationary. The ordinary
counterpart produces the same grounded spear pose while preserving its 16 other
source actions. Checks now bind the completed settling audit to the candidate
hash; a partial inherited floor pass cannot authorize the render by itself.

Process lesson: checking only the lowest point proves neither that a shaft is
level nor that it has stopped moving. This correction checks the whole mesh's
height, shaft inclination and static world transform throughout the final hold.
The first leveled test retained an edge-balanced spearhead; measuring the actual
mesh's transverse thickness identified that and the corrected roll lays it flat.

Review media: all 111 full-motion frames pass full-figure alpha bounds. Each GIF
decodes to 37 frames, 2,800 ms including the one-second hold; the three-view file
is 1.50 MB. Game, side and opposite final/landing proofs and the six-phase sheet
were inspected. The spear remains flat as both blood pools grow. This local
inspection is separate from the author's acceptance of the shown motion.
