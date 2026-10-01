# Border Rider R32 - thicker reins clear of neck

2026-10-01. Author: "Thicken the reigns on the horse too and make sure they don't
clip with the neck." Reviewed rest-idle appearance accepted; no export/install.

Baseline R31 (`ccec177`) supplies the connected rear straps. R30 supplies the
bridle/reins; R29 the torso/blanket materials; R28 the accepted rest motion.
All remain immutable. Change only the independently rebuilt rein geometry:
32 mm width (was 16), 6 mm thickness (was 4), flat faces aligned toward the sides
of the horse rather than horizontal and almost edge-on in the side camera.
Retain the brown leather material, existing bit anchors and free right-palm
socket. No arm/wrist/finger posing, saddle/harness edits or horse coat changes.

## Routing and checks

`reins_clear_r32.py` computes 81 samples per rein from the actual posed bit to
the original palm socket. Its guide uses the bit's actual world-side sign:
**this horse's Head-local X is reversed against the actor/world X**. The earlier
guide reused the local dictionary sign as a world direction, bringing a rein
toward the wrong side. The far rein crosses above the withers toward the hand;
a downward ray finds the top surface at its crossover, with a swept-radius
margin. Keep this distinction between local attachment keys and physical sides.

The solver smooths/reprojects the centerline against the evaluated horse, using
the strap's bounding cross-section radius plus 8 mm margin. It then checks and
corrects four corners at each section and midpoint spans, preserving bit/palm
endpoints. The actual ribbon has its width, thickness and oriented faces in the
collision checks; a clear centerline alone is insufficient. This is deterministic
surface-constrained geometry, not simulated leather dynamics.

The first thicker candidate failed at phase 15 with four rein/neck triangle
pairs around world (0.033,-0.55,1.49) metres. The check stopped the render. Logs:
`art/varangian/_scratch/logs/border_rider_reins_clear_r32_probe.log`. This is a
local negative case for the detector, not evidence of a general collision solver.
Corrected physical-side guides and crossover routing passed that same phase.

Fresh assembly checks all 32 existing idle poses. Neck selection is nonempty:
465 horse vertices with combined Neck1/2/3 weight > .2, giving 894 triangles
including their boundary faces. Actual rein/neck triangle intersections are
zero in every checked pose. Signed normal clearance is measured on actual
rein vertices and triangle centers whose closest-neck tangential displacement
is below 6 mm; these local samples must exceed 1 mm. Open neck boundaries cannot
classify all points inside the full horse, so this signed statistic is not a
global minimum-distance or containment proof. Full-horse triangle contacts are
also reported independently. Endpoint distances remain approximately 8 mm on
either side of the existing palm socket.

Completed run: zero neck and full-horse triangle crossings across all 32 poses;
lowest measured local neck normal clearance 8.09 mm. All 24 rendered phases
were inspected in the contact sheet, with enlarged phases 15 and 24 and static
front, left, right and three-quarter views. No visible neck penetration or
detached endpoint in these views. These are sampled idle results only.

Forty-two original geometry/topology/weight/UV fingerprints and the R30 harness
fingerprint are preserved at the matched pose. R31 extensions are rebuilt by
their unchanged recipe. Four matched Cycles angles and a 24-phase close idle
loop use actual candidate geometry/materials and the sprite lighting. The
71-entry carrier loop lasts 10.65 seconds and starts at its first moving entry;
the review camera is diagnostic, not the native sprite camera.

Halfway phases, walk/run/death, rein/rider/kit contacts, continuous collision
freedom and physical strap dynamics remain open. No change to installed art.
Review other actions separately when expanding the checks beyond rest idle.

## Reproduction

Use the existing headless runner with the uniform-scale source blend and
`render_reins_clear_r32.py`, then Pillow script `compose_reins_clear_r32.py`.
Outputs: `art/border_rider/review/reins_clear_r32/`. Receipts record all frozen
inputs and checks. Do not save/distribute the private assembled source blend.

## Author response - 2026-10-01

"Good the reigns don't have to be in hand." R32's displayed thicker/clear reins
are accepted for the reviewed rest idle. Hand contact is optional in future
fittings; reins may hang naturally without changing the hand to meet them.
Keep the current version as the checkpoint. This does not approve unreviewed
gaits or certify clearance in them. The generated receipt remains the original
pre-review measurement record, with its pending status superseded by this note.
