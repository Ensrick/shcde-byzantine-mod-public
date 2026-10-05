# Lord upright combat stance — R11, 2026-10-03

Author asks for a more vertical mace, broader stance and a body set up to turn
the hips and shoulders into a strike. This is one static equipped review.
No attack, idle loop, cloth bake, sprites or game installation is included.

Current candidate: `ready58a/Lord_R11_Combat_Stance.blend`, SHA256
`6875b5c7c6ab2f9fb87f10252a8c4fafa349533978213c5fe51b9c41091b023d`.
R10 is preserved at `../combat_r10/close40/Lord_R10_Combat_Stance.blend`, SHA256
`d2977404fe8567c18100c1bd88c9725fa4e87506e1285def56a9a918f2334fef`.
The original asset/finger preservation source remains R9 lower carry, SHA256
`d8ce0e59afe9d8c37e8c1439543ad26d75d61900af532ef98e3ba058c24057eb`.
Body intermediate SHA256:
`637c682404e9766ecce12f9ad17b1873ccac5eca7fc5ba4e83e35c2f838cbc37`.

## Visible change and source reference

Mace inclination is 58 degrees above horizontal, versus R10's 40. Ankles are
450mm apart, versus 370mm, with 205mm fore/aft stagger. Both complete legs use
the original rest-calibrated positive knee hinge: 30.73/26.70 degrees flexion.
Pelvis is 40mm below the original carry, versus R10's 25mm. The hips turn 8
degrees toward the striking side; two spine segments contribute 4 degrees each,
giving the chest a total 16-degree turn. Head orientation remains unchanged.
This describes a primed pose; it does not establish a working turning animation.

Human-authored posture reference remains Quaternius CC0 UAL1 `Sword_Idle`, frame
16, inspected in `../combat_r10/source_guard.png`. Original asset:
`../../../shared_humanoid/assets/UAL1_Standard.glb`, SHA256
`69591853d817488edaa8fd9bf8fc1d821eaeaf789f8627b3cd23b41c4ed67997`.
License and clip inventory are in `../../../shared_humanoid/ANIMATIONS.md` and
`../../../shared_humanoid/assets/LICENSE_AnimationLibrary.txt`. This is a bounded
target-based static correction informed by that source, not a copied motion
clip or evidence of a general automatic animation solution.

Native R8 arm controls and bounds are unchanged. Both fists keep their original
finger geometry/local poses, scale and 500mm shaft registration. The frozen
unskinned skirt follows the actual pelvis transform; the settled cape follows
the chest transform rigidly. Their vertices remain unchanged. These recorded
static follows are not newly simulated cloth or animation-safe bindings.

## Fresh saved-scene checks and limits

`ready58a/verification.json` reopens the exact candidate and checks:

- 83 original mesh/UV/weight hashes, 83 material graphs, 14 original Lord actions,
  protected nonbody/nonarm local poses and original fingers remain unchanged.
- 1018 pure hand/digit vertices per fist match their source rigid transport to
  less than 0.001mm. Palm errors are 0.296/0.437mm; actual wrist-to-forearm bend
  is 7.02/7.01 degrees under the original 8-degree profile. Actual shaft-channel
  errors are 2.10/4.38 degrees. Wrist-to-shaft-axis distances are 91/95mm.
- All five digit selections are nonempty and touch nearby shaft surface within
  0.58mm. Existing broad-haft fingertip overlaps remain, up to about 19mm signed
  penetration; proximity is not a zero-intersection or full-enclosure claim.
- Recorded pelvis/chest matrices match exactly; measured turns are 8/16 degrees.
  Head orientation residual is zero. Knee hinges have zero reported off-hinge
  rotation, bone-length errors below 0.001mm and ankle targets below 0.001mm.
- Each boot has 65 downward sole and 29 heel triangles; sole/heel ground gaps
  are below 0.001mm. Lateral heel slopes are +0.079/-0.033 degrees. These are
  geometric support tests, not pressure, center-of-mass or motion-balance tests.
- Selected mace crossings with chest, skirt, body, legs and cape are zero.

Equipment fitting remains incomplete. Right bracer/chest has 152 triangle pairs
(R10: 134), right bracer/base-body 69 (R10: 53). Shoulder-sleeve/chest has 143
left and 213 right pairs (R10: 217/166); sleeve/base-body has 419/197 (R10:
363/163). Counts are surface pairs, not visible area or penetration depth.
No surfaces are hidden to claim an equipped clearance pass. The uncloaked arm
diagnostic exposes the actual chains. Author pose review is pending.

## Review and reproduce

`ready58a/combat_angles.png`: front, quarter and true side.
`ready58a/combat_comparison.png`: matched R10/R11 front views.
Raw `frames/` adds opposite side, rear, hands and the uncloaked diagnostic.
All are actual Cycles renders with fixed Hoplite sprite lights, Standard/None,
original material graphs and team tint. Composition adds labels/layout only.
No generated image editing, repainting or material changes occurred.

From the repository root, use Blender 4.4 through `run_review.ps1` and Python
with NumPy/Pillow:

```powershell
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/carry_r9/translation/Lord_R9_Lowered_Carry.blend -Script art/lord/animation_review/combat_r11/prepare_body.py -Mode prepare -Tag lord_r11_body
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/combat_r11/Lord_R11_Combat_Body.blend -Script art/lord/animation_review/combat_r11/refine_targets.py -Mode prepare -Tag lord_r11_refine
python art/lord/animation_review/combat_r11/fit.py ready58a
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/combat_r11/Lord_R11_Combat_Body.blend -Script art/lord/animation_review/combat_r11/build.py -Mode ready58a -Tag lord_r11_build
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/combat_r11/ready58a/Lord_R11_Combat_Stance.blend -Script art/lord/animation_review/combat_r11/verify.py -Mode ready58a -Tag lord_r11_final_verify
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/combat_r10/close40/Lord_R10_Combat_Stance.blend -Script art/lord/animation_review/combat_r11/render.py -Mode before -Tag lord_r11_before
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/combat_r11/ready58a/Lord_R11_Combat_Stance.blend -Script art/lord/animation_review/combat_r11/render.py -Mode ready58a -Tag lord_r11_render
python art/lord/animation_review/combat_r11/compose.py ready58a
```

Initial upright55/60 and intermediate ready55/60/58 targets failed unchanged
grip gates and remain diagnostic JSON only. Closer ready55a/55b targets also fit,
but are not separately built, checked or rendered. The selected ready58a brings
the weapon toward the striking-side shoulder without widening native bounds.

Process lesson implemented here: when turning the chest, recompute the fitter's
body-relative direction frame and fixed clavicle matrices from the actual posed
rig. Original world-axis data can misclassify elbow positions. Separately carry
unskinned skirt/cape transforms, then check their actual equipped contacts.
Neither safeguard certifies anatomical appearance or a complete moving outfit.
