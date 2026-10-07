# Hoplite arm push R26

State: **PROPOSED entry/recovery study**, pending author review. The full dig
remains **IN_DEVELOPMENT**, as recorded in `cycle.json`. `author_approved: false`,
`installed: false`. Installed B4 is unchanged; there is no approved bank, sprite
export or installation.

R25 was author-rejected for body bending and is archived in `DIG_CURRENT.json`.
R26 holds root, pelvis and spine at the approved p14 pose throughout the cycle.
Shoulders, upper arms and elbows drive while the right elbow drops 22.23 cm and
swings about 95 degrees. At 0.70 seconds the control tip is 6 cm below the ground
plane and the actual blade reaches 7.3 cm depth, then recovers to the exact source
at 1.8 seconds. The source pose is already inclined; this study adds no trunk bend
or hip movement. There is no loaded lever, soil lift or toss yet.

The author-authorized left hand slides 0.402605 m up the shaft, leaving about
29 cm between hands at entry. Its complete contact orientation and all fingers
remain original. The right hand retains its complete p14 contact matrix. Both
hands return to the source contacts at the loop endpoint. Original limb lengths,
scales, mesh/rest assets and wrist/elbow bounds are protected. The solver selects poses
0.05 degrees inside the unchanged hard bounds, correcting B's small half-frame
radial-deviation failures without widening a limit. D retimes the left clavicle
motion with corrections of at most 2 degrees near the source joins, clearing C's added upper-arm
skin contacts without changing the right arm, tool or body motion.

## Source and receipts

The protected source is [p14.blend](../dig_r20/out/key/p14.blend) and its
[key receipt](../../review/dig_motion_r21/protected_baseline_key.json).
Human technique reference is Kay Lousberg's CC0
[Rig_Medium_Tools.glb](../../../reference_workflow/sources/kaykit_tools_1_1/Rig_Medium_Tools.glb),
including the locally inspected `Digging` motion in the retained
[R21 receipt](../dig_motion_r21/reference/research_receipt.json). The fitted donor
tool is diagnostic rather than a creator-authored grasp. The working procedure is
[art/AI_ANIMATION_WORKFLOW.md](../../../AI_ANIMATION_WORKFLOW.md).

Current scene: `out/hoplite_arm_push_r26_d.blend`, 60 fps, 109 native poses.
SHA-256: `cf96ebe7535d0b36eae0f035366579ce01f29df54f8fd1bc663c6b6b1457c555`.
`out/reopened_checks_d.json` passes all 217 full/half-frame checks, including the
fixed body, planned left slide, complete contacts, all fingers, protected assets,
original joint bounds and exact endpoints. `out/native_mesh_d.json` checks all
109 native frames and finds no skin contact identities beyond p14's 8/202/203.
The audited arm/cuirass and arm/shield pairs are entirely clear during push frames
25–71; right/cuirass and both arm/shield pairs are clear throughout. Inherited
source sleeve/skin contacts remain near the endpoints. This is no universal
contact-free claim. Root and independent review covered all 54 D images and hand strips. Numerical and sampled visual checks do not certify human quality
or grant author approval.

## Reproduce

Run from the repository root of a separate reproduction workspace containing the
protected source and recipe; keep captured `out/` evidence read-only. Use PowerShell,
Blender 4.4 as `blender` and the workspace Python as `python`, with a new absolute
validation output path:

```powershell
blender -b art/hoplite/actions/dig_r20/out/key/p14.blend -t 2 --python-exit-code 1 -P art/hoplite/actions/dig_arm_push_r26/build_cycle.py -- --build
$r26NewReport = Join-Path (Get-Location) 'art/hoplite/actions/dig_arm_push_r26/out/reopened_reproduction.json'
blender -b art/hoplite/actions/dig_arm_push_r26/out/hoplite_arm_push_r26_d.blend -t 2 --python-exit-code 1 -P art/hoplite/actions/dig_arm_push_r26/validate_cycle.py -- --out $r26NewReport
blender -b art/hoplite/actions/dig_arm_push_r26/out/hoplite_arm_push_r26_d.blend -t 2 --python-exit-code 1 -P art/hoplite/actions/dig_arm_push_r26/render_review.py -- --recipe-json art/hoplite/actions/dig_arm_push_r26/cycle.json --out art/hoplite/actions/dig_arm_push_r26/out/review_d --views right,front34 --frames 1:105:4 --size 480 --samples 12 --soil-preview --diagnostic-clear-right
python art/hoplite/actions/dig_arm_push_r26/assemble_review.py --input art/hoplite/actions/dig_arm_push_r26/out/review_d --out art/hoplite/actions/dig_arm_push_r26/out/media_d --views right,front34 --width 480 --fps 15
```

Builds write a new candidate in ignored `out/`; the protected p14 source is never
saved. Validation, rendering and assembly leave the scene unchanged. The soil
patch and right-view shield hiding are review-only; the saved scene and equipped
front-three-quarter view retain the shield. Raw evidence stays in `out/` and is
read-only after capture; selected media and matching receipts belong in
`../../review/dig_arm_push_r26/`.
