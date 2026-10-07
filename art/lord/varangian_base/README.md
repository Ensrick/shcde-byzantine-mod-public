# The Lord on the Varangian model (Claude, 2026-10-06)

State: **PROPOSED**, author review pending. No sprites, export or install.

Author decision 2026-10-06 (DESIGN.md, "Lord built on the Varangian model"): use the Varangian
model and its approved two-handed Danish greataxe animations, with the Lord's mace in place of the
axe. The model is not scaled up; the Lord's larger size will come from rendering his sprites
larger. The mace must fit his hands.

## Round 1: the mace in all nine approved greataxe animations

`mace_on_varangian.py` reads each approved Varangian scene (never writes it) and saves a Lord copy:

- The approved mace (R20, from the Lord asset library) is parented to the Varangian's axe object.
  The axe is hidden but still animated, so the mace follows every approved axe motion and stays in
  the right hand, which carries the axe socket.
- **Size:** the mace keeps its proportion to the figure. The rebuilt Lord was 1.112 times the
  base, so the mace is scaled by 1/1.112, giving a 1.10 m mace (the axe is 1.38 m).
- **Grip:** the mace lies on the axe's haft line.
  - Two-handed actions: the butt sits 6 cm below the lower palm, so both hands hold the lower
    shaft (author on the rebuild: "too high up the shaft in both hands").
  - One-handed (the relaxed idle, where he leans on the axe): the palm sits 12 cm below the head.
    This keeps the author's earlier rest-pose wish: "bring the head of the mace up a bit ...
    keeping his hand from clipping into the head".
  - The overhead chop slides the hands almost the whole length of the axe haft. The mace slides
    smoothly through the grip, so both palms stay 6 cm above the butt and 7 cm below the head.

