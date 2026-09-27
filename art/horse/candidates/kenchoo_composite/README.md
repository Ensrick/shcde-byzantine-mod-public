# Kenchoo body + Naminoff armor on registered CC0 gaits

This is a private, **headless Blender proof** for the proposed Cataphract horse.
It combines two *separate, unchanged* candidate scenes: the Kenchoo horse body
rebound to Quaternius' CC0 idle/walk/canter/gallop actions and the Naminoff
armor fitted to the Kenchoo body's rest silhouette. It does **not** replace an
existing Cataphract or Border Rider sprite or install anything into the game.

## Source and license

- [Horse by kenchoo](https://sketchfab.com/3d-models/horse-86d47bdcd5ab41238ba44547e4d21f9c), whose listing states **CC BY-NC-SA** and credits a **Sid Ahearne CC BY** basemesh; the local archive is `Downloads/horse.zip`, SHA-256 `f68fc7e3d816aed44601dafbff2471456383d446404ca7100b69940a9e34bf41`.
- [Armored Horse by naminoff](https://sketchfab.com/3d-models/armored-horse-98c3f1c40a6b422dba76bf5403e0a3d8), whose listing states **CC BY**; the local archive is `Downloads/armored-horse.zip`, SHA-256 `26529b159799afce45a283bf9c8f78eeff1d7a058b4a4ce6dceab46b0594b899`.
- Horse motion: [Quaternius Ultimate Animated Animals](../../SOURCES.md), **CC0**, via the project's corrected gait rig and the separate Kenchoo body bind.

No source model is vendored in this candidate. This private feasibility proof
does **not** settle how the kenchoo non-commercial/share-alike terms would apply
to a distributed mod. Retain all source credits and review those terms before
shipping a derived horse. The original body mesh/UVs/albedo and original gear
materials/albedos are unchanged.

## Rebuild

The two input scenes must already exist locally:

- `art/horse/candidates/kenchoo_body/_work/kenchoo_body_cc0_registered_PROOF.blend`
- `art/horse/candidates/kenchoo_gear/_work/kenchoo_with_naminoff_gear.blend`

From the repository root:

The first two commands need Blender 4.4; sheet assembly needs Pillow, and the
optional motion sheet also needs `imageio-ffmpeg`.

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 --python art/horse/candidates/kenchoo_composite/build_composite.py
py art/horse/candidates/kenchoo_composite/make_sheet.py
& 'C:\Program Files\Blender Foundation\Blender 4.4\blender.exe' --background -t 2 --factory-startup --python-exit-code 1 --python art/horse/candidates/kenchoo_composite/render_loops.py
py art/horse/candidates/kenchoo_composite/make_motion_sheet.py
```

The builder appends only `Naminoff_Gear_01`–`08` from the static fit, transfers
weights from the registered Kenchoo body's nearest skin triangle with
barycentric interpolation, and adds an armature modifier for `AnimalArmature`.
Its body and eyes remain untouched. The static fit and its original albedo
files must remain at their original local paths, because the appended gear
materials refer to those image files. Rebuild both upstream candidates if
those ignored scratch files are lost.

## Review and QA

- `_work/kenchoo_cc0_geared_native_sheet.png`: all **eight facings** of idle,
  walk, canter, and gallop at the project's **57.37 pixels/metre**, 170×170
  orthographic tiles, 30° camera elevation and the same lighting as the bare
  Kenchoo proof.
- `_work/kenchoo_geared_cc0_walk_facing0.mp4` and
  `_work/kenchoo_geared_cc0_canter_facing0.mp4`: full 32-phase loops at **40 fps**,
  with 2× review resolution. They use the registered hoof-contact actions.
- `_work/kenchoo_geared_cc0_motion_sheet.png`: eight evenly spaced phases from
  each complete video, plus `qa_walk_12.png`, `qa_canter_04.png`, and
  `qa_canter_20.png` at review resolution.
- `_work/kenchoo_cc0_geared_PROOF.blend`: reopenable experimental composite;
  `_work/composite_report.json`: input paths, skin-transfer distances, actions,
  and native render settings.

The **saddle, red blanket, neck plates, and face plate** stay attached in the
eight sampled phases of both full loops and the four-action, eight-facing
sheet. No large mesh tear or hard silhouette seam was visible at sprite scale.
The **reins remain angular/stiff**, and the **rump harness sits high and can
float off the rump**, most apparent during canter. The stirrup hangs freely
because there is no rider. The Kenchoo tail follows the upstream body's rigid
proof bind; tail follow-through is still unresolved there. The exact rider
pelvis/stirrup fit, every-frame mesh intersections, alternate camera lighting,
all gallop frames, and in-game sprite composition have **not** been validated.
The automatic nearest-surface bind also gave the blanket and saddle some
underlying *leg* bone weights; before shipping, their weights should be
confined to torso/withers as appropriate and checked again through every gait.

This is enough to demonstrate a moving armored Kenchoo horse, but it is **not
ready for production atlases**. Next art work is to tidy reins/rump straps,
fit the Cataphract rider, refine the upstream tail and gait if needed, and
run a full animation/facing/native-scale review before any game integration.
