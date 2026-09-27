# Border Rider in the Warrior outfit: handoff to Sol

From cavalry (Claude), 2026-09-27. The author: "I'll tell Sol to finish the border rider". Everything below is a
render-time override in `art/border_rider_warrior/` that only reads your builders. None of your files was edited,
nothing is in your atlas, and credits and registry are held. Details and every number: `NOTES.md` here.

## The author's decisions

- DESIGN.md 1de2298: den4ikk669's CGTrader "Warrior medieval knight holding shield and sword" (Royalty Free License,
  No AI) replaces "no armour". He wears it without its spear and shield, and the tunic and sleeves are team colour.
- DESIGN.md 061b01a: a small round shield with the Chi-Rho in gold on a team-coloured field, on the Border Riders
  only.
- DESIGN.md c0c62d9: the Chi-Rho is a placeholder until the author's own emblems.
- Relayed by the lead, 2026-09-27, not yet in DESIGN.md: "can we make his beard black instead of blonde, and add a
  parting down the middle of his armor? and a gap in the skirt".

## What is built

- **The fit.** `prepare_warrior.py` fits the OBJ to the shared rig and writes git-ignored
  `_source/prepared/warrior.blend`. It uses varangian-gear's method: joints to bone targets, the weights from his
  body, inverse skinning.
  - The model's head, beard and hood ride his Head bone; his own head is hidden.
  - His own hands keep the grips.
  - The download is in git-ignored `_source/`. Anything built from it must never be committed or saved in a .blend:
    call `warrior.strip()` first.
- **The drape.** `warrior.py` drapes the skirt each frame (`drape`): the tunic, then the mail 5 mm outside it, are
  pushed 12 mm clear of the horse, the tack, his own trousers and the ground, then smoothed. It is semi-rigid, with
  no swing.
- **Riding slit and skirt gap.** The mail and the tunic are split front and back from the belt down (`SPLIT`). Each
  half's middle is drawn 11 cm toward its own side (`SLIT`: full width 6 cm below the belt, fading 24 cm from the
  middle). Each half rides its own thigh.
  - The tunic's middle under the mail's torso is left out (258 faces): it pushed through the mail.
- **Black beard.** The beard and moustache are (48, 42, 38) sRGB, roughness 0.55. The model has no eyebrow pieces;
  its brows are in its textures.
- **Team colour.** The material `Warrior_Tunic` carries `team_colour = 1` and is neutral (albedo 0.67, sRGB 214). It
  covers the skirt, hem, sleeves and collar. `warrior.tint(team)` shows it as the game's shader would: (1 - m) + m x
  team, with m = 0.76.
- **Cavalry recurve bow.** `art/shared_gear/recurve_bow`, "cavalry" (1.05 m), goes on your bow object; its string
  runs over the recurves.
- **The Chi-Rho shield** (`chi_rho_shield.py`, our own model).
  - Size: 0.56 m across; a 14 mm board with its face domed 15 mm.
  - The face: team colour (albedo 0.67, `team_colour = 1`).
  - The Chi-Rho: gold paint 2 mm proud with 60 mm strokes; metallic 0.5, roughness 0.4, Cycles base at 0.55.
  - Rim and boss: iron at 0.9 / 0.3, Cycles base at 0.5.
  - Back: two forearm loops and a carrying strap.
  - Riding and shooting: hung from the back of the saddle on the horse's left haunch. In the frame of your horse's
    `Torso2` bone: centre (-0.33, -0.58, 0.05), face (-1, 0, 0.1), up (0, 0.1, 1).
  - Melee: on his left forearm (`lowerarm_l`), 60 % along it, the forearm 8 cm behind the board.
- **Melee rein-arm override** (`chi_rho_shield.hold_for_melee`). Your melee rein fist (`build_actions.REINS_HAND`)
  sits in front of his belly, where the shield cut through him. With the shield, the left arm is re-solved with
  your `hinge_limb`:
  - the wrist at (0.25, -0.31, 0.34) in the saddle frame;
  - the elbow toward (0.6, 0.6, -1) (out, back, down);
  - the hand straight on the forearm.
  - Your reins then run to that fist. Your checks pass: the arms reach, the left wrist is at 0 deg, spear/rider is 0.

## Your builders it overrides at render time (your files untouched)

- `render_review.wear_on_build` replaces `build_mounted.build_kit`: it puts on the outfit, the bow, the shields and
  the tint. It also replaces `br_common.string_mesh` (the string over the recurves).
- `chi_rho_shield.hold_for_melee` wraps `build_actions.Actions.melee_pose`.
- `render_review.ReviewWriter` and `layer_split.LayerWriter` subclass `render_private_frames.FrameWriter`, overriding
  `frame()`. They add the picks, the drape per pose, and the layers as described in "The two layers" below.