| Action | Source (art/varangian/review/) | Scene (D:/CodexArtBackups/lord-varangian/) |
|---|---|---|
| Alert idle | danish_alert_idle_r1 | Lord_Alert_Idle.blend |
| Relaxed idle | danish_relaxed_axe_angle_r3 | Lord_Relaxed_Idle.blend |
| Walk | danish_walk_upright_r3 | Lord_Walk.blend |
| Run | danish_sprint_carry_r8 | Lord_Sprint.blend |
| Overhead chop | danish_overhead_extension_r9 | Lord_Overhead.blend |
| Side swing | danish_horizontal_arm_drive_r21 | Lord_Horizontal.blend |
| Cheer | danish_cheer_r1 | Lord_Cheer.blend |
| Melee death | danish_forward_death_r4 | Lord_Melee_Death.blend |
| Arrow death (Varangian's is still PROPOSED) | danish_arrow_death_r1 | Lord_Arrow_Death.blend |

Each scene has a `.json` report beside it with the margins actually reached.

Review: `reel.py` plays the actions one after another (front view, every third frame, one palette
and no dithering). Output: `lord_mace_reel_r1.gif` plus a grip close-up, also in the author's
Downloads (`lord_varangian`). The same palette fix went into `../rebuild/package_review.py`; per-frame GIF
palettes had made the gold shimmer ("the model and armor are flickering again").

## Round 2: dressed as the Lord

`dress_lord.py` runs on each round-1 scene and saves `dressed/<same name>.blend`:

- **Helmet:** the Lord's eight helmet parts and their texture frame, rigid on Head, replace the
  Varangian's helmet, coif and mail.
- **Torso:** the Lord's cuirass, belt, buckle and waist cushion, skinned from the Varangian's body
  with no arm influence. They replace the Varangian armour's lamellar plates, hidden by material
  through a reversible modifier. His padded red layer (sleeves and skirt) stays.
- **Trousers:** they shared the plates' material, so the base legs are shown whole in the Lord's
  purple.
- **Bracers and boot greaves:** the Varangian's are the same donor meshes the Lord wore; they get
  the Lord's gold.
- **Back shield:** hidden.
- **Cloak:** the Varangian's approved cloak and clasp, unchanged.

Review: `lord_dressed_reel_r1.gif` (all nine actions), `lord_dressed_look_r1.png`, and
`lord_dressed_overhead_closeup_r1.png`, in the author's Downloads (`lord_varangian`).

Arm-hole fix (same round): in side views a dark hole showed through the cuirass arm hole on the
overhead raise, because the Varangian's body was masked away under his old plates. The body
above the belt is shown again (vertex group `Lord_Body_Shown`). Below the belt it stays masked,
or his tunic would cover the red skirt. Check: `lord_dressed_overhead_closeup_r2.png`.

## Round 3: grip, skirt, at-rest stance (author 2026-10-06)

- **Grip** (author: "that grip is a bit too low", then "Position the mace better"): two-handed holds
  now leave about a fist of shaft below the lower hand (`TWO_HAND_BUTT` 16 cm palm to butt).
  Before, the butt sat at the minimum 6 cm.
- **Skirt** (author: "We'll also need the armored skirt from the previous model"): the Lord's
  armoured skirt, skinned from legs, feet and body, replaces the Varangian's padded skirt below the
  belt. The padded faces are flagged `lord_hidden` in the rest pose.
- **At-rest stance** (author: "The at rest idle doesn't work either"): `rest_idle.py`.
  - Whole body and the mace arm from the Varangian's approved one-handed rest
    (axe_shared_rest/outward_head_r2), mace head-down in the right hand.
  - The left hand at the hip from the relaxed idle, carried relative to the pelvis.
  - The Danish scenes' anatomical guard (VG_ANAT helper bones driving hands and feet) is muted in
    this scene: the rest clip was authored and approved without it, and the guard otherwise
    overrode its hands.
  - Scene: `dressed/Lord_Rest_Idle.blend`.
- The required list of Lord animations is in `CHECKLIST.md`.
- Superseded by round 4: the one-handed at-rest stance.

## Round 4: rest stance and centred grip (author 2026-10-06)

The author on round 3: "His relaxed animation isn't right. I want him holding it like he does in
the top row. I don't need the Varangian-style rest animation at all. However it's too raised in his
hands, his hands should be positioned closer to the center of the shaft at rest, but not by moving
his arms or hands, just the mace's position in them."

- His rest stance is the two-handed stance (alert idle). The one-handed rest (`rest_idle.py`) is
  removed; its scene is set aside as `dressed/Lord_Rest_Idle.blend.bak.v1`.
- Two-handed actions centre the hands on the handle (butt to where the head flares). The
  placement is taken from the first frame, his rest stance in every Danish action, and kept through
  the action, sliding only where the hands travel too far (the overhead chop and the sweeping
  swing). The mace therefore does not jump between actions. Arms and hands are unchanged.
- Review: `lord_rest_grip_centred_r4.png` and `lord_reel_r4.gif` (rest stance, armed walk, both
  attacks, death) in the author's Downloads (`lord_varangian`).

## Round 5: toes turned out (author 2026-10-06)

The author: "the toes of the boots are pointed oddly", "inward too much". The Varangian's foot
bones point straight ahead (measured 0.4 degrees out), but the boots' long toes curve inward, so
he read as pigeon-toed. `dress_lord.py` now turns each foot out by 12 degrees about its own shin
at the ankle, on every frame. The guard-driven foot pose is baked with the turn added, so steps
and contacts keep their timing and the soles stay on their plane. Measured in the rest stance:
left 12.7, right 13.4 degrees out. Review: `lord_feet_toes_out_r5.png`.

## Round 6: posture and darker trousers (author 2026-10-06)

The author: "Straighten his posture. Darken the purple pants.", then "His knees are bent too much".

- **Posture** (`dress_lord.py`, every action except the deaths): the Varangian stands in a ready
  crouch (rest-stance knees 17 and 19 degrees, head 16 degrees forward of the neck).
  - The hips rise by one amount per action, chosen so the first frame's knees bend 5 degrees,
    and capped per frame so no leg straightens past 2 degrees.
  - Each leg is re-solved to the same ankle, knee in the same plane; the feet keep their baked
    pose, so there is no sliding.
  - The neck lifts the head 8 degrees.
  - This rig routes each limb through helper bones (pelvis > LEG_Proximal > thigh > LEG_Hinge >
    calf); the solve accounts for them.
  - Rest stance after: knees 5 and 9 degrees, head 8 degrees forward of the neck, hips up 8 mm.
    Walk: hips up 18 mm.
- **Trousers:** the Lord's purple at 55% value, as a copy (`Lord_Deep_Purple_Darker`).
- Review: `lord_posture_trousers_r6.png`.


## Round 7: full-length cloak (author 2026-10-06)

The author: "make the cloak on the lord longer? A full cloak".

`cloak_lord.py` runs on each dressed scene and saves `cloaked/<same name>.blend`, with its cloth
cache baked beside it (`blendcache_<name>`).

- **Shape:** a new cloak (33 x 44 grid) hangs from under the approved shoulder drape across the
  upper back to mid-calf (hem 0.30 m). It is built in the action's first pose as a section of a
  cylinder behind him, 4 cm clear of his body at every height, hanging straight down from the
  widest point above. It widens round his sides toward the hem (62 to 100 degrees either side
  of his back).
- **Removed:** the Varangian's short back panels (the corrective-bake mantle, and in the deaths
  the R2 physics back mantle).
