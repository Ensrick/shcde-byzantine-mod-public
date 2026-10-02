# Cataphract resting idle — eight-angle snapshot, R1

Current Kenchoo Cataphract, with its fitted lamellar barding, team cloak,
arm-mounted teardrop shield, helmet and both weapon families. This is a
read-only preview of the existing art, not a new stance or an approved animation.
No original model, material, socket, motion, sprite or runtime file is changed.

- [Mace: all eight angles animated](cataphract_rest_mace_all_angles_r1.gif)
- [Lance: all eight angles animated](cataphract_rest_lance_all_angles_r1.gif)
- [Mace still sheet](cataphract_rest_mace_all_angles_r1.jpg)
- [Lance still sheet](cataphract_rest_lance_all_angles_r1.jpg)

Larger individual loops (all show the complete horse):

| View | Mace | Lance |
| --- | --- | --- |
| Front | [loop](cataphract_rest_mace_f3_r1.gif) | [loop](cataphract_rest_lance_f3_r1.gif) |
| Front right | [loop](cataphract_rest_mace_f2_r1.gif) | [loop](cataphract_rest_lance_f2_r1.gif) |
| Right side | [loop](cataphract_rest_mace_f1_r1.gif) | [loop](cataphract_rest_lance_f1_r1.gif) |
| Rear right | [loop](cataphract_rest_mace_f0_r1.gif) | [loop](cataphract_rest_lance_f0_r1.gif) |
| Rear | [loop](cataphract_rest_mace_f7_r1.gif) | [loop](cataphract_rest_lance_f7_r1.gif) |
| Rear left | [loop](cataphract_rest_mace_f6_r1.gif) | [loop](cataphract_rest_lance_f6_r1.gif) |
| Left side | [loop](cataphract_rest_mace_f5_r1.gif) | [loop](cataphract_rest_lance_f5_r1.gif) |
| Front left | [loop](cataphract_rest_mace_f4_r1.gif) | [loop](cataphract_rest_lance_f4_r1.gif) |

## Source and scope

Scene: `art/outfits/outfit_cataphract.blend`. Posing:
`runtime/preview/tools/unit_cataphract_kenchoo.py`, with its pinned B3 common
code at `f7cb2e0398c97b33f2be745f20546af10d6e936c`, current cloak/shield and
Kenchoo barding-room options. Source assets/provenance remain those in
`art/cataphract/b3/KENCHOO_CANDIDATE.md` and the gear/cloak notes.

The current 12-phase idle is shown as one forward 1.8-second cycle, at 150 ms
per phase. This is the source cycle, not the Knight carrier's complete 101-entry
idle table or its family-B phase-13 transition. Each facing uses the native
30-degree game camera; both loadouts share the same scale. Cycles, sprite
lighting, red palette tint, 8 samples, 480-square source frames. No sprite atlas
or game installation was generated. Author review pending.

Both cloak/shield idle groups run their existing 12-frame contact checks.
Their sampled triangle crossings are zero against the listed colliders.
The existing shield/rein-arm reach diagnostic reports **28.7 mm short of its
target**, with wrist swing up to 11 degrees; it is recorded as an unresolved
baseline fitting issue, not a pass. Cloak join gap is 2.8 mm. No new body,
finger or continuous-collision certification is implied by this snapshot.
`attachment_checks.json` holds the actual per-frame results.

Source file fingerprints must stay unchanged through the render. Packaging
checks all 192 source images for a nonempty silhouette, no frame-edge clipping,
and 1.8-second GIF duration. These are review/packaging checks, not animation
quality approval. The source manifest and review receipt record the inputs.

## Reproduce

From repository root, headless Blender only:

```powershell
pwsh -NoProfile -File art/varangian/gear/run_blender.ps1 -Blend art/outfits/outfit_cataphract.blend -Script art/cataphract/candidates/rest_review_r1/render_rest_review.py -Tag cataphract_rest_idle_r1
python art/cataphract/candidates/rest_review_r1/compose_rest_review.py
```

The renderer copies only the matching current idle cloth cache into this
review's private `_work` folder; any fresh simulation also writes there.
Raw intermediate frames/cache stay local and can be reproduced from the recipes.
