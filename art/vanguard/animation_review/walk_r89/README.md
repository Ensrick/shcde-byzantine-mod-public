# Vanguard elbow-down shield carry — R89 pose checkpoint

The author rejected R88 because its shield-side upper arm remained almost
horizontal, with the elbow close to shoulder height. Its contact checks passed,
but that did not establish the requested pose. R88 is a rejected pose, not an
approved walking stance.

R89 starts from the preserved R87 walk, frame 1. It is a **static pose checkpoint**,
not a newly completed walk, sprite export, or game installation. The approved
sword-arm swing, leg motion, fists, original meshes, materials and equipment
fittings are the source to preserve when the carry is accepted.

## Changed approach

Specify three anatomical relationships before solving: upper arm slopes down
from the shoulder; elbow below the shoulder; forearm supports
the shield. A small wrist translation with the old elbow pole fails to change
the first two relationships, even if all collision checks pass.

`build_pose.py` uses original segment lengths, an explicitly lowered upper-arm
direction and a common elbow hinge for upper arm and forearm. It keeps the
original fitted forearm/grip direction, so the long shield remains upright.
Forearm pronation keeps the shield facing outward. The wrist-to-knuckle axis follows the forearm; original
finger poses and rigid equipment sockets are unchanged. These are pose-specific
constraints, not a universal anatomical certification.

The first R89 trial held the hand forward of the same shoulder. The upper arm
was down, but the shield tipped almost flat. That trial is retained as
`rejected_forward_forearm.blend` and `rejected_forward_forearm.json`. The second
trial bends the forearm across the chest instead, but the tighter target put
the shield and sleeve through the cuirass. Moving that target forward cleared
the sleeve while the changed shield orientation still crossed the cuirass.
The final approach preserves the old fitted forearm direction and lowers its
elbow through the upper-arm direction. It clears the tested equipped surfaces
at the single checkpoint pose. Inspect front, both sides and rear before any
motion bake; this does not establish collision-free movement.

## Review and next step

Headless scripts use the generic hidden Blender runner in
`../victory_dig_r70/run.ps1`; that runner does not imply using the rejected R70
animation sources. Large scene and preview files remain on D:.

1. Review the new elbow height, upper-arm direction, shield tilt and grip in
   clear static views. Check actual equipped geometry and original fingers.
2. After the carry is visually accepted, apply this torso-relative relationship
   to R87 across its complete walk. Keep its sword-arm and full-body motion.
3. Reopen the saved action, check the complete loop and equipped contacts at
   half-frame intervals, then render complete multi-angle previews.
4. Obtain author animation approval before native-rig migration, sprite export
   or installation. The approved throw and its source scene remain untouched.
