# Mameluke R23 — deeper sash team color

Author approves R22 boots and asks to deepen the sash team color because it is
too bright. Source is the protected R22 scene on D:, recorded in `manifest.json`.
The active object is `Mameluke_Fitted_Tapered_Sash_R4`: 4,752 vertices and 4,608
faces. `sash_selection.png` proves this actual fitted waist region in 3D.
Hidden historical wraps are excluded.

Only its object-bound material is copied. One Multiply node after the existing
fabric grain scales linear albedo by 0.68. The existing team RGB input remains
unchanged so any team tint still works. Original roughness, both bump nodes,
fabric noise, mesh, folds, UVs, skinning and all other materials are protected.
No image editing, sprites, animations or game deployment are involved.

Run each headless script sequentially through `art/varangian/gear/run_blender.ps1`:
`build.py`, `verify.py`, then `render.py` from this folder. The build reopens the
source after the unsaved selection proof, so review camera/materials never leak
into the saved candidate. `verify.py` independently reopens both checkpoints.
Matched red/blue detail and front/side/back/mounted material renders are saved
in `review/`; static appearance awaits author review.

The packed candidate and verified backup are stored under
`D:/CodexArt/shcde-mameluke-design/design_r23/` to avoid filling C: with another
copy. Their actual SHA/path are in the manifest and backup receipt. All prior
scenes/backups are retained. R24 turban fitting is a separate follow-up.
