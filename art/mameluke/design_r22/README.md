# Mameluke R22 — pointed, upturned boot toes

Author request: make the boots more Arabic, with a pointed/curled tip. This
is a stylized footwear correction, not a claim of a specific historical boot
type. Frozen source is R21, with its accepted trouser palette retained.

## Actual geometry and bounded shape change

The visible footwear is part of
`Cataphract_Varangian_Bracers_Greaves_Boots_R2`. Its actual shoe and sole
components are 18/20 left and 66/68 right in the connected-region probe.
They are verified by foot/ball skin weights and the source ball bone's -Y
forward direction. The red `toe_region_proof.png` shows the nonempty
176-vertex allowed forefoot region before editing; it is not a material change.
Heel components, ankle cuffs, greaves, buckles and stirrups are excluded.

The existing toe surfaces are smoothly tapered, extended 58 mm and lifted
30 mm at the tip. The last tip width is 28% of its source width; a cubic
profile starts at source Y=-0.070 m and reaches the original foremost point.
Only 126 vertices are edited, within the larger proved forefoot region. The
initial -0.035 m start increased existing stirrup crossings from 83 to 91
triangle pairs and was rejected. `fit_stirrup.py` auditions six bounded
starts on the actual assembly; -0.070 m is the earliest tested start that
preserves the existing 83 pairs and keeps zero shoe/horse/barding crossings.
The inherited stirrup contacts are not claimed as fixed by this toe edit.
Both leather shoe and sole follow the same field. No extra floating cap or
disconnected curl is added, and no new polygons are needed. UVs and weights
remain source; original material/texture/gold detail is retained. Changed
custom normals use the inverse-transpose of the shape field's local Jacobian.
Heels, ankle seats and all bone poses/transforms remain unchanged.

The initial normal roundtrip shifted unrelated armor shading by about 0.01
in normal-vector distance and was rejected. The final builder restores exact
source `custom_normal` INT16_2D codes outside the adjoining toe vertex fans;
the verifier checks these codes and the resulting outside normals separately.
Do not loosen the protection threshold to hide whole-mesh re-encoding drift.

`probe.py` records source/hash, bone frames and connected shoe regions;
`proof.py` makes only an unsaved selection review. `build.py` records exact
edited IDs, field parameters and new packed-scene SHA in `manifest.json`.
`verify.py` reopens source and candidate and checks untouched geometry,
weights, UVs, materials, pose/rest, native arm controls and toe triangle
quality. Actual equipped toe surfaces are compared against stirrups, horse
body and front barding; contact comparisons are static and do not certify
all mounted actions. Source contacts must not be silently presented as fixed.

Final saved checks pass: 126 edited toe vertices; all 112 other mesh/UV/weight
fingerprints preserved; source topology, skin, UVs, all 85 shader graphs, both
rig poses/rests and 126 transforms unchanged. Outside toe-fan normal difference
is exactly zero. The 242 edited-region triangles retain a minimum source area
ratio of 0.745. On that smaller final region, stirrup intersections remain
44 before/44 after, with zero horse/body/barding crossings. The full-shoe
83-pair fit audit above uses a larger selection, so its counts differ.

## Scene storage and reproduction

C: ran short of space during this round. The packed scene was moved without
changing its hash to:

`D:/CodexArt/shcde-mameluke-design/design_r22/Mameluke_Pointed_Upturned_Boots_R22.blend`

The absolute current path and SHA are in `manifest.json`; review, recipes and
verification stay in this Git checkout. `build.py` keeps the existing D: store,
or creates it if C: has less than 512 MiB free. Previous C: scenes and Downloads backups were preserved. A
verified R22 zip is to be stored beside the D: scene; use `backup_receipt.json`
for its actual path/hash after completion. This new binary is not duplicated
into Git while C: lacks room; the local scene and verified archive are the
recoverable asset.

Run headless Blender through the repository wrapper, one process at a time:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r22/probe.py -Tag mameluke_r22_probe
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r22/proof.py -Tag mameluke_r22_proof
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r22/build.py -Tag mameluke_r22_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r22/verify.py -Tag mameluke_r22_verify
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/mameluke/design_r22/render.py -Tag mameluke_r22_render
```

Actual Cycles reviews use production hoplite-b lighting: matched before/after
quarter close-ups, front/side/rear boot angles and full mounted view. The
rejected shield is hidden only in unsaved review scenes. Source R21 remains
the rollback. Static boot shape is pending author review; no new animations,
sprites or deployment. The correct shield and five solid horse coats remain
queued separately.
