# Full scale body with original Cataphract helmet R84

Author, 2026-10-10: “Not the helmet, keep his helmet the same, just the full body armor.” R83's donor helmet is superseded; its evidence and the untouched complete source asset remain intact.

This candidate restores the **exact original Cataphract helmet and plume**, with their existing geometry, material, attachment and pose. It retains R83's full original Nordwar scale body armor: Torso and boots, including shoulders, sleeves, coat/skirt, trousers, greaves and boots. All 11,680 body-armor vertices and 346 components are preserved. Original gripping fists remain unchanged; original open donor gloves remain stored/masked in the mounted body mesh as documented in R83. The donor helmet is stored but hidden.

The only differences from the saved R83 mounted scene are three render/viewport visibility flags: original helmet and plume visible again, donor helmet hidden. `scene_receipt.json` pins the previous scene and records all previous meshes, materials, rig and object states. `saved_checks.json` verifies the reopened candidate against these signatures and checks the complete source topology/UV/packed texture contents. Original source actor/action approvals are preserved; this is not animation or in-game acceptance.

Native file: `_work/Cataphract_Full_Scale_Body_Original_Helmet_R84.blend`. Actual Cycles previews use the same cameras and hoplite-b lighting as R83. Labels/backgrounds only are composited onto the four-view sheet. No image-generation or sprite editing is used.

Armor source: [Fantasy scaled armor by nordwar](https://sketchfab.com/3d-models/fantasy-scaled-armor-c592ef6e41b346bca2e7de9109388276), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Full original source, license metadata, texture hashes and fitting recipe are recorded in `../full_scale_r83/README.md`. This revision makes no new geometric or material edits. Existing source cloth is unchanged; the R83 cloak refit and complete affected-action/variant/team/export work remain open.

Reproduce from the repository root, headlessly, one owned Blender process at a time:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/full_body_original_helmet_r84/build.py -Tag cat_r84_original_helmet -TimeoutSec 300
py -3 art/cataphract/review/full_body_original_helmet_r84/prepare_render.py
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/review/full_body_original_helmet_r84/render.py -Tag cat_r84_native_review -TimeoutSec 300
py -3 art/cataphract/review/full_body_original_helmet_r84/compose.py
```

No game files, runtime configuration, dependency stack or desktop were changed. Author review pending.
