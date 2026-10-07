# Vanguard R102 — sprinting with javelins

The author approved the displayed R101 three-javelin walk: "Good, next?".
The next unresolved native movement block is sprinting with javelins.

Start from the approved complete R92 sprint, scene
`83eed1e2e9a8df758afa9ddfd294ced5f55f33ff1c06c76c58e53947a2b69e17`,
action `Vanguard_R92_Upright_Guarded_Sprint`. The human-authored reference is
Quaternius UAL1 `Sprint_Loop` (CC0), inherited through the R91/R92 source and
donor comparisons. The dated workbench route for R68 sword attacks is not an
authority for this movement. The source manifests and approvals are checked
before building; approved scenes remain immutable.

Preserve the complete body action, original fist/finger poses, geometry and
materials. Equip rigid javelins using the R85 original-hand channels, with the
right shaft centered in the existing fist and both spare channels retained in
the shield hand. Move shafts along their own length only for floor clearance.
The actual drawn sword is hidden and the original sheathed sword is shown.
No new body, hand, joint or anatomy edits. The native guarded rig is not migrated
or changed in this review round.

`build.py` saves three-, two- and one-javelin scenes in a fresh art-work folder.
`verify.py` reopens the worst-case three-javelin scene and checks exact complete
R92 curves/handles, 79 mesh/UV/weight/material-slot hashes, original finger
rotations, rigid hand-relative mounts and ground clearance. Across 81 half-frame
samples, it tests actual shaft surfaces against the named body meshes, sleeves,
helmet, shield and each other. Grasping hand/finger triangles are excluded from
the bare-arm collision target. These are sampled surface tests, not continuous
contact, containment or universal anatomical certification; palm-to-shaft
distances are diagnostics. See `saved_checks.json` for actual coverage.

Reproduce headlessly with `../victory_dig_r70/run.ps1`: run `build.py` against
the frozen R92 scene, then `verify.py` against the saved three-javelin scene.
Run `render.py` separately with each script argument: `front_quarter`, `side`,
`rear_quarter`, `sword_side`. Run `compose.py` with ordinary Python/Pillow.
Set `BYZANTINE_ART_WORK` to a fresh output workspace; the builder refuses to
overwrite scenes. The R101 recipe is adapted to the 41-frame sprint action
and its inherited 60 fps source / 30 fps review cadence, not the longer walk.

Production material review uses the original sprite lighting through Cycles,
20 phases per angle at 512x512. The compositor checks every decoded GIF phase
and duration. Review timing is not verified native game timing.

State: **3D-APPROVED** for the displayed three-javelin complete sprint, author
2026-10-07: "Excellent! Next?"; see `approval.json`. Native migration, sprite export and in-game
acceptance remain separate. Reduced-count scenes are prepared copies, not
separately visually approved complete actions. No installation or game launch.

Saved result: 81 half-frame samples, 79 protected mesh hashes, exact full R92
curves/handles and original fingers, maximum mount matrix error below 0.00000024,
minimum shaft clearance 0.06491 m, zero tested surface intersection frames.
All 80 rendered phases inspected, GIF pixels and durations verified. See
`media_review.json`. Four-angle preview checked; author approved the three displayed views.
