# Kenchoo horse beneath Naminoff armor: isolated proof

This candidate answers whether the author's second downloaded horse can replace
the **body beneath** the armored horse's gear for a future Cataphract. The
answer is **yes for a first static fit and its original walk clip**. It is a
proof, not a game-ready replacement. None of the Cataphract/Border Rider art,
atlases, source gait files, or installed game files were changed.

## Sources and rights

- [Horse by kenchoo, Sketchfab](https://sketchfab.com/3d-models/horse-86d47bdcd5ab41238ba44547e4d21f9c): the listing states **CC BY-NC-SA** and credits a **Sid Ahearne CC BY** basemesh. The author's exact `Downloads/horse.zip` SHA-256 is
  `f68fc7e3d816aed44601dafbff2471456383d446404ca7100b69940a9e34bf41`.
  It contains a 38-joint rig and one `Horse_walk` action, frames 1–44.
- [Armored Horse by naminoff, Sketchfab](https://sketchfab.com/3d-models/armored-horse-98c3f1c40a6b422dba76bf5403e0a3d8): the listing states **CC BY**. The author's exact `Downloads/armored-horse.zip` SHA-256 is
  `26529b159799afce45a283bf9c8f78eeff1d7a058b4a4ce6dceab46b0594b899`.
  It contains a static horse body plus eight separate pieces of gear, no armature.
- The source model archives are **not vendored**. All derived `.blend`, images,
  video, extracted meshes/textures, and measurement JSON stay in ignored `_work/`.

This private comparison does not establish whether a derived, distributed mod
would satisfy the kenchoo **non-commercial/share-alike** terms. Preserve both
artists' attribution and reassess the license before shipping a derived mesh.

## Rebuild, using headless Blender 4.4

Run from the repository root with the exact two archives still in Downloads:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 --python art/horse/candidates/kenchoo_gear/fit_gear.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 --python art/horse/candidates/kenchoo_gear/bind_native_walk.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 --python art/horse/candidates/kenchoo_gear/render_walk_loop.py
```

`inspect_sources.py` can inventory both original archives separately. The
static builder matches the two **body** bounding boxes, with no reference to
the decorations: scale XYZ = `(1.1135, 1.0574, 1.0839)` and translation ≈
`(0, -0.3428, 0.9504)` metres. Both source horses already face negative Y.
The fit keeps the source albedo textures. The walk builder transfers the native
Kenchoo body's skin weights to each gear vertex from the nearest body triangle,
then renders four phases from side and front three-quarter views. The last
builder renders all 44 frames to two MP4s at the source clip's 30 fps.

## Review files and result

| Review | Local file |
|---|---|
| Static side and three-quarter, bare versus geared | `_work/side_bare.png`, `_work/side_geared.png`, `_work/three_quarter_bare.png`, `_work/three_quarter_geared.png` |
| Four walk phases, two views | `_work/walk_side_{01,12,23,34}.png`, `_work/walk_three_quarter_{01,12,23,34}.png` |
| Full source walk | `_work/kenchoo_gear_walk_side.mp4`, `_work/kenchoo_gear_walk_three_quarter.mp4` |
| Reopenable scenes and geometry measurements | `_work/kenchoo_with_naminoff_gear.blend`, `_work/kenchoo_gear_native_walk.blend`, `_work/fit_report.json`, `_work/native_walk_binding.json` |

The **saddle, red skirt/blanket, neck plates and chamfron** read as fitted in
the standing and sampled walking poses, with the original horse's tail intact.
The small muzzle fittings also follow the head. The *reins* hang loosely and
the *rump straps* ride high; these need manual shape/attachment cleanup before
game art. The saddle must be checked with a Cataphract rider's pelvis,
stirrups, and seat height. At current resolution, no obvious large mesh tear
appears in the original walk, but the candidate has not had a frame-by-frame
collision audit or an eight-facing native sprite render.

The Kenchoo rig has **only walk**. The Quaternius CC0 rig in the production
pipeline has idle/canter/gallop. To become a usable Cataphract horse, the
Kenchoo body must first receive those actions (or be rebound to that rig), then
this gear must follow that final bind. The present walk test does **not** prove
that the saddle or loose tack will survive faster gaits. Do not replace the
approved horse or generate game atlases from this proof yet.
