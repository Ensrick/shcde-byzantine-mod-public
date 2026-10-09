# R130: unobstructed sword and sheath review

Status: **Review renders only; author verdict pending. No export or installation.**

The author requested the sword to be visible in the sheath when carrying javelins,
close sheath views and different sword angles without the shield obstructing them.

The frozen R129 javelin rest already has all eleven supplied sheathed hilt/guard
parts enabled. The sword is not missing; the shield and spare javelins obstructed
it in the earlier cameras. The R129 sword rest shows the drawn sword and empty
sheath. R130 does not change equipment, placement, poses, hands or materials.

The review renderer temporarily hides the shield and left spare javelins, then
renders the hip from front, outer side and rear plus the mouth close-up. Isolated
views hide the body as well to expose the whole sheath/sheathed sword. The drawn
sword has broad-face, oblique, edge and hilt views. These are actual Cycles images
with the same lighting/materials, not painted previews. The right-hand javelin
remains visible in the equipped javelin view. All review visibility changes are
restored; source scenes are never saved over.

`inputs.json` pins the two exact R129 scene hashes. `receipt.json` records eighteen
render hashes, original equipment visibility and preservation of original meshes,
rigs, transforms and source bytes. The first run stopped before rendering because
its assumed object counts were wrong. `inventory.json` establishes the actual
twelve drawn and eighteen sheathed meshes; the corrected render keeps that exact
count guard. The failed log remains in the local review folder.

Reproduce with headless Blender 4.4 and Python/Pillow:

```powershell
& $blender --factory-startup -b -t 2 --python-exit-code 1 --python art/vanguard/spathion_r130/render.py -- --inputs art/vanguard/spathion_r130/inputs.json --out $reviewDir
python art/vanguard/spathion_r130/compose.py $reviewDir art/vanguard/spathion_r130/review
```

Set the executable and output directory explicitly. The input paths may be
relocated without changing the pinned source hashes. No duplicated source scenes
are required. The four committed sheets were opened and inspected locally.

This proves the saved rest-state visibility only. Full-action weapon switching,
suspension contact and death drops remain pending under U-VAN-13. Installed game
sprites remain unchanged.
