# Standing guard: first layout, R3

2026-10-02. **Author review pending; grip and sleeve fit unfinished.**

The author requested beginning one Lord animation and reviewing it bit by bit.
This candidate establishes a starting standing-guard layout. It is a held pose
at review frame96, not a breathing animation, and is not wired into the game.
Its eventual native destination is the held armed-walk phase5, after approval.

## Contract and preservation

Source: `../../model_edits/r43/Lord_Model_R43_Deep_Woven_Draped_Cape.blend`, SHA256
`ca5bd0e3cba0136402cc39e28047a180353ebfda1c5d2f98ef9bae403045ef90`.
That file is untouched. The accepted model's A-pose is a preservation checkpoint,
not a motion-quality benchmark.

Allowed in this candidate: complete right/left arm chains for the initial hold,
existing mace placement, and dependent arm fitting/bind corrections. Keep the
body proportions, torso/leg/head pose, materials, original geometry/UVs/weights,
original finger local poses and existing Lord actions. No cloth resimulation,
new animation set, sprite export, installation or desktop interaction.

Current pose: planted upright body, mace vertical in front, upper right hand and
lower left hand. Hand placement and the weapon orientation are proposals for
author direction; their measured socket positions do not prove an actual grip.

## Findings and correction

- R1's apparent A-pose fittings separated badly when the arms bent. Rejected
  local probe images remain under `../guard_r1`; do not use that pose as a reference.
- Imported gloves had the height correction baked into their neutral bind,
  while the body applies height after skinning. Some bracer/sleeve fits were also
  fixed offsets applied after deformation. An A-pose fit did not certify motion.
- R2 corrected gloves/bracers but exposed the remaining sleeve offsets.
- R3 preserves the static fitted surface and instead applies that fit in bind
  space, with the body's height map after skinning. Gloves, bracers and native
  arms retain their raw coordinates and weights. The subdivision/thickness
  sleeves use derived copies of their actual evaluated surface and interpolated
  weights; their original objects/stacks remain intact, hidden in this candidate.
  Covered original hand faces stay hidden by the existing mask.

All seven bindings reproduce their source A-pose surfaces within 0.002 mm. This
only establishes static preservation at that pose. Current arm bending still
needs sleeve/armor clearance and joint-profile refinement. The fingers remain
open, and the shaft crosses the glove surfaces; **do not mark grasp as passed**.

## Evidence and remaining issues

`manifest.json` records source/candidate hashes, proposed palm markers, actual
nonempty glove regions, arm placement, original mesh/material/action fingerprints,
and binding corrections. `audit.json` is a fresh-reopen check. It verifies 81
original mesh fingerprints, 83 material graphs, nine original Lord actions,
unchanged original finger locals, finite transforms and unchanged arm lengths in
rig space. These are preservation checks, not visual approval.

The visible torso's existing mask changes evaluated vertex count (2299 to2114)
in the new pose; its per-index surface preservation is **not certified**. The
lower left bracer intersects the torso in this trial (328 surface-crossing
pairs). Neither those crossings nor glove/shaft contacts are waived as a pass.
The cloak/sleeve surface-crossing probe found zero pairs, which is narrower than
complete collision/containment checking. Cloak and armor skirt remain static.

Actual Cycles render views (Standard/None, shared hoplite-b lights, team tint on
3D materials): `frames/{front,quarter,right,left,back,hands}.png`.
No rendered animation/GIF exists for this held-pose step. No sprite export.

Next: author's stance/mace direction, then one specific arm/fitting correction
and a fresh multi-angle review. Do not expand to walks or attacks yet.

## Reproduce headlessly

From repository root, using Blender4.4 via the existing hidden launcher:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/lord/model_edits/r43/Lord_Model_R43_Deep_Woven_Draped_Cape.blend -Script art/lord/animation_review/build_guard_r3.py -ScriptArgs build -Tag lord-guard-r3-build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/lord/animation_review/guard_r3/Lord_Guard_R3_Layout.blend -Script art/lord/animation_review/build_guard_r3.py -ScriptArgs audit -Tag lord-guard-r3-audit
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/lord/animation_review/guard_r3/Lord_Guard_R3_Layout.blend -Script art/lord/animation_review/build_guard_r3.py -ScriptArgs render -Tag lord-guard-r3-render
```

The fitting helper is `../guard_attachment_bindings.py`. Original donor glove
asset/licence attribution remains in the repository's CREDITS. Do not distribute
the private blend/third-party sources through a Git commit without checking the
repository's asset policy. This review does not alter that policy.
