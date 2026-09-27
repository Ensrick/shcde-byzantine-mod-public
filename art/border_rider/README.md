# Border Rider

The Border Rider runs on the Horse Archer carrier ([`CARRIER_HORSE_ARCHER.md`](../hoplite/CARRIER_HORSE_ARCHER.md)):
horse and rider are two sprite layers. The horse is in [`art/horse/`](../horse/README.md).
The complete private atlas and rebuild steps are in `CARRIER_READINESS.md`.
The rider's tunic skirt and cloth sleeves have a subdued, geometry-selected
team-colour mask; the horse and equipment stay neutral. See the native-size
red/blue/yellow proof in `review/team_mask_proof_native.png`. `TURN_AUDIT.md`
records the remaining extreme rider/horse facing limitation.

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
| 5. The mounted idle and the two deaths | `build_idle_death.py` (on the uniform-scale base; reads `data/mounted.json`) | `data/idle_death.json` | `review/idle_sheet.png`, `review/death_sheet.png`, `review/death_arrow_sheet.png`, `review/<state>_game_timing_40fps.mp4` |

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
  - the bow is held as in the shot, with the shot's grip and low hold (`br_common.BOW_GRIP`): turned
    300 deg in the fist, across the front, tilted 75 deg, 16 cm above the old riding hold. Riding to
    shooting does not jump, because the shot's first and last phases are the ride's hold, elbow
    (swivel -120 deg) and right fist on the thigh;
  - the elbow swivel was searched for the straightest wrist over the rest pose and 8 gait samples;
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
| Left wrist from straight (limit 8 deg) | 2.8 deg | 3.8 deg |
| Right fist on the thigh, wrist | 12.9 deg | 13.2 deg |
| Spear sway from its rest line | 1.1-4.4 deg | 1.6-5.8 deg |
| Spear, quiver, bow case crossing horse or rider | 0 | 0 |
| Bow crossing horse or rider (the fist on its grip left out) | 0 | 0 |
| Leg-to-horse triangle crossings | 318 | 323 |
| Rein length | 1.02-1.15 m | 1.10-1.30 m |

## The actions (item 4)

Carrier tables are from CARRIER_HORSE_ARCHER.md. The movies play them at 40 updates per second.

