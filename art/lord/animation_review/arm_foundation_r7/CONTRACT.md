# R7 arm foundation contract

Author: "You've deformed his left arm and bent it the wrong way ... go back
to the drawing board again with the body restrictions ..."

R6 is rejected. Start from immutable R5 for the preserved model/right arm and
mace, and reset the LEFT arm to its preserved R43 A-pose for calibration.
R43's underlying Quaternius body and Nordwar donor gloves are human-authored
assets; the assembled A-pose is a preservation/calibration checkpoint, not
proof of successful AI animation. No new motion donor is claimed in this pass.

Allowed: separate left-arm control rig and its required forearm weight split;
refit the left pose only through those controls. Protected: all original
bone rest matrices, raw model coordinates/UVs/materials, fingers, body/feet,
right arm, source actions as data, and the current mace transform. No game work.

Implement a fixed elbow hinge direction calibrated BEFORE choosing the target,
positive flexion with side axes locked, separate bounded forearm roll, wrist
with axial roll locked, zero joint translations and fixed source scale. Native
constraints must override raw edits to the original deform bones. A setter
must reject disabled/widened guards and roll back angle-legal poses that fail
the standing-body profile. Other limbs are protected in this correction;
they are not yet migrated to an animation control system.

The standing profile requires the elbow well below the shoulder, outside the
chest and a moderate upper-arm elevation. It is a local idle profile, not
a universal range for attacks. R6 must fail it. Neutral skin identity,
actual glove/bracer/sleeve articulation and separate anatomical fixtures
must be measured after a fresh reopen. Render front, true side, quarter
and hidden-kit arm views before showing a new pose. A count/angle pass is
not a natural-limb verdict or a closed grasp.
