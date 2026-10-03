# Cataphract: corrected right-arm rest candidate

The right elbow now sits outward of the shoulder instead of inside the chest.
The full arm follows a calibrated elbow hinge, with a neutral wrist, original
fist and native automatic mace attachment. Original geometry, textures, other
body/horse poses, original bone binds and finger-local poses remain protected.

- [Matched before and after](cataphract_arm_before_after.jpg)
- [Front, side, rear and three-quarter](cataphract_corrected_arm_angles.jpg)
- [Rules, safe editing and reproduction](../../candidates/right_arm_guard_r1/README.md)

Native joint limits block elbow side bend, wrist axial twist, limb translation
and stretch. A separate rest gate checks the actual elbow/forearm against a
closed chest envelope, catching containment. Unsafe rest edits are rejected
and rolled back. Disabled/widened guards fail validation.

The rejected scene has 161 enclosed sampled visible forearm vertices; this rest
has zero in both the skin and donor sleeve selections. The nearest checked donor
forearm surface clears the conservative chest envelope by 13.5 mm. Four independent
hinge fixtures match 15/45/90/125-degree targets within 0.002 degrees. See
`saved_checks.json` and `manifest.json` for coverage and protected geometry.

This is a **static mace-rest candidate awaiting author review**, not an animation
or game installation. Native cloak collisions need rechecking after approval;
the old bake and all source files are preserved. Other actions/limbs and existing
forearm texture seams or the left rein-arm fitting are not certified by this check.

Both comparison rows temporarily hide the shield and cloak to expose the joints.
