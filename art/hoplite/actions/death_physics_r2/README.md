# Hoplite death physics R2: stiff torso, flat landings

Author, 2026-10-02: "Try again and stiffen the midsection, make sure he is flat on
the back or stomach without limbs rolling underneath his body".

Contract: revise only arrow and forward death candidates. Stiffen pelvis/chest,
limit limb folding/twisting, and use broader front/back torso contact so the arrow
fall settles supine and the melee fall settles prone. Preserve the original
Hoplite outfit, materials, fingers, skeleton rest lengths/scales and unrelated
animations. R1 is a rejected diagnostic checkpoint, not an approved benchmark.
Source model and its exact SHA256 remain the R1 immutable base. Human reference
provenance remains Quaternius UAL1 CC0 Death01 and Fixing_Kneeling for the onset;
the simulation and corrected limits need independent review.

All outputs are isolated in this folder. Review the landed pose first, then both
Cycles clips at native 24-phase timing. No sprite export or installation in R2.

The three spinal links and both clavicles are fixed in the neutral armored torso
shape. Box colliders provide broad front/back support. Hip, knee, shoulder and
elbow motion remains physical but has a smaller range; the arms spread gently
after equipment release. The onset stops before the deep one-knee kneeling pose
that let a leg fold under the abdomen. The shield receives a small lateral
release velocity with no inherited shoulder spin, so it can settle beside the
body. Original fingers, meshes, materials and skeleton are protected.

The complaint check measures chest facing/flatness and pelvis-to-chest folding.
It checks all eight elbow/wrist/knee/ankle landmarks against the torso footprint
at 269 settled quarter-frame samples per fall. This landmark test is also run
against the rejected R1 pose: it detects the forward left ankle and the arrow
left elbow/wrist plus right elbow beneath the torso. It is not a continuous
triangle-level collision certificate. Generic rigid-body bounds are art controls,
not anatomical certification. Body/equipment contact response remains disabled;
their separate drops and floor contacts are inspected in the Cycles review.

Reproduce with Blender 4.4 headlessly: run `build.py -- forward`, then
`finalize.py -- forward`, `audit.py -- forward`; repeat for `back_arrow`.
Run `material_audit.py` and `check_landing.py` for saved-scene comparisons.
Set `HOPLITE_HELMET=metal`, run `render.py -- --kind forward --native` (and
`back_arrow`), then `package.py` with the bundled Python runtime.
Use `--still` and `--before --still` for the R1/R2 corpse comparisons.
Physics scenes, trajectories, bakes and raw render frames are retained in `out/`.
