# Sentinel helmet leather fitting R4

Request: the back of the helmet appears damaged after the standing head correction.

Immutable source: `../stance_r3/Sentinel_Head_Forward_R3.blend`, SHA256
`6c6182e5e32b9b2b467027594e5e79c6a0e2a3e460a37db367e4f854e168b652`.
Static pose: `Sentinel_Standing_Carry_R3_Study`, frame 1.

Allowed operation: inspect and refit the nine existing brown helmet leather panels
to this corrected head/neck and current armor. Their top edges remain attached
to the same helmet rim. Preserve panel count, lengths, thickness and material.
Protected: rigid human-authored Faolan helmet mesh, fit and mount, all body
geometry, rig, pose, fingers, actions, other gear and materials. No sprite export
or game installation. Render-time gear is evaluated through a local adapter;
the shared gear module is unchanged.

Proof must include nonempty selected-region views before editing, matched true
rear/side/full-figure renders and a separately reopened preservation check.
Static fitting is not motion validation. Author review remains pending.

## Result and reproduction

The rigid steel shell was unchanged; the inherited leather was generated in
`Sentinel_Walk`, frame 1, and its lower vertices were bound to the old shoulder
positions. The corrected head exposed curled, compressed ends. Rebuilding the
same nine panels in the actual R3 standing pose removes that buckling. The
length parameters are unchanged, although the newly draped silhouette hangs
lower at the back. Rounded panel ends are resampled, so topology changes from
4922 vertices/4998 faces to 4906 vertices/4990 faces.

`Sentinel_Helmet_Leather_R4.blend` is a separate, dressed static checkpoint.
Its source and candidate hashes are in `manifest.json`. Open it directly;
do not call the shared dressing installer again on this already dressed scene.
All R3 source actions retain their original names and exact curve data.
The installer's altered in-memory actions have separate `GearPreview_R4` names;
they are incidental snapshots, not new animation candidates or approvals.

The unchanged human-authored steel reference is Faolan's **Helmet test**,
CC BY 4.0, documented in `../gear/_source/prepared/faolan_helmet.json` and
`../gear/NOTES.md`. Source model:
https://sketchfab.com/3d-models/helmet-test-eb13368bf9d242bfa869ba8828b5ac8f.
The brown leather panels are procedural additions, not part of that reference.

`selection.json` records 4922 nonempty selected vertices, visually checked in
green true-rear and side views before editing. Matched Cycles/atlas-light
renders use the actual chest/head direction: front 72.2°, side 162.2°, rear
252.2°, rear three-quarter 207.2°. These are local turntable angles, not game
sprite facings. See `out/rear_comparison.png`, `out/side_comparison.png` and
`out/after_whole.png`.

Fresh-reopen `audit.json` passes 12 checks. All other meshes, UVs, weights,
mounts, material slots, rest skeleton, static pose and original action curves
are preserved. Nine closed panel components remain. The outer rim attachment
moves only 0.000122 mm; the inner edge moves up to 0.134 mm because the normal
of the same 3 mm shell changes with the refitted surface. The documented inner
edge fitting tolerance is 0.2 mm. Evaluated leather has zero surface triangle
intersection pairs with the head, chest, both shoulder covers and carried bow
in this single pose. This does not prove containment, self-contact, or motion.

Headless reproduction: `run.ps1 -Extra selection`, `-Extra before`,
`-Script build.py`, `-Script audit.py`, `-Extra after`; then bundled Python
`compose.py`. Only the static model is reviewed. No sprites or installation.

Local process lesson: when head posture changes, evaluate shoulder-bound
helmet leather separately from the rigid helmet. Re-drape on the actual
current assembly rather than trusting an old design-pose bind. Saving a
dressed scene also requires protecting source actions before installers
adjust their preview clips. Copy them before dressing and audit every original
curve after reopening; do not silently serialize the installer's mutations.
