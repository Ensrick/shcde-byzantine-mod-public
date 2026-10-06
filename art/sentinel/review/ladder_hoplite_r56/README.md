# Sentinel R56 ladder climb (Hoplite method): 3D-APPROVED 2026-10-05, the chosen climb

Author: "Ok, that's good, next?" Receipt: [approval.json](approval.json). R56 replaces R55.

Author, 2026-10-05, after approving R55: "They only go up, and it looks good", then "Oh
crap, I just realized his bow is on his back, and we can just hide it", "Same with the axe
clipping into his body", and "For the climb animation on this guy you might be able to use
the hoplite method where he uses 3 limbs to climb while holding the weapon in one hand".
R56 is that alternative; R55 (two-handed, bow slung) stays approved as the fallback.

## What it is

The Hoplite's approved climb: round 2 motion `Hoplite_Ladder_Climb_Phases`
(`art/hoplite/actions/ladder_candidate/round2/climb.json`; author "Good", 2026-10-01): left
hand and both feet climb, the right hand carries the weapon. Round 3 lean (author "That
looks right, get it in-game", 2026-10-02): the whole figure tilts 30 deg about the ladder
foot 0.2 m ahead, source rise kept. Here the tilt is baked into the root bone.

- The Hoplite's base rig has exactly the Sentinel's rest (0.0 m), so its local channels
  apply 1:1. Fingers are the Sentinel's stored fists.
- The spear's place in the right fist takes the bow, upright on the shared right-hand grip
  socket. **Grip fix (author: "His hand is gripping the string not the bow"):** the first
  version centred the bow's mesh centroid in the fist, which on a recurve sits toward the
  string. The fist now holds the handle: the bow point that the approved left-hand carry
  puts at the left fist's grip socket. String faces socket -Y (chosen by close-up: the
  bow's curve reads from the side and the string is clear of the hand; -X showed it edge-on).
- Right elbow swung out 40 deg (hand and bow fixed) to clear the bulkier cuirass.
- Shield on his back, quiver at the hip; the belt axe hidden. The ladder is reference only.

## Checks (`contacts.json`, all 12 phases)

| | Result |
|---|---|
| Bow | only the handle in the fist (187 pairs; the approved walk carry's grip shows 159) |
| String | 0 at every phase (+Y crossed the sleeve, +X touched the leg) |
| Arm/body checker | 17-69 pairs, mostly right underarm on the hidden body mesh (1,237 before the elbow swing) |
| Quiver | its own strap at every phase; shield rim 18-22 pairs at phases 5, 9, 10, 11 |

All 12 phases inspected in side, rear, rear-three-quarter and left views.
Not done: native save, sprites, install.

## Reproduce (headless)

```
blender -b -t 2 --python-exit-code 1 --python r56.py -- fit
blender -b -t 2 --python-exit-code 1 --python r56.py -- ease
blender -b -t 2 --python-exit-code 1 --python r56.py -- check --axis y --string -1
blender -b -t 2 --python-exit-code 1 --python r56.py -- clips --axis y --string -1
py -3 compose.py
```