- **Cloth:** native cloth with the Icon Bearer's author-accepted R85W settings. Sewn along the
  neckline only (top two rows on the chest bone); no shape goals on the hanging cloth. Colliders
  are the actual animated body pieces and the visible shoulder piece.
  - Hidden objects never collide. In the death a parked, hidden copy of the shoulder drape had
    held the cloak up off his body.
- **Pre-roll:** the cloak settles over 40 frames before each action.
- Review: `lord_reel_r7_cloak.gif` (front and back: rest stance, armed walk, both attacks, death).

## Round 8: game team colours and free cloth (author 2026-10-06)

The author: "The cloak is a light Salmon. Can you show me preview's with the game's RGB? Use the
in-game Crusader lord's team colored element samples to get the RGB values to more closely match
what we need for the brightness of his team-colored elements.", then "The cloak does need cloth
physics though".

**Team colours.** The stock Crusader Lord's sprites (`body_lord-*` in the game's `body14Sprites`,
team mask in `body14Sprites_m`, read-only) store team parts as a neutral grey:
- mean brightness 0.486 (10th to 90th percentile 0.24 to 0.74);
- mask red about 0.97.

The game shows them as colour x ((1 - m) + m x player colour).
- `team_preview.py` renders our Lord at the game camera (30 degrees, his in-game size), with team
  materials as a neutral grey, and a team-mask pass.
- At linear grey 0.84 our team parts average 0.488 over all eight facings, matching the stock
  Lord's.
- `team_board.py` tints both with the game's eight player colours:
  `lord_team_colours_r1.png` in the author's Downloads. The board holds stock Firefly pixels: a
  local review image, never committed.
- `game_team_tint.py` makes the review previews (`../rebuild/render_review.py`, `closeup.py`)
  show team parts in the game's red at that brightness, so the cloak no longer shows the cloth's
  own salmon.

**Free cloth.** Round 7's cloak kept the curved shape it was built in as its cloth rest shape, so
it moved like a stiff tube. It now has:
- a flat-fabric rest shape, which keeps each row's length along the cloth and the row spacing;
- bend stiffness .05 instead of .5;
- damping 2 instead of 5, bend damping .2, air .4.

It swings with the steps, flares in the attacks and sways from behind. Review:
`lord_reel_r8_cloth.gif` (front-quarter and back).

## Round 9: a fuller, lighter cloak with wind (author 2026-10-06)

The author: "The cloak is still stiff", "blender cloth physics". Still Blender's native cloth,
with three changes in `cloak_lord.py`:

- **Cut fuller.** 49 columns. Folds deepen from nothing at the neckline to 8 cm at the hem, seven
  across, outward only. The flat rest shape takes their length, so the spare cloth folds and
  swings.
- **Lighter.** Blender's cloth mass is per vertex. R85W's .3 on this grid made a cloak of several
  hundred kilograms, too heavy to carry motion or take wind. Now .004 per vertex, 8.6 kg in all.
- **Wind** (Blender wind pushes along face normals, so from the front it meets the back panel
  square on):
  - walk: a headwind of strength 14, noise .6 (the walk cycles in place);
  - rest stance: a breeze of 3;
  - attacks: 5;
  - death: none.

Review: `lord_reel_r9_cloth.gif`. In the death the folds stand up in ridges over the body.
