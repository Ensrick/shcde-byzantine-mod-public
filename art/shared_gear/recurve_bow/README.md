# The recurve bow: shared gear

The author's recurve bow and its arrow, prepared once for every unit that carries it:

- **"foot"**, the Sentinel's bow. The author (2026-09-27): "I found a perfect recurve bow and arrow model."
- **"cavalry"**, the Border Rider's bow. The author (2026-09-27): "You can make a little shorter and bow a little
  wider for the cavalry bow on the Border Rider."

Claude owns this folder. The Sentinel loads "foot" from here (`art/sentinel/gear/sentinel_gear.py`). For the Border
Rider, see [`BORDER_RIDER.md`](BORDER_RIDER.md); its own files in `art/border_rider/` are Sol's and are not edited
from here. The credit is in [`CREDITS.md`](../../../CREDITS.md).

## Source

| | |
|---|---|
| Model | "Recurve Bow" by formidabelt, https://www.cgtrader.com/free-3d-models/sports/equipment/recurve-bow-d66eac16-4ffd-4aca-99a7-6038b553f9bc |
| Designer | https://www.cgtrader.com/designers/formidabelt |
| Licence | CGTrader Royalty Free License, No AI variant |
| Downloaded file | `Bow.blend`, saved by Blender 2.92, 3,190,424 bytes, SHA-256 `290a2f89c37b96e67b160672da0d06690dea1f093e3c239d2a7f482703cf3f9a` |
| What it holds | one bow mesh (8,582 faces: riser and limbs, a leather grip, two cord bindings and a bowstring) and one arrow (137 faces); 8,719 faces in all, as the page says |

The bow's armature was deleted before upload. Two empty Armature modifiers and the vertex groups of a whole
character rig (`Handle`, `Limb1-5`, `BowString.001` among them) are left over.

### Licence handling

- We may use the model inside our end product (renders and sprites). We may not pass the model on, and the
  No AI variant forbids training AI models on it. Rendering it breaks neither rule.
- The download and everything built from its meshes stay out of git (`art/shared_gear/.gitignore`):
  - `_source/Bow.blend`, the copy taken from Downloads (the original is untouched);
  - `_source/prepared/recurve_bow.blend` and `.json`, the prepared meshes and their measurements.
- Only renders of the model are committed.
- `recurve_bow.strip_models()` puts every prop back on the mesh it was saved with and removes the model's meshes,
  materials and images. Any script that saves a `.blend` after swapping the model in must call it and then
  `check_stripped()` first.
  - Test, 2026-09-27, on the Sentinel's blend: four props swapped in, stripped, saved to a scratch copy and
    reopened. No model data was left.

## Frames

- **Bow space**, for both bows: the grip's centre at the origin, +Z along the grip to the upper limb, +Y the bow's
  back (toward the target), the string on -Y, the string plane x = 0.
  - This is `art/border_rider/br_common.build_bow`'s bow space and the Sentinel's B3 shot frame.
- **Arrow space:** the nock (where the string sits) at the origin, +Z to the head, the cock feather along +X.
- `mesh(part, variant, frame)` maps either into a caller's own mesh frame. The Sentinel's is Sol's bow mesh:
  grip at (0, -0.10, 0), string on +Y.

## Preparing: `prepare_bow.py`

Run once after a fresh download. It writes four meshes (`bow` foot, `bow` cavalry, `arrow`, `quiver_arrow`) and the
measurements.

### Both bows

