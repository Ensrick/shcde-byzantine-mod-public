# Hoplite rest, round 5: candidate D3 against Sol's C

The author's verdict on D2 (2026-09-30): the step unbalances him, leave the stance as it is; the shield is at a bad
angle; the hand hovers in front over the rim, not on it. D3 answers the three.

## What changed from D2

1. Stance: C's legs, feet and pelvis in every phase, byte for byte (`checks.json` `stance.identical_to_C: true`; the
   only bones that differ from C are `upperarm_l`, `lowerarm_l`, `hand_l` and the left fingers). No step, no lateral
   settle of mine. C's own feet report stays C's (its right foot shifts 60 mm over its lateral settle).
2. Shield: nearly upright on the ground in front of the left leg, face square to the front (turn 0), leaning back
   7 deg (the board's top point behind its foot: `shield_angles.lean_back_deg 7.0`, the true-side proof draws the
   line). Searched over lean 3-12, top 4 cm right of the shin to 8 cm left of it, 2-14 cm ahead of it; every placement
   that met the body thrown out, the one lying closest kept (5.6 mm, against the tunic's hem at 0.66 m up, at the
   body's centre line). Its foot stands 26 mm ahead of the left boot's toe, its top point 1.081 m up, 22 cm to his
   left of centre, 4 cm ahead of the shin's front. It does NOT touch the shin: the shin's front is 137 mm behind the
   board's plane at mid-shin. A board standing on the ground ahead of the toes cannot reach the shin unless it leans
   about 22 deg (or stands beside the boot); at 3-12 deg the only body part it can rest on is the skirt at the knee.
   Say so if the author wants the lean for shin contact instead.
3. Hand ON the rim: the palm's underside rests on the rim's top point (2.7 mm at the closest, 2 palm vertices within
   3 mm), the wrist 22 mm above and 73 mm behind the rim's top point (the board's plane passes under the knuckles),
   palm straight down (+1.00), the fingers draped over the front edge (middle fingertip 53 mm over the front, 79 mm
   below the wrist; pinky 4 mm, index 25 mm off the board's face), the thumb forward along the hand's side, level
   with the palm. The hand's line is level (pitch 0) and the wrist bends 19 deg down for it: the rim stands only
   18 cm below the shoulder, so the forearm rises from the hanging elbow to the wrist, and a hand continuing that
   line pointed up over the rim (the first D3 build: hovering). 19 deg was the least bend that lands the palm; a
   straight wrist with the palm on the rim needs the elbow raised to wrist height (the upper arm 50 deg from
   vertical), which is not the hanging arm asked for. The scan required hand, forearm and padded sleeve clear of the
   board (crossings 0) and took the most contact, then the least wrist bend; no placement touched within 2 mm without
   a crossing, so 2.7 mm is the closest this hand mesh lies on this rim (its palm is cupped; the pads under the wrist
   and the finger roots meet the rim first).
4. Arm at rest: elbow 240 mm below, 27 mm outside, 1 mm ahead of the shoulder (the upper arm hangs), elbow bend
   108 deg (0 = straight). The rim's height dictates it as in round 4 (`elbow_arithmetic`: wrist 0.282 m from the
   shoulder against a 0.482 m arm; 30 deg would need the wrist at 0.86 m).

## Gates and crossings (`b6_rest_relaxed/D3/checks.json`)

