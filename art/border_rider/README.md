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
| 4. The shot, the shot while riding, the spear melee | `build_actions.py` (on the uniform-scale base; reads `data/mounted.json`) | `data/actions.json` | `review/shot_sheet.png` (with the draw-hand close-ups), `review/shot_riding_sheet.png`, `review/melee_sheet.png`, `review/<state>_game_timing_40fps.mp4` |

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
  - its rest line runs through both ties (upper on the chest, lower on the pelvis, which never twists)
    and stands 30 mm off the back along the whole shaft;
  - driven by the rider's motion and simulated until the loop repeats;
  - the strap is rebuilt every frame from the spear's ties over the left shoulder, across the chest
    to the right hip.

### Checks (`data/mounted.json`)

| Check | Walk | Gallop |
|---|---|---|
| Ball of the foot off the stirrup tread | 0.0 mm | 0.0 mm |
| Left wrist from straight (limit 8 deg) | 8.3 deg | 7.7 deg |
| Right fist on the thigh, wrist | 12.9 deg | 13.2 deg |
| Spear sway from its rest line | 1.1-4.4 deg | 1.6-5.8 deg |
| Spear, quiver, bow case crossing horse or rider | 0 | 0 |
| Bow points inside horse or rider | 1 | 2 |
| Leg-to-horse triangle crossings | 318 | 323 |
| Rein length | 0.89-1.01 m | 0.98-1.16 m |

## The actions (item 4)

Carrier tables are from CARRIER_HORSE_ARCHER.md. The movies play them at 40 updates per second.

| State | Rider phases | Timing | Horse |
|---|---|---|---|
| Shot, standing | 32 (slots 272-527): draw 1-20, aim 21, release 22-32; the arrow leaves at 22 | 1-20, 21 x2, 22 x4, 23-31, 32 x4 at 2 updates per entry (1.95 s) | its 32-phase standing loop, 4 updates per phase on the global clock (944-1199) |
| Shot while riding | the same 32 | the same | the gallop (the ride gait; horse slots 272-399 + x hold it with the rider's legs only) |
| Spear melee | 18 (slots 128-271, both layers); also the attack on buildings | 1-18 at 4 updates (1.8 s) | standing |

**The shot:**
- 1-6: the right hand takes an arrow from the quiver.
- 7-9: the bow comes up and lies over (75 deg cant) for the nock.
- 10-20: the pull. The chest turns right up to 55 deg so the left shoulder leads.
- The bow is canted 45 deg and leans back 10 deg; the draw is 0.46 m to the jaw toward the ear.
- 22: the loose. The string snaps back, the arrow is gone (the game flies its own), and the hand flies
  back past the jaw.
- 24-32: the bow comes down; the hand goes to the quiver for the next arrow, then back to the thigh.
- **Keys and searches:** the poses are keyed, weapon-led (the bow's frame, the string's nocking point)
  and eased between keys. Per key, in time order, the search picks the bow's lean, the elbow swivels
  and the draw fist's turn on the string for the straightest wrists and the least change from the last
  key. The bow's cant and its turn in the fist while shooting are fixed from the full draw.
- **Draw hand:** it closes on the string like on a thin shaft (grip-wrap's B3 power grip); close-ups at
  phases 9, 16, 20 and 22 are on the shot's sheet.
- **Slung spear:** it swings as in item 3. Where the turned chest would cut into it, it is pushed off
  the back along the shaft's normal, smoothed over time (at most 9 cm standing, 15 cm riding).

**The melee:**
- Two overhand thrusts. The spear is in the right fist (B3 power grip, 1.0 m from the butt).
- The tip reaches furthest forward at phases 8 and 17, the carrier's hit sounds.
- The chest turns from -22 deg (wind-up) to +24/+27 deg (strike).
- The bow is in its case at the left hip.
- The reins are in the left fist over the pommel. That fist's turn was searched once for all keys.
- The sling hangs in a loop under the shaft, its lowest point a damped spring (2.5 Hz).

**Checks (`data/actions.json`, worst phase):**

| Check | Shot | Shot riding | Melee |
|---|---|---|---|
| Bow or spear hand from straight, through the draw or at the strikes | bow 0.7-9.6 deg (phases 9-28) | bow 3.4-15 deg through the draw (9-21), 35 deg at the loose (22-23) | spear 6-11 deg at 8 and 17 |
| Worst wrist, any phase | 68 deg: the bow turned over in the fist (7-8, 29-30), the hand from the loose to the quiver (26) | 68 deg, the same frames | spear 25 deg (the wind-ups 4 and 13); reins 7.5 deg |
| Arms short of their targets | 0 | 0 | rein hand 22 mm at one phase |
| Arrow into the horse | 0 | 0 | - |
| Bow vertices inside the horse | up to 6 (mid-draw, the lower limb by the neck) | up to 16 (the gallop lifts the neck into it) | 0 (cased) |
| Slung or held spear into horse or rider | 0 | 0 | 0 (the shaft inside its own fist left out) |

## Open issues

- **Inner thighs:** they cross the horse's low-poly barrel under the saddle flaps.
- **Left wrist:** 0.3 deg over the limit at the walk's worst frame.
- **Right wrist:** the right fist is a resting hand, not a shaft grip; its wrist is 13 deg off grip-wrap's
  straight line.
- **Reins:** they are rebuilt every frame between the bit and the fist. They lengthen by up to 18 cm
  in the gallop, where the horse's head swings; the rein hand does not follow the head.
- **Layers:** the Horse Archer's two layers (the horse with the rider's legs, and the rider's upper
  body) are split at sprite time, not here. The rider layer must fit any horse phase, but these reviews
  seat the whole rider on the moving horse. The shot while riding will need the upper body rendered at
  the gait's mean saddle height, or a steadier ride gait.
- **The shot:**
  - The bow turns over in the fist as it comes up (7-8) and goes down (29-30), because the best
    shooting grip is 180 deg from the riding grip. These are quick frames with bent wrists.
  - The hand's path from the loose to the quiver bends the draw wrist at phase 26.
- **Shot direction:** shots go along the horse's forward line (the rider layer's facing). Real horse
  archers favour the left front and the rear (playbook 6.4, the "rear shot twisted in the saddle"),
  which the carrier covers by turning the rider layer.

## Rebuild

```powershell
pwsh -File art/border_rider/run_border_rider.ps1
```

It needs `art/horse/Horse_Gaits.blend`.
