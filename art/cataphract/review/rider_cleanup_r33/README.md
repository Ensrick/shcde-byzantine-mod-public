# Cataphract shield hand, neckline and helmet — R33

**Author rejected the hand repair:** "Great, now I see the hand is still broken."
Restoring mask coverage and resetting digit bases did not fix its visible shape.
Do not ship or reuse the R33 hand as a validated grip. The identity-basis pose is
not evidence of a correct native fist; compare the actual original CC0 asset and
equipped deformation. R34 isolates that diagnosis while retaining the R33 neck
and helmet edits. Earlier descriptions below record the unsuccessful attempt.

Author request, 2026-10-03: fix the warped hand hidden by the shield, remove the
funny neck piece, and bring the helmet texture/material closer to the armor.
This is a separate static model candidate, pending author review. No sprites,
deployment, desktop interaction or Mameluke worktree edits.

Frozen source: R25 mounted assembly, SHA-256
`f3a37a9d3377637f0960d95695b9b2445faaa260d120ded4e43806f63d10f54f`.
The final mounted candidate appends the accepted R31 Chi Rho shield library,
without changing its geometry, materials, grip or transform.

## Repair and proof

- Shield-side glove: `Cataphract_Varangian_Gloved_Hands_R2`. Its inherited
  `Varangian_Armour_Shown_Only` MASK omitted surface vertices at the wrist/palm.
  Restore eligibility for the left lower-arm/hand/finger-weighted region; 518
  mask entries are restored. Original vertex coordinates, topology, UVs and
  every skeletal skin weight remain unchanged. Do not disable the whole mask,
  which would reveal unrelated covered arm geometry.
- The mesh already has a shaped fist. Remove the additional inherited left
  digit offsets as a whole by restoring native identity bases. Do not sculpt,
  stretch or individually re-angle fingers. Shoulder, elbow, wrist, palm,
  right hand and all other joint bases remain unchanged. The mask-only and
  native-fist diagnostic renders record these as separate operations.
- Hide `Byzantine_Mail_Gorget`, the old 68-vertex rectangular bib. Retain the
  fitted padded neck coverage and helmet skirt, visible in front/quarter views.
  Preserve `Byzantine_Mail_Front_Slit_Liner` beneath the lower outfit skirt.
- Copy the helmet's two local materials into R33 variants. Preserve native UV
  albedo and normal maps; add darker worn-steel color modulation, varied
  roughness and very subtle surface bump. Geometry, helmet seating, plume,
  armor maps and team-color assignments are unchanged. The armor itself is
  not recolored. This is a closer steel finish, not a UV transplant of the
  torso's leather/plate/gold atlas onto the helmet.

Review the actual hand with **both board and decorative paint hidden**; hiding
only the shield object left floating decoration in the R32 diagnostic. R33
also shows the shoulder-to-hand chain and the normal mounted assembly. Neither
shield coverage nor a preserved source hash proves anatomical quality.

## Reproduce

From the repository root, using headless Blender 4.4:

```powershell
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/rider_cleanup_r33/probe.py -Tag cat_r33_probe
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/rider_cleanup_r33/build.py -Tag cat_r33_build
& art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/rider_cleanup_r33/verify_review.py -Tag cat_r33_review
```

`receipt.json` records changes and source/candidate hashes. `verified.json`
records the independent reopen checks and mounted candidate hash. Saved scenes
are local reproducible `_work` assets, excluded from Git; the scripts and proofs
are tracked. Use production hoplite-b Cycles lighting, unchanged frame/camera
for comparisons. Review the native-size material proof as well as close-ups.

## Scope and next consumer

Static appearance is reviewable; full action clearance and game acceptance are
not tested or claimed. A later animation builder must retain the repaired mask
and native closed-hand digit bases rather than reintroducing old finger curls.
Inspect its actual visible glove and shield grip throughout the complete motion.

The Mameluke copied the same defective rider (R32 identity audit). Its owner can
apply these small source-level repairs to their local assembly while preserving
their separate armor, helmet and saber work. Do not copy the whole R33 scene
over the Mameluke. No changes have been made to that other worktree.

Process lesson: audit actual MASK eligibility and native digit pose separately
before deforming a supposedly broken hand. Geometry preservation alone did not
detect this inherited defect. Save-pruned unused old helmet materials are not a
change to armor shading; verify retained materials and visible slots separately.
