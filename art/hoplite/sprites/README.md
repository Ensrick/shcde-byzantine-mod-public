# Hoplite sprites

Turns the Hoplite's finished Blender actions (`../actions/b2/*.json`) into game sprites for Stronghold
Crusader: Definitive Edition, filling the Pikeman carrier's 1,270 slots
([`../CARRIER_PIKEMAN.md`](../CARRIER_PIKEMAN.md)). Method from
[`ANIMATION_PLAYBOOK.md` 5.9](../../ANIMATION_PLAYBOOK.md#59-export-to-sprites). The code reuses the
paused Expansion mod's render, finish and pack scripts (the author's own project, `..\..\..\..\ranger-sprite-prototype\`);
none of its donor models, textures or extracted game sprites are used, and no game file is read.

**Status (2026-09-25):** the pipeline is built and tested on idle, walk (+ `x`) and the three melee
pitch blocks (478 of 1,270 slots). Three things are still open: the lighting, the team-colour region and
the unit's final actions (see [Open](#open)).

## Run

Headless Blender 4.4 only, through the runner (hidden, `-t 2`, `--factory-startup`, BelowNormal priority):

```powershell
pwsh -File art\hoplite\sprites\run_sprites.ps1 -LightingTest            # lighting test sheet
pwsh -File art\hoplite\sprites\run_sprites.ps1 -Blocks idle,walk,walk_x,melee_up,melee_level,melee_down
pwsh -File art\hoplite\sprites\run_sprites.ps1 -SkipRender              # re-finish, re-pack, re-review
```

| Step | Script | Writes |
|---|---|---|
| Render | `render_sprites.py` (Blender) | `out/raw/<block>/`: beauty PNG, raw mask PNG (R team, G shield, B spear), projected shadow geometry, `frames.json` |
| Finish | `finish_sprites.py` | `out/frames/<block>/`: final colour PNG with the ground shadow, the game's `_m` mask; refuses frames touching the canvas edge |
| Pack | `pack_sprites.py` | `out/atlas/atlas.png`, `atlas_m.png` (ignored); `index/atlas.json` (slot -> rect, pivot), `index/validation.json` |
| Review | `review_sprites.py` | `review/`: sheets, GIFs at carrier timing, the formation image, the lighting test |

`carrier.py` holds the slot formulas and animation tables from the carrier doc and checks at import
that the blocks tile the 1,270 slots exactly. `sprite_config.json` holds every render number. Adding a
state = one line under `blocks` in the config, pointing at its `b2/<state>.json` action.

The renderer opens the base the action builders use (`b2_common.BASE`) and poses it with their own
code (`b1_common.apply_pose`, `b2_common.attach_spear_to_palm`), so each sprite shows exactly the saved
pose. It refuses a state JSON built on another base. Each raw manifest records the SHA-256 of the
base, both helper modules and every state JSON it read.

## Decisions

**Scale: 57.37 px/m, atlas 64 px per unit.** This is the B2 game scale (`../actions/README.md`): the
approved guard idle's helmet top sits 84.5 px above the pivot, as the native Pikeman's does (84-85 px,
carrier doc). Native sprites import at 64 px per unit, and so does this atlas, so one sprite pixel is
one native pixel on screen and the Hoplite stands at the Pikeman's height. The mask's green ramp
therefore uses the native slope unchanged (2.23457 per pixel). Measured: the idle's helmet top is
84.8-86.2 px, the walk's 82.1-87.6 px.

**Camera and pivot.** Orthographic, 30 degrees above the ground, looking from -Y. Every frame of the
unit uses one 384 x 384 canvas, with the ground origin `(0, 0, -0.004)` projected to the whole pixel
(192, 144) from the bottom-left. The pivot is never recentred. The renderer measures every pose
(body and shadow) before rendering and stops if anything would come within 2 px of the edge; the
finisher checks the real pixels again. Facings turn the rig by (3 - native) x 45 degrees; the camera
and lights never move.

**Render.** Cycles CPU, 64 samples (adaptive sampling off), no denoising, 0.75 px filter, Standard,
Look None, transparent film, fixed seed. The mask pass uses one emission override material in Raw.

**Lighting (provisional, the author decides).** `native-v7` from `LIGHTING.md` is the default: the
Expansion rig scaled from donor units (x 0.01 m, energies x 1e-4). Its key projects to 131.6 degrees on
screen. On this model the rim-shading estimate reads 118.9 degrees. `hoplite-b` (key further left and
lower, stronger front fill and ambient) reads 135.4 degrees, the native mean, with softer rim contrast.
Both are in `review/lighting_test.png`, with the calibration table in `review/lighting_measure.json`.
The estimate leaves out the shield and spear, which native units don't have.

**Finish.** Ground shadow = the posed mesh without the spear, sheared to (x + 0.035 z, y - 0.09 z),
rasterised as one union at 3x, Lanczos down, black at alpha 149/255, under the body. No outline. The
Ranger's body sharpening is available (`--body-finish`) but off.

**Team colour (PROVISIONAL, the author's open decision).** Default region: the shield's painted face
(material `team_colour` on `Byzantine_Left_Forearm_Shield`), set in `sprite_config.json` as a list of
`{object, material}` or `{object, vertex_group}` regions. Team faces render as a bright neutral grey
that keeps the paint texture's light/dark variation, because the game multiplies the sprite by the
player colour. Mask R marks them, weighted by body alpha / final alpha, so shadow and edge pixels take
no tint. G is the native cutaway ramp; B is 0; A equals the colour alpha.

**Atlas.** 2048 px wide, 2 px gutters, shelves by height, power-of-two height, Unity bottom-left rects,
pivot per rect (always a whole pixel). Identical crops share one rect. Frames are named by carrier
slot: `body_pikeman-N`, and `body_pikeman-Nx` for the walk alternates.

**Props placed per phase (deaths, sit).** Where a state saves its spear and shield transforms
(`props_armature_space_4x4_row_major`), the renderer applies them (`"extras": "props"` in the config).
For the deaths it also rebuilds the arrow and the phase-24 blood pool with `b2_death.py`'s own functions
and saved parameters; the blood pool casts no shadow. The dig (`"extras": "dig"`) rebuilds the shovel
(from the saved `shovel` parameters) and the soil with `b2_dig.py`'s constructors and applies every
object's saved per-phase frame and visibility through `b2_common.PhaseObjects`, as the builder renders
them. Smoke tests: 6 death frames, 2 sit, 2 celebrate (nothing extra needed), 4 dig. The manifests
record the SHA-256 of `b2_death.py` and `b2_dig.py`, since their module constants (the soil sizes) are
used as they stand.

## Checks (`index/validation.json`)

| Check | Result (2026-09-25, 478 frames) |
|---|---|
| Every carrier slot filled exactly once | **FAIL, as expected:** 478 / 1,270 filled, no duplicates. Missing: celebrate 64, sit 32, dig 120, deaths 576 (all built in `../actions/b2/` now; not rendered in this round) |
| One camera, scale and pivot for every frame | PASS |
| Render settings as briefed | PASS (64 samples throughout) |
| No frame touches the canvas edge | PASS, smallest margin 61 px |
| Facing order: the shield on his left (facing 3 screen right, 7 screen left, nearer the camera at 5 than at 1, and the image agreeing with the geometry) | PASS, 86 poses |
| Helmet at native height | PASS: idle 84.8-86.2 px, walk 82.1-87.6 px |
| Mask: A = colour A, B = 0, no team colour on shadow-only pixels, mask pass aligned with the beauty | PASS |
| Shadow: spear excluded, alpha 149 | PASS |
| Walk `x` frames halfway (pixel change p to x over p to p + 1) | PASS: 10th percentile / median / 90th percentile 0.448 / 0.494 / 0.551 (native 0.43 / 0.50 / 0.57) |
| Atlas: whole-pixel pivot in every rect, exact pixel round trip | PASS; 2048 x 4096, 478 unique images |

**Against the native Pikeman** (numbers only, carrier doc). Native rects carry a 0-52 px margin; ours
are tight, so compare the tops.
- Idle: the spear tip reaches 136-137 px above the pivot (native pike 108-110).
- Walk: our spear is carried upright, top median 140.5 px (native 89.5, the pike carried low).
- Melee: tops median 85.5-88.5 px (native 79-91.5).

The Hoplite matches the Pikeman's body height; only the upright spear makes his sprites taller.

## Open

- **Lighting verdict** (native-v7 or hoplite-b, or a retune): `review/lighting_test.png`.
- **Team-colour region** (provisional: the shield face).
- **The final action set:** celebrate, sit and dig are now in `../actions/b2/`. The final grip and the
  skirt fix are still to come, and they change every pose. Then rerun the whole unit (about 2.4 s per
  frame, about 50 min for 1,270). Every state is supported now.
- **Spear readability:** the shaft is about 1 px wide at native size. It reads, but is faint at facings
  1 and 5. The playbook's render-copy shaft thickening is available but not applied.
- **Canvas for deaths:** in the smoke test, corpse frames came within 21 px of the 384 px canvas edge.
  The pre-pass will ask for a larger canvas if any death frame needs one.

## Review images

Committed in `review/`:
- `lighting_test.png` and `lighting_measure.json`;
- `<block>_sheet_1x.png` (8 facings x phases, native size, red player colour, rows registered on the
  pivot);
- `formation_native.png` and `formation_3x.png` (10 Hoplites, two teams, plain earth).

Local only (`out/review/`, ignored): `<block>_sheet_3x.png` (nearest neighbour), and
`<block>_carrier_timing.gif` (all facings at the carrier's tables, 40 updates per second, walk = 2
updates on the primary + 1 on the `x`).
