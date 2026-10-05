# Lord combat stance — R10, completed 2026-10-03

Author: "Excellent, now let's see a combat stance." R9's shown lower carry is
accepted; its known armor contacts remain recorded. This is a new **static
equipped stance** for review, not an attack, idle loop or transition.

Preserved source: `../carry_r9/translation/Lord_R9_Lowered_Carry.blend`, SHA256
`d8ce0e59afe9d8c37e8c1439543ad26d75d61900af532ef98e3ba058c24057eb`.
Current review: `close40/Lord_R10_Combat_Stance.blend`, SHA256
`d2977404fe8567c18100c1bd88c9725fa4e87506e1285def56a9a918f2334fef`.

## Stance and source reference

The ankles are 370mm apart, versus approximately 212mm in the accepted carry,
with 145mm fore/aft stagger. Pelvis lowered 25mm; knees flex 26.50/22.50 degrees.
The torso stays upright in its original local pose. Both complete leg chains
are solved without stretch, using the actual human model's rest knee hinge;
the original flat-foot orientation is retained and evaluated soles are seated.
The mace inclination increases from approximately 31 to 40 degrees, with
palms at about 1.18/1.50m. Original fists, fingers, hand scale and 500mm shaft
grip spacing remain intact. Full arms use the frozen R8 native controls.

The human-authored posture reference is Quaternius CC0 UAL1 `Sword_Idle`, frame
16, inspected as a full body in `source_guard.png`. Original asset:
`../../shared_humanoid/assets/UAL1_Standard.glb`, SHA256
`69591853d817488edaa8fd9bf8fc1d821eaeaf789f8627b3cd23b41c4ed67997`;
license/provenance: `../../shared_humanoid/ANIMATIONS.md` and
`../../shared_humanoid/assets/LICENSE_AnimationLibrary.txt`. The source crouches
deeply. Our stance uses shallower knee flexion and upright torso for this
armored, two-handed mace holder. This is target-based static posing informed by
that reference, **not a copied or retargeted full-body motion clip**.

The frozen donor skirt and settled cape have no skinning. Their original mesh
is shifted down 25mm with the body, recorded in `dependent_static_objects`.
No cloth simulation or animation safety is claimed for that rigid shift.

## Fresh saved checks and remaining limits

`close40/verification.json` reopens the exact candidate. Coverage: 83 original
mesh/UV/weight hashes, 83 material graphs and 14 original Lord actions; all
protected nonleg/nonarm local poses, including original fingers, unchanged.
Each hand has 1018 pure hand/digit vertices. Rigid native fist shape differs
by less than 0.001mm; palm errors are 0.0034/0.0029mm, actual wrist deflection
1.41/2.72 degrees, with about 92/97mm wrist-to-shaft-axis clearance. All five
digits have nearby shaft surface. The existing broad haft still overlaps closed
fingertips; proximity does not certify zero intersection or full enclosure.

Both knees retain the positive rest-calibrated hinge, with zero reported whole
calf orientation residual and bone-length errors below 0.001mm. Each boot has
65 downward sole triangles and 29 heel triangles. Soles/heels meet the -4mm
ground within 0.001mm; heel lateral slope is -0.17/+0.20 degrees. This does not
measure physical pressure or certify balance during motion.

Selected mace/chest/skirt/body/legs/cape crossings are zero. Right-bracer/chest
crossings decrease 203→134 but remain; right-bracer/base-body pairs increase
25→53. Shoulder-sleeve/chest pairs are left 122→217 and right 388→166. These
are triangle-pair counts, not visible area or penetration depth. Sleeve/armor
seating remains unfinished and is exposed in the uncloaked arm diagnostic.
No garment surfaces are hidden to obtain a claimed equipment-clearance pass.

Status: combat stance author review pending. No new motion, old-action
migration, sprite generation, runtime installation, desktop control or game
launch. The carry checkpoint, original fists and all existing model materials
remain preserved. Subsequent motion requires its own source, continuity,
intermediate geometry and cloth checks.

## Review and repeatability

`close40/combat_angles.png` shows front, quarter and true side;
`carry_to_combat.png` compares matched approved-carry/combat front views.
Raw `frames/` also includes opposite side, rear, hands and an uncloaked
shoulder-to-hand diagnostic. All use Cycles, Standard/None, fixed Hoplite sprite
lights and actual team materials. PNG layouts add only labels; 3D pixels are
unmodified. Source/body/candidate/recipe/render/check hashes are separate.

Run each step from the repository root, with Blender 4.4 and Python/NumPy/Pillow:

```powershell
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/carry_r9/translation/Lord_R9_Lowered_Carry.blend -Script art/lord/animation_review/combat_r10/inspect_source.py -Mode inspect -Tag lord_r10_source
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/carry_r9/translation/Lord_R9_Lowered_Carry.blend -Script art/lord/animation_review/combat_r10/prepare_body.py -Mode prepare -Tag lord_r10_body
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/combat_r10/Lord_R10_Combat_Body.blend -Script art/lord/animation_review/combat_r10/prepare_targets.py -Mode prepare -Tag lord_r10_targets
python art/lord/animation_review/combat_r10/fit.py close40
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/combat_r10/Lord_R10_Combat_Body.blend -Script art/lord/animation_review/combat_r10/build.py -Mode close40 -Tag lord_r10_build
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/combat_r10/close40/Lord_R10_Combat_Stance.blend -Script art/lord/animation_review/combat_r10/verify.py -Mode close40 -Tag lord_r10_verify
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/carry_r9/translation/Lord_R9_Lowered_Carry.blend -Script art/lord/animation_review/combat_r10/render.py -Mode before -Tag lord_r10_before
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/combat_r10/close40/Lord_R10_Combat_Stance.blend -Script art/lord/animation_review/combat_r10/render.py -Mode close40 -Tag lord_r10_render
python art/lord/animation_review/combat_r10/compose.py close40
```

The earlier farther-forward 40/45/50-degree targets failed intact source-arm
limits/grasp gates, with right palm errors 24–56mm. No scene built from them;
neither bounds nor fingers were changed to force those targets. Closer 32/35/40
degree targets fit; 40 degrees is the first selected combat review. Other fits
are diagnostics, not separately verified or author-approved alternatives.

Process lesson: identify static unskinned garments before moving the body. A
correct skeleton can leave a skirt/cape floating in the previous pose. Explicitly
record any static rigid follow transform, retain original geometry, and inspect
contacts. For feet, keep lowest-point, heel support and lateral slope as separate
nonempty checks. This is implemented for this static stance, not a general cloth
or balance solver.