| State | Rider phases | Timing | Horse |
|---|---|---|---|
| Shot, standing | 32 (slots 272-527): draw 1-20, aim 21, release 22-32; the arrow leaves at 22 | 1-20, 21 x2, 22 x4, 23-31, 32 x4 at 2 updates per entry (1.95 s) | its 32-phase standing loop, 4 updates per phase on the global clock (944-1199) |
| Shot while riding | the same 32 | the same | the gallop (the ride gait; horse slots 272-399 + x hold it with the rider's legs only) |
| Spear melee | 18 (slots 128-271, both layers); also the attack on buildings | 1-18 at 4 updates (1.8 s) | standing |

**The shot:**
- 1-6: the right hand takes an arrow from the quiver. The bow is held across the front, nearly level
  (tilted 75 deg, 16 cm above the riding hold).
- 7-9: the bow comes up and lies over (75 deg cant) for the nock.
- 10-20: the pull. The chest turns right up to 55 deg so the left shoulder leads.
- At full draw the bow is canted 45 deg; the draw is 0.46 m to the jaw toward the ear.
- 22: the loose. The string snaps back, the arrow is gone (the game flies its own), and the hand flies
  back past the jaw.
- 24-32: the bow comes down to the hold; the hand goes to the quiver for the next arrow, then back to
  the thigh (phases 1 and 32 are the ride's right fist).
- **One grip:** the bow keeps one turn in the fist (300 deg) through the whole shot, so it never turns
  over in the hand. The grip, the hold, the nock's and the full draw's cants were searched together for
  the straightest bow wrist, with the bow clear of the horse in all 64 updates of its standing loop and
  the gallop (the rider layer must fit any horse phase).
- **Keys and solves:** the poses are keyed, weapon-led (the bow's frame, the string's nocking point)
  and eased between keys. Per key, the search picks the elbow swivels and the draw fist's turn on what
  it holds, weighing the way from the key before. Each game update then solves the bow arm near the
  update before, and the draw arm over the whole timeline at once (dynamic programming), for straight
  wrists without elbow pops.
- **Draw hand:** it closes on the string like on a thin shaft (grip-wrap's B3 power grip); close-ups at
  phases 9, 16, 20 and 22 are on the shot's sheet.
- **Slung spear:** it swings as in item 3. Where the turned chest would cut into it, it is pushed off
  the back along the shaft's normal, smoothed over time (at most 9 cm standing, 15 cm riding).

**The melee:**
- Two overhand thrusts. The spear is in the right fist (B3 power grip, 1.0 m from the butt).
- The tip reaches furthest forward at phases 8 and 17, the carrier's hit sounds.
- The chest turns from -22 deg (wind-up) to +24/+27 deg (strike).
- The bow is in its case at the left hip.
- The reins are in the left fist over the pommel: the riding hold's fist (the shot's grip) moved there
  and turned 60 deg about the vertical and 40 deg about the saddle's side, searched once for all keys.
- The sling hangs in a loop under the shaft, its lowest point a damped spring (2.5 Hz).

**Checks (`data/actions.json`; the shots over every game update, the melee at its worst phase):**

| Check | Shot | Shot riding | Melee |
|---|---|---|---|
| Wrists from straight, bow (or spear) hand / draw (or rein) hand | 9.6 / 12.8 deg at worst | 10.1 / 13.1 deg at worst | spear 6-11 deg at 8 and 17, 25 deg at the wind-ups (4, 13); reins 7.2 deg |
| The same at the loose (22-24) | 1.5-2.9 / 3.2-5.5 deg | 2.3-2.8 / 4.5-7.2 deg | - |
| Elbow moving further than the wrist in one update | bow arm 0.4 cm; draw arm 16 cm (6: the arrow pulled up out of the quiver) | 1.1 cm; 15 cm (the same) | - |
| Arms short of their targets | 0 | 0 | 0 |
| Arrow into the horse | 0 | 0 | - |
| Bow crossing the horse; its nearest approach | 0; 23 cm | 0; 25 cm | 0 (cased) |
| Slung or held spear into horse or rider | 0 | 0 | 0 (the shaft inside its own fist left out) |

The bow is tested by triangle crossings and its nearest distance to the horse. The earlier count of bow
points inside the horse (6 standing, 16 riding) came from a nearest-face test that also flags points
above the neck's crest: those points crossed no surface and were outside by ray parity.

`py -3 art/border_rider/verify_combat_actions.py --frames` is the source-only
combat acceptance gate. It checks all 1,056 private ranged/melee frames across
eight facings and the carrier's two layers, plus bow/arrow/spear crossings,
stirrup and hand contacts, draw length, wrist angles, the shared bow grip and
the spear's two native hit beats. It needs no Blender or game launch. A passing
gate proves slot and geometry consistency; the game-timed movies and native-size
composites still require visual QA. The remaining 16.1 cm standing / 14.6 cm
moving draw-elbow excess is explicitly reported as a review item.

## The idle and the deaths (item 5)

Carrier tables are from CARRIER_HORSE_ARCHER.md; both layers use the same slots in these states.

| State | Slots | Phases | Timing |
|---|---|---|---|
| Idle (state 1) | 1200-1455 | 32 (1-24 used) | delay 5 (6 updates); 1 x29, 2-21, 20, 19, 19, 20-24, 24, 24, 23-12, then 1 (10.65 s) |
| Death, the fall (112-116) | 560-751 | 24 | delay 2 (3 updates); 1-23, then 24 held 60 entries (1.7 s of fall, 4.5 s of corpse) |
| Death with an arrow (111) | 752-943 | 24 | the same |

**The idle:** the native art is a 32-phase loop whose phase 12 is almost phase 1, played as above.
- 1-12: the horse's own idle there and back (a small sway of the head), the rider breathing; 12 is 1.
- 12-24: a gesture the table plays forward and back: the horse lowers its head (the source's
  `Idle_Headlow`), the rider looks to his left and lets his shoulders drop.
- 25-32: the gesture's return, so 32 flows into 1 (never requested).
- The rider sits as in the ride: bow with the shot's grip (BOW_GRIP) and the reins in the left fist,
  right fist on the thigh. The slung spear swings on its pendulum over the 4.8 s loop (2.2-2.5 deg).

**The deaths:** the carrier's art shows the horse rearing and falling onto its side with the rider,
the weapons dropping.
- The horse rears up to 22 deg about its hind hooves (phases 1-8), comes down into the source's
  `Death` (Quaternius, CC0) and falls onto its left side (7-19), then settles. It is lifted wherever the
  source dips below the ground.
- The rider rides the rear. He lets go of the bow at phase 8 and leaves the saddle at 8. He is pushed
  off sideways, rises a little, then falls, and is down on his back at 15 beyond the horse's back, arms
  at his sides, knees soft, head turned. His pose is eased from the seat to a lying pose (not
  simulated).
- The bow and the slung spear drop free under gravity and turn to lie flat. The spear slips off at 9
  and is thrown on with him. The reins fall slack from the bit.
- The arrow death has a thick review arrow (0.90 m, 34 mm shaft) in the rider's chest from phase 1.
  He recoils from the hit, then slumps forward.

**Checks (`data/idle_death.json`):**

| Check | Idle | Death | Death with arrow |
|---|---|---|---|
| Wrists from straight (bow / right fist) | 2.9 / 13.8 deg | 8.5 / 12.9 deg while seated | 7.2 / 17.6 deg while seated |
| Rider's body (not legs) crossing the horse | 20 (in the saddle, as the ride) | 20 while seated, 0 after | the same |
| Legs crossing the horse | 314-326 (inner thighs, as the ride) | the same while seated, 95 at 9, 0 after | the same |
| Spear or bow crossing the horse | 0 | spear 14-32 at 9-11 (dropping past it), 0 after; bow 0 | spear 8-34 at 9-11, 0 after; bow 0 |
| Lowest point below the ground | none | none (rider, horse, bow and spear rest on it) | none |
| Largest bone turn between phases; 12 to 1; 32 to 1 | 5.2 deg; 0; 0 | - | - |

## Open issues

- **Bow-to-spear switch:** the Horse Archer carrier has no separate draw/stow
  state. The ride, idle and shooting art has the bow in hand and the spear on
  its sling; melee phase 1 already has the spear in hand and the bow cased.
  Moving the switch into melee phases 1-4 would replay it on every 18-phase
  attack loop. The first switch therefore needs live visual QA; a true
  one-time transition would require exact-tagged runtime state handling.
- **Deaths:**
  - There is no blood pool (the native art has one at phase 24); it can be added at sprite time.
  - The rider's fall is eased from the seat to a lying pose, not simulated.
  - In facings where the fallen horse is between him and the camera, he lies behind it and shows
    above it.
  - The dropped spear passes through the falling horse for three phases (9-11).

- **Inner thighs:** they cross the horse's low-poly barrel under the saddle flaps.
- **Left wrist:** 0.3 deg over the limit at the walk's worst frame.
- **Right wrist:** the right fist is a resting hand, not a shaft grip; its wrist is 13 deg off grip-wrap's
  straight line.
- **Reins:** they are rebuilt every frame between the bit and the fist. They lengthen by up to 20 cm
  in the gallop, where the horse's head swings; the rein hand does not follow the head.
- **Layers:** the Horse Archer's two layers (the horse with the rider's legs, and the rider's upper
  body) are split at sprite time, not here. The rider layer must fit any horse phase, but these reviews
  seat the whole rider on the moving horse. The shot while riding will need the upper body rendered at
  the gait's mean saddle height, or a steadier ride gait.
- **Draw arm:** where the hand pulls the arrow up out of the quiver (phase 6) and heads back to it (27),
  the elbow moves up to 16 cm further than the wrist in one update: the fastest moves of the timing.
- **Shot direction:** shots go along the horse's forward line (the rider layer's facing). Real horse
  archers favour the left front and the rear (playbook 6.4, the "rear shot twisted in the saddle"),
  which the carrier covers by turning the rider layer.

## Rebuild

```powershell
pwsh -File art/border_rider/run_border_rider.ps1
```

It needs `art/horse/Horse_Gaits.blend`.
