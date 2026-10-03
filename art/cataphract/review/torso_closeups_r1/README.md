# Cataphract armor close-ups

Camera-only close-ups of the saved Varangian torso/native-cloak candidate at
commit 2c49761. No model, pose, material, source scene or game file changes.
Individual images retain their full 1200 × 1200 rendered pixels; labels are
outside the render. These are fresh Cycles renders, not enlarged sprite pixels
or AI images. Sprite lighting and team tint are retained, with 32 samples.

- [Front: chest, shoulders and belt](cataphract_chest_front.jpg)
- [Three-quarter: shield hidden](cataphract_chest_three_quarter.jpg)
- [Side: shield and cloak hidden](cataphract_chest_side.jpg)
- [Back: cloak hidden](cataphract_chest_back.jpg)
- [Horse flank armor: cloak hidden](cataphract_horse_flank_armor.jpg)
- [Horse head and neck armor](cataphract_horse_head_armor.jpg)

Inspection cameras are lowered to 10 degrees for rider armor and 15 degrees
for horse armor. They frame the actual evaluated target meshes; the original
game camera remains 30 degrees. Shield/cloak visibility changes apply only to
the labeled inspection images and are restored before verification. They do
not represent removals from the model.

The horse barding remains the existing R3 candidate, not an approved look.
Close inspection also reveals irregular sleeve joins and patchy-looking original
forearm underlayers below the donor's sleeves. These are visible fitting issues,
not a quality pass; they are left unchanged in this camera-only review.
The saved native-cloth loop still has its previously reported 15.2 mm seam gap;
this still-image task does not change or certify it. Author approval is pending.

Reproduce from repository root:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 `
  -Blend art/cataphract/review/varangian_torso_r1/_work/cataphract_varangian_native_cloak_PROOF.blend `
  -Script art/cataphract/candidates/torso_closeups_r1/render_closeups.py `
  -Tag cataphract_armor_closeups_r1
python art/cataphract/candidates/torso_closeups_r1/compose.py
```

The exact source hash, camera targets and temporarily hidden objects are in
manifest.json. Original mesh vertex hashes and rider pose bases are verified
unchanged after rendering; the source .blend is never saved. Raw transparent
PNGs are ignored local intermediates under frames/.
