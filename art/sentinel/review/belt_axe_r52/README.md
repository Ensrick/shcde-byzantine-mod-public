# R52 Sentinel belt axe: PROPOSED, author review pending

Author, 2026-10-05: "That axe also needs to hang from his belt right side front when the
bow is out." In bow mode the iedalton hand axe now hangs from the belt; in melee it stays
in his right hand (R51). Review-only: no native scene save, sprites or install yet.

## The carry

- **Where:** 42 deg round the waist from front centre toward his right, head hooked over
  the top of the belt, bit pointing forward along the belt, haft hanging down the front
  of the right thigh and raked 15 deg back along it.
- **Held by the belt:** the axe follows a triangle of the cuirass at the belt line
  (cuirass vertices 426, 427, 475; identified by undeformed position so it transfers
  between scenes), so it moves with the belt when the torso twists in the shots.
- **Fit:** standoff 9 cm from the cuirass surface at the belt (the binding constraints are
  the tunic skirt flaring below the belt and the quiver strap); nearest sampled distance
  6.1 mm in the standing poses.

## How it was chosen (evidence in this folder)

1. `variants.json`, `rest_fit.json`: pelvis-pinned axe; standing fit needs a 7.5 cm standoff.
2. `swing.json`: pelvis-pinned plus leg-driven pivot swing failed. The walk's right arm and
   the shots' torso twist moved the belt through the axe.
3. `sweep.json`, `swing2.json`: belt-anchored and plumb. The sprint lean drove the head into
   the cuirass, and the walk's thigh needed 30-40 deg kicks.
4. `sweep3.json`, `sweep3_fine.json`: belt-held with a rake, 16 samples per action, counts
   as [body/arm/strap/shield, legs/boots, tunic skirt] pairs. Chosen 42 deg / 15 deg rake:

| Action | Hard | Legs | Skirt |
|---|---|---|---|
| Walk R48 (default movement) | 0 | 0 | 0 |
| Alert idle R38 | 0 | 0 | 0 |
| Relaxed idle R39 (also the rest block) | 0 | 0 | 0 |
| Level shot R27 | 0 | 0 | 71 |
| Upward shot R31 | 0 | 0 | 0 |
| Downward shot R30 | 0 | 0 | 217 |
| Sprint R45 (future faster-speed add-on) | 406 | 1,529 | 684 |

Skirt pairs are the haft lying on the tunic cloth. **The sprint is not solved**: its forward
lean presses the cuirass and quiver strap into the axe head and the high knee lift hits the
haft. It needs its own pass (swing or a different carry) before that add-on ships.

Walk note: the free right hand passes just in front of the haft at the forward end of its
swing without touching it (0 checker pairs), so in some frames he can look as if he holds it.

## Media (D:/CodexArtReviews/sentinel_belt_axe_r52/)

`sentinel_belt_axe_idle_r52.jpg` (five views), `sentinel_belt_axe_walk_r52.gif` (front +
side), `..._walk_quarter_r52.gif`, `..._walk_game_r52.gif`, `sentinel_belt_axe_shot_r52.gif`
(R27 level shot, three-quarter + side, 15 fps), `..._shot_game_r52.gif`, decoded sheets in `out/`.

## Reproduce (headless)

```
blender -b -t 2 --python-exit-code 1 --python belt.py -- sweep3 --angles 42 --rakes 15,18,21 --tag _fine
blender -b -t 2 --python-exit-code 1 --python belt.py -- render3
blender -b -t 2 --python-exit-code 1 --python belt.py -- anchor_record
blender -b -t 2 --python-exit-code 1 --python shot.py
py -3 compose.py
```

Pending after approval: bake the carry into a native scene (an object keyed per bow-mode
action, or the anchor data applied by the sprite renderer), the sprint pass, sprite export.
