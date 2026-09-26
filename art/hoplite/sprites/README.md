# Hoplite sprites

Turns the Hoplite's finished Blender actions (`../actions/b2/*.json`) into game sprites for Stronghold
Crusader: Definitive Edition, filling the Pikeman carrier's 1,270 slots
([`../CARRIER_PIKEMAN.md`](../CARRIER_PIKEMAN.md)). Method from
[`ANIMATION_PLAYBOOK.md` 5.9](../../ANIMATION_PLAYBOOK.md#59-export-to-sprites). The code reuses the
paused Expansion mod's render, finish and pack scripts (the author's own project, `..\..\..\..\ranger-sprite-prototype\`);
none of its donor models, textures or extracted game sprites are used, and no game file is read.

**Status (2026-09-25): preview v1. All 1,270 slots are rendered and every validation check passes.**
- Inputs: hoplite-actions' power-grip states (945ad5f, c73ca9e) and the revised celebrate (4785437),
  with `hoplite-b` lighting and 1.4x shafts.
- Still to come: the skirt fix (mostly deaths, sit and dig); celebrate may be revised again. Only those
  states will be re-rendered.
- The team-colour region is still open (see [Open](#open)).

## Run

Headless Blender 4.4 only, through the runner (hidden, `-t 2`, `--factory-startup`, BelowNormal priority):

```powershell
pwsh -File art\hoplite\sprites\run_sprites.ps1 -LightingTest            # lighting test sheet
pwsh -File art\hoplite\sprites\run_sprites.ps1 -ShaftTest               # shaft before/after, facings 1 and 5
pwsh -File art\hoplite\sprites\run_sprites.ps1 -Blocks walk,walk_x,idle,melee_up,melee_level,melee_down,dig,sit,death_back,death_back_arrow,death_forward,celebrate
pwsh -File art\hoplite\sprites\run_sprites.ps1 -Blocks sit,dig          # re-render some states; pack and review all
pwsh -File art\hoplite\sprites\run_sprites.ps1 -SkipRender              # re-finish, re-pack, re-review
```

The whole unit takes about 55 minutes (about 2.6 s per frame for both passes). Before a long run,
`render_sprites.py -- --geometry-only --blocks ...` checks every pose against the canvas in about a
minute without rendering.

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
pose.
- **Grip:** each state is re-seated in the power grip at the height on the shaft its builder used
  (`checks.grip_height_m`: walk 1.1246 m, the others the grip file's 1.1549 m). The renderer checks
  that the state's digit pose is the grip file's.
- **Refusals:** a state JSON built on another base.
- **Provenance:** each raw manifest records the SHA-256 of the base, both helper modules and every state
  JSON it read.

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

**Lighting: `hoplite-b`** (the team lead's pick, 2026-09-25; provisional until the author sees it in game).
- Starting point: `native-v7` from `LIGHTING.md`, the Expansion rig scaled from donor units (x 0.01 m,
  energies x 1e-4). Its key projects to 131.6 degrees on screen.
- `hoplite-b` moves the key further left and lower and strengthens the front fill and the ambient.
- Measured with the `LIGHTING.md` rim-shading estimate on walk phase 0:
  - `hoplite-b`: 138.6 degrees (R 0.96), rim/interior 0.263; 139.1 degrees with unthickened shafts.
  - `native-v7`: 123.1 degrees, rim/interior 0.481.
  - Native units: mean 135.4 degrees, Pikeman 137.6, rim/interior 0.138.
- The estimate takes its outline normals from the whole silhouette and fits only pixels at least 2 px
  from the shield and spear, which natives don't have. Cutting them out of the silhouette instead
  invented edges and made the result move with the shaft width.
- Sheet: `review/lighting_test.png`; calibration table: `review/lighting_measure.json`.

**Shaft readability (render copy).** Following the playbook's "Props at sprite size" and the team lead
(2026-09-25), the wooden shafts of the spear and the shovel are 1.4x their diameter in the render. Only
the shaft faces scale, radially about the prop's own axis; the spearhead with its socket, the butt ferrule
and the shovel's collar and blade keep their size. The model file is never saved.

| | Before | After (1.4x) |
|---|---|---|
| Spear shaft, geometry (diameter x 57.37 px/m) | 1.72-1.89 px | 2.41-2.65 px |
| Spear shaft as rendered, facing 1 (median of 4 frames) | 1.73 px | 2.38 px |
| Spear shaft as rendered, facing 5 (median of 10 frames) | 1.75 px | 2.47 px |
| Shovel shaft, geometry | 1.95 px | 2.73 px |

"As rendered" integrates the spear's coverage across the shaft wherever it stands clear of the body.
The full list is in `review/shaft_measure.json`. Even the thin shaft already had fully opaque pixels
(peak alpha 1.0). The unchanged fittings are now at or below the shaft's width: socket 1.95-2.07 px,
ferrule up to 2.18 px, shovel collar 2.63 px.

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
used as they stand. A render group may mix blocks, as the tests do. Each block's extras start hidden,
apply only to that block's frames, and are reset when the block changes. A validator check confirms
that plain blocks render only the base mesh set.

## Checks (`index/validation.json`)

| Check | Result (preview v1, 2026-09-25, 1,270 frames) |
|---|---|
| Every carrier slot filled exactly once | PASS: 1,270 / 1,270, no duplicates, no unknown names |
| One camera, scale and pivot for every frame | PASS |
| Render settings as briefed; the decided look (`hoplite-b`, 1.4x shafts) on every block | PASS |
| No frame touches the canvas edge | PASS, smallest margin 20 px (the corpses' spears) |
| Facing order: the shield on his left (facing 3 screen right, 7 screen left, nearer the camera at 5 than at 1, and the image agreeing with the geometry) | PASS, 213 poses (poses whose shield is off the arm are left out) |
| Helmet at native height | PASS: idle 84.8-86.2 px |
| Mask: A = colour A, B = 0, no team colour on shadow-only pixels, mask pass aligned with the beauty | PASS |
| Shadow: spear excluded, alpha 149 | PASS |
| No stray objects: plain blocks render the base 19 meshes; extras blocks only add their own | PASS, all 1,270 counted |
| The sprites reproduce the builders' spear placement (butt height range) | PASS within 0.1 mm: idle, walk (+ `x`), melee x3, celebrate |
| Walk `x` frames halfway (pixel change p to x over p to p + 1) | PASS: 10th percentile / median / 90th percentile 0.457 / 0.497 / 0.544 (native 0.43 / 0.50 / 0.57) |
| Atlas: whole-pixel pivot in every rect, exact pixel round trip | PASS; 2048 x 16384, 1,270 unique images |

**Against the native Pikeman** (numbers only, carrier doc). Native rects carry a 0-52 px margin; ours
are tight, so compare the tops (median / max px above the pivot).

| State | Ours | Native Pikeman | Why ours differ |
|---|---|---|---|
| Idle | 134.5 / 135 | 108 / 110 | the spear stands upright |
| Walk | 141 / 157 | 89.5 / 120 | the pike is carried low |
| Celebrate | 147 / 177 | 111 / 135 | the spear is pumped overhead |
| Sit | 131 / 134 | 98 / 102 | the spear is planted upright |
| Dig | 137 / 156 | 72 / 95 | the spear is planted beside him |
| Melee (up, level, down) | 87.5-96 / 123-150 | 79-91.5 / 128-130 | melee matches |

The Hoplite matches the Pikeman's body height; the upright spear makes most of his sprites taller.

## Open

- **Team-colour region** (provisional: the shield face).
- **Skirt fix and celebrate:** garment-fix's skirt rework affects mostly the deaths, sit and dig;
  celebrate may be revised again. Re-render only those states: `run_sprites.ps1 -Blocks ...` renders
  them, then re-packs and re-reviews everything.
- **Spear height:** the upright spear makes the Hoplite taller than the Pikeman (see above). This is a
  design point for the author; the carry stays as it is.
- **Atlas size:** 1,270 crops need 17.1 Mpx, so the smallest power-of-two atlas is 2048 x 16384 or
  4096 x 8192, about 51 % full. Other options are a non-power-of-two 2048 x 9024 (92 % full) or two
  2048 x 8192 pages. Which the runtime prefers is for the loader side to decide.

## Review images

Committed in `review/`:
- `formation_native.png` and `formation_3x.png`: 19 Hoplites in every state, two teams, plain earth;
- `all_states_overview.png`: every state's full sequence in one facing, native size;
- `<block>_sheet_1x.png` for all 12 blocks: 8 facings x phases, native size, red player colour, rows
  registered on the pivot, long rows wrapped;
- `lighting_test.png` and `lighting_measure.json`;
- `shaft_test.png` and `shaft_measure.json`.

Local only (`out/review/`, ignored, about 33 MB):
- `<block>_sheet_3x*.png` (nearest neighbour; split into facings 0-3 and 4-7 where the rows are wide);
- `<block>_carrier_timing.gif`: all facings at the carrier's tables, 40 updates per second. The walk
  shows 2 updates on the primary and 1 on the `x`; the deaths use a 4 x 2 grid.
