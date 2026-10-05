# Sentinel sprint smooth upper body and arm swing R45

Author: "He's jerking his head and shoulders too much, his right arm isn't swinging."

Source is the exact displayed R44 action and current appearance:
`D:/CodexArtReviews/sentinel_sprint_elbow_r44/Sentinel_Sprint_Elbow_R44.blend`,
SHA256 `e73aae011d102d6211f7520287350b7fc968f3f4a71f06621fbf30181daa0c70`.
Create separate `Sentinel_Sprint_R45`. Preserve all188 old actions and complete
native meshes/rest/weights/UV/materials/modes/mounts. Preserve original fists,
wrists, left bow grip, all other pose locals, exact hips/legs/support and the
2/3second sprint cadence. R41 walking and other accepted actions are untouched.
Only spine_01/02/03, neck_01, Head and right upper/lower arm locals may change.
No sprites, game input, runtime changes or deployment.

The R44 arm inclination only varied34-46degrees. Restore a smooth12-54degree
cycle, timed opposite the left leg, retaining a positive55degree elbow hinge.
The arm fits closer to the body with an outward/down ratio of0.45. Its actual
forward hand travel and arm inclination are measured separately after baking;
a commanded angle alone does not prove a visible swing or clearance.

Fit the first periodic harmonic of R44 spine world rotations in quaternion log
space, retaining the mean and30percent of that harmonic's excursion. Apply them
top-down about connected bone heads, countering the sharper inherited pelvis
rotation rather than just filtering spine local channels. Neck/head have steady
10/8degree forward world pitch and a1.5degree sinusoidal turn relative to the
existing anatomy rest reference. This retains a small smooth upper-body response
and about12degree mean torso lean; the original stride/root translation remains.
No bone translations or lengths are used to detach the chest from the hips.

Original human-authored Quaternius CC0 Sprint_Loop was re-inspected in the full
five-view donor sequence recorded by R42. It establishes the opposite-leg arm
cycle; it is unarmed and does not certify the equipped fit. The first wider arm
trials clipped the quiver; their diagnostic reports are retained on D:.

Seventeen equipped recipe poses precede bake. Fresh native65key asset/action,
fingers/lengths/scales/loop/step preservation is independent of129key/midpoint
contacts, support, scope, actual arm travel and world head/chest angular steps
and second differences. Complete33phase six-view final production pixels are
inspected separately, including the recovery/join. Uniform20ms GIF frames avoid
the alternating20/30ms preview cadence:660ms preview versus exact666.667ms native
loop (about1percent preview timing quantization).

Author verdict remains pending. Sampled numerical checks and pixel inspection
do not certify continuous collision, physical balance, cloth simulation, every
leg/skirt contact, game root-speed calibration or live game acceptance.

A2cm rearward quiver-offset trial was withdrawn: it increased inherited
back-shield surface crossings. Final R45 retains the original quiver attachment.
Separate full-surface gear diagnostics record inherited crossings and prove
attachment preservation, rather than asserting whole-quiver/body/shield clearance.