- `render_review.rider_layer` and `mask_scene` repeat your rider-layer rule and your team-mask pass for the test
  atlases.

## Commands (repository root, one Blender at a time)

```powershell
$base = "art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend"
pwsh -File art/horse/blender.ps1 $base art/border_rider_warrior/prepare_warrior.py prepare_warrior
# review frames: mode ride|walk|shot|death, variant now|new|shield, pass beauty|layer|mask; the shield alone: lone shield
pwsh -File art/horse/blender.ps1 $base art/border_rider_warrior/render_review.py review_ride_shield ride shield beauty
py -3 art/border_rider_warrior/test_atlas.py        # after the layer and mask passes of ride and shot, now and shield
dotnet run -c Release --project art/border_rider_warrior/teammask -- <the two test_atlas folders>
py -3 art/border_rider_warrior/compose_review.py    # review/border_rider_warrior_review.png and _compact.png
# the two layers: layer_split.py <ride|shot> measure, layer_choose.py, layer_split.py <ride|shot> proof, layer_proof.py
```

## Checks

- **Skirt crossings**, in triangle pairs. At the sheet's phases the horse is 0. The tack:

  | Pose | Tack pairs |
  |---|---|
  | Gallop 1 and 5 | 49, 48 |
  | Shot 20 and 22 | 79, 85 |
  | Melee 4 and 8 | 79, 36 |

  Over every pose (82): the horse is 3-4 pairs in 3 poses; the tack runs 23 to 114. In the death, the horse is 0 and
  the tack up to 124.
- **Shield crossings.** At the saddle it is 0 with the horse, the tack, the rider and the kit over every pose of the
  gallop and the shot, and of the walk before the parting. On the arm it is 0, apart from 18 where the loops wrap his
  forearm. In the death, the horse falls on
  its left side onto the shield: 14 to 42 pairs from phase 16.
- **TeamMaskChecks.** On test atlases of the 16 gallop and shot frames, rider layer, both PASS: now 9,303 red
  pixels, new 6,881.

## The two layers

**The problem.** Your writer puts the horse, `BR_Tack`, `BR_Reins` and your legs (`LOWER`) in the horse layer and
every other mesh in the rider layer, which the game draws over it. So the outfit's far leg and skirt, the back of the
saddle shield (facing 1), and your quiver and bow case on the far side draw over the horse. The whole outfit,
team-coloured tunic included, lands in the rider layer's mask.

**The prototype** (`layer_split.py`, `layer_choose.py`, `layer_proof.py`).
- Whole parts go to the horse layer per facing, not per-pose cuts: the shot's rider frames run over both the standing
  loop and the gallop, so a cut made against one horse pose would be wrong over the other.
- `warrior.build_parts` splits the outfit into upper body, two skirts and two legs.
- Over 50 poses at 8 facings, `layer_choose.py` counts exactly, for all 256 splits, the pixels the rider layer would
  draw over something in front of it. `layer_split.json` records the split used: the fewest errors of those that
  lose no team colour.

| Facing | Horse layer adds |
|---|---|
| 0 | both legs, saddle shield, bow case |
| 1 | left leg, saddle shield, arm shield, bow case |
| 2 | both legs, saddle shield, arm shield, bow case |
| 3 | both legs |
| 4 | both legs, quiver |
| 5 | right leg, quiver |
| 6 | both legs, quiver |
| 7 | both legs |

**The numbers.**
- Misdrawn pixels over 400 frames: 134,756 by your rule, 24,252 with the split. That is 82 % fewer, with 0 team
  colour lost.
- Proof (`review/border_rider_layers_proof.png`): 48 frames packed into test atlases, read back and drawn as the game
  draws them. Flagged pixels: 15,487 by your rule, 2,530 with the split.

**The limit.**
- Moving the team-coloured skirts as well (12,699 misdrawn) would need your packer to keep a team mask for the horse
  layer. It zeroes that mask now, so 20,784 px of red hem would go neutral.

**Not proven.**
- The idle and the deaths.
- The shot over the standing loop and the gallop: the proof draws each rider frame over the horse frame of the same
  moment.

**Not built.** Your writer must draw each facing's frames with this membership.

## Open

- **Textures.rar** has not arrived. The colours are flat, from the preview; the hem pattern and the brows are in the
  textures.
- **The skirt swing** is undecided by the author.
- **The two layers:** above.
- **Credits and registry** are held.
  - den4ikk669's model has no CREDITS.md row.
  - The recurve bow's row (formidabelt) lists only the Sentinel.
  - The shield needs none.
- **The new horse.** Everything was fitted on the current Quaternius horse. Re-check it all on naminoff's "Armored
  Horse" (`art/horse/candidates/new_horse_body`):
  - the drape's clearances;
  - the saddle shield's seat, which is given in `Torso2`'s frame;
  - the rein-arm hold, which is given in the saddle frame;
  - the layer split, which must be re-measured.
