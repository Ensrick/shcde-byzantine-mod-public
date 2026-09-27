# Border Rider ground-shadow geometry

The current installed Border Rider atlas has no baked ground shadow. Its
transparent Workbench beauty pass (`render_private_frames.py`) disables Blender
shadows, and `pack_private_atlas.py` copies those alpha pixels exactly. The
native Horse Archer has its ground shadow baked into the **horse** sprite layer;
the rider layer floats above the pivot. The Hoplite sprites in this repository
already use a projected mesh silhouette beneath their beauty pixels.

`render_shadow_geometry.py` adds the equivalent **geometry-only** pass for the
Border Rider. It does not touch the approved model, beauty frames, atlas, or
installed game. Run Blender headlessly once for each mode with the same
uniform-scale base file that `render_private_frames.py` uses:

```powershell
$blend = 'art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend'
$script = 'art/border_rider/render_shadow_geometry.py'
foreach ($mode in 'mounted','idle','death','death_arrow','actions') {
    & 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 $blend --python $script -- --mode $mode
    if ($LASTEXITCODE -ne 0) { throw "Shadow geometry failed: $mode" }
}
```

For a safe proof, append `--smoke 2` to any mode. Those sidecars go under
`_work/shadow_smoke/<mode>/` instead of the production directory. Each full
run writes `_work/private_frames/shadow/<basename>.shadow.npz`, using exactly
the corresponding horse beauty PNG's basename, for example
`body_horse_archer-1200.shadow.npz`. The full count is **1,552**: mounted 512,
idle 512, plain death 192, arrow death 192, actions 144. No upper-rider
sidecars are produced. Each mode also writes `<mode>.json` with pivot, shear,
per-frame geometry counts and projected bounds.

The downstream Pillow finisher reads `pts32` (N×2 `int32`, pixel coordinates
multiplied by 32) and `triangles` (M×3 `int32`, indexing `pts32`). Coordinates
have a top-left origin on the raw beauty canvas. It renders the **union** of
these projected triangles at 3× resolution, Lanczos-downsamples, multiplies by
149/255, and alpha-composites black *under* the unchanged horse beauty. The
packer builds the horse `_m` mask from that final alpha while keeping its
team-color red at zero. It does not add a second shadow to the rider layer.

```powershell
py -3 art/border_rider/finish_private_shadows.py
py -3 art/border_rider/pack_private_atlas.py `
  --horse-shadowed art/border_rider/_work/private_shadowed/horse `
  --out art/border_rider/_work/private_atlas_shadowed
```

The finisher requires exactly 1,552 matching geometry and beauty files. It
refuses out-of-range triangles and any finished sprite touching a canvas edge.
The packer checks every frame, exact slot count, fixed pivots, atlas masks and
pixel round trips. To stage the result, copy only the six files under
`_work/private_atlas_shadowed/horse/` into
`runtime/preview/out/units/BorderRider/body_horse_archer/`. The rider atlas
and source beauty frames are unchanged. Run the preview preflight and install
scripts before game QA; neither script needs a desktop/game launch.

The projection uses the Hoplite's sheared ground silhouette `(x + 0.035 z,
y - 0.09 z)` at `ground_z = -0.004`, where `z` is height above ground. It
reuses Border Rider's exact pose functions, turntable and 57.37 px/m camera;
the first frame in each mode compares the fast projection against Blender's
camera projection. The whole posed horse and rider cast together into the
horse layer. Thin spear, sling, bow, arrow, reins and their string are excluded
because they would make long isolated ground lines. Tack, legs, body and
shield-free equipment remain. During a standing or moving shot the native
rider layer can face independently; its exact aiming pose cannot be encoded in
the underlying horse frame, so that frame uses the stable body pose belonging
to its horse block.

Smoke runs on 2026-09-26 passed for all five modes. The idle example generated
13,132 projected vertices and 20,460 triangles; its 256 px bounds were
`[90.621, 158.445, 191.639, 206.479]`, with the matching beauty pivot at
`[128, 185]`. The production 1,552-frame pass, finisher and atlas round-trip
passed on 2026-09-26. The finished atlas's horse and rider layers passed the
standalone preflight. The game result still needs a visual QA pass by the author.
