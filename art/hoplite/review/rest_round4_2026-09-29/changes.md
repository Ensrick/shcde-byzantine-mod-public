# Hoplite rest, round 4: candidate D2 against Sol's C

Built from the author's reference (2026-09-29, the Late Roman figurine): shield on the ground in front of the
left leg, the open left hand resting on top of the rim, the shield not worn from the moment it leaves the arm.

## The model (the author's question)

- Rig `Shared_Humanoid_CC0_Rig` in `art/shared_humanoid/candidates/uniform_scale/Byzantine_Spearman_UniformScale_CANDIDATE.blend`,
  sha256 `7DA826F551E5E2859BBEDEC744CAA57F51461210426A79D30A64E22B63FD8C54`, commit 609159a (2026-09-25), unchanged in the working tree.
- The installed Hoplite rest atlas renders from the same file: `runtime/preview/installed.json` points the rest at
  `runtime/preview/out/hoplite_rest_8f_darker_candidate`, whose raw manifest (`raw/rest_private/frames.json`) records that
  path and sha256 (`7da826f5...9c54`), rendered by `render_sprites.py` on Blender 4.4.0 with `lighting hoplite-b`, 64 samples.
  So D2 is built on the model the game shows. What differs in my earlier sheets is the render path, not the model:
  Workbench shows the blend's viewport materials, no team mask, no atlas lights and no material override.
- Team colour on this rig, per the config the installed rest atlas used (the team-colour candidate,
  `art/hoplite/sprites/candidates/team_colour/sprite_config.candidate.json`): the shield's painted face (384 faces), the long
  underskirt (`Male_Peasant_Body`, the 52 `MI_Peasant` quads), the arms mesh's `MI_Peasant` faces (1408), the body's
  `Byzantine_Brown_Padded_Linen` faces (2167), both padded sleeves (128 each). The SHORT outer skirt (the 1577 `MI_Peasant`
  triangles) is remapped to brown padded linen for the render and carries no team colour: that is the config's choice
  (`render_material_overrides`), and it is why the lower skirt shows no team colour in the game. The installed atlas then has
  the "darker" post-pass: team-painted RGB x 0.90 (`darker_manifest.json`). The mask R column of the Cycles proof shows exactly
  these regions.
- The helmet renders with the model file's iron material; that config has no helmet override. Not touched here.

## Cycles proof through the atlas path

