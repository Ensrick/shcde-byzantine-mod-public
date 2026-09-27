# Varangian B3: the three loadouts' melee

Night shift 2026-09-26, item 5 (hoplite-actions). Sol's first pass in `art/varangian/` (8fe3ed9) stays as
it is; this folder rebuilds the attacks on the Swordsman carrier's two melee blocks
(`art/hoplite/CARRIER_SWORDSMAN.md`, state 106): variant 0, slots 224-319, table
1,2,3,4,4,5,6,7,8,9,9,9,10,11,12 (also used for attacking buildings), and variant 1, slots 320-415,
table 1,2,3,4,5,6,7,7,7,8,9,10,11,12. Both have 12 phases, 3 updates per entry at 40 per second, the
swish at counter 4 and the hit sound at phase 7; a fight opens with variant 0 and alternates. Phase 1 is
the same guard in both, and 12 leads back into it.

| Loadout | Builder | Variant 0 | Variant 1 | Review |
|---|---|---|---|---|
| 1. Danish axe two-handed, round shield on the back | `var_danish_axe.py` | overhead chop, contact at head height, blow's end low in front | diagonal cut from over the right shoulder with a lunging step, contact front-left | `review/danish_axe_sheet.png`, `review/danish_axe_game_timing_40fps.mp4`, `review/danish_axe_hands.png` |
| 2. Sword and round shield | `var_sword_shield.py` | overhead cut from over the right shoulder, contact at head height, blow's end low in front | the stock lunge: drawn back to the right hip, a thrust with a lunging step, full extension held | `review/sword_shield_sheet.png`, `review/sword_shield_game_timing_40fps.mp4` |
| 3. One-handed axe and round shield | `var_one_hand_axe.py` | overhead chop, contact at head height, blow's end low in front | diagonal cut from over the right shoulder with a lunging step, contact front-left | `review/one_hand_axe_sheet.png`, `review/one_hand_axe_game_timing_40fps.mp4` |

The body is Sol's placeholder outfit, `art/outfits/outfit_varangian.blend` (steel lamellar, helmet with
the mail skirt), opened read only and never saved; the props are built by the scripts. Each builder
writes `data/<loadout>.json`: per action the frames, the body bones' local rotations (root and pelvis
also locations), both hands' power-grip digits and every prop's matrix in armature space per frame.

## How it is built

- `var_common.py` imports the Hoplite's B3 helpers (`art/hoplite/actions/b1_common.py`, `b2_common.py`,
  `b3_common.py`) unchanged and points their outputs here. In its own process it adds:
  - **the left power grip:** the B3 grip (pinky curled) mirrored onto the left hand: digits, palm socket
    and straight-wrist channel. The left hand's finger roots sit within 2.1 mm of the mirrored right's;
  - **a parametric body** on the canonical staggered stance, made upright to the approved guard idle's
    chest. Per phase it takes the pelvis travel and turn, the chest turn, pitch and side bend, a shrug,
    and the gaze. The head gives back 85 % of the turn to stay on the enemy, and the feet stay planted
    or step;
  - **the two-hand solve** (`hold_two_hand`): the right grip point is authored; the haft line is searched
    within 12 deg of the authored one together with the right fist's turn about it. The cost combines
    both arms' wrists (limit 8 deg), the blade's edge against the authored direction, the haft's
    clearance of the torso, thighs and hips, and the right forearm's roll range. The left fist then
    holds the haft 0.23 m nearer the butt;
  - the props: the Danish axe, the sword, the one-handed bearded axe and the round shield (0.86 m on
    the back, 0.80 m on the arm), and the shield on the left forearm (the Hoplite's strap socket,
    `b2.place_shield`).
  - The Varangian's builders ask for downloaded models framed the same way (`../gear/NOTES.md`) by
    name: `varangian_hand_axe`, `varangian_danish_axe`, `varangian_sword` and `varangian_round_shield`.
    `VARANGIAN_GEAR=procedural` gives the procedural ones described below.
  - `build_hand_axe`, `build_danish_axe`, `build_sword` and `build_round_shield` always build the
    procedural props, since other units import this module (the Icon Bearer, `art/shared_motions`).
  - The reviews show the helmet and mail as polished steel, with Workbench's specular highlight on
    (`varangian_look`, `../gear/NOTES.md`).
  - All three builders were re-run with the downloaded gear (2026-09-27). The poses and prop frames came
    out identical; only the checks changed.
    - No crossing anywhere, except the Danish axe's known one: at variant 0 phase 8 the butt still brushes
      the left hip (31 triangle pairs with the model, 22 with the procedural axe).
    - The measurements below are the procedural build's.
- `var_one_hand.py` is the builder for a one-handed weapon with the round shield on the left forearm;
  loadouts 2 and 3 are its configurations (`Loadout`: keys, phases, weapon, shield size, roll range).
