# Hoplite slender/conical helmet — round 1

Round 1 (`ed62506`) is superseded by the author's request for a convex curved
crown and tighter fit. See `round2/README.md`; this shape was not approved.

Author request, 2026-09-30: "That looks good, we'll have them randomly have a beard,
can we make the helmets shape a bit more slender and conical?" Black beard and
random bearded/clean-shaven variation are approved (`c88dde5`). This crown
appearance awaits the author's verdict; runtime variety is still unimplemented.

Source: approved `../beard_candidate/hoplite_black_beard_r1.blend`. Its exact
hash, candidate hash and builder/profile hashes are in `manifest.json`.
`profile.py` modifies 321 iron crown vertices, retaining all 485 remaining
helmet vertices, brow band and mail. The tip rises 15 mm; the upper crown
blends 75% toward a straight cone, eased in above the lower ring to retain
skull room. This is an isolated candidate, never a cumulative source edit.

Other objects, pose channels, bone parenting, topology, UVs and material
bindings remain unchanged. The steel shader, trousers, sleeves and beard are
the approved recipes. `audit.py` reopens the saved candidate and checks 32
run phase/halfway poses. Beard/helmet overlaps are zero. Actual crown triangles
are checked against the complete and normally masked source head: the six
inherited lower-boundary pairs remain, with zero new pairs. The sampled full
skull ellipse margin is 9.39 mm; it is not a surface-distance guarantee.

An earlier internal uniform taper passed ellipse bounds but added visible
skin crossings. It was withheld and replaced with an eased lower profile;
actual triangle testing and matched side views now supplement those bounds.
The audit covers this run and the saved pose, not every remaining animation.

Review: `../review/helmet_shape_round1_2026-09-30/`, same pose, lights and team
tint before/after, plus eight native facings. Head views hide the shield only.
Headless Blender uses two threads and below-normal priority. No full atlas,
runtime selection, game installation or desktop operation occurs here.
