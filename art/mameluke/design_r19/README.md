# Mameluke R19 — natural left elbow

Author direction: the R18 cloth looks good, but the left elbow looks double
jointed; enforce a natural bend. This is one static arm correction. R18 is the
frozen source, with its hash recorded in `manifest.json`.

## Correction and safeguards

The R18 arm had only 10.44 degrees of flexion and inherited a roughly 80-degree
forearm roll at the elbow from the separate Cataphract carry. Copying that lower
arm basis without recalibrating the upper arm did not establish a natural elbow.

R19 sets a complete shoulder/elbow/wrist chain: upper arm down and slightly
outward, forearm forward, about 64.53 degrees of positive elbow flexion, a
25-degree distal forearm turn, and a calibrated neutral wrist. The actual
R16-restored fist supplies the wrist reference; the reversed left-hand bind is
not used as a neutral wrist. Fingers, fist vertices, original bind matrices,
limb lengths, the right arm and sabre remain unchanged.

The existing candidate-only Cataphract `right_arm_guard_r1/controls.py` is
reused with an isolated `MAM_R19_` prefix. Its source hash is recorded. Native
constraints allow elbow flexion on one calibrated axis only, block side bend,
translation and stretch, and limit flexion to 5–130 degrees and distal turn
to +/-50 degrees. These are conservative local authoring bounds, **not a
validated universal human range of motion**. Shoulder and wrist controls are
also bounded; the existing right-arm controls are untouched.

Only weights already assigned to `lowerarm_l` are smoothly split between that
bone and the new distal twist bone. Their sum is preserved per vertex. Twist
starts after the first quarter of the forearm and increases toward the wrist,
so palm rotation no longer twists the elbow itself. No mesh coordinates,
topology, UVs, cloth attributes, normals, textures or materials are edited.

## Repeat and review

Use headless Blender 4.4 via the repository wrapper, one process at a time:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r19/build.py -Tag mameluke_r19_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r19/verify.py -Tag mameluke_r19_verify
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r19/render.py -Tag mameluke_r19_render
```

`probe.py` independently inspects the protected source. `verify.py` reopens
both scenes and checks unchanged mesh/UV/normal/material state, original
binds, unaffected poses, rigid fist shape in the hand frame and weight sums.
It tests actual evaluated native constraints with sideways, backwards,
overfold and stretch requests. A separate conservative chest enclosure audit
uses nonempty evaluated torso, cloth sleeve, bracer and hand selections with
production modifiers enabled; it checks containment and surface distance.
The report is `verified.json`, not a substitute for visible arm review.

Saved verification passed: 113 original meshes keep coordinates, topology,
UVs, custom normals and material assignments; all 85 node materials are
unchanged. The 1,057 rigid fist vertices differ by at most 0.00000055 m in
the hand frame. Actual flexion is 64.5309 degrees; sideways rotation is
blocked and overextension/overfold clamp to 5/130 degrees. The visible sleeve,
bracer and hand remain outside the conservative torso enclosure (minimum
distances approximately 101/45/39 mm). These results cover this static pose.

The existing hand visibility MASK renumbers evaluated vertices. For the
source-indexed fist-shape comparison only, it is temporarily disabled and
restored. Contact checks then run with the actual production modifiers and
visibility; do not compare original vertex indices to a masked evaluation.

`render.py` produces actual-material front, quarter, side, rear, elbow detail
and mounted images. `compose.py` makes the multi-angle/contact comparison
sheets using Pillow; it does not alter textures or the 3D asset. The rejected
R16 wooden shield is hidden **only in unsaved review scenes** so the whole arm
can be assessed. Its saved bone-parented parts follow the corrected hand, but
this is not an approved shield fitting.

The author wants a downloaded Seljuk/Turk shield. We have positively identified
the Seljuk eagle helmet, but not the shield; the filename/link clarification
remains pending. Do not present the current wooden shield or its hold as fixed.

## Scope and next hand-off

Static multi-angle arm correction awaiting author review. No animation,
sprites or game deployment. Do not directly play old deform-bone clips on
this guarded arm: first migrate motion to its controls and review the whole
action. This candidate does not certify shield clearance throughout motion,
nor other units' arm rigs. Keep R18 available as a rollback.

The R18 3D team mask is still `Verified team cloth mask R18`: fixed ivory and
yellow motifs are excluded. All woven/quilt detail, helmet, gold bindings,
horse appearance and other accepted equipment remain the R18 versions.

Process lesson: preserving wrist position and a closed fist is insufficient
evidence for a natural elbow. Inspect and calibrate the upper/lower arm bend
plane together, enforce a one-axis hinge, keep pronation in a separate distal
control, and review the complete equipped arm from several fixed directions.
