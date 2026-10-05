# Lord left overhand correction — R6

2026-10-02. **AUTHOR REJECTED. Do not use as a pose or anatomy reference.**
The palm-facing check passed, but the author found the left arm deformed and
bent the wrong way. R6 raised the elbow to only34mm below the shoulder and
turned the upper arm about82° from down. The old checks did not reject that
shoulder/arm relationship or certify its skin deformation. This is now a
negative case for R7, not a completed correction.

Source: immutable R5 tilted hold, SHA256
`5acec56f53a42be26d27bb5d7407212c9ddbc635aaf0c7a64b282acb5e219ee2`.
Candidate: `Lord_Guard_R6_Left_Overhand.blend`, SHA256
`552ec67a0abfadaaead2f54a014b65bf9b0140a6998e4f4a2d125fecd613ee4c`.
Action `Lord_Guard_R6_Left_Overhand_Pose`, frame96. R4 mace gold remains
author-approved; this pose and the original R5 open grip remain unapproved.

## Scope

Only the left arm chain and its dependent forearm articulation change. The
mace remains exactly at its R5 transform and the left palm remains at the same
haft target; the right arm, body, fingers, raw model/UVs, and materials stay
unchanged. R43/R4/R5 are preserved. No sprite, runtime or game files changed.

The R5 width-axis target offered the left palm from underneath. Reversing that
target while retaining a near-straight wrist requires forearm pronation. R6
uses a separate native `Lord_R6_Left_Distal_Forearm_Rotation` bone and transfers
only existing left forearm weights: a smooth distal transition on skin/cloth,
rigid transfer on the existing metal bracer. Original bone rest frames and
finger local poses are preserved. The wrist does not carry the axial rotation;
the elbow's whole lower-arm frame remains on its native hinge.

The helper's ±90° outer bound is specific to this isolated candidate. A
[published biomechanics review](https://pubmed.ncbi.nlm.nih.gov/28137437/)
distinguishes forearm pronation from wrist bending, and a
[clinical review](https://pmc.ncbi.nlm.nih.gov/articles/PMC2895881/)
reports 90° forearm ranges. These sources do not certify our rig's neutral
frame or this pose. The source donor frame is our measured calibration;
the author must judge the result visually.

Historical action keys remain intact **as data**. The changed left hand parent
requires explicit migration before those old actions are played on R6. This
is a local forearm control, not the complete guarded-limb setup used by other
units and not a claim of full-motion anatomy safety.

## Fresh saved-scene checks

`../verify_left_overhand_r6.py` independently reopens/measures R6 and then reads
R5 for comparison. `pose_checks.json` records:

- All83 raw mesh coordinate/face/UV fingerprints,83 material graphs,11 earlier
  Lord action key sets,65 original bone rest frames, and all non-left-arm local
  joints including the fingers preserved.
- Left forearm rotation84.414° on the separate helper; actual glove long-axis
  bend7.688°; residual wrist axial rotation0.000019°; whole lower-arm off-hinge
  rotation0°. No compensating wrist translation.
- Left palm target error0.000089mm. The measured palm normal changes from R5
  z+0.856 to R6 z−0.795. The complaint-specific palm-face check rejects R5.
- Both bracers/gloves versus body have0 surface-crossing pairs. This does not
  prove containment/contact pressure/all equipment clearance.
- Actual right glove/bracer, mace, chest armor and cape evaluated positions
  match R5 exactly. Transferred weight totals and other groups are preserved.

Original open glove/finger shapes remain unchanged. Closed grasp, shoulder
costume fitting, all-pose clearance, moving cloth, old action migration and game
integration remain unverified. Do not label the Lord game-ready.

## Rejected probe and repeatable lesson

`rejected_helper_axes/` retains the first failed R6 scene, metadata and views.
A new zero-length EditBone was assigned a matrix before its head/tail, leaving
its Y axis vertical rather than along the forearm. A compensating hand matrix
kept the palm target but exposed silver-looking exploded armor and108.69°
residual wrist rotation. The fresh check rejected it. Set head/tail first,
align roll from the original bone, and verify the evaluated helper axis and
zero compensating hand translation. No failed probe was installed.

The first fresh weight check also needed JSON list/tuple normalization; that
was a serialization mismatch, separate from the real anatomical-axis failure.

## Review and reproduction

Actual Cycles16 renders, Standard/None, fixed hoplite-b sprite lights and red
tint on3D team materials. `frames/` contains front, both true sides, back,
three-quarter, a hand close-up and separately labeled hidden-kit diagnostics.
Diagnostic hides are render-only and never saved into the scene. Sheets use
Pillow composition of the renders; no paint or AI image edits.

Run `../run_review.ps1` from the repository root, supplying `-Scene`, `-Script`,
`-Mode`, and `-Tag`: build `../left_overhand_r6.py` from R5 in `build` mode;
audit `../verify_left_overhand_r6.py` on R6; render `../left_overhand_r6.py` in
`probe` mode and `../review_left_overhand_r6.py` in `review` mode. Then run
`compose_review.py` with Python/Pillow. Headless only.

Next: author orientation/arm verdict, then separately calibrate the actual
closed glove grasp before any moving guard or export.
