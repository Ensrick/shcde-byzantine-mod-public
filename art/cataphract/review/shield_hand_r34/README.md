# Cataphract left fist and anatomical wrist — R34

Author rejected R33: "Great, now I see the hand is still broken."
R33 mask restoration filled holes, but did not correct the wrist or baked grip.
Preserve its helmet/neckline work and the accepted R31 shield. No sprites or
game changes; this corrected static hand is pending author review.

## Diagnosis against original human-authored assets

The untouched Quaternius `Male_Peasant.gltf` has an open hand, not the baked
closed fist claimed in R33. It has identical 3,315-vertex arm topology to our
working mesh, but different coordinates. Resetting the working digit bases did
not restore the original model. Switching to preserve-volume skinning alone
also left the hand backwards.

The original lower-arm-to-hand rest axis is about **1.81 degrees**; the inherited
working rest axis is **113.64 degrees**, and R33's actual posed axis is **111.88
degrees**. The hand points back toward the forearm. Its local wrist basis looks
like a modest rotation only because the inherited rest frame is already wrong.
Neither zero local rotations nor unchanged source hashes establish anatomy.

## Correction

1. Use the original CC0 outfit and UAL2 `Idle_Shield_Loop`, frame12, as a closed
   hand reference. `source_grip.py` records the actual source digit matrices and
   renders the reference shape. Source mesh/library license: CC0, as recorded
   in the shared humanoid assets. These are actual installed human-authored
   assets, not our previous grip as a quality reference.
2. Restore the left hand from that evaluated original mesh through the native
   wrist frame. The original and working face/vertex order must match exactly;
   otherwise refuse an index transplant. Preserve topology/UVs and transfer
   evaluated reference normals for the changed region. 1,147 vertices change:
   1,054 use the baked original grip rigidly;93 join gradually at the cuff.
   Preserve all other arm coordinates and weights, including the right hand.
3. Bind the restored fist to `hand_l` once, with a blended cuff transition. Do
   not let later finger channels curl the already closed fist a second time.
   This is a source-shape restoration and explicit skinning change, not the
   earlier ineffective identity-basis reset.
4. Calibrate the wrist orientation from the **original forearm-to-hand relative
   frame**, applied to the current posed forearm. Keep the wrist origin and
   shoulder/elbow pose fixed. Actual forearm-to-hand alignment becomes **1.81
   degrees**, with wrist-origin error about0.00011mm. Native rig rest matrices
   remain unchanged, for compatibility; record the anatomical correction rather
   than assuming its large corrective local basis is a large anatomical bend.
5. Review close-up, whole-arm and normal mounted assembly. Hide both shield
   board and paint only for diagnostics. The ordinary inner view is obscured
   by horse armor; a separately labelled unobstructed proof hides that armor
   only while rendering. Saved mounted candidate keeps the horse and shield.

## Reproduce, sequential headless jobs

```powershell
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_hand_r34/probe.py -Tag cat_r34_probe
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_hand_r34/source_grip.py -Tag cat_r34_source
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_hand_r34/build.py -ScriptArgs '--no-render' -Tag cat_r34_shape
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_hand_r34/neutral_wrist.py -Tag cat_r34_wrist
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_hand_r34/verify_review.py -Tag cat_r34_verify
```

`receipt.json` records the source shape/weights edit. `neutral_wrist.json`
records calibration and final scene hash. `verified.json` independently reopens
the final candidate and checks its allowed scope. Scripts build from frozen
inputs, not their previous output. Scenes are local `_work` files; scripts,
reference matrices and review proof are tracked when the shared Git lock permits.

## Review and process limits

R33 and the intermediate R34 shape-only trial are not approved hand fixes.
R34's source-based fist plus calibrated wrist is the current corrected static
candidate. No whole action, shield-handle contact, clinical joint-limit system,
cloth rebake or game acceptance is claimed. Future animation work must carry
the explicit wrist calibration and rigid fist, fit actual shield/palm contacts,
and inspect the complete action; applying an old hand frame will reintroduce
the rejected backwards alignment. Mameluke worktree is untouched.

Reusable lesson: separately inspect original geometry, baked deformation,
rig-rest axes, actual segment directions and evaluated skinning. A large rest
axis error can hide behind a small local rotation. Use the original anatomy to
calibrate neutral before applying bounds or declaring a grip natural. A numerical
alignment check is still only a diagnostic; author visual review is required.
