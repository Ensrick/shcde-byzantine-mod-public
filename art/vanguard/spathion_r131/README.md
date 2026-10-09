# R131: equipped sheath clearance and on-character review

Status: **PROPOSED correction. Author appearance verdict pending; no export/install.**

Author: "On the character" and "The sword at the angle you showed me in the sheath
is fine, except the guard is clipping with his outfit, you might have to angle it
slightly different to give the guard and pommel more space."

R130's isolated props did not satisfy the requested equipped review. R131 sheets
show only the actual character: drawn hand-held sword from front/side/rear plus
grip detail; sheath at the hip from front/outer side/rear plus mouth detail; sword
in that sheath for the javelin pose. Shield and left spare javelins are hidden only
to expose attachments. The body and right-hand weapon remain visible. No isolated
equipment panel is included.

## Reproduced defect and narrow correction

`clearance.py` loads the exact R129 javelin rest pinned in R130 `inputs.json`.
Evaluated guard/finial/grip/pommel meshes are checked against the current scale
torso/skirt, left upper-arm leather scales and torso lining. BVH surface-pair
counts reproduce the author report: **383** intersecting triangle pairs at the
original mount (guard47, collar16, grip/pommel320). A2cm outward/5degree trial
still intersects26 pairs. The smallest tested clear candidate is **3cm outward
and7degrees**, with **zero** surface intersections on those specified parts.
Larger4cm/8degree and4.5cm/8degree trials also clear, but are not selected.

`fit.py` pivots around the actual sheath mouth. It shifts the assembly toward the
character's left/outside and tilts the upper hilt away from the torso. It moves
only `SPATHION_SHEATHED__mouth_grip_origin`; the original belt mount, body, hands,
drawn sword, sheath/weapon geometry, UVs, materials, rigs and actions are unchanged.
Both empty and occupied sheath states use the same adjusted mount. Native R131
proposals are compressed at the receipt paths; original R129 inputs remain intact.

The renderer reuses R130 source/preservation checks and equipped cameras, removes
all isolation stages and adds equipped drawn-sword close-ups. It checks every
original mesh/rig/transform except the explicitly changed sheath root. Fourteen
render hashes and source/native hashes are in `receipt.json`. Three sheets were
opened and inspected locally. Actual output count is14 (9 sword-rest and5
javelin-rest views), not a complete action bank.

## Reproduce

```powershell
& $blender --factory-startup -b -t 2 --python-exit-code 1 --python art/vanguard/spathion_r131/clearance.py -- --inputs art/vanguard/spathion_r130/inputs.json --out $clearanceReceipt
& $blender --factory-startup -b -t 2 --python-exit-code 1 --python art/vanguard/spathion_r131/render.py -- --inputs art/vanguard/spathion_r130/inputs.json --out $reviewDir
python art/vanguard/spathion_r131/compose.py $reviewDir art/vanguard/spathion_r131/review
```

Use an explicit Blender4.4 executable/output directory. No game or desktop is used.
BVH tests cover the named surfaces in the saved rest pose; they do not certify
future motion, internal enclosed-volume collision, sleeve contacts through all
actions, suspension strap fit or death drops. Those full-action checks and author
review remain open in U-VAN-13. The original unclipped-looking angle was partly
accepted; the original guard/pommel fit was rejected and is not an approval.
