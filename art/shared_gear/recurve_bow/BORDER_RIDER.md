# The cavalry recurve bow for the Border Rider (for Sol)

The author (2026-09-27): "You can make a little shorter and bow a little wider for the cavalry bow on the Border
Rider." The same recurve model as the Sentinel's bow is prepared here as a **"cavalry"** variant. Nothing in
`art/border_rider/` has been edited; wiring it in is yours. Everything else about the model is in
[`README.md`](README.md).

## What it is

| | cavalry (for the Border Rider) | your current `build_bow` | foot (the Sentinel's) |
|---|---|---|---|
| Tip to tip | **1.05 m** | 1.17 m | 1.20 m |
| Brace, from the grip's centre | **0.139 m** | 0.13 m | 0.120 m |
| The limbs' bend (their centre line's reach) | 0.154 m | | 0.134 m |
| Grip | 31 mm round black leather, 83 mm long, cord bindings to ±92.5 mm | limb tube, 34 mm | the same as cavalry |

- The cavalry bow is the foot bow with its limbs 12.5 % shorter and every bend 15 % deeper, so the recurves stand
  further back and the string sits further from the grip.
- The grip and its bindings are unchanged. 31 mm is the size on which the B3 power grip passes
  `art/tools/grip_enclosure.py`'s gate.
- `review/bows_compare.png` shows all four bows side by side at real scale and at 57.37 px/m.

## Its frame: the same bow space as `br_common.build_bow`

- The grip's centre is at the origin.
- +Z runs along the grip to the upper limb.
- +Y is the bow's back (toward the target), and the string is on -Y (the archer's side).
- The string plane is x = 0.
- So it drops onto your bow object with **no frame change**: put the power grip's shaft axis on +Z through the
  origin, as you do now.

## Where the string attaches

- **The string nocks:** at (0, -0.108, ±0.518) in bow space, 9 mm in from the limb tips:
  `rb.string_nocks("cavalry")` (upper, lower).
- **Do not run the string straight between the nocks.** At brace both recurves stand in front of that line, so a
  straight string passes through them.
- **`rb.string_path("cavalry", nock)`** gives the taut string through any nocking point, in bow space:
  - the points run from the upper nock first, and `pts[k]` is the nocking point;
  - braced (a nock at the grip's height, 0.139 m behind it) it lies on both recurves;
  - drawn, it lifts off them and runs straight to the tips;
  - `rb.rest_string("cavalry")` is the braced string.
- The string's radius is taken as `br_common.string_mesh`'s 4.5 mm, so your 9 mm tube clears the limbs.

## Loading it

The prepared meshes are git-ignored (the licence forbids passing the model on). On this machine they are in
`art/shared_gear/recurve_bow/_source/prepared/`. If they are missing, see README.md, "Commands".

```python
import sys
from pathlib import Path
ART = Path(__file__).resolve().parents[1]                  # art/
sys.path.insert(0, str(ART / "shared_gear" / "recurve_bow"))
import recurve_bow as rb

bow = build_bow(string=False)                              # your object, in bow space
rb.use_model(bow, "bow", "cavalry")                        # the model's mesh on it (no frame: the same bow space)
bow["string_ends"] = [list(v) for v in rb.string_nocks("cavalry")]

# each frame, the nocking point in bow space (e.g. bow.matrix_world.inverted() @ nock_world):
pts, k = rb.string_path("cavalry", nock_bow_space)
world = [bow.matrix_world @ p for p in pts]
bm = bmesh.new()                                           # the string, 9 mm, through the recurves' contact points
add_tube(bm, world[:k + 1], 0.0045, segments=4)
add_tube(bm, world[k:], 0.0045, segments=4)

# before saving ANY .blend (Border_Rider_Mounted.blend included):
rb.strip_models()                                          # your object gets its own mesh back
rb.check_stripped()                                        # raises if any model data is left
```

- `rb.mesh("bow", "cavalry")` gives the mesh itself.
- `rb.data()["variants"]["cavalry"]` gives every measurement: the belly profile, the brace and the grip.
- **The arrow:** `rb.mesh("arrow")` is the model's arrow in your arrow space (the nock at the origin, +Z to the
  head).
  - It is 0.73 m, sized to the Sentinel's 0.605 m draw, and its shaft is 7.5 mm: under half a pixel at 57.37 px/m.
  - Your own arrow is 0.80 m and oversized, after the author's "fairly thick and large to be seen in-game". The
    lead has since called the Sentinel's sub-pixel arrow acceptable, as a real arrow's size. Which to use for the
    Border Rider is yours to decide.

## Credit

When renders of the cavalry bow ship, extend the "Recurve Bow" row of `CREDITS.md`:

- **What we use it for:** add "and the Border Rider's cavalry bow".
- **Our changes to the recurve bow and its arrow:** add "a cavalry version for the Border Rider: 1.05 m tip to tip,
  its limbs bent 15 % deeper".

The row now reads:

> "Recurve Bow" | formidabelt (https://www.cgtrader.com/designers/formidabelt) |
> https://www.cgtrader.com/free-3d-models/sports/equipment/recurve-bow-d66eac16-4ffd-4aca-99a7-6038b553f9bc |
> CGTrader Royalty Free License (No AI) | The Sentinel's bow and arrows ...

The licence asks for no credit; we give it anyway. The No AI variant allows rendering and forbids AI training, so
the renders are fine.
