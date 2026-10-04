# R9 — sabre facing correction

Author: “Great, the scimitar is backwards in his hand.” R8 is the frozen source.
Only reverse the weapon's facing in its existing grip. Keep the armor, helmet,
collar removal, sash, horse, shield, all body/finger meshes and both rig poses.

The downloaded weapon's long axis is local +X; its blade lies in X/Z and
thickness is Y. Turn the complete rigid weapon 180 degrees around +X through
its recorded handle center `(-0.064, 0, -0.004)`, retaining its native `hand_r`
bone parent. Do not rotate around the import origin at the guard, displace the
hand, modify fingers or refit the arm. The original weapon is hidden and retained.

`build_review.py` runs headlessly through `art/varangian/gear/run_blender.ps1`.
It checks grip drift below 0.001 mm, unchanged long-axis direction and reversed
blade-side direction. The weapon shares its original mesh, UVs and materials.
All original world transforms, mesh/topology/UV fingerprints and both rig poses
are checked before and after save/reopen. These checks establish a rigid facing
change, not a repaired inherited hand or complete-action clearance.

Actual Cycles renders show matched before/after front, the weapon-side profile
and a quarter view. `compose.py` verifies the scene/media receipt and builds the
review sheets. `backup.py` saves the candidate plus frozen R8 scene in Downloads
and verifies ZIP CRCs. Original sabre provenance/licence stays recorded in
`design_r2/source_receipt.json`; neither texture nor attribution is changed.

Editable candidate: `_work/Mameluke_Sabre_Facing_R9.blend`. Static author review
pending; no actions, sprites or game deployment. The separate inherited hand
repair and downloaded shield/Fantasy donor fitting requests remain pending.
