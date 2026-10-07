# Vanguard melee/forward death R98: Hoplite R4 knees-first fall (sword kit)

Hoplite precedent (author, 2026-10-02): "Reuse R4 for both non-arrow native death blocks,
including Maceman/siege causes; R2 fills the arrow block." The Vanguard arrow block now uses R2
via R95/R97; R98 adapts the approved Hoplite R4 knees-first melee death the same way, for the
backward-without-arrow (1944-2135) and forward (2172-2363) blocks. Current appearance from the
approved R90 walk scene. Source R4 `death_forward.json` is byte-identical to approval commit 271e450a.

## Motion

Current candidate: the `straps` build (default; `manifest.json`). Frames 0-14 are the rebuilt kneel on R4's upper
body (see Kneel rebuilt); from 14 the body blends into a forward tip and a new Vanguard ragdoll takes over at 17 (see
Straps). `verify.py`: every non-arm body bone (legs and pelvis to frame 14 outside the rebuilt kneel) equals the R4
source rotations at every quarter frame to the start of the handoff blend (0.0 deg). Keyed quaternions on some toe bones
are non-unit (also in R95); Blender normalizes them when posing, so the check compares rotation angles. The earlier
`ragdoll` build (R4 to frame 24, then the arms-first ragdoll below) is kept as `-ScriptArgs ragdoll`.

## Kneel rebuilt (frames 0-20)

Author, 2026-10-05: "Why does he tuck his feet under and pop up at the start?" R4's onset adapted a
one-knee clip (UAL1 Fixing_Kneeling): the right foot lifted 24 cm and swung back, the left slid back and
rose 15 cm, and R4's 11 cm floor correction lifted the hips 4 cm (frames 9-12) before the knees landed.
The approved Hoplite R4 has the same onset. Rebuilt here:

- 0-15: balls of the feet planted until the boot-toe cap (drift under 0.1 mm), then the feet rock onto the toe caps
  (up to 3.8 cm); each heel rises in its own foot's vertical plane, from R4's standing foot pitch (31 deg) to upright;
  knees go forward and down, hips only go down (0.84 m to 0.45 m); two-bone leg solve with R4's kneel twist, the foot
  turned to its own knee hinge (see Ankles).
- 15 on (straps): knees and hips still, the feet stay tucked on the toe caps into the ragdoll (the earlier roll onto
  the tops of the feet into R4's kneel stretched the boot fronts 2.8x; legacy variants still roll by KF).
- Boot toes (see Boot toes): bent only in the foot's own plane, 0-35 deg, just enough to keep the boot's toe box on
  the floor; the toe joint sits 1.5 cm up, solved on the boot mesh (lowest boot vertex 4.1 mm); floor correction
  during the kneel 6.0 mm (gate 6).
- The whole fall is shifted 0.43 m forward so the standing start sits where R4 starts.
- R4 upper-body rotations and the sword-carry arm blend are unchanged.

Rejected kneel passes: planting the toes at R4's instep-down kneel stood him on backward-pointing feet;
R4's standing toe angle on the steeper standing foot put the toe tips 5 cm under the floor; a fixed 21 deg toe pitch about
the body's sideways axis fixed that but twisted the toes (see Boot toes).

## Straps: no pause at the knees, shield strapped to the arm (current)

Author, 2026-10-06: "When his knees hit the ground, there's a visible pause, and his shield kinda pops off his arm in an
odd fashion. Can we try some ragdoll physics after apply a reasonable force to the body to let it fall more natural and
like the shield is strapped to the arm." Choice: "Straps give on impact".

- Frames 0-15: the planted-feet kneel; the right hand reaches forward and down over 9-16. While he sinks each arm lifts
  just enough (left up to 23 deg, right 5 deg, solved per quarter frame on the prop mesh) to keep the shield and sword
  5 mm above the floor.
- Frames 14-17: as the knees land (15) the body blends into a rigid forward tip about the knees, 0.9 m/s at head height,
  and at 17 hands over to the Bullet ragdoll below (same bodies, limits and arm-first collision; heavier limbs, 80
  substeps, 250 iterations). There is no kneeling hold: he keeps falling forward from the moment his knees touch.
- Shield: strapped, it follows the forearm exactly until it first meets the ground (frame 18). There the straps give:
  it tips outward 6 deg over that frame, slides outward at 0.5 m/s and drops on its own (Bullet, floor only), falls
  flat beside his left side and gets R95's flat settle 26-46. It is not a ragdoll body, so it cannot lever the arm.
  The slide is the first of 0-1.4 m/s whose settled path never intersects the body (ankle fix: without it his helmet,
  arm and skirt came to rest through the shield).
- Sword: dropped flat as the ragdoll takes over (17), thrown to his right at 1.4 m/s. The build simulates nine throws
  (0-90 deg back from his right, 0.8-2.0 m/s) in one world, each in its own collision group with the floor, and keeps
  the first whose settled path never intersects the baked body or the shield (straight right, 1.4 m/s); settle 25-45.
  Both scans check whole frames and the native sprite frames, on the settled paths that are baked.
- Head: helmet peak drop 2.4 m/s, lowest 1.6 cm at frame 34, 1.3 cm rebound, rests 2.8 cm up (reported, not gated).

Rejected straps passes:
1. Shove at frame 3 from standing (`impulse`): knees buckled under physics, but the standing body had no support beat.
2. A non-rigid push displacement stretched joints; joint pivots taken at the wrong frame jerked the handoff.
3. Props held through the kneel ended 18 cm (sword) and 15 cm (shield) under the floor and Bullet threw him 4 m.
4. Shield as a ragdoll body: FIXED to the forearm it levered the arm overhead; a breakable strap broke at once or never;
   once broken it launched out of the forearm. Released upright it balanced on its point; then rocked on its curve.
5. Sword in the ragdoll with the hand: it lay through his arm (14 native phases). Tipped outward as it dropped, its
   hilt levered up and it stood on its point (it is held nearly flat, 7 deg); dropped flat beside him, his arm and
   helmet fell through it; thrown forward, it hit the still-strapped shield and flew 3.8 m.

## Boot toes (fixes after approval)

The approved R4 source keeps the toe joints nearly straight (6-9 deg); the approved R90 walk bends them at most 23 deg,
always in the foot's own plane. Measured with `feet_closeup.py` (review-renderer close-ups of both boots, plus the toe
bend against the foot: sagittal and sideways) and gated in `verify.py`.

