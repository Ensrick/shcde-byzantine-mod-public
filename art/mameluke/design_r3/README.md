# Original Cataphract lamellar, dark polished leather — R3

Author correction: **"use the original body armor the cataphract currently has,
then make it leathered, and darker leather but shiny"**. This supersedes the
active R2 scale finish. Work is limited to this one material correction.

The preserved `Cataphract_Varangian_Torso_R1` donor inside the frozen Cataphract
R26/R2 scene supplies the actual original lamellar material. Its rectangular
plates, cords, albedo detail and original normal map are restored. The copied
armor geometry, UVs, weights and existing waist-belt concealment remain fixed.
The original donor stays untouched. No new scalloped scale relief is active.

1,974 verified plate-field faces contribute to the bounded torso/shoulder leather
mask. Verified atlas islands select whole plates, including their worn borders;
straps, fixed gold hardware and padded team cloth retain their original finish.
Original plate albedo luminance shades the new dark warm brown color. Metallic
response is removed in that field; roughness is 0.26–0.34, with moderate coat
weight 0.22 / roughness 0.24 for a polished leather sheen. No added normal/bump
pattern replaces the source detail. Helmet, limb armor and horse armor are not
part of this material correction.

The larger R2 sash and fitted sabre remain. Helmet/shield identification is still
pending; those unchanged placeholders are not approved. No new animation,
sprite export, runtime or source-unit edits.

Review: `review/original_armor_dark_leather.jpg` compares original steel and
leather on exactly the same mesh, pose, camera and production lights.
`review/dark_leather_other_views.jpg` shows quarter/rear. These are actual
headless Cycles renders, 24 samples, `hoplite-b` lighting, Standard transform.
Local packed scene: `_work/Mameluke_Original_Lamellar_Dark_Leather_R3.blend`.

`manifest.json`, `review/media_receipt.json` and `saved_checks.json` bind the
scene/source/images and record actual static check coverage. Author review is
pending. Existing R1/R2 source/license receipts and credits continue to apply;
no new external assets. Raw files and packed scenes stay Git-ignored.

Local lesson: a mask thresholded only from the original metallic image left
silver wear patches along plate borders in the first R3 render. The final shader
uses the verified complete plate UV fields, keeping their original normal detail
and recoloring those borders too. This finding is specific to this donor atlas.

Reproduce with `prepare.py`, then `build.py`, `render.py`, `audit.py` through
`art/varangian/gear/run_blender.ps1` (Blender 4.4, headless, two CPU threads),
then `compose.py` using the configured Python/Pillow runtime. Audit checks all
R2 mesh/rig/world-transform fingerprints, the restored donor material/normal,
active copy geometry and missing images. It does not certify animation fit.
