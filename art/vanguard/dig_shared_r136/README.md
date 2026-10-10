# Vanguard digging review and additional triangular shield

Author direction: hold installation, prepare the completed Hoplite digging
animation on Vanguard, and include the original Cataphract triangular shield as
an additional shield shape. This directory contains isolated headless 3D
candidates and actual rendered review evidence. Nothing here is installed.

## Complete digging preview

`out/vanguard_dig_r136_3view.gif` plays the whole approved 3.2-second R47 action,
including shove, lever, loaded lift, dirt toss and complete recovery. Three
anatomical views are front-right quarter, right and back. All 49 sampled times
(frames1–385 at step8, 120fps) are represented in the 13 overview pages; the
exact endpoint is also retained. The GIF uses48 intervals totaling3200ms.
`out/vanguard_dig_r136_game.gif` shows the same complete action from the raised
game camera; all49 times are recorded in six inspected game overview pages.

The input is the actual R48 Vanguard receiver of author-approved R47 motion,
not an older rejected R70/R71 transfer. `out/fit2.json` pins its native source
and candidate hashes. The65 body bones and15 shovel/dirt matrices are unchanged
at769 whole/half times. Bound body geometry, UVs and skin weights are unchanged.
No finger, wrist, body joint or timing correction is introduced here.

The sole motion-scene edit lowers the rigid back-shield mount12cm along the
spine axis and brings it10cm inward along its face normal. The selected mount
has no shield/body crossing faces in nine exact triangle-crossing samples.
Its original forearm-padding surface remains about83mm from the torso on
average. That distance is not a positive suspension/contact test. The shield
still needs the author's fit verdict; this review does not certify a sling or
full-frame collision clearance. More inward translations were preserved as
rejected candidates because they cross the receiving outfit. Do not change the
approved body motion to hide a gear-fit problem.

Source authority is `art/shared_motions/banks/dig_r47_approved.json`, with
`art/hoplite/actions/dig_equipped_shared_r48/R47_AUTHOR_APPROVAL.json`. Equipped
Hoplite/receiver approval is separate from this body-motion approval.

Source R132 paint and approved R134 darker team materials are retained. The
native review adapter uses the original production lighting, safe material-slot
mask pass, and red player palette(.800,.109,.219). It applies palette color in
sRGB and saves the PNG once; it does not double-apply the material gain. The
soil patch is review context only, top atz0, and is not saved in the character.

Sol inspected all13 level-view overview pages, all6 game-camera overview pages
and three480px key views. Shovel hands,
return and dirt release remain consistent with the approved source. This is
self-review, not independent inspection or author acceptance.

## Additional shield shape

`out/vanguard_triangular_shape_r136_v2.blend` is a static equipped proposal
using `long_kite/chevrons_white` from `art/cataphract/shields/catalog.json`.
That original library is the triangular long kite, not the newer almond or
round families. `out/triangle_v2.json` records its exact library/source hashes,
native geometry/material provenance, uniform scale and carrier transform.

The height matches the existing Vanguard shield; width is scaled by the same
factor (1.16454045), preserving the donor shape/paint proportions. The donor
face normal is reversed into the receiving board's outward direction. The
original approved forearm pad and strap polygons/UVs are retained at the actual
existing arm mount. The original body pose and equipment sockets are unchanged.
The new team board receives the same approved .80 material brightness gain,
with a .94 team mask; fixed white paint and steel are excluded from team tint.

The first preparation copied a stale bone-parent setting onto a mesh-parented
pad. Its saved trial/log are preserved locally; v2 explicitly uses OBJECT
parenting and has no missing-bone parent warning. A render attempted before
that new candidate finished saving failed without writing any review frames;
the fresh v2 render completed. Only v2 is the review candidate.

This adds a shape, not a replacement for the nine selected existing paints.
The white-chevron static trial does not establish layouts for the other eight
paints. Before deployment: review this fit, prepare geometry-aware paint layouts,
check all equipped/stowed actions and real straps/contacts, preserve transparent
paint branches in masks, export all facings, add independent remaining-pool
shape selection/save persistence, and obtain in-game QA. No runtime variant
wiring or sprite export was performed here.

## Reproduce

Use Blender4.4 headlessly with two threads and `--python-exit-code 1`.
`prepare.py` pins the R48 receiving scene and writes a new isolated fit2 scene.
It refuses to overwrite its candidate. `prepare_triangle.py` pins R121, applies
the existing R132/R131/R134 appearance adapters and loads the hashed shield
library into a new static copy; it also refuses to overwrite the saved v2.
Do not run either against existing outputs unless they have been preserved to
a new review directory and the output path is explicitly changed.

For digging, load `out/vanguard_dig_r136_fit2.blend` and run `render.py` with:

```
--unit vanguard --rig Vanguard_R73_Original_Motion_Review_Rig
--out art/vanguard/dig_shared_r136/out/complete --views front34,right,back
--step 8 --size 420 --samples 12 --soil-preview
--recipe-json art/hoplite/actions/dig_equipped_shared_r48/cycle.json
```

Use explicit `--resume` only with identical hashes/settings. The wrapper pins
the upstream R48 renderer hash, changes only output root, native-red composition
and per-pass commit/disk gates. It never edits that shared upstream renderer.
Run `assemble.py` with the bundled Python to produce the GIF and overview pages.
Review the actual native images before recording inspection, not only the first
GIF frame. Each saved scene, recipe, PNG and render manifest is hashed.

The original R135 export/controller is author-held. All50 completed banks and
source inputs are retained. This review is not permission to resume installation,
alter sound/dependencies, launch the game or control the desktop.