1. Author, 2026-10-06, after approving the straps version: "the toes of his boots crumple like they are empty". The roll
   from tucked toes onto the tops of the feet (frames 15-20) blended the toe in world space between "flat, pointing
   forward" and R4's "instep down, pointing back", about 180 deg apart, so it swung the long way and folded the boot toes
   back 130-175 deg; the ragdoll's +-35 deg toe joints held the fold. The roll now blends the toe relative to the foot.
2. Author, same day: "I don't know why the feet keep deforming. From frame one they look like melted plastic." The planted
   toes were pitched 21 deg about the body's sideways axis, which twisted the toed-out left boot's toes 16 deg sideways
   from frame 0, and held flat on the floor while the heel rose almost vertical (bends 45-97 deg, with up to 41 deg
   sideways); the boot mesh collapses there. Now:
   - the toe bends only about the foot's own lateral axis, 0 to 35 deg (`KTOE_CAP`), just enough to keep every vertex of
     the boot's toe box on or above the floor; clear of the floor it stays straight;
   - past the cap he rocks onto the toe caps: the foot lifts by what the cap cannot give (at most 9 mm);
   - the ragdoll's toe joints hinge on each foot's own lateral axis (on the body's sideways axis they let the toed-out
     feet's toes bend up to 18 deg sideways in the fall); from the handoff bend they may only straighten, to 5 deg toward
     the sole (limit sense measured: the first sign bent them on to 100/120 deg).
   - Result: bend 0-35 deg through the kneel with 0 deg sideways; the frames 14-17 handoff blend overshoots the cap by up
     to 4 deg (right toe 39 deg); sideways at most 4 deg anywhere; both toes straight (-5 deg) lying.
   - `verify.py` gates every quarter frame: bend within -10.5 deg and the cap plus 5 deg, sideways at most 8 deg.

## Ankles (fix after approval)

Author, 2026-10-07: "as long as the left foot and anklets aren't mangled on the real model, this will be fine." Measured on
the saved scenes, left boot and lower left trouser leg (`ankle_deform.py`: deformed/bind edge length and face area over
every vertex weighted to calf_l/foot_l/ball_l; `ankle_angles.py`: foot against shin). The standing feet had been built by
turning R4's kneeling foot back upright, which twisted the left ankle 66 deg against the shin from frame 0 (the approved
R90 walk and R97 arrow death stay within a few degrees apart from flexion) and crushed boot faces to 3% of their area;
rolled onto their tops the boots stretched 2.8x. Now:

- each foot lives in its own vertical plane (its R4 standing direction): the heel rises about the planted ball of the
  foot in that plane, and the foot's sideways axis follows the knee hinge of its own leg (no twist or roll against it);
- (straps) the feet stay tucked on the toe caps into the fall instead of rolling onto their tops;
- the ragdoll ankles hinge on each foot's own sideways axis with a boot range (30 deg either way, 8 deg roll and twist;
  they had 50/15/15 about the shin).

| left boot (Male_Peasant_Feet) | stretch max | squash min | face area min |
|---|---|---|---|
| R90 walk (approved) | 1.86 | 0.52 | 0.52 |
| R97 arrow death (approved) | 1.76 | 0.61 | 0.56 |
| R98 before | 2.83 | 0.05 | 0.03 |
| R98 now, frame 0 / lying (33-82) | 1.20 / 1.11 | 0.70 / 0.76 | 0.60 / 0.76 |
| R98 now, worst (heel fully up, frames 6-27) | 1.27 | 0.20 | 0.09 |

