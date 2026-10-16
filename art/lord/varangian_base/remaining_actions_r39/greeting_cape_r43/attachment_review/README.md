# R43 attachment review

This folder owns offline measurements and design advice only. It does not import
Blender, edit the actor, run cloth, or certify natural drape.

The retained R42 garment has1413 vertices,2629 triangles and eight hard pins:
`[5,6,23,24,25,26,42,43]`, corresponding to historical IDs
`[0,1,17,18,19,20,35,36]`. All follow one world transform:
`Shared_Humanoid_CC0_Rig.matrix_world @ spine_03.matrix`. Its four rear pins sit
68.36mm higher on average than the front pins and span75.58mm across the nape.
The actual recorded raw120 pose is source actor phase0, after120 warmup steps.
The last static warmup step still moves the cloth1.737mm maximum /0.617mm RMS;
this is a settled-start sample, not demonstrated equilibrium.

## Preferred minimal first trial

Retain the original eight target slots and use weights `[1,0,0,0,0,0,0,1]`.
Only the medial clasp vertices5 and43 remain hard,50.31mm apart. Release the
four rear pins23–26 and outer front pins6/42; let the unchanged actual equipped
colliders support the shoulder fabric. Use verbatim actual R42 raw120 positions
as the new initial placement, retaining the original planar rest coordinates,
topology, UVs, material and quiet physics profile. This is an initial condition
for a fresh solve, not a correction applied to recorded playback.

The exact pin-error gate must apply only to5/43. Continue recording all eight
target errors, explicitly identifying the other six as released. Existing
sampled actor preservation and complete2mm shell/body/self checks remain
mandatory. A fresh entry gate and full three-angle motion review must establish
that the freed nape does not slip and the front extensions fall naturally.
Keeping the cloth dimensions preserves its141mm and179mm front extensions;
it cannot literally delete that fabric. No measured body/collider vertex arrays
were available to this offline review, so it does not establish a new gap or
clearance. Original R42 input/native scenes and old core sources stay immutable.

## Later alternative, untested

`measure_attachment.py` also records a possible eight-slot soft-support design:
hard5/43 and soft13/14/15 plus33/34/35. Proposed soft weights are.08/.16/.08
on each side, with65% chest and35% proximal clavicle point transport. Negative
world X at entry is anatomical right:13/14/15 use
`Lord_R26_Original_Quaternius_Arm_Rig / Lord_R28_Clavicle_r`; positive X33/34/35
use `_l`. Bind against actual phase0 matrices and blend transformed world
points, not matrices. These weights and blend are trial values with no native
validation. This added mechanism is deferred unless releasing the extra hard
pins is insufficient.

The script writes a fresh report and alternate-design NPZ beneath the private
`D:/CodexArtWork/Lord_Greeting_Cape_R43/attachment_review` root. Its proposed
array's `positions` are usable as the recorded initial placement; its alternate
`pins`/`pin_weights` are not the preferred first-trial policy. Actual binding
matrices and targets must be captured by the new native preparation, never
inferred from the old spine-local coordinates.
