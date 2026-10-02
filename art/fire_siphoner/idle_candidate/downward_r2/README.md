# Fire Siphoner: restore the downward relaxed carry

2026-10-02. Author correction: "Relaxed I thought we established he holds it
point down." Upward `FS_Relaxed_Idle_R1` is rejected for rest posture. It
remains unchanged as a negative reference. The alert draft is a separate review.

## Contract and cause

Relaxed means the accepted low carry, `FS_Closer_Chest_Carry_R10`, with the
siphon across the body and its muzzle approximately 12 degrees down. Preserve
the cleaned model, gloves/fingers, both grips, colors/materials, existing gait,
accepted cheer, all old actions, and the separate approved R2 death scenes.
No runtime edits, sprites, game launch, or installation this round.

R1 was incorrectly calibrated from the hip-fire helper and raised the muzzle
after downward fitting trials failed. That changed the author's pose to solve
a fitting problem. Removing the two floating armor fittings did not cause it.
When the fit fails, revise the arm solve against the accepted carry reference;
do not substitute an upward hold, blend its torso with firing, or deform fingers.

## Candidate and recipe

Immutable source: `../../artifact_cleanup/r1/fire_siphoner_clean_model_r1.blend`.
SHA256: `1aa7c19d3dd03a09e3e29261ffd833deb9b541cf4865937a44bb0459eefc1724`.
It contains 51 meshes and 349 actions. Cleanup removed only the two stray
donor-armor fittings; no siphon parts were removed.

New pair: `FS_Relaxed_Idle_Downward_R2` and `_Prop`, frames 1-81 with 81
duplicating 1. Five seconds is preview timing; engine cadence is future work.
Candidate: `fire_siphoner_relaxed_downward_r2.blend`. `receipt.json` records
scene/script hashes and all integer-frame fitting results.

`prepare.py` layers Quaternius UAL2 `Idle_Lantern_Loop` (CC0) full-body motion
around its reference onto the exact R10 posture. The donor is imported only
in a disposable preparation process. Core/spine/neck/leg weights are
0.35/0.45/0.45/0.2; arms are fitted separately. Feet are pinned with stable
knee planes and measured ground calibration. Seam correction copies endpoints.

`hold_common.py` calibrates palm sockets and bend planes from R10. The front
grip moved 27 cm in R23: adjust its socket coordinate once, never call the
geometry-moving `Aim.__init__` on this current model. `build.py` follows chest
motion while retaining the R10 weapon orientation. Both entire arm chains
follow their grip targets. Fixed left palm roll/cant is -32/-16 degrees, right
0/0: no palette switches during breathing. Original fingers remain constant.
Wrist deflection is bounded at eight degrees, twist at 65 degrees and elbow
bend at 15-145 degrees. Both palms must reach the grips.

The initial probe and weapon-hidden whole-arm stills precede the full loop.
`probe.json` records that preliminary fit. Its broad hand-palette search is
diagnostic; the final builder freezes the reviewed result.

## Verification and review

`audit.py` reopens the source and candidate, compares all meshes, old actions,
materials, images, rig bind, modifiers, visibility and parents, then samples
321 quarter frames. Checks cover both palms, original fingers, unmasked
non-hand forearm and named body/head surface intersections, soles, ankle drift,
bone lengths/scales, seam and joint steps. See `fresh_audit.json` for results.

Every sampled relaxed frame must have muzzle elevation between -16 and -8
degrees. The known upward R1 frame must fail that same gate. A generic grip
pass cannot approve the wrong carry. Tests are sampled, not continuous
collision proof or complete garment self-contact checks. Plume remains rigid;
cloth is a separate outstanding task. Numeric passes are not author approval.

Fresh results: all 51 meshes, 349 existing actions, 75 materials and 40 packed
images preserved. Only the new action pair is added. At 321 samples the muzzle
stays -12.010 to -11.398 degrees, maximum palm error is 0.000801 mm, measured
wrist deflection stays below 7.755 degrees, and tested prop/body/head contacts
are zero. Minimum sole clearance is 2.995 mm, ankle drift is 0.000571 mm,
and the largest adjacent integer-frame joint change is 0.186 degrees.
The known upward R1 (+20 degrees) is rejected by the same direction check.

Real Cycles previews use existing sprite lights/material look and R22 red team
tint. `compose.py` only arranges those pixels. Review `relaxed_three_quarter.gif`,
`relaxed_side.gif`, `relaxed_sprite.gif`, and `turnaround.png`. Author review
pending; not installed. There is no generated or retouched character art.

## Reproduce

From the repository root, headless Blender, sequential jobs:

```powershell
$src = 'art/fire_siphoner/artifact_cleanup/r1/fire_siphoner_clean_model_r1.blend'
$dir = 'art/fire_siphoner/idle_candidate/downward_r2'
$new = "$dir/fire_siphoner_relaxed_downward_r2.blend"
& ./art/fire_siphoner/run_blender.ps1 -Blend $src -Script "$dir/probe.py" -Tag fs_down_probe
& ./art/fire_siphoner/run_blender.ps1 -Blend "$dir/probe.blend" -Script "$dir/proof.py" -Tag fs_down_fit_proof
# Inspect the downward pose and weapon-hidden arms before making the loop.
& ./art/fire_siphoner/run_blender.ps1 -Blend $src -Script "$dir/prepare.py" -Tag fs_down_prepare
& ./art/fire_siphoner/run_blender.ps1 -Blend $src -Script "$dir/build.py" -Tag fs_down_build
& ./art/fire_siphoner/run_blender.ps1 -Blend $new -Script "$dir/audit.py" -Tag fs_down_audit
& ./art/fire_siphoner/run_blender.ps1 -Blend $new -Script "$dir/render.py" -Tag fs_down_proof -ScriptArgs @('--proof')
# Inspect the matched first/mid-loop stills, then:
& ./art/fire_siphoner/run_blender.ps1 -Blend $new -Script "$dir/render.py" -Tag fs_down_loop
python "$dir/compose.py"
```

Pillow is required for composition. Source models and binary/media outputs are
local ignored assets. A script/data checkpoint does not bundle them; preserve
or transfer source scenes separately for a collaborator. The recipe also
depends on the existing local `carry_candidate` and `aim_candidate` helpers,
shared `art/tools` and Hoplite action helpers, and the UAL2 GLB. Keep those
dependencies with the working art folder; this scoped checkpoint is not a
self-contained collaborator bundle.