Ankle angles now: left pitch -37 to -5 deg (toes down while the heel is up), roll -14 to 0, twist -13 to 3; right similar.
The remaining squeeze is the front of the ankle while the heel is fully raised (37 deg toes-down against the walk's 9);
the close-ups (`feet_closeup.py`) show the boots holding their shape. Lower trouser leg: the deep kneel squeezes the
back of the knee (area 0.08, walk 0.14), hidden behind the calf.


## Ragdoll topple, arms first (from frame 24; `ragdoll` build)

Author, 2026-10-05/06: the head "hit[s] the ground so fast as he's falling. It makes for an awkward fall"; a
retimed fall "no longer looks like he's ragdolling at all, it looks robotic"; choice: "Arms/shoulder land first".
R4's ragdoll had a near-rigid spine (flex 9/7/5 deg) and hips limited to 28 deg, so he toppled off his knees as one
plank, face first: helmet 2.3 m/s, 9 cm rebound.

- Frames 16-23: as he sinks, both arms reach forward and down (two-bone solve, 0.36 m forward, 0.36 m down); the
  sword drops at 17 as the reach begins (held while reaching, it read as a thrust).
- From frame 24: a new Blender 4.4 Bullet ragdoll of the Vanguard (22 bodies: R4's set plus the toes; collision hulls
  from the actual body meshes; R4 masses). Spine flex 16/14/10 deg, hips 45, wide shoulders and elbows with weak
  spring-damping (residual tone), sprung neck and head, zero restitution, angular damping .5 (neck/head .9).
  Bodies collide with each other (pairs overlapping at handoff excluded), so the arms carry his weight.
- Result: hands reach the floor at frames 33/34, he folds onto his forearms, chest
  settles around 49; the head comes to rest on the arms (lowest 8.9 cm, no rebound). Peak head-bone
  drop 1.9 m/s. Real gravity and timing; no retime or guidance after the handoff. The arms hold him
  up through phase 20, so the last few centimetres settle in the compressed phases 21-24.

Rejected: a speed-capped retime (robotic); a neck-only guide (38-70 deg of neck extension could not hold the head);
a looser ragdoll without arm support (head 2.8-3.3 m/s, faster than R4); capsule bodies thinner than the armour and
unsimulated toes (meshes sank up to 8 cm and the floor correction lifted the body).

## Equipment (`ragdoll` build)

- Shield: released as he sinks (frame 12), outward 1.4 m/s, guided +0.4 m outward over frames
  12-24 (as R95's shield), flat settle 24-44. It rocks once on its curved face (phases 14-16).
- Sword: released at R4's own prop release (frame 21), outward 1.8 m/s, flat settle 33-53.
- Bullet at 4x time resolution (every quarter-frame key simulated), sword and shield collide with
  each other and the floor. Scabbard: R95's belt-anchored floor fit. Blood: R96 pool and timing.

## Rejected passes (`ragdoll` build)

1. Both props released at frame 21: the arm blend pulled the strapped shield into the skirt
   (phases 10-11) and the falling arm then cut through the dropped shield (phases 16-19).
2. Shield released at 12 without a guide: it stood on its point beside him; hand through it, phase 10.
3. A 10 deg/frame release tip turned its top inward, through the arm and under the falling head.
4. Settle from 20 frames after release left the shield rolling onto its edge at phases 15-16.

## Checks (saved_checks.json, preservation.json)

Straps build: floor minimum 4.0 mm over half-frame samples; fingers 0; corpse hold 6.6e-7; R4 fidelity 0.0 deg; no
surface intersections of sword or shield with torso, helmet, legs, feet, arms or each other at any native phase (grip
inside the fist to 3 frames after release excepted); every dropped prop's centre never rises after release; boot toe bend
within -10.5 deg and the 35 deg cap plus 5 (min -5.0, max 37.1) and sideways at most 8 deg (max 4.2) at every quarter frame. Scabbard contacts reported, not gated. Original
meshes/materials/images/hierarchy and native rest rig equal R90. Not a continuous-collision certificate.

## Reproduce

From the repository root with `../victory_dig_r70/run.ps1`: `build.py` on the R90 walk scene (
`-ScriptArgs straps` is the default), `verify.py` and `render.py` on the saved scene, then `py -3 compose.py`.
Output: `D:/Codex-art-work/shcde-byzantine-mod/vanguard-melee-death-r98/variant_straps/`.

State: straps version 3D-APPROVED 2026-10-06 ("Ok good!", scene 8d508c01); two boot-toe fixes and the ankle fix rebuilt
the scene (the fall now ends with the boots on their toe caps), author check pending; javelin kit in R99; not exported or
installed.
