# R59 — waist-length mantle fitting

2026-10-03. Author: “Make it longer than that, should go down to his waisteline.”
Stationary native cloth fitting, **author review pending; not installed**.

Source is the R58 CLASP fitting scene, whose exact SHA is in `receipt.json`.
Only the existing mantle's lower 392 vertices are edited. The upper 343 vertices,
sewn collar and chest clasp stay fixed. Lower panels taper around the arms; the
back is cut longer to reach the belt after settling. No extra overlapping layer.
The source scene and all body/equipment meshes, stored poses, transforms, UVs,
material assignments and shaders are preserved. The inherited carried-spear
offset remains 0.065m; no active hand-held mount changed.

Review: `mantle_four_views.jpg` and `mantle_before_after.jpg` are layouts of native
Cycles renders, with the same cameras and atlas lighting as R58. No repainting.
The native scene is `_work/Border_Rider_Chest_Clasp_Mantle_R58_WAIST_FIT_DRAFT.blend`.
The filename retains R58 because the cloth solver helper is reused; R59 is the
separate review directory and bounded length delta.

Run from the repository root, one owned Blender job at a time:

```powershell
& art/varangian/gear/run_blender.ps1 -Blend art/border_rider/review/mantle_r58/_work/Border_Rider_Chest_Clasp_Mantle_R58_CLASP_FIT_DRAFT.blend -Script art/border_rider/candidates/shared_mount/mantle_waist_r59.py -Tag br_r59_build -ScriptArgs build
& art/varangian/gear/run_blender.ps1 -Blend art/border_rider/review/mantle_waist_r59/_work/Border_Rider_Chest_Clasp_Mantle_R58_WAIST_FIT_DRAFT.blend -Script art/border_rider/candidates/shared_mount/mantle_waist_r59.py -Tag br_r59_audit -ScriptArgs audit
& art/varangian/gear/run_blender.ps1 -Blend art/border_rider/review/mantle_waist_r59/_work/Border_Rider_Chest_Clasp_Mantle_R58_WAIST_FIT_DRAFT.blend -Script art/border_rider/candidates/shared_mount/mantle_waist_r59.py -Tag br_r59_render -ScriptArgs render
```

Then run `compose_mantle_waist_r59.py` using Python/Pillow. Composition verifies
the image and scene hashes before laying out the native renders.

Checks: 61 native gravity-cloth samples, no wind/turbulence, explicit enabled
segmented torso/shoulder/head and arm/horse/shield colliders during baking.
The frozen display matches the native samples exactly. The saved audit compares
all 73 non-cape/non-proxy mesh datasets and material mappings to the source.
Contact counts in `receipt.json` are cage triangle-pair diagnostics, not depth
or continuous-clearance proof. Remaining armor/shield contact and all moving
poses still need work. Self collision and spear/quiver solver collision remain
off, as in R58; their actual geometry is included in sampled contact diagnostics.

The first uniform long hem intersected the arm/shield; its receipt and views are
retained locally in ignored `_first_pass/`. Tapering the front/lower panels around
the arms removed the obvious visible cut-through. This is a local fitting
correction, not a general cloth safeguard. R58 and approved attack/death scenes
remain untouched. Animated chest binding, sling regeneration, team-mask export
and shooting-shield fitting remain deferred.
