# Lord lower carry — R9, 2026-10-02

Author: "Let's lower his mace and hands less like he's presenting it, more like
he's carrying." The preceding acceptance applies to R8's restored native fists,
not to complete animation, equipment clearance or game readiness.

Current static review: `translation/Lord_R9_Lowered_Carry.blend`, SHA256
`d8ce0e59afe9d8c37e8c1439543ad26d75d61900af532ef98e3ba058c24057eb`.
Immutable source: `../fists_r8/aligned/Lord_R8_Closed_Fist_Grip.blend`, SHA256
`7c53d430828521041c81312f7d297670f856e8a294773bf0a8eead2360ad7951`.
R43 model, R4 muted mace gold and R7/R8 controls remain unchanged.

## Visible correction and checked coverage

The whole mace and both grasp targets are lowered 240mm. Its approximately
31-degree inclination, geometry, scale, muted gold and 500mm grip spacing remain
unchanged. Both complete arms are refitted through the original bounded native
controllers; the upper-grip arm hangs nearer the side rather than projecting
forward. Original fingers are not opened, resized, twisted or reshaped.

Fresh reopening checks 83 original mesh/UV/weight fingerprints, 83 material
graphs, all 13 original actions, all protected non-arm poses and the 1018 pure
native fist vertices on each hand. Rigid fist-shape errors are below 0.001mm;
target palm errors are 0.73/0.43mm. Both native elbow/body profiles pass and actual
wrist deflection is approximately 7 degrees. Selected mace/chest/skirt/body/leg
surface crossing counts are zero. Fixed outfit, cloak, legs and helmet surfaces
remain exactly unchanged. This verifies the single saved pose, not motion.

**Remaining fit:** selected right-bracer/chest triangle crossings increase from
80 in R8 to 203 in the lower hold; right-bracer/base-body crossings decrease from
28 to 25. These are surface-pair counts, not penetration depth or visible pixels.
The uncloaked shoulder-to-hand diagnostic is included rather than concealing
this equipment overlap. Original closed fingertips also overlap the existing
48–62mm-wide haft. Five-digit proximity and wrist clearance do not establish
full enclosure or zero intersection. Armor seating remains a separate review.

Actual Cycles renders use fixed Hoplite sprite lights, Standard/None and the
existing model team tint. `translation/before_after.png` compares matched front
and true-side views against R8; `angles.png` adds the opposite side and quarter.
`frames/hands.png`, `arm_front.png` and `arm_side.png` inspect hands and complete
chains. Only the cloak is hidden in the latter two diagnostic renders, without
resaving the model. `render.json`, `diagnostic_render.json`, `verification.json`
and `review.json` identify exact input/output hashes. Layout labels are the only
2D additions; the 3D pixels are not painted or generated.

Status: author accepted the shown lower carry ("Excellent"), then requested a
separate combat stance. Armor seating remains unfinished. No idle motion,
action migration, sprites, native
facings, runtime installation, game launch or desktop control in this pass.

## Reproduce the selected pose

Run from the repository root, with Blender 4.4 and Python/NumPy/Pillow. The
`run_review.ps1` wrapper uses hidden, headless Blender with two CPU threads.

```powershell
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/fists_r8/aligned/Lord_R8_Closed_Fist_Grip.blend -Script art/lord/animation_review/carry_r9/prepare.py -Mode prepare -Tag lord_r9_targets
python art/lord/animation_review/carry_r9/fit.py translation
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/fists_r8/aligned/Lord_R8_Closed_Fist_Grip.blend -Script art/lord/animation_review/carry_r9/build.py -Mode translation -Tag lord_r9_build
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/carry_r9/translation/Lord_R9_Lowered_Carry.blend -Script art/lord/animation_review/carry_r9/verify.py -Mode translation -Tag lord_r9_verify
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/fists_r8/aligned/Lord_R8_Closed_Fist_Grip.blend -Script art/lord/animation_review/carry_r9/render.py -Mode before -Tag lord_r9_before
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/carry_r9/translation/Lord_R9_Lowered_Carry.blend -Script art/lord/animation_review/carry_r9/render.py -Mode translation -Tag lord_r9_render
pwsh -NoProfile -File art/lord/animation_review/run_review.ps1 -Scene art/lord/animation_review/carry_r9/translation/Lord_R9_Lowered_Carry.blend -Script art/lord/animation_review/carry_r9/render_diagnostic.py -Mode translation -Tag lord_r9_unobstructed
python art/lord/animation_review/carry_r9/compose.py translation
```

`prepare.py` measures the actual source palms in evaluated world coordinates,
rigidly transports their registration with the mace, then converts through the
Lord height correction back into rig coordinates. Do not substitute raw wrist
tips or a guessed fist cavity. Frozen R8 FK and control modules are reused
without widening their bounds. Builder and fresh verification compare both bone
matrices and actual hand surfaces; matching targets alone is insufficient.
The human-authored body/fists are Quaternius' CC0 Male Peasant. This static
correction uses no animation donor and does not establish a motion recipe.

## Retained internal probes and failures

- `waist/`: 17-degree hold failed the declared 5-degree shaft-axis target gate;
  no scene built. Neither fingers nor joint bounds were changed to force it.
- `forward_clear/`: moving the complete lower grasp another 30mm forward failed
  the left-hand axis gate (8.08 degrees); no scene built.
- `outward_clear/`: 25mm lateral grasp shift fits, but increases selected
  bracer/chest crossings to 228; not selected. Source-grip fit scores alone did
  not predict better armor seating.
- `outward_forward/`: fitted 25mm lateral/6mm forward target only; no scene or
  contact certificate. It is not the review candidate.
- `body_clear/`: tightened right-elbow outward search guide to 85mm, preserving
  native bounds; failed shaft-axis gate (9.63 degrees). No scene built.
- Initial fresh verification used exact equality for a float matrix after
  Blender saved/recomposed it. The observed error was 1.79e-7. The corrected
  explicit 2e-6 comparison records that error; it does not permit new posing.
- The diagnostic loader initially recorded its imported renderer's hash.
  The loader now restores its own script identity, and diagnostic renders were
  regenerated with the corrected receipt before review delivery.

Do not promote any failed probe, infer garment clearance from valid joint limits
or alter the accepted native fists to accommodate existing costume dimensions.
