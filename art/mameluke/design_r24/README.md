# Mameluke R24 — folded turban ring on helmet rim

Author asks to use `turban.zip` from Downloads as a wrap around the existing
helmet rim. Source scene is R23, including its deeper team-colored sash and the
approved R22 boots. All original geometry, materials, rigs and poses are frozen.

The archive contains one FBX open folded cloth ring, no embedded source/license
document. Archive and FBX hashes are in `manifest.json`. Local model review is
prepared; provenance/license identification remains pending for distribution.
Original FBX is retained on D:. Nothing is sent to an image-generation service.

`probe.py` imports only the donor mesh, excluding factory startup objects,
and renders its quarter/side/top silhouette. It also inventories the protected
helmet and records the previously verified R13 head frame, unchanged in R23.
The donor is an actual open ring with 52,992 vertices and 52,992 quad faces.

`build.py` adapts only this added mesh. Its original folded radii are normalized
within 144 angular bins, then seated around the original 6,177-vertex crown
component. Every vertex has a successful crown seating ray. The band occupies
head-local Z=0.140–0.212 m with 36 mm radial cloth width and 2.5 mm minimum
vertex clearance from the sampled crown. These are vertex seating measurements,
not a blanket claim about all triangle clearances or complete animation safety.
The original crown, gold, nasal guard, face and beard are untouched. Donor
topology/UVs remain; object attaches rigidly to the same `Head` bone as the helmet.
The new wrap is warm ivory, matte, with fine procedural cloth bump. It has no
team mask. Sash/pants/torso masks remain their existing settings.

Run sequentially with `art/varangian/gear/run_blender.ps1`: `probe.py`, `build.py`,
`verify.py`, `render.py`. Reopened verification preserves 113 original meshes,
UVs/weights/custom normals, 126 transforms, both rig poses/rests, all original
bindings and 86 shader graphs. Wrap/head and wrap/eyes have zero triangle
crossings. 105,984 wrap triangles are nondegenerate; minimum area is recorded.
Full animation fit is not certified. Actual Cycles production-light reviews
include matched quarter before/after, front, side, rear and full mounted view.
The rejected wooden shield is hidden only in unsaved review.

Saved scene, source asset and CRC/SHA verified backup stay on D: to avoid filling
C:. `manifest.json` and `backup_receipt.json` provide actual paths and hashes.
Appearance is pending author review. No new clips, sprites or deployment.
