# Hoplite direct arm thrust R25

State: **PROPOSED** entry study; `author_approved: false`, `installed: false`.
Installed B4 is unchanged. This is a small direct downward thrust and complete
empty recovery, with no loaded lever or side toss yet.

The source is the approved [p14 scene](../dig_r20/out/key/p14.blend), with the
[protected source key](../../review/dig_motion_r21/protected_baseline_key.json).
Both complete hand-to-shovel matrices, fingers, original limb lengths, meshes/rests
and wrist/elbow bounds stay fixed. The recipe uses at most 30 degrees of additional left clavicle depression;
the discarded 70-degree static diagnostic is not a motion source or approval.
The process follows [art/AI_ANIMATION_WORKFLOW.md](../../../AI_ANIMATION_WORKFLOW.md).

Human motion provenance is Kay Lousberg's CC0
[Rig_Medium_Tools.glb](../../../reference_workflow/sources/kaykit_tools_1_1/Rig_Medium_Tools.glb),
including the inspected local `Digging` reference recorded in the immutable
[R21 receipt](../dig_motion_r21/reference/research_receipt.json). Its fitted tool
is diagnostic, not a creator-authored grasp or an accepted Hoplite transfer.

## Current candidate

`cycle.json` builds `out/hoplite_thrust_r25_b.blend`: 1.8 seconds at 60 fps,
109 native poses. Saved-scene SHA-256:
`77aca94b2b11170b0ffa4f9916c27ee24904353b82596c23bb6a2e93e646e704`.

B moves the right arm before the torso's full bend. The native elbow is forward
of and below its shoulder by 0.25 seconds; the early arm key at 0.32 seconds uses
12 degrees of additional torso lean and 4 cm hip drop. Ground entry follows at
0.70 seconds, then recovery restores p14 at 1.8 seconds. Internal A bowed first
and introduced recovery skin contacts; B replaces that trial. R24's entry was
author-rejected and remains historical.

The entry still reaches 30 degrees of additional torso lean and 8 cm hip drop.
This deep hunch and the forearm passing across the visor at the low hold limit
the silhouette. Numerical bounds do not certify natural human motion or satisfy
the author's request by themselves.

## Checks and review

`out/reopened_checks_b.json` passes all 217 full/half-frame checks, including
complete grips, fingers, protected assets, original limb lengths/scales, planted
feet, shield mount and exact endpoints. `out/native_mesh_b.json` checks all 109
integer poses using the recorded distal selector: no new skin identities against
p14 or R24 G; A's faces 214/215/9/188 are absent. Only source faces 8/202/203
remain. Both arm/shield pairings and right arm/cuirass have zero crossings in
that selection; the left pairing is clear at frames 9–80. Source sleeve/skin
contacts near the endpoints remain. No half-frame mesh or universal clearance
claim follows from these results.

The sampled pixel review covers 54 images at 27 timestamps: a shield-hidden right
arm view and an equipped front-three-quarter view. It finds the arm moving down
and forward earlier, with no obvious sampled grasp inversion, sleeve gap or branch
snap. The deep body hinge and visor overlap still need the author's verdict.
There is no full digging approval, approved shared bank, sprite export or install.

The packet is [../../review/dig_thrust_r25/](../../review/dig_thrust_r25/):
`reopened_checks.json`, `native_mesh_checks.json`, `manifest.json`,
`render_manifest.json` and `dig_thrust_r25_multiview.gif`. Its hashes must match B.

## Reproduce

From the repository root in PowerShell, with Blender 4.4 as `blender` and the
workspace Python as `python`. Validation uses an absolute path for a new report:

```powershell
blender -b art/hoplite/actions/dig_r20/out/key/p14.blend -t 2 --python-exit-code 1 -P art/hoplite/actions/dig_thrust_r25/build_cycle.py -- --build
$r25NewReport = Join-Path (Get-Location) 'art/hoplite/actions/dig_thrust_r25/out/reopened_reproduction.json'
blender -b art/hoplite/actions/dig_thrust_r25/out/hoplite_thrust_r25_b.blend -t 2 --python-exit-code 1 -P art/hoplite/actions/dig_thrust_r25/validate_cycle.py -- --out $r25NewReport
blender -b art/hoplite/actions/dig_thrust_r25/out/hoplite_thrust_r25_b.blend -t 2 --python-exit-code 1 -P art/hoplite/actions/dig_thrust_r25/render_review.py -- --recipe-json art/hoplite/actions/dig_thrust_r25/cycle.json --out art/hoplite/actions/dig_thrust_r25/out/review_final --views right,front34 --frames 1:105:4 --size 480 --samples 12 --soil-preview --diagnostic-clear-right
python art/hoplite/actions/dig_thrust_r25/assemble_review.py --input art/hoplite/actions/dig_thrust_r25/out/review_final --out art/hoplite/review/dig_thrust_r25 --views right,front34 --width 480 --fps 15
```

`--diagnostic-clear-right` hides the shield only in the right review view; the
saved candidate and front-three-quarter view retain it. The soil preview is a
render-only ground patch; the study has no soil load. Generated scenes and raw
frames stay in ignored `out/`. Rendering and assembly do not save the source scene.
