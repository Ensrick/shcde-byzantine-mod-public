# Sword and sheath together on the Icon Bearer

The author says the isolated sheath views are excellent but requires **both the
sword and sheath on the model itself from multiple close angles before approval
for the new game render**. This package reviews the same R3 geometry; it does
not introduce another sword size, sheath position, hand pose or outfit edit.

The drawn sword is in the right palm. The supplied matching empty sheath is
on the left hip, joined to the belt by the fitted R2 leather bridge. The old
sword/sheath remain hidden transform parents, as in the R3 source. Their
visibility is not toggled for any of these views. The full cloak, sleeves,
banner and body remain visible, including their real occlusion in rear views.

`equipped_front_sides.png` shows the front and three-quarter/profile views.
`equipped_back_sides.png` adds the opposite profile and three rear views.
`equipped_attachment_closeups.png` shows the palm/guard/blade base and the
sheath mouth, hanger, rings and belt connection. Every component image is
also retained independently at 800 x 1050 pixels.

The review uses frozen R3 from `../CURRENT.json` at frame 265. The camera moves
around the actual unit; the unit and equipment never move for inspection.
Saved Cycles scene lights and metallic/material flags are retained. Temporary
red-team materials use the established .94 mask and .374 cloth scale used by
the earlier fitted-weapon review. This is a 3D palette approximation, not a
new in-game color acceptance. Neither the source scene nor the shared sword
asset is saved or overwritten.

From the repository root, reproduce with your local Blender executable:

```powershell
& $blenderExe --background -t 2 --factory-startup --python-exit-code 1 --python art/icon_bearer/review/spathion_fit_r1/render_on_model_r3.py -- --source $r3Scene
py -3.13 -X utf8 -B art/icon_bearer/review/spathion_fit_r1/compose_on_model_r3.py
```

`--source` is optional when the local path in `CURRENT.json` resolves. Use
`--out` to choose a new review directory; existing component PNGs are never
overwritten. `--first` renders only the front proof into a separate output
directory. The composer requires the complete ten-view receipt.

The receipt verifies all mesh/UV/shape-key and action data, rig rest/pose,
non-camera object basis transforms, object render visibility and source bytes
before/after this static review. Whole-action clearance, cloth around the new
gear, draw/drop visibility and native sprite/game behavior remain pending.
**State: 3D-APPROVED equipped fit, 2026-10-09.** After these on-model views, the
author says: “Good good!, approved”. See `../APPROVAL.json` for the frozen scene
and review commits. The original receipt retains its pre-verdict state. Whole
action/cloth/visibility integration still precedes the new sprite render.
