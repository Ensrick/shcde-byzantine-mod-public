# Vanguard R87: shield-up sword walk

Author correction to R86: keep the shield up during walking and add natural
sword-arm swing. R86's fixed relaxed arm carry is rejected for this action.
R85's approved throw and wrist remain unchanged. This is a separate preview;
no sprite export, installation, or author approval is implied.

The complete R86 pelvis, legs and gait timing are preserved. The shield-arm
shoulder and elbow use evaluated frame 1 of the accepted R69 combat guard.
The left wrist retains the actual wrist-to-middle-knuckle alignment from R85;
finger poses, meshes, weights, textures, materials and original native rig stay
unchanged. The sword and shield retain R86's rigid bone fittings. Javelins stay
hidden in this sword-only walking variant.

Right clavicle, shoulder and elbow motion comes from the complete Quaternius
UAL1 `Walk_Loop_Shared_Upright` clip (CC0), on the same gait phase as the legs.
Subtract the donor's mean orientation and apply scaled offsets in the parent
frame around the fitted sword carry: 20%, 75%, 45%, respectively. The right wrist
and fingers retain their original carry, rather than introducing additional
wrist twists. This is a source-clip adaptation, not independently invented arm keys.

## Reproduce and verify

Run headlessly from the repository root using `victory_dig_r70/run.ps1` only as
a hidden Blender runner. Its rejected animation sources are not used.

1. `capture.py` captures guard and full walk to `upper_capture.json`, read-only.
2. `build.py` opens the immutable R86 scene, writes the separate D: R87 scene.
3. `verify.py -- quick` makes a 17-pose diagnostic. `checked_render.py` performs
   the complete 161-pose check before the four full-cycle 512px render views.
4. `compose.py` creates complete 40-frame GIFs and verifies every decoded image
   and duration. The extra sword-side view makes the requested arm swing visible
   without the shield hiding it. Inspect all phases in the contact sheets, including recovery
   and seam, before recording the visual review.
5. `finish_checks.py` checks sword/shield against the actual pants/legs and
   compares protected authored geometry, materials, textures and native rig.

The copied R86 contact helper selects evaluated mesh weights and evaluated
triangle indices together, and requires actual visible anatomical coverage.
It checks clothed forearms as well as hands. Surface sampling is not continuous
collision or universal human-anatomy certification. See the saved reports for
actual coverage and limitations. All lower-body source matrices are compared.

## Rejected trials and process correction

`rejected_initial_nonunit_mean_checks.json` and
`rejected_nonunit_mean_checks.json` are failed trials, not accepted evidence.
The averaged quaternion was initially normalized as a four-component mathutils
Vector. Its fourth component is treated as homogeneous w by that operation;
the resulting quaternion was not unit length. Both failed trials were affected,
so neither isolates the effect of changing the composition order. Normalize the Quaternion itself,
assert the sum of all four squared components is one, then compose motion.
The final trial applies donor offsets in the parent/bind frame around the
equipped carry, and verifies fore/aft travel and actual equipped contacts.

Heavy scene and raw frames live in
`D:/Codex-art-work/shcde-byzantine-mod/vanguard-walk-r87`.