`render_cycles_proof.py` runs `render_sprites.py`'s own set-up (its Cycles settings, sprite camera, hoplite-b lights, team
regions, material overrides, shaft readability, mask pass) from that candidate config, on the held rest phase 22, at the front
facing (3) and the right-front three-quarter facing (2), for D2 and C. `hoplite_rest_cycles_proof_1x.png` (one image pixel per
sprite pixel) and `_4x.png` (nearest neighbour): raw beauty, red team, blue team (the game's tint, RGB x (1 - R + R x team)
with the raw mask's R), and the mask R. No ground shadow (finish_sprites adds it). Manifest: `proof.json` beside the frames.

## D2, the numbers (`b6_rest_relaxed/D2/checks.json`)

- Shield: on the ground in front of the left leg, its top point 20 cm to his left of centre and 3 cm ahead of the belly,
  leaning back 12 deg, face 5 deg to his left; 4.8 mm from the shin (searched over lean 12-28, turn 5-25, offsets; every
  placement that met the body thrown out, the closest kept). Rim top 1.065 m up.
- Hand: open, palm down (+0.94 of straight down), the hand's line straight on the forearm (0 deg), wrist 42 mm above the
  rim's top point and 1 cm ahead of it, fingers 105 mm over the front edge, 33 mm below the wrist. Hand to board: 0
  crossings, 8.5 mm at the closest. Forearm to board 0, padded sleeve to board 0 (the first D2 build had the forearm through
  the rim's back edge with the wrist 17 mm above it; the scan now requires all three clear and takes the lowest wrist).
- Arm at rest: elbow 237 mm below, 46 mm outside, 17 mm ahead of the shoulder (the upper arm hangs beside the torso,
  23 deg from vertical); forearm forward to the rim; elbow bend 112 deg (0 = straight).
- The elbow figure ("well under 30 deg at rest") cannot be met with this shield, and the reference figurine does not do it
  either (its elbow reads about 70-90 deg in the photo). The arithmetic (`checks.json` `elbow_arithmetic`): upper arm 0.242 m,
  forearm 0.240 m; shoulder 1.265 m up, wrist 1.108 m up and 0.219 m out from under the shoulder, so the wrist is 0.269 m
  from the shoulder, which a 0.482 m arm reaches only bent 112 deg. A 30 deg bend needs the wrist 0.465 m from the shoulder:
  at this horizontal offset the wrist would be at 0.854 m, the rim top at 0.812 m, and this 1.092 m board leaning 42 deg
  (it leans 12 now, touching the shin at 4.8 mm; at 42 it runs through the thigh). A shorter shield or the hand resting
  lower than the rim are the only ways to a straighter elbow; both change the brief, so I did not take them.
- Stance: C's alert pose at phase 1, then the rear (right) foot takes one lifted step to close up (heel off 3, swing 4-6,
  heel strike 7, flat 8), heels 13 cm apart, the left foot 7 cm ahead, weight even, pelvis eased to the middle. Unchanged
  from round 3's legs (hinge-consistent from the rest bones).
- Gates: (1) bone length change 0.0003 %, scale 0; (2) knees ahead of the hip-ankle line at every phase (left >= 77 mm,
  right >= 57 mm), sideways <= 14 mm; (3) strain p95 at the held rest, legs 6.3 / 5.9 %, arms 36.1 (left) / 34.4 (right,
  C's spear arm), hands 5.8 / 0.8 %; the alert pose baseline: legs 11.9 / 9.1, arms 0.3 / 11.5, hands 16.0 / 0.6. The
  left arm's 36 % is the same class as round 3's A (37 %) and the approved dig (30 %): this rig's left-arm rest pose IS the
  shield carry, so any lowered arm sits 35 % off it. (4) whole-figure stills with and without the shield: the figure sheets.
  Also: feet never below 1 mm, planted drift 0, balance inside the support at every still phase, knees <= 65 deg,
  loop seam 32 -> 12 at 0.04 deg, shield to spear 0, shield to body 0 from phase 2 (phase 1 is the carry's own 13 pairs,
  the strap on the forearm, as in C).

## The move (phases 2 to 11)

- The board slides down off the arm: it swings 3 cm out and 6 cm forward round the leg at mid-way (the least bulge of a
  4 x 5 grid whose board never meets the torso, legs or head; 5.9 mm at the closest), turns toward its rest from phase 3
  and stands on the ground from phase 8. No strap, no socket from phase 2: it is a free object (the strap band, the board's
  child, travels with it).
- The hand lets go of the grip over phases 2-5 and rides 4 cm behind the board's back face at its own height while the
  board slides down past it; from phase 7 (the rim has sunk to the wrist) it lifts 5 cm, comes forward over the rim and
  settles by phase 12; the fingers open over that last part (the rig's own curl axes, a relaxed drape). Hand to board 0
  crossings at every phase, 6.3 mm at the closest (searched over behind 4-7 cm and lift 5-10 cm; the least taken).
- The arm is solved to that hand phase by phase: elbow swivel and forearm twist eased from the carry to the rest, the hand's
  relation to the forearm eased from the rig's cocked carry to straight. The wrist unbends 118 -> 115 -> 106 -> 93 -> 77 ->
  59 -> 42 -> 26 -> 12 -> 3 -> 0 deg, phases 2-12, monotonic, at most 17.5 deg a phase. (This rig holds the left hand 118 deg
  off the forearm in its own rest skeleton, hidden behind the shield in every carry pose; the number is the hand's line
  against the forearm's.)
- The elbow, phase by phase (bend, deg): 62, 60, 54, 54, 70, 92, 110, 129, 130, 113, 112, 112. It does not simply
  straighten: it extends a little as the board swings out (phases 3-4), then folds as the hand comes up behind the board
  and over the rim (129 at phase 8), then eases to 112. Its position is not monotonic either: it drops 12 cm and comes
  from 20 cm ahead of the shoulder to 3 cm behind it by phase 8, then 3 cm forward again as the hand settles (steps up to
  85 mm a phase at 6-7, the fastest part of the drop). The transfer sheet shows every phase with these numbers on the tile;
  I did not smooth them away. A stiller arm is possible if the hand does not follow the board out (the board would then
  drop on its own, away from the hand); say so if wanted.
- Phase 1 -> 2 carries a 42 deg step in `calf_r` / 30 in `thigh_r` (the same as A): C's phase-1 leg bones against the
  hinge-consistent re-solve. The knees and feet do not move (knee ahead 57 -> 58 mm, sideways -14 -> -2 mm); it is bone
  roll under the same skin. Unchanged from round 3 (it was in A's loops).

## Package

Loops `hoplite_rest_C_vs_D2_f2.gif` / `_f5.gif` (game camera, facings 2 and 5, game timing, 2x native); three-quarter clips
`hoplite_rest_C_3q.gif`, `hoplite_rest_D2_3q.gif` (front-left) and `hoplite_rest_D2_3q_reference_angle.gif` (front-right, the
photo's angle); `hoplite_rest_reference_angle_proof.png` (phase 22 at the reference angle, the arm chain marked);
`hoplite_rest_hand_proof.png` (front, side, three-quarter, from above); `hoplite_rest_transfer.png` (phases 2-12 with the
elbow and wrist numbers); `hoplite_rest_arm_chain.png`; `hoplite_rest_figure_p12.png`, `_p22.png` (front, side, 3/4 front-left,
3/4 front-right, back), `_p22_no_shield.png`; `hoplite_rest_skinning_reference*.png` (against the approved dig);
`hoplite_rest_step.png`, `hoplite_rest_side_proof.png`, `hoplite_rest_heels_proof.png`; strips 1x / 4x; the Cycles proof 1x / 4x.
Everything but the Cycles proof is Workbench: motion and placement only, not the atlas look.

How made: `art/hoplite/actions/b6_rest_relaxed/build_d2.py` (writes `D2/rest.json` and `D2/checks.json`; `rest.json` carries
the shield's per-phase matrices and the left hand's per-phase finger pose, which the sprite renderer must apply; this round's
`render_cycles_proof.py` does, `render_hoplite_rest.py` does not yet); `render_review.py` (Workbench frames, read-only on every
input); `render_cycles_proof.py`; `make_package.py`. Sol's files and the model file untouched. No reference image is in the
repository or in any render.
