# Border Rider R17: straighten the held bow

Author accepted R16's string-side correction for continuation, then requested:
"now straighten the bow in his hand." Interpret this as an upright handle,
not a change to the recurved limb geometry or a return to the rejected facing.

Start with R16's +100-degree roll and 12-degree tilt. Apply the minimum rigid
rotation that takes the actual +Z handle axis to the character's vertical +Z,
about the unchanged grip centre. Transport the accepted string-side direction
with that rotation. Then add 10 degrees of roll about the now-upright handle
to clear the forearm sleeve while retaining the inner/palm-facing string side.
Original arm, wrist and finger poses, body/horse geometry, materials and source
files are protected. Only the bow/string and dependent rein-end orientation change.

The fully upright zero-extra-roll trial intersected the sleeve (24 triangle
pairs); a 5-degree clearance roll still intersected it (28). The 10-degree trial
clears all tested non-grip contacts over the 32 existing idle poses. These are
sampled mesh measurements, not a continuous-clearance or natural-grip guarantee.
Expected wood/hand contacts inside the 60 mm grip region are reported separately
in the receipt. The actual handle axis is vertical at every sampled pose, grip
centre is unchanged, and all rider pose-bone matrices have zero measured delta.
Stored protected mesh and material/input hashes must match at the end of the run.

Matched real Cycles before/after views use the sprite configuration's lighting:
front, left, front-left and whole-rider context. Facing and appearance await
author review. No new full loop, shooting/riding work, sprites, source scene
save, installation, desktop use or game launch.

## Reproduce headlessly

Use `art/varangian/gear/run_blender.ps1` with the original
`art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend`.
Scripts are in this directory; run each step with a unique `-Tag`.

1. `bow_upright_r17.py -ScriptArgs fit`: test bounded upright clearance rolls
   against the complete 32-pose sampled idle.
2. `bow_upright_r17.py`: independently replay the selected roll, check
   preservation/contact measurements and render matched views.
3. `compose_bow_upright_r17.py` with workspace Python/Pillow: review layout
   only, no repainting. Stores the source/check/image hashes in the tracked
   `bow_upright_r17_receipt.json`.

Output: `art/border_rider/review/bow_upright_r17/`. The front and left comparison
images make the straighter bow visible. Source R16 remains preserved unchanged.

## Process detail

"Straighten" acts on a named physical axis: the original model's handle +Z.
Align it in character coordinates rather than rotating a rendered image.
Separate this inclination control from roll/string-side control. Recheck the
existing accepted surface relationship after either changes; transporting the
old facing alone can still create a sleeve intersection.

**Author rejection:** the fist looks warped. R18 confirms the hand itself was
unchanged, but the crosswise upright handle penetrated it deeply; excluding
grip contacts missed this defect. Do not use R17 as a finished grip. See
[R18 correction and fitting checks](BOW_GRIP_R18.md).
