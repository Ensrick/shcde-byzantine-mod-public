# Varangian one-handed walk R1 (sword and shield; one-handed axe and shield)

State: **PROPOSED** (2026-10-06, Claude Code, Opus 5.5). Author review pending. No sprites, atlas or install.

One shared body motion, two loadouts with their own weapon (author brief 2026-09-28: "Sword/shield and
one-handed-axe/shield can share body motion, but they need distinct weapon geometry and separate final
atlases"). Swordsman carrier walk: one stride per 2.0 s cycle (frames 0-59 at 30 fps, frame 60 = frame 0),
rendered at every frame for review; the carrier samples 16 phases + 16 halfway poses from it.

## Sources

| Input | File | SHA-256 |
|---|---|---|
| Approved sword-and-shield rest (round 3 pose, gold trim, brighter helmet r2) | `composite_review/gold_trim_candidate/helmet_bright_r2/varangian_gold_trim_helmet_r2_rest_still.blend` | f601c05e... (full in manifest.json) |
| Approved one-handed axe rest (outward blade r2) | `composite_review/axe_shared_rest/outward_head_r2/varangian_axe_shared_rest_still.blend` | ff9f862d... |
| Human donor: Quaternius UAL2 `Walk_Carry_Loop`, CC0-1.0 (`art/shared_humanoid/assets/LICENSE_AnimationLibrary2.txt`) | `art/shared_humanoid/assets/UAL2_Standard.glb` | 8cee20ab1bc55130092447e810e26df22dd2803eccc54f52137a7d54d7ab88a8 |

The donor is the clip behind the approved Danish walk R3 ("Good, next"); its native cycle is 2.0 s, so no
retiming, and all three loadouts walk at the same cadence and ground speed. Audition:
`tools/animation.ps1 render --source ual2 --actions Walk_Carry_Loop` (case `varangian-onehand-walk-r1-ual2-carry`).
Rejected/unused designs (round-4 underhand grip, unreviewed overhand candidate, alert idle) are not inputs.
Both approved rest scenes carry the identical body pose (difference 0.0); only the held weapon differs.

## What was done

- **Legs** through native guarded controls (`danish_straight_legs_r5/controls.py`, installed on the walk copy only;
  no skin change): bounded whole-leg FK fit (`danish_arm_anatomy_r2/fit_pose.py` solver) to the donor ankle path.
  The donor is asymmetric (right heel rises through mid-stance); each side is averaged with the mirrored other
  side half a cycle later (ankles move at most 10 mm), giving a symmetric gait. Stance boots are calibrated to the
  approved flat boots with a 6 degree toe-out. Pelvis raised within 65 % of the native leg reach, capped at 45 mm
  (Danish R3 lesson "stand up a bit more straight"): knees 14-79 degrees (R3: 14-79), pelvis bob 7.6 cm (R3: 8.5 cm).
- **Pelvis**: approved rest tilt with the relaxed stance's 13 degree turn removed (he faces where he walks), plus the
  donor's oscillation. **Chest**: approved orientation, 2.5 degree counter-rotation with the sword arm, 30 % of the
  pelvis tilt, spread over three spine joints. **Head** keeps its gaze (follows 30 % of the chest).
- **Arms**: approved rest arms, closed fingers and grips unchanged. Secondary motion: sword arm swings 9 degrees
  (peak 3 frames after the left heel lands), elbow 3 degrees, wrist lag 2.7 degrees; shield arm 3.5 degrees.
  The rest carry crossed the right shin with the blade/axe head at frames 16-44 (up to 297 triangle pairs); the walk
  carries the weapon arm 5 degrees wider and turned 12 degrees outward about the upper-arm axis. Tipping the weapon
  at the wrist instead put the sword pommel into the bracer (12 pairs) and was dropped. Wrist change from the rest:
  at most 1.8 degrees.
- **Props**: weapon keyed to the approved hand mount, shield to the approved forearm strap, clasp to the chest
  (matrix error below 1.4e-6).
- **Cloak**: fresh native Cloth (shoulder wrap 1491 vertices, 357 sewn neck pins; back mantle 779 vertices, top
  seam pinned), gravity, body/shield/weapon/floor collisions, self collision, no wind or noise. The sim holds the
  approved rest, blends into walk frame 0, then runs ten cycles; the cycle closest to its predecessor (sword cycle 9,
  axe cycle 6) is frozen raw and its last 15 frames cross-fade into the predecessor, which closes the loop.

## Checks (fresh reopen of the saved scenes)

See `manifest.json`, `verify_{sword,axe}.json`, `pops_{sword,axe}.json`, `cloth_checks_{sword,axe}.json`.

- 121 half-frame samples: native leg guards validated, rest bind unchanged (7e-7), loop seam 1e-6.
- Boot soles: lowest point -4.0 mm (approved rest -4.8 mm), highest per-frame minimum +2.2 mm.
  Flat stance ground speed 0.620 m/s +- 0.005 for both boots (no slide at that runtime speed; Danish R1 0.616).
- Weapon to legs: nearest sampled blade/axe-head point 89 mm (sword) and 69 mm (axe) over the loop.
- Crossings at 61 integer frames: weapon/body 0 (grip contact 41 sword, 25 axe, the same as the approved rest);
  shield/forearm bracer 104 (rest 104); shield back/edge with the left upper-arm torso armour up to 43 (rest 39);
  weapon/shield 0; cloak/body 0 except shoulder wrap/torso 4 pairs at 13 frames; cloak/weapon and cloak/shield 0.
- Pop detector (per-frame step against the surrounding nine frames, loop wrapped): no part above 2.34x; the top
  entries are the heel-strike foot rotation (8.6 then 4.6 degrees per frame). Cloak and props at most 1.3x; cloak
  closing step 13-16 mm against 9-10 mm typical per frame.

Numerical passes are scoped; they are not the author's visual approval.

## Review media (production path: Cycles, sprite lighting and view transform)

Every frame 0-59 of each loop, 2000 ms per GIF: `onehand_walk_{sword,axe}_game.gif` (quarter facing, 30 degree game
camera), `_close.gif` (three-quarter, 12 degrees), `_side.gif` (right side). Every decoded frame:
`onehand_walk_{sword,axe}_{game,close,side}_decoded.jpg`. Six facings at eight phases:
`onehand_walk_{sword,axe}_phase_NNN.jpg`. All opened and inspected frame by frame, including the seam (59 to 0).

## Known limitations

- The approved rest scenes' cloak meshes are not parented to the facing turntable; renders of those scenes that turn
  the turntable leave the cloak behind (front view only is valid for before/after). The walk parents its baked cloak.
- The back mantle hangs about 3 cm lower and narrower than the rest's static corrective shape (gravity on the solve).
- In-place loop: runtime travel speed and cadence, and sprite/atlas generation, are untested.

## Recipe

Headless Blender 4.4 (`--background -t 2 --factory-startup --python-exit-code 1`, BelowNormal priority), from this
folder with the review folder as the first argument: `prepare.py`; `fit.py` (plain Python); `build.py <review> sword|axe`;
`cloth.py <review> sword|axe 10 3`; `verify.py`, `pop_detect.py`; `render.py <review> <key> loops|stills`;
then `package.py <key>` and `manifest.py` (Python with Pillow/NumPy).
