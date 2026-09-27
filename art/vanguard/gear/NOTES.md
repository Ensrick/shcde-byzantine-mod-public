# Vanguard gear: the sulitsa javelin and the Magpie sword

Two downloaded models the author picked for the Vanguard, each swapped onto the Vanguard's props at render
time and never saved into a committed `.blend`. The credits are in [`CREDITS.md`](../../../CREDITS.md).
The sword is below the javelin (["The Magpie sword"](#the-magpie-sword)).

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
    across, over the fist's width, would close it without changing the model's proportions.
  - **The spares in the shield hand** cross the kite shield's board, the left padded sleeve and the left
    hand in every phase, **as the old javelins did** (they also crossed each other). The bundle stands
    vertical while the shield leans back about 7 degrees, so spare B's axis runs inside the board from the
    fist to 0.45 m above it, and the shafts pass through the board's top edge. This is the bundle's socket
    placement (`build_vanguard.py`), not the javelin.
- **Only the idle is re-rendered.** The walk, run, throw, deaths and carrier-measure's atlas still use the
  procedural javelin until the author approves; each re-renders with the sulitsa by running
  `use_sulitsa.py` before its render script (below).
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
- **On the props:** `magpie.py` swaps it onto `Vanguard_Sword` and `Vanguard_Death_Sword` and strips it
  before any save, as `sulitsa.py` does the javelins. A test save with both models on found no model
  mesh, material or image in the copy.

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
