# Vanguard gear: the sulitsa javelin

The author (2026-09-27): "The Sulitsa is what we want to use for the Vanguard's javelins." It replaces
every Vanguard javelin: the one in the throwing hand, the spares in the shield hand in every kit, the one
thrown in the throw and the deaths' falling copies. The credit is in [`CREDITS.md`](../../../CREDITS.md).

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

## Commands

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