- The builders author key poses and mix in-betweens from them with eased shares. Each in-between is
  solved along the mixed haft line with both elbows held near where the two keys' arms, slerped, put
  them, so no arm flips between neighbours.
- `lab` renders the key poses only; `lab search K1 K2` finds a feasible right grip near each named key
  (`best_grip`), and the found grips are then written into the builder's `KEYS`.

Run from the repository root, one Blender process at a time (headless, below-normal priority):

```powershell
blender --background -t 2 --factory-startup --python-exit-code 1 art/outfits/outfit_varangian.blend --python art/varangian/b3/var_danish_axe.py
py -3 art/varangian/b3/var_sheet.py danish_axe
py -3 art/varangian/b3/var_sheet.py danish_axe hands
blender --background -t 2 --factory-startup --python-exit-code 1 art/outfits/outfit_varangian.blend --python art/varangian/b3/var_sword_shield.py
py -3 art/varangian/b3/var_sheet.py sword_shield
blender --background -t 2 --factory-startup --python-exit-code 1 art/outfits/outfit_varangian.blend --python art/varangian/b3/var_one_hand_axe.py
py -3 art/varangian/b3/var_sheet.py one_hand_axe
```

## Loadout 1: Danish axe

- **Axe:** 1.38 m haft (3.5 cm thick), a broad crescent blade with a 0.30 m edge from horn to horn and a
  bearded lower horn, slightly oversized for the sprite scale. The left fist holds it at the butt and
  the right fist 0.23 m above it. The axe is rigid in the right fist, its edge along the fist's front,
  so the blade leads both blows.
- **Shield:** a 0.86 m round shield (plank board, iron rim and boss), slung on the back and riding the
  chest.
- **Measured (final build):**
  - both wrists within 7.5 deg of straight in every phase; knuckle rows within 2.2 deg of the haft;
  - feet planted without drift;
  - no contact between the shield and the body, or between the axe and the shield;
  - no haft through the arms;
  - largest move in any table step: 25 px of body joint and 72 px of axe head (variant 0), 30 and
    81 px (variant 1), at 57.37 px/m.
- **Known:**
  - in variant 0 phase 8 (the in-between after contact) the butt cap brushes the tunic skirt at the
    left hip (22 triangle pairs);
  - in the fastest step of each blow (5 to 6) the left elbow moves up to 0.28 m (variant 0) and 0.43 m
    (variant 1);
  - the blade's edge sits up to 40 deg off the authored swing direction at the blows' ends.

## Loadout 2: sword and round shield

- **Sword:** a broad double-edged blade, 0.84 m long and 5.6 cm wide at the guard, with a straight
  crossguard and a lobed pommel. The blade is a little thick so it reads at sprite scale. The right
  fist holds it in the B3 power grip, the edge along the fist's front. No new grip, so no hand
  close-up.
- **Shield:** a 0.80 m round shield on the left forearm. It stays forward and opens to his left as the
  sword arm drives through.
- **Measured (final build):**
  - the right wrist within 7.2 deg of straight in every phase; knuckle row 0.0 deg off the grip;
  - feet planted without drift;
  - no contact between the sword and the body, the arms or the shield, or between the shield and
    the body or the sword arm;
  - the face stays at least 113 mm behind the board;
  - largest move in any table step: 24 px of body joint and 59 px of sword tip (variant 0), 30 and
    33 px (variant 1).
- **Known:**
  - the fastest steps move the right elbow up to 0.28 m (the raise) and 0.30 m (the thrust);
  - in the lunge the blade's edges are left to whatever the straight wrist gives (the point leads).

## Loadout 3: one-handed axe and round shield

- **Axe:** a 0.78 m haft with a butt knob and a bearded head (a 0.19 m edge from the horn to the
  beard), slightly oversized for the sprite scale. The right fist holds it 0.11 m above the butt in
  the B3 power grip, the edge along the fist's front.
- **Shield:** the 0.80 m round shield on the left forearm, as loadout 2.
- **Variant 1:** the doc's first axe option for the lunge block, a forehand sweep, was tried. With a
  straight wrist the axe could not lie level (it rose 30-45 deg), and the arm crossed through the
  shield at the sweep's end. So the block is a diagonal cut with a lunging step, as loadout 1.
- **Measured (final build):**
  - the right wrist within 7.0 deg of straight in every phase; knuckle row 0.0 deg off the haft;
  - feet planted without drift;
  - no contact between the axe and the body, the arms or the shield, or between the shield and the
    body or the axe arm;
  - the face stays at least 113 mm behind the board;
  - largest move in any table step: 26 px of body joint and 53 px of axe head (variant 0), 37 and
    73 px (variant 1).
- **Known:**
  - the fastest steps (5 to 6) move the right elbow up to 0.20 m (variant 0) and 0.18 m (variant 1);
  - variant 1's cut comes over the top like the chop; it differs from variant 0 by the wind-up to his
    right, the lunging step and the path across to the left.

