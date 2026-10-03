# Cataphract matching limbs and dark-steel mace

The author requested Varangian arms/gloves, then legs, to replace the exposed
arm underlayers clipping through the torso's sleeves. He also requested a darker
steel mace on the non-gilded variant. This candidate keeps the R1 corrected rest
pose and native right-arm protections and changes the visible equipment only.

## Actual parts

From the same saved Varangian donor as the torso:

- `Varangian_Armour_BG`: textured bracers, splinted greaves and boots, 5,455
  vertices / 6,235 faces; original UVs and surface maps retained.
- `Male_Peasant_Arms`: the Varangian's glove-covered hands, 3,315 vertices /
  5,338 faces. Their underlying mesh coordinates exactly match the Cataphract's
  existing hands. These are his existing closed fists with the Varangian leather
  material and prepared visibility mask, not the unrelated open donor gauntlets.
- The already fitted Varangian torso includes its sleeves and trousers; covered
  old body/arm/leg/foot underlayers are hidden, retained and recoverable.

Prepared armature rest matrices match with maximum element difference below
0.0000008. The
donor standing pose is never copied. Both meshes bind to the rider's current rig.
Right forearm weights are split onto the existing bounded distal twist helper
using the same gradual weighting as R1. No joint, digit, rest matrix, shield,
helmet, horse, saddle, stirrup or existing cloak-cache position is changed.

The native hand shape is preserved: **2,036** hand/digit-weighted vertices compare
exactly in world space after fitting. The mace retains its native palm socket
and hand-local mounting matrix.

## Steel and gold mace finishes

`fit.steel_mace()` clones the original ornate-mace shader. Original albedo
luminance drives a subdued cool-steel ramp; its wear, normal map and geometry
remain. The steel shader uses metallic 0.90 / roughness 0.29. The source gold
shader remains untouched and separately available.

```python
from fit import select_mace_finish
select_mace_finish(mace, gilded=False)  # Dark steel: this candidate's default.
select_mace_finish(mace, gilded=True)   # Retained original gold shader.
```

This prepares the art selection; the old production poser and game renderer are
not modified here. The future gold-armor variant must call this switch when
choosing its material. The finish comparison shows only the mace shader change,
not a new full gilded-armor render.

## Guard update and process lesson

When replacing a limb render mesh, the old hidden skin can still move and pass
its checks. Register the actual **visible** new forearm object with the guard.
This candidate uses the new bracers and donor sleeves as its explicit forearm
selections. A hidden bracer selection is a tested rejection, not a pass.

The retained native controls still block elbow side bend, excessive flexion,
wrist axial twist, legacy bone translations and stretch. The existing chest
enclosure test now measures 1,285 new forearm vertices and 217 donor sleeve
vertices; neither selection is enclosed in the torso envelope. Actual visible
bracer skin movement is independently tested on 819 weighted vertices.

Import `safe_pose` from **this directory** when editing this scene. The old R1
helper names are not sufficient evidence that a replaced visible mesh was tested.
Only mounted-rest edits belong to this profile. Apply a new action profile and
full keyed/intermediate contact/visual checks before converting other actions.

## Reproduce and review

Exact source/donor hashes and permitted changes are in `contract.json`. Run
headless Blender 4.4 from the repository root, one job at a time:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/right_arm_guard_r1/_work/cataphract_guarded_rest_r1.blend -Script art/cataphract/candidates/varangian_limbs_r2/build.py -Tag cat_limbs_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/varangian_limbs_r2/_work/cataphract_varangian_limbs_dark_steel_r2.blend -Script art/cataphract/candidates/varangian_limbs_r2/verify.py -Tag cat_limbs_verify
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/cataphract/review/varangian_limbs_r2/_work/cataphract_varangian_limbs_dark_steel_r2.blend -Script art/cataphract/candidates/varangian_limbs_r2/render.py -Tag cat_limbs_render
```

Run `compose.py` with Python/Pillow after rendering. Production Cycles materials
and `hoplite-b` lights are used; no image generation or painting of sprite masks.
Full views derive camera bounds from actual visible geometry to keep the horse,
head, boots and cloak inside the frame. Close sleeve before/after views use the
same fixed cameras and temporarily hide shield/cloak to expose the joins.

The renderer's `-ScriptArgs full-only` mode refreshes the four complete views
without repeating the already valid closeups; it checks the original receipt's
scene hash before replacing those entries.

Fresh tests preserve 48 original mesh geometries/UVs and all original rig pose/
rest matrices and digits. They also check visible new bracer articulation,
unchanged palm mount, guard rollback and disabled visible-mesh rejection.
See `saved_checks.json` for exact results.

**Coverage:** one static mounted mace rest and a local bracer-drive probe. Other
actions, lance version and changed-outfit cloak collisions are not certified.
The previous native Cloth bake is preserved, not rebaked for these new limbs.
Review these stills before motion migration or sprite/game installation.

Source attribution: nordwar, “Viking lamellar armor”, CC BY 4.0; Quaternius shared
humanoid, CC0; neofigurelab ornate mace, CGTrader Royalty Free. Existing source
links and modifications are recorded in the repository's `CREDITS.md`. No new
download or source-license change occurs in this pass.
