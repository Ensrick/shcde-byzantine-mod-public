# R29 — shield rest top leaned inward

Author requests the shield's top to lean inward another approximately 15 degrees.
Frozen input is R28, with the accepted lower turban and AI woven team sash.
Only the Seljuk shield's rigid object transform changes; mesh/size/UVs/PBR
materials, hand/finger/arm pose, central grip handle and every other detail stay.

Use original grip channel center as pivot. Axis is global-up cross shield
outward normal, a horizontal axis tangent to the face. Negative 15 degrees
rotates the top toward the rider; do not confuse this with the previous R28
-15-degree rotation around the vertical grip channel. The first pure tilt
crossed the left bracer and sleeve. The builder auditions 0,2,4,8,12,16,20 mm
outward seating, selecting 20 mm as the first zero-contact fit. Recorded in
manifest; do not weaken the check or bend/reshape the original arm to hide it.
The original grip handle is preserved. Appearance of the small mounting
clearance and static rest posture needs author review; no full action fit claim.

Run headless sequentially via `art/varangian/gear/run_blender.ps1`:
`build.py`, `verify.py`, `render.py`; bundled Python runs `compose.py` and
`backup.py`. Scene/reviews/backups are on D:, exact hashes and paths in manifest.
Reopened checks preserve all 115 original mesh/UV/skin/normal fingerprints,
all original rig poses/rests, material graphs, bindings, visibility and parent
attachments. Only shield world/local transform can differ, and must match
the recorded pivot/rotation/clearance equation. Top vertex must move inward,
not outward. Static shield/body/horse/head/hand crossings must be zero.
Actual matched front/side before/after and final quarter renders use production
Cycles lighting. No game launch, new animation or sprite export/deployment.
