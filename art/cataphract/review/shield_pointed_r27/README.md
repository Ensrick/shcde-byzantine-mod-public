# Cataphract smaller, pointed almond kite — R27

Author: "make the kite shield a bit smaller and more pointed at the bottom tip."
This candidate targets the almond kite family shown in the last R26 comparison.
The proposed face width and height are each reduced by **10%** about the existing
forearm anchor. The lower quarter receives a continuous taper to a sharper tip.
All seven approved paint variants use the same mapping on board and paint.

Source: exact immutable almond libraries in `art/cataphract/shields/catalog.json`.
The mypPi / Kite Shield / CC BY 4.0 source attribution and release registry remain
applicable. Original kite libraries and Sentinel round sources remain unchanged.
No promotion to the production catalog, sprite export, game launch or installation.

## Edit boundaries and checks

- Face, rim and boss selected by their original four material roles: **4,888
  vertices**, independent of whether a variant hides its central boss.
- Arm pad and straps protected by their original two material roles: **1,030
  vertices**, with **zero drift**. Their attachment and original carrier transform
  remain fixed; no joint or hand edits.
- Paint follows the same nonlinear surface map. UVs, topology, material indices
  and skin weights remain exact; custom normals use the map's local inverse
  transpose, keeping the paint shading aligned with its new surface.
- The source's boss-shadow repair shaders read local object coordinates. Their
  coordinate input receives the inverse of the new affine size change; original
  texture samples, material roughness and team/fixed-art flags remain unchanged.
- Local face width **0.447364 → 0.402628 m**, height **0.999231 → 0.899308 m**.
  Width in the lowest five percent **0.083374 → 0.027922 m**. These are local
  source-frame measurements, before the inherited Cataphract carrier scale.
- Mounted rendering checks original rider/horse mesh, rig and material hashes.
  The same R26 Cataphract, lights and orbit camera provide a before/after comparison.

`manifest.json` and `saved_checks.json` freeze candidate/source library hashes
and actual selection/measurement coverage. `media_receipt.json` binds previews
to their exact inputs. Rendering loads isolated libraries and orbits the camera,
without rotating the character or changing the inherited deformation setup.

## Reproduce

Run from repository root, headless Blender 4.4, two CPU threads, BelowNormal:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_pointed_r27/build.py -Tag cat_point_r27_build
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Script art/cataphract/candidates/shield_pointed_r27/render.py -Tag cat_point_r27_render
python art/cataphract/candidates/shield_pointed_r27/compose.py
```

Blender's library loader mutates the destination name list into objects. Keep
requested names in a separate immutable tuple when matching roles after append;
do not reuse its destination list as the name lookup.

**Status:** R26 mounted review accepted; R27 changed shape awaits author review.
Static preservation is not complete-action contact or native team-mask coverage.
Review animations and native masks separately before any sprite/game integration.
