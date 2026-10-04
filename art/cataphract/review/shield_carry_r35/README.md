# R35 — shield forearm carry roll

Author feedback: R34 fist looks much better, but the forearm/wrist are turned up for shield carrying. R34's restored fist is retained. R35 carry accepted: "Good I think that works." Next correction is deeper team colors in R36; approval remains scoped to the static carry shown.

## Current scene

`_work/cataphract_shield_carry_r35.blend`

SHA-256: `ad8fea9b10ee272deee4b44889650c8aa7be512336cf2b72b510aa8e5544a6cc`

Source: `../shield_hand_r34/_work/cataphract_anatomical_wrist_r34.blend` (hash in `receipt.json`). Do not rebuild from the rejected R33 hand or the R34 intermediate with the reversed wrist.

## Correction

Roll the left forearm about its elbow-to-wrist axis by 79.97 degrees, so the palm faces inward toward the rider and the knuckles face outward. Original CC0 finger curl from the human-authored UAL2 `Idle_Shield_Loop`, frame 12, establishes the palm side; it is read as a landmark reference, not applied again to the current baked fist. The target inward direction is projected onto the plane perpendicular to the forearm.

Only `lowerarm_l.matrix_basis` changes. The wrist follows as a child with its R34 neutral basis preserved. Elbow and wrist origins, limb lengths, all mesh coordinates/weights/normals, fingers, materials and shield world placement stay unchanged. The forearm-to-hand longitudinal angle remains 1.81 degrees. The bracer follows the forearm roll; the shield retains its existing carry orientation, consistent with the native carry helper that ignores forearm axial roll.

## Review

- `arm_angles.png`: front, side and quarter with shield hidden to expose the arm.
- `before_after.png`: R34 versus R35, same front view.
- `shield_and_hand.png`: actual equipped shield and inner-hand close-up. Horse gear is hidden only in the close-up.
- `mounted.png`: complete mounted assembly.

Diagnostic visibility changes occur after saving and do not alter the scene. These are actual Blender renders; contact sheets only arrange and label them.

`verified.json` independently reloads both scenes and checks preservation, palm orientation and evaluated rigid-fist coordinates in the hand frame. Numeric preservation does not certify appearance, shield-handle contact or complete actions. This candidate is not exported or deployed. Carry orientation must be reviewed before extending it into animations.

## Reproduce, headless

From the repository root, using Blender 4.4 and the existing R34 source scene:

```powershell
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_carry_r35/build.py -Tag cat_shield_carry_r35
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_carry_r35/verify.py -Tag cat_shield_carry_r35_verify
python art/cataphract/candidates/shield_carry_r35/compose.py
```

Use the configured Python runtime with Pillow for the last step. Keep Blender headless; no game or desktop interaction is required.

## Process refinement

Neutral wrist bend and palm roll are separate controls. Identify the actual palm from source anatomy, preserve the accepted grip shape, rotate the forearm rather than independently twisting fingers/wrist, and check the complete shoulder-to-hand chain with the shield both present and hidden. Do not judge a hand from the equipment-covered view alone.