- Crossings 0 at every phase: hand to board, forearm to board, padded sleeve to board, board to body from phase 2
  (phase 1 is the carry's own 13 pairs, the strap on the forearm, as in C), board to spear.
- (1) bone length change 0.0003 %, scale 0; (2) knees: C's own (ahead >= 57 mm, sideways <= 41 mm); (3) strain p95
  at the held rest: legs 11.9 / 9.1 % (C's legs), arms 43.4 (left) / 34.4 (right, C's spear arm), hands 3.3 / 0.8 %;
  the alert pose baseline: legs 11.9 / 9.1, arms 0.4 / 11.5, hands 26.0 / 0.6. The left arm's 43 % is the lowered
  arm against this rig's carry rest pose (D2 36, A 37, the approved dig 30); (4) the figure sheets with and without
  the shield, front / side / 3/4 front-left / 3/4 front-right (the reference angle) / back.
- Feet 1 mm min, balance inside the support at every still phase, knees <= 27 deg, loop seam 32 -> 12 at 0.04 deg.

## The move (phases 2 to 11)

The board slides off the arm swinging 3 cm out and 4 cm forward round the leg (the least bulge of the grid whose
board never meets the torso, legs or head), turns toward its rest from phase 3, stands on the ground from phase 8.
The hand lets go over phases 2-5, rides 4 cm behind the board's back face while it slides down past, and from phase 7
lifts 6.5 cm, opens (fully open by mid-way, before it comes down) and comes over the rim; over the last two phases
the solved arm blends into the held rest arm so phase 11 is the rest arm itself (its palm lies 2.7 mm off the rim; a
solved approximation crossed). Hand to board 0.6 mm at the closest on the way (phase 10), no crossing. The wrist
unbends 118 -> 116 -> 108 -> 97 -> 83 -> 68 -> 54 -> 40 -> 26 -> 19 deg, monotonic, at most 15 deg a phase. The elbow
bend: 62, 62, 62, 69, 83, 97, 106, 129, 124, 110, 108, 108; its position drops 11 cm and swings 10 cm out and back as
the hand comes up behind the board and over it (steps up to 88 mm a phase at 6-7); the transfer sheet shows every
phase with the numbers on the tile.

## Package

Loops `hoplite_rest_C_vs_D3_f2.gif` / `_f5.gif` (game camera, facings 2 and 5, game timing, 2x native); clips
`hoplite_rest_C_3q.gif`, `hoplite_rest_D3_3q.gif` (front-left), `hoplite_rest_D3_3q_reference_angle.gif` (front-right);
`hoplite_rest_shield_side_proof.png` (the board's angle, true side); `hoplite_rest_hand_proof.png` (front, side,
three-quarter, above, the contact numbers); `hoplite_rest_reference_angle_proof.png`; `hoplite_rest_transfer.png`;
`hoplite_rest_arm_chain.png`; `hoplite_rest_figure_p12.png`, `_p22.png`, `_p22_no_shield.png`;
`hoplite_rest_skinning_reference*.png`; `hoplite_rest_side_proof.png`; strips 1x / 4x; the Cycles proof 1x / 4x through
the atlas path (render_sprites.py's own set-up, the team-colour candidate config the installed rest atlas used,
hoplite-b, 64 samples; raw, red team, blue team, mask R; `cycles_proof.json`). Model: the same blend and sha256 as the
installed rest atlas (see round 4's changes.md). Workbench everywhere else: motion and placement, not the atlas look.

How made: `art/hoplite/actions/b6_rest_relaxed/build_d3.py` (imports build_d2's board, hand and lane pieces; writes
`D3/rest.json` with the shield's per-phase matrices and the left hand's per-phase finger pose, and `D3/checks.json`);
`render_review.py`, `render_cycles_proof.py`, `make_package.py` here. Sol's files and the model file untouched.

## Addendum 2026-09-30: the approved D3 through the atlas path, in motion

`atlas_clip/`: the whole sit-and-rest sequence (166 entries at the game's 75 ms) at facings 2 and 5, rendered by
`art/hoplite/review/tools/atlas_clip.py` (render_sprites.py's own set-up, the team-colour candidate config, hoplite-b,
32 samples, the red team tint, HOPLITE_HELMET=metal via helmet_metal.apply_from_env: Metal009 brushed steel, metallic
0.9, roughness mean 0.30) and assembled by `tools/atlas_gif.py` at 2x the sprite; stills of phase 22 at 1x and 4x;
`clip.json` records the set-up. Workbench clips are for my own checks from here on (ART_PROCESS.md section 3, cbec9dc).
