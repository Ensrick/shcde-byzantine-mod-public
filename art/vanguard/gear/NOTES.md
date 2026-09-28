# Vanguard gear: the javelin, sword and shield, the metal, the kits

Three downloaded models the author picked for the Vanguard, each swapped onto the Vanguard's props at render
time and never saved into a committed `.blend`, and the render-time layer that puts his gear together: the
metal's look, the shield-hand bundle on its new socket, the throw from the ready hold and the javelin-count
kits. The credits are in [`CREDITS.md`](../../../CREDITS.md).

- [The sulitsa javelin](#the-sulitsa-javelin) (with its grip binding)
- [The Magpie sword](#the-magpie-sword)
- [mypPi's kite shield](#mypPis-kite-shield) (team colour)
- [The metal](#the-metal) (both renderers)
- [The shield-hand bundle](#the-shield-hand-bundle) (the spares' new socket)
- [The javelin-count kits](#the-javelin-count-kits) (and the deaths in every kit)
- [Rendering with all of it, and the atlas](#rendering-with-all-of-it-and-the-atlas)
- [PolyNex's war helmet, for the author's review](#polynexs-war-helmet-for-the-authors-review) (a
  candidate: not in any render but its own review)
- [Look 2](#look-2-the-helmet-the-lamellar-to-the-belt-the-coats-team-colour-the-browns-the-grip-and-the-scabbard)
  (VANGUARD_LOOK=2, for the author's review: the war helmet, the lamellar to the belt, the coat's team colour, the
  browns, the spares in the fist, the belt scabbard)

`vanguard_gear.install(team)` puts all of it on the open file (`use_gear.py` runs it as a `--python`
pre-script). Every module takes its part off before any save and puts it back after, so a script that
saves the `.blend` saves only Sol's props: a test save with everything on found no model data, no action
built here, the spares on Sol's socket and Sol's throw path in the copy.

# The sulitsa javelin

The author (2026-09-27): "The Sulitsa is what we want to use for the Vanguard's javelins." It replaces
every Vanguard javelin: the one in the throwing hand, the spares in the shield hand in every kit, the one
thrown in the throw and the deaths' falling copies.

## Source

| | |
|---|---|
| Model | "Javelin Medieval" by diolator (CGTrader), https://www.cgtrader.com/free-3d-models/military/other/throwing-weapon-medieval (profile https://www.cgtrader.com/designers/diolator) |
| Licence | CGTrader Royalty Free License, No AI variant |
| Downloaded file | `sulitsa.FBX`, 109,037 bytes, SHA-256 `89ad198d98775aee732663d7d1e3f320385ff24af35b1071dcee14dc025d8393`: ASCII FBX 7400 (FBX SDK 2016.1), Z up, centimetres |
| What it holds | one mesh `sulitsa` (192 vertices, 366 faces, one UV map) with one flat grey material: a round wooden shaft with a rounded butt, an iron socket and a narrow leaf blade; 2.029 m long |

`ango.FBX` in the same folder was passed over by the author.

### Licence handling

- The licence lets us use the model in an end product (rendered images and game sprites) and forbids
  passing the model on. The No AI variant also forbids training AI on it; we only render it.
- `gear/_source/` is git-ignored. It holds the converted file and `prepared/` (the framed mesh and its
  measurements). The original in Downloads is only read.
- `Vanguard_Actions.blend` keeps the procedural javelin (`build_vanguard.javelin`). `sulitsa.install()`
  swaps the model's mesh onto the javelin props for a run and registers a save handler: before any save
  it puts the saved meshes back and removes the model's meshes and materials (`sulitsa.strip()`), and
  after the save it swaps the model on again. So a build script that saves the `.blend` with the model on
  still saves only the procedural javelin. A test save (swap on, save a copy, reopen it) found no model
  mesh or material in the copy and the seven props on their procedural meshes.

## Preparing the model

- **Conversion** (`convert_sulitsa.py`, Blender 5.2: 4.4's importer refuses ASCII FBX): read with
  `bpy.ops.wm.fbx_import` and written as `_source/sulitsa.glb` (12,948 bytes; the mesh 2.029 m along x,
  31 mm across).
- **Frame and size** (`prepare_sulitsa.py`, Blender 4.4, to `_source/prepared/sulitsa.blend` and
  `sulitsa.json`):
  - scaled uniformly, ×0.84284, to the old javelin's **1.71 m**; no proportion is changed;
  - the frame is `build_vanguard.javelin`'s: the origin on the shaft's axis **0.76 m** from the butt,
    where the right fist and the shield-hand bundle hold it; +Z along the shaft to the point, which ends
    at +0.95 m and the butt at -0.76 m as before; +X across the blade's width;
  - the vertices the glTF split at UV seams are merged back (98), and the UVs are kept.
- **Material:** the grey is replaced by wood on the shaft and its butt cap and iron on the socket and the
  blade (the model's loose parts). On the props they become the Vanguard's own `Vanguard_Javelin_Wood`
  and `Vanguard_Weapon_Steel`, the old javelin's colours.
- **Grip binding** (the lead, 2026-09-27: "Add a leather binding about 31 mm across, over the fist's
  width, and confirm the grip gate passes"): a leather tube 31 mm across from 60 mm below the grip's
  centre to 56 mm above it (the B3 fist spans 54 mm below and 49 mm above), eased onto the shaft over its
  last 4 mm at each end, in the Vanguard's `Vanguard_Shield_Leather`. The shaft's own faces under it are cut
  away (24 faces): the gate measures the first surface out from the axis, and a shaft left inside read as
  the grip. **The right fist's gate** (`art/tools/grip_enclosure.py`) **passes in all 34 frames checked**
  (`grip_check.py`, `gear/grip_check.json`: every fourth phase of the idle, walk and run, and the throw's
  phases 12-19, from the cock to the release): the palm 0.93 mm off the binding, the finger pads -1.51 to
  +2.91 mm, the deepest finger 1.74 mm in (the limit is 2), wrap 254 degrees (200 needed). Without the
  binding it failed on palm contact, finger wrap and wrap.

| | Old procedural javelin | The sulitsa at 1.71 m |
|---|---|---|
| Shaft | 33 mm across the corners of its 10 sides (31.4 mm across the flats), even | 25.7 mm at the butt, 25.2 mm at the grip, 21.1 mm under the socket |
| Head | a 0.20 m cone, 70 mm across | 0.188 m from the socket: a 0.12 m socket and a leaf blade 27.6 mm wide and 3.8 mm thick |
| Butt | a 0.05 m iron spike | rounded wood |
| At 57.37 px/m | head 11.5 px long, 4 px wide; shaft 1.9 px | head 10.8 px long, 1.6 px wide; shaft 1.45 px |

**At game scale the head no longer reads as a blade.** It shows as a light grey tip about 11 px long, as
thin as the shaft; the old cone showed as a triangle 4 px wide. The proportions are left as the model has
them until the author decides (widening only the blade is one option).

## Look check, 2026-09-27

- `review/javelin_old_new_sheet.png` puts the old and new javelins side by side:
  - alone at 300 px/m and at game scale, over a 1 m bar;
  - in the idle's javelin kit, in the three-quarter view and game facings 1 and 3;
  - the right fist, the shield-hand bundle and the head, close up.
- `review/idle_sheet.png` and `review/idle_game_timing_40fps.mp4` are the idle re-rendered with the
  sulitsa, both kits as before (the sword kit shows no javelin).
- `gear/javelin_check.json` holds the numbers over all 32 idle phases, old and new:
  - **The javelin in the right hand** touches nothing: body, arms other than the right hand, the shield or
    the spares.
  - **The right fist** (`art/tools/grip_enclosure.py`'s gate at the grip): the fist is shaped for the
    old shaft, where the gate fails on overlap: the fingers sit up to 2.55 mm inside it. On the
    sulitsa's 25 mm shaft the fist is loose: the palm is 4.0 mm off the shaft and the finger pads 1.4 to
    5.9 mm, so the gate fails on palm contact, finger wrap and wrap (168 degrees, 200 needed). The gap is
    under a pixel in the reviews (130-180 px/m) and at game scale. A leather grip binding about 31 mm
    across, over the fist's width, would close it without changing the model's proportions. (Since done:
    "Grip binding" above.)
  - **The spares in the shield hand** cross the kite shield's board, the left padded sleeve and the left
    hand in every phase, **as the old javelins did** (they also crossed each other). The bundle stands
    vertical while the shield leans back about 7 degrees, so spare B's axis runs inside the board from the
    fist to 0.45 m above it, and the shafts pass through the board's top edge. This is the bundle's socket
    placement (`build_vanguard.py`), not the javelin. (Since moved: ["The shield-hand
    bundle"](#the-shield-hand-bundle).)
- The look check re-rendered only the idle; every state has since been re-rendered with all the gear
  ([below](#rendering-with-all-of-it-and-the-atlas)).
- **The flying javelin** (the tracker's "Projectile art: TODO (javelin)"): the same prepared mesh would
  serve, rendered at the projectile's angles. At game scale it is a line about 98 px long and 1.5 px wide
  with its 11 px grey tip; whether it needs a little more width in flight is for that task.

## Commands (the javelin)

From the repository root, one Blender process at a time, headless at BelowNormal priority
(`art/vanguard/run_blender.ps1` or an equivalent `Start-Process` runner).

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' --background --factory-startup --python-exit-code 1 --python art/vanguard/gear/convert_sulitsa.py -- "$HOME\Downloads\sulitsa.FBX"
blender --background -t 2 --factory-startup --python-exit-code 1 --python art/vanguard/gear/prepare_sulitsa.py
blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend --python art/vanguard/gear/javelin_compare.py
py -3 art/vanguard/gear/compose_javelin_compare.py
blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend --python art/vanguard/gear/use_sulitsa.py --python art/vanguard/render_core.py -- idle
py -3 art/vanguard/compose_core.py idle
```

# The Magpie sword

The author (2026-09-27): "I found a good sword in FBX format you can use for the Vanguard." It is his
melee sword in every state: the thrust and the swing, the sword kit's walk, run and idle, and the deaths'
falling copy (DESIGN.md: in melee he always uses the sword).

## Source

| | |
|---|---|
| Model | "Magpie" by Tom McGrath (Sketchfab), https://sketchfab.com/3d-models/magpie-bff50e86e527454bb9c6894b3c12c859 (profile https://sketchfab.com/TomMcGrath): a fantasy arming sword, real-world scale |
| Licence | Sketchfab Free Standard: use in the game and in renders; no redistribution of the model; credit not required (we give it) |
| Downloaded file | `magpie.zip`, 9,229,021 bytes, SHA-256 `285e3eab7597cea2386f7cdfea8bd5f65b3cf5ef73764e1c13efbe588a69ffc3`: `source/Magpie.zip` (SHA-256 `cebfe2ece262ab8d6ec14e728232bb71b439e60d2d39df246db85da6fc179962`, holding `Magpie.fbx` (binary FBX, which Blender 4.4 reads), `.obj` and `.stl`) and 2048 px `Magpie_Base_Colour`, `Metallic`, `Normal` and `Roughness` textures |
| What it holds | one mesh (1,205 vertices, 2,260 faces, one UV map): a blade with a fuller, an engraved guard with a green stone, a leather grip bound with wire and a ring round its middle, and a flared pommel; 0.944 m from pommel to point |

Both zips are unpacked into `gear/_source/magpie/`; the download in Downloads is only read.

## Preparing it (`prepare_magpie.py`, to `_source/prepared/magpie.blend` and `magpie.json`)

- **Size:** its own, 0.944 m (the old sword 0.99 m); the guard is 0.159 m wide (old 0.26 m).
- **Frame** (`build_vanguard.sword`'s): the origin on the grip's axis at the fist's centre, +Z to the point,
  +X along the guard. The B3 fist spans 10.3 cm along a grip (the palm's heel 54 mm below its centre, the
  index finger 49 mm above) and the Magpie's grip, from the pommel's top to the guard's arms, is 12.0 cm,
  so the origin is put 15.5 mm below the model's own (the ring), where the fist clears both by about 8 mm.
  The pommel's end is then 0.116 m below the fist's centre and the point 0.828 m above it (old: 0.19 and
  0.80 m).
- **Grip:** round, **31 mm across**, from the pommel's neck to the guard's centre block (its oval
  section was 23-34 by 14-17 mm), easing back over 6 mm at each end. The lower wrap was one band of faces,
  so the grip is first cut every 5 mm along its axis; each vertex keeps its angle round the axis, so the
  texture follows. The ring round the grip, under the middle finger, is removed (180 vertices): made
  round with the grip it would lie inside it, facing inward.
- **Material:** the base colour texture, downscaled to 1024 px and packed; the metallic, roughness and
  normal maps are dropped (Workbench shows colour only). At game scale the sword is 54 px long and the
  guard 9 px wide: a light blade with a dark hilt.
- **On the props:** `magpie.py` swaps it onto `Vanguard_Sword` and `Vanguard_Death_Sword` (and the shared
  motions' `SM_Vanguard_Sword_Sheathed`, whose scabbard is built to its blade: `vanguard_gear.scabbard_fit`)
  and strips it before any save, as `sulitsa.py` does the javelins. A test save with both models on found
  no model mesh, material or image in the copy.

## Look check, 2026-09-27

- `review/sword_old_new_sheet.png`: the old and new swords alone at 300 px/m and at game scale over a
  1 m bar, the thrust's guard (phase 1) and contact (12) in the three-quarter view and game facings 1 and
  3, and the fist and the hilt close up.
- `review/sword_thrust_sheet.png` and `review/sword_thrust_game_timing_40fps.mp4`: the thrust re-rendered
  with the Magpie (`render_melee_b3.py -- sword_thrust` after `use_magpie.py`). The swing is not re-rendered.
- `gear/sword_check.json`, over the 16 thrust phases:
  - **Crossings:** the Magpie touches nothing (body, arms away from the right hand, the shield); the old
    sword touched the lamellar plates in one phase.
  - **The right fist** on the round grip, measured straight (a vertex's distance from the sword's axis
    less 15.5 mm, over the fist's width): the palm 0.93 mm off it, the fingers 0.98-1.82 mm into it, within
    the gate's 2 mm, the thumb over the index finger. The hold is the same in every phase: the sword rides
    the hand.
  - **The gate** (`art/tools/grip_enclosure.py`, given the grip alone): passes at phases 1 and 16. At 8
    and 12 it fails on overlap, reading one point of the palm 44 mm and one of the middle finger 25 mm
    "inside", for the same hold: the gate takes inside and outside from the normal of the nearest face,
    which misreads hand points far from the grip on this mesh. The old sword's 34 mm grip fails it on
    overlap in every phase (fingers up to 4 mm in).

## Commands (the sword)

```powershell
py -3 -c "import zipfile; zipfile.ZipFile(r'$HOME\Downloads\magpie.zip').extractall('art/vanguard/gear/_source/magpie'); zipfile.ZipFile('art/vanguard/gear/_source/magpie/source/Magpie.zip').extractall('art/vanguard/gear/_source/magpie/source')"
blender --background -t 2 --factory-startup --python-exit-code 1 --python art/vanguard/gear/prepare_magpie.py
blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend --python art/vanguard/gear/sword_compare.py
py -3 art/vanguard/gear/compose_sword_compare.py
blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend --python art/vanguard/gear/use_magpie.py --python art/vanguard/render_melee_b3.py -- sword_thrust
py -3 art/vanguard/compose_vanguard.py
```

# mypPi's kite shield

The lead (2026-09-27), for the author: "I just got a way better kite shield for the vanguard", in place of
the sheffrator pick; "Make sure the shield surface uses team color for the non metallic parts" (the
author). It is his shield in every state: on his arm, the sword attacks' own copy, the deaths' falling
copy and the shared motions' one on his back.

## Source

| | |
|---|---|
| Model | "Kite Shield / Каплевидный Щит" by mypPi (Sketchfab), https://sketchfab.com/3d-models/kite-shield-bbf1b93fed3549c99ec673cf07578f77 (profile https://sketchfab.com/mypPi) |
| Licence | CC BY 4.0: use and change it with credit (`CREDITS.md`, with our changes) |
| Downloaded file | `kite-shield.zip`, 79,890,133 bytes, SHA-256 `281e10783946c4dc3c73e4155033ef9a6eee4e94eb4e65164a5f072361617729`: `source/untitled.fbx` and, per part, albedo, AO, metallic, normal and roughness textures |
| What it holds | one shield in six materials: the face's leather, the wooden back, a leather arm pad and straps, an iron rim, and the boss with its rivets; 4.82 units tall |

Unpacked into `gear/_source/kite_shield/` (git-ignored, as the other downloads); the zip in Downloads is
only read.

## Preparing it (`prepare_kite_shield.py`, to `_source/prepared/kite_shield.blend` and `kite_shield.json`)

- **Size:** scaled uniformly (x0.24255) to the old shield's height, **1.17 m** from point to top; it comes
  out 0.528 m wide (old 0.63 m) and 0.157 m deep with its boss and straps. At game scale it is 67 px tall
  and 30 px wide.
- **Frame** (`build_vanguard.kite_shield`'s, so it hangs on the old arm frame, `left_forearm_kite_strap`):
  +Y out of the face, +Z up, +X across. The origin is the arm pad's centre with the crossed strap toward
  the hand, the pad's back 10 mm behind it (1.5 cm in front of the old board's back face, which the padded
  sleeve dipped into). The board is curved: 10 mm behind the origin's plane at the middle, 56 mm at the
  edges; the boss stands 66 mm out (old 115 mm). The model's straps sit high on its board, so on the same
  arm frame it reaches 0.17 m lower than the old shield (z -0.82 to +0.35 m; old -0.65 to +0.52 m).
- **Textures:** each part keeps its own base colour, downscaled to 1024 px; the AO, metallic, normal and
  roughness maps are dropped. The rim and the boss take a steel sheen, metallic 0.9 and roughness 0.3 on
  both the node and the viewport values: at game scale, single and double-pixel glints in Cycles, none in
  the Workbench reviews ([The metal](#the-metal)).
- **Team colour,** as the Cataphract's plume (`art/cataphract/b3/cat_common.py`): the face leather, the
  back's wood, the arm pad and the straps are team colour. Their materials and the shield objects carry
  `team_colour = 1` (what the atlas's mask pass marks), and each material has two images: **neutral**,
  the texture's own brightness as grey with its middle at the plume's albedo (0.67 linear) and its spread
  softened (to the power 0.5), for the atlas's colour pass; and **sample**, that grey as the game tints it
  in palette 1 (mask strength 0.76), for the reviews. The leather's and wood's grain stays as light and
  shade. `shield.install(team)` shows one; `vanguard_gear.install` takes the team from `VANGUARD_TEAM`
  (`neutral`, else `sample`).
- **On the props:** `shield.py` swaps it onto `Vanguard_Kite_Shield`, `Vanguard_Kite_Shield_Melee`,
  `Vanguard_Death_Shield` and `SM_Vanguard_Kite_Back`, and strips it before any save.
- **On his back** (the shared motions, `sm_common._stow`): raised 0.17 m so it spans the old shield's
  height there, and the three javelins and the sheathed sword strapped over it brought 49 mm closer, to
  rest on its shallower boss (`vanguard_gear.stow_fit`). Its arm straps stand 66 mm out of its back and
  sank into his back and coat in every ladder phase (hidden under the board; the board, rim and boss
  cleared him), so the stowed copy goes without them (`shield.STOWED`), as straps would lie flat under a
  slung shield; the dig then moves it out only 10 mm to clear him.

# The metal

The author (2026-09-27): "All the troops helmets should look metallic, I see we haven't got them all with
that steel shien." The lead's metal standard for every unit (`art/NIGHT_2026-09-27.md`): helmets polished
steel at metallic 0.9, roughness 0.3, with a few single-pixel glints; Sol's lamellar toned down (about 0.6
and 0.45-0.5, "tuned until only single-pixel glints clip") so it no longer blows out into white blocks at
game scale; set at render time only (Sol's outfit `.blend` is not edited).

- **Two renderers read two sets of values.** The in-game atlas is rendered in Cycles, which reads a
  material's Principled node; the reviews in Workbench, which reads the material's viewport values (0 and
  0.4 in Sol's files, whatever the node says). `vanguard_gear.metal_look` sets both, as the Cataphract's
  `cat_common.metal_sheen` does (the same values on the same Sol lamellar materials): `SHEEN`'s materials
  get (metallic, roughness) on both and a tone on the node's base colour (Cycles only), and every other
  material's viewport values follow its node (0 and 0.8 where a texture drives them), so the reviews, with
  Workbench's specular highlight on, show what the atlas will. Everything goes back before any save.
- **Measured in Cycles with the sprite rig** (`metal_check.py`: the atlas's camera at 57.37 px/m, its
  lights and 64 samples; all eight facings of the idle's first pose and walk phase 4 in the javelin kit and
  the idle in the sword kit; a pixel is blown at 250 or more in any channel; `metal_sweep.json` for the
  candidates):

  | Part | Sol's (or the model's) values | Blown pixels in 24 views, largest cluster | Now | Blown, largest |
  |---|---|---|---|---|
  | Lamellar plates (`Sol_Lamellar_Light`, `_Dark`) | 0.83 / 0.30, 0.80 / 0.36 | 556, 16 | 0.6 / 0.5, tone 0.4 | 0 |
  | Javelins' iron (`Vanguard_Weapon_Steel`, the sulitsa's head) | 0.83 / 0.28 | 29, 5 | 0.8 / 0.45, tone 0.5 | 0 |
  | Helmet (`Sol_Vanguard_Helmet`) | 0.88 / 0.26 | 165, 7 | 0.9 / 0.3 (the standard) | 190, 8 |
  | Shield rim and boss (the model) | 0.9 / 0.3 | 25, 2 | kept | 25, 2 |
  | Magpie, mail, buckle | 0.6 / 0.45, 0.45 / 0.7, 0.72 / 0.37 | 0 | kept (viewport from node) | 0 |

  The shoulder guards (`Sol_Vanguard_Shoulder_L`, `_R`) get the lamellar's values; they sit under the
  coat's plates in these views. At the lamellar's first candidate, the Cataphract's 0.6 / 0.45 tone 0.5, 40
  pixels blew in clusters of up to 6; at 0.6 / 0.5 tone 0.45, 7 in clusters of 4.
- **The helmet at the standard 0.9 / 0.3** clips in clusters of up to 8 pixels in Cycles, about 8 pixels a
  view, as Sol's own values did; a darker tone does not shrink the clusters (tone 0.6: 70 pixels, clusters
  of 7), only a rougher surface would. It is kept at the standard so the units match (the lead). In the
  Workbench reviews it clips in clusters of up to 4. (Before the metal standard it was set, for Workbench
  only, to 0.9 / 0.55.)
- `review/helmet_steel_closeup.png`: the helmet close up in Cycles (640 px/m) with Sol's values and now,
  and the idle's eight facings at game scale (4x): Cycles before, Cycles now, and Workbench now, each
  captioned with its blown helmet and lamellar pixels. `gear/metal_check.json` has every view.

# The shield-hand bundle

The lead (2026-09-27): "Move the bundle's socket so the spares clear the board, the sleeve and each
other", and for the new shield, "make sure the javelin spares clear it". `fit_bundle.py` writes the new
socket to `gear/bundle_socket.json`; `kits.py` puts the three slot props on it for every render.

- Sol's socket stood the spares just in front of the wrist against the old flat board. On the curved new
  board they ran through it (12 mm) and through the padded sleeve (15 mm).
- A grid search (the row of three slots 33 mm apart in every place and direction, the shafts along the
  shield's height, upright or tilted 8 degrees either way, over 13 to 60 poses of the idle, walk, run and
  throw) found no room between the board and the sleeve (the sleeve reaches the board), and none in the
  curled left fist: it sits so close to his body that spares in it cross his legs in the stride and his
  helmet in the throw.
- **The new place** is beyond the wrist, behind the board's edge: the row runs from the back of his hand
  (slot B, 6 mm off it) out to the board's edge (slot C), 12 cm behind the board, the shafts along the
  shield. It is 87 mm from Sol's socket and turned 90 degrees about the shafts.
- **Clearances** (mm from each spare's axis to the surface, less the shaft's radius; `bundle_socket.json`
  per pose, over the idle, walk, run and the rebuilt throw): the board at least 22, the sleeve 34, the
  forearm 51, and the spares 66 mm apart centre to centre. The body is clear in the idle, walk and run (the
  closest: 2.8 mm, a boot in the run). In the throw's follow-through the shield presses against his side
  and spare B meets his hip, up to 10.8 mm less than a shaft's radius (the axis just outside the skin), at
  phases 24-28 of the rebuilt throw (at 24-30 of Sol's, up to 12.6 mm, where no place behind the shield did
  better than 10 mm).
- Slot A, the middle, was where Sol's throw took its javelin from. The rebuilt throw starts with the javelin
  in the right hand ([below](#the-javelin-count-kits)), so A is no longer shown.

# The javelin-count kits

DESIGN.md (the author, 2026-09-26): sprites for 3, 2, 1 and 0 javelins; one javelin ready in the throwing
hand whenever he has one; with none left he holds the sword; in melee always the sword. `kits.py`:

| Kit | Right hand | Shield hand | Walk, run, idle | Throw | Deaths |
|---|---|---|---|---|---|
| `javelin3` | the javelin | spares B and C | Sol's javelin-kit action | the javelin in hand, spares B and C | javelin guard, 4 props fall |
| `javelin2` | the javelin | spare B (by the hand) | Sol's javelin-kit action | the javelin in hand, spare B | javelin guard, 3 props |
| `javelin1` | the javelin | none | Sol's javelin-kit action | the javelin in hand | javelin guard, 2 props |
| `sword` | the sword | none | Sol's sword-kit action | none | sword guard, shield and sword |

- **Walk, run, idle:** `kits.show(n)`. **Sword attacks:** the sword kit only.
- **Throw** (the lead, 2026-09-27: "the throw must start with the javelin in the right hand. There should
  be no draw from the shield hand and no pop between idle and throw"): Sol's throw drew its javelin from
  the shield hand over phases 2-12, its phase 1 51 degrees (at the most-turned bone) from the idle that
  holds one ready. `kits.throw_action` rebuilds it in memory under the same name: phases 1-12 blend the
  idle's first pose (the ready hold) into Sol's cock (12), 13-23 are his (the draw, the release at 20,
  the follow, within 0.04 degrees), and 24-32 blend his recovery back into the ready hold. Phase 1 and
  phase 32 are the ready hold exactly, so the throw starts from the idle, loops, and hands back to it; the
  hand is empty after the release, and the next javelin is in it when the idle comes back. The largest
  bone step between phases is 23.9 degrees (Sol's 25.0). `kits.throw_path` keeps the javelin in the right
  fist (0.0 mm off it) from phase 1 to 19, then Sol's flight. The shield hand shows the kit's spares
  throughout (`kits.spares(n)`); there is no throw at 0. `throw_check.py` (`throw_check.json`) measures
  all this; its javelin touches spare B at phases 4-6 as the arms wind up (1.6-7.8 mm), and the helmet's
  back at phases 8-14 (up to 21 mm at 12, where Sol's cock already had it).
- **Deaths:** `kits.death(kind, kit)`. Sol built the arrow death in the javelin guard and the back and
  forward deaths in the sword guard; `kits.py` builds the other guard of each the way `build_deaths.py`
  built his (the same B3 fall from `art/hoplite/actions/b3/`, the arms blended out of that kit's guard,
  the body lifted off the floor, the right hand opening over phases 5-9): `Vanguard_Death_Arrow_Sword`,
  `Vanguard_Death_Back_Javelin`, `Vanguard_Death_Forward_Javelin`. Every falling prop's path is built again
  as `build_deaths.py` builds it, for the models' own ground contact and the spares' new socket
  (`Vanguard_Kit_Death_<Kind>_<Guard>_<Prop>_Fall`); each copy starts on its kit prop (0.0 mm off at
  phase 1 in all twelve). They are built in memory the first time a death is asked for (about 3 s) and
  never saved.
- **Dig, ladder, fall** (`art/shared_motions/`): the dig shows no javelins or sword (the shovel in his
  hands), so it is the same in every kit. The ladder climb and fall show the javelins strapped on his back:
  `sm_common.stow_kit(..., javelins=n)` keeps all three at 3, the outer two at 2, the middle one at 1 and
  none at 0; `sm_ladder.py -- vanguard` renders the three as `ladder_vanguard`, and `-- vanguard <kit>`
  the others as `ladder_vanguard_<kit>`.

# Rendering with all of it, and the atlas

Every Vanguard review is re-rendered with the sulitsa (bound), the Magpie, mypPi's shield in palette 1, the
metal (both renderers' values; Workbench's specular highlight on) and the rebuilt throw, in every kit
(2026-09-27):

| State | Review | Kits |
|---|---|---|
| Walk, run, idle | `review/<state>_sheet.png`, `<state>_game_timing_40fps.mp4` | 3, 2, 1, sword |
| Throw | `review/throw_sheet.png`, `throw_game_timing_40fps.mp4` | 3, 2, 1 |
| Sword thrust and swing | `review/sword_thrust_sheet.png`, `sword_swing_sheet.png` and their MP4s | sword |
| Deaths | `review/deaths_sheet.png` (all twelve at facing 1), `deaths_<kit>_sheet.png`, `deaths_game_timing_40fps.mp4` | 3, 2, 1, sword |
| Dig | `art/shared_motions/review/dig_vanguard_sheet.png` and its MP4 | one (no javelins shown) |
| Ladder climb and fall | `art/shared_motions/review/ladder_vanguard_sheet.png` (3), `ladder_vanguard_<kit>_sheet.png` (the others), and their MP4s | 3, 2, 1, sword |
| The metal | `review/helmet_steel_closeup.png` (Cycles and Workbench) | |

```powershell
# the actions file's states (Sol's render scripts, with use_gear.py first: models, metal, bundle, throw, kits, team "sample")
blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend --python art/vanguard/gear/use_gear.py --python art/vanguard/render_core.py -- idle
#   likewise "-- walk", "-- run", "-- deaths"; render_vanguard.py -- throw; render_melee_b3.py
py -3 art/vanguard/gear/compose_kits.py idle walk run deaths throw
py -3 art/vanguard/compose_vanguard.py            # the sword attacks, after render_melee_b3.py
# the shared motions (the gear is dressed inside sm_common.stow_kit)
blender --background -t 2 --factory-startup --python-exit-code 1 art/outfits/outfit_vanguard.blend --python art/shared_motions/sm_dig.py -- vanguard
blender --background -t 2 --factory-startup --python-exit-code 1 art/outfits/outfit_vanguard.blend --python art/shared_motions/sm_ladder.py -- vanguard javelin2
py -3 art/shared_motions/sm_sheet.py ladder_vanguard_javelin2
# the checks
blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend --python art/vanguard/gear/fit_bundle.py
blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend --python art/vanguard/gear/grip_check.py
blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend --python art/vanguard/gear/throw_check.py
blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend --python art/vanguard/gear/metal_check.py
py -3 art/vanguard/gear/compose_kits.py helmet
```

**For the in-game atlas** (carrier-measure's `runtime/preview/tools/unit_vanguard.py`,
`unit_vanguard_motions.py` and `unit_shared_motions.py`, rendered by `render_identity_sprites.py`):

- The prepared models must exist on the machine that renders: `gear/_source/prepared/sulitsa.blend`,
  `magpie.blend`, `kite_shield.blend` (git-ignored; rebuilt from the downloads by `convert_sulitsa.py`,
  `prepare_sulitsa.py`, `prepare_magpie.py`, `prepare_kite_shield.py`).
- `unit_vanguard.Posing` puts the gear on (`vanguard_gear.install("neutral")`: the models, the metal, the
  spares' socket, the rebuilt throw and its javelin path) and takes each death from `kits.death` in Sol's
  kit for it (the arrow death with the javelins, the others with the sword). `VANGUARD_GEAR=procedural`
  keeps Sol's props.
- The shared motions: `sm_common.stow_kit` dresses the stowed gear itself; the team colour is neutral in
  the atlas renderers without being asked (`vanguard_gear.team`: `VANGUARD_TEAM` when set, else neutral in
  `render_identity_sprites.py` and `render_unit_sprites.py`, palette 1 elsewhere).
- Team colour, as the Cataphract's plume: the kite shield's team materials carry `team_colour`, which
  `render_identity_sprites.py`'s mask pass marks red; the pages pack with `--preserve-team-colour
  --team-mask-strength 0.76`. A smoke test through `render_identity_sprites.py` (walk, idle, throw phases
  1, 12, 20 and 32, the thrust, two deaths) rendered the gear, the shield's face in the mask and its boss
  and rim out of it, and recorded the three prepared files in each block's `frames.json`.
- The javelin-count kits 2 and 1, and the deaths in the kits Sol did not build them in, need their own
  blocks (as the Varangian's loadouts: one atlas each); the calls are `kits.show(n)` (walk, run, idle),
  `kits.spares(n)` (the throw) and `kits.death(kind, kit)`, and the runtime must choose the atlas by the
  javelin count.

# PolyNex's war helmet, for the author's review

The author (2026-09-27): "I downloaded a helmet OBJ that might be useful for the Vanguard". The lead: fit it
in place of his steel helmet, his own head inside it, "No clipping into the face". What comes off, in the
author's words: "There's an extra little point protruding from the front of the War Helmet free 3d model,
can you remove that part", "The front should be pointed, but there's some extra thats sticking out",
"Remove the thin wire too". `review/war_helmet_extra_check.png` showed the raw model with the candidates
marked, then A (the visor's centre tab and the wire off) and B (the visor's barbed lower flange and the wire
off); the author picked B and kept the visor ("That looks good"). A first fit without the visor (commit
29dde69) is superseded. Then the crown: "It might be a big ask, but could we make the Vanguard helmet come to
a bit of a point on top?", "With that almost nipple-like point that I see on some pictures", with a small
reference picture (the lead: the upper third curving slightly inward into a small rounded tip about a
tenth of the bowl's width; not a straight cone, not a spike).

It is a candidate only: `vanguard_gear` does not load it, the atlas does not render it, and none of the
Vanguard's render inputs changed for it. It stops at the review sheet until the author's OK; the credits
(`CREDITS.md`, the release registry) come with the OK ([held below](#held-for-the-credits)).

## Source

| | |
|---|---|
| Model | "War helmet" by PolyNex (CGTrader, item 2558312), https://www.cgtrader.com/free-3d-models/military/other/war-helmet-b73c121d-1831-4347-81ea-12df9e6a1b84 |
| Licence | CGTrader Royalty Free License, No AI variant: verified on the item page as Firefox cached it at the download (cache entry `8F876E21302FA96B8C5341616B72DFBB3D95E902`); the file's Zone.Identifier names `secure-files.cgtrader.com/uploads/files/2558312/helmet.obj.rar` |
| Downloaded file | `helmet.obj.rar`, 1,130,065 bytes, SHA-256 `01bc21e7584d5589042062922cd15e37bbdeee92606b0270222982e7b3b754f2`: RAR5 holding `helmet.obj` (34,268 vertices, 33,296 faces, 79 loose parts) and `helmet.mtl` (one plain white material; no textures) |
| What it holds | a pointed bowl on a riveted brim band with a pointed brow, a visor plate hung from the brim over the nose, mouth and chin (pointed at the bottom, with a small centre tab on its front and a barbed flange under its point), hinged cheek plates, a neck guard, a thin wire from the centre tab up over the crown, and their rivets, hinges and straps |

Unpacked into `gear/_source/war_helmet/` (git-ignored, as the other downloads; the licence forbids passing
the model on, and the No AI variant forbids training AI on it: we only render it); the rar in Downloads is
only read. `war_helmet.install()` registers a save handler, as the other models do: before any save it
takes the helmet off and out of the file and shows his own again (`strip()`), after the save it puts it
back. A test save (the gear and the war helmet on, save a copy, reopen it) found no war helmet data in the
copy and his own helmet shown; the helmet was back on after the save.

## Preparing it (`prepare_war_helmet.py`, to `_source/prepared/war_helmet.blend` and `war_helmet.json`)

- **Units and frame:** read as the OBJ's centimetres (x0.01): 13.4 cm across, 15.5 cm front to back and
  19.5 cm tall after the parts left out, 21.2 cm with the pointed crown. +Z up, the pointed brow toward -Y,
  the origin at the brim band's centre.
- **Left out:**
  - the thin wire (its own loose part, 3,298 vertices);
  - the visor's lower flange: 896 faces, 928 vertices, 8.9 to 12.9 cm below the brim band. It is part of
    the visor's mesh, hung from the back edge of the plate's rolled lower rim along a crease of 20 edges
    (the only place the two meet; its barbs' upper edges are open). `flange()` takes the front-facing smooth
    group (faces joined across bends under 20 degrees) that reaches the visor's lowest point and every face
    joined to it, but not across that crease. What is left of the plate ends in its rolled rim, as the rest
    of its outline does, and its own pointed V is the visor's lower edge.
- **Kept:** the visor with its centre tab, rivets and straps; the bowl; the brim band with its pointed brow
  and brow clasp; the cheek plates; the neck guard; their rivets and hinges (31,102 vertices, 30,112 faces,
  78 loose parts, the crown's halved faces included).
- **The crown drawn up to a point** (`point_crown()`): only the bowl moves, each vertex straight up by a lift
  that depends on its distance r from the apex's vertical axis, so the centre ridge runs up into the point.
  The bowl's outer profile (its highest z per 0.25 of r) is kept from where its slope reaches 35 degrees
  (r 2.9 of the model's centimetres) outward; inward a flare tangent to it steepens to 38 degrees (curving
  slightly inward, like the neck of an onion dome), rounded within 0.4 of the axis, and a knob,
  0.85 * exp(-(r / 0.62)^4), sits on top, with a slight neck where it meets the flare. The apex rises 1.78
  model centimetres (3.3 cm on him); the knob is 0.85 tall (1.6 cm on him) and 1.13 wide at half its height
  (2.1 cm; the bowl is 12.6 across, so about a tenth). The lift meets the unchanged sides with no change of
  slope. The bowl's 724 edges within 1.2 of the axis are halved once first, so the knob is smooth; its two
  poles (12 edges each, one either side of the ridge) sit on the knob's rounded top and shade smoothly.
  The model's own round bowl is written too (`War_Helmet_Model_Round`, `war_helmet.ROUND`), only for the
  review's side-by-side.
- **Materials:** the shells (the bowl, the visor plate, the cheek plates and the neck guard) take the colour
  of his javelins' `Vanguard_Weapon_Steel` (0.64, 0.69, 0.73), the fittings (the brim band and its rivets,
  the brow clasp, the visor's centre tab, rivets and straps, the hinges) his `Vanguard_Dark_Steel` (0.33,
  0.37, 0.41); smooth shading.

## The fit (`fit_war_helmet.py`, to `war_helmet_fit.json`)

- On his head bone (`Head`). His helmet (`Byzantine_Fitted_Helmet`: the bowl and the mail) is hidden while
  it is on; his head, eyes and eyebrows stay.
- The smallest scale (1.30 to 2.20 in steps of 0.02) and a place (the brim band's centre within 4 cm of his
  bowl's rim centre, up and forward, in 5 mm steps) at which his whole head (face with his nose and chin
  under the visor, skull, jaw and neck; not its two stray vertices), eyes and eyebrows are 4 mm or more from
  the helmet in all six poses below at once. His head is sampled over its whole surface (2.5 mm apart on
  every triangle, 146,591 samples once the six poses are brought into the head bone's frame), not only at
  its vertices: the first fit tested every other vertex at the idle only, and with the visor on it passed a
  place where the plate crossed his face's triangles (10 crossing pairs at the idle, more in the throw and
  thrust) with every tested vertex clear. Candidates are tried from the smallest scale and,
  at each scale, the least move; the first that clears everything is the fit (8,564 tried).
- **The fit: 1.88x** the model's centimetres (25.2 cm across, 29.2 cm front to back, 39.9 cm tall with the
  visor, the neck guard and the point; 1.62x without the visor), the brim band 40 mm above his old bowl's rim centre (the
  most the search allows) and 10 mm forward. His eyes show between the brim and the visor.
- His head's least clearance (mm), with no crossing in any pose: idle 6.4, walk phase 4 6.4, throw 12 6.5,
  throw 20 4.5, sword thrust 12 4.5, backward death 14 7.7.
- The outfit (triangle pairs crossing the helmet): none at the idle, walk, throw 12 or thrust 12. At the
  throw's release (20): his body mesh (`Male_Peasant_Body`) 68, the lamellar coat 17, its plates 6. In the
  backward death (14): the lamellar coat 10, its plates 22. The mail gorget and liner and the padded
  sleeves are clear in all six.
- Run again with the pointed crown: the same fit, place and clearances (the crown only rises away from his
  head; his crown was not what held the scale).

## The metal

Metallic 0.9 on both steels and roughness 0.65, on the node and the viewport values (Cycles and
Workbench), and the node's base colours at 0.65 of the prepared ones (Cycles only; `war_helmet.STEEL`,
`TONE`). Asked for: metallic 0.9, roughness 0.55, no clipped pixels. Over the idle's eight
facings and the throw, thrust and death frames at game scale (the sprite rig, 64 samples; blown = 250 or
more in any channel on the helmet), the most blown pixels in one view:

| Roughness | Base colour | Most blown in a view | Mean brightest channel |
|---|---|---|---|
| 0.55 | as prepared | 37 | |
| 0.55 | x0.75 | 19 | |
| 0.65 | as prepared | 34 | |
| 0.65 | x0.8 | 6 | |
| 0.75 | x0.8 | 0 | 153 (a whiter steel) |
| **0.65** | **x0.65** | **0** | **139** |
| **0.65, with the visor** (12 views: the throw's release added) | **x0.65** | **0** | **138** |
| **0.65, with the visor and the pointed crown** (the same 12 views) | **x0.65** | **0** | **139** |
| His helmet now (0.9 / 0.3) | | | 132 |

Its big smooth shells, the neck guard most, take the key light harder than his fitted helmet. 0.65 / x0.65
is the least rough with none clipped, about as bright as his helmet now. (The rows above the chosen one
were measured without the visor and while the cheek plates were still in the dark steel.) With the visor
on, 0.7 / x0.6, 0.7 / x0.65 and 0.75 / x0.65 also clip nothing (means 134, 139, 139).

## The review

`review/war_helmet_sheet.png`, rendered in Cycles as the atlas renders (the sprite rig at 57.37 px/m, its
lights and samples), with all his gear on and the shield in palette 1: the idle's guard (A01) from the
front, side and back at game scale, his helmet now beside the war helmet; the war helmet in the throw
(phases 12 and 20), the sword thrust (12) and the backward death (14); his face and the helmet close up
(640 px/m), front and three-quarter, now and with it; the visor's lower edge close up (1280 px/m, the
javelins hidden), front, three-quarter and side; the crown close up (1600 px/m, a level camera), front,
side and three-quarter, the model's round bowl beside the pointed one; and the bowl's front outline beside
the reference's, at the same bowl width (the reference traced from the author's picture, which is not kept
here; its crop ends at its widest visible row, taken as its bowl's width). Every game-scale view has 0
blown pixels on the helmet (`war_helmet_review.json`).

```powershell
# once: unpack helmet.obj.rar into art/vanguard/gear/_source/war_helmet/ (helmet.obj, helmet.mtl)
blender --background -t 2 --factory-startup --python-exit-code 1 --python art/vanguard/gear/prepare_war_helmet.py
blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend --python art/vanguard/gear/fit_war_helmet.py
blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend --python art/vanguard/gear/war_helmet_review.py
py -3 art/vanguard/gear/compose_war_helmet.py
```

`review/war_helmet_extra_check.png` (the author's pick, above) was rendered once, in Workbench, from the
raw model with the same part finding (a scratch script, not kept).

## Held for the credits

For `CREDITS.md` (varangian-gear's) and the release registry, when the author OKs the helmet, a row for
"War helmet" by PolyNex (CGTrader, Royalty Free License, No AI; the source table above), with:

Our changes to PolyNex's helmet:
- the thin wire on the crown removed;
- the barbed flange under the visor's point removed, the plate's own pointed V kept as its lower edge;
- scaled (1.88x its centimetres) and fitted to the Vanguard's head;
- the crown drawn up into a point ending in a small rounded knob (3.3 cm higher on him), the bowl's sides
  unchanged;
- given two steels (the model has no textures): the shells bright, the fittings dark, metallic 0.9 and
  roughness 0.65.

# Look 2: the helmet, the lamellar to the belt, the coat's team colour, the browns, the grip and the scabbard

The author (2026-09-27), after approving the war helmet (option B, with the pointed top): "make his lamellar vest
actually not extend below the belt"; "Maybe just he padded coat under the lamellar, so not the sleeves, just the
shoulders and skirt, make the pants on the Vanguard match the sleeves"; "let's have the boots be a darker brown,
the pants and sleeves be a slightly lighter brown"; "The extra javelins in-hand are actually not quite in the area
where his grip would be, they should be at an angle with the shield so that we see the shafts poking out from
behind the should[er, i.e. shield] on the lower side at an angle and the upper side"; "He also needs a sheath for
his sword on his belt, with his sword in the sheath when he is holding a javelin"; and "he simply will have at
most, 2 javelins in his left hand".

**The switch.** `vanguard_gear.LOOK` (`VANGUARD_LOOK`): "2", everything below, is the default since the author's OK
(the lead, 2026-09-27: "GO ... Take this as the approval of look 2"), and carrier-measure renders every state, kit
and idle clip in it; "1" is the look his atlas had before, kept for comparison (`VANGUARD_LOOK=1`). All of look 2 is
render-time: Sol's outfit files are never edited, and a test save with it on (save a copy, reopen it) found the
copy exactly as Sol's file has it (materials, slots, material indices, modifiers, vertex groups, the helmet shown,
no look-2 data), with look 2 back on after the save.

- **The war helmet** (`war_helmet.install`, [above](#polynexs-war-helmet-for-the-authors-review)).
- **The spares in the fist** (`fit_grip.py`, `grip_socket.json`; `kits.grip`). His left fingers curl round a
  channel whose axis (little finger to index) leans 25 degrees out from the shield's upright; both spares go
  through the channel's centre, turned 10 degrees further out and 8 degrees toward the board (35 from upright:
  heads up and out over the top edge, butts down and in), fanned 4 degrees either way in the board's plane. Over
  the idle, walk, run and throw: the board at least 59 mm off, his left forearm and sleeves at least 17 mm beyond
  the fist, the throwing arm far; one crossing, spare C into his hip at the throw's follow-through (phases 23-27,
  up to 6.6 mm; the old socket had 10.8 mm there). About 0.5 m of each shaft shows beyond the board's outline
  above and below the fist from the front. The butts cannot come out below the shield's point: the grip binding
  is 0.76 m from the butt and the board reaches 0.82 m below the fist, so they come out past its lower inner
  edge, in front of his legs. The kits already held at most two spares (3: two, 2: one, 1: none, 0: the sword).
- **Which shaft is which** (`shafts_review.py`; the lead, 2026-09-27: the author saw what looked like a third spare
  in the shield hand). Each kit renders only its own javelins (3: the ready one and spares B and C; 2: the ready
  one and B; 1: the ready one; spare A in none), so no shaft is doubled. The third is the ready javelin: Sol's
  guard (A01; the throw starts from it) holds it across his chest, its head over his left shoulder, by the spares'
  heads. At game scale the tops of the ready javelin and the spares were 5-6 px apart from his right (the three
  stand upright together), 13 from his left and 20 from the front (where spare B hides behind C: 13 px of it show
  to C's 126, so the spares read as one); with the angled spares and that guard, 20-23, 22-27 and 10-15 (the ready
  javelin parallel to the spares). With the guard below they are 25-27 px apart from his right, 36-43 from his
  left and 41-46 from the front. The sheet marks the ready javelin red and the spares blue, and names each kit's
  count.
- **The guard carries the ready javelin at his right side** (`idles.install_guard`; the lead, 2026-09-27: "in the
  guard (loop A), carry the ready javelin at his right side, in the throwing hand, the way loop B does", for the
  author's "at most 2 javelins in his left hand"). The javelin kit's idle, `Vanguard_Idle_Javelin`, is written in
  place of Sol's (his and its javelin path renamed `<name>_Sol` until any save): both loops on his bodies, the right
  arm in the relaxed carry ([below](#the-relaxed-idles-for-the-authors-review): the Hoplite's standing carry, the
  forearm a little above level, the javelin upright, the wrist within 7 degrees of straight), so alert and relaxed
  carry it alike. Each loop meets itself within 0.6 degrees, and the two meet within 5.5 (where he turns alert or
  relaxed). `vanguard_gear.install` writes it before kits, so the throw (`kits.throw_action`) starts from it and
  returns to it: its phases 1 and 32 are the guard's first pose (0.0 degrees). The idle's javelin clears
  everything by 34.3 mm at least (`idles_check.json`).
- **The aimed throw** (`kits.aim_arm`, `right_hold.py`; the lead, 2026-09-27: "a javelin leaving butt-first is a
  bug": from the cock through the release the javelin points at the target, along his forward, the point leading;
  the throwing hand's turn and grip changed along Sol's path at render time, his timing kept, with the cock at 12
  and the release at 20, where the game spawns its javelin). Sol's throw, and the rebuild that kept his phases
  12-23, held the point 103 degrees off his forward at the cock (to his left), swung it back through the draw and
  let it go pointing backward (166 degrees at the release), so it left butt first and turned over in the air; from
  8 to 14 its shaft ran through his helmet (`throw_check.json`, look 1). In look 2 the right arm holds the javelin
  weapon-led (`right_hold`: the fist's turn about the shaft, the elbow's swivel and the forearm's twist for the
  straightest wrist; b2_common's arm solve with the power grip's 8 degree standard). From the cock to the release
  the fist stays on Sol's path and the javelin points along his flight line (his forward, 10 degrees down): 0.0
  degrees off it from 12 to 32, the wrist within 8.5 degrees, the forearm turned 67-90 degrees. The opening (2-11)
  is arm-led (`right_hold.arm_led`): the upper arm and forearm turn from the guard's directions to the cock's, the
  forearm's twist eased between theirs and the wrist within 8 degrees, so the javelin rises from upright at his
  side and tips forward over his shoulder. After the release the arm's change fades into Sol's follow-through and
  recovery by phase 28 (`FOLLOW`); the flight is his line and speed from the aimed release (0.10 m along it at 20,
  0.50 m more a phase), the point leading. Before the release the javelin touches nothing and clears everything
  by 28.8 mm at least (the old opening crossed spare B at 4-6); the largest step between phases is 26.2 degrees
  (24 to 25, the recovery; Sol's own 25.0) (`throw_check_look2.json`).
- **At the release the javelin leaves the frame** (the lead, 2026-09-27: match the stock Skirmisher where the game
  spawns its javelin). The stock throw (`body_skirmisher` slots 8 x phase + 1488 + facing, read from the game's
  resources.assets for reference) holds the javelin at 19 and shows the hand empty, the arm thrown forward, from
  20 on (20 and 21 in all eight facings, to 24 in four); the game spawns its javelin at 20 (CARRIER_SKIRMISHER.md). The atlas renderer
  (`unit_vanguard.py`) already hides ours from 20; the reviews now do too (`kits.javelin_shown`), in both looks
  (Sol's own review renders showed its flight to 24). In look 2 the fingers open as it leaves (`kits._hand_opens`:
  0.8 of the way from the grip to their rest by 21) and close into the grip again by 32, the guard's. The review:
  `review/look2_throw_sheet.png`: the release (phases 18-23, shown 4x, now beside new) and every phase (3x, now
  above new), from the front and from his right, arrowed along the javelin at 12, 16 and 20 (from 20, where it
  went).
- **The belt scabbard** (`scabbard.py`, `fit_scabbard.py`, `scabbard_fit.json`). Built at render time for the
  Magpie (from just above its guard to past its point): a flat oval leather body (sRGB 0.28, 0.12, 0.08, apart
  from his other browns) narrowing to a rounded end, a steel locket and chape (`Vanguard_Weapon_Steel`) and a
  strap up to the belt; hung from the pelvis on his left hip, the grip 0.10 m forward, 0.23 m to his left and
  1.06 m up (standing), the blade 40 degrees back and 12 out. The sheathed Magpie shows whenever no other sword
  does (a render_pre handler), so the javelin kits show it sheathed and the sword kit's scabbard is empty. Over the
  idle, walk, run, throw, sword thrust and swing: no crossing, at least 24.6 mm from his skirt, legs, feet, the
  shields and the spares. In the deaths the pelvis would carry its end through the floor (by 0.34-0.36 m in the
  arrow and back deaths); it turns about its mouth, just enough, to rest on the ground beside him
  (`scabbard.lifted`, a frame_change_post handler, so every render script's frames get it): its lowest point stays
  28-38 mm above the ground. The shared motions' ladder climb and fall carry it too, in place of the sword on his
  back (the lead, 2026-09-27; `art/shared_motions/README.md`): clear of him, the ladder and the back gear in every
  phase, and in the fall turned off his coat and resting on the ground as he lies.
  **Known issue** (the lead, 2026-09-27: not now; the kite shield hides it): belt hilt inside the left forearm in the
  javelin kits; fix with an arms-aware scabbard refit at the next full Vanguard re-render (for example the 2, 1 and
  0 javelin-count atlases). The sheathed Magpie's pommel sits 4-8 cm inside his left forearm's sleeve in every phase
  of the idle (both loops), walk and run (220-270 crossing triangle pairs a phase), and the deaths add the hilt in
  his coat and the scabbard under his left arm as he falls; `fit_scabbard.py`'s checks left his arms out.
- **The lamellar to the belt** (`outfit_look.lamellar_to_belt`). His belt is the tunic's band at the buckle
  (rest z 0.93-1.00). The plates hang in rows 4.6 cm tall: the three at and under the belt (their lowest rest z
  0.849, 0.907, 0.967) are hidden, and the coat's backing cloth under the plates is kept down to its row at
  0.999, a 3 cm hem that meets the belt's top; so the lamellar ends at the belt, the belt shows all round, and the
  skirt below it. (With the row over the belt kept, the belt hid behind it but for a sliver at the front.)
- **The coat's team colour** (`outfit_look.colours`): its padded linen on his body (it shows at the shoulders; its
  faces the arm bones lead are the coat's sleeves and take the sleeves' brown) and the skirt below the belt (the
  tunic's faces wholly under rest z 1.0 whose texture is mostly light; the belt and the skirt's dark bands keep
  their colour), done as the kite shield's leather: team_colour on each copy, "neutral" (brightness as grey, its
  middle at 0.67 linear, spread to the power 0.5) for the atlas and "sample" (palette 1 at 0.76) for the reviews.
  TeamMaskChecks on the review's test atlases (8 frames each): look 1, 6,340 red pixels (the shield); look 2,
  9,412 (the shield, shoulders and skirt; 9,436 before the guard's right arm moved); both agree with their
  manifests.
- **The browns** (`outfit_look.RECOLOUR`): the sleeves (the padded forearm sleeves, the coat's upper sleeves and the
  tunic's under them) and the trousers one brown, sRGB (0.33, 0.22, 0.14), a little lighter than the padded
  sleeves rendered (about 0.27, 0.18, 0.11; the trousers were 0.14, 0.08, 0.04); the boots (0.16, 0.10, 0.055),
  darker than their (0.26, 0.19, 0.09); the belt keeps its (0.23, 0.15, 0.07), between them. Each keeps its
  texture's light and shade.

The review: `look2_review.ps1` (the renders in both looks, `look2_review.py` and `shafts_review.py`; the team-colour
test through `render_identity_sprites.py`, `finish_sprites.py`, `build_preview_assets.py` and `teammask/`;
`compose_look2.py`) writes `review/look2_sheet.png` and `review/look2_throw_sheet.png`. The throw's numbers come from
`throw_check.py` in each look (`throw_check.json`, `throw_check_look2.json`), which the throw sheet reads.

# The relaxed idles, for the author's review

The author (2026-09-27): "For the relaxed idles when he has no javelins have him resting with the sword pointed down
at his side occasionally looking at it, and taking a practice swing. When he has his javelins have him do a little
spin of the javelins in relaxed stance." The lead: loop B of each kit's idle (phases 17-32) becomes a calm, relaxed
standing loop, and occasional clips of 16 to 32 phases start and end on its first pose: the javelin spin in the
javelin kit, a glance at the sword and a practice swing in the sword kit.

units-runtime's contract, `runtime/units/IDLE_CLIPS.md`, has the rest. Loop B is drawn only in the relaxed idle (AI
state 11, no enemy within 400; from ByzantineUnits 0.1.22 an alert Vanguard draws loop A in both kits). Each unit
plays one clip of its kit every 3-8 passes of loop B (6-16 s), starting at loop B's seam. Each clip owns a 32-phase,
8-facing block above slot 2427: the spin 2428-2683, the glance 2684-2939, the swing 2940-3195, phase p at facing f in
the block's first slot + 8 x (p - 1) + f. Until our own javelin count exists, the sword kit and its clips show only
in the 10 s cooldown after a throw.

`idles.py` builds them in memory on the open actions file and never saves them (`strip()` before a save, `build()`
after):

- **Loop B, relaxed** (`Vanguard_Idle_Javelin_Relaxed`, `Vanguard_Idle_Sword_Relaxed`, 16 phases): Sol's loop B
  (`Vanguard_Idle_<Kit>` phases 17-32: the breathing, the feet planted, the shield arm), with the right arm holding
  the weapon weapon-led (`solve_right`, `right_hold.py`: the fist's turn about the shaft, the elbow's swivel and
  the forearm's twist for the straightest wrist) at a hold that rides the pelvis and drifts up to 6 mm over the
  loop (`HOLDS`, `DRIFT`). In the javelin kit he carries the ready javelin as the Hoplite carries his spear
  (b2_common's `CARRY`, the author-driven standing carry): upright at his right side, the forearm a little above
  level, the grip 0.332 m forward, 0.285 m out and 1.165 m up, the wrist within 7 degrees of straight. Look 2's
  guard carries it the same way ("The guard carries the ready javelin at his right side", above). In the sword
  kit the sword points down at his side, 39 degrees forward of straight down (the grip 0.90 m up), the wrist
  turned 39-40 degrees: a straight wrist in the power grip stands the blade across the forearm, so a sword let
  down at his side from a hanging arm needs the wrist turned. As first built the hand was set straight onto each
  hold and the wrist bent 84 degrees (javelin) and 92 (sword); with the fist by his hip instead of carried, 40; at
  0.20 m forward and out the javelin's shaft ran through the front of his right thigh.
- **The javelin spin** (`Vanguard_Idle_Javelin_Spin`, 16 phases, 2.0 s), hand-animated: over phases 3-15 the fist
  comes 8 cm out and 5 cm up and twirls the javelin from the wrist, its head drawing one and a half circles up to
  14 degrees round the upright (`SPIN_CONE`, `SPIN_REACH`), and sets it back; the wrist moves within 14 degrees.
  Its butt circles low in front of his legs, where the spares' butts come out past the shield: at 18 degrees or
  more, or with the fist brought forward, it met them (and from the fist by his hip, as first built, his thigh
  and lamellar). Its javelin clears everything by 15.1 mm at least.
- **A glance at the sword** (`Vanguard_Idle_Sword_Glance`, 32 phases, 4.0 s): he raises the blade before him, point a
  little up and across (phases 1-10), tips its point up to look along it (10-16) and back (16-22), and lowers it
  to his side; his neck and head turn to the blade's middle, fully from phase 8 to 24. The fist's turn follows the
  straightest wrist (turning the blade flat in the fist, as first built, bent the wrist past 110 degrees): 5-17
  degrees while the blade is up, the rest's 39 at the ends.
- **A practice swing** (`Vanguard_Idle_Sword_Swing`, 32 phases, 4.0 s): UAL2's Sword_Regular_A and its recovery
  Sword_Regular_A_Rec, retargeted: from the hold into the cut's first pose (phases 1-7), the cut (7-14), the recovery
  (14-27), back to the hold. The right arm takes all of the donor's motion; the spine, neck and head about a third
  (`SWING_KEEP`: the donor cuts from a deep crouch, which on his straight legs folded him forward); the legs, pelvis
  and shield arm stay in loop B's. On the way up (phases 1-9) and down (22-33) the fist comes up to 15 cm forward
  and 6 cm out (`SWING_CLEAR`, `SWING_OUT`): turned straight between the rest and the cut, and in the donor's
  recovery, the blade passed through his hip by up to 14 mm.
- The clips run on loop B's body (clip phase p on loop B's phase p, counted round its 16), so he breathes through
  them. Each phase's arm is solved near the one before, both ways (forward from the first pose and backward from
  the last), and the two eased into each other over the clip, so the arm leaves loop B's first pose and comes home
  to it without a jump (solved one way only, the glance's arm came home with a 35 degree step).
- **The checks** (`idles_check.py`, `idles_check.json`): in every phase of the five actions, the weapon's clearance
  from everything else he shows (his body and clothes, the helmet, the shield, the spares, the scabbard; its axis
  every centimetre, less the shaft's 13 mm or the blade's 20, the fist's 9 cm either side left out) and the wrist.
  The least clearances: loop B with the javelin 34.3 mm, with the sword 29.6; the spin 15.1 (spare C); the
  glance 27.3; the swing 27.3.

**The seams.** Every clip starts on loop B's first pose, and its last phase leads into that pose as loop B's own last
phase does. Each action carries a closing frame (17 in the spin, 33 in the glance and the swing) equal to loop B's
first pose, 0.0 degrees apart (the largest local turn of any bone). That frame is not one of the clip's phases: after
a clip's 16 or 32 phases the plugin goes straight on with loop B's phase 17, which draws it (IDLE_CLIPS.md holds the
last phase only when N is not 16 or 32). In the review renders each clip's first and closing frames match loop B's
first frame within 8 of 255, in at most 25 pixels. The largest turn of any bone between phases: loop B 0.6 degrees
(javelin) and 0.5 (sword), its own seam included; the spin 22.4 (phases 11 to 12), the glance 16.8 (3 to 4), the
swing 62.7 (9 to 10, in the cut). ByzantineUnits 0.1.23 plays them this way (units-runtime, IDLE_CLIPS.md).

**Loop A** (phases 1-16) stays Sol's on-guard idle for the alert idle and the celebrate in the sword kit; the arm
changes between the loops there, and the runtime changes loops only when the unit turns alert or relaxed. In the
javelin kit look 2's guard carries the javelin as loop B does, and the loops meet within 5.5 degrees.

The review: `idles_review.py` renders every phase in Cycles on the sprite rig (its camera at 57.37 px/m, lights and
samples) at facings 3 (front), 1 (his right), 5 (his left) and 7 (back), in look 2; `compose_idles.py` writes
`review/idles_relaxed_sheet.png` (each action's phases at game scale shown 3x, the 32-phase clips every other phase,
each row ending on loop B's first pose, boxed) and `review/idles_relaxed_game_timing_40fps.mp4` (the four facings
side by side at the idle's timing, 0.125 s a phase: the javelin kit's loop B twice, the spin, loop B; the sword
kit's loop B twice, the glance, loop B, the swing, loop B twice; 208 phases, 26.1 s, a bar across the top at each
seam).

```powershell
$env:VANGUARD_LOOK = "2"
# with no names, all five actions (split across runs if it is long)
blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend --python art/vanguard/gear/idles_review.py -- Vanguard_Idle_Javelin_Relaxed Vanguard_Idle_Javelin_Spin
py -3 art/vanguard/gear/compose_idles.py
# the checks: the weapons' clearance and the wrist in the idles; the throw rebuilt from the guard and aimed (look 2;
# with VANGUARD_LOOK=1 the same script checks the throw in the game now, into throw_check.json)
blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend --python art/vanguard/gear/idles_check.py
blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend --python art/vanguard/gear/throw_check.py
```

For the atlas, after the author's OK: loop B's frames in both kits (slots 1112-1239, 1368-1495) and the clips'
(2428-2555, 2684-2939, 2940-3195), from these actions at all 8 facings, primary frames only, the clips into a
separate folder until the lead says a ByzantineUnits 0.1.21 or later ships with them (IDLE_CLIPS.md, "Rules for the
atlas").

# The sword attacks, reworked (look 2)

The author (2026-09-27): "The sword swings on the Vanguard are a bit weak looking. He swings slow, and doesn't follow
through, the stab he doesn't telegraph enough and pull back enough before the thrust". The lead: the swing with a
clear wind-up (the sword back, the torso coiled), a fast strike (the big change in one or two phases about the
contact) and a strong follow-through (the blade well past the contact line, the torso still turning, the weight onto
the front foot), then the recovery; the stab with a visible pull-back (the sword arm drawn back, the shoulder turned
away, the weight sunk onto the back foot, held a beat), then a fast thrust to full reach, the shoulder driving and
the front foot lunging, a brief hold there, and the recovery; the wrists natural, the shield arm guarding and moving
with him, nothing crossing the shield, the helmet or his body.

`melee.py` writes both attacks and the melee shield's path at render time in place of Sol's (his renamed
`<name>_Sol` until any save; `vanguard_gear.install` does it in look 2). The carrier's timing is kept
(CARRIER_SKIRMISHER.md, state 106: the thrust is variant A, phases 1-16, the swing variant B, 17-32, 0.1 s a phase,
the hit sound at 12 and 28), and both start and end on the guard exactly (the seams 0.0 degrees). Each is Sol's
retimed (`PLAN["time"]`: slow into the anticipation, held there, few phases for the strike) with layers on top: the
torso coiled and leaned (`coil`, `lean`, shared over the pelvis and spine, the head turned back so his eyes stay on
the target), the pelvis moved (`shift`) with both feet held where Sol's are, the lead foot stepping further (`step`).

- **The thrust.** 2-6 he draws the sword back to his right hip, the grip 0.24-0.29 m behind him (Sol's went to
  0.13), the blade near level on the target, the torso turned 10 degrees further away and the pelvis 5 cm back and
  down onto the back foot; he holds that, sinking a little, to 9; 10-12 the thrust, to full reach at 12 (the grip
  0.70 m out, Sol's 0.61), the lead foot 8 cm further in the lunge and the right shoulder driving 8 degrees further
  round; 13 held at full reach; 14-16 the recovery. The arm keeps Sol's way of moving (the forearm turned over into
  the thrust as his is): at the keys (drawn back, held, full reach) it is held weapon-led near Sol's own arm there,
  and between them Sol's arm carries the keys' changes, eased.
- **The swing.** 2-6 he winds the sword back over his right shoulder, the elbow out to his side, and holds it there,
  cocking a little further, to 9; 10-12 it comes over on his right, the forearm turning over into the hit at 12
  (26 to 27 it turns from palm-up to palm-down in one phase); 13 the follow-through, the blade from 39 degrees up at
  the hit to 13 below level and the grip 0.33 m lower (Sol's went from 37 up to 7 up, the grip 0.14 lower), the torso
  turned 16 degrees further and leaning 15 forward, the weight forward; 14 settled; 15-16 the recovery. Sol's swing
  wound up with the elbow up beside his head; the look-2 war helmet is wider than his head, and that arm's sleeve
  went into the helmet at phases 20-26 (`melee_check_now.json`). So the swing is keyed through its wind-up, strike
  and follow-through, its keys' own arms eased into each other between them.
- **The shield** is held on the left forearm as at the guard. Sol's swing moved it on its own path, up to 9 cm off
  the arm (phases 24-30), and the left sleeve came through its face at 28-30; it crossed his body in the thrust at
  11-12 and 14-15 and the swing at 21-22 and 26-31, mostly the lead leg coming up into its lower edge in the lunge.
  With it held on the arm, the shield arm
  rises 3-8 degrees forward and out where the lunge needs it (`guard`), and it crosses nothing.

**The checks** (`melee_check.py`; with `-- now`, Sol's attacks in look 2): in every phase the sword's clearance from
everything else he shows (its axis every centimetre, less the blade's 20 mm, the fist's 9 cm either side left out),
the shield against his body, the sword arm's sleeve against the helmet, the wrist and the steps. New: the sword
clears everything by 29.6 mm (thrust) and 27.3 mm (swing) at least; the shield and the sleeve cross nothing; the wrist
within 6.1 and 6.9 degrees. Sol's in look 2: 27.3 and 7.3 mm (the helmet), the shield through his legs in 12 phases,
the sleeve through the helmet in 7. The largest steps (the largest turn of any bone) are the strikes' (the thrust 9
to 10, 90 degrees; the swing 26 to 27, the forearm's turn) and the lunges' recoveries in the lead leg (72 and 81
degrees; Sol's 65).

The building attack (state 107) plays the thrust's frames at double speed with its hit sound at the counter's 7, which
drew phase 8, the held pull-back, in Sol's thrust and this one alike; from ByzantineUnits 0.1.26 (units-runtime,
10833ab) a tagged Vanguard's 107 draws the thrust 4 phases later (13-16 wrapping to 1-4), so the sound comes with
phase 12, the full reach.

The review: `melee_review.py` renders every phase in Cycles on the sprite rig at facings 3, 1, 5 and 7, now (Sol's)
and new; `compose_melee.py` writes `review/sword_attacks_now_new_sheet.png` (each attack's phases, now above new, at
game scale shown 2x, the hit boxed) and `review/sword_attacks_now_new_game_timing_40fps.mp4` (the four facings, now
above new, at 0.1 s a phase, in the game's order: A, B, B, twice round).

```powershell
# the review renders, now and new, then the sheet and the movie
blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend --python art/vanguard/gear/melee_review.py -- now
blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend --python art/vanguard/gear/melee_review.py -- new
py -3 art/vanguard/gear/compose_melee.py
# the checks (melee_check.json; -- now: melee_check_now.json)
blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend --python art/vanguard/gear/melee_check.py
```

For the atlas: the melee's slots 512-767 (both attacks at all 8 facings; the building attack, state 107, plays the
thrust's 512-639), from these actions as `vanguard_gear.install` leaves them in look 2.
