# Mameluke R25 — narrower, taller, team-colored helmet wrap

Source is protected R24. Author requests a tighter wrap with more vertical
extent and team color matching the darker sash. Actual full wrap selection is
52,992 vertices/52,992 faces; R24's saved multi-angle review is the identity proof.

`build.py` preserves the lower band seat at head-local Z=0.140 m, raises its
height from 72 to 90 mm (25%), and reduces cloth radial fullness from 36 to
22 mm. Each vertex's original folded radial fraction is refitted to the crown
at its new height. Both old/new seating rays succeed for every vertex.
The wrap binds to the exact existing deeper sash material, including its team
RGB, 0.68 albedo multiplier, matte roughness and both cloth bump layers. No
sprite painting. All wrap faces are team color; no fixed ivory remains.

Reopened checks preserve 113 other mesh/UV/weight/normal fingerprints, all
127 transforms, rig poses/rests, 87 original shader graphs and wrap topology,
UVs and skin. Wrap/head and wrap/eyes have zero crossings. The R25 saved scene
is an intermediate checkpoint: the author additionally requested a 10% smaller
helmet and removal of the apparent belt through the sash before review.
Use R26's combined review and verified backup, which includes this source scene
and recipes. R25 was not rendered or deployed separately.

Run `build.py` then `verify.py` sequentially using the repository headless wrapper.
This is static fitting evidence; full action clearance remains unverified.
