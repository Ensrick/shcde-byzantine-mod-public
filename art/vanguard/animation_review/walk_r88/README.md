# Vanguard R88: shield arm closer and slightly lower

The author accepted R87's shield-ready walk and sword-arm swing, then requested
that the shield arm sit closer to the chest and slightly lower. Preserve the
complete R87 action and appearance; modify only the left arm's coordinated pose.
No sprite export or game installation.

At every original sample, move the wrist 2.25 cm toward the chest and 1.75 cm lower
in the torso's model-space frame. Guide the elbow 1 cm back and 2.5 cm down. The
fixed-length two-link solution chooses the nearest original elbow branch; the
shoulder and elbow rotate together. The upper arm and forearm retain their actual
lengths and the original joints. Keep the wrist-to-middle-knuckle axis aligned
with the forearm, retaining all original finger local rotations. The shield stays
on its existing forearm mount; no free shield translation or fitting change.
The sword arm and full gait remain the accepted R87 motion.

These modest target offsets and a 22-degree correction rejection bound are
local trial parameters, not clinical human joint limits. They do not replace
actual equipped contact and complete multi-angle visual review.

## Reproduce headlessly

Use `victory_dig_r70/run.ps1` as the hidden Blender runner only; no R70 animation.

1. `build.py`, with the R87 scene from its manifest, creates the separate R88
   scene on D:. Source R87 stays unchanged.
2. `verify.py -- quick` provides an initial 17-pose contact diagnostic.
3. `checked_render.py` runs the complete 161-pose saved check, then renders
   four complete camera views. The actual hands and clothed forearms are checked
   with evaluated weights/triangle indices; no empty anatomical selection passes.
4. `compose.py` verifies every decoded GIF image and duration. Review all contact
   sheets and the seam; GIFs and sheets are stored under the D: scene's `review/`.
5. `finish_checks.py` adds leg and sword/shield contacts and exact protected
   geometry/material/authored-image/native-rig hashes. `compare_pose.py` checks
   that all unrelated bones and the sword's world motion match R87.

Reports state their actual coverage. Surface sampling does not establish
continuous clearance, containment, or universal anatomy. Approval remains with
the author after viewing the complete correction.

The initial full-offset trial (4.5 cm back/3.5 cm down at the wrist) touched
the actual boot at frame 71. It was rejected, saved separately as
`rejected_deep_tuck.blend`, and recorded in `rejected_deep_tuck_checks.json`.
The smaller candidate uses half those coherent offsets rather than moving the
shield independently or altering the feet. The final entire loop must still pass.

The source-motion comparator opens its explicit scenes itself and imports only
the stateless animation cookbook. Unit `common` modules resolve scene objects
at import and fail in an empty factory scene. For named bone selections, use
`pose.bones.keys()`; iterating that Blender collection directly yields PoseBones.
