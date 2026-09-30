# Hoplite walk, round 1: the installed B3 walk as it is, through the atlas path

First review of the walk under the 2026-09-30 cadence (approval on the 3D package, no sprites per change). Nothing
is changed here: this package shows the walk the game plays today so the author can judge it. Every frame is
rendered through the atlas path (ART_PROCESS.md section 3): `render_sprites.py`'s own set-up with the team-colour
candidate config the installed art uses, lighting hoplite-b, Cycles 32 samples, the red team tint, and
HOPLITE_HELMET=metal (the brushed-steel helmet, `helmet_metal.apply_from_env`). `clip_*.json` record the set-up.

## What the installed walk is

- Action `Hoplite_B3_Walk_Phases` (16 phases) and `Hoplite_B3_Walk_X` (the 16 halfway poses, the carrier's `x`
  alternates) in `art/hoplite/actions/b3/walk.json`, built by `b3_walk.py` on `b2_walk.py`'s method: UAL1
  `Walk_Loop` frames 0-40 retargeted on the uniform-scale base (core and legs 100 %, spine 70 %, neck 50 %, the arms
  25 / 20 %), made upright (the donor's 15 deg lean and 18 deg down-gaze taken out: lean 3.3 deg, gaze -1.9 after),
  the feet locked to a moving ground (planted drift 0 mm, soles never below 0.7 mm), the spear vertical in the
  power grip riding the chest's carry plus 15 % of the donor's hand swing (grip 1.125 m up the shaft, sliding 30 mm
  over the stride so the butt clears the ground by 11-88 mm), the shield on the forearm keeping the donor's swing.
  B3's change over B2 was the spear elbow: solved smoothly over the loop (largest step 4.1 mm, was 32.1; the author
  on B2: "the elbow seems to be wiggling"). Wrist 7.0 deg max (limit 8), knuckle row 0.
- Stride 1.169 m per 16-phase cycle (36.5 mm per sample at 32 samples). The game: one phase per movement step,
  three 25 ms updates per phase at the Pikeman's default speed (3 updates = 2 of the phase, 1 of its `x` alternate),
  1.2 s per cycle; a cycle covers two tile moves (CARRIER_PIKEMAN.md, "Walk"). The updates-per-phase term is inferred,
  not observed (its item 1), so the played speed against the stride is unconfirmed.
- Installed since the 0.90-scale main atlas (`runtime/preview/installed.json`, `walk` and `walk_x` from
  `b3/walk.json`, sha `ce801fec...`). The author, 2026-09-26: "Keep the current walk as the slower gait" (the jog is
  the separate, uninstalled candidate for ordinary travel).

## Package

- `hoplite_walk_B3_atlas_f2.gif`, `_f5.gif`: the stride at the game's cadence (each phase two updates, then its `x`
  alternate one), 2x the sprite, facings 2 and 5 (right-front, left).
- `hoplite_walk_B3_atlas_f0/1/3/4/6/7.gif`: the same stride at the other facings, the 16 phases alone (no `x`).
- `hoplite_walk_B3_atlas_p04_facings_1x/4x.png`, `_p12_facings_*.png`: the whole figure from all eight facings at the
  two mid-swing phases (4: the left leg forward; 12: the right).
- `hoplite_walk_B3_atlas_close_f2.gif`, `_f5.gif` and the `_close_p04_*` stills: the same renderer at three times the
  sprite's resolution (the same camera and lights, finer pixels), for the arms, the grip and the shield.
- `hoplite_walk_B3_atlas_p00_f*_1x/4x.png`: phase 0 at every facing.

## Seen in this pass (nothing changed; for the author's call)

- The stride reads as a walk at 1.2 s per cycle; both feet plant, the shield swings with the left arm, the spear
  stays vertical and the grip slides 3 cm on the shaft over the stride (visible at 3x as the fist riding up and down
  the shaft; at sprite size it is one pixel).
- The spear's butt comes within 11 mm of the ground at the low point of the carry (phase 0 region); at the sprite
  scale that is under a pixel of air. Raising the carry 2 cm is a one-line change in `b2_walk.BUTT_CLEAR` if wanted.
- The shield covers the left arm and most of the torso from facings 4-6; the team colour there is the shield's face.
- No obvious defect to put behind a flag: the elbow is smooth, no crossings (shield to legs 0 pairs, spear to body 0).

How made: `art/hoplite/review/tools/atlas_clip.py` (three runs: 16 phases x 8 facings; the 16 `x` alternates at
facings 2 and 5; 16 phases at facings 2 and 5 at zoom 3) and `tools/atlas_gif.py`. Read-only on every input.