- **Model's own string:** left out. It is a 1 mm square tube, straight from nock to nock. Both recurves stand 28 mm
  past its line, so it passes through the limbs, and its rig is gone.
  - `string_path(variant, nock)` strings either bow instead: the taut string from the model's own string nocks
    (9 mm in from the limb tips) to the nocking point, kept on the string side of both limbs.
  - It is the lower convex hull of the nocks, the nocking point and the limbs' bellies, offset by the string's
    radius (`br_common`'s 9 mm string).
  - Braced, it lies on the two recurves and runs straight between them. Drawn, it lifts off them and runs
    straight to the tips.
- **Grip:** round, **31 mm** across, straight on the grip's axis over the fist's width (|z| up to 34 mm). It fades
  back to the model's section at the leather's ends (42 mm).
  - The model's grip is a slightly curved 30.5 × 33.3 mm oval, its centre line up to 2.0 mm off the axis.
  - The largest point move is 2.4 mm.
  - 31 mm is the size on which the B3 power grip closes (the Varangian's axe haft).
- **Materials:** flat colours sampled from the model's own look.
  - Its node materials (procedural wood, cord and feather, and leather whose texture files are not in the
    download) do not show in the Workbench sprite renderer.
  - `sample_colours.py` renders the model in Cycles under its own light and takes each material's median sRGB
    colour:
    - wood (0.757, 0.459, 0.298);
    - grip leather (0.157, 0.157, 0.157), without the missing texture's magenta cast;
    - cord bindings (0.804, 0.706, 0.682).

### The two bows

| | foot (the Sentinel) | cavalry (the Border Rider) |
|---|---|---|
| Tip to tip | **1.20 m** (the model ×0.840; the Byzantine bow's 1.17-1.25 m in `art/GEAR_AND_OUTFITS.md`) | **1.05 m**, 12.5 % shorter |
| The limbs' bend: forward of the grip line / back toward the string / the whole reach | 0.023 / 0.111 / **0.134 m** | 0.024 / 0.130 / **0.154 m** (+15 %) |
| The bow's whole depth | 0.147 m | 0.167 m |
| Brace, from the grip's centre (from its face) | **0.120 m** (0.105 m) | **0.139 m** (0.124 m) |
| String nocks (bow space) | (0, -0.092, ±0.591) | (0, -0.108, ±0.518) |
| Grip | 31 mm round leather, 83 mm long, cord bindings | the same, unchanged |

**Cavalry, how it is made:**
- It is made from the foot bow. Each limb beyond the cord bindings (|z| > 92.5 mm) is carried onto a new centre
  line: every step along the bow ×0.844 (found for the 1.05 m asked) and every step across it ×1.15. The change
  eases in over the first 5 cm past the bindings.
- Each point keeps its offsets along and across the limb's centre line, so the limb's section and thickness stay
  as they were.
- The grip, its leather, the bindings and the riser inside them are not moved, so the same fist closes on the same
  31 mm grip.

### The arrow

- **Native size:** 0.71 m. The nock to the head's base is 0.63 m; the shaft is 7.2 mm.
- **Sized to the Sentinel's draw:** ×1.032, to **0.73 m**. That puts the head's base 0.65 m from the nock and makes
  the shaft 7.5 mm.
  - The B3 shot draws 0.605 m to where the arrow crosses the bow, and up to 0.62 m in its release creep.
  - The riser's back is 19 mm in front of the crossing, and the head clears it.
- **Parts:** a 79 mm bodkin head, 11 mm across, and a metal nock cap. The fletching is 26-103 mm from the end and
  39 mm across.
- **Colours:**
  - shaft (0.894, 0.561, 0.392);
  - bindings (0.302, 0.122, 0.090);
  - metal (0.416, 0.416, 0.416);
  - fletching (0.510, 0.322, 0.212).
- **`quiver_arrow`:** only the nock end (0.26 m), for arrows standing in a quiver.

## Using it: `recurve_bow.py`

| Call | Gives |
|---|---|
| `mesh("bow", "foot" or "cavalry", frame=None)`, `mesh("arrow")`, `mesh("quiver_arrow")` | the prepared mesh, or a copy mapped by `frame` into your mesh frame |
| `use_model(obj, part, variant, frame)` / `use_mesh(obj, mesh)` | swaps it onto an existing prop; `strip_models()` swaps it back |
| `string_nocks(variant)`, `brace(variant)`, `rest_string(variant)` | where the string ties on, the braced string (bow space) |
| `string_path(variant, nock)` | the string through a nocking point (bow space), upper nock first, and the nocking point's index |
| `data()` | every measurement above (`recurve_bow.json`) |
| `strip_models()`, `check_stripped()` | before any save |

A missing prepared file stops with a message. It never falls back silently.

## The comparison, 2026-09-27

`review/bows_compare.png` (`render_bows.py` then `compose_bows.py`) shows the bows braced and side on, at 300 px/m and
at the game's 57.37 px/m:
- Sol's old Sentinel bow: 0.98 m, brace 0.21 m;
- the foot and cavalry variants;
- the Border Rider's current bow, built by `br_common.build_bow` (read only): 1.17 m, brace 0.13 m.

## Commands

From the repository root, one Blender process at a time (`run_blender.ps1`: headless Blender 4.4, `-t 2`,
`--factory-startup`, BelowNormal priority, a timeout; logs in `art/shared_gear/_scratch/logs/`).

```powershell
pwsh -File art/shared_gear/run_blender.ps1 -Blend art/shared_gear/recurve_bow/_source/Bow.blend -Script art/shared_gear/recurve_bow/sample_colours.py -Tag sample_colours
pwsh -File art/shared_gear/run_blender.ps1 -Blend art/shared_gear/recurve_bow/_source/Bow.blend -Script art/shared_gear/recurve_bow/prepare_bow.py -Tag prepare_bow
pwsh -File art/shared_gear/run_blender.ps1 -Blend art/sentinel/Sentinel_Actions.blend -Script art/shared_gear/recurve_bow/render_bows.py -Tag render_bows
py -3 art/shared_gear/recurve_bow/compose_bows.py
```
