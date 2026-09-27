# Vanguard gear: the javelin, sword and shield, the helmet's steel, the kits

Three downloaded models the author picked for the Vanguard, each swapped onto the Vanguard's props at render
time and never saved into a committed `.blend`, and the render-time layer that puts his gear together: the
helmet's steel, the shield-hand bundle on its new socket and the javelin-count kits. The credits are in
[`CREDITS.md`](../../../CREDITS.md).

- [The sulitsa javelin](#the-sulitsa-javelin) (with its grip binding)
- [The Magpie sword](#the-magpie-sword)
- [mypPi's kite shield](#mypPis-kite-shield) (team colour)
- [The helmet's steel](#the-helmets-steel)
- [The shield-hand bundle](#the-shield-hand-bundle) (the spares' new socket)
- [The javelin-count kits](#the-javelin-count-kits) (and the deaths in every kit)
- [Rendering with all of it, and the atlas](#rendering-with-all-of-it-and-the-atlas)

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
  roughness maps are dropped (Workbench shows colour only). The rim and the boss take a steel sheen
  (Workbench metallic 0.9, roughness 0.3); none of their pixels clip at game scale in the reviews.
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

# The helmet's steel

The author (2026-09-27): "All the troops helmets should look metallic, I see we haven't got them all with
that steel shien." The lead: metallic about 0.9, roughness about 0.3, as a material override in our own
scripts at render time (Sol's outfit `.blend` is not edited), with no blown-out highlights at 57.37 px/m.

- The outfit's helmet material (`Sol_Vanguard_Helmet` on `Byzantine_Fitted_Helmet`) sets metallic only
  in its shader nodes; Workbench reads the material's own metallic and roughness, so the helmet rendered
  matte. `vanguard_gear.steel_helmet` sets those two for the run and puts them back before any save.
- **Roughness 0.55, not 0.3:** at 0.3 to 0.45 the highlight clips to white (255) in most of the eight
  facings of an idle and a walk pose, and at 0.5 still in the forward death's phases 4 and 5 (the crown
  turned to the light). At **metallic 0.9, roughness 0.55** the brightest helmet pixel over all eight
  turns of those four poses is **243**, none at 245 or more (`gear/helmet_check.json`; before, the matte
  helmet's brightest was 172). It reads as dark polished steel with a soft highlight; the mean helmet pixel
  goes from 80 to 71.
- `review/helmet_steel_closeup.png`: the helmet close up (600 px/m) before and after, three-quarter and
  front, and the idle's eight turns at game scale (6x) before and after.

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
- **Clearances** (mm from each slot's axis to the surface, less the shaft's radius; `bundle_socket.json`
  per pose): the board at least 22, the sleeve 34, the forearm 51, and the slots 33 mm apart centre to
  centre (the 31 mm bindings 2 mm apart). The body is clear in the idle, walk, run and the throw's phases
  1-23 and 31-32 (the closest: 2.8 mm, a boot in the run). **In the throw's follow-through (phases 24-30)**
  the shield presses against his side and the spares meet his hip, up to 12.6 mm (the shaft's axis on the
  surface); no place behind the shield does better than 10 mm there.
- The throw takes its javelin from slot A: `kits.throw_path` rebuilds phases 1-12 of
  `Vanguard_Throw_Javelin_Path` from the new socket as `build_vanguard.py` built them (phase 1 in slot A,
  phase 12 in the right fist; Sol's 13-32 are kept).

# The javelin-count kits

DESIGN.md (the author, 2026-09-26): sprites for 3, 2, 1 and 0 javelins; one javelin ready in the throwing
hand whenever he has one; with none left he holds the sword; in melee always the sword. `kits.py`:

| Kit | Right hand | Shield hand | Walk, run, idle | Throw | Deaths |
|---|---|---|---|---|---|
| `javelin3` | the javelin | spares B and C | Sol's javelin-kit action | all three in the shield hand at phase 1 (the thrown one in slot A) | javelin guard, 4 props fall |
| `javelin2` | the javelin | spare B (by the hand) | Sol's javelin-kit action | two (A and B) | javelin guard, 3 props |
| `javelin1` | the javelin | none | Sol's javelin-kit action | one (A) | javelin guard, 2 props |
| `sword` | the sword | none | Sol's sword-kit action | none | sword guard, shield and sword |

- **Walk, run, idle:** `kits.show(n)`. **Throw:** `kits.spares(n)` (Sol's throw draws its javelin from
  the shield hand over phases 2-12, so an idle with a javelin in the right hand meets a throw that starts
  with an empty right hand; that is Sol's design, left as it is). **Sword attacks:** the sword kit only.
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

Every Vanguard review is re-rendered with the sulitsa (bound), the Magpie, mypPi's shield in palette 1 and
the steel helmet, in every kit (2026-09-27):

| State | Review | Kits |
|---|---|---|
| Walk, run, idle | `review/<state>_sheet.png`, `<state>_game_timing_40fps.mp4` | 3, 2, 1, sword |
| Throw | `review/throw_sheet.png`, `throw_game_timing_40fps.mp4` | 3, 2, 1 |
| Sword thrust and swing | `review/sword_thrust_sheet.png`, `sword_swing_sheet.png` and their MP4s | sword |
| Deaths | `review/deaths_sheet.png` (all twelve at facing 1), `deaths_<kit>_sheet.png`, `deaths_game_timing_40fps.mp4` | 3, 2, 1, sword |
| Dig | `art/shared_motions/review/dig_vanguard_sheet.png` and its MP4 | one (no javelins shown) |
| Ladder climb and fall | `art/shared_motions/review/ladder_vanguard_sheet.png` (3), `ladder_vanguard_<kit>_sheet.png` (the others), and their MP4s | 3, 2, 1, sword |
| Helmet | `review/helmet_steel_closeup.png` | |

```powershell
# the actions file's states (Sol's render scripts, with use_gear.py first: models, bundle, kits, helmet, team "sample")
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
blender --background -t 2 --factory-startup --python-exit-code 1 art/vanguard/Vanguard_Actions.blend --python art/vanguard/gear/helmet_check.py
py -3 art/vanguard/gear/compose_kits.py helmet
```

**For the in-game atlas** (carrier-measure's `unit_vanguard.py` and `unit_vanguard_motions.py`):

- The prepared models must exist on the machine that renders: `gear/_source/prepared/sulitsa.blend`,
  `magpie.blend`, `kite_shield.blend` (git-ignored; rebuilt from the downloads by `convert_sulitsa.py`,
  `prepare_sulitsa.py`, `prepare_magpie.py`, `prepare_kite_shield.py`).
- Open `Vanguard_Actions.blend` and call `vanguard_gear.install("neutral")` before posing (the colour
  pass). It puts on the models, moves the spares to the new socket and rebuilds the throw's javelin path
  in memory: play `Vanguard_Throw_Javelin_Path` after it, never before.
- Team colour, as the Cataphract's plume: the mask pass marks the objects and materials with
  `team_colour = 1` (the four kite shield props; `shield.team_objects()`), and the pages pack with
  `--preserve-team-colour --team-mask-strength 0.76`.
- Kits: every javelin-holding block in `javelin3`, `javelin2` and `javelin1` plus the sword kit's own
  (`vanguard_gear.KITS`): walk and run and idle with `kits.show(n)`; the throw with `kits.spares(n)` (no
  throw at 0; the thrown javelin hidden from phase 20 as now); the sword attacks as now; each death from
  `kits.death(kind, kit)` (its body action, the `Vanguard_Death_<Key>` copies to show on their path
  actions, the arrow for the arrow death, the blood as now at `blood_at`).
- The shared motions: `sm_common.stow_kit(..., javelins=n)` dresses the gear itself; set
  `VANGUARD_TEAM=neutral` for the colour pass (`VANGUARD_GEAR=procedural` renders Sol's props instead).
