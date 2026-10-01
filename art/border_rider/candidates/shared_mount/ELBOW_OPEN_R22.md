# R22: lower the hand by opening the elbow

Author follow-up: wrist/bow inward tilt is correct, but arm movement does not
read clearly and reins are unnecessary. R23 preserves the accepted tilt and
opens the elbow further, with reins removed. Whole action remains unapproved.

Author rejected R21: forearm appeared stretched/detached, the hand should drop
by increasing the angle between bicep and forearm, and wrist/bow tilt was too
subtle. R21 is retained as rejected evidence, not as the new pose baseline.

Return to R20's upper-arm/shoulder pose. Keep shoulder and elbow locations fixed,
then rotate the complete lower-arm subtree about its actual elbow hinge to open
the internal elbow angle by 12 degrees. The hand follows the unchanged-length
forearm arc downward. Correct the wrist and attached bow to a stronger 24-degree
inward inclination. The restored source fist remains fixed; no finger edits,
bone length/scale changes, joint translations, prop-only tilt or mesh sculpting.
Retain the previous mount and carry bow/string/reins with the hand.

## Connection and shape checks

Before/after checks explicitly record shoulder, elbow and wrist positions;
shoulder-to-elbow and elbow-to-wrist lengths; bone tail-to-child-head gaps;
and singular values of all arm-bone matrices. Opening is measured as the internal
angle, rather than confused with its complementary flexion angle. It must
increase by 12 degrees. All bones outside the lower-arm subtree remain unchanged.
All source digit local transforms remain neutral, and the evaluated 1,018-vertex
fist core is compared against the independently read source standing fist.

These checks establish that the bone chain does not stretch or disconnect.
They do **not** automatically certify the visible cuff or sleeve skinning. Inspect
the actual front, side and three-quarter shoulder-to-hand views. That visual
gate remains separate from unchanged mesh hashes. Sampled outfit/forearm and
bow/string equipment contacts are recorded throughout all 32 idle poses.
The original in-grip bow fitting remains unapproved.

## Reproduce

Open the uniform-scale source scene headlessly with
`art/varangian/gear/run_blender.ps1`, running `elbow_open_r22.py`. Then run
`compose_elbow_open_r22.py` with workspace Python/Pillow. Output is
`art/border_rider/review/elbow_open_r22/`; the tracked receipt contains exact
source hashes, joint data and contact measurements. The matched before view
is rejected R21, not an earlier or differently framed scene. Renders use Cycles,
sprite lighting and actual materials.

Author review pending. No private assembly save, sprites, installation, game
launch or desktop control. Shooting, attacks and riding gaits are not checked.

At the first sample the internal elbow angle increases from about 82.1 to
94.1 degrees, lowering the hand about 44.8 mm relative to R20. Forearm length
remains about 240.25 mm and the bone tail/head connection gaps stay below one
micrometre. Wrist/metacarpal angle is about 28.9 degrees; bow inclination is
24 degrees. These are local geometric measurements, not a claim that a joint
limit test alone establishes natural motion.
