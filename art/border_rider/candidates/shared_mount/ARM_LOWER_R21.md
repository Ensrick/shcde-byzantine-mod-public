# R21: lower the bow arm, increase the inward tilt

**Rejected by the author:** forearm looks stretched/detached, elbow should open
instead, and bow/wrist needs more tilt. See [R22](ELBOW_OPEN_R22.md). Preserved
bone matrices and contact checks did not establish the requested visible result.

Author correction: "tilt it a bit more and bring his arm down a bit".
Baseline: R20's 8-degree wrist tilt with the accepted R19 source fist. This is
one pose correction; no new action, outfit change, finger pose or bow reshaping.

Rotate the entire left arm chain down 6 degrees around its fixed shoulder
pivot, toward the character's vertical down direction. Preserve the existing
elbow flexion and forearm local pose. Correct the wrist after lowering so the
final bow leans 14 degrees inward, versus R20's 8 degrees. The bow, string and original
mount follow the hand rigidly; update reins from the same hand/bit anchors.
No hand dragging, joint scaling or additional finger curls.

The script checks all 32 mounted idle samples: the source fist-core vertices
against the independently read uniform-scale reference, unchanged lower-arm
and digit local matrices, and unchanged bones outside the left upper-arm
subtree. It compares sampled bow/string equipment contacts and actual outfit
arm/body contacts before and after. The receipt records inherited contacts
as well as any new ones; it does not certify a perfect original mount.
Protected bow, horse, outfit, skin, saddle and quiver meshes remain unchanged.

Run `arm_lower_r21.py` headlessly with the uniform-scale source scene via
`art/varangian/gear/run_blender.ps1`. Then run `compose_arm_lower_r21.py`
with workspace Python/Pillow. Outputs are in
`art/border_rider/review/arm_lower_r21/`: matched front, left and three-quarter
real Cycles renders with a fixed camera target, sprite lighting and actual
materials. Exact distances, contacts and source hashes are in
`arm_lower_r21_receipt.json`.

Author review pending. Shooting, attacks and riding gaits remain untested.
Original bow-mount refitting remains pending. No sprites, private assembly
save, installation, desktop control or game launch.

An initial additive six-degree wrist correction was superseded: lowering the
arm partially cancelled that lean, leaving the bow only about nine degrees
from vertical. The final correction solves the requested bow inclination
after lowering, rotating the whole hand to it while retaining the fist.

Final measurements: hand lowered about 29.2 mm, elbow about 6.6 mm at the first
idle sample; bow inclination 14 degrees. Across 32 samples the restored fist's
maximum source-coordinate error is about 1.31 micrometres. Forearm/body contacts
remain zero; tested bow/string contacts outside the grip with outfit, mount,
tack, quiver and spear remain zero. Existing shoulder/garment seam contacts
remain (145 to 151 pairs at the first sample), and the old in-grip fitting is
still unapproved; the small pose edit does not certify those inherited regions.
