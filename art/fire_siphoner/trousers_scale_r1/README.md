# Fire Siphoner team trousers — review pending (2026-10-07)

The author requests team-colored trousers and a 10% smaller in-game unit.
This candidate changes only the material on `Male_Peasant_Legs`. It copies the
shared original material first, so the boots/gloves retain their approved brown.
Original trouser texture detail remains, desaturated then multiplied by team tint;
the material carries `team_colour`, strength 0.76, for the renderer's actual 3D
mask pass. No finished sprite is painted. Geometry checks preserve all 56 mesh
objects; no bone, finger, grip, action or equipment edit is made.

Source: `../finish_r1/fire_siphoner_final_art_r1.blend`, SHA256
`11969ba175f1a475566fc3b1b3c9852b703369d36603a88f59381430af7f6697`.
Candidate/hash: `receipt.json`. Reproduce using headless Blender with that source
and `build_review.py`; requires the repository's existing helpers/imports.

`front_red.png`, `side_red.png`, `back_red.png` and the blue equivalents are actual
Blender previews. Front red/back blue were inspected and shown to the author.
They show the material, not the runtime 10% reduction. Sprite size is a separate
exact-identity pixels-per-unit correction in runtime 0.1.46; approved original
art need not be resampled to make it smaller. Both nozzle coordinates scale too.

**Status:** author material review pending; no trousers atlas exported/deployed.
The candidate `.blend` and previews remain local art files and are not part of
the committed runtime release. The reproduction recipe and receipt are tracked.
The source remains untouched. Per `art/ART_PROCESS.md`, export only after review.

After approval, derive an opt-in adapter from `unit_fire_siphoner_gpu_game_r2.py`
with this candidate as its BLEND. Keep the synchronized final receipt's action
registry, all fifteen banks, eight facings, fixed camera/light/64 samples, original
geometry shadows and 3D-generated team mask. Render every bank with fresh caches;
the changed material invalidates both beauty and mask caches. Finish with a
revision-aware provenance wrapper, pack all 3,496 samples at strength 0.76, and
update the strict runtime flame atlas hash atomically with the atlas. Existing
socket geometry remains valid, but provenance must record the new source hash.
Do not install a new atlas against the old guarded runtime hash.
