# Border Rider

The Border Rider runs on the Horse Archer carrier ([`CARRIER_HORSE_ARCHER.md`](../hoplite/CARRIER_HORSE_ARCHER.md)):
horse and rider are two sprite layers. The horse is in [`art/horse/`](../horse/README.md).

The author's brief (NIGHT_SHIFT.md):
- "Border Riders will require a spear and a bow."
- "No armor, we'll just make them look like they are equipped light."
- "When using the bow they will have the spear strapped over the shoulder. Don't give them a shield."
- "We'll need a strap on the border rider lance/spear." "It'll have to have basic physics as they ride."

The Strategikon (I.1, in ANIMATION_PLAYBOOK.md 6.4) has riders loose one or two arrows, "case the
strung bow and take the lance from their back".

| Item | Builder | Output | Review |
|---|---|---|---|
| 3. Mounted walk and gallop | `build_mounted.py` (on the uniform-scale base) | `Border_Rider_Mounted.blend`, `data/mounted.json` | `review/mounted_walk_sheet.png` (with the bow-hand close-ups), `review/mounted_gallop_sheet.png`, `review/mounted_<gait>_game_timing_40fps.mp4` |

## The rider (item 3)

- **Body:** the uniform-scale base (the Hoplite's body and tunic) with its helmet, cuirass, mail,
  padded sleeves, shield and spear hidden, and a felt cap. Placeholder look.
- **Kit (placeholders, `br_common.py`):**
  - a composite recurve bow, 1.15 m, in the left hand;
  - a quiver at the right hip;
  - an empty bow case at the left hip;
  - a 2.40 m spear slung across the back on a sling strap;
  - a saddle with cloth and flaps, stirrups on leathers, and reins.
  Small parts are slightly oversized for the sprite.
- **Seat:**
  - the pelvis rides a saddle socket on the horse's `Torso2` bone, 92 mm above the seat (the crotch
    4 mm above it);
  - the feet stand in the stirrups by two-bone IK, the ball of the foot on the tread;
  - knees bend 65 deg, forward and slightly out, against the saddle flaps.
- **Upper body:**
  - the chest cancels 70 % of the saddle's pitch and roll;
  - it absorbs the bounce with a damped spring driven by the saddle's vertical acceleration (playbook
    7.2): up to 3 deg;
  - the head stays level.
- **Hands:**
  - the left fist holds the bow's grip with grip-wrap's power grip mirrored (hoplite-actions' B3 file
    `power_grip_hand_local_b3.json`, pinky curled; the two hands mirror within 2.3 mm);
  - the reins run into the same fist;
  - the bow's tilt, its roll in the fist and the elbow swivel were searched for the straightest wrist
    over the rest pose and 8 gait samples;
  - the right fist rests on the right thigh.
- **Slung spear (the physics):**
  - a damped pendulum (1.5 Hz, damping ratio 0.15) hanging from the sling's upper tie behind the left
    shoulder;
  - its rest line runs through both ties (upper on the chest, lower on the lower back) and stands
    30 mm off the back along the whole shaft;
  - driven by the rider's motion and simulated until the loop repeats;
  - the strap is rebuilt every frame from the spear's ties over the left shoulder, across the chest
    to the right hip.

### Checks (`data/mounted.json`)

| Check | Walk | Gallop |
|---|---|---|
| Ball of the foot off the stirrup tread | 0.0 mm | 0.0 mm |
| Left wrist from straight (limit 8 deg) | 8.3 deg | 7.7 deg |
| Right fist on the thigh, wrist | 12.9 deg | 13.2 deg |
| Spear sway from its rest line | 1.1-4.5 deg | 1.9-6.1 deg |
| Spear, quiver, bow case crossing horse or rider | 0 | 0 |
| Bow points inside horse or rider | 1 | 2 |
| Leg-to-horse triangle crossings | 318 | 323 |
| Rein length | 0.89-1.01 m | 0.98-1.16 m |

## Open issues

- **Inner thighs:** they cross the horse's low-poly barrel under the saddle flaps.
- **Left wrist:** 0.3 deg over the limit at the walk's worst frame.
- **Right wrist:** the right fist is a resting hand, not a shaft grip; its wrist is 13 deg off grip-wrap's
  straight line.
- **Reins:** they are rebuilt every frame between the bit and the fist. They lengthen by up to 18 cm
  in the gallop, where the horse's head swings; the rein hand does not follow the head.
- **Layers:** the Horse Archer's two layers (the horse with the rider's legs, and the rider's upper
  body) are split at sprite time, not here.

## Rebuild

```powershell
pwsh -File art/border_rider/run_border_rider.ps1
```

It needs `art/horse/Horse_Gaits.blend`.
